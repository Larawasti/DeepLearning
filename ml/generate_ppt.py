"""
Generates a clean, widescreen (16:9) PowerPoint presentation (.pptx)
summarizing the NusaNeural Translate (Laravel + Seq2Seq LSTM) project.
Uses matplotlib for the real training loss chart and standard OpenXML packaging.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
import zipfile
from html import escape
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
MODEL_JSON = ROOT / "storage" / "app" / "models" / "lstm_nmt.json"
DOCS_DIR = ROOT / "docs"
CHART_PNG = DOCS_DIR / "loss_chart.png"
OUT_PPTX = DOCS_DIR / "NusaNeural_Translate_Presentasi.pptx"

# Widescreen 16:9 dimensions in EMUs (13.333 in x 7.5 in)
SLIDE_W = 12192000
SLIDE_H = 6858000

# 1 inch = 914400 EMU
def in_emu(inches: float) -> int:
    return int(round(inches * 914400))


def build_loss_chart(metrics_en: dict, metrics_id: dict, out_path: Path) -> None:
    h_en = metrics_en["history"]
    h_id = metrics_id["history"]

    epochs_en = [p["epoch"] for p in h_en]
    loss_en = [p["loss"] for p in h_en]
    epochs_id = [p["epoch"] for p in h_id]
    loss_id = [p["loss"] for p in h_id]

    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]
    fig, ax = plt.subplots(figsize=(6.2, 4.1), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    ax.plot(epochs_en, loss_en, color="#4F46E5", linewidth=2.6, marker="o", markersize=4.5, label="EN → ID Loss")
    ax.plot(epochs_id, loss_id, color="#059669", linewidth=2.6, linestyle="--", marker="s", markersize=4.2, label="ID → EN Loss")

    ax.set_title("Kurva Training Loss per Epoch", fontsize=11.5, fontweight="bold", color="#0F172A", pad=12)
    ax.set_xlabel("Epoch", fontsize=10, color="#475569", labelpad=6)
    ax.set_ylabel("Cross-Entropy Loss", fontsize=10, color="#475569", labelpad=6)
    ax.grid(True, linestyle=":", linewidth=0.8, color="#CBD5E1", alpha=0.85)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#475569", labelsize=9)
    ax.set_xlim(0, 36)
    ax.set_ylim(-0.15, max(max(loss_en), max(loss_id)) + 0.35)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=9.5, loc="upper right")

    ax.annotate(
        f"Final: {loss_en[-1]:.4f}",
        xy=(epochs_en[-1], loss_en[-1]),
        xytext=(24, 0.75),
        fontsize=8.5,
        fontweight="bold",
        color="#4F46E5",
        arrowprops=dict(arrowstyle="->", color="#4F46E5", lw=1.1),
    )

    plt.tight_layout()
    fig.savefig(out_path, dpi=240)
    plt.close(fig)


class SlideBuilder:
    def __init__(self, bg_hex: str = "F8FAFC"):
        self.bg_hex = bg_hex
        self.shapes: list[str] = []
        self.next_id = 2
        self.images: list[tuple[str, bytes]] = []

    def _uid(self) -> int:
        uid = self.next_id
        self.next_id += 1
        return uid

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: str | None = "FFFFFF",
        border: str | None = "E2E8F0",
        border_pt: float = 1.0,
        rounded: bool = True,
        radius_adj: int = 4500,
    ) -> None:
        uid = self._uid()
        prst = "roundRect" if rounded else "rect"
        av_lst = f'<a:avLst><a:gd name="adj" fmla="val {radius_adj}"/></a:avLst>' if rounded else "<a:avLst/>"
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
        if border:
            ln_xml = f'<a:ln w="{int(border_pt * 12700)}"><a:solidFill><a:srgbClr val="{border}"/></a:solidFill></a:ln>'
        else:
            ln_xml = '<a:ln><a:noFill/></a:ln>'

        self.shapes.append(
            f"""<p:sp>
  <p:nvSpPr><p:cNvPr id="{uid}" name="Shape {uid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
  <p:spPr>
    <a:xfrm><a:off x="{in_emu(x)}" y="{in_emu(y)}"/><a:ext cx="{in_emu(w)}" cy="{in_emu(h)}"/></a:xfrm>
    <a:prstGeom prst="{prst}">{av_lst}</a:prstGeom>
    {fill_xml}
    {ln_xml}
  </p:spPr>
  <p:txBody><a:bodyPr wrap="square" rtlCol="0" anchor="ctr"/><a:lstStyle/><a:p><a:endParaRPr lang="id-ID"/></a:p></p:txBody>
