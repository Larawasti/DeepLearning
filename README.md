# NusaNeural Translate — Penerjemah Inggris ↔ Indonesia Berbasis Deep Learning (LSTM)

Aplikasi web berbasis **PHP 8.2 & Laravel 12** untuk menerjemahkan Bahasa Inggris ke Bahasa Indonesia dan sebaliknya menggunakan metode Deep Learning **Sequence-to-Sequence (Seq2Seq) LSTM Encoder–Decoder dengan Luong Dot-Product Attention**.

## Arsitektur Deep Learning

1. **Tokenisasi & Embedding**: Teks dinormalisasi, kontraksi diperluas (mis. `don't` → `do not`), lalu dipetakan ke vektor embedding berdimensi 64.
2. **Encoder LSTM**: Memproses urutan token sumber dan menghasilkan representasi konteks (*hidden state* & *cell state*, dimensi tersembunyi 128).
3. **Luong Dot-Product Attention**: Menghitung bobot atensi $\alpha_{t,s}$ antara *hidden state* decoder saat ini dan seluruh *hidden state* encoder untuk menangani penyusunan ulang kata (*word reordering*) antara Bahasa Inggris dan Bahasa Indonesia.
4. **Decoder LSTM & Softmax**: Menghasilkan token terjemahan satu per satu secara autoregresif hingga token `<eos>`.
5. **Pelatihan & Inferensi**:
   - **Pelatihan (`ml/train_lstm.py`)**: Dilatih dengan PyTorch menggunakan **Backpropagation Through Time (BPTT)**, *Teacher Forcing*, *Gradient Clipping*, dan optimizer **Adam** pada 1.933 pasangan kalimat paralel (`ml/corpus.json`).
   - **Inferensi (`app/Services/DeepLearning/LstmTranslatorService.php`)**: Bobot model diekspor ke `storage/app/models/lstm_nmt.json` dan dijalankan langsung secara *native* di PHP tanpa perlu *cold-start* Python di setiap request.

## Fitur Utama

- Penerjemahan dua arah **Bahasa Inggris ↔ Bahasa Indonesia** (`en2id` & `id2en`) dengan tombol tukar bahasa instan.
- Mode terjemah otomatis saat mengetik (*debounce*) maupun tombol manual (`Ctrl + Enter`).
- **Analisis Neural LSTM & Attention**: Menampilkan token input/output, deteksi token *Out-of-Vocabulary* (OOV), dan peta panas (*heatmap*) bobot Luong Attention.
- **Modal Arsitektur & Telemetri Model**: Menampilkan jumlah parameter, akurasi validasi, *loss*, *perplexity*, serta kurva *training loss* SVG per epoch.
- **Riwayat & Favorit** tersimpan di SQLite (`translation_histories`), lengkap dengan salin ke clipboard, *Text-to-Speech*, dan input suara (*Web Speech API*).

## Menjalankan Aplikasi

```bash
cd C:\Users\USER\.gemini\antigravity\scratch\neural-translate
php artisan serve
```

Lalu buka `http://127.0.0.1:8000` di browser.

## Melatih Ulang Model LSTM

```bash
python -u ml/train_lstm.py
```

## Menjalankan Pengujian

```bash
php artisan test --filter TranslatorTest
```
