"""The public catalog of cardputer.cc: parsing targets, package information and download."""
import hashlib
import json
import os
import re
import subprocess

REGISTRY_URL = "https://cardputer.cc/generated/registry.json"
DEB_PREFIX = "https://github.com/CardputerZero/packages/releases/download/"


def parse_codes(lines):
    """Turn input lines into share codes.

    Args:
        lines: URLs or share codes. Empty lines and lines starting with # are ignored.

    Returns:
        (list of unique codes, list of lines that could not be parsed)
    """
    codes, bad = [], []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"(?:https://cardputer\.cc/#/apps/)?([A-Za-z0-9_-]+)/?", line)
        if not m:
            bad.append(line)
        elif m.group(1) not in codes:
            codes.append(m.group(1))
    return codes, bad


def about(app):
    """Text used by the list search: description, categories, author and localized names. Missing fields are skipped."""
    author = app.get("author") or {}
    texts = [app.get("summary"), app.get("description"), *(app.get("categories") or []),
             author.get("display_name"), author.get("github")]
    for local in (app.get("i18n") or {}).values():
        local = local or {}
        texts += [local.get("title"), local.get("summary"), local.get("description")]
    return " ".join(" ".join(str(t).split()) for t in texts if t)


def resolve(codes, registry):
    """Turn share codes into package information. Formats are checked because the values are used remotely.

    Args:
        codes: share codes, case-insensitive.
        registry: the catalog returned by load_registry().

    Returns:
        (list of apps, list of error messages). An app is a dict with code, package, version, url,
        sha256, title, size, file, about and summary.
    """
    by_code = {a.get("share_code", "").upper(): a for a in registry["apps"]}
    apps, errors = [], []
    for code in codes:
        app = by_code.get(code.upper())
        if app is None:
            errors.append(f"{code}: not in the store catalog")
            continue
        d = app.get("download") or {}
        package, version = d.get("package", ""), app.get("version", "")
        url, sha = d.get("url", ""), d.get("sha256", "")
        if not (
            d.get("type") == "deb"
            and re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", package)
            and re.fullmatch(r"[A-Za-z0-9.+~:-]+", version)
            and re.fullmatch(r"[0-9a-f]{64}", sha)
            and url.startswith(DEB_PREFIX)
        ):
            errors.append(f"{code}: skipped, unexpected download information")
            continue
        if any(a["package"] == package for a in apps):
            continue  # duplicates, e.g. codes that differ only in case
        apps.append({"code": app.get("share_code") or code, "package": package,
                     "version": version, "url": url, "sha256": sha,
                     "title": " ".join(str(app.get("title") or package).split()),
                     "size": d.get("size") or 0, "file": f"{package}.deb", "about": about(app), "summary": " ".join(str(app.get("summary") or "").split())})
    return apps, errors


def all_codes(registry):
    """Share codes of every app in the catalog."""
    return [a["share_code"] for a in registry["apps"] if a.get("share_code")]


def fetch(url, path):
    """Save url to path. Raises on failure."""
    subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", path, url], check=True)


def load_registry(tmp):
    """Download the store catalog (JSON) into tmp and read it."""
    path = os.path.join(tmp, "registry.json")
    fetch(REGISTRY_URL, path)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_of(path):
    """SHA-256 of a file as a hex string."""
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()
