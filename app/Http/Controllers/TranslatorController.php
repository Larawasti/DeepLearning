<?php

namespace App\Http\Controllers;

use App\Models\TranslationHistory;
use App\Services\DeepLearning\LstmTranslatorService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class TranslatorController extends Controller
{
    public function __construct(
        private readonly LstmTranslatorService $translator
    ) {
    }

    public function index(): View
    {
        $modelInfo = $this->translator->getModelInfo();
        $histories = TranslationHistory::query()
            ->orderByDesc('is_favorite')
            ->orderByDesc('id')
            ->limit(20)
            ->get();

        $examples = [
            'en2id' => [
                'Good morning! How are you today?',
                'This website translates English to Indonesian.',
                'Deep learning is a branch of artificial intelligence.',
                'I am studying computer science at the university.',
                'My friend wants to buy a new book in the library.',
                'LSTM can remember long term context.',
            ],
            'id2en' => [
                'Selamat pagi! Apa kabar hari ini?',
                'Aplikasi ini menggunakan jaringan saraf tiruan.',
                'Saya sedang belajar ilmu komputer di universitas.',
                'Ibu saya memasak makanan lezat di dapur.',
                'Guru menjelaskan pelajaran dengan jelas.',
                'Penerjemahan mesin menghubungkan orang di seluruh dunia.',
            ],
        ];

        return view('translator.index', [
            'modelInfo' => $modelInfo,
            'histories' => $histories,
            'examples' => $examples,
        ]);
    }

    public function translate(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'text' => ['required', 'string', 'min:1', 'max:1000'],
            'direction' => ['required', 'in:en2id,id2en'],
        ], [
            'text.required' => 'Teks sumber tidak boleh kosong.',
            'text.max' => 'Panjang teks maksimal 1.000 karakter.',
            'direction.in' => 'Arah terjemahan harus en2id atau id2en.',
        ]);

        if (!$this->translator->isModelReady()) {
            return response()->json([
                'ok' => false,
                'message' => 'Model LSTM belum dilatih. Silakan jalankan python ml/train_lstm.py terlebih dahulu.',
            ], 503);
        }

        $result = $this->translator->translate($validated['text'], $validated['direction']);

        $history = TranslationHistory::create([
            'direction' => $validated['direction'],
            'source_text' => trim($validated['text']),
            'translated_text' => $result['translated_text'],
            'confidence' => $result['confidence'],
            'latency_ms' => $result['latency_ms'],
            'token_count' => count($result['source_tokens']),
            'oov_tokens' => $result['oov_tokens'],
            'attention_matrix' => $result['attention_matrix'],
            'is_favorite' => false,
        ]);

        return response()->json([
            'ok' => true,
            'result' => $result,
            'history' => $history,
        ]);
    }

    public function history(Request $request): JsonResponse
    {
        $query = TranslationHistory::query()
            ->orderByDesc('is_favorite')
            ->orderByDesc('id');

        if ($request->boolean('favorites')) {
            $query->where('is_favorite', true);
        }

        return response()->json([
            'ok' => true,
            'items' => $query->limit(25)->get(),
        ]);
    }

    public function toggleFavorite(TranslationHistory $history): JsonResponse
    {
        $history->is_favorite = !$history->is_favorite;
        $history->save();

        return response()->json([
            'ok' => true,
            'item' => $history,
        ]);
    }

    public function destroyHistory(TranslationHistory $history): JsonResponse
    {
        $history->delete();

        return response()->json(['ok' => true]);
    }

    public function clearHistory(Request $request): JsonResponse
    {
        if ($request->boolean('all')) {
            TranslationHistory::query()->delete();
        } else {
            TranslationHistory::query()->where('is_favorite', false)->delete();
        }

        return response()->json(['ok' => true]);
    }

    public function modelMetrics(): JsonResponse
    {
        return response()->json([
            'ok' => true,
            'model' => $this->translator->getModelInfo(),
        ]);
    }
}
