"""Strict, dependency-free section operations for Agentic Execution records."""
import datetime as dt
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile

KINDS = {"human": ("HD", "## Decisions"), "agentic": ("AD", "## Decisions"),
         "risk": ("RT", "## Risks")}
TITLES = {"human": "# Human Decisions", "agentic": "# Agentic Decisions",
          "risk": "# Risk Tripwires"}
FULL = "%Y-%m-%d %H:%M:%SZ"
TIMES = ((r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}Z", FULL),
         (r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}Z", "%Y-%m-%d %H:%MZ"),
         (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d"),
         (r"\d{4}-\d{2}", "%Y-%m"), (r"\d{4}", "%Y"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def single(value):
    if not value or value != value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value) or len(value.splitlines()) != 1:
        raise ValueError("expected nonempty single-line text without control characters")
    return value


def timing(kind, timestamp, reason):
    if kind not in ("now", "captured", "observed", "historical"):
        raise ValueError("invalid time kind")
    if reason is not None:
        single(reason)
    if kind == "now" and timestamp is not None:
        raise ValueError("now must not receive a timestamp")
    if kind in ("captured", "historical") and timestamp is None:
        raise ValueError("explicit timestamp required")
    if timestamp is None:
        timestamp = dt.datetime.now(dt.timezone.utc).strftime(FULL)
    full = False
    if timestamp != "unknown":
        for pattern, fmt in TIMES:
            if re.fullmatch(pattern, timestamp, flags=re.ASCII):
                dt.datetime.strptime(timestamp, fmt)
                full = fmt == FULL
                break
        else:
            raise ValueError("invalid UTC time")
    if not full and (kind != "historical" or not reason):
        raise ValueError("partial/unknown requires historical mode and reason")
    return timestamp + (" (observed)" if kind == "observed" else "") + ("; timing note: " + reason if reason else "")


def plain(line):
    # The canonical subset excludes containers which can disguise headings.
    indent = line[:len(line) - len(line.lstrip(" \t"))]
    if (re.match(r"^\s*(?:(?:[-*+]|[0-9]+[.)])\s+)*(?:#{1,6}(?:\s|$)|`{3,}|~{3,}|<|>)", line)
            or re.fullmatch(r"\s*(?:=+|-+)\s*", line) or "<!--" in line
            or len(indent.expandtabs(4)) >= 4):
        raise ValueError("unsupported Markdown structure; reconcile manually")
    if any((ord(c) < 32 and c != "\t") or ord(c) == 127 for c in line):
        raise ValueError("unsupported control character")


def body_text(value):
    value = value.replace("\r\n", "\n").strip("\n")
    if not value.strip() or "\r" in value:
        raise ValueError("empty or invalid body")
    for line in value.split("\n"):
        plain(line)
    return value


def parse(data, kind):
    prefix, marker = KINDS[kind]
    if not data.endswith(b"\n"):
        raise ValueError("missing line terminator; possible partial write")
    nl = b"\r\n" if b"\r\n" in data else b"\n"
    if b"\r" in data.replace(nl, b"") or (nl == b"\r\n" and b"\n" in data.replace(nl, b"")):
        raise ValueError("mixed or unsupported line endings")
    raw = data.split(nl)[:-1]
    lines = [line.decode("utf-8") for line in raw]
    if not lines or lines[0] != TITLES[kind] or lines.count(marker) != 1:
        raise ValueError("expected title and one canonical section marker")
    start = lines.index(marker)
    # A legacy record can start in a nested list or any table cell.
    # Reject ambiguous identities, but allow ordinary prose references.
    preamble_entry = re.compile(
        r"(?:^\s*(?:(?:[-*+]|[0-9]+[.)])\s+)*(?:\[[ xX]\]\s+)?|\|\s*)"
        r"[*_`]*(?:HD|AD|RT)[0-9]+(?![A-Za-z0-9])")
    for line in lines[1:start]:
        plain(line)
        if preamble_entry.search(line):
            raise ValueError("possible entry outside canonical section")
    offsets = [0]
    for line in raw:
        offsets.append(offsets[-1] + len(line) + len(nl))
    heading = re.compile(r"### (" + prefix + r"[0-9]{3,}) — (.+)")
    records = {}
    last = 0
    i = start + 1
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        m = heading.fullmatch(lines[i])
        if not m:
            raise ValueError("expected canonical record heading")
        identity, title = m.groups()
        single(title)
        n = int(identity[2:])
        if n <= last or (last and n != last + 1) or identity != f"{prefix}{n:03d}":
            raise ValueError("duplicate, nonmonotonic or invalid record identity")
        j = i + 1
        while j < len(lines) and not lines[j].startswith("### "):
            j += 1
        end = j
        while end > i + 1 and not lines[end - 1].strip():
            end -= 1
        body = body_text("\n".join(lines[i + 1:end]))
        if kind != "risk":
            first, _, rest = body.partition("\n")
            if not first.startswith("Time: ") or not rest.strip():
                raise ValueError("decision needs time and substantive body")
            if any(line.lstrip(" \t").startswith("Time: ") for line in rest.split("\n")):
                raise ValueError("duplicate decision Time field")
            value, sep, note = first[6:].partition("; timing note: ")
            observed = value.endswith(" (observed)")
            value = value.removesuffix(" (observed)")
            timing("observed" if observed else "historical", value, note if sep else None)
        records[identity] = (offsets[i], offsets[end], title)
        last, i = n, j
    return nl, records, f"{prefix}{last + 1:03d}"


def record(identity, title, body, nl):
    single(title)
    body = body_text(body)
    return (f"### {identity} — {title}\n\n{body}\n").encode("utf-8").replace(b"\n", nl)


def ordinary_file(info):
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and not (getattr(info, "st_file_attributes", 0)
                     & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)))


