import re
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from .models import Report, ReportValue

RANGE_TOKEN_RE = re.compile(
    r'([\d.]+\s*-\s*[\d.]+|<\s*[\d.]+|>\s*[\d.]+)',
    re.IGNORECASE,
)
RANGE_FIELD_MAX = 200


def _range_text(parameter, name):
    return (getattr(parameter, name, None) or '').strip()


def clip_reference_range(value):
    return str(value or '').strip()[:RANGE_FIELD_MAX]


VISIBLE_RANGE_KEYS = ('newborn', 'child', 'male', 'female', 'adult')
RANGE_FIELD_BY_KEY = {
    'newborn': 'reference_range_newborn',
    'child': 'reference_range_child',
    'male': 'reference_range_male',
    'female': 'reference_range_female',
    'adult': 'reference_range_adult',
}


def normalize_reference_visibility(raw):
    if not isinstance(raw, dict) or not raw:
        return None
    return {key: bool(raw.get(key)) for key in VISIBLE_RANGE_KEYS}


def reference_range_visibility(parameter):
    return normalize_reference_visibility(getattr(parameter, 'reference_range_visible', None))


def compose_reference_range_display(newborn='', child='', male='', female='', adult='', visible=None):
    rows = [
        ('newborn', 'Baby', newborn),
        ('child', 'Children', child),
        ('male', 'Male', male),
        ('female', 'Female', female),
        ('adult', 'Adult', adult),
    ]
    lines = []
    for key, label, value in rows:
        text = str(value or '').strip()
        if not text:
            continue
        if visible is not None and not visible.get(key):
            continue
        lines.append(f'{label}: {text}')
    return '\n'.join(lines)


def is_detailed_reference_block(text=''):
    body = str(text or '').strip()
    if not body:
        return False
    if re.search(r'Menstruation period|Follicular phase|Mid Luteal|post menopause', body, re.I):
        return True
    if (
        re.search(r'\bPregnancy\b', body, re.I)
        and re.search(r'trimester|primester', body, re.I)
        and re.search(r'Follicular|Menstruation|post menopause', body, re.I)
    ):
        return True
    if re.search(r'REFERENCE GROUP|< 6 months|6 months.–.18 years|· Males|· Females', body, re.I):
        return True
    if (
        re.search(r'Negative:\s*<', body, re.I)
        and re.search(r'equivocal', body, re.I)
        and re.search(r'positive', body, re.I)
        and not re.search(r'< 1\.0\s*:\s*Negative', body, re.I)
    ):
        return True
    if re.search(r'Adults', body, re.I) and re.search(r'Males|Females', body, re.I):
        return True
    if re.search(r'Iron Deficiency', body, re.I) and re.search(r'Iron Overload', body, re.I):
        return True
    return False


def parse_numeric(value):
    if value is None or value == '':
        return None
    cleaned = str(value).strip().replace(',', '')
    match = re.search(r'-?\d+\.?\d*', cleaned)
    if not match:
        return None
    try:
        return Decimal(match.group())
    except InvalidOperation:
        return None


def parse_range(range_str):
    """Parse reference range strings like '4.5-11.0', '< 5.0', '> 100', '70 - 100'."""
    if not range_str or not str(range_str).strip():
        return None, None

    text = str(range_str).strip().replace('–', '-')

    if text.startswith('<'):
        upper = parse_numeric(text[1:])
        return None, upper

    if text.startswith('>'):
        lower = parse_numeric(text[1:])
        return lower, None

    if '-' in text:
        parts = text.split('-', 1)
        low = parse_numeric(parts[0])
        high = parse_numeric(parts[1])
        return low, high

    single = parse_numeric(text)
    if single is not None:
        return single, single

    return None, None


def _classify_age_band_line(line):
    lower = line.lower()
    if re.search(r'new\s*-?\s*born|neonat|neonate|infant|\bbaby\b|\bbabies\b', lower):
        return 'newborn'
    if re.search(r'\bchildren\b|\bchild\b|\bpediatric\b|\bpaediatric\b', lower):
        return 'child'
    if re.search(r'\badults?\b', lower):
        return 'adult'
    return ''


