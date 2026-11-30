"""Private static raster subprocess; no PDF forms, scripts, links or attachments."""
from contextlib import closing
import ctypes
import errno
import io
import os
import math
import resource
import struct
import sys


def sandbox():
    # Default-deny Linux syscall filter. No file opens, sockets, exec or fork.
    lib = ctypes.CDLL('libseccomp.so.2')
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not ctx:
        raise OSError('sandbox unavailable')
    try:
        for name in ('read write readv writev close fstat lseek mmap munmap mprotect mremap brk '
                     'madvise futex clock_gettime gettimeofday getrandom getpid gettid getrusage '
                     'rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack sched_yield restart_syscall '
                     'exit exit_group').split():
            nr = lib.seccomp_syscall_resolve_name(name.encode())
            if nr >= 0 and lib.seccomp_rule_add(ctx, 0x7fff0000, nr, 0) != 0:
                raise OSError('sandbox rule failed')
        os.closerange(3, 65536)
        if lib.seccomp_load(ctx) != 0:
            raise OSError('sandbox activation failed')
    finally:
        lib.seccomp_release(ctx)


def use_path():
    # USER D230: `python -I` ignores the user's site-packages; the host names the folders of the
    # renderer's packages (DesMou's own pdf-runtime folder or a user install) in DESMOU_PDF_PATH.
    for entry in reversed([p for p in os.environ.get('DESMOU_PDF_PATH', '').split(os.pathsep) if p and os.path.isabs(p)]):
        if entry not in sys.path:
            sys.path.insert(1, entry)


def main():
    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024 * 1024,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024 * 1024 + 8,) * 2)
    use_path()
    import pypdfium2 as pdf
    if sys.argv[1:2] in (['text'], ['texts']):
        return main_text(pdf)
    from PIL import Image, PngImagePlugin
    Image.init()
    page, zoom = map(int, sys.argv[1:])
    data = sys.stdin.buffer.read(32 * 1024 * 1024 + 1)
    if len(data) > 32 * 1024 * 1024:
        raise ValueError('input limit')
    sandbox()
    with pdf.PdfDocument(data) as document:
        count = len(document)
        if not 1 <= count <= 100000:
            raise ValueError('page count limit')
        actual = min(page, count)
        with closing(document[actual - 1]) as selected:
            width, height = selected.get_size()
            scale = zoom / 75
            w, h = math.ceil(width * scale), math.ceil(height * scale)
            if not 1 <= w <= 8192 or not 1 <= h <= 8192 or w * h > 8_000_000:
                raise ValueError('pixel limit')
            with closing(selected.render(scale=scale, may_draw_forms=False)) as bitmap:
                with io.BytesIO() as output:
                    bitmap.to_pil().save(output, format='PNG')
                    data = output.getvalue()
    if len(data) > 32 * 1024 * 1024:
        raise ValueError('output limit')
    sys.stdout.buffer.write(struct.pack('>II', count, actual) + data)


# USER D231 (4): the text of a page with a box per character (find, select and copy), or the
# text of a range of pages (find). The same output as pdf_wasm.text_candidate; pdf_preview checks it.
MAX_CHARS = 100_000
MAX_RANGE = 25
MAX_RANGE_CHARS = 400_000


def char(code):
    return '\ufffd' if code == 0 or 0xD800 <= code <= 0xDFFF or code > 0xFFFF or code in (0xFFFE, 0xFFFF) else chr(code)


def page_text(raw, document, index, boxes):
    import ctypes
    page = raw.FPDF_LoadPage(document, index)
    if not page:
        raise ValueError('page rejected')
    try:
        textpage = raw.FPDFText_LoadPage(page)
        if not textpage:
            raise ValueError('page rejected')
        try:
            count = raw.FPDFText_CountChars(textpage)
            if not 0 <= count <= MAX_CHARS:
                raise ValueError('text limit')
            text = ''.join(char(raw.FPDFText_GetUnicode(textpage, i)) for i in range(count))
            if not boxes:
                return text, None
            # Page space to a 1 000 000-square device box, then to 1/10000 of the shown page
            # (FPDF_PageToDevice applies the page's /Rotate like the raster does): affine, so
            # three points give the map.
            def device(x, y):
                dx, dy = ctypes.c_int(), ctypes.c_int()
                raw.FPDF_PageToDevice(page, 0, 0, 1_000_000, 1_000_000, 0, x, y, ctypes.byref(dx), ctypes.byref(dy))
                return dx.value, dy.value
            o, ex, ey = device(0.0, 0.0), device(1000.0, 0.0), device(0.0, 1000.0)
            out = []
            left, right, bottom, top = (ctypes.c_double() for _ in range(4))
            for i in range(count):
                if not raw.FPDFText_GetCharBox(textpage, i, ctypes.byref(left), ctypes.byref(right), ctypes.byref(bottom), ctypes.byref(top)):
                    out += (0, 0, 0, 0)
                    continue
                xs, ys = [], []
                for x, y in ((left.value, bottom.value), (right.value, top.value)):
                    xs.append(o[0] + (ex[0] - o[0]) * x / 1000 + (ey[0] - o[0]) * y / 1000)
                    ys.append(o[1] + (ex[1] - o[1]) * x / 1000 + (ey[1] - o[1]) * y / 1000)
                out += [max(0, min(10000, round(v / 100))) for v in (min(xs), min(ys), max(xs), max(ys))]
            return text, out
        finally:
            raw.FPDFText_ClosePage(textpage)
    finally:
        raw.FPDF_ClosePage(page)


def main_text(pdf):
    import json
    import pypdfium2.raw as raw
    mode, numbers = sys.argv[1], list(map(int, sys.argv[2:]))
    first, last = (numbers[0], numbers[0]) if mode == 'text' and len(numbers) == 1 else numbers if mode == 'texts' and len(numbers) == 2 else (0, -1)
    if not 1 <= first <= last <= 100000 or last - first >= MAX_RANGE:
        raise ValueError('invalid text arguments')
    data = sys.stdin.buffer.read(32 * 1024 * 1024 + 1)
    if len(data) > 32 * 1024 * 1024:
        raise ValueError('input limit')
    sandbox()
    with pdf.PdfDocument(data) as document:
        count = len(document)
        if not 1 <= count <= 100000:
            raise ValueError('page count limit')
        if mode == 'text':
            actual = min(first, count)
            text, boxes = page_text(raw, document.raw, actual - 1, True)
            out = {'pages': count, 'page': actual, 'text': text, 'boxes': boxes}
        else:
            texts, total = [], 0
            for index in range(first - 1, min(last, count)):
                text, _ = page_text(raw, document.raw, index, False)
                total += len(text)
                if total > MAX_RANGE_CHARS:
                    break
                texts.append(text)
            out = {'pages': count, 'first': first, 'texts': texts}
    sys.stdout.buffer.write(json.dumps(out, ensure_ascii=True, separators=(',', ':')).encode('ascii'))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit(1)
