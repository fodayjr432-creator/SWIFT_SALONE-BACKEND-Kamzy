import logging
import re

SENSITIVE_KEYS = {
    "password", "passwd", "secret", "token", "authorization", "auth",
    "api_key", "apikey", "access_token", "refresh_token", "session",
    "sessionid", "database_url", "db_password", "connection_string",
    "private_key", "client_secret",
}

_REDACTED = "[REDACTED]"

_KEY_PATTERN = re.compile(
    r"(?i)\b(" + "|".join(re.escape(k) for k in SENSITIVE_KEYS) + r")\s*[:=]\s*([^\s,;]+)",
)


class SensitiveDataFilter(logging.Filter):
    def filter(self, record):
        try:
            record.msg = self._redact(str(record.msg))
            if isinstance(record.args, dict):
                record.args = {k: (self._redact_value(k, v)) for k, v in record.args.items()}
            elif isinstance(record.args, tuple):
                record.args = tuple(self._redact_value(None, v) for v in record.args)
        except Exception:  # pragma: no cover - never break logging
            pass
        return True

    def _redact_value(self, key, value):
        if key and str(key).lower() in SENSITIVE_KEYS:
            return _REDACTED
        if isinstance(value, str):
            return self._redact(value)
        return value

    def _redact(self, text):
        return _KEY_PATTERN.sub(lambda m: f"{m.group(1)}={_REDACTED}", text)
