/** Dependency-free 2026 basic pay lookups; monetary results are decimal strings. */
import { readFileSync } from 'node:fs';

const data = JSON.parse(readFileSync(new URL('../data/dfas_2026_basic_pay.json', import.meta.url), 'utf8'));

function cents(value) {
  if (typeof value !== 'string' && !(typeof value === 'number' && Number.isSafeInteger(value))) {
    throw new Error('Money must be a decimal string or integer, not a float or bool');
  }
  const text = String(value);
  if (!/^(?:0|[1-9]\d*)(?:\.\d{1,2})?$/.test(text)) {
    throw new Error('Money must be a nonnegative amount in whole cents');
  }
  const [dollars, fraction = ''] = text.split('.');
  return BigInt(dollars) * 100n + BigInt(fraction.padEnd(2, '0'));
}

function money(amount) {
  return `${amount / 100n}.${String(amount % 100n).padStart(2, '0')}`;
}

function roundDivide(numerator, denominator) {
  return (2n * numerator + denominator) / (2n * denominator);
}

export function get_2026_monthly_pay(grade, yos_bracket, under_4_months = false) {
  const index = data.yos_brackets.indexOf(yos_bracket);
  if (index < 0) throw new Error(`Unknown years-of-service bracket: ${yos_bracket}`);
  if (under_4_months) {
    if (grade !== 'E-1' || yos_bracket !== 'Under 2') {
      throw new Error('Under-four-month rate applies only to E-1 Under 2');
    }
    return data.e1_under_4_months;
  }
  const row = data.grades.find(item => item.grade === grade);
  if (!row) throw new Error(`Unknown grade: ${grade}`);
  const rate = row.monthly_rates[index];
  if (rate === null) throw new Error(`Rate not applicable for ${grade} ${yos_bracket}`);
  return rate;
}

export function calc_2027_cap_scenario(grade, yos_bracket, under_4_months = false) {
  const monthly = cents(get_2026_monthly_pay(grade, yos_bracket, under_4_months));
  const percent = /^O-(?:[4-9]|10)$/.test(grade) ? 105n : 106n;
  return money(roundDivide(monthly * percent, 100n));
}

export function calc_semi_monthly_split(monthly_pay) {
  const amount = cents(monthly_pay);
  const first = amount / 2n;
  return { mid_month: money(first), end_month: money(amount - first) };
}

export function calc_national_guard_drill_pay(monthly_pay) {
  const amount = cents(monthly_pay);
  return {
    one_muta: money(roundDivide(amount, 30n)),
    four_muta_weekend: money(roundDivide(amount * 4n, 30n)),
    annual_63_days: money(roundDivide(amount * 63n, 30n)),
  };
}

if (process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href) {
  const [grade, yos_bracket, flag] = process.argv.slice(2);
  if (!grade || !yos_bracket || (flag && flag !== '--under-4-months')) {
    console.error('Usage: node js/milpay.mjs GRADE "YOS BRACKET" [--under-4-months]');
    process.exitCode = 2;
  } else {
    try {
      const monthly = get_2026_monthly_pay(grade, yos_bracket, flag === '--under-4-months');
      console.log(JSON.stringify({ grade, yos_bracket, monthly_2026: monthly,
        proposed_cap_2027_not_enacted: calc_2027_cap_scenario(grade, yos_bracket, flag === '--under-4-months'),
        semi_monthly_2026: calc_semi_monthly_split(monthly),
        national_guard_2026: calc_national_guard_drill_pay(monthly) }, null, 2));
    } catch (error) {
      console.error(error.message);
      process.exitCode = 2;
    }
  }
}
