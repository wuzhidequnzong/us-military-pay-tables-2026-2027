# U.S. military basic pay data and calculators: 2026 + hypothetical 2027 cap

Dependency-free, cent-exact data and Python / Node.js ESM calculators for all 27 grades and 22 years-of-service (YOS) brackets. **2027 H.R. 11244 §601 is a proposed cap scenario, NOT ENACTED, and is not an official 2027 pay table.** All values are **gross pre-tax basic pay only**; they exclude BAH, BAS, special pay, deductions, and taxes. This independent project is not affiliated with DFAS or DoD.

**Live interactive calculators:** [Active duty military pay](https://milpayrates.com/) · [National Guard drill pay](https://milpayrates.com/national-guard-pay-calculator)

## Quick start

Requires Python 3.10+ and/or Node.js 18+. No packages to install. All returned amounts are USD **strings** in dollars and cents, not floating-point numbers.

```sh
python3 python/milpay.py E-5 'Over 6'
python3 python/milpay.py E-1 'Under 2' --under-4-months
node js/milpay.mjs O-3 'Over 6'
python3 -m unittest discover -s tests -p 'test_*.py' -v
node --test tests/test_milpay.mjs
```

```python
import sys
sys.path.insert(0, 'python')
from milpay import (get_2026_monthly_pay, calc_2027_cap_scenario,
                    calc_semi_monthly_split, calc_national_guard_drill_pay)

monthly = get_2026_monthly_pay('E-5', 'Over 6')  # '4110.00'
cap = calc_2027_cap_scenario('E-5', 'Over 6')  # '4356.60'; NOT ENACTED
split = calc_semi_monthly_split(monthly)  # {'mid_month': '2055.00', 'end_month': '2055.00'}
drill = calc_national_guard_drill_pay(monthly)  # one_muta / four_muta_weekend / annual_63_days
```

```js
import { get_2026_monthly_pay, calc_2027_cap_scenario,
  calc_semi_monthly_split, calc_national_guard_drill_pay } from './js/milpay.mjs';
const monthly = get_2026_monthly_pay('O-3', 'Over 6'); // '7737.00'
const cap = calc_2027_cap_scenario('O-3', 'Over 6'); // '8201.22'; NOT ENACTED
const split = calc_semi_monthly_split(monthly);
const drill = calc_national_guard_drill_pay(monthly);
```

```python
import json, csv
with open('data/dfas_2026_basic_pay.json') as f:
    data = json.load(f)
print(data['grades'][4]['monthly_rates'][4])  # E-5 / Over 6: '4110.00'
with open('data/national_guard_2026_drill_pay.csv', newline='') as f:
    print(next(csv.DictReader(f)))
```

## Data and schema

| File | Contents |
| --- | --- |
| `data/dfas_2026_basic_pay.json` | `metadata`, ordered `yos_brackets`, separate `e1_under_4_months`, and `grades` (`grade`, `category`, `title`, `monthly_rates`) |
| `data/dfas_2026_basic_pay.csv` | 27 grade rows; grade/category, E-1 under-four-month exception, then 22 YOS columns |
| `data/proposed_2027_cap_hr11244.json` | Same matrix, per-grade `increase_percent`, status `proposed_cap_not_enacted` |
| `data/proposed_2027_cap_hr11244.csv` | Scenario matrix and E-1 exception; **NOT ENACTED** |
| `data/national_guard_2026_drill_pay.csv` | 594 grade/YOS rows plus E-1 under-four-month exception; individual drill period, four-period weekend and 63-day standard |

The first bracket is **Under 2** (also called “2 or less” on the source site); the rest are **Over 2**, **Over 3**, **Over 4**, then even-numbered thresholds through **Over 40**. Pass the bracket label exactly to either API. `null` JSON / empty CSV cells mean that grade and tenure combination is not applicable; the calculators reject those cells. E-1 under four months requires `under_4_months=True` / `true`, with bracket `Under 2`. Other grade/bracket combinations with this flag are rejected. CSV monetary values are decimal dollars without a `$` sign.

### Sources and modeling

- [Official DFAS military pay tables index](https://www.dfas.mil/MilitaryMembers/payentitlements/Pay-Tables/) — authoritative primary source cited by the [2026 active duty calculator](https://milpayrates.com/). The DFAS site returned access denied from the collection environment; **this transcription comes from the live calculator's script, not a direct independent DFAS download**. The exact extraction script URL is in the base JSON metadata. Benchmark cells: E-5 Over 6 = $4,110.00, O-3 Over 6 = $7,737.00, E-1 under four months = $2,225.70.
- [H.R. 11244 on Congress.gov](https://www.congress.gov/bill/119th-congress/house-bill/11244) — cited by the calculator for a **hypothetical** §601 cap. Congress.gov could not be read directly from the collection environment; legislative text/status was **not independently verified**. This dataset merely applies +5% to O-4 through O-10 and +6% to all other grades over the 2026 rates. It must not be used as enacted 2027 pay.
- [DFAS Reserve Component drill pay](https://www.dfas.mil/MilitaryMembers/payentitlements/Pay-Tables/RC2/) and [National Guard calculator](https://milpayrates.com/national-guard-pay-calculator): one MUTA = monthly / 30; four-MUTA weekend = monthly × 4 / 30; annual standard = monthly × 63 / 30 (48 drill periods + 15 training days). These represent basic pay only, not a personal pay estimate.

Amounts are rounded **half up to the nearest cent, independently per calculation**, using integer cents; the semi-monthly split puts any odd cent in the end-month payment so both payments sum to the original monthly rate. Individual rounded MUTA values should not be multiplied to reconstruct the rounded four-MUTA or annual amounts. Exact availability, allowances, special rates, and current pay rules should always be checked with DFAS.

## License

[MIT](LICENSE).
