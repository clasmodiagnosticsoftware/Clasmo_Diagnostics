from django.test import TestCase

from api.models import Test, TestParameter
from api.parameter_sync import sync_parameter_after_save


class ParameterSyncTests(TestCase):
    def setUp(self):
        self.cbc = Test.objects.create(name='CBC', price=100, sample_type='EDTA')
        self.cbc_esr = Test.objects.create(name='CBC+ESR', price=120, sample_type='EDTA')
        self.profile_test = Test.objects.create(name='Anemia Profile', price=200, sample_type='EDTA')
        self.hb_cbc = TestParameter.objects.create(
            test=self.cbc,
            parameter_name='Hemoglobin',
            unit='g/dL',
            method='SLS',
            reference_range_male='13 - 18',
            reference_range_female='12 - 15',
            reference_range_child='11 - 16',
            sample_value='14.2',
            sort_order=1,
        )
        self.hb_esr = TestParameter.objects.create(
            test=self.cbc_esr,
            parameter_name='Hemoglobin',
            unit='g/dL',
            method='SLS',
            reference_range_male='13 - 18',
            reference_range_female='12 - 15',
            reference_range_child='11 - 16',
            sample_value='13.8',
            sort_order=2,
        )
        self.hb_profile = TestParameter.objects.create(
            test=self.profile_test,
            parameter_name='hemoglobin',
            unit='g/dL',
            reference_range_male='13 - 18',
            sort_order=1,
        )
        self.wbc = TestParameter.objects.create(
            test=self.cbc,
            parameter_name='Total Leucocytes Count',
            unit='10^3/uL',
            reference_range_male='4 - 10',
            sort_order=3,
        )

    def test_update_changes_same_parameter_on_every_test(self):
        self.hb_cbc.unit = 'g/L'
        self.hb_cbc.reference_range_male = '130 - 180'
        self.hb_cbc.reference_range_female = '120 - 150'
        self.hb_cbc.reference_range_child = '110 - 160'
        self.hb_cbc.reference_range_visible = {
            'newborn': False,
            'child': True,
            'male': True,
            'female': True,
            'adult': False,
        }
        self.hb_cbc.save()
        sync_parameter_after_save(self.hb_cbc, created=False)

        self.hb_esr.refresh_from_db()
        self.hb_profile.refresh_from_db()
        self.wbc.refresh_from_db()

        self.assertEqual(self.hb_esr.unit, 'g/L')
        self.assertEqual(self.hb_esr.reference_range_male, '130 - 180')
        self.assertEqual(self.hb_esr.reference_range_female, '120 - 150')
        self.assertEqual(self.hb_esr.reference_range_child, '110 - 160')
        self.assertEqual(self.hb_esr.sample_value, '13.8')
        self.assertEqual(self.hb_esr.sort_order, 2)
        self.assertEqual(self.hb_profile.reference_range_male, '130 - 180')
        self.assertEqual(self.wbc.reference_range_male, '4 - 10')

    def test_blank_new_copy_adopts_existing_definition(self):
        new_test = Test.objects.create(name='Hemoglobin Single', price=80, sample_type='EDTA')
        created = TestParameter.objects.create(
            test=new_test,
            parameter_name='Hemoglobin',
            sort_order=1,
        )
        sync_parameter_after_save(created, created=True)
        created.refresh_from_db()
        self.assertEqual(created.unit, 'g/dL')
        self.assertEqual(created.reference_range_male, '13 - 18')
        self.assertEqual(created.reference_range_female, '12 - 15')
