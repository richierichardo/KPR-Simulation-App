"""Streamlit UI for KPR simulator. No business logic - only input collection and display."""

from decimal import Decimal
from pathlib import Path

import streamlit as st

from kpr_tools.banks_loader import get_bank_by_id, load_banks
from kpr_tools.engine import calculate_amortization
from kpr_tools.exports import to_csv_bytes, to_excel_bytes, to_pdf_bytes
from kpr_tools.format_rupiah import format_angka, format_rupiah, parse_rupiah
from kpr_tools.models import ExtraPrincipalPayment, LoanInputs

# Resolve data path relative to project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent


st.set_page_config(page_title="KPR Simulator", page_icon="🏠", layout="wide")

# Disclaimer - always visible
st.warning(
    "**Disclaimer:** Suku bunga floating merupakan asumsi berdasarkan data SBDK publik. "
    "Suku bunga aktual bank dapat berbeda per nasabah dan waktu. "
    "Alat ini untuk simulasi dan perencanaan saja."
)

st.title("Simulator KPR")

# Sidebar for inputs
with st.sidebar:
    st.header("Parameter Pinjaman")

    property_price_raw = st.text_input(
        "Harga properti (Rp)",
        value=format_rupiah(500_000_000),
        placeholder="Rp 500.000.000,00",
        help="Format: Rp xxx.xxx.xxx,xx",
    )
    property_price = int(parse_rupiah(property_price_raw) or 0)
    if property_price < 0:
        property_price = 0
        st.caption("Nilai tidak valid, menggunakan 0")

    dp_mode = st.radio("DP sebagai", ["Persentase (%)", "Jumlah (Rp)"], horizontal=True)
    if dp_mode == "Persentase (%)":
        dp_pct_raw = st.text_input(
            "DP (%)",
            value=format_angka(20.0, 1),
            placeholder="20,0",
            help="Format: xx,x",
        )
        dp_pct = float(parse_rupiah(dp_pct_raw) or 0)
        if dp_pct < 0 or dp_pct > 100:
            dp_pct = 20.0
        down_payment = Decimal(str(property_price * dp_pct / 100))
    else:
        dp_amount_raw = st.text_input(
            "DP (Rp)",
            value=format_rupiah(100_000_000),
            placeholder="Rp 100.000.000,00",
            help="Format: Rp xxx.xxx.xxx,xx",
        )
        dp_amount = int(parse_rupiah(dp_amount_raw) or 0)
        if dp_amount < 0:
            dp_amount = 0
        down_payment = Decimal(str(dp_amount))

    loan_tenor_years = st.number_input("Tenor (tahun)", min_value=1, max_value=30, value=15)
    fixed_rate_pct = st.number_input("Bunga tetap (%)", min_value=0.0, value=8.5, step=0.1)
    fixed_duration_years = st.number_input(
        "Masa bunga tetap (tahun)",
        min_value=1,
        max_value=loan_tenor_years,
        value=min(5, loan_tenor_years),
    )

    banks = load_banks()
    bank_options = {f"{b.bank_name} ({b.bank_id})": b.bank_id for b in banks}
    selected_bank_label = st.selectbox("Bank", list(bank_options.keys()))
    bank_id = bank_options[selected_bank_label]

    st.subheader("Pelunasan Pokok Tambahan (opsional)")
    extra_payments: list[ExtraPrincipalPayment] = []
    n_extras = st.number_input("Jumlah pelunasan tambahan", min_value=0, value=0, step=1)
    for i in range(n_extras):
        col1, col2 = st.columns(2)
        with col1:
            month = st.number_input(f"Bulan ke-{i+1}", min_value=1, value=12 * (i + 1), key=f"ep_m_{i}")
        with col2:
            amount_raw = st.text_input(
                f"Jumlah (Rp) #{i+1}",
                value=format_rupiah(10_000_000),
                placeholder="Rp 10.000.000,00",
                key=f"ep_a_{i}",
            )
            amount = int(parse_rupiah(amount_raw) or 0)
            if amount < 0:
                amount = 0
        extra_payments.append(ExtraPrincipalPayment(month=month, amount=Decimal(str(amount))))

# Build inputs and run engine when button clicked
if st.button("Generate Tabel Amortisasi"):
    if down_payment >= property_price:
        st.error("DP tidak boleh >= harga properti.")
    else:
        inputs = LoanInputs(
            property_price=Decimal(str(property_price)),
            down_payment_amount=down_payment,
            loan_tenor_years=int(loan_tenor_years),
            fixed_rate_pct=Decimal(str(fixed_rate_pct)),
            fixed_duration_years=int(fixed_duration_years),
            bank_id=bank_id,
            extra_payments=extra_payments,
        )
        bank = get_bank_by_id(bank_id)
        if not bank:
            st.error(f"Bank '{bank_id}' tidak ditemukan.")
        else:
            result = calculate_amortization(inputs, bank)

            s = result.snapshot
            st.subheader("Ringkasan")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Pokok pinjaman", format_rupiah(s.loan_principal))
            with col2:
                st.metric("Bunga tetap", f"{format_angka(s.fixed_rate_pct)}%")
            with col3:
                st.metric("Bunga floating (asumsi)", f"{format_angka(s.floating_rate_pct)}%")
            st.caption(f"Bank: {s.bank_name} | Snapshot: {s.snapshot_date} | Engine: {s.engine_version}")

            # Table - format currency columns as Rupiah
            import pandas as pd

            df_data = [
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
            df = pd.DataFrame(df_data)
            st.dataframe(df, use_container_width=True, height=400)

            # Export buttons
            st.subheader("Export")
            c1, c2, c3 = st.columns(3)
            with c1:
                st.download_button(
                    "Download CSV",
                    data=to_csv_bytes(result),
                    file_name="amortisasi_kpr.csv",
                    mime="text/csv",
                )
            with c2:
                st.download_button(
                    "Download Excel",
                    data=to_excel_bytes(result),
                    file_name="amortisasi_kpr.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            with c3:
                st.download_button(
                    "Download PDF",
                    data=to_pdf_bytes(result),
                    file_name="amortisasi_kpr.pdf",
                    mime="application/pdf",
                )
