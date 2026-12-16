"""Offline, read-only checks for the public website. Requires Python 3.11+."""

import hashlib
import posixpath
import re
import stat
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


SECTIONS = ("home", "publications", "team", "teaching", "service")
# Review changes to the navigation code before replacing its digest (UTF-8, LF).
NAV_SCRIPT = "647e1f8f22beabfd0ff5eaf175b6b7b5dcc4f74a18a4b08e2e3d755ea3b42403"
MAGIC = {
    ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff",
    ".png": b"\x89PNG\r\n\x1a\n", ".ico": b"\x00\x00\x01\x00",
    ".gif": b"GIF8", ".webp": b"RIFF", ".avif": b"", ".pdf": b"%PDF-",
}
# Catch common mistakes without echoing the matched content into a build log.
# This is not a comprehensive secret scanner or a PDF/image sanitizer.
SECRET = re.compile(
    rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|PuTTY-User-Key-File-|"
    rb"(?:gh[pousr]_|github_pat_|dop_v1_|doo_v1_|dor_v1_|xox[baprs]-)[\w-]{20,}|"
    rb"(?:AKIA|ASIA)[0-9A-Z]{16}|(?i:authorization:\s*bearer\s+\S+|"
    rb"(?:password|passwd|api[_-]?(?:key|token)|access[_-]?token|client_secret)"
    rb"""["']?\s*[:=]\s*["']?[^\s"'<>]{6,})"""
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(root):
    """Check each entry before descending, including Windows junctions."""
    files, pending = set(), [root]
    while pending:
        path = pending.pop()
        name = path.relative_to(root).as_posix()
        info = path.lstat()
        reparse = getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        require(not reparse and not stat.S_ISLNK(info.st_mode), f"{name}: link not allowed")
        require(not path.name.startswith("."), f"{name}: hidden entry")
        if stat.S_ISDIR(info.st_mode):
            pending.extend(path.iterdir())
            continue
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"{name}: not a plain file")
        require(name in {"index.html", "_headers"} or path.suffix.lower() in {*MAGIC, ".css"},
                f"{name}: unexpected file type")
        require(not re.search(r"\.(?:php\d*|phtml|cgi|py|sh|js|env|pem|key|ppk)\.", name, re.I),
                f"{name}: suspicious double extension")
        files.add(name)
    for name in ("index.html", "_headers"):
        require(name in files, f"Missing {name}")
    return files


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.refs, self.styles, self.scripts = {}, [], [], []
        self.raw = None
        self.tabs = False

    def handle_starttag(self, tag, pairs):
        loc = f"index.html:{self.getpos()[0]}"
        attrs = dict(pairs)
        require(len(attrs) == len(pairs), f"{loc}: duplicate attribute")
        require(tag not in {"base", "iframe", "frame", "object", "embed", "form", "svg", "math"},
                f"{loc}: unexpected <{tag}>")
        require(not any(k.startswith("on") or k in {"srcdoc", "http-equiv", "ping"} for k in attrs),
                f"{loc}: active HTML attribute")
        if tag == "script":
            require(not attrs, f"{loc}: external or modified script tag")
            self.scripts.append("")
        if tag in {"script", "style"}:
            self.raw = tag
        if tag == "link":
            require(attrs.get("rel") in {"icon", "canonical", "stylesheet", "preconnect"},
                    f"{loc}: unsupported resource link")
        if tag == "img":
            require(attrs.get("src"), f"{loc}: missing image source")
        if tag == "nav" and "tabs" in (attrs.get("class") or "").split():
            self.tabs = True
        if "id" in attrs:
            key = attrs["id"]
            require(key and key not in self.ids, f"{loc}: empty or duplicate id")
            self.ids[key] = (tag, attrs)
        for key, value in pairs:
            if key in {"href", "src", "poster", "background", "xlink:href"}:
                self.refs.append((loc, value or "", tag))
            elif key == "srcset":
                for candidate in (value or "").split(","):
                    self.refs.append((loc, candidate.strip().partition(" ")[0], tag))
            elif key in {"aria-labelledby", "aria-describedby", "aria-controls"}:
                self.refs.extend((loc, "#" + item, tag) for item in (value or "").split())
            elif key == "style":
                self.styles.append(value or "")

    def handle_data(self, data):
        if self.raw == "script":
            self.scripts[-1] += data
        elif self.raw == "style":
            self.styles.append(data)

    def handle_endtag(self, tag):
        if self.raw == tag:
            self.raw = None

    def check(self):
        require(self.raw is None, "Unclosed script or style element")
        require(len(self.scripts) == 1 and hashlib.sha256(self.scripts[0].encode()).hexdigest() == NAV_SCRIPT,
                "Expected exactly the reviewed navigation script")
        require(self.tabs and "main-content" in self.ids, "Missing navigation or main content")
        for key in SECTIONS:
            for name, tag, cls in [(key, "section", "tab-content"), ("tab-" + key, "a", "tab-button")]:
                actual, attrs = self.ids.get(name, (None, {}))
                require(actual == tag and cls in (attrs.get("class") or "").split(),
                        f"Missing or broken section/tab: {name}")
                if tag == "a":
                    require(attrs.get("href") == "#" + key, f"Incorrect tab link: {name}")


