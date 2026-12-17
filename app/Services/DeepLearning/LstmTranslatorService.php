<?php

namespace App\Services\DeepLearning;

use RuntimeException;

class LstmTranslatorService
{
    private const PAD_IDX = 0;
    private const SOS_IDX = 1;
    private const EOS_IDX = 2;
    private const UNK_IDX = 3;

    private static ?array $cachedBundle = null;

    public function getModelPath(): string
    {
        return storage_path('app/models/lstm_nmt.json');
    }

    public function isModelReady(): bool
    {
        return is_file($this->getModelPath());
    }

    private function loadBundle(): array
    {
        if (self::$cachedBundle !== null) {
            return self::$cachedBundle;
        }

        $jsonPath = $this->getModelPath();
        if (!is_file($jsonPath)) {
            throw new RuntimeException('Model LSTM belum ditemukan. Jalankan script pelatihan ml/train_lstm.py terlebih dahulu.');
        }

        $serPath = storage_path('app/models/lstm_nmt.ser');
        if (is_file($serPath) && filemtime($serPath) >= filemtime($jsonPath)) {
            $unserialized = @unserialize((string) file_get_contents($serPath));
            if (is_array($unserialized)) {
                self::$cachedBundle = $unserialized;
                return self::$cachedBundle;
            }
        }

        $decoded = json_decode((string) file_get_contents($jsonPath), true);
        if (!is_array($decoded) || !isset($decoded['models'])) {
            throw new RuntimeException('Format file bobot LSTM tidak valid.');
        }

        @file_put_contents($serPath, serialize($decoded));
        self::$cachedBundle = $decoded;

        return self::$cachedBundle;
    }

    public function getModelInfo(): array
    {
        if (!$this->isModelReady()) {
            return [
                'ready' => false,
                'architecture' => 'Seq2Seq LSTM Encoder-Decoder with Luong Dot-Product Attention',
                'training_algorithm' => 'Backpropagation Through Time (BPTT) + Adam + Teacher Forcing',
            ];
        }

        $bundle = $this->loadBundle();
        $directions = [];
        foreach (['en2id', 'id2en'] as $dir) {
            $m = $bundle['models'][$dir];
            $directions[$dir] = [
                'embed_dim' => $m['embed_dim'],
                'hidden_dim' => $m['hidden_dim'],
                'src_vocab_size' => count($m['src_vocab']),
                'tgt_vocab_size' => count($m['tgt_vocab']),
                'metrics' => $m['metrics'],
            ];
        }

        return [
            'ready' => true,
            'architecture' => $bundle['architecture'],
            'training_algorithm' => $bundle['training_algorithm'],
            'trained_at' => $bundle['trained_at'] ?? null,
            'directions' => $directions,
        ];
    }

    public function translate(string $text, string $direction = 'en2id'): array
    {
        $start = hrtime(true);
        $bundle = $this->loadBundle();

        if (!isset($bundle['models'][$direction])) {
            throw new RuntimeException("Arah terjemahan tidak didukung: {$direction}");
        }

        $model = $bundle['models'][$direction];
        $contractions = $bundle['contractions'] ?? [];

        $segments = $this->splitSentences($text);
        if (empty($segments)) {
            return [
                'translated_text' => '',
                'direction' => $direction,
                'confidence' => 0.0,
                'latency_ms' => 0.0,
                'source_tokens' => [],
                'target_tokens' => [],
                'oov_tokens' => [],
                'attention_matrix' => [],
            ];
        }

        $translatedSegments = [];
        $allSrcTokens = [];
        $allTgtTokens = [];
        $allOov = [];
        $allConfidences = [];
        $firstAttention = null;

        foreach ($segments as $seg) {
            $rawSentence = $seg['text'];
            $punct = $seg['punct'];
            $tokens = $this->tokenize($rawSentence, $contractions);

            if (empty($tokens)) {
                continue;
            }

            $result = $this->translateSentence($tokens, $model);
            $outWords = $result['target_tokens'];

            if (!empty($outWords)) {
                $sentenceOut = implode(' ', $outWords);
                $sentenceOut = mb_strtoupper(mb_substr($sentenceOut, 0, 1)) . mb_substr($sentenceOut, 1);
                $translatedSegments[] = $sentenceOut . $punct;
            }

            $allSrcTokens = array_merge($allSrcTokens, $result['source_tokens']);
            $allTgtTokens = array_merge($allTgtTokens, $result['target_tokens']);
            $allOov = array_merge($allOov, $result['oov_tokens']);
            if ($result['confidence'] > 0) {
                $allConfidences[] = $result['confidence'];
            }
            if ($firstAttention === null) {
                $firstAttention = [
                    'source_tokens' => array_merge($result['source_tokens'], ['<eos>']),
                    'target_tokens' => $result['target_tokens'],
                    'weights' => $result['attention_weights'],
                ];
            }
        }

        $elapsedMs = round((hrtime(true) - $start) / 1_000_000, 2);
        $avgConf = !empty($allConfidences) ? round(array_sum($allConfidences) / count($allConfidences), 1) : 0.0;

        return [
            'translated_text' => implode(' ', $translatedSegments),
            'direction' => $direction,
            'confidence' => $avgConf,
            'latency_ms' => $elapsedMs,
            'source_tokens' => $allSrcTokens,
            'target_tokens' => $allTgtTokens,
            'oov_tokens' => array_values(array_unique($allOov)),
            'attention_matrix' => $firstAttention,
        ];
    }