</p:sp>"""
        )

    def textbox(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        paragraphs: list[dict],
        anchor: str = "t",
        pad_l: float = 0.06,
        pad_r: float = 0.06,
        pad_t: float = 0.04,
        pad_b: float = 0.04,
    ) -> None:
        uid = self._uid()
        p_xml_list = []
        for p in paragraphs:
            text = escape(p.get("text", ""))
            size = int(round(p.get("size", 14) * 100))
            bold = ' b="1"' if p.get("bold", False) else ""
            italic = ' i="1"' if p.get("italic", False) else ""
            color = p.get("color", "0F172A")
            align = p.get("align", "l")
            space_after = int(round(p.get("space_after", 4) * 100))
            font = p.get("font", "Segoe UI")
            bullet = '<a:buChar char="•"/>' if p.get("bullet", False) else "<a:buNone/>"
            mar_l = ' marL="228600" indent="-228600"' if p.get("bullet", False) else ""

            p_xml_list.append(
                f"""<a:p>
  <a:pPr algn="{align}"{mar_l}><a:spcAft><a:spcPts val="{space_after}"/></a:spcAft>{bullet}</a:pPr>
  <a:r>
    <a:rPr lang="id-ID" sz="{size}"{bold}{italic} dirty="0">
      <a:solidFill><a:srgbClr val="{color}"/></a:solidFill>
      <a:latin typeface="{font}"/><a:ea typeface="{font}"/><a:cs typeface="{font}"/>
    </a:rPr>
    <a:t>{text}</a:t>
  </a:r>
</a:p>"""
            )

        self.shapes.append(
            f"""<p:sp>
  <p:nvSpPr><p:cNvPr id="{uid}" name="TextBox {uid}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
  <p:spPr>
    <a:xfrm><a:off x="{in_emu(x)}" y="{in_emu(y)}"/><a:ext cx="{in_emu(w)}" cy="{in_emu(h)}"/></a:xfrm>
    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
    <a:noFill/>
  </p:spPr>
  <p:txBody>
    <a:bodyPr wrap="square" lIns="{in_emu(pad_l)}" tIns="{in_emu(pad_t)}" rIns="{in_emu(pad_r)}" bIns="{in_emu(pad_b)}" rtlCol="0" anchor="{anchor}"/>
    <a:lstStyle/>
    {''.join(p_xml_list)}
  </p:txBody>