def check_url(loc, value, tag, files, ids, base=""):
    url = urlsplit(value.strip())
    require(value.strip() and "\\" not in value and not url.username and not url.password,
            f"{loc}: invalid URL or embedded credentials")
    if tag == "a" and url.scheme in {"mailto", "tel"}:
        return
    if url.netloc or url.scheme:
        require(url.scheme == "https" and url.hostname, f"{loc}: expected HTTPS or local URL")
        if url.hostname not in {"haotianzhang.com", "www.haotianzhang.com"}:
            require(tag == "a" or (tag == "link" and url.hostname in
                    {"fonts.googleapis.com", "fonts.gstatic.com"}), f"{loc}: unexpected remote asset")
            return
        base = ""
    path = unquote(url.path, errors="strict")
    name = posixpath.normpath(posixpath.join(base, path or "index.html")).lstrip("/")
    if name in {"", "."}:
        name = "index.html"
    require(name in files and name != "_headers", f"{loc}: missing local file {name}")
    if name == "index.html" and url.fragment:
        require(unquote(url.fragment) in ids, f"{loc}: missing fragment target")


def check_css(name, text, files, ids):
    css = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    require(not re.search(r"@import\b|expression\s*\(|javascript\s*:", css, re.I),
            f"{name}: unsupported CSS import or active content")
    for match in re.finditer(r"""url\(\s*(['"]?)(.*?)\1\s*\)""", css, re.I | re.S):
        check_url(name, match[2], "css", files, ids, posixpath.dirname(name))


def validate(root):
    files = inventory(root)
    page = Page()
    styles = []
    for name in sorted(files):
        data = (root / name).read_bytes()
        ext = Path(name).suffix.lower()
        require(data and not SECRET.search(data), f"{name}: empty file or possible credential")
        if ext in MAGIC:
            require(data.startswith(MAGIC[ext]) and
                    (ext != ".webp" or data[8:12] == b"WEBP") and
                    (ext != ".avif" or data[4:12] in (b"ftypavif", b"ftypavis")),
                    f"{name}: file signature mismatch")
            if ext == ".pdf":
                require(not re.search(rb"/(?:JavaScript|JS|Launch|EmbeddedFile)\b", data),
                        f"{name}: active PDF content or attachment")
            continue
        text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        require("\0" not in text and "<?" not in text and "<%" not in text,
                f"{name}: non-static content")
        if name == "index.html":
            page.feed(text)
            page.close()
            page.check()
        elif name == "_headers":
            lines = [line.strip().lower() for line in text.splitlines() if line.strip()]
            require(lines[0:1] == ["/*"] and "x-content-type-options: nosniff" in lines and
                    "x-frame-options: deny" in lines and
                    all(any(line.startswith(k + ": ") for line in lines)
                        for k in ("referrer-policy", "permissions-policy")),
                    "_headers: missing global security headers")
        else:
            styles.append((name, text))
    for loc, value, tag in page.refs:
        check_url(loc, value, tag, files, page.ids)
    for name, css in styles + [("index.html", body) for body in page.styles]:
        check_css(name, css, files, page.ids)
    return len(files)


if __name__ == "__main__":
    try:
        total = validate(Path(__file__).resolve().parents[1] / "public")
    except OSError as error:
        sys.exit(f"Validation failed: cannot read public tree ({error.strerror})")
    except ValueError as error:
        sys.exit(f"Validation failed: {error}")
    print(f"Validated {total} static files and {len(SECTIONS)} sections.")
