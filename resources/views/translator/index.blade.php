<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>Penerjemah Inggris ↔ Indonesia Mengunakan LSTM</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="{{ asset('css/translator.css') }}">
</head>
<body>
    <!-- Topbar -->
    <header class="topbar">
        <div class="topbar-inner">
            <a href="{{ route('translator.index') }}" class="brand">
                <div class="brand-icon" aria-hidden="true">
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M5 8l6 6"/><path d="M4 14l6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/>
                        <path d="M22 22l-5-10-5 10"/><path d="M14 18h6"/>
                    </svg>
                </div>
                <div>
                    <h1 class="brand-title">Website Translate Mengunakan LSTM</h1>
                    
                </div>
            </a>

            <div class="topbar-actions">
                @if($modelInfo['ready'] ?? false)
                    <span class="status-pill" title="Bobot LSTM">
                        <span class="status-dot"></span>
                        Model LSTM Aktif (EN ↔ ID)
                    </span>
                @else
                    <span class="status-pill offline">
                        <span class="status-dot"></span>
                        Model Belum Dilatih
                    </span>
                @endif

                <button type="button" class="btn btn-outline" id="openModelModalBtn">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
                    </svg>
                    Arsitektur &amp; Metrik Model
                </button>
            </div>
        </div>
    </header>

    <main class="container">
        <!-- Main Translator Box -->
        <section class="translator-card" aria-label="Area Penerjemahan">
            <!-- Language Header -->
            <div class="lang-bar">
                <div class="lang-pill">
                    <span class="lang-badge" id="srcLangBadge">
                        <span class="lang-code" id="srcLangCode">EN</span>
                        <span id="srcLangName">Bahasa Inggris</span>
                    </span>
                </div>

                <button type="button" class="swap-btn" id="swapLangBtn" title="Tukar bahasa (Inggris ↔ Indonesia)" aria-label="Tukar arah bahasa">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M7 16V4m0 0L3 8m4-4l4 4"/><path d="M17 8v12m0 0l4-4m-4 4l-4-4"/>
                    </svg>
                </button>

                <div class="lang-pill right">
                    <span class="lang-badge" id="tgtLangBadge">
                        <span class="lang-code" id="tgtLangCode">ID</span>
                        <span id="tgtLangName">Bahasa Indonesia</span>
                    </span>
                </div>
            </div>

            <!-- Source & Target Panels -->
            <div class="panels-grid">
                <!-- Source -->
                <div class="panel panel-source">
                    <div class="panel-body">
                        <textarea
                            id="sourceText"
                            class="source-textarea"
                            maxlength="1000"
                            placeholder="Ketik atau tempel kalimat Bahasa Inggris di sini..."
                            aria-label="Teks sumber"
                        ></textarea>
                    </div>
                    <div class="panel-footer">
                        <div class="panel-tools">
                            <button type="button" class="btn btn-ghost btn-icon" id="speakSourceBtn" title="Dengarkan teks sumber">
                                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>
                                </svg>
                            </button>
                            <button type="button" class="btn btn-ghost btn-icon" id="micBtn" title="Input suara (jika didukung browser)">
                                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/>
                                </svg>
                            </button>
                            <button type="button" class="btn btn-ghost btn-icon" id="clearBtn" title="Hapus teks">
                                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
                                </svg>
                            </button>
                        </div>
                        <span class="char-count" id="charCount">0 / 1000</span>
                    </div>
                </div>

                <!-- Target -->
                <div class="panel panel-target">
                    <div class="panel-body">
                        <div id="targetLoading" style="display:none;">
                            <div class="shimmer" style="width: 82%;"></div>
                            <div class="shimmer" style="width: 58%;"></div>
                        </div>
                        <div id="targetOutput" class="target-output target-placeholder">Hasil terjemahan LSTM akan muncul di sini...</div>
                    </div>
                    <div class="panel-footer">
                        <div class="panel-tools">
                            <button type="button" class="btn btn-ghost btn-icon" id="speakTargetBtn" title="Dengarkan hasil terjemahan">
                                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>
                                </svg>
                            </button>
                            <button type="button" class="btn btn-ghost btn-icon" id="copyBtn" title="Salin terjemahan">
                                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
                                </svg>
                            </button>
                        </div>
                        <div class="metrics-inline" id="outputMetrics" style="display:none;">
                            <span class="metric-chip high" id="confidenceBadge">Confidence: 0%</span>
                            <span class="metric-chip" id="latencyBadge">0 ms</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Action Strip -->
            <div class="action-strip">
                <label class="toggle-label">
                    <input type="checkbox" id="autoTranslateToggle" checked>
                    Terjemahkan otomatis saat mengetik
                </label>

                <div style="display:flex; align-items:center; gap:0.75rem;">
                    <span class="kbd" title="Pintasan keyboard">Ctrl + Enter</span>
                    <button type="button" class="btn btn-primary" id="translateBtn">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
                            <path d="M5 12h14"/><path d="M12 5l7 7-7 7"/>
                        </svg>
                        Terjemahkan
                    </button>
                </div>
            </div>
        </section>

        <!-- Quick Examples -->
        <section class="examples-section" aria-label="Contoh Kalimat Cepat">
            <h2 class="section-label">Coba Contoh Kalimat</h2>
            <div class="examples-list" id="examplesList"></div>
        </section>

        <!-- Lower Grid: Neural Inspector + History -->
        <div class="lower-grid">
            <!-- Neural Inspector -->
            <section class="card" aria-label="Inspeksi Jaringan Saraf LSTM">
                <div class="card-header">
                    <h2 class="card-title">
                        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#4f46e5" stroke-width="2">
                            <rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/>
                            <line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/>
                            <line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/>
                            <line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/>
                            <line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/>
                        </svg>
                        Analisis Neural LSTM &amp; Attention
                    </h2>
                    <span class="metric-chip" id="tokenSummaryChip">Menunggu input</span>
                </div>
                <div class="card-body" id="neuralInspectorBody">
                    <div class="empty-state">
                        Masukkan teks atau klik contoh kalimat untuk melihat tokenisasi Encoder–Decoder serta peta bobot <strong>Luong Attention</strong> antar kata.
                    </div>
                </div>
            </section>

            <!-- Translation History -->
            <section class="card" aria-label="Riwayat Terjemahan">
                <div class="card-header">
                    <h2 class="card-title">
                        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#4f46e5" stroke-width="2">
                            <circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>
                        </svg>
                        Riwayat
                    </h2>
                    <div style="display:flex; align-items:center; gap:0.5rem;">
                        <div class="tab-group">
                            <button type="button" class="tab-btn active" data-filter="all">Semua</button>
                            <button type="button" class="tab-btn" data-filter="favorites">Favorit</button>
                        </div>
                        <button type="button" class="btn btn-ghost" id="clearHistoryBtn" title="Hapus riwayat non-favorit" style="font-size:0.75rem;">
                            Bersihkan
                        </button>
                    </div>
                </div>
                <div class="card-body">
                    <div class="history-list" id="historyList">
                        @forelse($histories as $item)
                            <div class="history-item" data-id="{{ $item->id }}" data-direction="{{ $item->direction }}" data-source="{{ e($item->source_text) }}">
                                <div class="history-meta">
                                    <div style="display:flex; align-items:center; gap:0.4rem;">
                                        <span class="dir-tag">{{ $item->direction === 'en2id' ? 'EN → ID' : 'ID → EN' }}</span>
                                        <span style="font-size:0.72rem; color:#64748b;">{{ number_format($item->confidence, 1) }}%</span>
                                    </div>
                                    <div style="display:flex; align-items:center; gap:0.2rem;">
                                        <button type="button" class="btn btn-ghost btn-icon fav-btn" data-id="{{ $item->id }}" title="Tandai favorit" style="color: {{ $item->is_favorite ? '#f59e0b' : '#94a3b8' }};">★</button>
                                        <button type="button" class="btn btn-ghost btn-icon del-btn" data-id="{{ $item->id }}" title="Hapus item">×</button>
                                    </div>
                                </div>
                                <p class="history-src">{{ $item->source_text }}</p>
                                <p class="history-tgt">{{ $item->translated_text }}</p>
                            </div>
                        @empty
                            <div class="empty-state">Belum ada riwayat terjemahan.</div>
                        @endforelse
                    </div>
                </div>
            </section>
        </div>
    </main>

    <!-- Model Architecture & Metrics Modal -->
    <div class="modal-backdrop" id="modelModal" role="dialog" aria-modal="true" aria-labelledby="modelModalTitle">
        <div class="modal-dialog">
            <div class="modal-header">
                <div>
                    <h3 id="modelModalTitle" style="margin:0; font-size:1.05rem;">Arsitektur &amp; Telemetri Model Deep Learning</h3>
                    <p style="margin:0.15rem 0 0; font-size:0.8rem; color:#64748b;">{{ $modelInfo['architecture'] ?? '' }}</p>
                </div>
                <button type="button" class="btn btn-ghost btn-icon" id="closeModelModalBtn" aria-label="Tutup modal">✕</button>
            </div>
            <div class="modal-body" id="modelModalBody">
                <div class="arch-flow">
                    <span class="arch-box">Input Tokens</span> →
                    <span class="arch-box">Embedding (64d)</span> →
                    <span class="arch-box">Encoder LSTM (128h)</span> →
                    <span class="arch-box">Luong Dot Attention</span> →
                    <span class="arch-box">Decoder LSTM (128h)</span> →
                    <span class="arch-box">Linear + Softmax</span>
                </div>

                @if(($modelInfo['ready'] ?? false) && isset($modelInfo['directions']))
                    <div class="stats-grid">
                        @foreach(['en2id' => 'Model Inggris → Indonesia', 'id2en' => 'Model Indonesia → Inggris'] as $key => $label)
                            @php $d = $modelInfo['directions'][$key]; $m = $d['metrics']; @endphp
                            <div class="stat-card">
                                <h4>{{ $label }}</h4>
                                <div class="stat-row"><span>Algoritma Latih</span><strong>BPTT + Adam</strong></div>
                                <div class="stat-row"><span>Pasangan Kalimat</span><strong>{{ number_format($m['corpus_pairs']) }}</strong></div>
                                <div class="stat-row"><span>Kosakata (Src / Tgt)</span><strong>{{ $d['src_vocab_size'] }} / {{ $d['tgt_vocab_size'] }}</strong></div>
                                <div class="stat-row"><span>Total Parameter</span><strong>{{ number_format($m['total_parameters']) }}</strong></div>
                                <div class="stat-row"><span>Epoch / Durasi</span><strong>{{ $m['epochs'] }} ({{ $m['training_seconds'] }}s)</strong></div>
                                <div class="stat-row"><span>Final Loss / Perplexity</span><strong>{{ $m['final_loss'] }} / {{ $m['final_perplexity'] }}</strong></div>
                                <div class="stat-row"><span>Akurasi Token (Train / Val)</span><strong>{{ $m['train_token_acc'] }}% / {{ $m['val_token_acc'] }}%</strong></div>
                                <div class="stat-row"><span>Exact Match Validasi</span><strong>{{ $m['val_exact_match'] }}%</strong></div>
                            </div>
                        @endforeach
                    </div>

                    <div class="stat-card">
                        <h4>Kurva Training Loss per Epoch (EN→ID &amp; ID→EN)</h4>
                        <div id="lossChartContainer" style="width:100%; overflow-x:auto;"></div>
                    </div>
                @else
                    <div class="empty-state">Model LSTM belum ditemukan di <code>storage/app/models/lstm_nmt.json</code>.</div>
                @endif
            </div>
        </div>
    </div>

    <div class="toast" id="toast"></div>

    <script>
        const EXAMPLES = @json($examples);
        const MODEL_INFO = @json($modelInfo);
        const CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]').getAttribute('content');

        let direction = 'en2id';
        let historyFilter = 'all';
        let debounceTimer = null;
        let currentTranslation = '';

        const el = {
            srcLangCode: document.getElementById('srcLangCode'),
            srcLangName: document.getElementById('srcLangName'),
            tgtLangCode: document.getElementById('tgtLangCode'),
            tgtLangName: document.getElementById('tgtLangName'),
            swapLangBtn: document.getElementById('swapLangBtn'),
            sourceText: document.getElementById('sourceText'),
            targetOutput: document.getElementById('targetOutput'),
            targetLoading: document.getElementById('targetLoading'),
            charCount: document.getElementById('charCount'),
            translateBtn: document.getElementById('translateBtn'),
            autoTranslateToggle: document.getElementById('autoTranslateToggle'),
            clearBtn: document.getElementById('clearBtn'),
            copyBtn: document.getElementById('copyBtn'),
            speakSourceBtn: document.getElementById('speakSourceBtn'),
            speakTargetBtn: document.getElementById('speakTargetBtn'),
            micBtn: document.getElementById('micBtn'),
            outputMetrics: document.getElementById('outputMetrics'),
            confidenceBadge: document.getElementById('confidenceBadge'),
            latencyBadge: document.getElementById('latencyBadge'),
            examplesList: document.getElementById('examplesList'),
            neuralInspectorBody: document.getElementById('neuralInspectorBody'),
            tokenSummaryChip: document.getElementById('tokenSummaryChip'),
            historyList: document.getElementById('historyList'),
            clearHistoryBtn: document.getElementById('clearHistoryBtn'),
            modelModal: document.getElementById('modelModal'),
            openModelModalBtn: document.getElementById('openModelModalBtn'),
            closeModelModalBtn: document.getElementById('closeModelModalBtn'),
            lossChartContainer: document.getElementById('lossChartContainer'),
            toast: document.getElementById('toast'),
        };

        function showToast(msg) {
            el.toast.textContent = msg;
            el.toast.classList.add('show');
            setTimeout(() => el.toast.classList.remove('show'), 2200);
        }

        function escapeHtml(str) {
            return String(str)
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#039;');
        }

        function updateDirectionUI() {
            if (direction === 'en2id') {
                el.srcLangCode.textContent = 'EN';
                el.srcLangName.textContent = 'Bahasa Inggris';
                el.tgtLangCode.textContent = 'ID';
                el.tgtLangName.textContent = 'Bahasa Indonesia';
                el.sourceText.placeholder = 'Ketik atau tempel kalimat Bahasa Inggris di sini...';
            } else {
                el.srcLangCode.textContent = 'ID';
                el.srcLangName.textContent = 'Bahasa Indonesia';
                el.tgtLangCode.textContent = 'EN';
                el.tgtLangName.textContent = 'Bahasa Inggris';
                el.sourceText.placeholder = 'Ketik atau tempel kalimat Bahasa Indonesia di sini...';
            }
            renderExamples();
        }

        function renderExamples() {
            const items = EXAMPLES[direction] || [];
            el.examplesList.innerHTML = items.map(txt =>
                `<button type="button" class="example-chip">${escapeHtml(txt)}</button>`
            ).join('');

            el.examplesList.querySelectorAll('.example-chip').forEach((btn, idx) => {
                btn.addEventListener('click', () => {
                    el.sourceText.value = items[idx];
                    updateCharCount();
                    runTranslation();
                });
            });
        }

        function updateCharCount() {
            el.charCount.textContent = `${el.sourceText.value.length} / 1000`;
        }

        async function runTranslation() {
            const text = el.sourceText.value.trim();
            if (!text) {
                resetOutput();
                return;
            }

            el.translateBtn.disabled = true;
            el.targetLoading.style.display = 'block';
            el.targetOutput.style.display = 'none';

            try {
                const res = await fetch('/api/translate', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Accept': 'application/json',
                        'X-CSRF-TOKEN': CSRF_TOKEN,
                    },
                    body: JSON.stringify({ text, direction }),
                });
                const data = await res.json();

                if (!res.ok || !data.ok) {
                    throw new Error(data.message || 'Gagal menerjemahkan teks.');
                }

                const r = data.result;
                currentTranslation = r.translated_text || '';
                el.targetOutput.textContent = currentTranslation || '(Tidak ada output)';
                el.targetOutput.classList.remove('target-placeholder');

                el.outputMetrics.style.display = 'flex';
                el.confidenceBadge.textContent = `Confidence: ${r.confidence}%`;
                el.confidenceBadge.className = 'metric-chip ' + (r.confidence >= 80 ? 'high' : 'warn');
                el.latencyBadge.textContent = `${r.latency_ms} ms`;

                renderNeuralInspector(r);
                loadHistory();
            } catch (err) {
                el.targetOutput.textContent = err.message;
                el.targetOutput.classList.remove('target-placeholder');
                showToast(err.message);
            } finally {
                el.translateBtn.disabled = false;
                el.targetLoading.style.display = 'none';
                el.targetOutput.style.display = 'block';
            }
        }

        function resetOutput() {
            currentTranslation = '';
            el.targetOutput.textContent = 'Hasil terjemahan LSTM akan muncul di sini...';
            el.targetOutput.classList.add('target-placeholder');
            el.outputMetrics.style.display = 'none';
            el.tokenSummaryChip.textContent = 'Menunggu input';
            el.neuralInspectorBody.innerHTML = `<div class="empty-state">Masukkan teks atau klik contoh kalimat untuk melihat tokenisasi Encoder–Decoder serta peta bobot <strong>Luong Attention</strong> antar kata.</div>`;
        }

        function renderNeuralInspector(r) {
            const oovSet = new Set(r.oov_tokens || []);
            const srcCount = (r.source_tokens || []).length;
            const tgtCount = (r.target_tokens || []).length;
            el.tokenSummaryChip.textContent = `${srcCount} → ${tgtCount} token`;

            let html = `
                <div class="token-group">
                    <div class="token-group-title">Token Input Encoder (${srcCount})</div>
                    <div class="token-pills">
                        ${(r.source_tokens || []).map(t => `<span class="token-pill ${oovSet.has(t) ? 'oov' : ''}" title="${oovSet.has(t) ? 'Di luar kosakata pelatihan (OOV)' : 'Token dikenal'}">${escapeHtml(t)}</span>`).join('')}
                    </div>
                </div>
                <div class="token-group">
                    <div class="token-group-title">Token Output Decoder (${tgtCount})</div>
                    <div class="token-pills">
                        ${(r.target_tokens || []).map(t => `<span class="token-pill tgt">${escapeHtml(t)}</span>`).join('')}
                    </div>
                </div>
            `;

            if (oovSet.size > 0) {
                html += `<p style="font-size:0.78rem; color:#b45309; background:#fffbeb; border:1px solid #fde68a; padding:0.5rem 0.7rem; border-radius:8px; margin:0 0 0.9rem;">
                    Kata di luar kosakata latih (OOV): <strong>${Array.from(oovSet).map(escapeHtml).join(', ')}</strong>. Disalin menggunakan mekanisme attention tertinggi.
                </p>`;
            }

            const attn = r.attention_matrix;
            if (attn && attn.weights && attn.weights.length > 0) {
                html += `
                    <div class="token-group" style="margin-bottom:0;">
                        <div class="token-group-title">Peta Bobot Luong Attention (Kalimat Pertama)</div>
                        <div class="attention-wrap">
                            <table class="attention-table">
                                <thead>
                                    <tr>
                                        <th>Target \\ Sumber</th>
                                        ${attn.source_tokens.map(s => `<th>${escapeHtml(s)}</th>`).join('')}
                                    </tr>
                                </thead>
                                <tbody>
                                    ${attn.target_tokens.map((tTok, rIdx) => {
                                        const row = attn.weights[rIdx] || [];
                                        return `<tr>
                                            <th class="row-head">${escapeHtml(tTok)}</th>
                                            ${row.map(val => {
                                                const alpha = Math.min(0.9, Math.max(0.04, val)).toFixed(2);
                                                const txtColor = val > 0.45 ? '#ffffff' : '#1e293b';
                                                return `<td class="attn-cell" style="background: rgba(79, 70, 229, ${alpha}); color:${txtColor};" title="Bobot attention: ${val}">${val.toFixed(2)}</td>`;
                                            }).join('')}
                                        </tr>`;
                                    }).join('')}
                                </tbody>
                            </table>
                        </div>
                    </div>
                `;
            }

            el.neuralInspectorBody.innerHTML = html;
        }

        async function loadHistory() {
            const url = historyFilter === 'favorites' ? '/api/history?favorites=1' : '/api/history';
            const res = await fetch(url, { headers: { 'Accept': 'application/json' } });
            const data = await res.json();
            if (!data.ok) return;

            const items = data.items || [];
            if (items.length === 0) {
                el.historyList.innerHTML = `<div class="empty-state">${historyFilter === 'favorites' ? 'Belum ada terjemahan favorit.' : 'Belum ada riwayat terjemahan.'}</div>`;
                return;
            }

            el.historyList.innerHTML = items.map(item => `
                <div class="history-item" data-id="${item.id}" data-direction="${item.direction}" data-source="${escapeHtml(item.source_text)}">
                    <div class="history-meta">
                        <div style="display:flex; align-items:center; gap:0.4rem;">
                            <span class="dir-tag">${item.direction === 'en2id' ? 'EN → ID' : 'ID → EN'}</span>
                            <span style="font-size:0.72rem; color:#64748b;">${Number(item.confidence).toFixed(1)}%</span>
                        </div>
                        <div style="display:flex; align-items:center; gap:0.2rem;">
                            <button type="button" class="btn btn-ghost btn-icon fav-btn" data-id="${item.id}" title="Tandai favorit" style="color:${item.is_favorite ? '#f59e0b' : '#94a3b8'};">★</button>
                            <button type="button" class="btn btn-ghost btn-icon del-btn" data-id="${item.id}" title="Hapus item">×</button>
                        </div>
                    </div>
                    <p class="history-src">${escapeHtml(item.source_text)}</p>
                    <p class="history-tgt">${escapeHtml(item.translated_text)}</p>
                </div>
            `).join('');
        }

        // Event Listeners
        el.swapLangBtn.addEventListener('click', () => {
            direction = direction === 'en2id' ? 'id2en' : 'en2id';
            if (currentTranslation) {
                el.sourceText.value = currentTranslation;
                updateCharCount();
            }
            updateDirectionUI();
            if (el.sourceText.value.trim()) {
                runTranslation();
            }
        });

        el.sourceText.addEventListener('input', () => {
            updateCharCount();
            if (!el.sourceText.value.trim()) {
                clearTimeout(debounceTimer);
                resetOutput();
                return;
            }
            if (el.autoTranslateToggle.checked) {
                clearTimeout(debounceTimer);
                debounceTimer = setTimeout(runTranslation, 450);
            }
        });

        el.sourceText.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                e.preventDefault();
                clearTimeout(debounceTimer);
                runTranslation();
            }
        });

        el.translateBtn.addEventListener('click', () => {
            clearTimeout(debounceTimer);
            runTranslation();
        });

        el.clearBtn.addEventListener('click', () => {
            el.sourceText.value = '';
            updateCharCount();
            resetOutput();
            el.sourceText.focus();
        });

        el.copyBtn.addEventListener('click', async () => {
            if (!currentTranslation) return;
            await navigator.clipboard.writeText(currentTranslation);
            showToast('Terjemahan disalin ke clipboard');
        });

        function speakText(text, lang) {
            if (!text || !('speechSynthesis' in window)) {
                showToast('Fitur suara tidak tersedia di browser ini');
                return;
            }
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(text);
            utter.lang = lang;
            window.speechSynthesis.speak(utter);
        }

        el.speakSourceBtn.addEventListener('click', () => {
            speakText(el.sourceText.value.trim(), direction === 'en2id' ? 'en-US' : 'id-ID');
        });

        el.speakTargetBtn.addEventListener('click', () => {
            speakText(currentTranslation, direction === 'en2id' ? 'id-ID' : 'en-US');
        });

        el.micBtn.addEventListener('click', () => {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRecognition) {
                showToast('Pengenalan suara tidak didukung di browser ini');
                return;
            }
            const rec = new SpeechRecognition();
            rec.lang = direction === 'en2id' ? 'en-US' : 'id-ID';
            rec.interimResults = false;
            rec.onresult = (event) => {
                el.sourceText.value = event.results[0][0].transcript;
                updateCharCount();
                runTranslation();
            };
            rec.onerror = () => showToast('Gagal menangkap suara');
            rec.start();
            showToast('Mendengarkan...');
        });

        // History interactions
        el.historyList.addEventListener('click', async (e) => {
            const favBtn = e.target.closest('.fav-btn');
            if (favBtn) {
                e.stopPropagation();
                await fetch(`/api/history/${favBtn.dataset.id}/favorite`, {
                    method: 'PATCH',
                    headers: { 'X-CSRF-TOKEN': CSRF_TOKEN, 'Accept': 'application/json' },
                });
                loadHistory();
                return;
            }

            const delBtn = e.target.closest('.del-btn');
            if (delBtn) {
                e.stopPropagation();
                await fetch(`/api/history/${delBtn.dataset.id}`, {
                    method: 'DELETE',
                    headers: { 'X-CSRF-TOKEN': CSRF_TOKEN, 'Accept': 'application/json' },
                });
                loadHistory();
                return;
            }

            const item = e.target.closest('.history-item');
            if (item) {
                direction = item.dataset.direction;
                updateDirectionUI();
                el.sourceText.value = item.dataset.source;
                updateCharCount();
                runTranslation();
            }
        });

        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                historyFilter = btn.dataset.filter;
                loadHistory();
            });
        });

        el.clearHistoryBtn.addEventListener('click', async () => {
            await fetch('/api/history', {
                method: 'DELETE',
                headers: { 'X-CSRF-TOKEN': CSRF_TOKEN, 'Accept': 'application/json' },
            });
            loadHistory();
            showToast('Riwayat non-favorit dibersihkan');
        });

        // Modal & SVG Loss Chart
        el.openModelModalBtn.addEventListener('click', () => {
            el.modelModal.classList.add('open');
            renderLossChart();
        });
        el.closeModelModalBtn.addEventListener('click', () => el.modelModal.classList.remove('open'));
        el.modelModal.addEventListener('click', (e) => {
            if (e.target === el.modelModal) el.modelModal.classList.remove('open');
        });

        function renderLossChart() {
            if (!el.lossChartContainer || !MODEL_INFO.ready || !MODEL_INFO.directions) return;
            const hEn = MODEL_INFO.directions.en2id.metrics.history || [];
            const hId = MODEL_INFO.directions.id2en.metrics.history || [];
            if (hEn.length === 0) return;

            const w = 640, h = 190, padL = 42, padR = 20, padT = 18, padB = 28;
            const plotW = w - padL - padR;
            const plotH = h - padT - padB;
            const maxLoss = Math.max(...hEn.map(p => p.loss), ...hId.map(p => p.loss), 0.5);
            const maxEpoch = Math.max(...hEn.map(p => p.epoch), 1);

            const toPts = (arr) => arr.map(p => {
                const x = padL + ((p.epoch - 1) / Math.max(1, maxEpoch - 1)) * plotW;
                const y = padT + (1 - p.loss / maxLoss) * plotH;
                return `${x.toFixed(1)},${y.toFixed(1)}`;
            }).join(' ');

            el.lossChartContainer.innerHTML = `
                <svg viewBox="0 0 ${w} ${h}" style="width:100%; max-width:${w}px; height:auto; display:block;">
                    <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${h - padB}" stroke="#cbd5e1" stroke-width="1"/>
                    <line x1="${padL}" y1="${h - padB}" x2="${w - padR}" y2="${h - padB}" stroke="#cbd5e1" stroke-width="1"/>
                    <text x="${padL - 6}" y="${padT + 8}" text-anchor="end" font-size="10" fill="#64748b">${maxLoss.toFixed(1)}</text>
                    <text x="${padL - 6}" y="${h - padB}" text-anchor="end" font-size="10" fill="#64748b">0.0</text>
                    <text x="${padL}" y="${h - 8}" font-size="10" fill="#64748b">Epoch 1</text>
                    <text x="${w - padR}" y="${h - 8}" text-anchor="end" font-size="10" fill="#64748b">Epoch ${maxEpoch}</text>
                    <polyline fill="none" stroke="#4f46e5" stroke-width="2.5" points="${toPts(hEn)}"/>
                    <polyline fill="none" stroke="#059669" stroke-width="2.5" stroke-dasharray="5,3" points="${toPts(hId)}"/>
                    <rect x="${w - 175}" y="12" width="12" height="3" fill="#4f46e5"/><text x="${w - 158}" y="17" font-size="11" fill="#334155">EN → ID Loss</text>
                    <rect x="${w - 175}" y="28" width="12" height="3" fill="#059669"/><text x="${w - 158}" y="33" font-size="11" fill="#334155">ID → EN Loss</text>
                </svg>
            `;
        }

        // Init
        updateDirectionUI();
    </script>
</body>
</html>
