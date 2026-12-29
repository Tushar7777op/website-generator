"""Opt-in /.well-known/security.txt output (RFC 9116)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest
from core.errors import ConfigError
from core.linkcheck import check_security_txt
from core.security_txt import (
    SecurityTxtConfigError,
    build_security_txt,
    security_txt_settings,
)

from cli import main
from tests.site_factory import build_site, make_site

FUTURE = "2099-12-31T23:59:59Z"
PAST = "2020-01-01T00:00:00Z"
RELATIVE = ".well-known/security.txt"


class _Config(dict):
    def get(self, key, default=None):  # dotted lookup like Config.get
        if key in self:
            return dict.get(self, key, default)
        node = dict(self)
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node


def _config(**security):
    return _Config({"site": {"base_url": "https://example.com/"}, "security_txt": security})


def _site(tmp_path, monkeypatch, security=None, base_url="https://example.com"):
    overrides = {"site": {"base_url": base_url}}
    if security is not None:
        overrides["security_txt"] = security
    root = make_site(tmp_path / "site", overrides)
    monkeypatch.chdir(root)
    return root


def _run(*args):
    return main(list(args))


def test_disabled_by_default_writes_nothing(tmp_path, monkeypatch):
    root = _site(tmp_path, monkeypatch)
    build_site(root)
    assert not (root / "output" / ".well-known").exists()


def test_enabled_false_ignores_incomplete_settings(tmp_path, monkeypatch):
    root = _site(tmp_path, monkeypatch, {"enabled": False, "contact": "not a uri"})
    build_site(root)
    assert not (root / "output" / RELATIVE).exists()


def test_enabled_writes_all_rfc_9116_fields(tmp_path, monkeypatch):
    root = _site(
        tmp_path,
        monkeypatch,
        {
            "enabled": True,
            "contact": ["mailto:security@example.com", "https://example.com/security"],
            "expires": FUTURE,
            "encryption": "https://example.com/pgp-key.txt",
            "acknowledgments": "https://example.com/hall-of-fame",
            "preferred_languages": ["en", "fa"],
            "policy": "https://example.com/security-policy",
            "hiring": "https://example.com/jobs",
        },
    )
    build_site(root)
    text = (root / "output" / RELATIVE).read_text(encoding="utf-8")
    assert text == (
        "Contact: mailto:security@example.com\n"
        "Contact: https://example.com/security\n"
        f"Expires: {FUTURE}\n"
        "Encryption: https://example.com/pgp-key.txt\n"
        "Acknowledgments: https://example.com/hall-of-fame\n"
        "Preferred-Languages: en, fa\n"
        "Canonical: https://example.com/.well-known/security.txt\n"
        "Policy: https://example.com/security-policy\n"
        "Hiring: https://example.com/jobs\n"
    )


def test_minimal_settings_and_explicit_canonical():
    text = build_security_txt(
        _config(
            enabled=True,
            contact="mailto:security@example.com",
            expires=FUTURE,
            canonical="https://security.example.com/.well-known/security.txt",
        )
    )
    assert text == (
        "Contact: mailto:security@example.com\n"
        f"Expires: {FUTURE}\n"
        "Canonical: https://security.example.com/.well-known/security.txt\n"
    )


def test_canonical_is_left_out_without_a_base_url():
    config = _Config({
        "security_txt": {"enabled": True, "contact": "mailto:a@example.com", "expires": FUTURE}
    })
    assert "Canonical:" not in build_security_txt(config)


def test_unquoted_yaml_timestamp_is_accepted():
    expires = datetime(2099, 12, 31, 23, 59, 59, tzinfo=UTC)
    settings = security_txt_settings(
        _config(enabled=True, contact="mailto:a@example.com", expires=expires)
    )
    assert settings["expires"] == expires.isoformat()


@pytest.mark.parametrize(
    ("security", "message"),
    [
        ({"enabled": True, "expires": FUTURE}, "contact is missing"),
        ({"enabled": True, "contact": "mailto:a@example.com"}, "expires is missing"),
        (
            {"enabled": True, "contact": "security@example.com", "expires": FUTURE},
            "is not a URI",
        ),
        (
            {"enabled": True, "contact": "mailto:a@example.com", "expires": "2099-12-31"},
            "no time zone",
        ),
        (
            {"enabled": True, "contact": "mailto:a@example.com", "expires": "soon"},
            "not an ISO 8601 timestamp",
        ),
        (
            {
                "enabled": True,
                "contact": "mailto:a@example.com",
                "expires": FUTURE,
                "contakt": "x",
            },
            "Unknown security_txt setting",
        ),
        (
            {
                "enabled": True,
                "contact": "mailto:a@example.com\nExpires: x",
                "expires": FUTURE,
            },
            "single line",
        ),
    ],
)
def test_invalid_enabled_settings_are_config_errors(security, message):
    with pytest.raises(SecurityTxtConfigError, match=message):
        security_txt_settings(_config(**security))


def test_build_fails_clearly_when_enabled_without_contact(tmp_path, monkeypatch, capsys):
    root = _site(tmp_path, monkeypatch, {"enabled": True, "expires": FUTURE})
    with pytest.raises(ConfigError, match="security_txt.contact is missing"):
        build_site(root)


def _write(tmp_path, text):
    target = tmp_path / ".well-known"
    target.mkdir(exist_ok=True)
    (target / "security.txt").write_text(text, encoding="utf-8")


def test_check_ignores_security_txt_when_disabled(tmp_path):
    assert check_security_txt(tmp_path, False) == []


def test_check_reports_a_missing_file(tmp_path):
    problems = check_security_txt(tmp_path, True)
    assert [(p.rule, p.file) for p in problems] == [("missing-security-txt", RELATIVE)]


def test_check_accepts_a_healthy_file(tmp_path):
    _write(tmp_path, f"# comment\ncontact: mailto:a@example.com\nExpires: {FUTURE}\n")
    assert check_security_txt(tmp_path, True) == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (f"Expires: {FUTURE}\n", "no Contact field"),
        ("Contact: mailto:a@example.com\n", "no Expires field"),
        ("Contact: mailto:a@example.com\nExpires: yesterday\n", "not an ISO 8601"),
        (
            f"Contact: mailto:a@example.com\nExpires: {FUTURE}\nExpires: {FUTURE}\n",
            "more than one Expires",
        ),
    ],
)
def test_check_reports_malformed_files(tmp_path, text, message):
    _write(tmp_path, text)
    problems = check_security_txt(tmp_path, True)
    assert [p.rule for p in problems] == ["malformed-security-txt"]
    assert message in problems[0].message


def test_check_warns_about_an_expired_file(tmp_path):
    _write(tmp_path, f"Contact: mailto:a@example.com\nExpires: {PAST}\n")
    problems = check_security_txt(tmp_path, True, now=datetime.now(UTC) + timedelta(days=1))
    assert [(p.rule, p.severity) for p in problems] == [("expired-security-txt", "warning")]


def test_wg_check_on_a_real_build(tmp_path, monkeypatch, capsys):
    root = _site(
        tmp_path,
        monkeypatch,
        {"enabled": True, "contact": "mailto:security@example.com", "expires": FUTURE},
    )
    config = str(root / "config.yaml")
    assert _run("build", "--config", config) == 0
    capsys.readouterr()
    assert _run("check", "--no-build", "--strict", "--json", "--config", config) == 0
    capsys.readouterr()
    (root / "output" / RELATIVE).unlink()
    assert _run("check", "--no-build", "--json", "--config", config) == 1
    out = capsys.readouterr().out
    payload, _ = json.JSONDecoder().raw_decode(out[out.index("{") :])
    assert [(p["rule"], p["file"]) for p in payload["problems"]] == [
        ("missing-security-txt", RELATIVE)
    ]
