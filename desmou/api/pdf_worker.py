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


def main():
    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024 * 1024,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024 * 1024 + 8,) * 2)
    import pypdfium2 as pdf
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


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit(1)
