from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from api.barcode_service import (
    BarcodeLinkError,
    assert_required_sample_barcodes,
    link_sample_barcodes,
    mark_registration_sample_scanned,
    mark_sample_barcode_scanned,
    registration_reception_scanned,
    scan_sample_by_barcode,
    test_matches_sample_type,
)
from api.models import Patient, PatientSampleBarcode, Registration, RegistrationTest, Test, TestCategory


class SampleBarcodeFilterTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='barcode_tester',
            password='test123',
            role='admin',
        )
        self.category = TestCategory.objects.create(name='POR Catalog')
        self.serum_test = Test.objects.create(
            name='17 OH Progesterone',
            price=Decimal('288'),
            sample_type='Serum',
            category=self.category,
        )
        self.urine_test = Test.objects.create(
            name='24 hour urine catecholamines',
            price=Decimal('920'),
            sample_type='Urine',
            category=self.category,
        )
        self.blood_test = Test.objects.create(
            name='Absolute Basophil Count',
            price=Decimal('35'),
            sample_type='EDTA Blood',
            category=self.category,
        )
        self.patient = Patient.objects.create(
            patient_id='000101',
            patient_name='Sample Patient',
            title='Mr.',
            gender='male',
        )
        self.registration = Registration.objects.create(
            lab_code='LAB001',
            patient=self.patient,
            created_by=self.user,
        )
        for test in (self.serum_test, self.urine_test, self.blood_test):
            RegistrationTest.objects.create(
                registration=self.registration,
                test=test,
                price=test.price,
            )

    def test_test_matches_sample_type_uses_catalog_sample_type(self):
        self.assertTrue(test_matches_sample_type(self.serum_test, 'Serum'))
        self.assertTrue(test_matches_sample_type(self.urine_test, 'Urine'))
        self.assertFalse(test_matches_sample_type(self.serum_test, 'Urine'))

    def test_scan_returns_only_tests_for_sample_barcode(self):
        link_sample_barcodes(
            patient=self.patient,
            registration=self.registration,
            barcodes_data=[
                {
                    'sample_type': 'Serum',
                    'barcode': 'SERUM-001',
                    'confirm_barcode': 'SERUM-001',
                    'test_ids': [self.serum_test.id],
                },
                {
                    'sample_type': 'Urine',
                    'barcode': 'URINE-001',
                    'confirm_barcode': 'URINE-001',
                    'test_ids': [self.urine_test.id],
                },
                {
                    'sample_type': 'EDTA Blood',
                    'barcode': 'EDTA-001',
                    'confirm_barcode': 'EDTA-001',
                    'test_ids': [self.blood_test.id],
                },
            ],
            user=self.user,
        )

        serum_scan = scan_sample_by_barcode('SERUM-001')
        urine_scan = scan_sample_by_barcode('URINE-001')
        blood_scan = scan_sample_by_barcode('EDTA-001')

        self.assertEqual(serum_scan['sample_type'], 'Serum')
        self.assertEqual(serum_scan['test_type'], 'Serum')
        self.assertEqual(serum_scan['gender_label'], 'Male')
        self.assertIn('age', serum_scan)
        self.assertEqual([item['name'] for item in serum_scan['tests']], ['17 OH Progesterone'])
        self.assertEqual([item['barcode'] for item in serum_scan['linked_barcodes']], ['SERUM-001'])
        self.assertEqual([item['barcode'] for item in urine_scan['linked_barcodes']], ['URINE-001'])
        self.assertEqual([item['barcode'] for item in blood_scan['linked_barcodes']], ['EDTA-001'])

        self.assertEqual(urine_scan['sample_type'], 'Urine')
        self.assertEqual([item['name'] for item in urine_scan['tests']], ['24 hour urine catecholamines'])

        self.assertEqual(blood_scan['sample_type'], 'EDTA Blood')
        self.assertEqual([item['name'] for item in blood_scan['tests']], ['Absolute Basophil Count'])

    def test_linked_test_ids_are_persisted(self):
        link_sample_barcodes(
            patient=self.patient,
            registration=self.registration,
            barcodes_data=[
                {
                    'sample_type': 'Serum',
                    'barcode': 'SERUM-002',
                    'confirm_barcode': 'SERUM-002',
                    'test_ids': [self.serum_test.id, self.blood_test.id],
                },
            ],
            user=self.user,
        )
        link = PatientSampleBarcode.objects.get(barcode='SERUM-002')
        self.assertEqual(link.linked_test_ids, [self.serum_test.id, self.blood_test.id])

    def test_rejects_same_barcode_for_different_sample_types(self):
        with self.assertRaises(BarcodeLinkError) as ctx:
            link_sample_barcodes(
                patient=self.patient,
                registration=self.registration,
                barcodes_data=[
                    {
                        'sample_type': 'Urine',
                        'barcode': 'HEA108080',
                        'confirm_barcode': 'HEA108080',
                        'test_ids': [self.urine_test.id],
                    },
                    {
                        'sample_type': 'Serum',
                        'barcode': 'HEA108080',
                        'confirm_barcode': 'HEA108080',
                        'test_ids': [self.serum_test.id],
                    },
                ],
                user=self.user,
            )
        self.assertIn('cannot be used for both', str(ctx.exception.message))
        self.assertEqual(
            PatientSampleBarcode.objects.filter(barcode='HEA108080', is_active=True).count(),
            0,
        )

    def test_mark_registration_sample_scanned_moves_registered_to_collection(self):
        self.assertEqual(self.registration.status, Registration.STATUS_REGISTERED)
        changed = mark_registration_sample_scanned(self.registration)
        self.assertTrue(changed)
        self.registration.refresh_from_db()
        self.assertEqual(self.registration.status, Registration.STATUS_COLLECTION)

        changed_again = mark_registration_sample_scanned(self.registration)
        self.assertFalse(changed_again)
        self.registration.refresh_from_db()
        self.assertEqual(self.registration.status, Registration.STATUS_COLLECTION)

    def test_mark_sample_barcode_scanned_records_timestamp(self):
        link = PatientSampleBarcode.objects.create(
            barcode='SCAN-001',
            patient=self.patient,
            registration=self.registration,
            sample_type='Serum',
            linked_by=self.user,
        )
        self.assertFalse(registration_reception_scanned(self.registration))
        mark_sample_barcode_scanned(link, self.registration)
        link.refresh_from_db()
        self.registration.refresh_from_db()
        self.assertIsNotNone(link.sample_scanned_at)
        self.assertEqual(self.registration.status, Registration.STATUS_COLLECTION)
        self.assertTrue(registration_reception_scanned(self.registration))

    def test_one_barcode_scan_does_not_mark_the_other_barcode(self):
        link_sample_barcodes(
            patient=self.patient,
            registration=self.registration,
            barcodes_data=[
                {
                    'sample_type': 'Serum',
                    'barcode': 'SERUM-010',
                    'confirm_barcode': 'SERUM-010',
                    'test_ids': [self.serum_test.id],
                },
                {
                    'sample_type': 'Urine',
                    'barcode': 'URINE-010',
                    'confirm_barcode': 'URINE-010',
                    'test_ids': [self.urine_test.id],
                },
            ],
            user=self.user,
        )
        serum = scan_sample_by_barcode('SERUM-010')
        mark_sample_barcode_scanned(
            PatientSampleBarcode.objects.get(barcode='SERUM-010'),
            self.registration,
        )
        urine = PatientSampleBarcode.objects.get(barcode='URINE-010')
        self.registration.refresh_from_db()

        self.assertEqual([item['name'] for item in serum['tests']], ['17 OH Progesterone'])
        self.assertEqual(serum['linked_barcodes'], [{
            'barcode': 'SERUM-010',
            'sample_type': 'Serum',
            'scanned': False,
        }])
        self.assertIsNone(urine.sample_scanned_at)
        self.assertEqual(self.registration.status, Registration.STATUS_REGISTERED)
        self.assertFalse(registration_reception_scanned(self.registration))

        mark_sample_barcode_scanned(urine, self.registration)
        self.registration.refresh_from_db()
        urine.refresh_from_db()
        self.assertIsNotNone(urine.sample_scanned_at)
        self.assertEqual(self.registration.status, Registration.STATUS_COLLECTION)
        self.assertTrue(registration_reception_scanned(self.registration))

    def test_assert_required_accepts_one_barcode_for_same_sample_type_variants(self):
        serum_a = Test.objects.create(
            name='Serum Test A',
            price=Decimal('100'),
            sample_type='Serum',
            category=self.category,
        )
        serum_b = Test.objects.create(
            name='Serum Test B',
            price=Decimal('120'),
            sample_type='SERUM',
            category=self.category,
        )
        assert_required_sample_barcodes(
            test_ids=[serum_a.id, serum_b.id],
            barcodes_data=[{
                'sample_type': 'Serum',
                'barcode': 'SERUM-SHARED-001',
                'confirm_barcode': 'SERUM-SHARED-001',
                'test_ids': [serum_a.id, serum_b.id],
            }],
        )

    def test_assert_required_accepts_one_barcode_for_edta_variants(self):
        edta_cbc = Test.objects.create(
            name='Complete Blood Count (CBC)',
            price=Decimal('100'),
            sample_type='Edta',
            category=self.category,
        )
        edta_esr = Test.objects.create(
            name='Erythrocyte Sedimentation Rate (ESR)',
            price=Decimal('80'),
            sample_type='EDTA Blood',
            category=self.category,
        )
        assert_required_sample_barcodes(
            test_ids=[edta_cbc.id, edta_esr.id],
            barcodes_data=[{
                'sample_type': 'EDTA Blood',
                'barcode': 'EDTA-SHARED-001',
                'confirm_barcode': 'EDTA-SHARED-001',
                'test_ids': [edta_cbc.id, edta_esr.id],
            }],
        )

    def test_edta_variants_match_same_sample_type(self):
        cbc_test = Test.objects.create(
            name='CBC',
            price=Decimal('100'),
            sample_type='Edta',
            category=self.category,
        )
        self.assertTrue(test_matches_sample_type(cbc_test, 'EDTA Blood'))
        self.assertTrue(test_matches_sample_type(cbc_test, 'Edta'))
