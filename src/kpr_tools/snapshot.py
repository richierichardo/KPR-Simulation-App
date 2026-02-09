"""Calculation snapshot creation - immutable metadata for reproducibility."""

from datetime import datetime
from decimal import Decimal

from kpr_tools._version import __version__
from kpr_tools.models import Bank, CalculationSnapshot, LoanInputs


def create_snapshot(inputs: LoanInputs, bank: Bank) -> CalculationSnapshot:
    """Create immutable snapshot at calculation time."""
    principal = inputs.property_price - inputs.down_payment_amount
    return CalculationSnapshot(
        bank_name=bank.bank_name,
        floating_rate_pct=bank.floating_rate_assumption,
        reference_type=bank.reference_type,
        source_description=bank.source_description,
        source_url=bank.source_url,
        snapshot_date=datetime.now().isoformat(),
        engine_version=__version__,
        property_price=inputs.property_price,
        down_payment_amount=inputs.down_payment_amount,
        loan_principal=principal,
        loan_tenor_years=inputs.loan_tenor_years,
        fixed_rate_pct=inputs.fixed_rate_pct,
        fixed_duration_years=inputs.fixed_duration_years,
    )
