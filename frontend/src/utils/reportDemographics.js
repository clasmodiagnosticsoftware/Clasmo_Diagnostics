import { formatDateTime } from './date';

export function formatPatientTypeLabel(value = '') {
  const raw = String(value || '').trim();
  if (!raw) return '';
  if (/i\.?\s*p\.?\s*d/i.test(raw)) return 'IPD';
  if (/o\.?\s*p\.?\s*d/i.test(raw)) return 'OPD';
  return raw;
}

export function formatReportDateTime(value) {
  const raw = value != null ? String(value).trim() : '';
  if (!raw || raw === '—') return '';
  if (/^\d{2}-\d{2}-\d{4}/.test(raw)) return raw;
  const parsed = new Date(raw);
  if (!Number.isNaN(parsed.getTime())) return formatDateTime(parsed);
  return raw;
}

export function buildReportDemographics(report, { verifiedOnlyDates = true } = {}) {
  if (!report) return {};
  const details = report.patient_details || {};
  const isVerified = report.status === 'verified';
  const age = details.age_display
    || (report.patient_age != null
      ? `${report.patient_age} Y / ${(report.patient_gender || '').slice(0, 1).toUpperCase() || '—'}`
      : '');
  const reportedOn = (!verifiedOnlyDates || isVerified)
    ? formatReportDateTime(details.reported_on || (isVerified ? report.updated_at : '') || '')
    : '';
  const pathologistName = (!verifiedOnlyDates || isVerified)
    ? (details.pathologist_name || report.verified_by_name || '')
    : '';

  return {
    patient_name: details.full_name || details.patient_name || report.patient_name || '',
    age_gender: age,
    age_years: details.age_years ?? report.patient_age ?? null,
    gender: details.gender || report.patient_gender || '',
    patient_gender: details.gender || report.patient_gender || '',
    patient_age: details.age_years ?? report.patient_age ?? null,
    doctor_name: details.doctor_name || '',
    lab_code: details.lab_code || report.lab_code || '',
    barcode: details.barcode || report.lab_code || '',
    registration_date: formatReportDateTime(details.registration_date || ''),
    reported_on: reportedOn,
    sample_collected_at: formatReportDateTime(details.sample_collected_at || ''),
    patient_type: formatPatientTypeLabel(details.patient_type || ''),
    affiliation: details.affiliation || '',
    pathologist_name: pathologistName,
  };
}

export function reportDownloadFilename({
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
  return parts.join('-');
}
