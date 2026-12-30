export const POSITIVE_NEGATIVE_UNIT = 'Negative / Positive';
export const POSITIVE_NEGATIVE_OPTIONS = ['Negative', 'Positive'];

const QUALITATIVE_TEST_KEYS = new Set([
  'hiv 1 2 antibody rapid',
  'triple h rapid hiv hbs ag hcv',
  'hepatitis b surface antigen hbs ag rapid',
  'troponin t',
  'troponin i qualitative',
  'dengue igg igm ns1 rapid',
  'stool for occult blood',
  'hepatitis c virus hcv rapid',
]);

export function normalizeTestName(name) {
  return String(name || '')
    .toLowerCase()
    .replace(/hbsag/g, 'hbs ag')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim()
    .replace(/\s+/g, ' ');
}

export function isPositiveNegativeUnit(unit) {
  return String(unit || '')
    .toLowerCase()
    .replace(/\//g, ' ')
    .trim()
    .replace(/\s+/g, ' ') === 'negative positive';
}

export function isPositiveNegativeTestName(name) {
  return QUALITATIVE_TEST_KEYS.has(normalizeTestName(name));
}

export function isPositiveNegativeResult(row) {
  if (!row) return false;
  if (isPositiveNegativeUnit(row.unit)) return true;
  return isPositiveNegativeTestName(row.test_name);
}

export function positiveNegativeChoice(value) {
  const text = String(value || '').trim().toLowerCase().replace(/[_-]+/g, ' ');
  if (!text) return '';
  if (['negative', 'non reactive', 'nonreactive'].includes(text)) return 'Negative';
  if (['positive', 'reactive'].includes(text)) return 'Positive';
  return String(value || '').trim();
}
