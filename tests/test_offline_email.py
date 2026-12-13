"""Presidio's email check runs offline: no request to the internet, no cache file."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from presidio_analyzer.predefined_recognizers import EmailRecognizer

from pii_airlock.engine import _build_registry
from pii_airlock.offline_email import OfflineEmailRecognizer

ROOT = Path(__file__).resolve().parents[1]


def test_the_registry_has_only_the_offline_email_recognizer():
    registry = _build_registry(["en", "fr"], None)
    emails = [r for r in registry.recognizers if "EMAIL_ADDRESS" in r.supported_entities]
    assert sorted(r.supported_language for r in emails) == ["en", "fr"]
    assert all(type(r) is OfflineEmailRecognizer for r in emails)


def test_replacing_keeps_the_patterns_context_and_language():
    original = EmailRecognizer(supported_language="fr", context=["courriel"])
    offline = OfflineEmailRecognizer.replacing(original)
    assert (offline.patterns, offline.context, offline.supported_language, offline.name) == \
        (original.patterns, original.context, original.supported_language, original.name)


@pytest.mark.parametrize("address,valid", [
    ("jean.dupont@example.com", True),
    ("marie@exemple.fr", True),
    ("someone@host.notarealsuffix", False),
])
def test_the_domain_is_checked_against_the_bundled_list(address, valid):
    assert OfflineEmailRecognizer().validate_result(address) is valid


def test_finding_an_email_opens_no_connection_and_writes_no_file(tmp_path):
    code = (
        "import socket\n"
        "def no_network(*_a, **_k):\n"
        "    raise AssertionError('the email check opened a connection')\n"
        "socket.socket.connect = no_network\n"
        "from pii_airlock.engine import _build_registry\n"
        "registry = _build_registry(['en'], None)\n"
        "email = next(r for r in registry.recognizers if 'EMAIL_ADDRESS' in r.supported_entities)\n"
        "print(len(email.analyze('Write to jean.dupont@example.com', ['EMAIL_ADDRESS'])))\n"
    )
    env = {k: v for k, v in os.environ.items() if k not in ("TLDEXTRACT_CACHE", "XDG_CACHE_HOME")}
    env["HOME"] = str(tmp_path)
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True,
                         text=True, check=True).stdout
    assert out.strip() == "1"
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == []
