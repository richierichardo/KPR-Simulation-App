"""Export amortization table to PDF, Excel, CSV. All derive from AmortizationResult."""

import io
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from kpr_tools.format_rupiah import format_angka, format_rupiah
from kpr_tools.models import AmortizationResult


def _result_to_dataframe(result: AmortizationResult, format_currency: bool = True) -> pd.DataFrame:
    """Convert amortization rows to DataFrame for exports."""
    if format_currency:
        data = [
            {
                "Bulan": r.bulan,
                "Suku bunga (%)": format_angka(r.suku_bunga_pct),
                "Bayar cicilan": format_rupiah(r.bayar_cicilan),
                "Bunga": format_rupiah(r.bunga),
                "Pokok": format_rupiah(r.pokok),
                "Sisa hutang pokok": format_rupiah(r.sisa_hutang_pokok),
            }
            for r in result.rows
        ]
    else:
        data = [
            {
                "Bulan": r.bulan,
                "Suku bunga (%)": float(r.suku_bunga_pct),
                "Bayar cicilan": float(r.bayar_cicilan),
                "Bunga": float(r.bunga),
                "Pokok": float(r.pokok),
                "Sisa hutang pokok": float(r.sisa_hutang_pokok),
            }
            for r in result.rows
        ]
    return pd.DataFrame(data)


def to_csv(result: AmortizationResult, path: str | Path) -> None:
    """Export amortization table to CSV."""
    df = _result_to_dataframe(result)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def to_excel(result: AmortizationResult, path: str | Path | io.BytesIO) -> None:
    """Export amortization table and summary to Excel."""
    df = _result_to_dataframe(result)
    s = result.snapshot
    dest = path if isinstance(path, io.IOBase) else path

    with pd.ExcelWriter(dest, engine="openpyxl") as w:
        df.to_excel(w, sheet_name="Amortisasi", index=False)

        summary = pd.DataFrame(
            [
                ["Ringkasan KPR", ""],
                ["Harga properti", format_rupiah(s.property_price)],
                ["DP", format_rupiah(s.down_payment_amount)],
                ["Pokok pinjaman", format_rupiah(s.loan_principal)],
                ["Tenor (tahun)", s.loan_tenor_years],
                ["Bunga tetap (%)", format_angka(s.fixed_rate_pct)],
                ["Masa bunga tetap (tahun)", s.fixed_duration_years],
                ["Bank", s.bank_name],
                ["Bunga floating asumsi (%)", format_angka(s.floating_rate_pct)],
                ["Referensi", s.reference_type],
                ["Tanggal snapshot", s.snapshot_date],
                ["Engine version", s.engine_version],
                ["", ""],
                ["Disclaimer", "Suku bunga floating merupakan asumsi. Untuk simulasi saja."],
            ]
        )
        summary.to_excel(w, sheet_name="Ringkasan", index=False, header=False)


def to_pdf(result: AmortizationResult, path: str | Path | io.BytesIO) -> None:
    """Export loan summary, assumptions, table, and disclaimer to PDF."""
    s = result.snapshot
    styles = getSampleStyleSheet()
    dest = path if isinstance(path, io.IOBase) else str(path)

    doc = SimpleDocTemplate(
        dest,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    story = []

    story.append(Paragraph("Simulasi KPR - Tabel Amortisasi", styles["Title"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Ringkasan Pinjaman", styles["Heading2"]))
    summary_data = [
        ["Harga properti", format_rupiah(s.property_price)],
        ["DP", format_rupiah(s.down_payment_amount)],
        ["Pokok pinjaman", format_rupiah(s.loan_principal)],
        ["Tenor", f"{s.loan_tenor_years} tahun"],
        ["Bunga tetap", f"{format_angka(s.fixed_rate_pct)}%"],
        ["Masa bunga tetap", f"{s.fixed_duration_years} tahun"],
        ["Bank", s.bank_name],
        ["Bunga floating (asumsi)", f"{format_angka(s.floating_rate_pct)}%"],
    ]
    t = Table(summary_data, colWidths=[4 * cm, 8 * cm])
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Helvetica")]))
    story.append(t)
    story.append(Spacer(1, 12))

    story.append(Paragraph("Snapshot (Reproducibility)", styles["Heading2"]))
    story.append(
        Paragraph(
            f"Referensi: {s.reference_type} | Sumber: {s.source_description} | "
            f"URL: {s.source_url}",
            styles["Normal"],
        )
    )
    story.append(
        Paragraph(f"Tanggal: {s.snapshot_date} | Engine: {s.engine_version}", styles["Normal"])
    )
    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            "<b>Disclaimer:</b> Suku bunga floating merupakan asumsi berdasarkan data SBDK publik. "
            "Suku bunga aktual bank dapat berbeda per nasabah dan waktu. "
            "Alat ini untuk simulasi dan perencanaan saja.",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 16))

    story.append(Paragraph("Tabel Amortisasi", styles["Heading2"]))
    df = _result_to_dataframe(result)
    table_data = [df.columns.tolist()] + df.values.tolist()
    t = Table(table_data, colWidths=[1.2 * cm, 1.8 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm, 2.8 * cm])
    t.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ]
        )
    )
    story.append(t)

    doc.build(story)


def to_csv_bytes(result: AmortizationResult) -> bytes:
    """Return CSV as bytes for Streamlit download_button."""
    buf = io.BytesIO()
    df = _result_to_dataframe(result)
    df.to_csv(buf, index=False, encoding="utf-8-sig")
    return buf.getvalue()


def to_excel_bytes(result: AmortizationResult) -> bytes:
    """Return Excel as bytes for Streamlit download_button."""
    buf: io.BytesIO = io.BytesIO()
    to_excel(result, buf)
    buf.seek(0)
    return buf.getvalue()


def to_pdf_bytes(result: AmortizationResult) -> bytes:
    """Return PDF as bytes for Streamlit download_button."""
    buf = io.BytesIO()
    to_pdf(result, buf)
    return buf.getvalue()
