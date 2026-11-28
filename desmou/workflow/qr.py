"""A QR code of a pull request's link, for approving on a phone (USER D135, 17:43: GitHub Mobile or
the phone's browser opens it). Pure, no dependency, no I/O.

QR Code Model 2 (ISO/IEC 18004), byte mode, error correction level M, versions 1–10 (up to 213
bytes: any GitHub pull request address), the mask chosen by the standard's penalty rules. The
algorithm follows the public description of the standard (finder, timing and alignment patterns,
format and version information with their BCH codes, Reed–Solomon over GF(256) with 0x11D, the
block interleaving of level M, the zig-zag placement); the result was compared module by module
with an independent implementation (the ``qrcode`` package) for every version and mask, and the
tests keep fixed matrices from that comparison.
"""

# (EC codewords per block, [(blocks, data codewords per block), ...]) of level M, versions 1–10.
LEVEL_M = {1: (10, [(1, 16)]), 2: (16, [(1, 28)]), 3: (26, [(1, 44)]), 4: (18, [(2, 32)]), 5: (24, [(2, 43)]),
           6: (16, [(4, 27)]), 7: (18, [(4, 31)]), 8: (22, [(2, 38), (2, 39)]), 9: (22, [(3, 36), (2, 37)]),
           10: (26, [(4, 43), (1, 44)])}
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
REMAINDER = {1: 0, 2: 7, 3: 7, 4: 7, 5: 7, 6: 7, 7: 0, 8: 0, 9: 0, 10: 0}
EC_M = 0  # format bits of level M


