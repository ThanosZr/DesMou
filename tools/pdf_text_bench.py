"""Cost of a page's text with its character boxes (USER D231 (4); OPT-052): a synthetic dense page
(about 3 000 characters) and a synthetic 100-page PDF read 25 pages at a time, through the same
sandboxed worker as the raster (`--portable`: the WASM worker, as on Windows/macOS, with the
compiled module cached as the server does). Prints p50/max in milliseconds; offline.

    python -m tools.pdf_text_bench [--portable] [--runs 5]
"""
import argparse
import json
from pathlib import Path
import statistics
import sys
import time

from tools.pdftools_e2e import text_pdf


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--portable', action='store_true')
    parser.add_argument('--runs', type=int, default=5)
    args = parser.parse_args(argv)
    from desmou.api.pdf_preview import extract_text, render
    compiled = None
    if args.portable:
        from desmou.api.pdf_compile_cache import CompiledPDF
        compiled = CompiledPDF()
    line = 'Kirchhoff current law: the sum of currents into a node is zero (I1 + I2 = I3)'
    dense = text_pdf([[(40, 780 - 18 * i, 9, line) for i in range(40)]])
    book = text_pdf([[(60, 700, 14, 'Page %d: Thevenin, Norton and Kirchhoff' % n)] for n in range(1, 101)])
    portable = True if args.portable else None

    def timed(call):
        samples = []
        for _ in range(args.runs):
            start = time.perf_counter()
            value = call()
            samples.append((time.perf_counter() - start) * 1000)
        return value, {'p50_ms': round(statistics.median(samples), 1), 'max_ms': round(max(samples), 1)}
    extract_text(dense, 1, compiled_cache=compiled, portable=portable)  # warm: the compiled module, the OS cache
    page, page_ms = timed(lambda: extract_text(dense, 1, compiled_cache=compiled, portable=portable))
    _, raster_ms = timed(lambda: render(dense, 1, 100, compiled_cache=compiled, portable=portable))
    texts, range_ms = timed(lambda: extract_text(book, 26, 50, compiled_cache=compiled, portable=portable))
    print(json.dumps({'worker': 'wasm' if args.portable else sys.platform, 'runs': args.runs,
                      'page_chars': len(page['text']), 'page_json_bytes': len(json.dumps(page)), 'page_text_and_boxes': page_ms,
                      'same_page_raster_100pct': raster_ms, 'range_pages': len(texts['texts']), 'range_25_pages_texts': range_ms}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