</p:sp>"""
        )

    def badge(self, x: float, y: float, w: float, h: float, text: str, fill: str = "EEF2FF", text_color: str = "4F46E5", size: float = 11.0, border: str | None = None) -> None:
        self.rect(x, y, w, h, fill=fill, border=border, border_pt=0.75, rounded=True, radius_adj=50000)
        self.textbox(
            x, y, w, h,
            [{"text": text, "size": size, "bold": True, "color": text_color, "align": "ctr", "space_after": 0}],
            anchor="ctr", pad_l=0.02, pad_r=0.02, pad_t=0.0, pad_b=0.0,
        )

    def header(self, kicker: str, title: str, slide_num: int, total_slides: int) -> None:
        self.rect(0, 0, 13.333, 0.08, fill="4F46E5", border=None, rounded=False)
        self.textbox(
            0.7, 0.35, 9.5, 0.32,
            [{"text": kicker.upper(), "size": 10.5, "bold": True, "color": "4F46E5", "space_after": 0}],
            pad_l=0, pad_t=0, pad_b=0,
        )
        self.textbox(
            0.7, 0.65, 11.2, 0.55,
            [{"text": title, "size": 25, "bold": True, "color": "0F172A", "space_after": 0}],
            pad_l=0, pad_t=0, pad_b=0,
        )
        self.rect(0.7, 6.95, 11.933, 0.015, fill="E2E8F0", border=None, rounded=False)
        self.textbox(
            0.7, 7.02, 7.0, 0.32,
            [{"text": "NusaNeural Translate • PHP 8.2 & Laravel 12 • Seq2Seq LSTM + Luong Attention", "size": 9.5, "color": "64748B", "space_after": 0}],
            pad_l=0, pad_t=0, pad_b=0,
        )
        self.textbox(
            11.4, 7.02, 1.23, 0.32,
            [{"text": f"{slide_num} / {total_slides}", "size": 9.5, "bold": True, "color": "64748B", "align": "r", "space_after": 0}],
            pad_r=0, pad_t=0, pad_b=0,
        )

    def image(self, x: float, y: float, w: float, h: float, png_bytes: bytes) -> None:
        uid = self._uid()
        rid = f"rId{len(self.images) + 2}"
        self.images.append((rid, png_bytes))
        self.shapes.append(
            f"""<p:pic>
  <p:nvPicPr>
    <p:cNvPr id="{uid}" name="Picture {uid}"/>
    <p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>
    <p:nvPr/>
  </p:nvPicPr>
  <p:blipFill>
    <a:blip r:embed="{rid}"/>
    <a:stretch><a:fillRect/></a:stretch>
  </p:blipFill>
  <p:spPr>
    <a:xfrm><a:off x="{in_emu(x)}" y="{in_emu(y)}"/><a:ext cx="{in_emu(w)}" cy="{in_emu(h)}"/></a:xfrm>
    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
  </p:spPr>
</p:pic>"""
        )

    def to_xml(self) -> str:
        return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg><p:bgPr><a:solidFill><a:srgbClr val="{self.bg_hex}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
      {''.join(self.shapes)}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>"""


