"""Bounded ATX sections, ignoring headings inside balanced fenced code."""

from dataclasses import dataclass
import re

from common.storage import RecordError


def single(value):
    if (not value or value != value.strip()
            or len(value.splitlines()) != 1
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise RecordError("expected nonempty single-line metadata")
    return value


def body(value, minimum_level=1):
    value = value.replace("\r\n", "\n").strip("\n")
    if not value.strip() or "\r" in value:
        raise RecordError("expected nonempty Markdown content")
    document = Markdown((value + "\n").encode("utf-8"))
    if any(h.level < minimum_level for h in document.headings):
        raise RecordError("content introduces a peer or parent boundary")
    return value


def heading_line(level, title):
    line = "#" * level + " " + single(title) + "\n"
    parsed = Markdown(line.encode("utf-8"))
    if len(parsed.headings) != 1 or parsed.headings[0].level != level or parsed.headings[0].title != title:
        raise RecordError("title changes its ATX heading boundary")
    return line


@dataclass
class Heading:
    level: int
    title: str
    start: int
    body_start: int
    stop: int = 0
    end: int = 0


class Markdown:
    def __init__(self, data):
        self.data = data
        if not data.endswith(b"\n"):
            raise RecordError("unterminated Markdown; possible partial write", "invalid_structure")
        self.newline = b"\r\n" if b"\r\n" in data else b"\n"
        remainder = data.replace(self.newline, b"")
        if b"\r" in remainder or (self.newline == b"\r\n" and b"\n" in remainder):
            raise RecordError("mixed or unsupported newlines", "invalid_structure")
        self.headings = []
        self.visible_lines = []
        offset, fence, previous = 0, None, ""
        for raw in data.splitlines(keepends=True):
            line = raw.decode("utf-8").rstrip("\r\n")
            if any(ord(c) < 32 and c != "\t" or ord(c) == 127 for c in line):
                raise RecordError("unsupported control character", "invalid_structure")
            marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
            if fence:
                if marker and marker[1][0] == fence[0] and len(marker[1]) >= fence[1] and not marker[2].strip():
                    fence = None
            elif marker:
                if marker[1][0] == "`" and "`" in marker[2]:
                    raise RecordError("invalid fenced code delimiter", "invalid_structure")
                fence = (marker[1][0], len(marker[1]))
            else:
                self.visible_lines.append((offset, line))
                if "<!--" in line or re.match(r"^ {0,3}(?:</?[A-Za-z][A-Za-z0-9-]*(?:\s|[/>]|$)|<!|<\?)", line):
                    raise RecordError("raw HTML can obscure record boundaries; use fenced code", "invalid_structure")
                if re.fullmatch(r" {0,3}=+\s*", line) or (
                        re.fullmatch(r" {0,3}-+\s*", line) and previous.strip()):
                    raise RecordError("use ATX headings, not setext boundaries", "invalid_structure")
                heading = re.match(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?)|[ \t]*)$", line)
                if heading:
                    title = re.sub(r"[ \t]+#+$", "", heading[2] or "").rstrip()
                    if not title:
                        raise RecordError("empty ATX heading is unsupported", "invalid_structure")
                    self.headings.append(Heading(len(heading[1]), title, offset, offset + len(raw)))
            previous = line
            offset += len(raw)
        if fence:
            raise RecordError("unclosed fenced code", "invalid_structure")
        for index, heading in enumerate(self.headings):
            heading.stop = next((h.start for h in self.headings[index + 1:] if h.level <= heading.level), len(data))
            lines = data[heading.start:heading.stop].splitlines(keepends=True)
            while lines and not lines[-1].strip():
                lines.pop()
            heading.end = heading.start + sum(map(len, lines))

    def section(self, title, level=None):
        matches = [h for h in self.headings if h.title == title and (level is None or h.level == level)]
        if len(matches) != 1:
            raise RecordError("missing or ambiguous section: " + title, "invalid_structure")
        return matches[0]

    def content(self, heading):
        return self.data[heading.body_start:heading.end].decode("utf-8")

    def record(self, heading):
        return self.data[heading.start:heading.end].decode("utf-8")


def metadata(value):
    """Read a leading metadata list, accepting formatter-wrapped values."""
    result = {}
    lines = value.replace("\r\n", "\n").splitlines(keepends=True)
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        if not re.match(r"^[-*+]\s+\*\*", line):
            break
        logical = line.strip()
        index += 1
        while index < len(lines) and lines[index].strip() and lines[index].startswith((" ", "\t")):
            logical += " " + lines[index].strip()
            index += 1
        match = re.fullmatch(r"[-*+]\s+\*\*([^*]+?)\*\*\s*:?[ \t]*(.*?)\s*", logical)
        if not match:
            raise RecordError("invalid metadata field boundary", "invalid_structure")
        key = single(match[1].rstrip(":").strip())
        if key in result:
            raise RecordError("duplicate metadata field: " + key, "invalid_structure")
        result[key] = single(match[2])
    return result, "".join(lines[index:])


def metadata_text(values):
    return "\n".join(f"- **{single(key)}:** {single(value)}" for key, value in values.items())
