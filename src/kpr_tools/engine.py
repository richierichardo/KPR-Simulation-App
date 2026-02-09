"""Pure mortgage calculation engine - no UI dependencies.

Rounding: All currency values rounded to 2 decimal places (IDR).
Rates stored as-is; full precision in intermediate calculations.
"""

from decimal import Decimal, ROUND_HALF_UP

from kpr_tools.models import (
    AmortizationResult,
    AmortizationRow,
    Bank,
    LoanInputs,
)
from kpr_tools.snapshot import create_snapshot


def _round_curr(value: Decimal) -> Decimal:
    """Round currency to 2 decimal places. Documented strategy: ROUND_HALF_UP."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _pmt(principal: Decimal, annual_rate: Decimal, n_months: int) -> Decimal:
    """Monthly payment (EMI) using annuity formula.

    EMI = P * [r(1+r)^n] / [(1+r)^n - 1]
    """
    if n_months <= 0:
        return Decimal("0")
    r = annual_rate / Decimal("100") / Decimal("12")
    factor = (r + Decimal("1")) ** n_months
    return principal * (r * factor) / (factor - Decimal("1"))


def calculate_amortization(inputs: LoanInputs, bank: Bank) -> AmortizationResult:
    """Calculate monthly amortization table with fixed -> floating rate transition.

    Supports multiple extra principal payments and early payoff.
    """
    principal = inputs.property_price - inputs.down_payment_amount
    total_months = inputs.loan_tenor_years * 12
    fixed_months = inputs.fixed_duration_years * 12

    extra_payments_map = {ep.month: ep.amount for ep in inputs.extra_payments}
    snapshot = create_snapshot(inputs, bank)

    rows: list[AmortizationRow] = []
    outstanding = principal
    remaining_months = total_months

    # Initial EMI for fixed period
    current_rate = inputs.fixed_rate_pct
    emi = _pmt(principal, current_rate, total_months)

    for month in range(1, total_months + 1):
        if outstanding <= 0:
            break

        # Rate: fixed for first N years, then floating
        if month <= fixed_months:
            current_rate = inputs.fixed_rate_pct
            # Recompute EMI only when we switch to floating (next iteration)
        else:
            if month == fixed_months + 1:
                # Switch to floating: recompute EMI for remaining term
                emi = _pmt(outstanding, bank.floating_rate_assumption, remaining_months)
            current_rate = bank.floating_rate_assumption

        # Interest for this month
        interest = outstanding * (current_rate / Decimal("100") / Decimal("12"))
        interest = _round_curr(interest)

        # Regular principal = EMI - interest (capped by outstanding)
        regular_principal = emi - interest
        if regular_principal > outstanding - interest:
            regular_principal = outstanding - interest
        regular_principal = _round_curr(regular_principal)

        # Extra principal (BOM pokok)
        extra = extra_payments_map.get(month, Decimal("0"))
        max_extra = outstanding - regular_principal
        if extra > max_extra:
            extra = max_extra
        extra = _round_curr(extra)

        pokok = regular_principal + extra

        # Cap: never pay more principal than outstanding
        if pokok > outstanding:
            pokok = outstanding
        # Last scheduled month: pay full balance to zero out
        if remaining_months == 1:
            pokok = outstanding
            outstanding = Decimal("0")
        else:
            outstanding = outstanding - pokok
            outstanding = _round_curr(outstanding)
            # Absorb rounding residual
            if outstanding > 0 and outstanding < Decimal("100"):
                pokok = _round_curr(pokok + outstanding)
                outstanding = Decimal("0")
        bayar_cicilan = interest + pokok  # Invariant: total = bunga + pokok

        rows.append(
            AmortizationRow(
                bulan=month,
                suku_bunga_pct=current_rate,
                bayar_cicilan=bayar_cicilan,
                bunga=interest,
                pokok=pokok,
                sisa_hutang_pokok=outstanding,
            )
        )

        remaining_months -= 1

        # At switch to floating: recompute EMI for remaining principal and term
        if month == fixed_months and remaining_months > 0:
            emi = _pmt(outstanding, bank.floating_rate_assumption, remaining_months)

    return AmortizationResult(rows=rows, snapshot=snapshot)
