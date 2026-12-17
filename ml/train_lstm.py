"""
Seq2Seq LSTM with Luong Attention & Backpropagation Through Time (BPTT)
Melatih model penerjemah dua arah (Inggris <-> Indonesia) menggunakan PyTorch,
lalu mengekspor bobot (weights) & statistik evaluasi ke storage Laravel agar bisa
dijalankan langsung oleh PHP tanpa perlu menjalankan Python saat aplikasi web aktif.
"""
# Skrip utama untuk melatih model LSTM menggunakan PyTorch, lalu menyimpan hasil bobotnya ke file JSON agar bisa dibaca oleh website.
# --- 1. IMPORT LIBRARY BAWAAN PYTHON & PYTORCH ---
import json       # Untuk membaca/menyimpan dataset dan mengekspor bobot model ke format JSON
import math       # Untuk menghitung nilai eksponensial (perplexity dari nilai loss)
import random     # Untuk mengacak urutan data dan menentukan probabilitas Teacher Forcing
import re         # Regular Expression: untuk membersihkan tanda baca dan memecah singkatan kata
import time       # Untuk mengukur durasi waktu pelatihan model dan mencatat waktu ekspor
from pathlib import Path  # Untuk mengatur lokasi/alamat folder penyimpanan file secara rapi

import torch                      # Library utama PyTorch untuk komputasi tensor & neural network
import torch.nn as nn             # Modul lapisan jaringan saraf (Embedding, LSTM, Linear, Loss)
import torch.nn.functional as F   # Fungsi aktivasi & matematika (seperti Softmax)
from torch.utils.data import DataLoader, Dataset  # Utilitas pembagian batch & pengelolaan dataset

# Mengimpor fungsi pembuat pasangan kalimat dataset dari file build_corpus.py
from build_corpus import generate_corpus


# --- 2. TOKEN KHUSUS & KAMUS SINGKATAN (CONTRACTIONS) ---
# Token khusus (special tokens) untuk menandai batas & kondisi kalimat:
PAD_IDX = 0   # <pad>: Pengisi kosong agar panjang semua kalimat dalam 1 batch seragam
SOS_IDX = 1   # <sos>: Start of Sentence (tanda mulai menyusun kalimat terjemahan)
EOS_IDX = 2   # <eos>: End of Sentence (tanda akhir kalimat / berhenti menerjemahkan)
UNK_IDX = 3   # <unk>: Unknown (pengganti jika ada kata baru yang tidak ada di kamus kosakata)
SPECIAL_TOKENS = ["<pad>", "<sos>", "<eos>", "<unk>"]

# Kamus untuk menguraikan singkatan bahasa Inggris menjadi bentuk lengkap sebelum dipecah per kata
CONTRACTIONS = {
    "i'm": "i am",
    "you're": "you are",
    "we're": "we are",
    "they're": "they are",
    "he's": "he is",
    "she's": "she is",
    "it's": "it is",
    "that's": "that is",
    "what's": "what is",
    "where's": "where is",
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "can't": "can not",
    "cannot": "can not",
    "won't": "will not",
    "i've": "i have",
    "i'll": "i will",
    "you'll": "you will",
    "we'll": "we will",
    "o'clock": "oclock",
}


# --- 3. FUNGSI PREPROCESSING TEKS & PEMBUATAN KAMUS KOSAKATA ---
def tokenize(text: str) -> list[str]:
    """Membersihkan teks dan memecah kalimat menjadi daftar potongan kata (token)."""
    text = text.lower().strip()  # Ubah semua huruf jadi kecil & hapus spasi berlebih di ujung
    for k, v in CONTRACTIONS.items():
        # Ganti kata singkatan (misal "i'm") menjadi bentuk utuh ("i am")
        text = re.sub(rf"\b{re.escape(k)}\b", v, text)
    # Hapus tanda baca/simbol selain huruf kecil a-z, angka 0-9, dan spasi
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    # Pecah kalimat berdasarkan spasi menjadi list kata
    return [t for t in text.split() if t]


