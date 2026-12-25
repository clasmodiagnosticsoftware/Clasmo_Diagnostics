/**
 * Age-banded reference ranges (e.g. Ammonia: newborn / child / adult in reference_range_display).
 */

function parseAgeYearsFromText(value) {
  if (value == null || value === '') return null;
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  const text = String(value);
  const yearsMatch = text.match(/(\d+)\s*(?:Y|Yr|Years?)\b/i)
    || text.match(/-(\d+)\s*\(Y\)/i)
    || text.match(/\b(\d+)\s*\(Y\)/i);
  if (yearsMatch) return Number(yearsMatch[1]);
  const bare = Number(text);
  return Number.isFinite(bare) ? bare : null;
}

/** @returns {'newborn' | 'child' | 'adult' | null} */
export function resolvePatientAgeBand(source = {}) {
  const details = source.patient_details && typeof source.patient_details === 'object'
    ? { ...source.patient_details, ...source }
    : source;

  const yearsRaw = details.age_years ?? details.patient_age ?? source.patient_age;
  let years = parseAgeYearsFromText(yearsRaw);
  if (years == null) {
    years = parseAgeYearsFromText(details.age_display ?? details.age_gender);
  }
  const months = Number(details.age_months) || 0;
  const days = Number(details.age_days) || 0;

  if (years == null) return null;
  if (years > 12) return 'adult';
  if (years >= 1) return 'child';
  return 'newborn';
}

const RANGE_TOKEN_RE = /([\d.]+\s*-\s*[\d.]+|<\s*[\d.]+|>\s*[\d.]+)/i;

function classifyAgeBandLine(line) {
  const lower = line.toLowerCase();
  if (/new\s*-?\s*born|neonat|neonate|infant|\bbaby\b|\bbabies\b/.test(lower)) return 'newborn';
  if (/\bchildren\b|\bchild\b|\bpediatric\b|\bpaediatric\b/.test(lower)) return 'child';
  if (/\badults?\b/.test(lower)) return 'adult';
  return '';
}

function rangeText(parameter, name) {
  return String(parameter?.[name] || '').trim();
}

/** @returns {{ newborn: string, child: string, adult: string }} */
export function parseAgeBandedRanges(displayText = '') {
  const bands = { newborn: '', child: '', adult: '' };
  const body = String(displayText || '').trim();
  if (!body) return bands;

  const lines = body.includes('\n') ? body.split('\n') : [body];
  lines.forEach((raw) => {
    const line = raw.trim();
    if (!line) return;
    const band = classifyAgeBandLine(line);
    if (!band) return;
    const rangeMatch = line.match(RANGE_TOKEN_RE);
    if (!rangeMatch) return;
    const token = rangeMatch[1].replace(/\s+/g, ' ').trim();
    if (!bands[band]) bands[band] = token;
  });
  return bands;
}

export function hasAgeBandedDisplay(displayText = '') {
  const bands = parseAgeBandedRanges(displayText);
  return Boolean(bands.newborn || bands.child || bands.adult);
}

/** Pick numeric range string for an age band from parameter fields + display text. */
export function selectBandedReferenceRange(parameter = {}, ageBand) {
  if (!ageBand) return '';
  const display = rangeText(parameter, 'reference_range_display');
  const banded = parseAgeBandedRanges(display);
  if (ageBand === 'newborn') {
    return rangeText(parameter, 'reference_range_newborn') || banded.newborn || '';
  }
  if (ageBand === 'child') {
    return rangeText(parameter, 'reference_range_child') || banded.child || '';
  }
  if (ageBand === 'adult') {
    return rangeText(parameter, 'reference_range_adult')
      || banded.adult
      || rangeText(parameter, 'reference_range_male')
      || rangeText(parameter, 'reference_range_female')
      || '';
  }
  return '';
}

export const VISIBLE_RANGE_KEYS = ['newborn', 'child', 'male', 'female', 'adult'];

const RANGE_LABELS = {
  newborn: 'Baby',
  child: 'Children',
  male: 'Male',
  female: 'Female',
  adult: 'Adult',
};

const RANGE_FIELD_BY_KEY = {
  newborn: 'reference_range_newborn',
  child: 'reference_range_child',
  male: 'reference_range_male',
  female: 'reference_range_female',
  adult: 'reference_range_adult',
};

export function normalizeRangeVisibility(raw) {
  if (!raw || typeof raw !== 'object' || !Object.keys(raw).length) return null;
  return VISIBLE_RANGE_KEYS.reduce((next, key) => {
    next[key] = Boolean(raw[key]);
    return next;
  }, {});
}

export function emptyRangeVisibility() {
  return VISIBLE_RANGE_KEYS.reduce((next, key) => {
    next[key] = false;
    return next;
  }, {});
}

export function formatAllReferenceRanges(parameter = {}) {
  const visibility = normalizeRangeVisibility(parameter.reference_range_visible);
  const items = VISIBLE_RANGE_KEYS.map((key) => {
    const text = String(parameter[RANGE_FIELD_BY_KEY[key]] || '').trim();
    if (!text) return null;
    if (visibility && !visibility[key]) return null;
    return { label: RANGE_LABELS[key], value: text };
  }).filter(Boolean);
  if (items.length === 1) return items[0].value;
  return items.map((item) => `${item.label}: ${item.value}`).join('\n');
}

export function rangesFromParameter(parameter = {}) {
  const display = rangeText(parameter, 'reference_range_display');
  const banded = parseAgeBandedRanges(display);
  const male = rangeText(parameter, 'reference_range_male');
  const female = rangeText(parameter, 'reference_range_female');
  const child = rangeText(parameter, 'reference_range_child') || banded.child;
  const newborn = rangeText(parameter, 'reference_range_newborn') || banded.newborn;
  let adult = rangeText(parameter, 'reference_range_adult') || banded.adult;
  if (!adult) {
    if (male && (!female || female === male)) adult = male;
    else if (!male && !female && display && !hasAgeBandedDisplay(display) && !display.includes('\n')) {
      adult = display;
    }
  }
  const savedVisible = normalizeRangeVisibility(parameter.reference_range_visible);
  const reference_range_visible = savedVisible || {
    newborn: Boolean(newborn),
    child: Boolean(child),
    male: Boolean(male),
    female: Boolean(female),
    adult: Boolean(adult),
  };
  return {
    reference_range_newborn: newborn,
    reference_range_child: child,
    reference_range_male: male,
    reference_range_female: female,
    reference_range_adult: adult,
    reference_range_visible,
  };
}