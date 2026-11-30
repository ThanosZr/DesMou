"""Experimental PDFium WASM host. No WASI, host filesystem, network or JS glue."""
import hashlib
import math
import struct
import time
import zlib

BLOB = '712b8222775d7df23cba15a3d27e4ff859e82ae9'
SIZE = 5298237
SHA256 = 'beeaf5bbff216d555fecec7cd486072838c4632a2272d31b52ef1fd05008fe7c'
MEMORY = 256 * 1024 * 1024
FUEL = 2_000_000_000
MAX_PDF = 32 * 1024 * 1024
MAX_PIXELS = 8_000_000
MAX_COMPILED = 64 * 1024 * 1024
DENIED = frozenset(('__syscall_' + name) for name in (
    'fcntl64 fstat64 ftruncate64 getdents64 ioctl lstat64 newfstatat openat rmdir stat64 unlinkat').split()) | {'_mmap_js', '_munmap_js'}
FD = frozenset('fd_close fd_read fd_seek fd_sync fd_write'.split())
INVOKE = frozenset('invoke_ii invoke_iii invoke_iiii invoke_iiiii invoke_viii invoke_viiii'.split())
PURE = frozenset('_abort_js _emscripten_throw_longjmp _gmtime_js _localtime_js _tzset_js emscripten_date_now emscripten_errn emscripten_resize_heap environ_get environ_sizes_get'.split())


def check_artifact(data):
    if len(data) != SIZE or hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() != BLOB:
        raise ValueError('PDFium artifact does not match pinned source')
    digest = hashlib.sha256(data).hexdigest()
    if digest != SHA256:
        raise ValueError('PDFium SHA-256 mismatch')
    return digest


def dimensions(width, height, zoom):
    if not math.isfinite(width) or not math.isfinite(height):
        raise ValueError('nonfinite dimensions')
    w, h = math.ceil(width * zoom / 75), math.ceil(height * zoom / 75)
    if not 1 <= w <= 8192 or not 1 <= h <= 8192 or w*h > MAX_PIXELS:
        raise ValueError('pixel limit')
    return w, h


def png_rgba(raw, width, height):
    if not 1 <= width <= 8192 or not 1 <= height <= 8192 or width*height > MAX_PIXELS or len(raw) != 4*width*height:
        raise ValueError('invalid bitmap')
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind+data))
    compressor = zlib.compressobj(3)
    stride = width*4
    pieces = [compressor.compress(b'\0' + raw[i:i+stride]) for i in range(0, len(raw), stride)]
    pieces.append(compressor.flush())
    output = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)) + chunk(b'IDAT', b''.join(pieces)) + chunk(b'IEND', b'')
    if len(output) > MAX_PDF:
        raise ValueError('PNG output limit')
    return output


def host_function(name):
    """Explicit host capability mapping. File descriptors and path calls have no host implementation."""
    if name in DENIED:
        return lambda caller, *args: -63  # Emscripten EPERM
    if name in FD:
        return lambda caller, *args: 8  # WASI EBADF, not a real descriptor
    if name in INVOKE:
        return lambda caller, index, *args: caller.get('__indirect_function_table').get(caller, index)(caller, *args)
    def write(caller, ptr, data):
        memory = caller.get('memory')
        if ptr < 0 or ptr + len(data) > memory.data_len(caller):
            raise ValueError('invalid guest pointer')
        memory.write(caller, data, ptr)
    def env_sizes(caller, count, size):
        write(caller, count, b'\0'*4); write(caller, size, b'\0'*4)
        return 0
    def resize(caller, requested):
        memory = caller.get('memory')
        if requested < 0 or requested > MEMORY:
            return 0
        pages = (requested + 65535)//65536 - memory.size(caller)
        if pages > 0:
            try: memory.grow(caller, pages)
            except Exception: return 0
        return 1
    def utc(caller, seconds, ptr):
        t = time.gmtime(seconds)
        write(caller, ptr, struct.pack('<10i', t.tm_sec, t.tm_min, t.tm_hour, t.tm_mday,
              t.tm_mon-1, t.tm_year-1900, (t.tm_wday+1)%7, t.tm_yday-1, 0, 0))
    def timezone(caller, offset, daylight, standard, summer):
        write(caller, offset, b'\0'*4); write(caller, daylight, b'\0'*4)
        write(caller, standard, b'UTC\0'); write(caller, summer, b'UTC\0')
    def abort(caller, *args):
        raise ValueError('guest aborted')
    callbacks = {'_abort_js': abort, '_emscripten_throw_longjmp': abort,
                 '_gmtime_js': utc, '_localtime_js': utc, '_tzset_js': timezone,
                 'emscripten_date_now': lambda caller: 0.0,
                 'emscripten_errn': lambda caller, *args: None,
                 'emscripten_resize_heap': resize, 'environ_get': lambda caller, *args: 0,
                 'environ_sizes_get': env_sizes}
    if name not in callbacks:
        raise ValueError('unrecognized WASM host import')
    return callbacks[name]


