"""Privacy checks for the public sources and Pages artifact. Never log matched text."""
import argparse
import html
import os
import re
import subprocess
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
# This address is deliberately published in the contact section.
PUBLIC_EMAIL = "info@okleika.win"
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-zа-я]{2,}", re.I)
PHONE = re.compile(r"(?<![\w+])(?:\+[1-9](?:[ \t().\u00a0-]{0,3}\d){8,14}|8[ -]?\(?[349]\d{2}\)?[ -]?\d{3}[ -]?\d{2}[ -]?\d{2})(?![\w])")
HOME = re.compile(r"(?i)(?:[a-z]:[\\/]+(?:users|documents and settings)[\\/]+|/(?:home|Users)/)[^/\s\\]+")
MAIL = re.compile(r"(?i)(?:https?://(?:mail\.google\.com|outlook\.live\.com|drive\.google\.com|docs\.google\.com)/|(?:https?://)?t\.me/(?:joinchat/|\+[a-z0-9_-]+)|(?:^|\n)(?:To|From|Cc|Bcc|Кому|От кого):\s+[^\n<>]{1,120}<)")
PERSONAL = re.compile(
    r"(?i)(?:\b(?:снилс|паспорт(?:а)?|серия и номер|адрес проживания|домашний адрес|дата рождения|"
    r"номер телефона|date of birth|home address|passport number)\b[\s:=№-]{1,10}.{3,}|"
    r'\b(?:first_name|last_name|full_name|phone_number|phoneNumber|birthdate|dateOfBirth|home_address|personal_email)\b'
    r"""["']?\s*[:=]\s*["'][^"'\s]{2,}|"""
    r"\b\d{3}-\d{3}-\d{3}[ -]\d{2}\b|\b(?:ул\.|улица)\s+[^,;\n]{2,52},\s*(?:д\.|дом)\s*\d+)"
)
BLOCKED_PARTS = {".git", ".ssh", ".aws", ".npmrc", ".netrc", ".env", ".htpasswd", "id_rsa", "id_ed25519",
                 "outreach", "mail_review_private", "node_modules", "__pycache__", "exports"}
PRIVATE_SUFFIXES = {".eml", ".msg", ".mbox", ".pfx", ".p12", ".pem", ".key", ".sqlite", ".sqlite3", ".bak", ".log", ".map", ".xlsx"}
ESCAPED = re.compile(r"\\u([0-9A-Fa-f]{4})")
TEXT = {".json", ".html", ".js", ".css", ".svg", ".txt", ".xml", ".py", ".md", ".cjs", ".yml", ".yaml", ".toml", ".sh", ".mjs", ".ts", ".ini", ".csv", ".ps1", ""}


@lru_cache(maxsize=1)
def private_terms():
    # Keep real names in a local file outside Git. CI can use an optional private variable.
    path = ROOT.parent / "outreach" / "publication-private-terms.txt"
    terms = os.environ.get("OKLEIKA_PRIVATE_TERMS", "").splitlines()
    if path.is_file():
        terms += path.read_text(encoding="utf-8-sig").splitlines()
    return tuple({unicodedata.normalize("NFKC", x.strip()).casefold() for x in terms if len(x.strip()) >= 4})


def private_reference(text):
    folded = unicodedata.normalize("NFKC", text).casefold()
    return any(s in folded and re.search(r"(?<![а-яa-z])" + re.escape(s) + r"(?![а-яa-z])", folded) for s in private_terms())


def issue(text, allow_contact=False):
    """Report a category, never an excerpt. Check encoded representations as well."""
    if "%" in text or "&" in text or "\\u" in text:
        for _ in range(2):
            decoded = html.unescape(unquote(ESCAPED.sub(lambda m: chr(int(m[1], 16)), text)))
            if decoded == text:
                break
            text = decoded
    value = unicodedata.normalize("NFKC", text)
    if "@" in value:
        for match in EMAIL.finditer(value):
            if not (allow_contact and match[0].lower() == PUBLIC_EMAIL):
                return "email"
    if HOME.search(value):
        return "local path"
    if MAIL.search(value):
        return "private correspondence or file link"
    if PHONE.search(value):
        return "telephone"
    if PERSONAL.search(value):
        return "personal details"
    if private_reference(value):
        return "private name or identifier"
    return None