def build_vocab(sentences: list[str]) -> dict[str, int]:
    """Membangun kamus pemetaan dari kata -> angka ID unik (contoh: 'book' -> 14)."""
    # Masukkan 4 token khusus di indeks awal (0, 1, 2, 3)
    vocab = {tok: idx for idx, tok in enumerate(SPECIAL_TOKENS)}
    counts: dict[str, int] = {}
    # Hitung kemunculan setiap kata di seluruh kalimat
    for s in sentences:
        for tok in tokenize(s):
            counts[tok] = counts.get(tok, 0) + 1
    # Urutkan kata secara alfabetis lalu beri nomor ID berurutan
    for tok in sorted(counts.keys()):
        if tok not in vocab:
            vocab[tok] = len(vocab)
    return vocab


def encode_sentence(text: str, vocab: dict[str, int], add_eos: bool = True) -> list[int]:
    """Mengubah kalimat teks menjadi deretan angka ID sesuai kamus vocab."""
    # Jika kata tidak ditemukan di kamus, otomatis diganti menjadi UNK_IDX (3)
    ids = [vocab.get(tok, UNK_IDX) for tok in tokenize(text)]
    if add_eos:
        ids.append(EOS_IDX)  # Tambahkan tanda akhir kalimat <eos>
    return ids


# --- 4. DATASET & PADDING BATCH ---
class ParallelDataset(Dataset):
    """Wadah dataset PyTorch yang menyimpan pasangan kalimat (Sumber, Target) dalam bentuk ID angka."""
    def __init__(self, pairs: list[tuple[str, str]], src_vocab: dict[str, int], tgt_vocab: dict[str, int]):
        self.samples = [
            (
                # Kalimat sumber diakhiri <eos>
                encode_sentence(src, src_vocab, add_eos=True),
                # Kalimat target diawali <sos> dan diakhiri <eos>
                [SOS_IDX] + encode_sentence(tgt, tgt_vocab, add_eos=True),
            )
            for src, tgt in pairs
        ]

    def __len__(self) -> int:
        return len(self.samples)  # Mengembalikan total jumlah sampel data

    def __getitem__(self, idx: int):
        return self.samples[idx]  # Mengambil 1 pasang sampel berdasarkan indeks


def collate_fn(batch):
    """Menyamakan panjang kalimat dalam 1 batch dengan menambahkan <pad> (angka 0)."""
    src_seqs, tgt_seqs = zip(*batch)
    src_max = max(len(s) for s in src_seqs)  # Panjang kalimat sumber terpanjang di batch ini
    tgt_max = max(len(t) for t in tgt_seqs)  # Panjang kalimat target terpanjang di batch ini

    # Buat matriks kosong berisi PAD_IDX (0)
    src_pad = torch.full((len(batch), src_max), PAD_IDX, dtype=torch.long)
    tgt_pad = torch.full((len(batch), tgt_max), PAD_IDX, dtype=torch.long)
    # Catat panjang asli setiap kalimat sumber (penting agar LSTM tidak memproses bagian padding)
    src_lens = torch.tensor([len(s) for s in src_seqs], dtype=torch.long)

    # Salin urutan token tiap kalimat ke dalam matriks yang sudah di-padding
    for i, (s, t) in enumerate(zip(src_seqs, tgt_seqs)):
        src_pad[i, : len(s)] = torch.tensor(s, dtype=torch.long)
        tgt_pad[i, : len(t)] = torch.tensor(t, dtype=torch.long)
    return src_pad, src_lens, tgt_pad


# --- 5. ARSITEKTUR MODEL: ENCODER, LUONG ATTENTION & DECODER LSTM ---
class EncoderLSTM(nn.Module):
    """Bagian Encoder: Membaca kalimat bahasa asal dan merangkum konteks tiap kata."""
    def __init__(self, vocab_size: int, embed_dim: int, hidden_dim: int):
        super().__init__()
        # Mengubah ID kata menjadi vektor dense berukuran embed_dim (64 dimensi)
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=PAD_IDX)
        # Lapisan LSTM untuk memproses urutan vektor kata menjadi hidden state (128 unit)
        self.lstm = nn.LSTM(embed_dim, hidden_dim, batch_first=True)

    def forward(self, src: torch.Tensor, src_lens: torch.Tensor | None = None):
        embedded = self.embedding(src)  # (Batch, Panjang_Kalimat, 64)
        if src_lens is not None:
            # Padatkan urutan agar LSTM melewati token <pad> dan lebih efisien
            packed = nn.utils.rnn.pack_padded_sequence(
                embedded, src_lens.cpu(), batch_first=True, enforce_sorted=False
            )
            packed_out, (hidden, cell) = self.lstm(packed)
            # Kembalikan bentuk tensor ke ukuran batch standar
            outputs, _ = nn.utils.rnn.pad_packed_sequence(
                packed_out, batch_first=True, total_length=src.size(1)
            )
            # outputs: memori tiap kata input (dipakai Attention)
            # hidden & cell: ringkasan memori akhir kalimat (dikirim ke Decoder)
            return outputs, hidden, cell
        outputs, (hidden, cell) = self.lstm(embedded)
        return outputs, hidden, cell


