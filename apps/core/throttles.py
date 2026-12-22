from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


class RegistrationRateThrottle(AnonRateThrottle):
    scope = "registration"


class TokenRefreshRateThrottle(AnonRateThrottle):
    scope = "token_refresh"


class TalkRequestRateThrottle(UserRateThrottle):
    scope = "talk_request"


class CrisisResourceRateThrottle(AnonRateThrottle):
    scope = "crisis_resources"
