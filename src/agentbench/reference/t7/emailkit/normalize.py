import re
import unicodedata
from email.header import decode_header  # noqa: F401

LABEL = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")


def normalize_email(raw):
    if not isinstance(raw, str):
        raise TypeError("email must be a string")
    s = unicodedata.normalize("NFC", raw).strip()
    if not s or len(s) > 254:
        raise ValueError("empty or too long")
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in s):
        raise ValueError("whitespace or control char")
    if s.count("@") == 0:
        raise ValueError("missing @")
    local, _, domain = s.rpartition("@")
    if not local or not domain:
        raise ValueError("empty local or domain")
    if local.startswith(".") or local.endswith(".") or ".." in local:
        raise ValueError("bad dots in local")
    local = local.lower()
    domain = domain.lower()
    if not domain.isascii():
        try:
            domain = domain.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise ValueError("bad idn") from exc
    labels = domain.split(".")
    if len(domain) > 253 or any(not lb or len(lb) > 63 for lb in labels):
        raise ValueError("bad label length")
    for lb in labels:
        if not LABEL.match(lb):
            raise ValueError("bad label")
    if len(labels) < 2:
        raise ValueError("domain needs a dot")
    if domain in ("gmail.com", "googlemail.com"):
        domain = "gmail.com"
        local = local.split("+", 1)[0].replace(".", "")
        if not local:
            raise ValueError("empty gmail local")
    return f"{local}@{domain}"