class LuongAttentionDecoderLSTM(nn.Module):
    """Bagian Decoder + Luong Attention: Menyusun terjemahan kata demi kata sambil menyorot kata relevan."""
    def __init__(self, vocab_size: int, embed_dim: int, hidden_dim: int):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=PAD_IDX)
        self.lstm = nn.LSTM(embed_dim, hidden_dim, batch_first=True)
        # Menggabungkan vektor konteks Attention (128) + hidden state Decoder (128) -> (128)
        self.attn_combine = nn.Linear(hidden_dim * 2, hidden_dim)
        # Lapisan akhir untuk memprediksi skor peluang seluruh kata di kamus target
        self.out = nn.Linear(hidden_dim, vocab_size)

    def forward_step(
        self,
        input_tok: torch.Tensor,
        hidden: torch.Tensor,
        cell: torch.Tensor,
        encoder_outputs: torch.Tensor,
        src_mask: torch.Tensor,
    ):
        """Memproses 1 langkah prediksi kata terjemahan berikutnya."""
        embedded = self.embedding(input_tok).unsqueeze(1)  # (Batch, 1, 64)
        # Jalankan 1 langkah LSTM dengan membawa ingatan (hidden, cell) dari langkah sebelumnya
        lstm_out, (hidden, cell) = self.lstm(embedded, (hidden, cell))
        dec_h = lstm_out.squeeze(1)  # Status tersembunyi decoder saat ini (Batch, 128)

        # --- MEKANISME LUONG DOT-PRODUCT ATTENTION ---
        # Hitung kemiripan (perkalian titik / dot product) antara status decoder & semua kata encoder
        scores = torch.bmm(dec_h.unsqueeze(1), encoder_outputs.transpose(1, 2)).squeeze(1)
        # Tutupi posisi <pad> dengan nilai sangat kecil (-1e9) agar tidak ikut dipilih
        scores = scores.masked_fill(src_mask == 0, -1e9)
        # Ubah skor menjadi bobot probabilitas fokus (total = 1.00 / 100%)
        attn_weights = F.softmax(scores, dim=1)  # (Batch, Panjang_Sumber)

        # Hitung vektor konteks: rata-rata berbobot dari output encoder berdasarkan fokus attention
        context = torch.bmm(attn_weights.unsqueeze(1), encoder_outputs).squeeze(1)

        # Gabungkan informasi fokus (context) dan status decoder (dec_h)
        combined = torch.tanh(self.attn_combine(torch.cat([context, dec_h], dim=1)))
        # Hitung skor logit untuk setiap kata kandidat di kamus bahasa target
        logits = self.out(combined)
        return logits, hidden, cell, attn_weights


