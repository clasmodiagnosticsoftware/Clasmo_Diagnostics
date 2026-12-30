from rest_framework import permissions

from .models import LabRole, User
from .role_permissions import user_has_feature


def _role_permissions_for(user):
    role_code = getattr(user, 'role', '') or ''
    try:
        lab_role = LabRole.objects.filter(code=role_code).only('permissions').first()
        return lab_role.permissions if lab_role else None
    except Exception:
        return None


def user_can(user, *keys) -> bool:
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    if getattr(user, 'is_superuser', False) or getattr(user, 'role', '') == User.ROLE_SUPER_ADMIN:
        return True
    permissions = _role_permissions_for(user)
    return any(user_has_feature(user, key, permissions) for key in keys if key)

# Roles allowed to view/create patient bookings and registration master data.
PATIENT_ENTRY_ROLES = frozenset({
    User.ROLE_SUPER_ADMIN,
    User.ROLE_ADMIN,
    User.ROLE_SUPER_FRANCHISEE,
    User.ROLE_FRANCHISEE,
    User.ROLE_SUB_FRANCHISE,
})


def user_has_entry_section(user) -> bool:
    return user_can(user, 'entry_section')

# Admin + franchise hierarchy — pricing, wallets, commissions.
PRICING_WALLET_ROLES = PATIENT_ENTRY_ROLES

# Staff place holds by barcode; franchise (Supreme / Prime / Sub) view holds on their entries.
HOLD_ACCESS_ROLES = frozenset({
    User.ROLE_SUPER_ADMIN,
    User.ROLE_ADMIN,
    User.ROLE_HR,
    User.ROLE_PATHOLOGIST,
    User.ROLE_TECHNICIAN,
    User.ROLE_RECEPTIONIST,
    User.ROLE_USER,
    User.ROLE_SUPER_FRANCHISEE,
    User.ROLE_FRANCHISEE,
    User.ROLE_SUB_FRANCHISE,
})

HOLD_STAFF_ROLES = frozenset({
    User.ROLE_SUPER_ADMIN,
    User.ROLE_ADMIN,
    User.ROLE_HR,
    User.ROLE_PATHOLOGIST,
    User.ROLE_TECHNICIAN,
    User.ROLE_RECEPTIONIST,
    User.ROLE_USER,
})

# Staff who may reject samples via barcode / QR.
REJECTION_STAFF_ROLES = frozenset({
    User.ROLE_SUPER_ADMIN,
    User.ROLE_ADMIN,
    User.ROLE_HR,
    User.ROLE_PATHOLOGIST,
    User.ROLE_TECHNICIAN,
    User.ROLE_RECEPTIONIST,
    User.ROLE_USER,
})

# Staff + franchise who may view rejection module (list scoped to initiator).
REJECTION_ACCESS_ROLES = frozenset({
    *REJECTION_STAFF_ROLES,
    User.ROLE_SUPER_FRANCHISEE,
    User.ROLE_FRANCHISEE,
    User.ROLE_SUB_FRANCHISE,
})

# Lab staff who may cancel ordered tests (with reason).
CANCEL_STAFF_ROLES = frozenset({
    User.ROLE_SUPER_ADMIN,
    User.ROLE_ADMIN,
    User.ROLE_HR,
    User.ROLE_TECHNICIAN,
    User.ROLE_RECEPTIONIST,
    User.ROLE_USER,
})

# Staff + franchise who may view Test Cancellation (franchise list is creator-scoped).
CANCEL_ACCESS_ROLES = frozenset({
    *CANCEL_STAFF_ROLES,
    User.ROLE_SUPER_FRANCHISEE,
    User.ROLE_FRANCHISEE,
    User.ROLE_SUB_FRANCHISE,
})


class CanAccessPatientEntry(permissions.BasePermission):
    message = 'You do not have permission to access patient entry data.'

    def has_permission(self, request, view):
        return user_can(request.user, 'entry_section', 'registration', 'search')


# Technicians / reception browse zone reports for workflow (cancel, accession, etc.).
REPORT_READ_ROLES = frozenset({
    *PATIENT_ENTRY_ROLES,
    User.ROLE_TECHNICIAN,
    User.ROLE_RECEPTIONIST,
})


class CanReadRegistrations(permissions.BasePermission):
    message = 'You do not have permission to access patient entry data.'

    def has_permission(self, request, view):
        return user_can(
            request.user,
            'search',
            'all_reports',
            'search_reports',
            'entry_section',
            'test_result',
            'find_barcode',
            'clinical_history',
            'sample_accession',
            'registration',
        )


