from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase

from api.clinical_utils import (
    calculate_flag,
    parse_age_banded_ranges,
    resolve_patient_age_band,
    select_reference_range,
)
from api.models import ReportValue


AMMONIA_DISPLAY = (
    '170-340 umol/L in new-borns\n'
    '70-135 umol/L in children\n'
    '15-60 umol/L in adults'
)


class ReferenceRangeByAgeTests(TestCase):
    def test_parse_ammonia_bands(self):
        bands = parse_age_banded_ranges(AMMONIA_DISPLAY)
        self.assertEqual(bands['newborn'], '170-340')
        self.assertEqual(bands['child'], '70-135')
        self.assertEqual(bands['adult'], '15-60')

    def test_age_bands(self):
        self.assertEqual(resolve_patient_age_band(SimpleNamespace(age_years=0)), 'newborn')
        self.assertEqual(resolve_patient_age_band(SimpleNamespace(age_years=1)), 'child')
        self.assertEqual(resolve_patient_age_band(SimpleNamespace(age_years=12)), 'child')
        self.assertEqual(resolve_patient_age_band(SimpleNamespace(age_years=13)), 'adult')
        self.assertEqual(resolve_patient_age_band(SimpleNamespace(age_years=45)), 'adult')

    def test_select_range_for_patient(self):
        param = SimpleNamespace(
            reference_range_display=AMMONIA_DISPLAY,
            reference_range_male='',
            reference_range_female='',
            reference_range_child='',
        )
        adult = SimpleNamespace(age_years=40, gender='male')
        child = SimpleNamespace(age_years=8, gender='male')
        newborn = SimpleNamespace(age_years=0, gender='male')
        self.assertEqual(select_reference_range(param, adult), '15-60')
        self.assertEqual(select_reference_range(param, child), '70-135')
        self.assertEqual(select_reference_range(param, newborn), '170-340')

    def test_calculate_flag_ammonia(self):
        param = SimpleNamespace(
            reference_range_display=AMMONIA_DISPLAY,
            reference_range_male='',
            reference_range_female='',
            reference_range_child='',
            critical_low=None,
            critical_high=None,
        )
        adult = SimpleNamespace(age_years=40, gender='male')
        self.assertEqual(calculate_flag('10', param, adult), ReportValue.FLAG_LOW)
        self.assertEqual(calculate_flag('45', param, adult), ReportValue.FLAG_NORMAL)
        self.assertEqual(calculate_flag('80', param, adult), ReportValue.FLAG_HIGH)
        self.assertEqual(calculate_flag('100', param, SimpleNamespace(age_years=8, gender='male')), ReportValue.FLAG_NORMAL)
        self.assertEqual(calculate_flag('50', param, SimpleNamespace(age_years=8, gender='male')), ReportValue.FLAG_LOW)
        self.assertEqual(calculate_flag('200', param, SimpleNamespace(age_years=0, gender='male')), ReportValue.FLAG_NORMAL)
        self.assertEqual(calculate_flag('100', param, SimpleNamespace(age_years=0, gender='male')), ReportValue.FLAG_LOW)

    def test_select_dedicated_age_and_sex_ranges(self):
        param = SimpleNamespace(
            reference_range_display='',
            reference_range_male='13-17',
            reference_range_female='12-15',
            reference_range_child='11-14',
            reference_range_adult='12-16',
            reference_range_newborn='14-20',
            critical_low=None,
            critical_high=None,
        )
        self.assertEqual(
            select_reference_range(param, SimpleNamespace(age_years=0, gender='female')),
            '14-20',
        )
        self.assertEqual(
            select_reference_range(param, SimpleNamespace(age_years=8, gender='male')),
            '11-14',
        )
        self.assertEqual(
            select_reference_range(param, SimpleNamespace(age_years=12, gender='female')),
            '11-14',
        )
        self.assertEqual(
            select_reference_range(param, SimpleNamespace(age_years=13, gender='male')),
            '13-17',
        )
        self.assertEqual(
            select_reference_range(param, SimpleNamespace(age_years=13, gender='female')),
            '12-15',
        )
        self.assertEqual(
            select_reference_range(param, SimpleNamespace(age_years=40, gender='male')),
            '13-17',
        )
        self.assertEqual(
            select_reference_range(param, SimpleNamespace(age_years=40, gender='female')),
            '12-15',
        )
        self.assertEqual(calculate_flag('10', param, SimpleNamespace(age_years=8, gender='male')), ReportValue.FLAG_LOW)
        self.assertEqual(calculate_flag('12', param, SimpleNamespace(age_years=8, gender='male')), ReportValue.FLAG_NORMAL)
        self.assertEqual(calculate_flag('18', param, SimpleNamespace(age_years=40, gender='male')), ReportValue.FLAG_HIGH)
        self.assertEqual(calculate_flag('14', param, SimpleNamespace(age_years=40, gender='female')), ReportValue.FLAG_NORMAL)

    def test_adult_range_used_when_sex_range_missing(self):
        param = SimpleNamespace(
            reference_range_display='',
            reference_range_male='',
            reference_range_female='',
            reference_range_child='',
            reference_range_adult='70-110',
            reference_range_newborn='',
        )
        self.assertEqual(
            select_reference_range(param, SimpleNamespace(age_years=32, gender='female')),
            '70-110',
        )

    def test_ticked_range_is_the_only_range_used(self):
        param = SimpleNamespace(
            reference_range_display='Baby: 14-20\nChildren: 11-14\nMale: 13-17',
            reference_range_male='13-17',
            reference_range_female='12-15',
            reference_range_child='11-14',
            reference_range_adult='12-16',
            reference_range_newborn='14-20',
            reference_range_visible={'newborn': False, 'child': True, 'male': False, 'female': False, 'adult': False},
            critical_low=None,
            critical_high=None,
        )
        adult = SimpleNamespace(age_years=40, gender='male')
        self.assertEqual(select_reference_range(param, adult), '11-14')
        self.assertEqual(calculate_flag('10', param, adult), ReportValue.FLAG_LOW)
        self.assertEqual(calculate_flag('12', param, adult), ReportValue.FLAG_NORMAL)