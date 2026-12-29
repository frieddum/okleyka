"""Fail closed on unintended public data. All examples below are synthetic."""
from pathlib import Path
import tempfile
from unittest.mock import patch
import privacy_guard as guard


def run():
    assert not guard.issue("Product 2024, 750 ml, 12.5%")
    assert not guard.issue(guard.PUBLIC_EMAIL, allow_contact=True)
    for case, value in enumerate([
        guard.PUBLIC_EMAIL,
        "tester" + "@" + "example.invalid",
        "person" + "%2540" + "example.invalid",
        "person" + "&#64;" + "example.invalid",
        "person" + chr(92) + "u0040example.invalid",
        "C:" + "/Us" + "ers/" + "sample/Documents",
        "C:" + "\\Users\\" + "sample",
        "/" + "home/" + "sample/file",
        "+" + "7 (000) 000-00-00",
        "+" + "44 0000 000000",
        "8 " + "(900) 000-00-00",
        "дата" + " рождения: 01.01.1900",
        "улица" + " Тестовая, дом 1",
        "https:" + "//mail.google.com/mail/u/0/",
        "https:" + "//drive.google.com/file/d/example",
        '"phone_' + 'number": "testvalue"',
    ]):
        assert guard.issue(value), f"Expected a privacy warning in synthetic case {case}"
    with patch.object(guard, "private_terms", return_value=("exampleperson",)):
        assert guard.private_reference("ExamplePerson")
        assert guard.issue("ExamplePerson")
        try:
            guard.enforce(Path("data/ExamplePerson.json"), "private name")
        except SystemExit as exc:
            assert "ExamplePerson" not in str(exc)
        else:
            raise AssertionError("Should stop with redacted output")
    for path in ["site/.env", ".git/config", "backup.private.json", "export.eml",
                 "nested/.env.local", "images/backup.pem", "outreach/notes.md"]:
        assert guard.file_issue(Path(path))
    assert not guard.file_issue(Path("images/evidence/card.webp"))
    assert guard.webp_issue(b"RIFF" + (12).to_bytes(4, "little") + b"WEBPEXIF" + bytes(4))
    with tempfile.TemporaryDirectory() as d:
        with patch.object(guard, "ROOT", Path(d)):
            Path(d, "test.js").write_text("person" + "@" + "example.invalid", encoding="utf-8")
            try:
                guard.check_source(Path("test.js"))
            except SystemExit as exc:
                assert "example.invalid" not in str(exc)
            else:
                raise AssertionError("Email was accepted")
    # The index, not a possibly edited working copy, defines the next commit.
    fake_index = [b"test.js\0", b"100644 " + b"a" * 40 + b" 0\ttest.js\0"]
    with patch.object(guard.subprocess, "check_output", side_effect=[*fake_index, b"const ok = true"]):
        guard.check_staged()
    with patch.object(guard.subprocess, "check_output", side_effect=[*fake_index, b"person" + b"@" + b"example.invalid"]):
        try:
            guard.check_staged()
        except SystemExit as exc:
            assert "email" in str(exc) and "example.invalid" not in str(exc)
        else:
            raise AssertionError("Private value staged for commit was missed")
    guard.check_sources()
    print("Private fields, restricted paths and safe diagnostics passed")


if __name__ == "__main__":
    run()