class Seq2SeqLSTM(nn.Module):
    """Model Utuh Seq2Seq yang menggabungkan EncoderLSTM dan LuongAttentionDecoderLSTM."""
    def __init__(self, src_vocab_size: int, tgt_vocab_size: int, embed_dim: int = 64, hidden_dim: int = 128):
        super().__init__()
        self.encoder = EncoderLSTM(src_vocab_size, embed_dim, hidden_dim)
        self.decoder = LuongAttentionDecoderLSTM(tgt_vocab_size, embed_dim, hidden_dim)

    def forward(
        self,
        src: torch.Tensor,
        src_lens: torch.Tensor,
        tgt: torch.Tensor,
        teacher_forcing_ratio: float = 0.7,
    ):
        """Alur maju (forward pass) saat proses pelatihan model."""
        batch_size, tgt_len = tgt.shape
        tgt_vocab_size = self.decoder.out.out_features

        # 1. Encoder membaca kalimat sumber
        enc_outputs, hidden, cell = self.encoder(src, src_lens)
        src_mask = (src != PAD_IDX).float()  # Penanda mana token kata asli (1) dan mana padding (0)

        # Wadah untuk menyimpan hasil prediksi di setiap langkah waktu
        outputs = torch.zeros(batch_size, tgt_len - 1, tgt_vocab_size, device=src.device)
        input_tok = tgt[:, 0]  # Langkah pertama selalu dimulai dengan token <sos>

        # 2. Decoder menyusun kata target satu per satu dari t=1 sampai akhir kalimat
        for t in range(1, tgt_len):
            logits, hidden, cell, _ = self.decoder.forward_step(
                input_tok, hidden, cell, enc_outputs, src_mask
            )
            outputs[:, t - 1, :] = logits

            # TEACHER FORCING:
            # Tentukan secara acak apakah langkah berikutnya memakai kata kunci jawaban asli (tgt[:, t])
            # atau memakai kata hasil tebakan model sendiri (top1)
            use_tf = random.random() < teacher_forcing_ratio
            top1 = logits.argmax(dim=1)
            input_tok = tgt[:, t] if use_tf else top1

        return outputs

    @torch.no_grad()  # Matikan perhitungan gradien karena fungsi ini khusus pengujian/inferensi
    def translate_greedy(self, src_ids: list[int], max_len: int = 32) -> tuple[list[int], list[list[float]]]:
        """Menerjemahkan 1 kalimat baru dengan selalu memilih kata berpeluang tertinggi (Greedy Search)."""
        self.eval()
        src = torch.tensor([src_ids], dtype=torch.long)
        enc_outputs, hidden, cell = self.encoder(src)
        src_mask = (src != PAD_IDX).float()

        input_tok = torch.tensor([SOS_IDX], dtype=torch.long)  # Mulai dari <sos>
        pred_ids = []
        attns = []  # Menyimpan matriks bobot attention untuk visualisasi di website
        for _ in range(max_len):
            logits, hidden, cell, attn = self.decoder.forward_step(
                input_tok, hidden, cell, enc_outputs, src_mask
            )
            top1 = int(logits.argmax(dim=1).item())  # Ambil ID kata dengan skor tertinggi
            attns.append([round(float(x), 4) for x in attn[0].tolist()])
            if top1 == EOS_IDX:  # Berhenti menerjemahkan jika model mengeluarkan tanda <eos>
                break
            pred_ids.append(top1)
            input_tok = torch.tensor([top1], dtype=torch.long)  # Kata hasil tebakan jadi input berikutnya
        return pred_ids, attns


def round_nested(obj, decimals: int = 5):
    """Membulatkan angka desimal bobot matriks hingga 5 angka di belakang koma agar ukuran file JSON ringan."""
    if isinstance(obj, list):
        return [round_nested(x, decimals) for x in obj]
    return round(float(obj), decimals)


