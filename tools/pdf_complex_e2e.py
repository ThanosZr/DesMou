"""A3/A4 fidelity of representative PDFs through the production renderers.

Renders every page of tools.pdf_complex_fixture (typeset structures) or, with
--fixture scan, of tools.pdf_scan_fixture (exam-scan classes: large CCITT G4, JBIG2 MMR
and arithmetic, Type 1 from a PFB, CJK) through `desmou.api.pdf_preview.render`,
the production entry point (Linux: sandboxed native pypdfium2 worker; Windows/macOS:
supervised disposable WASM worker with the session-only compiled module, exactly as the
server uses it), and checks the pixel/ink expectations of each page. With --wasm PATH it
also renders in-process through the pinned WASM PDFium (`render_candidate`, any OS) and,
when the production path is native, reports the native-vs-WASM pixel difference.

Synthetic data only; no network (the WASM file is a local, digest-checked artifact).
"""
import argparse
import json
import platform
import sys
import time
from pathlib import Path

from tools import pdf_complex_fixture as fx
from tools import pdf_scan_fixture as sx

FEATURES = {
    'complex': ['TrueType FontFile2 simple + Type0 Identity-H with ToUnicode', 'CFF FontFile3/Type1C',
                'non-embedded Helvetica/Times-Roman/Courier', 'DCT JPEG YCbCr', 'Flate RGB + SMask',
                'CCITT G4', 'Indexed', '16-bit gray', 'DeviceCMYK', 'axial shading', 'constant alpha',
                'even-odd', 'clip + Bezier', 'dash', '/Rotate 90', 'Form XObject x3',
                'xref stream + object stream'],
    'scan': ['CCITT G4 2480x3508 (A4 300 dpi), block ink vs exact coverage',
             'JBIG2 generic MMR 1240x1754, every pixel', 'JBIG2 generic arithmetic template 0 480x640, every pixel',
             'Type 1 FontFile from PFB (eexec, built-in and Differences encodings)',
             'CID-keyed CFF FontFile3/CIDFontType0C Identity-H and Identity-V + ToUnicode (CJK)',
             'non-embedded CJK Adobe-Japan1 UniJIS-UCS2-H (fallback ink reported)'],
}


def production_backend():
    return 'portable-wasm-worker' if sys.platform in ('win32', 'darwin') else 'native-sandboxed-worker'


def check_all(render_page, fixture='complex'):
    """render_page(page) -> PNG bytes; returns per-page timings (and scan metrics) and pixels."""
    module = sx if fixture == 'scan' else fx
    results, pixels = [], {}
    for page in range(1, module.PAGES + 1):
        started = time.perf_counter()
        png = render_page(page)
        ms = (time.perf_counter() - started) * 1000
        if fixture == 'scan':
            raster = sx.Raster.from_png(png)
            width, height, pixel = raster.width, raster.height, raster
        else:
            width, height, pixel = png_reader(png)
        if (width, height) != module.size(page):
            raise AssertionError('page %d raster %dx%d, expected %r' % (page, width, height, module.size(page)))
        failures = module.check(page, pixel)
        if failures:
            raise AssertionError('page %d fidelity: %r' % (page, failures[:6]))
        result = {'page': page, 'raster': [width, height], 'ms': round(ms, 2)}
        if fixture == 'scan':
            result.update(sx.metrics(page, pixel))
        results.append(result)
        pixels[page] = (width, height, pixel)
    return results, pixels


def png_reader(png):
    """Our WASM encoder writes unfiltered RGBA; the native worker uses PIL (filtered)."""
    try:
        return fx.png_pixels(png)
    except AssertionError:
        import io
        from PIL import Image
        image = Image.open(io.BytesIO(png)).convert('RGBA')
        return image.width, image.height, lambda x, y: image.getpixel((x, y))


def difference(a, b):
    width, height, pa = a
    _, _, pb = b
    if isinstance(pa, sx.Raster) and isinstance(pb, sx.Raster):  # row access: large scan pages
        total = over = 0
        for y in range(height):
            ra, rb = pa.row(y), pb.row(y)
            for i in range(0, width * 4, 4):
                d = max(abs(ra[i] - rb[i]), abs(ra[i + 1] - rb[i + 1]), abs(ra[i + 2] - rb[i + 2]))
                total += d
                over += d > 32
        return {'mean_max_channel_diff': round(total / (width * height), 3), 'pixels_over_32': over, 'pixels': width * height}
    total, over = 0, 0
    for y in range(height):
        for x in range(width):
            d = max(abs(p - q) for p, q in zip(pa(x, y)[:3], pb(x, y)[:3]))
            total += d
            over += d > 32
    return {'mean_max_channel_diff': round(total / (width * height), 3), 'pixels_over_32': over, 'pixels': width * height}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--wasm', type=Path, help='pinned pdfium WASM file for the in-process comparison')
    parser.add_argument('--wasm-only', action='store_true', help='skip the production renderer (no native/WASM worker here)')
    parser.add_argument('--fixture', choices=sorted(FEATURES), default='complex')
    args = parser.parse_args(argv)
    module = sx if args.fixture == 'scan' else fx
    started = time.perf_counter()
    data = module.fixture()
    generate_ms = (time.perf_counter() - started) * 1000
    if args.fixture == 'scan':
        module.fixture.cache_clear()
        for build in (sx.ccitt_page, sx.jbig2_mmr_page, sx.jbig2_arith_page):
            build.cache_clear()
    assert data == module.fixture(), 'fixture generation must be deterministic'
    report = {'pdf_complex': 'running', 'fixture': args.fixture, 'platform': platform.platform(),
              'python': platform.python_version(), 'fixture_bytes': len(data), 'generate_ms': round(generate_ms, 1),
              'pages': module.PAGES, 'features': FEATURES[args.fixture]}
    production = None
    if not args.wasm_only:
        from desmou.api.pdf_preview import render
        kwargs = {}
        if sys.platform in ('win32', 'darwin'):
            from desmou.api.pdf_compile_cache import CompiledPDF
            kwargs['compiled_cache'] = CompiledPDF()  # one session compile, as the server does
        timings, production = check_all(lambda page: render(data, page, 100, **kwargs)['png'], args.fixture)
        report['production'] = {'backend': production_backend(), 'pages': timings, 'checks': 'passed'}
    if args.wasm:
        from desmou.api.pdf_wasm import check_artifact, compile_pinned, render_candidate
        wasm = args.wasm.read_bytes()
        digest = check_artifact(wasm)
        started = time.perf_counter()
        trusted = compile_pinned(wasm)
        compile_ms = (time.perf_counter() - started) * 1000
        timings, wasm_pixels = check_all(lambda page: render_candidate(wasm, data, page, 100, trusted_compiled=trusted)['png'],
                                         args.fixture)
        report['wasm_in_process'] = {'sha256': digest, 'session_compile_ms': round(compile_ms, 2), 'pages': timings, 'checks': 'passed'}
        if production is not None and production_backend().startswith('native'):
            report['native_vs_wasm'] = {page: difference(production[page], wasm_pixels[page]) for page in production}
    if 'production' not in report and 'wasm_in_process' not in report:
        parser.error('nothing to render: give --wasm or allow the production renderer')
    report['pdf_complex'] = 'passed'
    print(json.dumps(report))


if __name__ == '__main__':
    main()
