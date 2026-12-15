"""Read a local approved video as one seekable HTTP entity from immutable Git-sized parts.

The 1080p original stays outside the source tree. Runtime encodes in the repository
are split only to keep each Git upload small; browsers still see an ordinary MP4 or
WebM URL, with byte ranges, no blob: media origin, external network or file writes.
Only the two names below may use parts. A missing, extra or damaged-length part is
an unavailable asset, never a partial video returned with HTTP 200.
"""
from pathlib import Path

# Exact 720p MP4, 480p WebM runtime export lengths, not dimensions of the master.
PART_SIZES = {
    'sirtaki-final.mp4': (2_400_000, 2_400_000, 2_400_000, 2_400_000, 2_400_000, 711_982),
    'sirtaki-final.webm': (2_400_000, 2_400_000, 2_400_000, 500_226),
}


class MediaParts:
    """Immutable-on-read reader using a normal file or an explicit sequence of parts."""

    def __init__(self, path, *, part_sizes=None):
        path = Path(path)
        if path.is_file():
            self.files = (path,)
            self.sizes = (path.stat().st_size,)
        else:
            sizes = part_sizes if part_sizes is not None else PART_SIZES.get(path.name)
            if sizes is None or not sizes or any(type(n) is not int or n <= 0 for n in sizes):
                raise FileNotFoundError(path)
            parts = tuple(path.with_name(path.name + '.part%02d' % i) for i in range(1, len(sizes) + 1))
            if any(not p.is_file() or p.stat().st_size != length for p, length in zip(parts, sizes)):
                raise FileNotFoundError('missing or incomplete video part: ' + path.name)
            # Refuse stray extra parts rather than silently attaching a previous revision.
            if path.with_name(path.name + '.part%02d' % (len(sizes) + 1)).exists():
                raise FileNotFoundError('unexpected extra video part: ' + path.name)
            self.files = parts
            self.sizes = tuple(sizes)
        self.size = sum(self.sizes)

    def read(self, start=0, end=None):
        """Return inclusive range [start,end] (or whole). Never read unused parts."""
        if end is None:
            end = self.size - 1
        if not (type(start) is int and type(end) is int and 0 <= start <= end < self.size):
            raise ValueError('invalid media range')
        data = bytearray()
        base = 0
        for path, length in zip(self.files, self.sizes):
            stop = base + length - 1
            if start <= stop and end >= base:
                local = max(0, start - base)
                amount = min(stop, end) - max(start, base) + 1
                with path.open('rb') as f:
                    f.seek(local)
                    chunk = f.read(amount)
                if len(chunk) != amount:
                    raise FileNotFoundError('changed video part: ' + path.name)
                data.extend(chunk)
            base += length
            if base > end:
                break
        return bytes(data)