def build_slides(metrics_en: dict, metrics_id: dict, chart_bytes: bytes) -> list[SlideBuilder]:
    total = 7
    slides: list[SlideBuilder] = []

    # ---------------- SLIDE 1: COVER ----------------
    s1 = SlideBuilder(bg_hex="0F172A")
    s1.rect(0, 0, 13.333, 0.12, fill="4F46E5", border=None, rounded=False)
    s1.rect(0.85, 1.35, 11.633, 4.85, fill="1E293B", border="334155", border_pt=1.2, rounded=True, radius_adj=3000)
    s1.badge(1.35, 1.85, 3.85, 0.42, "LARAVEL 12  •  DEEP LEARNING NMT", fill="312E81", text_color="C7D2FE", size=11)
    s1.textbox(
        1.35, 2.45, 10.6, 1.0,
        [{"text": "NusaNeural Translate", "size": 44, "bold": True, "color": "FFFFFF", "space_after": 6}],
        pad_l=0,
    )
    s1.textbox(
        1.35, 3.45, 10.3, 1.05,
        [{
            "text": "Aplikasi Website Penerjemah Bahasa Inggris ↔ Bahasa Indonesia menggunakan metode Deep Learning Seq2Seq LSTM + Luong Attention.",
            "size": 18,
            "color": "CBD5E1",
            "space_after": 0,
        }],
        pad_l=0,
    )
    pills = [
        ("PHP 8.2 & Laravel 12", 2.35),
        ("Seq2Seq LSTM + Attention", 2.65),
        ("BPTT + Adam (PyTorch)", 2.45),
        ("SQLite History", 1.85),
    ]
    px = 1.35
    for label, pw in pills:
        s1.badge(px, 5.05, pw, 0.44, label, fill="0F172A", text_color="93C5FD", size=10.5, border="334155")
        px += pw + 0.2
    slides.append(s1)

    # ---------------- SLIDE 2: LATAR BELAKANG & TUJUAN ----------------
    s2 = SlideBuilder()
    s2.header("01 • Latar Belakang & Tujuan", "Mengapa Membangun Penerjemah Berbasis Deep Learning?", 2, total)

    cards2 = [
        (
            "Keterbatasan Kamus Konvensional",
            "FEE2E2", "E11D48", "MASALAH",
            [
                "Penerjemahan kata-per-kata sering mengabaikan konteks kalimat.",
                "Susunan kata Inggris dan Indonesia berbeda (contoh: 'new book' ≠ 'baru buku', melainkan 'buku baru').",
            ],
        ),
        (
            "Solusi Neural Machine Translation",
            "EEF2FF", "4F46E5", "SOLUSI",
            [
                "Model Seq2Seq LSTM membaca konteks kalimat secara berurutan dari awal hingga akhir.",
                "Luong Attention menyorot kata sumber yang relevan saat membentuk kata hasil terjemahan.",
            ],
        ),
        (
            "Integrasi Web yang Ringan",
            "ECFDF5", "059669", "IMPLEMENTASI",
            [
                "Model dilatih offline dengan PyTorch lalu diekspor ke JSON (~5,16 MB).",
                "Inferensi berjalan langsung secara native di PHP/Laravel tanpa GPU atau API berbayar.",
            ],
        ),
    ]
    for idx, (ctitle, bfill, bcol, btxt, bullets) in enumerate(cards2):
        cx = 0.7 + idx * 4.08
        s2.rect(cx, 1.65, 3.78, 4.75, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True, radius_adj=3500)
        s2.badge(cx + 0.3, 1.98, 1.55, 0.36, btxt, fill=bfill, text_color=bcol, size=10)
        s2.textbox(cx + 0.3, 2.52, 3.18, 0.78, [{"text": ctitle, "size": 16.5, "bold": True, "color": "0F172A", "space_after": 0}], pad_l=0)
        s2.textbox(
            cx + 0.3, 3.38, 3.18, 2.7,
            [{"text": b, "size": 13.5, "color": "475569", "bullet": True, "space_after": 12} for b in bullets],
            pad_l=0,
        )
    slides.append(s2)

    # ---------------- SLIDE 3: KENAPA MEMILIH LSTM ----------------
    s3 = SlideBuilder()
    s3.header("02 • Pemilihan Metode", "Mengapa Menggunakan LSTM (Long Short-Term Memory)?", 3, total)

    reasons = [
        ("Mengatasi Masalah Lupa pada RNN", "4F46E5",
         "RNN standar cepat melupakan kata di awal kalimat (vanishing gradient). LSTM memakai 3 gerbang memori (Forget, Input, Output) agar konteks tetap terjaga."),
        ("Paham Urutan & Pembalikan Kata", "2563EB",
         "Dipadukan dengan Luong Dot-Product Attention, LSTM mampu menyelaraskan perbedaan struktur tata bahasa Inggris ↔ Indonesia secara alami."),
        ("Ringan & Cepat di PHP (~60–160 ms)", "059669",
         "Dengan ~320 ribu parameter per arah (embedding 64d, hidden 128d), perhitungan matriks LSTM berjalan cepat langsung di server PHP lokal."),
        ("Transparan & Mudah Dipelajari", "D97706",
         "Cukup cepat dilatih pada CPU biasa (~3 menit total) serta mudah divisualisasikan melalui grafik loss dan heatmap bobot attention."),
    ]
    for idx, (rtitle, accent, desc) in enumerate(reasons):
        col = idx % 2
        row = idx // 2
        rx = 0.7 + col * 6.12
        ry = 1.65 + row * 2.55
        s3.rect(rx, ry, 5.8, 2.25, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True, radius_adj=3500)
        s3.rect(rx, ry, 0.12, 2.25, fill=accent, border=None, rounded=False)
        s3.textbox(rx + 0.32, ry + 0.28, 5.2, 0.5, [{"text": rtitle, "size": 16, "bold": True, "color": "0F172A", "space_after": 0}], pad_l=0)
        s3.textbox(rx + 0.32, ry + 0.82, 5.2, 1.25, [{"text": desc, "size": 13, "color": "475569", "space_after": 0}], pad_l=0)
    slides.append(s3)

    # ---------------- SLIDE 4: KONSEP & ALUR KERJA ----------------
    s4 = SlideBuilder()
    s4.header("03 • Konsep & Alur Sistem", "Bagaimana Website Menerjemahkan Kalimat Anda", 4, total)

    steps = [
        ("1. Input Web", "Teks dikirim via\nPOST /api/translate", "EEF2FF", "4F46E5"),
        ("2. Tokenisasi", "Lowercase & ekspansi\nkontraksi (don't→do not)", "F1F5F9", "0F172A"),
        ("3. Encoder LSTM", "Membaca urutan token\n& simpan konteks (h, c)", "EEF2FF", "4F46E5"),
        ("4. Luong Attention", "Menyorot kata sumber\nyang paling relevan", "ECFDF5", "059669"),
        ("5. Decoder + Out", "Menebak kata target\nhingga token <eos>", "EEF2FF", "4F46E5"),
    ]
    for i, (st_title, st_sub, bg, fg) in enumerate(steps):
        sx = 0.68 + i * 2.46
        s4.rect(sx, 1.75, 2.18, 1.85, fill=bg, border="CBD5E1", border_pt=1.0, rounded=True, radius_adj=4000)
        s4.textbox(sx + 0.12, 1.95, 1.94, 0.45, [{"text": st_title, "size": 13.5, "bold": True, "color": fg, "align": "ctr", "space_after": 0}], pad_l=0, pad_r=0)
        s4.textbox(sx + 0.12, 2.52, 1.94, 0.9, [{"text": st_sub, "size": 11.5, "color": "334155", "align": "ctr", "space_after": 0}], pad_l=0, pad_r=0)
        if i < len(steps) - 1:
            s4.textbox(sx + 2.18, 2.38, 0.28, 0.5, [{"text": "→", "size": 20, "bold": True, "color": "4F46E5", "align": "ctr", "space_after": 0}], pad_l=0, pad_r=0)

    s4.rect(0.68, 4.0, 5.82, 2.55, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True)
    s4.badge(0.95, 4.25, 2.35, 0.36, "TAHAP PELATIHAN (OFFLINE)", fill="EEF2FF", text_color="4F46E5", size=9.5)
    s4.textbox(
        0.95, 4.72, 5.25, 1.65,
        [
            {"text": "Korpus paralel 1.933 pasangan kalimat EN–ID (ml/corpus.json).", "size": 12.5, "color": "334155", "bullet": True, "space_after": 8},
            {"text": "Dilatih memakai PyTorch (ml/train_lstm.py) dengan algoritma BPTT, Teacher Forcing, & optimizer Adam selama 35 epoch.", "size": 12.5, "color": "334155", "bullet": True, "space_after": 8},
            {"text": "Bobot diekspor ke storage/app/models/lstm_nmt.json.", "size": 12.5, "color": "334155", "bullet": True, "space_after": 0},
        ],
        pad_l=0,
    )

    s4.rect(6.82, 4.0, 5.82, 2.55, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True)
    s4.badge(7.09, 4.25, 2.35, 0.36, "TAHAP INFERENSI (PHP NATIVE)", fill="ECFDF5", text_color="059669", size=9.5)
    s4.textbox(
        7.09, 4.72, 5.25, 1.65,
        [
            {"text": "LstmTranslatorService.php memuat bobot dari cache .ser agar instan.", "size": 12.5, "color": "334155", "bullet": True, "space_after": 8},
            {"text": "Menghitung gerbang LSTM & skor attention langsung di PHP tanpa proses Python.", "size": 12.5, "color": "334155", "bullet": True, "space_after": 8},
            {"text": "Menyimpan riwayat, confidence, & matriks attention ke SQLite.", "size": 12.5, "color": "334155", "bullet": True, "space_after": 0},
        ],
        pad_l=0,
    )
    slides.append(s4)

    # ---------------- SLIDE 5: FITUR WEBSITE ----------------
    s5 = SlideBuilder()
    s5.header("04 • Fitur Antarmuka", "Desain Clean, Rapi, dan User-Friendly", 5, total)

    features = [
        ("Terjemahan 2 Arah (EN ↔ ID)", "Tombol tukar bahasa instan, mode auto-translate saat mengetik, pintasan Ctrl+Enter, serta contoh kalimat cepat."),
        ("Analisis Neural & Attention", "Menampilkan token input/output, penandaan transparan kata OOV, dan Heatmap bobot Luong Attention antar kata."),
        ("Riwayat & Favorit (SQLite)", "Menyimpan otomatis hasil terjemahan beserta skor confidence; mendukung filter Favorit dan klik ulang."),
        ("Suara & Salin Cepat", "Tombol Salin ke clipboard, Text-to-Speech (Inggris/Indonesia), serta input suara via Web Speech API."),
        ("Modal Telemetri Model", "Menampilkan diagram arsitektur, jumlah parameter, akurasi validasi, serta grafik SVG training loss per epoch."),
        ("Tampilan Responsif & Mandiri", "Antarmuka dua panel modern (translator.css) tanpa ketergantungan build frontend yang rumit."),
    ]
    for idx, (ftitle, fdesc) in enumerate(features):
        col = idx % 3
        row = idx // 3
        fx = 0.7 + col * 4.08
        fy = 1.65 + row * 2.55
        s5.rect(fx, fy, 3.78, 2.25, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True, radius_adj=3500)
        s5.badge(fx + 0.25, fy + 0.25, 0.42, 0.36, f"0{idx+1}", fill="EEF2FF", text_color="4F46E5", size=10.5)
        s5.textbox(fx + 0.8, fy + 0.24, 2.75, 0.48, [{"text": ftitle, "size": 13.5, "bold": True, "color": "0F172A", "space_after": 0}], pad_l=0)
        s5.textbox(fx + 0.25, fy + 0.82, 3.28, 1.25, [{"text": fdesc, "size": 12, "color": "475569", "space_after": 0}], pad_l=0)
    slides.append(s5)

    # ---------------- SLIDE 6: HASIL PELATIHAN & PERFORMA ----------------
    s6 = SlideBuilder()
    s6.header("05 • Evaluasi Model", "Hasil Pelatihan & Performa Aktual LSTM", 6, total)

    model_cards = [
        ("Model EN → ID (Inggris ke Indonesia)", "4F46E5", metrics_en, "355 / 337"),
        ("Model ID → EN (Indonesia ke Inggris)", "059669", metrics_id, "337 / 355"),
    ]
    for idx, (mtitle, mcol, mdata, vocab_str) in enumerate(model_cards):
        my = 1.62 + idx * 2.55
        s6.rect(0.7, my, 5.45, 2.3, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True, radius_adj=3500)
        s6.rect(0.7, my, 0.12, 2.3, fill=mcol, border=None, rounded=False)
        s6.textbox(1.0, my + 0.18, 4.9, 0.4, [{"text": mtitle, "size": 14.5, "bold": True, "color": mcol, "space_after": 0}], pad_l=0)
        rows = [
            f"Parameter: {mdata['total_parameters']:,}  •  Kosakata (Src/Tgt): {vocab_str}",
            f"Final Loss: {mdata['final_loss']:.4f}  •  Perplexity: {mdata['final_perplexity']:.2f}  •  35 Epoch",
            f"Akurasi Token Validasi: {mdata['val_token_acc']:.2f}%  •  Exact Match: {mdata['val_exact_match']:.2f}%",
        ]
        s6.textbox(
            1.0, my + 0.68, 4.9, 1.45,
            [{"text": r, "size": 12.2, "color": "334155", "bullet": True, "space_after": 8} for r in rows],
            pad_l=0,
        )

    s6.rect(6.42, 1.62, 6.22, 4.85, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True, radius_adj=3500)
    s6.image(6.58, 1.82, 5.9, 3.9, chart_bytes)
    s6.textbox(
        6.62, 5.78, 5.82, 0.55,
        [{"text": "Loss turun drastis dari >4,1 menjadi <0,003 dalam 35 epoch (1.933 pasangan kalimat paralel; val 210 kalimat).", "size": 10.5, "color": "64748B", "align": "ctr", "space_after": 0}],
        pad_l=0, pad_r=0,
    )
    slides.append(s6)

    # ---------------- SLIDE 7: TECH STACK & CARA MENJALANKAN ----------------
    s7 = SlideBuilder()
    s7.header("06 • Teknologi & Panduan", "Ringkasan Tech Stack & Cara Menjalankan", 7, total)

    s7.rect(0.7, 1.65, 5.7, 3.7, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True, radius_adj=3500)
    s7.textbox(1.0, 1.9, 5.1, 0.45, [{"text": "Teknologi yang Digunakan", "size": 17, "bold": True, "color": "0F172A", "space_after": 0}], pad_l=0)
    stack_items = [
        "Backend Framework: PHP 8.2 & Laravel 12",
        "Deep Learning: Seq2Seq LSTM + Luong Attention (PyTorch training, Native PHP inference)",
        "Database: SQLite (tabel translation_histories)",
        "Frontend: Blade Template, CSS3 Clean UI, Vanilla JS",
        "Pengujian: PHPUnit Feature Test (4 passed, 21 assertions)",
    ]
    s7.textbox(
        1.0, 2.5, 5.1, 2.6,
        [{"text": it, "size": 13, "color": "334155", "bullet": True, "space_after": 10} for it in stack_items],
        pad_l=0,
    )

    s7.rect(6.72, 1.65, 5.9, 3.7, fill="FFFFFF", border="E2E8F0", border_pt=1.1, rounded=True, radius_adj=3500)
    s7.textbox(7.02, 1.9, 5.3, 0.45, [{"text": "Cara Menjalankan di Lokal", "size": 17, "bold": True, "color": "0F172A", "space_after": 0}], pad_l=0)
    s7.rect(7.02, 2.52, 5.3, 1.45, fill="0F172A", border=None, rounded=True, radius_adj=3000)
    s7.textbox(
        7.2, 2.65, 4.95, 1.2,
        [
            {"text": "cd C:\\Users\\USER\\.gemini\\antigravity\\scratch\\neural-translate", "size": 10.5, "color": "93C5FD", "font": "Consolas", "space_after": 6},
            {"text": "php artisan serve", "size": 11.5, "bold": True, "color": "FFFFFF", "font": "Consolas", "space_after": 6},
            {"text": "# Uji otomatis: php artisan test --filter TranslatorTest", "size": 10.5, "color": "94A3B8", "font": "Consolas", "space_after": 0},
        ],
        pad_l=0,
    )
    s7.textbox(
        7.02, 4.2, 5.3, 0.9,
        [{"text": "Lalu buka http://127.0.0.1:8000 di browser. Untuk melatih ulang model, jalankan: python -u ml/train_lstm.py.", "size": 12.5, "color": "475569", "space_after": 0}],
        pad_l=0,
    )

    s7.rect(0.7, 5.65, 11.92, 0.95, fill="4F46E5", border=None, rounded=True, radius_adj=3000)
    s7.textbox(
        0.9, 5.75, 11.52, 0.75,
        [{"text": "Terima Kasih  •  NusaNeural Translate (Laravel + Deep Learning LSTM)", "size": 18, "bold": True, "color": "FFFFFF", "align": "ctr", "space_after": 0}],
        anchor="ctr",
    )
    slides.append(s7)

    return slides