def parse_age_banded_ranges(display_text=''):
    bands = {'newborn': '', 'child': '', 'adult': ''}
    body = str(display_text or '').strip()
    if not body:
        return bands
    lines = body.split('\n') if '\n' in body else [body]
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        band = _classify_age_band_line(line)
        if not band:
            continue
        match = RANGE_TOKEN_RE.search(line)
        if not match:
            continue
        token = re.sub(r'\s+', ' ', match.group(1)).strip()
        if not bands[band]:
            bands[band] = token
    return bands


def has_age_banded_display(display_text=''):
    bands = parse_age_banded_ranges(display_text)
    return bool(bands['newborn'] or bands['child'] or bands['adult'])


def resolve_patient_age_band(patient):
    years = patient.age_years or 0
    if years > 12:
        return 'adult'
    if years >= 1:
        return 'child'
    return 'newborn'


def _select_banded_reference_range(parameter, age_band):
    if not age_band:
        return ''
    display = _range_text(parameter, 'reference_range_display')
    banded = parse_age_banded_ranges(display)
    if age_band == 'newborn':
        return _range_text(parameter, 'reference_range_newborn') or banded.get('newborn') or ''
    if age_band == 'child':
        return _range_text(parameter, 'reference_range_child') or banded.get('child') or ''
    if age_band == 'adult':
        return (
            _range_text(parameter, 'reference_range_adult')
            or banded.get('adult')
            or _range_text(parameter, 'reference_range_male')
            or _range_text(parameter, 'reference_range_female')
        )
    return ''


def is_child_patient(patient):
    years = patient.age_years or 0
    return 1 <= years <= 12


def _adult_range_for_gender(parameter, gender):
    male = _range_text(parameter, 'reference_range_male')
    female = _range_text(parameter, 'reference_range_female')
    adult = _range_text(parameter, 'reference_range_adult')
    display = _range_text(parameter, 'reference_range_display')
    parsed_adult = parse_age_banded_ranges(display).get('adult') or ''
    if gender == 'female':
        return female or adult or parsed_adult or male
    if gender == 'male':
        return male or adult or parsed_adult or female
    return adult or parsed_adult or male or female


def _visible_range_text(parameter, key, visibility):
    text = _range_text(parameter, RANGE_FIELD_BY_KEY[key])
    if visibility is None or visibility.get(key):
        return text
    return ''


def select_reference_range(parameter, patient):
    from .qualitative_results import parameter_is_positive_negative

    if parameter_is_positive_negative(parameter):
        return ''
    age_band = resolve_patient_age_band(patient)
    gender = (getattr(patient, 'gender', None) or '').strip().lower()
    visibility = reference_range_visibility(parameter)
    newborn = _visible_range_text(parameter, 'newborn', visibility)
    child = _visible_range_text(parameter, 'child', visibility)
    adult = _visible_range_text(parameter, 'adult', visibility)
    male = _visible_range_text(parameter, 'male', visibility)
    female = _visible_range_text(parameter, 'female', visibility)
    display = '' if visibility is not None else _range_text(parameter, 'reference_range_display')
    banded = parse_age_banded_ranges(display)

    if age_band == 'newborn':
        selected = newborn or banded.get('newborn') or child or adult or male or female
        if selected:
            return selected
    elif age_band == 'child':
        selected = child or banded.get('child') or adult or male or female or newborn
        if selected:
            return selected
    elif age_band == 'adult':
        if gender == 'female':
            selected = female or adult or male
        elif gender == 'male':
            selected = male or adult or female
        else:
            selected = adult or male or female
        if selected:
            return selected

    if is_child_patient(patient) and child:
        return child
    if gender == 'female' and female:
        return female

    legacy = male or female or adult or child or newborn
    if legacy:
        return legacy

    if display and has_age_banded_display(display):
        return banded['adult'] or banded['child'] or banded['newborn'] or ''

    return display


