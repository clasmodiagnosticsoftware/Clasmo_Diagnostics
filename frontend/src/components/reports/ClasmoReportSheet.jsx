import letterheadBanner from '../../assets/clasmo-report-letterhead.png';
import footerBanner from '../../assets/clasmo-report-footer.png';
import {
  buildReportContext,
  isAbnormalFlag,
  resolvePatientAgeBand,
  resolveResultFlag,
  selectReferenceRange,
} from '../../utils/resultFlags';
import { formatAllReferenceRanges } from '../../utils/referenceRangeByAge';
import {
  POSITIVE_NEGATIVE_OPTIONS,
  isPositiveNegativeResult,
  isPositiveNegativeTestName,
  positiveNegativeChoice,
} from '../../utils/qualitativeResults';
import { handleResultFieldEnter } from '../../utils/resultFieldNavigation';

export const CLASMO_LETTERHEAD = {
  phones: ['+91 9272173712', '+91 8446844726'],
  email: 'Clasmodiagnostics2024@outlook.com',
  address: 'Shri. Bhagwan Mahadev Sambare Hospital, Near ITI Nachane - Kajarghati Road, Ratnagiri 415612',
  addressLines: [
    'Shri. Bhagwan Mahadev Sambare Hospital,',
    'Near ITI Nachane - Kajarghati Road,',
    'Ratnagiri 415612',
  ],
  tagline: 'Where Accuracy Saves Lives',
};

export function isOhProgesteroneTest(name = '') {
  return /17\s*-?\s*oh\s*progesterone/i.test(name);
}

function rowIsQualitative(row) {
  const fields = [
    row?.unit,
    row?.method,
    row?.reference_range,
    row?.reference_range_male,
    row?.reference_range_female,
    row?.reference_range_child,
    row?.reference_range_adult,
    row?.reference_range_newborn,
    row?.reference_range_display,
  ];
  return fields.every((value) => !(value || '').trim());
}

/** Panel reports (e.g. GFR) — letterhead + single title bar + full results table. */
export function usePanelTableLayout(title, reportExtraSections) {
  const layout = reportExtraSections?._report_layout || reportExtraSections?.report_layout;
  if (layout === 'panel') return true;
  const label = String(title || '');
  if (/\bgfr\b/i.test(label) && /glomerular\s+filtration/i.test(label)) return true;
  if (/liver\s+function\s+test/i.test(label)) return true;
  if (/thyroid\s+profile\s*-?\s*3/i.test(label)) return true;
  if (/^lipid\s+profile$/i.test(label.trim())) return true;
  if (/testosterone\s*-\s*total/i.test(label)) return true;
  if (/complete blood count\s*\(\s*cbc\s*\)/i.test(label) && !/\+/.test(label)) return true;
  return false;
}

export function isThyroidProfile3(title = '') {
  return /thyroid\s+profile\s*-?\s*3/i.test(String(title || ''));
}

/** Glycated HbA1c letterhead (dual guidance tables + average glucose box). */
export function isGlycatedHbA1cReport(title = '') {
  const label = String(title || '').trim();
  if (/glycated\s+haemoglobin|glycated\s+hemoglobin/i.test(label)) return true;
  if (/^hba1c\s+with\s+graph$/i.test(label)) return true;
  return false;
}

export function isTestosteroneTotalReport(title = '') {
  return /testosterone\s*-\s*total/i.test(String(title || '').trim());
}

const CLINICAL_BOX_INLINE_STYLE = {
  border: '1px solid #000',
  background: '#fff',
  padding: '10px 12px',
  boxSizing: 'border-box',
};

const END_MARKER_INLINE_STYLE = {
  display: 'block',
  width: '100%',
  textAlign: 'center',
  margin: '18px 0 8px',
};

const THYROID_BOX_INLINE_STYLE = {
  border: '1px solid #000',
  background: '#fff',
  padding: '8px 10px',
  boxSizing: 'border-box',
};

function formatEndMarker(text = '') {
  const raw = String(text || '').trim();
  const match = raw.match(/^~~(.+)~~$/);
  return match ? `--${match[1].trim()}--` : raw;
}

function thyroidClinicalLines(text = '') {
  return String(text || '')
    .split('\n')
    .map((line) => line.trim().replace(/^\d+\.\s*/, '').replace(/^[-•]\s*/, ''))
    .filter(Boolean);
}

function ClinicalBoxSection({ title, className = '', children }) {
  return (
    <div
      className={`clasmo-report-clinical-box${className ? ` ${className}` : ''}`}
      style={CLINICAL_BOX_INLINE_STYLE}
    >
      {title ? <h4>{title}</h4> : null}
      {children}
    </div>
  );
}

function TestosteroneClinicalNotes({ text = '' }) {
  const lines = String(text || '').split('\n').map((line) => line.trim()).filter(Boolean);
  if (!lines.length) return null;

  const blocks = [];
  let bulletRun = [];
  const flushBullets = () => {
    if (!bulletRun.length) return;
    blocks.push({ type: 'ul', lines: [...bulletRun] });
    bulletRun = [];
  };

  lines.forEach((line) => {
    if (/^-/.test(line)) {
      bulletRun.push(line.replace(/^-\s*/, ''));
      return;
    }
    flushBullets();
    if (/^in .+ patients:$/i.test(line)) {
      blocks.push({ type: 'heading', line });
      return;
    }
    blocks.push({ type: 'p', line });
  });
  flushBullets();

  return (
    <ClinicalBoxSection title="Clinical significance :" className="clasmo-report-testosterone-notes">
      {blocks.map((block) => {
        if (block.type === 'heading') {
          return <p key={block.line}><strong>{block.line}</strong></p>;
        }
        if (block.type === 'ul') {
          return (
            <ul key={block.lines[0]} className="clasmo-report-thyroid-note-list">
              {block.lines.map((item) => (
                <li key={item.slice(0, 48)}>{item}</li>
              ))}
            </ul>
          );
        }
        return (
          <p key={block.line.slice(0, 48)} style={{ whiteSpace: 'pre-wrap' }}>{block.line}</p>
        );
      })}
    </ClinicalBoxSection>
  );
}

const HBA1C_ADA_LINES = [
  'Below 5.7% : Normal',
  '5.7% - 6.4% : Prediabetic',
  '>=6.5% : Diabetic',
];

const HBA1C_DIABETIC_GUIDANCE_LINES = [
  'Below 6.5% : Good Control',
  '6.5% - 7% : Fair Control',
  '7.0% - 8% : Unsatisfactory Control',
  '>8% : Poor Control',
];

const HBA1C_AVERAGE_GLUCOSE_LINES = [
  '90 - 120 mg/dl : Good Control',
  '121 - 150 mg/dl : Fair Control',
  '151 - 180 mg/dl : Unsatisfactory Control',
  '> 180 mg/dl : Poor Control',
];

function isHbA1cGuidanceSectionKey(key = '') {
  const raw = String(key).trim();
  return /^reference range:\s*as per ada/i.test(raw)
    || /^guidance for known diabetics/i.test(raw)
    || /^average glucose/i.test(raw);
}

function hba1cSectionLines(reportExtraSections, heading, fallback) {
  if (!reportExtraSections || typeof reportExtraSections !== 'object') return fallback;
  const entry = Object.entries(reportExtraSections).find(
    ([key]) => String(key).trim().toLowerCase() === heading.toLowerCase(),
  );
  const body = entry ? String(entry[1] || '').trim() : '';
  if (!body) return fallback;
  return body.split(/\n/).map((line) => line.trim()).filter(Boolean);
}

function HbA1cGuidanceSections({ reportExtraSections }) {
  const adaLines = hba1cSectionLines(
    reportExtraSections,
    'Reference Range: As per ADA Guidelines',
    HBA1C_ADA_LINES,
  );
  const guidanceLines = hba1cSectionLines(
    reportExtraSections,
    'Guidance For Known Diabetics',
    HBA1C_DIABETIC_GUIDANCE_LINES,
  );
  const averageGlucoseLines = hba1cSectionLines(
    reportExtraSections,
    'Average glucose (mg/dl)',
    HBA1C_AVERAGE_GLUCOSE_LINES,
  );

  return (
    <>
      <div className="clasmo-report-clinical clasmo-report-hba1c-dual">
        <div className="clasmo-report-hba1c-dual-col">
          <h4>Reference Range: As per ADA Guidelines</h4>
          {adaLines.map((line) => (
            <p key={line} className="clasmo-report-hba1c-line">{line}</p>
          ))}
        </div>
        <div className="clasmo-report-hba1c-dual-col clasmo-report-hba1c-dual-col--bordered">
          <h4>Guidance For Known Diabetics</h4>
          {guidanceLines.map((line) => (
            <p key={line} className="clasmo-report-hba1c-line">{line}</p>
          ))}
        </div>
      </div>
      <div className="clasmo-report-clinical">
        <h4>Average glucose (mg/dl)</h4>
        {averageGlucoseLines.map((line) => (
          <p key={line} className="clasmo-report-hba1c-line">{line}</p>
        ))}
      </div>
    </>
  );
}