def _gf_mul(x, y):
    z = 0
    for i in reversed(range(8)):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def _rs_divisor(degree):
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = _gf_mul(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = _gf_mul(root, 2)
    return result


def _rs_remainder(data, divisor):
    result = [0] * len(divisor)
    for b in data:
        factor = b ^ result.pop(0)
        result.append(0)
        for i, coef in enumerate(divisor):
            result[i] ^= _gf_mul(coef, factor)
    return result


def _capacity(version):
    ec, groups = LEVEL_M[version]
    return sum(n * d for n, d in groups)


def _codewords(data, version):
    """Data codewords (mode, count, bytes, terminator, padding) with EC, interleaved."""
    bits = [0, 1, 0, 0]
    count_bits = 8 if version <= 9 else 16
    bits += [(len(data) >> i) & 1 for i in reversed(range(count_bits))]
    for byte in data:
        bits += [(byte >> i) & 1 for i in reversed(range(8))]
    capacity = _capacity(version) * 8
    if len(bits) > capacity:
        raise ValueError('too long')
    bits += [0] * min(4, capacity - len(bits))
    bits += [0] * (-len(bits) % 8)
    words = [int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(words) < capacity // 8:
        words.append(pad)
        pad ^= 0xEC ^ 0x11
    ec, groups = LEVEL_M[version]
    divisor = _rs_divisor(ec)
    blocks, k = [], 0
    for n, d in groups:
        for _ in range(n):
            block = words[k:k + d]
            k += d
            blocks.append((block, _rs_remainder(block, divisor)))
    out = []
    for i in range(max(len(b) for b, _ in blocks)):
        out += [b[i] for b, _ in blocks if i < len(b)]
    for i in range(ec):
        out += [e[i] for _, e in blocks]
    return out


class _Grid:
    def __init__(self, version):
        self.version, self.size = version, 17 + 4 * version
        self.m = [[False] * self.size for _ in range(self.size)]
        self.fn = [[False] * self.size for _ in range(self.size)]

    def set(self, x, y, dark):
        self.m[y][x] = dark
        self.fn[y][x] = True

    def functions(self):
        s = self.size
        for i in range(s):
            self.set(6, i, i % 2 == 0)
            self.set(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (s - 4, 3), (3, s - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < s and 0 <= y < s:
                        self.set(x, y, max(abs(dx), abs(dy)) not in (2, 4))
        pos = ALIGN[self.version]
        last = len(pos) - 1
        for i, a in enumerate(pos):
            for j, b in enumerate(pos):
                if (i, j) in ((0, 0), (0, last), (last, 0)):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self.set(a + dx, b + dy, max(abs(dx), abs(dy)) != 1)
        self.format(0)
        if self.version >= 7:
            rem = self.version
            for _ in range(12):
                rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
            bits = self.version << 12 | rem
            for i in range(18):
                bit = (bits >> i) & 1 == 1
                a, b = s - 11 + i % 3, i // 3
                self.set(a, b, bit)
                self.set(b, a, bit)

    def format(self, mask):
        data = EC_M << 3 | mask
        rem = data
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        bits = (data << 10 | rem) ^ 0x5412
        bit = lambda i: (bits >> i) & 1 == 1
        s = self.size
        for i in range(6):
            self.set(8, i, bit(i))
        self.set(8, 7, bit(6))
        self.set(8, 8, bit(7))
        self.set(7, 8, bit(8))
        for i in range(9, 15):
            self.set(14 - i, 8, bit(i))
        for i in range(8):
            self.set(s - 1 - i, 8, bit(i))
        for i in range(8, 15):
            self.set(8, s - 15 + i, bit(i))
        self.set(8, s - 8, True)

    def place(self, words):
        s, i, total = self.size, 0, len(words) * 8
        for right in range(s - 1, 0, -2):
            if right <= 6:
                right -= 1
            for vert in range(s):
                for j in range(2):
                    x = right - j
                    upward = (right + 1) & 2 == 0
                    y = s - 1 - vert if upward else vert
                    if not self.fn[y][x] and i < total:
                        self.m[y][x] = (words[i >> 3] >> (7 - (i & 7))) & 1 == 1
                        i += 1

    def masked(self, mask):
        rule = (lambda i, j: (i + j) % 2 == 0, lambda i, j: i % 2 == 0, lambda i, j: j % 3 == 0, lambda i, j: (i + j) % 3 == 0,
                lambda i, j: (i // 2 + j // 3) % 2 == 0, lambda i, j: (i * j) % 2 + (i * j) % 3 == 0,
                lambda i, j: ((i * j) % 2 + (i * j) % 3) % 2 == 0, lambda i, j: ((i + j) % 2 + (i * j) % 3) % 2 == 0)[mask]
        g = _Grid(self.version)
        g.m = [[self.m[y][x] ^ (not self.fn[y][x] and rule(y, x)) for x in range(self.size)] for y in range(self.size)]
        g.fn = self.fn
        g.format(mask)
        return g.m


def penalty(m):
    """The standard's penalty: runs of five or more, 2×2 blocks, finder-like patterns, balance."""
    s = len(m)
    score = 0
    lines = [row for row in m] + [[m[y][x] for y in range(s)] for x in range(s)]
    finder_a = [True, False, True, True, True, False, True, False, False, False, False]
    finder_b = finder_a[::-1]
    for line in lines:
        run, last = 0, None
        for v in line:
            if v == last:
                run += 1
            else:
                if run >= 5:
                    score += 3 + run - 5
                run, last = 1, v
        if run >= 5:
            score += 3 + run - 5
        for i in range(s - 10):
            window = line[i:i + 11]
            if window == finder_a or window == finder_b:
                score += 40
    for y in range(s - 1):
        for x in range(s - 1):
            if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                score += 3
    dark = sum(sum(row) for row in m)
    score += 10 * int(abs(dark * 100 / (s * s) - 50) // 5)
    return score


def matrix(text, mask=None, version=None):
    """The modules (rows of booleans, True = dark) of `text` as UTF-8, without the quiet zone."""
    data = text.encode('utf-8') if isinstance(text, str) else bytes(text)
    versions = [version] if version else range(1, 11)
    for v in versions:
        if 4 + (8 if v <= 9 else 16) + 8 * len(data) <= _capacity(v) * 8:
            break
    else:
        raise ValueError('too long for a QR code of version 10')
    g = _Grid(v)
    g.functions()
    g.place(_codewords(data, v))
    if mask is not None:
        return g.masked(mask)
    options = [g.masked(k) for k in range(8)]
    return min(options, key=penalty)


def rows(text):
    """The matrix as strings of '1'/'0' (what the page draws on a canvas)."""
    return [''.join('1' if v else '0' for v in row) for row in matrix(text)]
