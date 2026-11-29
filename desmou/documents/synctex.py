"""SyncTeX for DesMou's LaTeX documents: a point of the compiled PDF to the source line, and a
source line to the places of the PDF it made (T007 slice 8, USER D135 (4), D144).

The compile adapter (``latex.py``) runs the engine with ``-synctex=1`` and keeps the engine's
``<main>.synctex.gz`` next to the last successful PDF, named by that PDF's SHA-256, so a mapping
always belongs to the PDF the person sees. This module reads that file (gzip, the documented
text format of SyncTeX version 1) within fixed bounds and answers two questions:

- ``edit(page, x, y)``: the project file and line that made the text nearest to the point
  (x, y in PDF points from the top-left corner of the page);
- ``view(path, line)``: the page and the boxes (PDF points, top-left origin) of the typeset lines
  made by that source line, or by the nearest line that made anything.

Only files inside the document's folder are named (class and package files of the TeX
distribution are left out). Written for DesMou from the format description in the SyncTeX
manual (``synctex.5``) and the files the engines write; no code of the SyncTeX parser is used.
"""
import gzip
import io
import os
from pathlib import Path, PurePosixPath

MAX_GZ = 32 * 1024 * 1024          # the compressed file
MAX_TEXT = 128 * 1024 * 1024       # the text after decompression
MAX_RECORDS = 4_000_000
MAX_LINE = 4096
SP_PER_BP = 65536 * 72.27 / 72      # TeX scaled points per PDF point (big point)
NEAR_LINES = 40                     # how far view() looks for a line that made something
MAX_BOXES = 60


class SyncError(ValueError):
    pass


def _inside(root, name):
    """The project-relative POSIX path of an Input: line, or None outside the project."""
    name = name.strip()
    if not name:
        return None
    path = Path(name)
    if not path.is_absolute():
        path = root / path
    try:
        rel = Path(os.path.realpath(path)).relative_to(Path(os.path.realpath(root)))
    except (ValueError, OSError):
        return None
    if not rel.parts or any(p.startswith('.') for p in rel.parts):
        return None
    return PurePosixPath(*rel.parts).as_posix()


class SyncIndex:
    """The records of one SyncTeX file: per page the boxes (h and v) and the points (glue, kern,
    math, current position), each with its input tag and line."""

    def __init__(self):
        self.inputs = {}        # tag -> project-relative path (or None for a file outside)
        self.unit = 1.0
        self.mag = 1.0
        self.offset = (0.0, 0.0)
        self.pages = {}         # page -> {'boxes': [...], 'points': [...]}
        self.lines = {}         # (tag, line) -> [(page, kind, index)]

    # ------------------------------------------------------------ geometry
    def bp(self, v):
        return v * self.unit * self.mag / SP_PER_BP

    def rect(self, box):
        """[x, y, w, h] in PDF points, top-left origin, of a box record."""
        _tag, _line, x, y, w, h, d, _kind, _parent = box
        ox, oy = self.offset
        return [round(self.bp(x) + ox, 2), round(self.bp(y - h) + oy, 2), round(self.bp(w), 2), round(self.bp(h + d), 2)]

    # ------------------------------------------------------------ queries
    def edit(self, page, x, y):
        """{path, line} of the source nearest to (x, y) on `page`, or None."""
        p = self.pages.get(page)
        if not p:
            return None
        ox, oy = self.offset
        sx, sy = (x - ox) * SP_PER_BP / (self.unit * self.mag), (y - oy) * SP_PER_BP / (self.unit * self.mag)
        known = lambda tag: self.inputs.get(tag) is not None
        best, best_area = None, None
        for k, b in enumerate(p['boxes']):
            tag, _line, bx, by, w, h, d, kind, _parent = b
            if kind != 'h' or not known(tag) or w <= 0:
                continue
            slack = 2 * SP_PER_BP
            if bx - slack <= sx <= bx + w + slack and by - h - slack <= sy <= by + d + slack:
                area = w * (h + d + 1)
                if best is None or area < best_area:
                    best, best_area = k, area
        points = [pt for pt in p['points'] if known(pt[0])]
        if best is not None:
            inside = [pt for pt in points if pt[4] == best]
            if inside:
                pt = min(inside, key=lambda q: abs(q[2] - sx))
                return {'path': self.inputs[pt[0]], 'line': pt[1]}
            b = p['boxes'][best]
            return {'path': self.inputs[b[0]], 'line': b[1]}
        # Not inside any line: the nearest point, then the nearest box.
        if points:
            pt = min(points, key=lambda q: (q[2] - sx) ** 2 + 4 * (q[3] - sy) ** 2)
            return {'path': self.inputs[pt[0]], 'line': pt[1]}
        boxes = [b for b in p['boxes'] if known(b[0])]
        if boxes:
            def dist(b):
                _t, _l, bx, by, w, h, d, _k, _p = b
                dx = max(bx - sx, 0, sx - bx - w)
                dy = max(by - h - sy, 0, sy - by - d)
                return dx * dx + dy * dy
            b = min(boxes, key=dist)
            return {'path': self.inputs[b[0]], 'line': b[1]}
        return None

    def view(self, path, line):
        """{page, line, boxes} for `line` of the project file `path`, or None. A line that made
        text (glue, kerns, math, positions) wins over one that made only boxes; then the nearest
        line after, then before. Boxes are the typeset lines (h boxes), without repeats and
        without boxes inside another one shown."""
        tags = [t for t, p in self.inputs.items() if p == path]
        if not tags:
            return None
        found = None
        for wanted in ('point', 'box'):
            for delta in [0] + [s for k in range(1, NEAR_LINES + 1) for s in (k, -k)]:
                hits = [h for t in tags for h in self.lines.get((t, line + delta), ())
                        if h[1] == wanted and (wanted == 'point' or self.pages[h[0]]['boxes'][h[2]][7] == 'h')]
                if hits:
                    found = (hits, line + delta)
                    break
            if found:
                break
        if not found:
            return None
        hits, at = found
        page = min(h[0] for h in hits)
        p = self.pages[page]
        keys = []
        for pg, kind, index in hits:
            if pg != page:
                continue
            k = index if kind == 'box' else p['points'][index][4]
            if k >= 0 and k not in keys:
                keys.append(k)
        rects = []
        for k in keys:
            r = self.rect(p['boxes'][k])
            if r[2] > 0 and r[3] > 0 and r not in rects:
                rects.append(r)
        inside = lambda a, b: a is not b and b[0] <= a[0] and b[1] <= a[1] and a[0] + a[2] <= b[0] + b[2] + 0.01 and a[1] + a[3] <= b[1] + b[3] + 0.01
        rects = [r for r in rects if not any(inside(r, o) for o in rects)]
        if not rects and kind == 'point':
            # The first point on `page` (D153): hits come tag by tag, and a file \input twice has
            # two tags, so hits[0] may belong to another page (an IndexError or a wrong point).
            pt = p['points'][next(h[2] for h in hits if h[0] == page)]
            rects.append([round(self.bp(pt[2]) + self.offset[0], 2), round(self.bp(pt[3]) + self.offset[1] - 10, 2), 4.0, 12.0])
        return {'page': page, 'line': at, 'boxes': rects[:MAX_BOXES]}


