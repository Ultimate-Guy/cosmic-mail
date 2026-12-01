#!/usr/bin/env python3
"""Dependency-free structural checks for the Cosmic Mail static app."""
from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


class MarkupAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.id_refs: list[tuple[str, str]] = []
        self.resources: list[str] = []
        self.symbols: set[str] = set()
        self.symbol_refs: set[str] = set()
        self.errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = dict(attrs)
        identifier = data.get("id")
        if identifier:
            if identifier in self.ids:
                self.errors.append(f"duplicate id: {identifier}")
            self.ids.append(identifier)
        for attribute in ("aria-labelledby", "aria-describedby"):
            value = data.get(attribute)
            if value:
                self.id_refs.extend((attribute, item) for item in value.split())
        if tag == "label" and data.get("for"):
            self.id_refs.append(("label[for]", str(data["for"])))
        if tag == "script" and data.get("src"):
            self.resources.append(str(data["src"]))
        if tag == "link" and data.get("href"):
            relation = (data.get("rel") or "").lower().split()
            if "stylesheet" in relation or "manifest" in relation:
                self.resources.append(str(data["href"]))
        if tag == "symbol" and identifier:
            self.symbols.add(identifier)
        if tag == "use" and data.get("href", "").startswith("#"):
            self.symbol_refs.add(str(data["href"])[1:])

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


index_path = ROOT / "index.html"
if not index_path.is_file():
    fail("index.html is missing")
audit = MarkupAudit()
audit.feed(index_path.read_text(encoding="utf-8"))
if audit.errors:
    fail("; ".join(audit.errors))
known_ids = set(audit.ids)
missing_refs = [(kind, value) for kind, value in audit.id_refs if value not in known_ids]
if missing_refs:
    fail("unresolved accessibility references: " + ", ".join(f"{kind}={value}" for kind, value in missing_refs))
missing_symbols = sorted(audit.symbol_refs - audit.symbols)
if missing_symbols:
    fail("unresolved SVG symbols: " + ", ".join(missing_symbols))
for resource in audit.resources:
    parsed = urlsplit(resource)
    if parsed.scheme or parsed.netloc or resource.startswith(("#", "data:")):
        continue
    local_path = (ROOT / parsed.path).resolve()
    if not local_path.is_relative_to(ROOT.resolve()):
        fail(f"resource escapes the app directory: {resource}")
    if not local_path.is_file():
        fail(f"missing local resource: {resource}")
for filename in ("app.js", "styles.css", "README.md", "cosmic-app.json"):
    if not (ROOT / filename).is_file():
        fail(f"required file is missing: {filename}")
manifest = json.loads((ROOT / "cosmic-app.json").read_text(encoding="utf-8"))
required = ("name", "description", "path", "entry", "icon", "category", "tags", "featured")
if any(key not in manifest for key in required):
    fail("cosmic-app.json is missing a Cosmic app registry field")
if manifest["path"] != "cosmic-mail/index.html":
    fail("cosmic-app.json path does not match Cosmic's planned apps/cosmic-mail placement")
source = (ROOT / "app.js").read_text(encoding="utf-8")
for marker in ("AES-GCM", "PBKDF2", "fetchWithTimeout", "lastPollByAccount", "pollAgain", "function downloadAttachment", "function attachmentRequestPath", "data-download-attachment", "function replyToMessage", "DUCKMAIL_DOMAIN", "function readProviderError", "function makeProviderError", "folder === 'starred'", "timeoutMs: 30000", "provider, 12000", "function ensureStorageAvailable", "storage-unavailable"):
    if marker not in source:
        fail(f"app.js is missing expected behavior: {marker}")
if "local.length >= 3" not in source:
    fail("DuckMail address names must require at least 3 characters")
if "local.length >= 2" in source:
    fail("Obsolete 2-character address rule remains")
if "pass.length < 6" not in source:
    fail("Local vault passcode minimum must be 6 characters")
if ".reader-attachments" not in (ROOT / "styles.css").read_text(encoding="utf-8"):
    fail("attachment download styles are missing")
if 'name="theme-color" content="#2dccff"' not in index_path.read_text(encoding="utf-8"):
    fail("theme-color should use Cosmic cyan (#2dccff)")
if 'data-folder="starred"' not in index_path.read_text(encoding="utf-8") or 'id="starred-count"' not in index_path.read_text(encoding="utf-8"):
    fail("the Starred folder and its message count must be present")
if "min-height: 100dvh" not in (ROOT / "styles.css").read_text(encoding="utf-8"):
    fail("the app should use dynamic viewport sizing in embedded/mobile views")
print("Cosmic Mail validation passed: "
      f"{len(known_ids)} unique HTML ids, {len(audit.resources)} local resources, "
      f"{len(audit.symbol_refs)} SVG references.")