/** Qualitative panels (e.g. SPUTUM AFB) — official letterhead + TEST DESCRIPTION / RESULT table. */
export function useQualitativeLetterheadTable(title, rows, reportExtraSections) {
  const layout = reportExtraSections?._report_layout || reportExtraSections?.report_layout;
  if (layout === 'narrative' || layout === 'table' || layout === 'panel') return false;
  if (/\bfnac\b|fine needle aspiration/i.test(title || '')) return false;
  if (!rows?.length) return false;
  return rows.every((row) => rowIsQualitative(row));
}

export function useNarrativeLayout(title, rows, reportExtraSections) {
  const layout = reportExtraSections?._report_layout || reportExtraSections?.report_layout;
  if (layout === 'narrative') return true;
  if (layout === 'table') return false;
  if (useQualitativeLetterheadTable(title, rows, reportExtraSections)) return false;
  if (/\bfnac\b|fine needle aspiration/i.test(title || '')) return true;
  return false;
}

function isInterpretationSectionKey(key = '') {
  return /^interpretation$/i.test(String(key).trim());
}

/** Lines like "No AFB / 100 fields — Negative" become a two-column grading table. */
export function parseInterpretationGradingRows(text = '') {
  const body = String(text || '').trim();
  if (!body) return null;
  const rows = body.split(/\n/).map((line) => line.trim()).filter(Boolean).map((line) => {
    const match = line.match(/^(.+?)\s*(?:—|–|-)\s*(.+)$/);
    if (!match) return null;
    return { description: match[1].trim(), grade: match[2].trim() };
  }).filter(Boolean);
  return rows.length >= 2 ? rows : null;
}