def _numbers(text):
    """'tag,line:x,y:W,H,D' → list of ints (missing parts absent)."""
    out = []
    for group in text.split(':'):
        for v in group.split(','):
            v = v.strip()
            if v:
                out.append(int(v))
    return out


def parse(stream, root):
    """A SyncIndex from the text lines of a SyncTeX file of the project folder `root`."""
    idx = SyncIndex()
    root = Path(root)
    page, stack, records = None, [], 0
    content = False
    for raw in stream:
        records += 1
        if records > MAX_RECORDS:
            raise SyncError('too many records')
        if len(raw) > MAX_LINE:
            raise SyncError('line too long')
        line = raw.rstrip('\r\n')
        if not line:
            continue
        if line.startswith('Input:'):
            tag, _, name = line[6:].partition(':')
            if tag.isdigit():
                idx.inputs[int(tag)] = _inside(root, name)
            continue
        if not content:
            key, _, value = line.partition(':')
            if key == 'Unit' and value.strip().isdigit():
                idx.unit = float(value) or 1.0
            elif key == 'Magnification' and value.strip().isdigit():
                idx.mag = (float(value) or 1000.0) / 1000.0
            elif key in ('X Offset', 'Y Offset'):
                try:
                    v = int(value) / SP_PER_BP
                except ValueError:
                    v = 0.0
                idx.offset = (v, idx.offset[1]) if key == 'X Offset' else (idx.offset[0], v)
            elif key == 'Content':
                content = True
            elif key == 'SyncTeX Version' and value.strip() not in ('1',):
                raise SyncError('unsupported SyncTeX version')
            continue
        c = line[0]
        if c == '{':
            page = int(line[1:]) if line[1:].isdigit() else None
            if page is not None:
                idx.pages.setdefault(page, {'boxes': [], 'points': []})
            stack = []
            continue
        if c == '}':
            page, stack = None, []
            continue
        if c in ')]':
            if stack:
                stack.pop()
            continue
        if c in '!' or page is None or line.startswith(('Postamble', 'Post scriptum', 'Count')):
            if line.startswith('Postamble'):
                break
            continue
        p = idx.pages[page]
        try:
            n = _numbers(line[1:])
        except ValueError:
            continue
        parent = stack[-1] if stack else -1
        if c in '([hv' and len(n) >= 7:
            tag, ln, x, y, w, h, d = n[:7]
            kind = 'h' if c in '(h' else 'v'
            p['boxes'].append((tag, ln, x, y, w, h, d, kind, parent))
            k = len(p['boxes']) - 1
            idx.lines.setdefault((tag, ln), []).append((page, 'box', k))
            if c in '([':
                stack.append(k)
        elif c in 'xkg$' and len(n) >= 4:
            tag, ln, x, y = n[:4]
            # the innermost h box around the point (a point directly in a v box has none)
            hbox = next((s for s in reversed(stack) if p['boxes'][s][7] == 'h'), -1)
            p['points'].append((tag, ln, x, y, hbox))
            idx.lines.setdefault((tag, ln), []).append((page, 'point', len(p['points']) - 1))
    return idx


def load(path, root):
    """Parse the gzip SyncTeX file `path` of the project folder `root` within the bounds."""
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError('no SyncTeX file')
    if path.stat().st_size > MAX_GZ:
        raise SyncError('SyncTeX file too large')
    with open(path, 'rb') as raw:
        with gzip.GzipFile(fileobj=raw) as gz:
            limited = _Limited(gz, MAX_TEXT)
            text = io.TextIOWrapper(limited, encoding='utf-8', errors='replace', newline='')
            return parse(text, root)


class _Limited(io.RawIOBase):
    """A reader that refuses to give more than `limit` bytes (a gzip bomb)."""

    def __init__(self, inner, limit):
        self.inner, self.left = inner, limit

    def readable(self):
        return True

    def readinto(self, buffer):
        data = self.inner.read(min(len(buffer), 1 << 16))
        if len(data) > self.left:
            raise SyncError('SyncTeX text too large')
        self.left -= len(data)
        buffer[:len(data)] = data
        return len(data)
