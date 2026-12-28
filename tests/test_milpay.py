import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'python'))
import milpay


class PayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = json.loads((ROOT / 'data/dfas_2026_basic_pay.json').read_text())
        cls.cap = json.loads((ROOT / 'data/proposed_2027_cap_hr11244.json').read_text())

    def test_matrix_and_cap(self):
        self.assertEqual((len(self.base['grades']), len(self.base['yos_brackets'])), (27, 22))
        self.assertEqual(self.cap['metadata']['status'], 'proposed_cap_not_enacted')
        for row, proposed in zip(self.base['grades'], self.cap['grades']):
            self.assertEqual(row['grade'], proposed['grade'])
            for bracket, rate, future in zip(self.base['yos_brackets'], row['monthly_rates'], proposed['monthly_rates']):
                with self.subTest(grade=row['grade'], bracket=bracket):
                    if rate is None:
                        self.assertIsNone(future)
                        with self.assertRaises(ValueError):
                            milpay.get_2026_monthly_pay(row['grade'], bracket)
                    else:
                        self.assertEqual(milpay.get_2026_monthly_pay(row['grade'], bracket), rate)
                        self.assertEqual(milpay.calc_2027_cap_scenario(row['grade'], bracket), future)

    def test_benchmarks_and_rounding(self):
        self.assertEqual(milpay.get_2026_monthly_pay('E-5', 'Over 6'), '4110.00')
        self.assertEqual(milpay.get_2026_monthly_pay('O-3', 'Over 6'), '7737.00')
        self.assertEqual(milpay.get_2026_monthly_pay('E-1', 'Under 2', True), '2225.70')
        self.assertEqual(milpay.calc_2027_cap_scenario('E-1', 'Under 2', True), self.cap['e1_under_4_months'])
        self.assertEqual(milpay.calc_2027_cap_scenario('O-4', 'Under 2'), '6609.33')
        self.assertEqual(milpay.calc_semi_monthly_split('1.01'), {'mid_month': '0.50', 'end_month': '0.51'})
        self.assertEqual(milpay.calc_national_guard_drill_pay('4110.00'), {'one_muta': '137.00', 'four_muta_weekend': '548.00', 'annual_63_days': '8631.00'})
        for invalid in ('-1', '1.001', 'NaN', 'Infinity'):
            with self.assertRaises(ValueError):
                milpay.calc_national_guard_drill_pay(invalid)
        with self.assertRaises(ValueError):
            milpay.calc_semi_monthly_split(1.1)
        with self.assertRaises(ValueError):
            milpay.get_2026_monthly_pay('E-2', 'Under 2', True)

    def test_csv_exports(self):
        for stem, dataset in [('dfas_2026_basic_pay', self.base), ('proposed_2027_cap_hr11244', self.cap)]:
            with (ROOT / 'data' / f'{stem}.csv').open(newline='') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 27)
            if stem.startswith('proposed'):
                self.assertEqual({row['status'] for row in rows}, {'proposed_cap_not_enacted'})
            for row, expected in zip(rows, dataset['grades']):
                self.assertEqual(row['grade'], expected['grade'])
                self.assertEqual([row[b] for b in dataset['yos_brackets']], [r or '' for r in expected['monthly_rates']])
        with (ROOT / 'data/national_guard_2026_drill_pay.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 27 * 22 + 1)
        for row in rows:
            if row['yos_bracket'] == 'Under 2 (E-1 under 4 months)':
                self.assertEqual(row['grade'], 'E-1')
                rate = milpay.get_2026_monthly_pay('E-1', 'Under 2', True)
                self.assertEqual(row['monthly_basic_pay'], rate)
                for key, value in milpay.calc_national_guard_drill_pay(rate).items():
                    self.assertEqual(row[key], value)
                continue
            try:
                rate = milpay.get_2026_monthly_pay(row['grade'], row['yos_bracket'])
            except ValueError:
                self.assertEqual(row['monthly_basic_pay'], '')
            else:
                self.assertEqual(row['monthly_basic_pay'], rate)
                for key, value in milpay.calc_national_guard_drill_pay(rate).items():
                    self.assertEqual(row[key], value)

    def test_js_python_exact_cent_parity(self):
        script = '''import {readFileSync} from 'node:fs';
import * as p from './js/milpay.mjs';
const data=JSON.parse(readFileSync('./data/dfas_2026_basic_pay.json'));
console.log(JSON.stringify(data.grades.flatMap(g=>data.yos_brackets.map((b,i)=>g.monthly_rates[i]===null?null:{grade:g.grade,bracket:b,base:p.get_2026_monthly_pay(g.grade,b),cap:p.calc_2027_cap_scenario(g.grade,b),split:p.calc_semi_monthly_split(g.monthly_rates[i]),drill:p.calc_national_guard_drill_pay(g.monthly_rates[i])})).filter(Boolean)));'''
        result = subprocess.run(['node', '--input-type=module', '-e', script], cwd=ROOT, capture_output=True, text=True, check=True)
        for row in json.loads(result.stdout):
            with self.subTest(grade=row['grade'], bracket=row['bracket']):
                grade, bracket = row['grade'], row['bracket']
                self.assertEqual(row['base'], milpay.get_2026_monthly_pay(grade, bracket))
                self.assertEqual(row['cap'], milpay.calc_2027_cap_scenario(grade, bracket))
                self.assertEqual(row['split'], milpay.calc_semi_monthly_split(row['base']))
                self.assertEqual(row['drill'], milpay.calc_national_guard_drill_pay(row['base']))


if __name__ == '__main__':
    unittest.main()