def calculate_flag(value, parameter, patient):
    numeric = parse_numeric(value)
    if numeric is None:
        return ReportValue.FLAG_NORMAL

    if parameter.critical_low is not None and numeric <= parameter.critical_low:
        return ReportValue.FLAG_CRITICAL
    if parameter.critical_high is not None and numeric >= parameter.critical_high:
        return ReportValue.FLAG_CRITICAL

    ref_str = select_reference_range(parameter, patient)
    low, high = parse_range(ref_str)

    if low is not None and numeric < low:
        return ReportValue.FLAG_LOW
    if high is not None and numeric > high:
        return ReportValue.FLAG_HIGH

    return ReportValue.FLAG_NORMAL


_DATETIME_HINT_RE = re.compile(
    r'(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2})'
)


def format_report_datetime(value):
    if not value:
        return ''
    if hasattr(value, 'strftime'):
        dt = value
        if timezone.is_aware(dt):
            dt = timezone.localtime(dt)
        return dt.strftime('%d-%m-%Y %H:%M:%S')
    return str(value).strip()


def _looks_like_datetime(text):
    return bool(_DATETIME_HINT_RE.search(str(text or '')))


def collection_datetime_for_registration(registration):
    """Best available sample collection timestamp for the printed report."""
    patient = registration.patient
    stored = (patient.sample_collected_at or '').strip()
    if stored and _looks_like_datetime(stored):
        return stored

    links = list(
        registration.linked_barcodes.filter(is_active=True).order_by('id')
    )
    scanned = [link.sample_scanned_at for link in links if link.sample_scanned_at]
    if scanned:
        return format_report_datetime(min(scanned))
    linked = [link.linked_at for link in links if link.linked_at]
    if linked:
        return format_report_datetime(min(linked))

    fallback = registration.created_at or registration.registration_date
    return format_report_datetime(fallback)


def patient_details_payload(registration):
    patient = registration.patient
    gender = 'M' if patient.gender == 'male' else 'F' if patient.gender == 'female' else '—'
    regn_dt = registration.created_at or registration.registration_date
    barcode = (
        registration.linked_barcodes.filter(is_active=True)
        .order_by('id')
        .values_list('barcode', flat=True)
        .first()
    ) or ''

    report = getattr(registration, 'clinical_report', None)
    if report is None:
        report = Report.objects.filter(registration=registration).select_related('verified_by').first()
    elif getattr(report, 'verified_by_id', None) and getattr(report, 'verified_by', None) is None:
        report = Report.objects.filter(pk=report.pk).select_related('verified_by').first()

    reported_on = ''
    pathologist_name = ''
    if report and report.status == Report.STATUS_VERIFIED:
        reported_on = format_report_datetime(report.updated_at)
        verifier = report.verified_by
        if verifier:
            pathologist_name = (verifier.display_name or verifier.username or '').strip()

    affiliation = (patient.affiliation or '').strip()
    return {
        'title': patient.title,
        'patient_name': patient.patient_name,
        'full_name': f'{patient.title} {patient.patient_name}'.strip(),
        'lab_code': registration.lab_code,
        'gender_display': gender,
        'gender': patient.gender or '',
        'age_years': patient.age_years,
        'age_months': patient.age_months,
        'age_days': patient.age_days,
        'age_display': f'{gender}-{patient.age_years}(Y){patient.age_months}(M){patient.age_days}(D)',
        'collection_center': patient.collection_center or '—',
        'doctor_name': patient.doctor_name or '—',
        'affiliation': affiliation,
        'patient_type': patient.patient_type or 'O.P.D.',
        'mobile': patient.mobile or '',
        'barcode': barcode,
        'registration_date': format_report_datetime(regn_dt),
        'sample_collected_at': collection_datetime_for_registration(registration),
        'reported_on': reported_on,
        'pathologist_name': pathologist_name,
        'report_status': report.status if report else Report.STATUS_PENDING,
    }