def file_issue(rel):
    parts = [s.lower() for s in rel.parts]
    if any(s in BLOCKED_PARTS or s.startswith(".env.") or ".private." in s for s in parts):
        return "private file"
    if rel.suffix.lower() in PRIVATE_SUFFIXES or rel.name.lower() in {"credentials.json", "secrets.json"}:
        return "private file"
    return issue(rel.as_posix())


def webp_issue(blob):
    if len(blob) < 12 or blob[:4] != b"RIFF" or blob[8:12] != b"WEBP":
        return "invalid WebP"
    pos = 12
    while pos + 8 <= len(blob):
        if blob[pos:pos+4] in (b"EXIF", b"XMP "):
            return "image metadata"
        n = int.from_bytes(blob[pos+4:pos+8], "little")
        pos += 8 + n + n % 2
    if pos != len(blob) or int.from_bytes(blob[4:8], "little") + 8 != len(blob):
        return "invalid WebP length"
    return None


def enforce(rel, category):
    if category:
        label = "<redacted filename>" if file_issue(rel) else rel.as_posix()
        raise SystemExit(f"Privacy check failed ({category}): {label}. Value withheld.")


def check_source(rel):
    file = ROOT / rel
    enforce(rel, file_issue(rel))
    if file.is_symlink() or any(p.is_symlink() for p in file.parents if ROOT in p.parents):
        enforce(rel, "symbolic link")
    if rel.suffix.lower() in TEXT or rel.suffix.lower() == ".webp":
        check_content(rel, file.read_bytes())


def check_content(rel, content):
    if rel.suffix.lower() == ".webp":
        enforce(rel, webp_issue(content))
    elif rel.suffix.lower() in TEXT:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            enforce(rel, "expected UTF-8 text")
        allow = rel.as_posix() in ("site/method.html", "scripts/privacy_guard.py")
        enforce(rel, issue(text, allow))


def check_sources():
    # All tracked files, plus new source files during local development.
    def listed(*args):
        return subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(), "ls-files", "-z", *args],
                                       cwd=ROOT).decode("utf-8").split("\0")
    files = set(listed("--cached")) | set(listed("--others", "--exclude-standard", "--",
                                              "data", "scripts", "site", ".github", "*.md", ":!docs/"))
    count = 0
    for name in sorted(files):
        if name and ((ROOT / name).exists() or (ROOT / name).is_symlink()):
            check_source(Path(name))
            count += 1
    print(f"Privacy check passed for {count} source files.")


def check_staged():
    """Inspect the index, including partial commits where working files differ."""
    def git(*args):
        return subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(), *args],
                                       cwd=ROOT, stderr=subprocess.DEVNULL)

    names = set(git("diff", "--cached", "--no-renames", "--name-only", "--diff-filter=ACMRTU", "-z").split(b"\0"))
    names.discard(b"")
    checked = 0
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        if name not in names:
            continue
        rel = Path(name.decode("utf-8"))
        enforce(rel, file_issue(rel))
        mode, digest, stage = meta.split()
        if mode not in (b"100644", b"100755") or stage != b"0":
            enforce(rel, "link, submodule or unmerged file")
        if rel.suffix.lower() in TEXT or rel.suffix.lower() == ".webp":
            check_content(rel, git("cat-file", "blob", digest.decode("ascii")))
        checked += 1
    if checked != len(names):
        raise SystemExit("Some staged files were not checked.")
    print(f"Privacy check passed for {checked} staged files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="Check changes staged for the next commit")
    if parser.parse_args().staged:
        check_staged()
    else:
        check_sources()
