"""Optional /.well-known/security.txt output (RFC 9116).

security.txt tells security researchers how to report vulnerabilities.
It is off by default::

    security_txt:
      enabled: false
      contact: mailto:security@example.com   # or a list of URIs (required)
      expires: "2027-12-31T23:59:59Z"         # ISO 8601 with a time zone (required)
      encryption: https://example.com/pgp-key.txt
      acknowledgments: https://example.com/hall-of-fame
      preferred_languages: en, fa            # or a list
      canonical: ""                          # default: <site.base_url>/.well-known/security.txt
      policy: https://example.com/security-policy
      hiring: https://example.com/jobs

When enabled, the build writes output/.well-known/security.txt. Every
field except enabled and preferred_languages holds a URI, or a list of
URIs for the fields RFC 9116 allows to repeat. The output is deterministic
and UTF-8 with LF line endings.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from utils.fs_manager import FileSystemManager

SECURITY_DIR = ".well-known"
SECURITY_FILE = "security.txt"
SECURITY_PATH = f"{SECURITY_DIR}/{SECURITY_FILE}"

# Config key -> field name, in the order they are written.
URI_FIELDS = (
    ("contact", "Contact"),
    ("encryption", "Encryption"),
    ("acknowledgments", "Acknowledgments"),
    ("canonical", "Canonical"),
    ("policy", "Policy"),
    ("hiring", "Hiring"),
)
KNOWN_KEYS = frozenset(
    {"enabled", "expires", "preferred_languages", *(key for key, _ in URI_FIELDS)}
)


class SecurityTxtConfigError(ValueError):
    """The security_txt section is enabled but incomplete or invalid."""


def _flag(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _values(raw: Any, key: str) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        items = [raw]
    elif isinstance(raw, (list, tuple)):
        items = list(raw)
    else:
        raise SecurityTxtConfigError(
            f"security_txt.{key} must be a string or a list of strings."
        )
    values = []
    for item in items:
        if not isinstance(item, str):
            raise SecurityTxtConfigError(f"security_txt.{key} must contain only strings.")
        text = item.strip()
        if "\n" in text or "\r" in text:
            raise SecurityTxtConfigError(f"security_txt.{key} must be a single line.")
        if text:
            values.append(text)
    return values


def _check_uri(value: str, key: str) -> None:
    parts = urlsplit(value)
    if not parts.scheme or any(char.isspace() for char in value):
        raise SecurityTxtConfigError(
            f"security_txt.{key} value {value!r} is not a URI; "
            "use a scheme such as 'mailto:security@example.com' or 'https://example.com/security'."
        )


def parse_expires(value: str) -> datetime:
    """Parse an RFC 9116 Expires timestamp (ISO 8601 with a time zone)."""
    text = value.strip()
    candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise SecurityTxtConfigError(
            f"security_txt.expires {value!r} is not an ISO 8601 timestamp; "
            "use a value such as '2027-12-31T23:59:59Z'."
        ) from exc
    if parsed.tzinfo is None:
        raise SecurityTxtConfigError(
            f"security_txt.expires {value!r} has no time zone; "
            "add 'Z' or an offset such as '+03:30'."
        )
    return parsed


def security_txt_settings(config: Any) -> dict[str, Any]:
    """Read and validate the security_txt section.

    Returns {"enabled": False} when the section is off. Raises
    SecurityTxtConfigError when it is on but invalid.
    """
    raw = config.get("security_txt", {})
    if raw is True:
        raw = {"enabled": True}
    if raw is None or raw is False:
        return {"enabled": False}
    if not isinstance(raw, dict):
        raise SecurityTxtConfigError("security_txt must be a mapping of security.txt settings.")
    if not _flag(raw.get("enabled"), False):
        return {"enabled": False}

    unknown = sorted(str(key) for key in raw if key not in KNOWN_KEYS)
    if unknown:
        raise SecurityTxtConfigError(
            f"Unknown security_txt setting(s): {', '.join(unknown)}. "
            f"Known settings are {', '.join(sorted(KNOWN_KEYS))}."
        )

    settings: dict[str, Any] = {"enabled": True}
    for key, _field in URI_FIELDS:
        settings[key] = _values(raw.get(key), key)
        for value in settings[key]:
            _check_uri(value, key)
    if not settings["contact"]:
        raise SecurityTxtConfigError(
            "security_txt.enabled is true but security_txt.contact is missing; "
            "set at least one contact URI, such as 'mailto:security@example.com'."
        )

    expires = raw.get("expires")
    if isinstance(expires, datetime):
        if expires.tzinfo is None:
            raise SecurityTxtConfigError("security_txt.expires has no time zone.")
        expires_text = expires.isoformat()
    elif expires is not None and not isinstance(expires, str):
        # A plain YAML date (2027-12-31) has no time of day or time zone.
        raise SecurityTxtConfigError(
            f"security_txt.expires {expires!r} is not a timestamp; "
            "use a value such as '2027-12-31T23:59:59Z'."
        )
    else:
        expires_text = str(expires or "").strip()
    if not expires_text:
        raise SecurityTxtConfigError(
            "security_txt.enabled is true but security_txt.expires is missing; "
            "set an expiry timestamp such as '2027-12-31T23:59:59Z'."
        )
    settings["expires"] = expires_text
    settings["expires_at"] = parse_expires(expires_text)

    languages = raw.get("preferred_languages")
    if isinstance(languages, (list, tuple)):
        languages = ", ".join(_values(languages, "preferred_languages"))
    elif languages is not None and not isinstance(languages, str):
        raise SecurityTxtConfigError(
            "security_txt.preferred_languages must be a string or a list of strings."
        )
    languages = str(languages or "").strip()
    if "\n" in languages or "\r" in languages:
        raise SecurityTxtConfigError("security_txt.preferred_languages must be a single line.")
    settings["preferred_languages"] = languages

    if not settings["canonical"]:
        base_url = str(config.get("site.base_url", "") or "").strip().rstrip("/")
        if base_url:
            settings["canonical"] = [f"{base_url}/{SECURITY_PATH}"]
    return settings


def build_security_txt(config: Any) -> str:
    """Render security.txt from the validated settings."""
    settings = security_txt_settings(config)
    if not settings["enabled"]:
        return ""
    lines = [f"Contact: {value}" for value in settings["contact"]]
    lines.append(f"Expires: {settings['expires']}")
    lines += [f"Encryption: {value}" for value in settings["encryption"]]
    lines += [f"Acknowledgments: {value}" for value in settings["acknowledgments"]]
    if settings["preferred_languages"]:
        lines.append(f"Preferred-Languages: {settings['preferred_languages']}")
    lines += [f"Canonical: {value}" for value in settings["canonical"]]
    lines += [f"Policy: {value}" for value in settings["policy"]]
    lines += [f"Hiring: {value}" for value in settings["hiring"]]
    return "\n".join(lines) + "\n"


def is_expired(settings: dict[str, Any], now: datetime | None = None) -> bool:
    expires_at = settings.get("expires_at")
    if not isinstance(expires_at, datetime):
        return False
    return expires_at <= (now or datetime.now(UTC))


def write_security_txt(
    config: Any,
    output_dir: Path,
    fs_manager: FileSystemManager,
) -> list[Path]:
    """Write output/.well-known/security.txt when enabled; returns the paths written."""
    settings = security_txt_settings(config)
    if not settings["enabled"]:
        return []
    target = output_dir / SECURITY_DIR / SECURITY_FILE
    fs_manager.write_file(target, build_security_txt(config))
    return [target]