def write_pptx(slides: list[SlideBuilder], out_path: Path) -> None:
    content_types_slides = "\n".join(
        f'  <Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, len(slides) + 1)
    )
    content_types = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-officedocument.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
{content_types_slides}
</Types>"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

    sld_id_lst = "\n".join(
        f'    <p:sldId id="{255 + i}" r:id="rId{i + 1}"/>'
        for i in range(1, len(slides) + 1)
    )
    presentation_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
                saveSubsetFonts="1">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
  <p:sldIdLst>
{sld_id_lst}
  </p:sldIdLst>
  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/>
  <p:notesSz cx="{SLIDE_H}" cy="{SLIDE_W}"/>
</p:presentation>"""

    pres_slide_rels = "\n".join(
        f'  <Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
        for i in range(1, len(slides) + 1)
    )
    presentation_rels = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
{pres_slide_rels}
  <Relationship Id="rId{len(slides) + 2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>
</Relationships>"""

    slide_master = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>"""

    slide_master_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

    slide_layout = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
             type="blank" preserve="1">
  <p:cSld name="Blank">
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>"""

    slide_layout_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

    theme1 = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="NusaNeuralTheme">
  <a:themeElements>
    <a:clrScheme name="NusaNeural">
      <a:dk1><a:srgbClr val="0F172A"/></a:dk1>
      <a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="334155"/></a:dk2>
      <a:lt2><a:srgbClr val="F8FAFC"/></a:lt2>
      <a:accent1><a:srgbClr val="4F46E5"/></a:accent1>
      <a:accent2><a:srgbClr val="059669"/></a:accent2>
      <a:accent3><a:srgbClr val="2563EB"/></a:accent3>
      <a:accent4><a:srgbClr val="D97706"/></a:accent4>
      <a:accent5><a:srgbClr val="E11D48"/></a:accent5>
      <a:accent6><a:srgbClr val="64748B"/></a:accent6>
      <a:hlink><a:srgbClr val="4F46E5"/></a:hlink>
      <a:folHlink><a:srgbClr val="4338CA"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="NusaFonts">
      <a:majorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
      <a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="NusaFmt">
      <a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>"""

    core_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
                   xmlns:dc="http://purl.org/dc/elements/1.1/"
                   xmlns:dcterms="http://purl.org/dc/terms/"
                   xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>NusaNeural Translate — Presentasi</dc:title>
  <dc:subject>Penerjemah Inggris-Indonesia Berbasis Laravel &amp; LSTM</dc:subject>
  <dc:creator>NusaNeural Translate</dc:creator>
</cp:coreProperties>"""

    app_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>NusaNeural PPT Generator</Application>
  <Slides>{len(slides)}</Slides>
  <PresentationFormat>Widescreen</PresentationFormat>