# --- 6. FUNGSI UTAMA PELATIHAN MODEL PER ARAH BAHASA (EN->ID atau ID->EN) ---
def train_direction(
    direction: str,
    corpus_rows: list[dict],
    epochs: int = 35,
    embed_dim: int = 64,
    hidden_dim: int = 128,
    batch_size: int = 64,
    lr: float = 0.004,
):
    print(f"\n=== Training {direction.upper()} Seq2Seq LSTM + Luong Attention ===", flush=True)
    t0 = time.time()

    # Tentukan kolom sumber dan target sesuai arah terjemahan
    src_key, tgt_key = ("en", "id") if direction == "en2id" else ("id", "en")
    all_pairs = [(r[src_key], r[tgt_key]) for r in corpus_rows]
    src_texts = [p[0] for p in all_pairs]
    tgt_texts = [p[1] for p in all_pairs]

    # Bangun kamus kosakata sumber, kamus target, dan daftar kebalikannya (ID -> kata)
    src_vocab = build_vocab(src_texts)
    tgt_vocab = build_vocab(tgt_texts)
    tgt_ivocab = [tok for tok, _ in sorted(tgt_vocab.items(), key=lambda x: x[1])]

    # --- PEMBAGIAN DATA LATIH (TRAIN) & DATA VALIDASI (VAL) ---
    # Menyisihkan 12% kalimat komposisional sebagai data uji/validasi yang belum pernah dilihat model,
    # sementara frasa dasar/kurasi dilatih dengan pengulangan (oversampling) agar frasa umum akurat.
    rng = random.Random(42)
    core_rows = [r for r in corpus_rows if r["category"] in {"curated", "lexicon", "phrase"}]
    comp_rows = [r for r in corpus_rows if r["category"] not in {"curated", "lexicon", "phrase"}]
    rng.shuffle(comp_rows)

    val_size = max(50, int(len(comp_rows) * 0.12))  # ~210 pasangan kalimat untuk validasi
    val_pairs = [(r[src_key], r[tgt_key]) for r in comp_rows[:val_size]]
    train_comp = [(r[src_key], r[tgt_key]) for r in comp_rows[val_size:]]

    train_split = list(train_comp)
    for r in core_rows:
        repeat = 6 if r["category"] == "curated" else 4
        for _ in range(repeat):
            train_split.append((r[src_key], r[tgt_key]))
    rng.shuffle(train_split)

    # Siapkan DataLoader untuk membagi data latih ke dalam batch berisi 64 kalimat
    train_ds = ParallelDataset(train_split, src_vocab, tgt_vocab)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, collate_fn=collate_fn)

    # Inisialisasi arsitektur model, optimizer Adam, penjadwal learning rate, dan fungsi Loss
    model = Seq2SeqLSTM(len(src_vocab), len(tgt_vocab), embed_dim=embed_dim, hidden_dim=hidden_dim)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    # CosineAnnealingLR menurunkan learning rate secara bertahap agar pelatihan makin halus di akhir epoch
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=0.0003)
    # CrossEntropyLoss mengukur error prediksi kata (mengabaikan token <pad>)
    criterion = nn.CrossEntropyLoss(ignore_index=PAD_IDX)

    total_params = sum(p.numel() for p in model.parameters())
    print(f"Src vocab: {len(src_vocab)}, Tgt vocab: {len(tgt_vocab)}, Params: {total_params:,}, Train: {len(train_split)}, Val: {len(val_pairs)}", flush=True)

    # --- LOOP PELATIHAN SELAMA 35 EPOCH ---
    history = []
    for epoch in range(1, epochs + 1):
        model.train()
        epoch_loss = 0.0
        total_tokens = 0
        correct_tokens = 0
        # Rasio Teacher Forcing diturunkan perlahan dari 0.85 ke 0.40 seiring bertambahnya epoch
        # supaya model makin mandiri menebak tanpa terus bergantung pada kunci jawaban
        tf_ratio = max(0.4, 0.85 - 0.45 * (epoch / epochs))

        for src_pad, src_lens, tgt_pad in train_loader:
            optimizer.zero_grad()  # Reset gradien dari batch sebelumnya
            logits = model(src_pad, src_lens, tgt_pad, teacher_forcing_ratio=tf_ratio)
            targets = tgt_pad[:, 1:]  # Kunci jawaban kata target (geser 1 langkah setelah <sos>)

            # Hitung error (loss) dan jalankan BPTT (Backpropagation Through Time)
            loss = criterion(logits.reshape(-1, logits.shape[-1]), targets.reshape(-1))
            loss.backward()
            # Potong gradien ekstrem (gradient clipping) agar pelatihan LSTM tetap stabil
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            # Perbarui bobot model menggunakan optimizer Adam
            optimizer.step()

            # Hitung statistik loss & akurasi token pada batch ini (abaikan token <pad>)
            non_pad = targets != PAD_IDX
            n_tok = int(non_pad.sum().item())
            epoch_loss += float(loss.item()) * n_tok
            preds = logits.argmax(dim=-1)
            correct_tokens += int(((preds == targets) & non_pad).sum().item())
            total_tokens += n_tok

        scheduler.step()  # Perbarui nilai learning rate untuk epoch berikutnya
        avg_loss = epoch_loss / max(1, total_tokens)
        train_acc = correct_tokens / max(1, total_tokens)

        # --- EVALUASI PADA DATA VALIDASI (TIAP KELIPATAN 5 EPOCH) ---
        val_acc = None
        val_exact_rate = None
        if epoch == 1 or epoch % 5 == 0 or epoch == epochs:
            model.eval()
            val_tok_total = 0
            val_tok_correct = 0
            val_exact = 0
            for s_txt, t_txt in val_pairs:
                s_ids = encode_sentence(s_txt, src_vocab, add_eos=True)
                pred_ids, _ = model.translate_greedy(s_ids, max_len=28)
                gold_ids = encode_sentence(t_txt, tgt_vocab, add_eos=False)
                # Cek apakah 1 kalimat penuh persis sama dengan kunci jawaban (Exact Match)
                if pred_ids == gold_ids:
                    val_exact += 1
                # Hitung berapa banyak kata yang cocok secara berurutan
                for p_id, g_id in zip(pred_ids, gold_ids):
                    if p_id == g_id:
                        val_tok_correct += 1
                val_tok_total += max(len(gold_ids), len(pred_ids), 1)

            val_acc = round((val_tok_correct / max(1, val_tok_total)) * 100, 2)
            val_exact_rate = round((val_exact / max(1, len(val_pairs))) * 100, 2)

        perplexity = math.exp(min(avg_loss, 20.0))  # Semakin mendekati 1, semakin yakin tebakan model

        # Simpan riwayat metrik epoch ini untuk ditampilkan pada grafik kurva di website
        history.append({
            "epoch": epoch,
            "loss": round(avg_loss, 4),
            "perplexity": round(perplexity, 2),
            "train_token_acc": round(train_acc * 100, 2),
            "val_token_acc": val_acc,
            "val_exact_match": val_exact_rate,
        })

        if val_acc is not None:
            print(
                f"Epoch {epoch:02d}/{epochs} | Loss: {avg_loss:.4f} | PPL: {perplexity:.2f} | "
                f"Train Acc: {train_acc*100:.1f}% | Val Tok Acc: {val_acc:.1f}% | Val Exact: {val_exact_rate:.1f}%",
                flush=True,
            )

    # --- TAHAP FINE-TUNING / POLISH SINGKAT (4 EPOCH TAMBAHAN) ---
    # Melatih ulang secara lembut menggunakan seluruh korpus gabungan dengan learning rate kecil (0.0006)
    full_balanced = list(all_pairs)
    for r in core_rows:
        repeat = 5 if r["category"] == "curated" else 3
        for _ in range(repeat):
            full_balanced.append((r[src_key], r[tgt_key]))
    full_ds = ParallelDataset(full_balanced, src_vocab, tgt_vocab)
    full_loader = DataLoader(full_ds, batch_size=batch_size, shuffle=True, collate_fn=collate_fn)
    polish_opt = torch.optim.Adam(model.parameters(), lr=0.0006)
    model.train()
    for _ in range(4):
        for src_pad, src_lens, tgt_pad in full_loader:
            polish_opt.zero_grad()
            logits = model(src_pad, src_lens, tgt_pad, teacher_forcing_ratio=0.7)
            targets = tgt_pad[:, 1:]
            loss = criterion(logits.reshape(-1, logits.shape[-1]), targets.reshape(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            polish_opt.step()

    elapsed = round(time.time() - t0, 2)
    print(f"Finished {direction} in {elapsed}s", flush=True)

    # --- 7. EKSPOR BOBOT & TELEMETRI MODEL KE FORMAT DICTIONARY (UNTUK JSON LARAVEL) ---
    state = model.state_dict()  # Ambil seluruh matriks bobot & bias hasil pelatihan dari PyTorch
    exported = {
        "direction": direction,
        "embed_dim": embed_dim,
        "hidden_dim": hidden_dim,
        "src_vocab": src_vocab,
        "tgt_vocab": tgt_vocab,
        "tgt_ivocab": tgt_ivocab,
        "metrics": {
            "total_parameters": total_params,
            "corpus_pairs": len(all_pairs),
            "train_pairs": len(train_split),
            "val_pairs": len(val_pairs),
            "epochs": epochs,
            "training_seconds": elapsed,
            "final_loss": history[-1]["loss"],
            "final_perplexity": history[-1]["perplexity"],
            "train_token_acc": history[-1]["train_token_acc"],
            "val_token_acc": history[-1]["val_token_acc"],
            "val_exact_match": history[-1]["val_exact_match"],
            "history": history[:: max(1, epochs // 15)] + ([history[-1]] if (epochs - 1) % max(1, epochs // 15) != 0 else []),
        },
        # Matriks bobot matematis Encoder, Decoder, Attention, dan Output Layer
        "weights": {
            "enc_emb": round_nested(state["encoder.embedding.weight"].tolist()),
            "enc_w_ih": round_nested(state["encoder.lstm.weight_ih_l0"].tolist()),
            "enc_w_hh": round_nested(state["encoder.lstm.weight_hh_l0"].tolist()),
            "enc_b_ih": round_nested(state["encoder.lstm.bias_ih_l0"].tolist()),
            "enc_b_hh": round_nested(state["encoder.lstm.bias_hh_l0"].tolist()),
            "dec_emb": round_nested(state["decoder.embedding.weight"].tolist()),
            "dec_w_ih": round_nested(state["decoder.lstm.weight_ih_l0"].tolist()),
            "dec_w_hh": round_nested(state["decoder.lstm.weight_hh_l0"].tolist()),
            "dec_b_ih": round_nested(state["decoder.lstm.bias_ih_l0"].tolist()),
            "dec_b_hh": round_nested(state["decoder.lstm.bias_hh_l0"].tolist()),
            "attn_w": round_nested(state["decoder.attn_combine.weight"].tolist()),
            "attn_b": round_nested(state["decoder.attn_combine.bias"].tolist()),
            "out_w": round_nested(state["decoder.out.weight"].tolist()),
            "out_b": round_nested(state["decoder.out.bias"].tolist()),
        },
    }

    # Uji coba cepat beberapa contoh kalimat di terminal setelah pelatihan selesai
    model.eval()
    sample_inputs = src_texts[:6] + [src_texts[35], src_texts[40]]
    print("Sample translations:", flush=True)
    for s in sample_inputs:
        pred_ids, _ = model.translate_greedy(encode_sentence(s, src_vocab))
        pred_txt = " ".join(tgt_ivocab[i] for i in pred_ids)
        print(f"  {s!r} -> {pred_txt!r}", flush=True)

    return exported


# --- 8. TITIK EKSEKUSI UTAMA PROGRAM ---
def main():
    # Kunci angka acak (seed=42) agar hasil pelatihan selalu konsisten saat dijalankan ulang
    torch.manual_seed(42)
    random.seed(42)

    # Langkah 1: Buat dataset korpus dan simpan ke ml/corpus.json
    corpus = generate_corpus(compositional_limit=1000)
    corpus_path = Path(__file__).parent / "corpus.json"
    corpus_path.write_text(json.dumps(corpus, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Corpus ready: {len(corpus)} pairs saved to {corpus_path}", flush=True)

    # Langkah 2: Latih dua model terpisah (Inggris->Indonesia dan Indonesia->Inggris)
    en2id_export = train_direction("en2id", corpus, epochs=35, embed_dim=64, hidden_dim=128, batch_size=64, lr=0.004)
    id2en_export = train_direction("id2en", corpus, epochs=35, embed_dim=64, hidden_dim=128, batch_size=64, lr=0.004)

    # Langkah 3: Gabungkan kedua model beserta metriknya lalu simpan ke storage/app/models/lstm_nmt.json
    out_dir = Path(__file__).resolve().parent.parent / "storage" / "app" / "models"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "lstm_nmt.json"

    bundle = {
        "architecture": "Seq2Seq LSTM Encoder-Decoder with Luong Dot-Product Attention",
        "training_algorithm": "Backpropagation Through Time (BPTT) + Adam + Teacher Forcing",
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "contractions": CONTRACTIONS,
        "models": {
            "en2id": en2id_export,
            "id2en": id2en_export,
        },
    }

    # Simpan JSON tanpa spasi ekstra (separators=(",", ":")) agar ukuran file lebih hemat
    out_file.write_text(json.dumps(bundle, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    size_mb = out_file.stat().st_size / (1024 * 1024)
    print(f"\nExported complete NMT LSTM model bundle -> {out_file} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()