def engine_config(w):
    cfg = w.Config(); cfg.consume_fuel = True; cfg.cranelift_opt_level = 'none'
    return cfg


def compile_pinned(wasm):
    """Compile only verified bundled bytes; output is never accepted from disk or HTTP."""
    check_artifact(wasm)
    import wasmtime as w
    engine = w.Engine(engine_config(w))
    return bytes(w.Module(engine, wasm).serialize())


def instantiate(wasm, fuel=FUEL, profile=None, trusted_compiled=None):
    """Developer harness; production entrypoint must pin bytes before calling."""
    started = time.perf_counter()
    import wasmtime as w
    if profile is not None: profile['import_ms'] = (time.perf_counter()-started)*1000
    started = time.perf_counter()
    engine = w.Engine(engine_config(w))
    if trusted_compiled is None:
        module = w.Module(engine, wasm)
    else:
        # Serialization is native executable data. Only the trusted parent-owned
        # anonymous input stream from its own compiler child reaches this path.
        check_artifact(wasm)
        if not isinstance(trusted_compiled, bytes) or not 1 <= len(trusted_compiled) <= MAX_COMPILED:
            raise ValueError('invalid compiled artifact size')
        module = w.Module.deserialize(engine, trusted_compiled)
    if profile is not None: profile['engine_compile_ms'] = (time.perf_counter()-started)*1000
    started = time.perf_counter()
    store = w.Store(engine); store.set_limits(memory_size=MEMORY, table_elements=100000, instances=1, tables=1, memories=1); store.set_fuel(fuel)
    linker = w.Linker(engine)
    for item in module.imports:
        if item.module not in ('env', 'wasi_snapshot_preview1') or not isinstance(item.type, w.FuncType):
            raise ValueError('unexpected WASM import')
        linker.define_func(item.module, item.name, item.type, host_function(item.name), access_caller=True)
    exports = linker.instantiate(store, module).exports(store)
    if profile is not None: profile['link_instantiate_ms'] = (time.perf_counter()-started)*1000
    return store, exports


def render_candidate(wasm, data, page, zoom, profile=None, trusted_compiled=None):
    if type(page) is not int or not 1 <= page <= 100000 or type(zoom) is not int or not 10 <= zoom <= 1000 or not isinstance(data, bytes) or not 1 <= len(data) <= MAX_PDF:
        raise ValueError('invalid preview parameters')
    started = time.perf_counter()
    check_artifact(wasm)
    if profile is not None: profile['artifact_check_ms'] = (time.perf_counter()-started)*1000
    store, exports = instantiate(wasm, profile=profile, trusted_compiled=trusted_compiled)
    started = time.perf_counter()
    def call(name, *args): return exports[name](store, *args)
    memory = exports['memory']
    def allocate(data):
        ptr = call('malloc', len(data))
        if ptr <= 0 or ptr + len(data) > memory.data_len(store): raise ValueError('allocation failed')
        memory.write(store, data, ptr)
        return ptr
    call('emscripten_stack_init'); call('__wasm_call_ctors'); call('PDFium_Init')
    ptr = allocate(data)
    document = call('FPDF_LoadMemDocument', ptr, len(data), 0)
    if not document: raise ValueError('PDF rejected')
    count = call('FPDF_GetPageCount', document)
    if not 1 <= count <= 100000: raise ValueError('page count limit')
    actual = min(page, count); selected = call('FPDF_LoadPage', document, actual-1)
    if not selected: raise ValueError('page rejected')
    width, height = dimensions(call('FPDF_GetPageWidth', selected), call('FPDF_GetPageHeight', selected), zoom)
    size = width*height*4; pixels = call('malloc', size)
    if pixels <= 0 or pixels + size > memory.data_len(store): raise ValueError('bitmap allocation failed')
    bitmap = call('FPDFBitmap_CreateEx', width, height, 4, pixels, width*4)
    if not bitmap: raise ValueError('bitmap rejected')
    call('FPDFBitmap_FillRect', bitmap, 0, 0, width, height, -1)
    call('FPDF_RenderPageBitmap', bitmap, selected, 0, 0, width, height, 0, 16)
    raw = bytes(memory.read(store, pixels, pixels+size))
    call('FPDFBitmap_Destroy', bitmap); call('free', pixels); call('FPDF_ClosePage', selected)
    call('FPDF_CloseDocument', document); call('free', ptr); call('FPDF_DestroyLibrary')
    if profile is not None: profile['guest_render_ms'] = (time.perf_counter()-started)*1000
    started = time.perf_counter()
    png = png_rgba(raw, width, height)
    if profile is not None: profile['png_encode_ms'] = (time.perf_counter()-started)*1000
    return {'pages': count, 'page': actual, 'png': png}