def load(path):
    info = path.lstat()
    if not ordinary_file(info):
        raise ValueError("expected regular, nonlinked file")
    data = path.read_bytes()
    check(path, info, data)
    return info, data


def check(path, info, data):
    current = path.lstat()
    if (not ordinary_file(current) or not os.path.samestat(info, current)
            or (current.st_mode, current.st_uid, current.st_gid) != (info.st_mode, info.st_uid, info.st_gid)
            or path.read_bytes() != data):
        raise ValueError("file changed; reconcile before retry")


def append(path, info, before, suffix):
    # Caller coordinates a single writer, including external editors.
    if not info.st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
        raise ValueError("read-only file; reconcile authorization and permissions")
    if info.st_mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX):
        raise ValueError("special file mode; use authorized manual append")
    flags = os.O_RDWR | os.O_APPEND | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags), "r+b", buffering=0) as f:
        opened = os.fstat(f.fileno())
        if not ordinary_file(opened) or not os.path.samestat(info, opened):
            raise ValueError("file replaced before append")
        check(path, info, before)
        if f.write(suffix) != len(suffix):
            raise OSError("partial append")
        os.fsync(f.fileno())
        check(path, info, before + suffix)


def replace(path, info, before, after):
    # A same-directory temporary file preserves atomic visibility on supported
    # filesystems. This does not provide a lock against independent writers.
    if hasattr(os, "geteuid") and info.st_uid != os.geteuid():
        raise ValueError("file owner differs; use authorized manual update")
    mode = stat.S_IMODE(info.st_mode)
    if not mode & stat.S_IWUSR:
        raise ValueError("read-only file; reconcile authorization and permissions")
    if mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX):
        raise ValueError("special file mode; use authorized manual update")
    if hasattr(os, "listxattr") and os.listxattr(path):
        raise ValueError("extended file metadata; use authorized manual update")
    # Replacement must not bypass the target's own write permissions.
    flags = os.O_RDWR | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags), "r+b") as f:
        opened = os.fstat(f.fileno())
        if not ordinary_file(opened) or not os.path.samestat(info, opened):
            raise ValueError("file replaced before update")
    fd, name = tempfile.mkstemp(prefix=".ae-", dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as f:
            replacement = os.fstat(f.fileno())
            if (replacement.st_uid, replacement.st_gid) != (info.st_uid, info.st_gid):
                raise ValueError("replacement ownership differs; use authorized manual update")
            if hasattr(os, "listxattr") and os.listxattr(tmp):
                raise ValueError("replacement has extended metadata; use authorized manual update")
            if f.write(after) != len(after):
                raise OSError("partial temporary write")
            f.flush()
            os.chmod(tmp, mode)
            os.fsync(f.fileno())
            replacement = os.fstat(f.fileno())
        if stat.S_IMODE(replacement.st_mode) != mode:
            raise ValueError("replacement mode differs; use authorized manual update")
        check(path, info, before)
        os.replace(tmp, path)
        check(path, replacement, after)
    finally:
        tmp.unlink(missing_ok=True)


def add(path, kind, title, body, time_kind=None, timestamp=None, reason=None):
    info, before = load(path)
    nl, _, identity = parse(before, kind)
    body = body_text(body)
    if kind != "risk":
        body = "Time: " + timing(time_kind, timestamp, reason) + "\n\n" + body
    suffix = (b"" if before.endswith(nl + nl) else nl) + record(identity, title, body, nl)
    parse(before + suffix, kind)
    append(path, info, before, suffix)
    return identity


def update(path, identity, title, body, expected):
    info, before = load(path)
    if digest(before) != expected:
        raise ValueError("stale risk document version; reread and reconcile")
    nl, records, _ = parse(before, "risk")
    if identity not in records:
        raise ValueError("unknown risk identity")
    start, end, _ = records[identity]
    after = before[:start] + record(identity, title, body, nl) + before[end:]
    parse(after, "risk")
    if after != before:
        replace(path, info, before, after)
    return digest(after)