class CanAccessPricingWallet(permissions.BasePermission):
    message = 'You do not have permission to access pricing and wallet data.'

    def has_permission(self, request, view):
        return user_can(
            request.user,
            'pricing_credits',
            'admin_franchise_credits',
            'franchise_prime_credits',
            'franchise_sub_credits',
        )


class CanManageFranchiseTestRates(permissions.BasePermission):
    """Admin or franchise parent (Supreme/Prime) bulk per-test pricing."""

    message = 'You do not have permission to manage franchise test rates.'

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.role in {
            User.ROLE_SUPER_ADMIN,
            User.ROLE_ADMIN,
            User.ROLE_SUPER_FRANCHISEE,
            User.ROLE_FRANCHISEE,
        }


class CanAccessHolds(permissions.BasePermission):
    message = 'You do not have permission to access hold tests.'

    def has_permission(self, request, view):
        return user_can(request.user, 'hold_tests')


class CanPlaceHolds(permissions.BasePermission):
    message = 'You do not have permission to place hold tests.'

    def has_permission(self, request, view):
        return user_can(request.user, 'hold_tests')


class CanAccessRejections(permissions.BasePermission):
    message = 'You do not have permission to access sample rejections.'

    def has_permission(self, request, view):
        return user_can(request.user, 'sample_rejection')


class CanRejectSamples(permissions.BasePermission):
    message = 'You do not have permission to reject samples.'

    def has_permission(self, request, view):
        return user_can(request.user, 'sample_rejection')


class CanAccessCancellations(permissions.BasePermission):
    message = 'You do not have permission to access test cancellations.'

    def has_permission(self, request, view):
        return user_can(request.user, 'test_cancellation')


class CanCancelTests(permissions.BasePermission):
    message = 'You do not have permission to cancel tests.'

    def has_permission(self, request, view):
        return user_can(request.user, 'test_cancellation')


OUTSOURCE_ROLES = REJECTION_STAFF_ROLES

EXTRA_SAMPLE_ROLES = HOLD_ACCESS_ROLES

SAMPLE_ACCESSION_ROLES = frozenset({
    User.ROLE_RECEPTIONIST,
    User.ROLE_TECHNICIAN,
})

SCAN_LOG_ROLES = frozenset({
    User.ROLE_RECEPTIONIST,
    User.ROLE_TECHNICIAN,
    User.ROLE_SUPER_ADMIN,
    User.ROLE_ADMIN,
})


class CanAccessSampleAccession(permissions.BasePermission):
    message = 'You do not have permission to access sample accession.'

    def has_permission(self, request, view):
        return user_can(request.user, 'sample_accession')


class CanAccessExtraSamples(permissions.BasePermission):
    message = 'You do not have permission to access extra samples.'

    def has_permission(self, request, view):
        return user_can(request.user, 'extra_sample')


class CanAccessScanLog(permissions.BasePermission):
    message = 'You do not have permission to access scan logs.'

    def has_permission(self, request, view):
        return user_can(request.user, 'scan_log')


class CanAccessOutsource(permissions.BasePermission):
    message = 'You do not have permission to access outsource transfers.'

    def has_permission(self, request, view):
        return user_can(request.user, 'out_sources', 'out_received')


class IsAdmin(permissions.BasePermission):
    """Zone Admin or Super Admin."""

    message = 'You do not have permission to perform this action.'

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superuser or user.role in User.ADMIN_ROLES)
        )


class IsClinicalStaff(permissions.BasePermission):
    """Admin, Technician, or Pathologist."""

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role in User.CLINICAL_ROLES
        )


class IsTechnicianOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in {
            User.ROLE_SUPER_ADMIN,
            User.ROLE_ADMIN,
            User.ROLE_TECHNICIAN,
        }


class IsPathologistOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in {
            User.ROLE_SUPER_ADMIN,
            User.ROLE_ADMIN,
            User.ROLE_PATHOLOGIST,
        }


class TestParameterPermission(permissions.BasePermission):
    """Read: clinical staff + franchise (sample reports). Write: admin / super admin only."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return request.user.role in (
                User.CLINICAL_ROLES
                | User.FRANCHISE_ROLES
                | {User.ROLE_USER, User.ROLE_HR, User.ROLE_RECEPTIONIST}
            )
        return request.user.role in User.ADMIN_ROLES