# USER D231 (4): the text of a page with a box per character, or the text of a range of pages;
# the same output as pdf_worker.main_text (checked by pdf_preview.check_text).
MAX_CHARS = 100_000
MAX_RANGE = 25
MAX_RANGE_CHARS = 400_000


def text_char(code):
    return '\ufffd' if code == 0 or 0xD800 <= code <= 0xDFFF or code > 0xFFFF or code in (0xFFFE, 0xFFFF) else chr(code)


def text_candidate(wasm, data, first, last, boxes, profile=None, trusted_compiled=None):
    if (type(first) is not int or type(last) is not int or not 1 <= first <= last <= 100000 or last - first >= MAX_RANGE
            or (boxes and first != last) or not isinstance(data, bytes) or not 1 <= len(data) <= MAX_PDF):
        raise ValueError('invalid preview parameters')
    started = time.perf_counter()
    check_artifact(wasm)
    if profile is not None: profile['artifact_check_ms'] = (time.perf_counter()-started)*1000
    store, exports = instantiate(wasm, profile=profile, trusted_compiled=trusted_compiled)
    started = time.perf_counter()
    def call(name, *args): return exports[name](store, *args)
    memory = exports['memory']
    call('emscripten_stack_init'); call('__wasm_call_ctors'); call('PDFium_Init')
    ptr = call('malloc', len(data))
    if ptr <= 0 or ptr + len(data) > memory.data_len(store): raise ValueError('allocation failed')
    memory.write(store, data, ptr)
    document = call('FPDF_LoadMemDocument', ptr, len(data), 0)
    if not document: raise ValueError('PDF rejected')
    count = call('FPDF_GetPageCount', document)
    if not 1 <= count <= 100000: raise ValueError('page count limit')
    scratch = call('malloc', 64)
    if scratch <= 0 or scratch + 64 > memory.data_len(store): raise ValueError('allocation failed')

    def one(index, with_boxes):
        page = call('FPDF_LoadPage', document, index)
        if not page: raise ValueError('page rejected')
        textpage = call('FPDFText_LoadPage', page)
        if not textpage: raise ValueError('page rejected')
        n = call('FPDFText_CountChars', textpage)
        if not 0 <= n <= MAX_CHARS: raise ValueError('text limit')
        text = ''.join(text_char(call('FPDFText_GetUnicode', textpage, i) & 0xFFFFFFFF) for i in range(n))
        out = None
        if with_boxes:
            def device(x, y):
                call('FPDF_PageToDevice', page, 0, 0, 1_000_000, 1_000_000, 0, float(x), float(y), scratch + 32, scratch + 36)
                return struct.unpack('<ii', bytes(memory.read(store, scratch + 32, scratch + 40)))
            o, ex, ey = device(0, 0), device(1000, 0), device(0, 1000)
            out = []
            for i in range(n):
                if not call('FPDFText_GetCharBox', textpage, i, scratch, scratch + 8, scratch + 16, scratch + 24):
                    out += (0, 0, 0, 0)
                    continue
                left, right, bottom, top = struct.unpack('<dddd', bytes(memory.read(store, scratch, scratch + 32)))
                if not all(math.isfinite(v) for v in (left, right, bottom, top)): raise ValueError('nonfinite dimensions')
                xs, ys = [], []
                for x, y in ((left, bottom), (right, top)):
                    xs.append(o[0] + (ex[0] - o[0]) * x / 1000 + (ey[0] - o[0]) * y / 1000)
                    ys.append(o[1] + (ex[1] - o[1]) * x / 1000 + (ey[1] - o[1]) * y / 1000)
                out += [max(0, min(10000, round(v / 100))) for v in (min(xs), min(ys), max(xs), max(ys))]
        call('FPDFText_ClosePage', textpage); call('FPDF_ClosePage', page)
        return text, out
    if boxes:
        actual = min(first, count)
        text, out = one(actual - 1, True)
        result = {'pages': count, 'page': actual, 'text': text, 'boxes': out}
    else:
        texts, total = [], 0
        for index in range(first - 1, min(last, count)):
            text, _ = one(index, False)
            total += len(text)
            if total > MAX_RANGE_CHARS: break
            texts.append(text)
        result = {'pages': count, 'first': first, 'texts': texts}
    call('free', scratch); call('FPDF_CloseDocument', document); call('free', ptr); call('FPDF_DestroyLibrary')
    if profile is not None: profile['guest_render_ms'] = (time.perf_counter()-started)*1000
    if profile is not None: profile['png_encode_ms'] = 0.0
    return result