    private function splitSentences(string $text): array
    {
        $trimmed = trim($text);
        if ($trimmed === '') {
            return [];
        }

        $rawParts = preg_split('/(?<=[.!?])\s+|\r?\n+/u', $trimmed, -1, PREG_SPLIT_NO_EMPTY);
        $segments = [];

        foreach ($rawParts as $part) {
            $part = trim($part);
            if ($part === '') {
                continue;
            }
            $punct = '';
            if (preg_match('/([.!?]+)$/u', $part, $m)) {
                $punct = $m[1];
                $part = trim(mb_substr($part, 0, -mb_strlen($punct)));
            }
            $segments[] = ['text' => $part, 'punct' => $punct];
        }

        return $segments;
    }

    private function tokenize(string $text, array $contractions): array
    {
        $clean = mb_strtolower(trim($text));
        foreach ($contractions as $k => $v) {
            $clean = preg_replace('/\b' . preg_quote($k, '/') . '\b/u', $v, $clean);
        }
        $clean = preg_replace('/[^a-z0-9\s]/u', ' ', (string) $clean);
        $parts = preg_split('/\s+/u', trim((string) $clean), -1, PREG_SPLIT_NO_EMPTY);

        return $parts ?: [];
    }

    private function translateSentence(array $tokens, array $model): array
    {
        $srcVocab = $model['src_vocab'];
        $tgtIvocab = $model['tgt_ivocab'];
        $hiddenDim = (int) $model['hidden_dim'];
        $w = $model['weights'];

        $srcIds = [];
        $oovTokens = [];
        foreach ($tokens as $tok) {
            if (isset($srcVocab[$tok])) {
                $srcIds[] = (int) $srcVocab[$tok];
            } else {
                $srcIds[] = self::UNK_IDX;
                $oovTokens[] = $tok;
            }
        }
        $srcIds[] = self::EOS_IDX;

        // 1. Encoder LSTM Forward Pass
        $h = array_fill(0, $hiddenDim, 0.0);
        $c = array_fill(0, $hiddenDim, 0.0);
        $encoderOutputs = [];

        foreach ($srcIds as $id) {
            $emb = $w['enc_emb'][$id];
            [$h, $c] = $this->lstmStep(
                $emb,
                $h,
                $c,
                $w['enc_w_ih'],
                $w['enc_w_hh'],
                $w['enc_b_ih'],
                $w['enc_b_hh'],
                $hiddenDim
            );
            $encoderOutputs[] = $h;
        }

        // 2. Decoder LSTM + Luong Dot-Product Attention
        $maxLen = min(36, max(12, count($tokens) * 2 + 8));
        $inputTok = self::SOS_IDX;
        $predTokens = [];
        $tokenProbs = [];
        $attnRows = [];
        $srcTokensWithEos = array_merge($tokens, ['<eos>']);

        for ($step = 0; $step < $maxLen; $step++) {
            $emb = $w['dec_emb'][$inputTok];
            [$h, $c] = $this->lstmStep(
                $emb,
                $h,
                $c,
                $w['dec_w_ih'],
                $w['dec_w_hh'],
                $w['dec_b_ih'],
                $w['dec_b_hh'],
                $hiddenDim
            );

            // Luong dot-product attention scores
            $scores = [];
            foreach ($encoderOutputs as $encH) {
                $scores[] = $this->dot($h, $encH);
            }
            $attnWeights = $this->softmax($scores);

            // Context vector = sum_s alpha_{t,s} * h_enc_s
            $context = array_fill(0, $hiddenDim, 0.0);
            foreach ($encoderOutputs as $sIdx => $encH) {
                $alpha = $attnWeights[$sIdx];
                for ($d = 0; $d < $hiddenDim; $d++) {
                    $context[$d] += $alpha * $encH[$d];
                }
            }

            // Attentional hidden state: tanh(W_c [context; h] + b_c)
            $concat = array_merge($context, $h);
            $combined = [];
            $attnW = $w['attn_w'];
            $attnB = $w['attn_b'];
            for ($i = 0; $i < $hiddenDim; $i++) {
                $combined[] = tanh($this->dot($attnW[$i], $concat) + $attnB[$i]);
            }

            // Output projection + softmax
            $outW = $w['out_w'];
            $outB = $w['out_b'];
            $vocabSize = count($outB);
            $logits = [];
            for ($v = 0; $v < $vocabSize; $v++) {
                $logits[] = $this->dot($outW[$v], $combined) + $outB[$v];
            }
            $probs = $this->softmax($logits);

            // Greedy Argmax
            $bestId = 0;
            $bestProb = -1.0;
            foreach ($probs as $id => $p) {
                if ($p > $bestProb) {
                    $bestProb = $p;
                    $bestId = $id;
                }
            }

            if ($bestId === self::EOS_IDX) {
                break;
            }

            $attnRows[] = array_map(static fn (float $v): float => round($v, 3), $attnWeights);

            $word = $tgtIvocab[$bestId] ?? '<unk>';
            if ($word === '<unk>') {
                // Copy highest-attended source token as fallback for proper nouns/numbers
                $maxAttnIdx = array_keys($attnWeights, max($attnWeights))[0] ?? 0;
                $word = $srcTokensWithEos[$maxAttnIdx] ?? 'unk';
                if ($word === '<eos>') {
                    $word = $tokens[0] ?? '';
                }
            }

            $predTokens[] = $word;
            $tokenProbs[] = $bestProb;
            $inputTok = $bestId;
        }

        // Penalize confidence slightly if OOV tokens existed
        $meanProb = !empty($tokenProbs) ? (array_sum($tokenProbs) / count($tokenProbs)) : 0.0;
        $oovRatio = count($tokens) > 0 ? (count($oovTokens) / count($tokens)) : 0.0;
        $confidence = max(0.0, min(99.9, ($meanProb * 100.0) * (1.0 - 0.35 * $oovRatio)));

        return [
            'source_tokens' => $tokens,
            'target_tokens' => $predTokens,
            'oov_tokens' => $oovTokens,
            'confidence' => round($confidence, 1),
            'attention_weights' => $attnRows,
        ];
    }

