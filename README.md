# KPR Tools — Simulator KPR Pribadi

Alat simulasi KPR (Kredit Pemilikan Rumah) untuk perencanaan pribadi. **Bukan produk perbankan**, tidak dimonetisasi. Cocok untuk eksplorasi skenario pinjaman rumah (fixed rate berapa tahun, floating rate asumsi, dampak pelunasan pokok tambahan, dll).

---

## Tentang Project Ini

KPR Tools adalah proyek *open source* yang memisahkan dengan tegas antara **mesin hitung** (pure Python) dan **tampilan** (Streamlit). Semua logika amortisasi ada di package `kpr_tools`; UI hanya mengumpulkan input dan menampilkan hasil. Export PDF/Excel/CSV dihasilkan dari tabel amortisasi yang sama, tanpa perhitungan ulang, sehingga hasil konsisten dan bisa dilacak (auditable).

---

## Tech Stack

| Komponen | Teknologi |
|----------|-----------|
| Bahasa | Python 3.10+ |
| UI | Streamlit |
| Data & Export | Pandas |
| PDF | ReportLab |
| Excel | Openpyxl |
| Presisi angka | `decimal.Decimal` (stdlib) |
| Bank/rate | JSON statis (no database) |

---

## Struktur Project

```
kpr_tools_project/
├── app/
│   └── streamlit_app.py      # UI saja — input, tampilan, export
├── data/
│   └── banks.json            # Data bank & asumsi bunga floating (statis)
├── src/kpr_tools/
│   ├── __init__.py
│   ├── _version.py           # Versi engine (untuk snapshot reproducibility)
│   ├── models.py             # Dataclass: Bank, LoanInputs, AmortizationRow, dll
│   ├── engine.py             # Mesin hitung amortisasi (fixed → floating)
│   ├── snapshot.py           # Snapshot imutabel saat hitung
│   ├── banks_loader.py       # Load bank dari banks.json
│   ├── format_rupiah.py      # Format Rp xxx.xxx.xxx,xx & parse
│   └── exports.py            # Export ke CSV, Excel, PDF
├── pyproject.toml
├── requirements.txt
├── run_app.py                # Jalankan app tanpa pip install global
└── README.md
```

### Peran Modul

| Modul | Fungsi |
|-------|--------|
| `models.py` | Struktur data: `Bank`, `LoanInputs`, `ExtraPrincipalPayment`, `CalculationSnapshot`, `AmortizationRow`, `AmortizationResult` |
| `engine.py` | Logika amortisasi bulanan, transisi fixed → floating, pelunasan pokok tambahan |
| `snapshot.py` | Membuat snapshot (bank, rate, sumber, tanggal, versi engine) saat tombol Generate ditekan |
| `banks_loader.py` | Membaca `data/banks.json` → list `Bank` |
| `format_rupiah.py` | `format_rupiah()`, `format_angka()`, `parse_rupiah()` — format Indonesia |
| `exports.py` | `to_csv`, `to_excel`, `to_pdf` dan versi bytes untuk Streamlit |
| `streamlit_app.py` | Form input, tombol Generate, tampilan tabel, tombol export — tanpa logika bisnis |

---

## Fitur

- **Amortisasi bulanan** dengan transisi fixed → floating rate
- **Pelunasan pokok tambahan (BOM pokok)** di bulan tertentu (bisa lebih dari satu)
- **Snapshot imutabel** — perubahan `banks.json` tidak mengubah hasil yang sudah di-generate
- **Export** CSV, Excel, PDF (berbasis tabel yang sama)
- **Format Rupiah Indonesia** — Rp xxx.xxx.xxx,xx
- **Rounding konsisten** — 2 desimal, ROUND_HALF_UP

### Kolom Tabel Amortisasi

| Kolom | Keterangan |
|-------|------------|
| Bulan | Bulan ke-1, ke-2, dst. |
| Suku bunga (%) | Rate yang berlaku bulan tersebut |
| Bayar cicilan | Total = **bunga + pokok** |
| Bunga | Jumlah bunga |
| Pokok | Jumlah pokok (regular + extra) |
| Sisa hutang pokok | Saldo tersisa |

**Invariant:** `bayar_cicilan = bunga + pokok`

---

## Pros & Cons

### Kelebihan

- Arsitektur bersih: engine terpisah dari UI, mudah di-test dan di-extend
- Reproducible — snapshot menyimpan parameter & versi engine
- Tanpa database — bank data dari JSON, mudah diedit
- Presisi — pakai `Decimal` untuk uang & rate
- Export konsisten — semua output dari satu sumber tabel

### Kekurangan

- Bunga floating adalah **asumsi** — tidak mengikuti rate real-time bank
- Jumlah bank terbatas — tergantung isi `banks.json`
- Input Rupiah memakai `text_input` (bukan `number_input`) — tidak ada tombol +/-
- Tidak ada fitur multi-user atau penyimpanan riwayat perhitungan

---

## Batasan Saat Ini

1. **Bank & rate**
   - Hanya bank yang ada di `data/banks.json`
   - Bunga floating = nilai statis, bukan real-time API
   - Untuk tambah bank/ubah rate: edit `banks.json` manual

2. **Input**
   - Harga properti, DP, pelunasan pokok: pakai `text_input` dengan format Rupiah
   - Tenor maksimal 30 tahun (konfigurasi UI)
   - Bulan pelunasan pokok tambahan harus valid (1–total bulan)

3. **Perhitungan**
   - Model: fixed N tahun → floating sisa tenor
   - Tidak mendukung skema bunga lain (misalnya flat, anuitas berbeda)
   - Tidak ada denda keterlambatan atau biaya administrasi

4. **Export**
   - PDF: tabel panjang bisa terpotong (pagination manual jika diperlukan)
   - CSV/Excel: angka dalam format teks (Rp xxx.xxx.xxx,xx) — perlu parse jika mau hitung ulang

5. **Platform**
   - Dibangun & diuji di Windows; Linux/macOS seharusnya kompatibel
   - Butuh Python 3.10+

---

## Strategi Pembulatan

- Nilai uang: 2 desimal (ROUND_HALF_UP)
- Rate: disimpan penuh; pembulatan hanya di output
- Detail ada di docstring `engine.py`

---

## Instalasi

Disarankan gunakan virtual environment:

```bash
cd kpr_tools_project
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate   # Linux/Mac
pip install -e .
```

---

## Menjalankan

**Tanpa install global (via run script):**
```bash
python run_app.py
```

**Setelah pip install:**
```bash
streamlit run app/streamlit_app.py
```

---

## Disclaimer

Suku bunga floating merupakan **asumsi** berdasarkan data SBDK publik. Suku bunga aktual bank dapat berbeda per nasabah dan waktu. Alat ini untuk **simulasi dan perencanaan** saja — bukan rekomendasi produk perbankan atau jaminan tingkat bunga.
