"""Dependency-free 2026 military basic pay and hypothetical 2027 cap lookups.

Money inputs and outputs are decimal strings. Unsupported grade/tenure cells raise ValueError.
"""
import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

_DATA = Path(__file__).resolve().parents[1] / 'data' / 'dfas_2026_basic_pay.json'
_CENT = Decimal('0.01')


def _cents(value):
    if isinstance(value, float) or isinstance(value, bool):
        raise ValueError('Money must be a decimal string or integer, not a float or bool')
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        raise ValueError('Money must be a nonnegative amount in whole cents') from None
    if not amount.is_finite() or amount < 0 or amount != amount.quantize(_CENT):
        raise ValueError('Money must be a nonnegative amount in whole cents')
    return int(amount * 100)


def _money(cents):
    return f'{cents // 100}.{cents % 100:02d}'


def _divide_round_half_up(numerator, denominator):
    return (2 * numerator + denominator) // (2 * denominator)


def _dataset():
    with _DATA.open(encoding='utf-8') as f:
        return json.load(f)


def get_2026_monthly_pay(grade, yos_bracket, under_4_months=False):
    """Return a USD decimal string; bracket is 'Under 2' or 'Over N'."""
    data = _dataset()
    if yos_bracket not in data['yos_brackets']:
        raise ValueError(f'Unknown years-of-service bracket: {yos_bracket!r}')
    if under_4_months:
        if grade != 'E-1' or yos_bracket != 'Under 2':
            raise ValueError('Under-four-month rate applies only to E-1 Under 2')
        return data['e1_under_4_months']
    row = next((item for item in data['grades'] if item['grade'] == grade), None)
    if row is None:
        raise ValueError(f'Unknown grade: {grade!r}')
    rate = row['monthly_rates'][data['yos_brackets'].index(yos_bracket)]
    if rate is None:
        raise ValueError(f'Rate not applicable for {grade} {yos_bracket}')
    return rate


def calc_2027_cap_scenario(grade, yos_bracket, under_4_months=False):
    """NOT ENACTED: apply the hypothetical 5%/6% cap, rounding half up."""
    monthly = _cents(get_2026_monthly_pay(grade, yos_bracket, under_4_months))
    percent = 105 if grade in {f'O-{i}' for i in range(4, 11)} else 106
    return _money(_divide_round_half_up(monthly * percent, 100))


def calc_semi_monthly_split(monthly_pay):
    """Return two cent-exact payments summing to monthly pay (odd cent in second)."""
    cents = _cents(monthly_pay)
    first = cents // 2
    return {'mid_month': _money(first), 'end_month': _money(cents - first)}


def calc_national_guard_drill_pay(monthly_pay):
    """Round each 1/30, 4/30, and 63/30 amount independently to cents."""
    cents = _cents(monthly_pay)
    return {key: _money(_divide_round_half_up(cents * periods, 30)) for key, periods in
            [('one_muta', 1), ('four_muta_weekend', 4), ('annual_63_days', 63)]}


def main():
    parser = argparse.ArgumentParser(description='2026 DFAS basic pay; 2027 cap is NOT ENACTED')
    parser.add_argument('grade')
    parser.add_argument('yos_bracket', help='e.g. "Over 6" or "Under 2"')
    parser.add_argument('--under-4-months', action='store_true')
    args = parser.parse_args()
    try:
        monthly = get_2026_monthly_pay(args.grade, args.yos_bracket, args.under_4_months)
        print(json.dumps({'grade': args.grade, 'yos_bracket': args.yos_bracket,
                          'monthly_2026': monthly,
                          'proposed_cap_2027_not_enacted': calc_2027_cap_scenario(
                              args.grade, args.yos_bracket, args.under_4_months),
                          'semi_monthly_2026': calc_semi_monthly_split(monthly),
                          'national_guard_2026': calc_national_guard_drill_pay(monthly)}, indent=2))
    except ValueError as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