    private function lstmStep(
        array $x,
        array $hPrev,
        array $cPrev,
        array $wIh,
        array $wHh,
        array $bIh,
        array $bHh,
        int $hiddenDim
    ): array {
        $gateCount = $hiddenDim * 4;
        $gates = [];

        for ($g = 0; $g < $gateCount; $g++) {
            $gates[$g] = $this->dot($wIh[$g], $x) + $bIh[$g] + $this->dot($wHh[$g], $hPrev) + $bHh[$g];
        }

        $cNext = [];
        $hNext = [];

        for ($d = 0; $d < $hiddenDim; $d++) {
            $i = $this->sigmoid($gates[$d]);                      // Input gate
            $f = $this->sigmoid($gates[$hiddenDim + $d]);         // Forget gate
            $gCand = tanh($gates[$hiddenDim * 2 + $d]);           // Cell gate
            $o = $this->sigmoid($gates[$hiddenDim * 3 + $d]);     // Output gate

            $cVal = ($f * $cPrev[$d]) + ($i * $gCand);
            $cNext[$d] = $cVal;
            $hNext[$d] = $o * tanh($cVal);
        }

        return [$hNext, $cNext];
    }

    private function dot(array $a, array $b): float
    {
        $sum = 0.0;
        $n = count($a);
        for ($i = 0; $i < $n; $i++) {
            $sum += $a[$i] * $b[$i];
        }
        return $sum;
    }

    private function sigmoid(float $x): float
    {
        if ($x >= 0.0) {
            $z = exp(-$x);
            return 1.0 / (1.0 + $z);
        }
        $z = exp($x);
        return $z / (1.0 + $z);
    }

    private function softmax(array $logits): array
    {
        $maxVal = max($logits);
        $exps = [];
        $sum = 0.0;
        foreach ($logits as $v) {
            $e = exp($v - $maxVal);
            $exps[] = $e;
            $sum += $e;
        }
        if ($sum <= 0.0) {
            $count = count($logits);
            return $count > 0 ? array_fill(0, $count, 1.0 / $count) : [];
        }
        foreach ($exps as $k => $e) {
            $exps[$k] = $e / $sum;
        }
        return $exps;
    }
}