</Properties>"""

    xml_entries = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": root_rels,
        "ppt/presentation.xml": presentation_xml,
        "ppt/_rels/presentation.xml.rels": presentation_rels,
        "ppt/slideMasters/slideMaster1.xml": slide_master,
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": slide_master_rels,
        "ppt/slideLayouts/slideLayout1.xml": slide_layout,
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": slide_layout_rels,
        "ppt/theme/theme1.xml": theme1,
        "docProps/core.xml": core_xml,
        "docProps/app.xml": app_xml,
    }

    img_counter = 1
    media_entries: dict[str, bytes] = {}
    for idx, sb in enumerate(slides, start=1):
        s_xml = sb.to_xml()
        lines = []
        for rid, img_bytes in sb.images:
            media_name = f"image_{img_counter}.png"
            media_entries[f"ppt/media/{media_name}"] = img_bytes
            lines.append(
                f'  <Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{media_name}"/>'
            )
            img_counter += 1
        r_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
{chr(10).join(lines)}
</Relationships>"""
        xml_entries[f"ppt/slides/slide{idx}.xml"] = s_xml
        xml_entries[f"ppt/slides/_rels/slide{idx}.xml.rels"] = r_xml

    for name, xml_str in xml_entries.items():
        ET.fromstring(xml_str.encode("utf-8"))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, xml_str in xml_entries.items():
            zf.writestr(name, xml_str.encode("utf-8"))
        for name, raw_bytes in media_entries.items():
            zf.writestr(name, raw_bytes)


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    bundle = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
    metrics_en = bundle["models"]["en2id"]["metrics"]
    metrics_id = bundle["models"]["id2en"]["metrics"]

    build_loss_chart(metrics_en, metrics_id, CHART_PNG)
    chart_bytes = CHART_PNG.read_bytes()

    slides = build_slides(metrics_en, metrics_id, chart_bytes)
    write_pptx(slides, OUT_PPTX)
    size_kb = OUT_PPTX.stat().st_size / 1024
    print(f"Generated {len(slides)}-slide PowerPoint -> {OUT_PPTX} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
