"""Developer-only probe with pinned public WASM and synthetic inputs, never a GUI fallback."""
import argparse
import json
from pathlib import Path
import platform
import struct
import time
from urllib.request import urlopen

from desmou.api.pdf_wasm import check_artifact, compile_pinned, instantiate, render_candidate, SIZE
from tools.pdf_stress import fixture
from tools.pdf_fidelity import fixture as fidelity_fixture, check_wasm_png

URL = 'https://raw.githubusercontent.com/hyzyla/pdfium/ff2083e4109840ce4157ec59ccdb1b253271d0bf/src/vendor/pdfium.wasm'


def test_boundary():
    import wasmtime as w
    def wasm(source): return w.wat2wasm(source)
    for imported in ('path_open', 'sock_open', 'proc_exit'):
        try: instantiate(wasm(f'(module (import "wasi_snapshot_preview1" "{imported}" (func)))'))
        except ValueError: pass
        else: raise AssertionError('unexpected capability')
    store, exports = instantiate(wasm('''(module
      (import "env" "__syscall_openat" (func $open (param i32 i32 i32 i32) (result i32)))
      (import "wasi_snapshot_preview1" "fd_read" (func $read (param i32 i32 i32 i32) (result i32)))
      (func (export "open") (result i32) i32.const 0 i32.const 0 i32.const 0 i32.const 0 call $open)
      (func (export "read") (result i32) i32.const 0 i32.const 0 i32.const 0 i32.const 0 call $read))'''))
    assert exports['open'](store) == -63 and exports['read'](store) == 8
    store, exports = instantiate(wasm('(module (memory 1) (func (export "grow") (result i32) i32.const 4096 memory.grow))'))
    assert exports['grow'](store) == -1
    store, exports = instantiate(wasm('(module (func (export "spin") (loop br 0)))'), fuel=1000)
    try: exports['spin'](store)
    except w.Trap: pass
    else: raise AssertionError('fuel did not trap')


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('asset', type=Path); parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    if args.fetch:
        with urlopen(URL, timeout=30) as response: data = response.read(SIZE+1)
        check_artifact(data); args.asset.write_bytes(data)
    wasm = args.asset.read_bytes(); digest = check_artifact(wasm)
    test_boundary()
    samples = []
    profiles = []
    images = []
    for page, zoom in ((1, 100), (2, 100), (99, 200)):
        profile = {}
        start = time.perf_counter(); result = render_candidate(wasm, fixture(0), page, zoom, profile=profile)
        profiles.append({k:round(v,2) for k,v in profile.items()})
        assert (result['pages'], result['page']) == (2, min(page, 2))
        assert struct.unpack('>II', result['png'][16:24]) == (320*zoom//100, 240*zoom//100)
        images.append(result['png']); samples.append(round((time.perf_counter()-start)*1000, 2))
    assert images[0] != images[1]
    started = time.perf_counter(); trusted = compile_pinned(wasm); compile_ms = (time.perf_counter()-started)*1000
    warm = []
    for i,(page,zoom) in enumerate(((1,100),(2,100),(99,200))):
        started = time.perf_counter(); result = render_candidate(wasm,fixture(0),page,zoom,trusted_compiled=trusted)
        assert result['png'] == images[i]
        warm.append(round((time.perf_counter()-started)*1000,2))
    fidelity = render_candidate(wasm, fidelity_fixture(), 1, 100, trusted_compiled=trusted)
    assert (fidelity['pages'], fidelity['page']) == (1,1)
    check_wasm_png(fidelity['png'])
    try: render_candidate(wasm, b'%PDF-1.4\ninvalid', 1, 100)
    except Exception: pass
    else: raise AssertionError('invalid PDF accepted')
    print(json.dumps({'platform': platform.platform(), 'wasm_sha256': digest, 'real_raster_ms': samples, 'phase_samples_ms': profiles, 'trusted_session_compile_ms':round(compile_ms,2), 'warm_fresh_store_ms':warm, 'compiled_bytes':len(trusted), 'identical_rasters':True, 'boundary_probes': 'passed', 'embedded_glyph_image_vector_pixels':'passed'}))


if __name__ == '__main__': main()
