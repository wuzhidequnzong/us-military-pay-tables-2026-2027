import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
import * as pay from '../js/milpay.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const base = JSON.parse(readFileSync(resolve(root, 'data/dfas_2026_basic_pay.json')));
const cap = JSON.parse(readFileSync(resolve(root, 'data/proposed_2027_cap_hr11244.json')));

test('all 27 grades x 22 brackets and scenario cells', () => {
  assert.equal(base.grades.length, 27);
  assert.equal(base.yos_brackets.length, 22);
  assert.equal(cap.metadata.status, 'proposed_cap_not_enacted');
  for (const [i, row] of base.grades.entries()) {
    assert.equal(cap.grades[i].grade, row.grade);
    for (const [j, bracket] of base.yos_brackets.entries()) {
      const rate = row.monthly_rates[j];
      if (rate === null) {
        assert.equal(cap.grades[i].monthly_rates[j], null);
        assert.throws(() => pay.get_2026_monthly_pay(row.grade, bracket));
      } else {
        assert.equal(pay.get_2026_monthly_pay(row.grade, bracket), rate);
        assert.equal(pay.calc_2027_cap_scenario(row.grade, bracket), cap.grades[i].monthly_rates[j]);
      }
    }
  }
});

test('DFAS benchmark cells, E-1 exception, rounding and invalid inputs', () => {
  assert.equal(pay.get_2026_monthly_pay('E-5', 'Over 6'), '4110.00');
  assert.equal(pay.get_2026_monthly_pay('O-3', 'Over 6'), '7737.00');
  assert.equal(pay.get_2026_monthly_pay('E-1', 'Under 2', true), '2225.70');
  assert.equal(pay.calc_2027_cap_scenario('E-1', 'Under 2', true), cap.e1_under_4_months);
  assert.equal(pay.calc_2027_cap_scenario('O-4', 'Under 2'), '6609.33');
  assert.deepEqual(pay.calc_semi_monthly_split('1.01'), { mid_month: '0.50', end_month: '0.51' });
  assert.deepEqual(pay.calc_national_guard_drill_pay('4110.00'), { one_muta: '137.00', four_muta_weekend: '548.00', annual_63_days: '8631.00' });
  for (const invalid of ['-1', '1.001', 'NaN', 'Infinity', 1.1]) {
    assert.throws(() => pay.calc_semi_monthly_split(invalid));
  }
  assert.throws(() => pay.get_2026_monthly_pay('E-2', 'Under 2', true));
});

test('Python and JS agree on every applicable cell to the cent', () => {
  const script = `import json,sys
sys.path.insert(0, 'python')
import milpay
d=json.load(open('data/dfas_2026_basic_pay.json'))
print(json.dumps([{'grade':g['grade'],'bracket':b,'base':milpay.get_2026_monthly_pay(g['grade'],b),'cap':milpay.calc_2027_cap_scenario(g['grade'],b),'split':milpay.calc_semi_monthly_split(v),'drill':milpay.calc_national_guard_drill_pay(v)} for g in d['grades'] for b,v in zip(d['yos_brackets'],g['monthly_rates']) if v is not None]))`;
  const result = spawnSync('python3', ['-c', script], { cwd: root, encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
  for (const row of JSON.parse(result.stdout)) {
    assert.equal(row.base, pay.get_2026_monthly_pay(row.grade, row.bracket));
    assert.equal(row.cap, pay.calc_2027_cap_scenario(row.grade, row.bracket));
    assert.deepEqual(row.split, pay.calc_semi_monthly_split(row.base));
    assert.deepEqual(row.drill, pay.calc_national_guard_drill_pay(row.base));
  }
});
