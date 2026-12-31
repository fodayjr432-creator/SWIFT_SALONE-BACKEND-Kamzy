from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class SetupAnonRateThrottle(AnonRateThrottle):
    """Strict rate limit for the unauthenticated setup endpoint."""
    scope = "setup"
    rate = "5/min"


class SetupUserRateThrottle(UserRateThrottle):
    scope = "setup"
    rate = "5/min"


class AuthAnonRateThrottle(AnonRateThrottle):
    """Rate limit for authentication-sensitive unauthenticated operations."""
    scope = "auth"
    rate = "10/min"


class StaffWriteUserRateThrottle(UserRateThrottle):
    """Stricter limit for platform staff write operations."""
    scope = "staff_write"
    rate = "30/min"


class FinanceWriteUserRateThrottle(UserRateThrottle):
    """Stricter limit for financial write operations."""
    scope = "finance_write"
    rate = "20/min"


class GeneralUserRateThrottle(UserRateThrottle):
    """General authenticated API traffic limit."""
    scope = "general_user"
    rate = "120/min"


class GeneralAnonRateThrottle(AnonRateThrottle):
    """General unauthenticated API traffic limit."""
    scope = "general_anon"
    rate = "60/min"