function parseAgeYears(value) {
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

function parseGenderToken(value) {
  const text = String(value || '').trim().toLowerCase();
  if (!text) return '';
  if (text === 'm' || text === 'male' || /\bmale\b/.test(text)) return 'male';
  if (text === 'f' || text === 'female' || /\bfemale\b/.test(text)) return 'female';
  return '';
}

/** Resolve Male / Female / Child from registration demographics after entry. */
export function resolveReportCategory(demographics = {}) {
  const years = parseAgeYears(
    demographics.age_years
    ?? demographics.patient_age
    ?? demographics.age_display
    ?? demographics.age_gender,
  );
  const gender = parseGenderToken(
    demographics.gender
    || demographics.patient_gender
    || demographics.gender_label
    || demographics.age_gender
    || demographics.age_display,
  );

  const band = resolvePatientAgeBand(demographics);
  if (band === 'newborn') return 'newborn';
  if (band === 'child' || (years != null && years >= 1 && years <= 12)) return 'child';
  if (band === 'adult' || (years != null && years > 12)) {
    if (gender === 'female') return 'female';
    if (gender === 'male') return 'male';
    return 'adult';
  }
  if (gender === 'female') return 'female';
  if (gender === 'male') return 'male';
  return null;
}

function pickRangeForCategory(row, category) {
  const male = (row.reference_range_male || '').trim();
  const female = (row.reference_range_female || '').trim();
  const child = (row.reference_range_child || '').trim();
  const adult = (row.reference_range_adult || '').trim();
  const newborn = (row.reference_range_newborn || '').trim();
  const selected = (row.reference_range || '').trim();
  const param = {
    reference_range_male: male,
    reference_range_female: female,
    reference_range_child: child,
    reference_range_adult: adult,
    reference_range_newborn: newborn,
    reference_range: selected,
    reference_range_display: row.reference_range_display,
  };

  if (category === 'newborn') {
    const banded = selectReferenceRange(param, buildReportContext({ age_years: 0 }));
    if (banded) return banded;
  }
  if (category === 'child') {
    const banded = selectReferenceRange(param, buildReportContext({ age_years: 10 }));
    if (banded) return banded;
    return child || selected || male || female;
  }
  if (category === 'adult') {
    const banded = selectReferenceRange(param, buildReportContext({ age_years: 30 }));
    if (banded) return banded;
  }
  if (category === 'female') return female || adult || selected || male || child;
  if (category === 'male') return male || adult || selected || female || child;
  return selected || adult || male || female || child || newborn;
}

function shortReferenceFields(param) {
  return [
    (param.reference_range || '').trim(),
    (param.reference_range_male || '').trim(),
    (param.reference_range_female || '').trim(),
    (param.reference_range_child || '').trim(),
    (param.reference_range_adult || '').trim(),
    (param.reference_range_newborn || '').trim(),
  ].filter(Boolean);
}

function useDetailedReferenceBlock(text = '') {
  const body = String(text || '').trim();
  if (!body) return false;
  if (/Menstruation period|Follicular phase|Mid Luteal|post menopause/i.test(body)) return true;
    if (/\bPregnancy\b/i.test(body) && /trimester|primester/i.test(body)
      && /Follicular|Menstruation|post menopause/i.test(body)) return true;
  if (/REFERENCE GROUP|< 6 months|6 months.–.18 years|· Males|· Females/i.test(body)) return true;
  if (/Negative:\s*</i.test(body) && /equivocal/i.test(body) && /positive/i.test(body)
    && !/< 1\.0\s*:\s*Negative/i.test(body)) {
    return true;
  }
  if (/Adults/i.test(body) && (/Males|Females/i.test(body))) return true;
  if (/Iron Deficiency/i.test(body) && /Iron Overload/i.test(body)) return true;
  return false;
}

/** Range text for the results table (panel-style refs render in a block below the table). */
export function referenceInterval(param, demographics = {}) {
  const ageBand = resolvePatientAgeBand(demographics);
  if (ageBand) {
    const ranged = selectReferenceRange(param, buildReportContext(demographics));
    if (ranged) return ranged;
  }

  const category = resolveReportCategory(demographics);
  if (category) return pickRangeForCategory(param, category);

  const display = (param.reference_range_display || '').trim();
  const shorts = shortReferenceFields(param);
  const listed = formatAllReferenceRanges(param);

  if (display && useDetailedReferenceBlock(display)) {
    return shorts[0] || '';
  }
  if (listed) return listed;
  if (display) return display;
  return shorts[0] || '';
}

function isSpuriousParameterRow(row) {
  const name = (row.parameter_name || '').trim();
  if (/^\d+\s+AU\/mL or less$/i.test(name)) return true;
  if (/^(mL|ML)$/i.test(name)) return true;
  const sample = (row.sample_value || '').trim();
  if (!name && sample) return true;
  if (/^(Negative|Equivocal|Positive)\b/i.test(sample) && !name) return true;
  return false;
}

function isReferenceRangeSectionKey(key = '') {
  const raw = String(key).trim();
  return /^reference\s*range$/i.test(raw) || /^reference$/i.test(raw);
}

function referenceRangeExtraText(reportExtraSections) {
  if (!reportExtraSections || typeof reportExtraSections !== 'object') return '';
  for (const [heading, text] of Object.entries(reportExtraSections)) {
    if (isReferenceRangeSectionKey(heading) && String(text || '').trim()) {
      return String(text).trim();
    }
  }
  return '';
}

function detailedReferenceBlockText(sheetRows, reportExtraSections) {
  const extra = referenceRangeExtraText(reportExtraSections);
  if (extra && useDetailedReferenceBlock(extra)) return extra;

  const row = sheetRows.find((r) => (r.reference_range_display || '').trim());
  const display = (row?.reference_range_display || '').trim();
  if (display && useDetailedReferenceBlock(display)) return display;
  return '';
}

function normalizeReferenceLines(text) {
  let body = String(text || '').trim();
  if (!body) return [];
  if (!body.includes('\n') && /Negative:\s*</i.test(body) && /equivocal/i.test(body)) {
    body = body
      .replace(/\s*(Negative:)/gi, '\n$1')
      .replace(/\s*(equivocal:)/gi, '\n$1')
      .replace(/\s*(positive:)/gi, '\n$1');
  }
  if (!body.includes('\n') && /REFERENCE GROUP|< 6 months/i.test(body)) {
    body = body
      .replace(/\s*(< 6 months)/gi, '\n$1')
      .replace(/\s*(6 months)/gi, '\n$1')
      .replace(/\s*(Adults)/gi, '\n$1')
      .replace(/\s*(·\s*Males)/gi, '\n$1')
      .replace(/\s*(·\s*Females)/gi, '\n$1');
  }
  if (!body.includes('\n') && /Mild Decrease|Moderate to Severe Decrease/i.test(body)) {
    body = body
      .replace(/\s*(\>=\s*\d+\s*:)/gi, '\n$1')
      .replace(/\s*(\d+\s*-\s*\d+\s*:)/gi, '\n$1');
  }
  if (!body.includes('\n') && /Menstruation period|Pregnancy/i.test(body)) {
    body = body
      .replace(/\s+(Menstruation period)/gi, '\n$1')
      .replace(/\s+(Pregnancy)\s+/gi, '\n$1\n')
      .replace(/\s+(Follicular phase)/gi, '\n$1')
      .replace(/\s+(Luteal phase)/gi, '\n$1')
      .replace(/\s+(Mid Luteal phase)/gi, '\n$1')
      .replace(/\s+(post menopause)/gi, '\n$1')
      .replace(/\s+((?:frist|first)\s+primester)/gi, '\n$1')
      .replace(/\s+(second\s+trimester)/gi, '\n$1')
      .replace(/\s+(third\s+trimester)/gi, '\n$1');
  }
  return body.split('\n').map((line) => line.trim()).filter((line) => line && line !== '. - .');
}

function ReferenceRangeDetailBlock({ text }) {
  const lines = normalizeReferenceLines(text);
  if (!lines.length) return null;
  return (
    <div className="clasmo-report-clinical clasmo-report-ref-detail">
      <h4>Reference Range</h4>
      <div className="clasmo-report-ref-detail-body">
        {lines.map((line) => {
          if (/^(Menstruation period|Pregnancy|Pregnancy Ranges|REFERENCE GROUP|Adults)$/i.test(line)) {
            return <div key={line} className="clasmo-report-ref-detail-heading"><strong>{line}</strong></div>;
          }
          if (/^Reference Range\s*:?$/i.test(line)) {
            return null;
          }
          return <div key={line}>{line}</div>;
        })}
      </div>
    </div>
  );
}

function ReferenceRangeCell({ param, demographics = {} }) {
  const text = referenceInterval(param, demographics);
  if (!text) return null;
  if (String(text).includes('\n')) {
    return (
      <div className="clasmo-report-ref-cell">
        {String(text).split('\n').map((line) => {
          const trimmed = line.trim();
          if (!trimmed) return null;
          return <div key={trimmed}>{trimmed}</div>;
        })}
      </div>
    );
  }
  return text;
}

function formatExtraSectionHeading(heading = '') {
  const raw = String(heading || '').trim();
  if (!raw) return '';
  if (/^comments?$/i.test(raw)) return 'Comments :';
  if (/^clinical\s+significance$/i.test(raw)) return 'Clinical significance :';
  if (/^clinical\s+information$/i.test(raw)) return 'Clinical Information:';
  if (/^interpretation$/i.test(raw)) return 'Interpretation:';
  if (/^reference\s*range$/i.test(raw)) return 'Reference Range :';
  return raw.endsWith(':') ? raw : `${raw}:`;
}

function referenceRowsForParameter(row, category) {
  const name = (row.parameter_name || '').trim();
  const male = (row.reference_range_male || '').trim();
  const female = (row.reference_range_female || '').trim();
  const child = (row.reference_range_child || '').trim();
  const adult = (row.reference_range_adult || '').trim();
  const newborn = (row.reference_range_newborn || '').trim();
  const selected = (row.reference_range || '').trim();
  const demographicCount = [male, female, child, adult, newborn].filter(Boolean).length;

  // Before patient entry: hide Male / Female / Child triples.
  if (!category) {
    if (demographicCount > 1) return [];
    if (male && !female && !child && !adult && !newborn) {
      return [{ category: name || 'Reference', range: male }];
    }
    if (female && !male && !child && !adult && !newborn) {
      return [{ category: name || 'Reference', range: female }];
    }
    if (child && !male && !female && !adult && !newborn) {
      return [{ category: name || 'Reference', range: child }];
    }
    if (adult && !male && !female && !child && !newborn) {
      return [{ category: name || 'Reference', range: adult }];
    }
    if (newborn && !male && !female && !child && !adult) {
      return [{ category: name || 'Reference', range: newborn }];
    }
    if (selected) return [{ category: name || 'Reference', range: selected }];
    return [];
  }

  const range = pickRangeForCategory(row, category);
  if (!range) return [];

  const label = category === 'child' ? 'Child' : category === 'female' ? 'Female' : 'Male';
  // Keep plain parameter name when only one demographic range exists.
  if (demographicCount <= 1 && !selected) {
    return [{ category: name || label, range }];
  }
  return [{ category: name ? `${name} — ${label}` : label, range }];
}

const OH_CATEGORY_RANGES = [
  { category: '< 1 yr', range: '< 3.00' },
  { category: '> 1 yr', range: '< 2.00' },
  { category: 'Adult Males', range: '0.63 - 2.15' },
  { category: 'Postmenopausal Females', range: '0.19 - 0.71' },
];

const OH_PREMENOPAUSAL_RANGES = [
  { category: 'Follicular phase', range: '0.32 - 1.47' },
  { category: 'Luteal phase', range: '0.25 - 2.91' },
  { category: 'Contraception', range: '0.20 - 1.90' },
];

/** Exact clinical text from official Clasmo 17 OH letterhead PDF. */
const OH_CLINICAL_PARAS = [
  'The adrenal glands, ovaries, testes, and placenta produce OHPG. It is hydroxylated at the 11 and 21 '
  + 'position to produce cortisol. Deficiency of either 11- or 21-hydroxylase results in decreased cortisol '
  + 'synthesis, and feedback inhibition of adrenocorticotropic hormone (ACTH) secretion is lost. Consequent '
  + 'increased pituitary release of ACTH increases production of OHPG. But, if 17-alpha-hydroxylase or '
  + '3-beta-hydroxysteroid dehydrogenase type 2 are deficient, OHPG levels are low with possible increase in '
  + 'progesterone or pregnenolone respectively.',
  'OHPG is bound to both corticosteroid binding globulin and albumin and total OHPG is measured in this assay. '
  + 'OHPG is converted to pregnanetriol, which is conjugated and excreted in the urine. In all instances, more '
  + 'specific tests are available to diagnose disorders or steroid metabolism than pregnanetriol measurement.',
];

function demoValue(value) {
  const text = value != null ? String(value).trim() : '';
  if (text && text !== '—') return { text, blank: false };
  return { text: '', blank: true };
}

/** Department line between the test title and the TEST DESCRIPTION row. */
export function reportDepartmentLabel(title = '') {
  const text = String(title || '');
  if (/complete blood count|\bcbc\b|haemogram|hemogram/i.test(text)) return 'Hematology';
  return '';
}

/** Clean test/INV titles so print wrap does not orphan ")" after a stray space. */
export function formatReportTitle(name = '') {
  return String(name || '')
    .replace(/\s+/g, ' ')
    .replace(/\(\s+/g, '(')
    .replace(/\s+\)/g, ')')
    .trim();
}

function Field({ label, value, blank, className = '' }) {
  return (
    <div className={`clasmo-report-field${className ? ` ${className}` : ''}`}>
      <span className="clasmo-report-field-label">{label}</span>
      <strong className={blank ? 'is-placeholder' : ''}>{value}</strong>
    </div>
  );
}

function narrativeSectionText(row, editable, values, onValueChange, { showSampleValues = false } = {}) {
  if (editable) {
    const id = row.id ?? row.parameter_id;
    return values[id] ?? values[row.parameter_id] ?? '';
  }
  if (row.result != null && String(row.result).trim() !== '') {
    return String(row.result).trim();
  }
  if (showSampleValues && row.sample_value) {
    return String(row.sample_value).trim();
  }
  return '';
}

function abnormalResultClass(flag) {
  return isAbnormalFlag(flag) ? 'clasmo-report-result-abnormal' : '';
}

function resultDisplay(row, editable, values, onValueChange, {
  showSampleValues = false,
  demographics = {},
} = {}) {
  const reportContext = buildReportContext(demographics);

  if (editable) {
    const fieldId = row.id ?? row.parameter_id;
    const currentValue = values[fieldId] ?? '';
    const flag = resolveResultFlag(row, currentValue, reportContext);
    if (isPositiveNegativeResult(row)) {
      const choice = positiveNegativeChoice(currentValue);
      return (
        <select
          className={`clasmo-report-result-input clasmo-report-result-select ${abnormalResultClass(flag)}`.trim()}
          value={choice}
          onChange={(e) => onValueChange?.(fieldId, e.target.value)}
          onKeyDown={handleResultFieldEnter}
          aria-label={`Result for ${row.parameter_name}`}
        >
          <option value="">Select</option>
          {POSITIVE_NEGATIVE_OPTIONS.map((option) => (
            <option key={option} value={option}>{option}</option>
          ))}
          {currentValue && !POSITIVE_NEGATIVE_OPTIONS.includes(choice) ? (
            <option value={currentValue}>{currentValue}</option>
          ) : null}
        </select>
      );
    }
    return (
      <input
        type="text"
        className={`clasmo-report-result-input ${abnormalResultClass(flag)}`.trim()}
        value={currentValue}
        onChange={(e) => onValueChange?.(fieldId, e.target.value)}
        onKeyDown={handleResultFieldEnter}
        readOnly={Boolean(row.calculated)}
        aria-label={`Result for ${row.parameter_name}`}
      />
    );
  }
  if (row.result != null && String(row.result).trim() !== '') {
    const text = String(row.result).trim();
    const flag = resolveResultFlag(row, text, reportContext);
    return (
      <strong className={abnormalResultClass(flag) || undefined}>
        {row.result}
      </strong>
    );
  }
  if (showSampleValues && row.sample_value) {
    const text = String(row.sample_value).trim();
    const flag = resolveResultFlag(row, text, reportContext);
    const multiline = text.includes('\n') ? 'clasmo-report-result-multiline' : '';
    return (
      <strong
        className={`${multiline} ${abnormalResultClass(flag)}`.trim()}
        title="Example sample value"
      >
        {text}
      </strong>
    );
  }
  return <span className="report-result-placeholder">&nbsp;</span>;
}

function ReferenceRangeTables({ rows, rangeHeading = 'RANGE', category = null }) {
  const items = rows.flatMap((row) => referenceRowsForParameter(row, category));
  if (!items.length) return null;
  const midpoint = Math.ceil(items.length / 2);
  const columns = items.length === 1 ? [items] : [items.slice(0, midpoint), items.slice(midpoint)];
  return (
    <div className={`clasmo-report-ref-blocks${columns.length === 1 ? ' clasmo-report-ref-blocks--single' : ''}`}>
      {columns.map((column, index) => (
        <table key={column[0]?.category || index} className="clasmo-report-dual-ref clasmo-report-dual-ref--half">
          <thead>
            <tr>
              <th>CATEGORY</th>
              <th>{rangeHeading}</th>
            </tr>
          </thead>
          <tbody>
            {column.map((item) => (
              <tr key={`${item.category}-${item.range}`}>
                <td>{item.category}</td>
                <td>{item.range}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ))}
    </div>
  );
}

function ThyroidProfile3ReferenceTables() {
  return (
    <div className="clasmo-report-ref-blocks clasmo-report-thyroid-refs">
      <div className="clasmo-report-thyroid-ref-panel" style={THYROID_BOX_INLINE_STYLE}>
        <p className="clasmo-report-thyroid-ref-title">
          <strong>Thyroid hormone status during pregnancy:</strong>
        </p>
        <table className="clasmo-report-dual-ref clasmo-report-dual-ref--half clasmo-report-thyroid-table">
          <thead>
            <tr>
              <th>Pregnancy</th>
              <th>T3</th>
              <th>T4</th>
              <th>TSH</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>1st Trimester</td>
              <td>0.70-1.80</td>
              <td>6-16.5</td>
              <td>0.37 - 3.6</td>
            </tr>
            <tr>
              <td>2nd &amp; 3rd Trimester</td>
              <td>0.80-2.00</td>
              <td>6-18.5</td>
              <td>0.38 - 4.04</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div className="clasmo-report-thyroid-ref-panel" style={THYROID_BOX_INLINE_STYLE}>
        <p className="clasmo-report-thyroid-ref-title">
          <strong>Reference ranges by Age</strong>
        </p>
        <table className="clasmo-report-dual-ref clasmo-report-dual-ref--half clasmo-report-thyroid-table">
          <thead>
            <tr>
              <th>Age</th>
              <th>Reference Range</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>0-5 days</td><td>0.7-15.2</td></tr>
            <tr><td>6 days-2 months</td><td>0.7-11.0</td></tr>
            <tr><td>3-11 months</td><td>0.7-8.4</td></tr>
            <tr><td>1-5 years</td><td>0.7-6.0</td></tr>
            <tr><td>6-10 years</td><td>0.6-4.8</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}

function OhReferenceTables() {
  return (
    <div className="clasmo-report-ref-blocks">
      <table className="clasmo-report-dual-ref clasmo-report-dual-ref--half">
        <thead>
          <tr>
            <th>CATEGORY</th>
            <th>RANGE (NG/ML)</th>
          </tr>
        </thead>
        <tbody>
          {OH_CATEGORY_RANGES.map((row) => (
            <tr key={row.category}>
              <td>{row.category}</td>
              <td>{row.range}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <table className="clasmo-report-dual-ref clasmo-report-dual-ref--half">
        <thead>
          <tr>
            <th>PREMENOPAUSAL FEMALES</th>
            <th>RANGE (NG/ML)</th>
          </tr>
        </thead>
        <tbody>
          {OH_PREMENOPAUSAL_RANGES.map((row) => (
            <tr key={row.category}>
              <td>{row.category}</td>
              <td>{row.range}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * Shared Clasmo report shell matching the official 17 OH Progesterone letterhead PDF.
 * Letterhead + footer graphics are identical for every test; only title/params/notes change.
 */
export default function ClasmoReportSheet({
  title,
  sampleType = 'General',
  demographics = {},
  rows = [],
  isLive = false,
  isSample = true,
  loading = false,
  emptyMessage = 'No parameters for this test yet.',
  showReferenceColumn = true,
  showLetterhead = true,
  footerNote = '',
  actions = null,
  linkedFiles = null,
  editable = false,
  values = {},
  onValueChange,
  reportNote = '',
  reportComments = '',
  clinicalSignificance = '',
  reportExtraSections = null,
}) {
  const displayTitle = formatReportTitle(title);
  const departmentLabel = reportDepartmentLabel(displayTitle);
  const isOh = isOhProgesteroneTest(displayTitle);
  const isThyroidProfile3Report = isThyroidProfile3(displayTitle);
  const isHbA1cReport = isGlycatedHbA1cReport(displayTitle);
  const isTestosteroneTotal = isTestosteroneTotalReport(displayTitle);
  const rawSample = Array.isArray(sampleType) ? sampleType.join(', ') : (sampleType || '');
  const sampleLabel = (rawSample && rawSample !== 'General')
    ? rawSample
    : (isOh ? 'Serum' : (rawSample || 'General'));

  const interpretationSource = reportExtraSections && typeof reportExtraSections === 'object'
    ? (reportExtraSections.INTERPRETATION
      || reportExtraSections.Interpretation
      || reportExtraSections.interpretation
      || '')
    : '';
  const interpretationGradingRows = isThyroidProfile3Report
    ? null
    : parseInterpretationGradingRows(interpretationSource);

  const extraSections = reportExtraSections && typeof reportExtraSections === 'object'
    ? Object.entries(reportExtraSections).filter(
      ([heading, text]) => !String(heading).startsWith('_')
        && !isReferenceRangeSectionKey(heading)
        && !(isHbA1cReport && isHbA1cGuidanceSectionKey(heading))
        && !(interpretationGradingRows && isInterpretationSectionKey(heading))
        && !(isThyroidProfile3Report && isInterpretationSectionKey(heading))
        && String(text || '').trim(),
    )
    : [];

  const clinicalCustom = (clinicalSignificance || '').trim();
  const clinicalParas = clinicalCustom
    ? (isThyroidProfile3Report
      ? thyroidClinicalLines(clinicalCustom)
      : clinicalCustom.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean))
    : (isOh ? OH_CLINICAL_PARAS : []);

  const preparedRows = rows.filter((row) => {
    if (isSpuriousParameterRow(row)) return false;
    return Boolean((row.parameter_name || '').trim());
  });
  const sourceRows = preparedRows.length ? preparedRows : rows;

  const sheetRows = (!loading && !sourceRows.length && isOh)
    ? [{
      id: 'ohpg-default',
      parameter_name: displayTitle || '17 OH Progesterone',
      method: 'CLIA',
      unit: 'ng/mL',
      result: '',
    }]
    : sourceRows.map((row) => (
      isOh
        ? {
          ...row,
          method: row.method || 'CLIA',
          unit: row.unit || 'ng/mL',
          parameter_name: row.parameter_name || displayTitle,
        }
        : row
    ));

  const hidePositiveNegativeRanges = isPositiveNegativeTestName(displayTitle)
    || (sheetRows.length > 0 && sheetRows.every((row) => isPositiveNegativeResult({
      ...row,
      test_name: row.test_name || displayTitle,
    })));
  const referenceDetailText = hidePositiveNegativeRanges
    ? ''
    : detailedReferenceBlockText(sheetRows, reportExtraSections);
  const referenceExtraPlain = (() => {
    if (hidePositiveNegativeRanges) return '';
    const extra = referenceRangeExtraText(reportExtraSections);
    if (!extra || extra === referenceDetailText) return '';
    if (referenceDetailText) return '';
    return extra;
  })();
  const showPositiveNegativeReferenceColumn = showReferenceColumn && !hidePositiveNegativeRanges;

  const isPanelTable = !isOh && usePanelTableLayout(displayTitle, reportExtraSections);
  const isQualitativeTable = !isOh && useQualitativeLetterheadTable(
    displayTitle,
    sheetRows,
    reportExtraSections,
  );
  const isNarrative = !isOh && !isQualitativeTable
    && useNarrativeLayout(displayTitle, sheetRows, reportExtraSections);

  const endOfReport = formatEndMarker(reportComments);
  const isEndMarker = /^~~.+~~$/.test((reportComments || '').trim())
    || /^--.+--$/.test(endOfReport);
  const showCommentsBlock = Boolean(reportComments) && !isEndMarker;

  const ptName = demoValue(demographics.patient_name);
  const ageSex = demoValue(demographics.age_gender || demographics.age_display);
  const refBy = demoValue(demographics.doctor_name);
  const regNo = demoValue(demographics.lab_code);
  const barcode = demoValue(demographics.barcode);
  const regDate = demoValue(demographics.registration_date);
  const repDate = demoValue(demographics.reported_on);
  const collTime = demoValue(demographics.sample_collected_at);
  const patientType = demoValue(demographics.patient_type);
  const affiliation = demoValue(demographics.affiliation);
  const pathologistName = demoValue(demographics.pathologist_name);

  const sharedUnit = sheetRows.length
    && sheetRows.every((row) => (row.unit || '') === (sheetRows[0].unit || ''))
    ? (sheetRows[0].unit || '')
    : '';
  const rangeHeading = sharedUnit ? `RANGE (${sharedUnit})` : 'RANGE';
  const patientCategory = resolveReportCategory(demographics);

  return (
    <>
    <article className={`clasmo-report-sheet clasmo-report-sheet--a4 clasmo-report-sheet--ohpg print-clasmo-report${showLetterhead ? '' : ' clasmo-report-sheet--no-letterhead'}`}>
      {showLetterhead ? (
        <div className="clasmo-report-sidetext" aria-hidden="true">CLASMO DIAGNOSTICS</div>
      ) : null}

      {showLetterhead ? (
        <header className="clasmo-report-letterhead">
          <img
            src={letterheadBanner}
            alt="Clasmo Diagnostics"
            className="clasmo-report-letterhead-banner"
          />
        </header>
      ) : null}

      <div className="clasmo-report-status-row no-print">
        <strong>{isLive ? 'PATIENT REPORT' : (isSample ? 'SAMPLE REPORT' : 'LABORATORY REPORT')}</strong>
        <span>
          {showLetterhead
            ? 'Official Clasmo letterhead — Print / PDF matches this format'
            : 'Without letterhead — Print / PDF'}
        </span>
      </div>

      {linkedFiles}

      <div className="clasmo-report-body">
        <div className="clasmo-report-patient-block">
          <div className="clasmo-report-patient-col">
            <Field label="PT Name:" value={ptName.text} blank={ptName.blank} />
            <Field label="Age / Sex:" value={ageSex.text} blank={ageSex.blank} />
            <Field label="Ref By:" value={refBy.text} blank={refBy.blank} />
            <Field label="Type:" value={patientType.text} blank={patientType.blank} />
          </div>
          <div className="clasmo-report-patient-col">
            <Field label="Reg No:" value={regNo.text} blank={regNo.blank} />
            <Field label="Barcode:" value={barcode.text} blank={barcode.blank} />
            <Field label="INV:" value={displayTitle} blank={false} className="clasmo-report-field--inv" />
            <Field label="Activity:" value={affiliation.text} blank={affiliation.blank} />
          </div>
          <div className="clasmo-report-patient-col">
            <Field label="Reg. Date:" value={regDate.text} blank={regDate.blank} />
            <Field label="Coll. Time:" value={collTime.text} blank={collTime.blank} />
            <Field label="Rep. Date:" value={repDate.text} blank={repDate.blank} />
            <Field label="Sample:" value={sampleLabel} blank={false} />
          </div>
        </div>

        {!isNarrative && !isQualitativeTable && isPanelTable ? (
          <h3 className="clasmo-report-test-title">{displayTitle}</h3>
        ) : null}

        {!isNarrative && !isQualitativeTable && !isPanelTable ? (
          <h3 className="clasmo-report-test-title">{displayTitle}</h3>
        ) : null}

        {isQualitativeTable ? (
          <h3 className="clasmo-report-test-title">{displayTitle}</h3>
        ) : null}

        {departmentLabel && !isNarrative ? (
          <div className="clasmo-report-department">{departmentLabel}</div>
        ) : null}

        {loading && <p className="clasmo-report-loading">Loading parameters…</p>}
        {!loading && !sheetRows.length && (
          <p className="clasmo-report-loading">{emptyMessage}</p>
        )}

        {!loading && sheetRows.length > 0 && isNarrative ? (
          <div className="clasmo-report-narrative">
            <div className="clasmo-report-narrative-title">{displayTitle.toUpperCase()}</div>
            {sheetRows.map((row) => {
              const key = row.id || row.parameter_id || row.parameter_name;
              const body = narrativeSectionText(row, editable, values, onValueChange, {
                showSampleValues: isSample && !isLive,
              });
              const label = (row.parameter_name || '').trim();
              const labelText = `${label}${label.endsWith(':') ? '' : ':'}`;
              return (
                <div key={key} className="clasmo-report-narrative-section clasmo-report-narrative-section--block">
                  <strong>{labelText}</strong>
                  {body ? (
                    <span className="clasmo-report-narrative-body">{body}</span>
                  ) : (
                    <span className="clasmo-report-narrative-free" aria-hidden="true" />
                  )}
                </div>
              );
            })}
            {endOfReport ? (
              <p className="clasmo-report-end-marker" style={END_MARKER_INLINE_STYLE}>{endOfReport}</p>
            ) : null}
          </div>
        ) : null}

        {!loading && sheetRows.length > 0 && !isNarrative && isQualitativeTable ? (
          <table className="clasmo-report-table clasmo-report-table--qualitative">
            <thead>
              <tr>
                <th>TEST DESCRIPTION</th>
                <th>RESULT</th>
              </tr>
            </thead>
            <tbody>
              {sheetRows.map((row) => {
                const key = row.id || row.parameter_id || row.parameter_name;
                return (
                  <tr key={key}>
                    <td>
                      <strong className="clasmo-report-param-name">{row.parameter_name}</strong>
                    </td>
                    <td className="clasmo-report-result-cell">
                      {resultDisplay(row, editable, values, onValueChange, {
                        showSampleValues: isSample && !isLive,
                        demographics,
                      })}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        ) : null}

        {interpretationGradingRows ? (
          <div className="clasmo-report-interpretation">
            <h4>Interpretation :</h4>
            <table className="clasmo-report-table clasmo-report-table--qualitative">
              <thead>
                <tr>
                  <th>TEST DESCRIPTION</th>
                  <th>RESULT</th>
                </tr>
              </thead>
              <tbody>
                {interpretationGradingRows.map((row) => (
                  <tr key={row.description}>
                    <td>{row.description}</td>
                    <td className="clasmo-report-result-cell"><strong>{row.grade}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}

        {!loading && sheetRows.length > 0 && !isNarrative && !isQualitativeTable ? (
          <table className={`clasmo-report-table${showPositiveNegativeReferenceColumn ? ' clasmo-report-table--with-ref' : ''}`}>
            <thead>
              <tr>
                <th>TEST DESCRIPTION</th>
                <th>RESULT</th>
                <th>UNITS</th>
                {showPositiveNegativeReferenceColumn && <th>BIO. REF. RANGES</th>}
              </tr>
            </thead>
            <tbody>
              {sheetRows.map((row) => {
                const key = row.id || row.parameter_id || row.parameter_name;
                return (
                  <tr key={key}>
                    <td>
                      <strong className="clasmo-report-param-name">{row.parameter_name}</strong>
                      {row.method ? <div className="clasmo-report-method">Method: {row.method}</div> : null}
                    </td>
                    <td className="clasmo-report-result-cell">
                      {resultDisplay(row, editable, values, onValueChange, {
                        showSampleValues: isSample && !isLive,
                        demographics,
                      })}
                    </td>
                    <td>{row.unit || ''}</td>
                    {showPositiveNegativeReferenceColumn && (
                      <td>
                        <ReferenceRangeCell param={row} demographics={demographics} />
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        ) : null}

        {isOh ? <OhReferenceTables /> : null}
        {!isOh && isThyroidProfile3Report ? <ThyroidProfile3ReferenceTables /> : null}
        {!isOh && !isThyroidProfile3Report && (
          !isQualitativeTable && !showReferenceColumn && !hidePositiveNegativeRanges && (
            <ReferenceRangeTables
              rows={sheetRows}
              rangeHeading={rangeHeading}
              category={patientCategory}
            />
          )
        )}

        {!isOh && !isThyroidProfile3Report && !isHbA1cReport && (referenceDetailText || referenceExtraPlain) ? (
          <ReferenceRangeDetailBlock text={referenceDetailText || referenceExtraPlain} />
        ) : null}

        {isHbA1cReport ? <HbA1cGuidanceSections reportExtraSections={reportExtraSections} /> : null}

        {reportNote ? (
          <ClinicalBoxSection title="Note :">
            <p style={{ whiteSpace: 'pre-wrap' }}>{reportNote}</p>
          </ClinicalBoxSection>
        ) : null}

        {showCommentsBlock ? (
          <div className="clasmo-report-clinical">
            <h4>Comments :</h4>
            <p style={{ whiteSpace: 'pre-wrap' }}>{reportComments}</p>
          </div>
        ) : null}

        {extraSections.map(([heading, text]) => (
          <div key={heading} className="clasmo-report-clinical">
            <h4>{formatExtraSectionHeading(heading)}</h4>
            <p style={{ whiteSpace: 'pre-wrap' }}>{text}</p>
          </div>
        ))}

        {clinicalParas.length > 0 && isThyroidProfile3Report ? (
          <ClinicalBoxSection className="clasmo-report-thyroid-notes">
            <ul className="clasmo-report-thyroid-note-list">
              {clinicalParas.map((para) => (
                <li key={para.slice(0, 48)}>{para}</li>
              ))}
            </ul>
          </ClinicalBoxSection>
        ) : null}
        {clinicalCustom && isTestosteroneTotal ? (
          <TestosteroneClinicalNotes text={clinicalCustom} />
        ) : null}
        {clinicalParas.length > 0 && !isThyroidProfile3Report && !isTestosteroneTotal ? (
          <ClinicalBoxSection title="Clinical significance :">
            {clinicalParas.map((para) => (
              <p key={para.slice(0, 48)} style={{ whiteSpace: 'pre-wrap' }}>{para}</p>
            ))}
          </ClinicalBoxSection>
        ) : null}

        {!isNarrative && isEndMarker ? (
          <p className="clasmo-report-end-marker" style={END_MARKER_INLINE_STYLE}>{endOfReport}</p>
        ) : null}

        <div className="clasmo-report-signoff">
          <div className="clasmo-report-signoff-block">
            <div className="clasmo-report-signoff-line">
              {pathologistName.blank ? '' : pathologistName.text}
            </div>
            <div className="clasmo-report-signoff-name">
              {pathologistName.blank ? 'Pathologist' : pathologistName.text}
            </div>
            <div className="clasmo-report-signoff-role">Pathologist Signature</div>
          </div>
        </div>
      </div>

      {showLetterhead ? (
        <footer className="clasmo-report-footer">
          <img
            src={footerBanner}
            alt="Clasmo Diagnostics contact"
            className="clasmo-report-footer-banner"
          />
        </footer>
      ) : null}
    </article>

    {(footerNote || actions) ? (
      <div className="clasmo-report-screen-footer no-print">
        {footerNote ? <p>{footerNote}</p> : null}
        {actions ? <div className="clasmo-report-actions">{actions}</div> : null}
      </div>
    ) : null}
    </>
  );
}

function waitForImages(root) {
  const imgs = Array.from(root.querySelectorAll('img'));
  return Promise.all(
    imgs.map((img) => {
      if (img.complete) return Promise.resolve();
      return (img.decode?.().catch(() => {})
        || new Promise((resolve) => {
          img.onload = resolve;
          img.onerror = resolve;
        }));
    }),
  );
}

function printClasmoReportInPlace() {
  const body = document.body;
  body.classList.add('printing-clasmo-report');
  const cleanup = () => {
    body.classList.remove('printing-clasmo-report');
    window.removeEventListener('afterprint', cleanup);
  };
  window.addEventListener('afterprint', cleanup);
  window.print();
  window.setTimeout(cleanup, 1500);
}

async function inlineImagesInClone(clone) {
  const imgs = Array.from(clone.querySelectorAll('img'));
  await Promise.all(imgs.map(async (img) => {
    const src = img.getAttribute('src');
    if (!src || src.startsWith('data:')) return;
    try {
      const absolute = new URL(src, window.location.href).href;
      const response = await fetch(absolute);
      const blob = await response.blob();
      const dataUrl = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = reject;
        reader.readAsDataURL(blob);
      });
      img.setAttribute('src', dataUrl);
    } catch {
      img.setAttribute('src', new URL(src, window.location.href).href);
    }
  }));
}

/** Copy live input/textarea values onto the DOM so print uses the numbers on screen. */
export function syncPrintableFieldValues(root = document) {
  root.querySelectorAll('input, textarea').forEach((field) => {
    if (field.tagName === 'TEXTAREA') {
      field.textContent = field.value || '';
      return;
    }
    if (field.type === 'checkbox' || field.type === 'radio') {
      if (field.checked) field.setAttribute('checked', 'checked');
      else field.removeAttribute('checked');
      return;
    }
    field.setAttribute('value', field.value ?? '');
  });
}

function cloneReportSheet(sheet) {
  syncPrintableFieldValues(sheet);
  const clone = sheet.cloneNode(true);
  clone.querySelectorAll('.no-print').forEach((node) => node.remove());
  clone.querySelectorAll('img').forEach((img) => {
    const src = img.getAttribute('src');
    if (src) img.setAttribute('src', new URL(src, window.location.href).href);
  });
  applyReportTitleBarStyles(clone);
  applyReportTableHeaderStyles(clone);
  applyReportParameterNameStyles(clone);
  applyReportClinicalBoxStyles(clone);
  applyReportEndMarkerStyles(clone);
  return clone;
}

async function collectClasmoReportSheetClones({ inlineImages = false } = {}) {
  const root = document.querySelector('.print-clasmo-reports-root');
  const sheets = root
    ? Array.from(root.querySelectorAll('.print-clasmo-report'))
    : Array.from(document.querySelectorAll('.print-clasmo-report'));
  if (!sheets.length) {
    throw new Error('No report sheet is ready to print.');
  }

  await Promise.all(sheets.map((sheet) => waitForImages(sheet)));

  const clones = [];
  for (const sheet of sheets) {
    const clone = cloneReportSheet(sheet);
    if (inlineImages) {
      await inlineImagesInClone(clone);
    }
    clones.push(clone.outerHTML);
  }
  return clones;
}

const CLASMO_REPORT_TITLE_BAR_BG = '#d6eef7';
const CLASMO_REPORT_TITLE_BAR_BORDER = '#9ebed0';

function applyReportTitleBarStyles(root) {
  root.querySelectorAll('.clasmo-report-test-title').forEach((node) => {
    node.style.background = CLASMO_REPORT_TITLE_BAR_BG;
    node.style.border = `1px solid ${CLASMO_REPORT_TITLE_BAR_BORDER}`;
    node.style.webkitPrintColorAdjust = 'exact';
    node.style.printColorAdjust = 'exact';
  });
}

function applyReportTableHeaderStyles(root) {
  root.querySelectorAll('.clasmo-report-table th').forEach((node) => {
    node.style.fontWeight = '800';
  });
}

function applyReportParameterNameStyles(root) {
  root.querySelectorAll('.clasmo-report-param-name').forEach((node) => {
    node.style.fontWeight = '800';
    node.style.color = '#000';
  });
}

function applyReportClinicalBoxStyles(root) {
  root.querySelectorAll('.clasmo-report-clinical-box').forEach((node) => {
    node.style.setProperty('border', '1px solid #000', 'important');
    node.style.setProperty('background', '#fff', 'important');
    node.style.setProperty('padding', '10px 12px', 'important');
    node.style.setProperty('box-sizing', 'border-box', 'important');
  });
  root.querySelectorAll('.clasmo-report-thyroid-ref-panel').forEach((node) => {
    node.style.setProperty('border', '1px solid #000', 'important');
    node.style.setProperty('background', '#fff', 'important');
    node.style.setProperty('padding', '8px 10px', 'important');
    node.style.setProperty('box-sizing', 'border-box', 'important');
  });
}

function applyReportEndMarkerStyles(root) {
  root.querySelectorAll('.clasmo-report-end-marker').forEach((node) => {
    node.style.setProperty('display', 'block', 'important');
    node.style.setProperty('width', '100%', 'important');
    node.style.setProperty('text-align', 'center', 'important');
    node.style.setProperty('margin', '18px 0 8px', 'important');
  });
}

const CLASMO_REPORT_PRINT_CSS = `
    @page { size: 210mm 297mm; margin: 0; }
    html, body {
      margin: 0 !important;
      padding: 0 !important;
      background: #fff !important;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
      font-family: Arial, Helvetica, sans-serif;
      color: #111;
      width: 210mm !important;
    }
    .no-print { display: none !important; }
    /* One A4 sheet per report — same flex layout as screen preview (210 × 297 mm). */
    .clasmo-report-sheet,
    .clasmo-report-sheet--a4 {
      width: 210mm !important;
      height: 297mm !important;
      min-height: 297mm !important;
      max-height: 297mm !important;
      max-width: 210mm !important;
      margin: 0 !important;
      border: none !important;
      box-shadow: none !important;
      border-radius: 0 !important;
      overflow: hidden !important;
      page-break-after: always !important;
      break-after: page !important;
      page-break-inside: avoid !important;
      break-inside: avoid-page !important;
      background: #fff !important;
      display: flex !important;
      flex-direction: column !important;
      position: relative !important;
      box-sizing: border-box !important;
    }
    .clasmo-report-sheet:last-child {
      page-break-after: avoid !important;
      break-after: avoid-page !important;
    }
    .clasmo-report-body {
      flex: 1 1 auto !important;
      min-height: 0 !important;
      display: block !important;
      margin: 0 !important;
      padding: 0 !important;
      overflow: hidden !important;
    }
    .clasmo-report-letterhead {
      margin: 0 !important;
      padding: 0 !important;
      page-break-after: avoid !important;
      break-after: avoid-page !important;
      page-break-inside: avoid !important;
    }
    .clasmo-report-letterhead-banner {
      display: block !important;
      width: 100% !important;
      height: auto !important;
      max-height: 28mm !important;
      object-fit: contain !important;
      object-position: left top !important;
    }
    .clasmo-report-footer-banner {
      display: block !important;
      width: 100% !important;
      height: auto !important;
      max-height: 26mm !important;
      object-fit: contain !important;
      object-position: bottom center !important;
    }
    /* Footer pinned to sheet bottom (in-flow flex, matches preview). */
    .clasmo-report-sheet > .clasmo-report-footer {
      position: static !important;
      flex-shrink: 0 !important;
      margin-top: auto !important;
      margin-bottom: 0 !important;
      padding: 0 !important;
      page-break-inside: avoid !important;
      break-inside: avoid !important;
    }
    .clasmo-report-sidetext {
      display: block !important;
      position: absolute !important;
      left: 1.5mm !important;
      top: 55mm !important;
      bottom: 35mm !important;
      writing-mode: vertical-rl !important;
      transform: rotate(180deg) !important;
      color: rgba(0, 0, 0, 0.45) !important;
      font-size: 9px !important;
      font-weight: 700 !important;
      letter-spacing: 0.22em !important;
    }
    .clasmo-report-patient-block {
      display: grid !important;
      grid-template-columns: repeat(3, 1fr) !important;
      gap: 3px 10px !important;
      margin: 2mm 10mm 0 12mm !important;
      padding: 2.2mm 3mm !important;
      border: 1px solid #000 !important;
      background: #fff !important;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
      page-break-before: avoid !important;
      break-before: avoid-page !important;
    }
    .clasmo-report-field {
      display: grid !important;
      grid-template-columns: 78px minmax(0, 1fr) !important;
      gap: 4px !important;
      font-size: 10px !important;
      line-height: 1.3 !important;
    }
    .clasmo-report-field-label { color: #000 !important; font-weight: 700 !important; }
    .clasmo-report-field--inv strong {
      font-size: 9.5px !important;
      line-height: 1.25 !important;
      overflow-wrap: break-word !important;
      word-break: break-word !important;
    }
    .clasmo-report-field strong.is-placeholder {
      border-bottom: none !important;
      min-height: 1em !important;
    }
    .clasmo-report-test-title {
      margin: 3.5mm 10mm 2mm 12mm !important;
      padding: 2mm 2.5mm !important;
      font-size: 18px !important;
      color: #000 !important;
      text-align: center !important;
      font-weight: 800 !important;
      background: ${CLASMO_REPORT_TITLE_BAR_BG} !important;
      border: 1px solid ${CLASMO_REPORT_TITLE_BAR_BORDER} !important;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .clasmo-report-test-title:has(+ .clasmo-report-department) {
      margin-bottom: 2mm !important;
    }
    .clasmo-report-department {
      margin: 0 10mm 2mm 12mm !important;
      padding: 2.8mm 3mm !important;
      text-align: center !important;
      font-size: 15px !important;
      font-weight: 800 !important;
      color: #000 !important;
      background: transparent !important;
      border: none !important;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .clasmo-report-table {
      width: calc(100% - 22mm) !important;
      margin: 0 10mm 2.5mm 12mm !important;
      font-size: 11px !important;
      border-collapse: collapse !important;
    }
    .clasmo-report-ref-blocks {
      display: grid !important;
      grid-template-columns: 1fr 1fr !important;
      gap: 3mm !important;
      margin: 0 10mm 2.5mm 12mm !important;
    }
    .clasmo-report-ref-blocks--single {
      grid-template-columns: 1fr !important;
    }
    .clasmo-report-dual-ref {
      width: 100% !important;
      margin: 0 0 2.5mm !important;
      font-size: 10.5px !important;
      border-collapse: collapse !important;
    }
    .clasmo-report-dual-ref--single {
      width: calc(100% - 22mm) !important;
      margin: 0 10mm 2.5mm 12mm !important;
    }
    .clasmo-report-table th, .clasmo-report-table td {
      padding: 3px 6px !important;
      border: none !important;
      vertical-align: top !important;
    }
    .clasmo-report-dual-ref th, .clasmo-report-dual-ref td {
      padding: 3px 6px !important;
      border: 1px solid #9ebed0 !important;
      vertical-align: top !important;
    }
    .clasmo-report-table th {
      background: #fff !important;
      color: #000 !important;
      font-weight: 800 !important;
      font-size: 12.5px !important;
      padding: 2.4mm 2.5mm !important;
      text-align: left !important;
      border-top: 1px solid #000 !important;
      border-bottom: 1px solid #000 !important;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .clasmo-report-table th:first-child {
      border-left: 1px solid #000 !important;
    }
    .clasmo-report-table th:last-child {
      border-right: 1px solid #000 !important;
    }
    .clasmo-report-dual-ref th {
      background: #d6eef7 !important;
      color: #000 !important;
      font-weight: 800 !important;
      text-align: left !important;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .clasmo-report-table th:nth-child(2),
    .clasmo-report-table td.clasmo-report-result-cell,
    .clasmo-report-table td:nth-child(2),
    .clasmo-report-table th:nth-child(3),
    .clasmo-report-table td:nth-child(3),
    .clasmo-report-table--with-ref th:nth-child(4),
    .clasmo-report-table--with-ref td:nth-child(4) {
      text-align: center !important;
    }
    .clasmo-report-dual-ref td:last-child { text-align: right !important; font-weight: 600 !important; }
    .clasmo-report-thyroid-ref-panel {
      border: 1px solid #000 !important;
      background: #fff !important;
      padding: 2mm 2.5mm !important;
      box-sizing: border-box !important;
    }
    .clasmo-report-thyroid-table th,
    .clasmo-report-thyroid-table td {
      border: 1px solid #000 !important;
      text-align: center !important;
    }
    .clasmo-report-thyroid-table th:first-child,
    .clasmo-report-thyroid-table td:first-child {
      text-align: left !important;
    }
    .clasmo-report-thyroid-table td:last-child {
      text-align: center !important;
    }
    .clasmo-report-thyroid-notes .clasmo-report-thyroid-note-list {
      margin: 0 !important;
      padding-left: 1.15em !important;
    }
    .clasmo-report-param-name { color: #000 !important; font-weight: 800 !important; font-size: 11px !important; }
    .clasmo-report-result-abnormal,
    .clasmo-report-result-input.clasmo-report-result-abnormal,
    .clasmo-report-result-cell .clasmo-report-result-abnormal {
      color: #c62828 !important;
      font-weight: 800 !important;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .clasmo-report-method {
      margin-top: 2px !important;
      font-size: 8px !important;
      color: #000 !important;
      opacity: 0.35 !important;
      text-transform: uppercase !important;
      font-weight: 600 !important;
    }
    .clasmo-report-clinical {
      margin: 0 10mm 2mm 12mm !important;
      padding: 0 !important;
      border: none !important;
      background: transparent !important;
      font-size: 9px !important;
      line-height: 1.35 !important;
    }
    .clasmo-report-clinical-box {
      margin: 0 10mm 2mm 12mm !important;
      padding: 2.5mm 3mm !important;
      border: 1px solid #000 !important;
      background: #fff !important;
      font-size: 9px !important;
      line-height: 1.35 !important;
      box-sizing: border-box !important;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .clasmo-report-clinical-box h4 {
      margin: 0 0 3px !important;
      font-size: 10.5px !important;
      color: #000 !important;
      text-decoration: underline !important;
      text-underline-offset: 2px !important;
      font-weight: 800 !important;
    }
    .clasmo-report-clinical-box p {
      margin: 0 0 2mm !important;
      text-align: justify !important;
    }
    .clasmo-report-clinical-box p:last-child {
      margin-bottom: 0 !important;
    }
    .clasmo-report-end-marker {
      display: block !important;
      width: 100% !important;
      margin: 3mm 0 2mm !important;
      text-align: center !important;
      font-size: 10px !important;
      color: #000 !important;
    }
    .clasmo-report-signoff {
      display: flex !important;
      justify-content: flex-end !important;
      margin: 2mm 10mm 3mm 12mm !important;
    }
    .clasmo-report-signoff-block {
      min-width: 52mm !important;
      text-align: center !important;
    }
    .clasmo-report-signoff-line {
      min-height: 10mm !important;
      border-bottom: 1px solid #000 !important;
      font-size: 12px !important;
      font-style: italic !important;
      padding-bottom: 1mm !important;
    }
    .clasmo-report-signoff-name,
    .clasmo-report-signoff-role {
      font-size: 10px !important;
      font-weight: 700 !important;
      color: #000 !important;
    }
    .clasmo-report-clinical h4 {
      margin: 0 0 3px !important;
      font-size: 10.5px !important;
      color: #000 !important;
      text-decoration: underline !important;
      text-underline-offset: 2px !important;
      font-weight: 800 !important;
    }
    .clasmo-report-clinical p {
      margin: 0 0 2mm !important;
      text-align: justify !important;
    }
    .clasmo-report-sheet--no-letterhead .clasmo-report-body {
      padding-top: 10mm !important;
    }
    .clasmo-report-sheet--no-letterhead .clasmo-report-sidetext,
    .clasmo-report-sheet--no-letterhead .clasmo-report-letterhead,
    .clasmo-report-sheet--no-letterhead .clasmo-report-footer {
      display: none !important;
    }
    .clasmo-report-status-row,
    .clasmo-report-screen-footer,
    .clasmo-report-loading { display: none !important; }
    .clasmo-report-result-input {
      border: none !important;
      background: transparent !important;
      font: inherit !important;
      width: 100%;
      text-align: center !important;
    }
    .clasmo-report-download-hint {
      margin: 0;
      padding: 10px 14px;
      font-family: Arial, Helvetica, sans-serif;
      font-size: 12px;
      background: #fff8e6;
      border-bottom: 1px solid #e6d9a8;
      color: #333;
    }
    @media print {
      .clasmo-report-download-hint { display: none !important; }
      .clasmo-report-clinical-box {
        border: 1px solid #000 !important;
        background: #fff !important;
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
      }
      .clasmo-report-end-marker {
        text-align: center !important;
        width: 100% !important;
      }
    }
  `;

function buildClasmoReportDocument(clones, { autoPrint = false, includeStylesheets = true, downloadHint = false } = {}) {
  const stylesheets = includeStylesheets
    ? Array.from(document.querySelectorAll('link[rel="stylesheet"]'))
      .map((node) => `<link rel="stylesheet" href="${node.href}">`)
      .join('\n')
    : '';

  const hintHtml = downloadHint
    ? '<p class="clasmo-report-download-hint no-print">Open this file and press <strong>Ctrl+P</strong> (or <strong>Cmd+P</strong>) → choose <strong>Save as PDF</strong> to export a PDF.</p>'
    : '';

  const printScript = autoPrint
    ? `<script>
(function () {
  function waitImages() {
    var imgs = Array.prototype.slice.call(document.images || []);
    return Promise.all(imgs.map(function (img) {
      if (img.complete) return Promise.resolve();
      return new Promise(function (resolve) {
        img.onload = resolve;
        img.onerror = resolve;
      });
    }));
  }
  function runPrint() {
    waitImages().then(function () {
      setTimeout(function () {
        window.focus();
        window.print();
      }, 250);
    });
  }
  window.addEventListener('afterprint', function () {
    setTimeout(function () { window.close(); }, 200);
  });
  if (document.readyState === 'complete') runPrint();
  else window.addEventListener('load', runPrint);
})();
</script>`
    : '';

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <base href="${window.location.origin}/" />
  <title>Clasmo Diagnostics — Report</title>
  ${stylesheets}
  <style>${CLASMO_REPORT_PRINT_CSS}</style>
</head>
<body class="clasmo-print-doc">
${hintHtml}
${clones.join('\n')}
${printScript}
</body>
</html>`;
}

function sanitizeDownloadFilename(value) {
  return String(value || 'Clasmo-Report')
    .trim()
    .replace(/[^\w.-]+/g, '_')
    .replace(/_+/g, '_')
    .slice(0, 120) || 'Clasmo-Report';
}

export function buildClasmoReportDownloadName({
  patientName = '',
  labCode = '',
  fallback = 'report',
} = {}) {
  const parts = ['Clasmo-Report'];
  const name = String(patientName || '').trim();
  const lab = String(labCode || '').trim();
  if (name) parts.push(name);
  if (lab) parts.push(lab);
  if (parts.length === 1 && fallback) parts.push(fallback);
  return `${sanitizeDownloadFilename(parts.join('-'))}.html`;
}

/** Download report as a self-contained HTML file (open → Print → Save as PDF). */
export async function downloadClasmoReport({ filename = 'Clasmo-Report.html' } = {}) {
  const clones = await collectClasmoReportSheetClones({ inlineImages: true });
  const html = buildClasmoReportDocument(clones, {
    autoPrint: false,
    includeStylesheets: false,
    downloadHint: true,
  });
  const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename.endsWith('.html') ? filename : `${filename}.html`;
  link.rel = 'noopener';
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => {
    try { URL.revokeObjectURL(url); } catch { /* ignore */ }
  }, 1000);
}

export { sanitizeDownloadFilename };

/** Print / Save as PDF — official A4 Clasmo letterhead for every test. */
export async function printClasmoReport() {
  let clones;
  try {
    clones = await collectClasmoReportSheetClones({ inlineImages: false });
  } catch (err) {
    window.alert(err.message || 'No report sheet is ready to print.');
    return;
  }

  const html = buildClasmoReportDocument(clones, { autoPrint: true, includeStylesheets: true });
  const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const win = window.open(url, '_blank');
  if (!win) {
    URL.revokeObjectURL(url);
    printClasmoReportInPlace();
    return;
  }

  const revoke = () => {
    try { URL.revokeObjectURL(url); } catch { /* ignore */ }
  };
  win.addEventListener('load', revoke, { once: true });
  window.setTimeout(revoke, 60000);
}
