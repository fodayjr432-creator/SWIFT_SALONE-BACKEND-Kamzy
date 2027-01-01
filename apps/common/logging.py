import logging
import re

SENSITIVE_KEYS = {
    "password",
    "password_confirmation",
    "passwd",
    "secret",
    "token",
    "authorization",
    "auth",
    "api_key",
    "apikey",
    "access_token",
    "refresh_token",
    "session",
    "sessionid",
    "database_url",
    "db_password",
    "connection_string",
    "private_key",
    "client_secret",
    "service_role_key",
    "service-role-key",
    "supabase_service_role_key",
    "supabase_anon_key",
    "admin_setup_bootstrap_token",
    "bootstrap_token",
    "x_bootstrap_token",
    "x-bootstrap-token",
}

_REDACTED = "[REDACTED]"

_KEY_PATTERN = re.compile(
    r"(?i)\b("
    + "|".join(re.escape(k) for k in sorted(SENSITIVE_KEYS, key=len, reverse=True))
    + r")\b\s*[:=]\s*([^\s,;]+)"
)
_BEARER_PATTERN = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~-]+")
_JSON_KEY_PATTERN = re.compile(
    r"(?i)[\"']("
    + "|".join(re.escape(k) for k in sorted(SENSITIVE_KEYS, key=len, reverse=True))
    + r")[\"']\s*:\s*[\"'][^\"']*[\"']"
)


class SensitiveDataFilter(logging.Filter):
    def filter(self, record):
        try:
            record.msg = self._redact(str(record.msg))
            if isinstance(record.args, dict):
                record.args = self._redact_structure(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(self._redact_structure(value) for value in record.args)
        except Exception:  # pragma: no cover - never break logging
            pass
        return True

    def _redact_structure(self, value):
        if isinstance(value, dict):
            return {
                key: (
                    _REDACTED
                    if str(key).lower() in SENSITIVE_KEYS
                    else self._redact_structure(child)
                )
                for key, child in value.items()
            }
        if isinstance(value, (list, tuple, set)):
            redacted = [self._redact_structure(child) for child in value]
            return tuple(redacted) if isinstance(value, tuple) else redacted
        if isinstance(value, str):
            return self._redact(value)
        if isinstance(value, BaseException):
            return self._redact(str(value))
        return value

    def _redact(self, text):
        text = _BEARER_PATTERN.sub("Bearer [REDACTED]", text)
        text = _KEY_PATTERN.sub(lambda match: f"{match.group(1)}={_REDACTED}", text)
        return _JSON_KEY_PATTERN.sub(
            lambda match: f'"{match.group(1)}": "{_REDACTED}"',
            text,
        )
