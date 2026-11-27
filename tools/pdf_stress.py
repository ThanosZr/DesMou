"""Repeatable synthetic raster stress, two concurrent disposable workers (Linux, Windows, macOS)."""
from concurrent.futures import ThreadPoolExecutor
import json
import platform
import statistics
import struct
import time
from desmou.api.pdf_preview import render
from desmou.api.pdf_process import RenderCancelled


def fixture(index):
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 240 180] /Contents 5 0 R >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 240 180] /Contents 6 0 R >>']
    for x in (index+10, index+30):
        stream = f'1 0 0 rg {x} 20 100 100 re f'.encode()
        objects.append(b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream')
    output = bytearray(b'%PDF-1.4\n'); offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(output)); output.extend(f'{number} 0 obj\n'.encode() + obj + b'\nendobj\n')
    xref = len(output)
    output.extend(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
    for offset in offsets:
        output.extend(f'{offset:010d} 00000 n \n'.encode())
    output.extend(f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    return bytes(output)


def stats(values):
    ordered = sorted(values)
    return {'samples': len(values), 'p50_ms': round(statistics.median(values), 2),
            'p95_ms': round(ordered[(95*len(values)+99)//100-1], 2), 'max_ms': round(ordered[-1], 2)}


def main():
    """100 renders of 32 documents on two workers, then ten cancellations.

    Linux uses the sandboxed native worker; Windows/macOS the production portable WASM
    worker with one session-only compiled module (as the server). Memory comes from the
    cross-platform process-tree sampler (tools.process_tree): peak tree RSS, peak
    concurrent workers and the largest single worker; `resource` peaks are added where
    the platform has them (not Windows).
    """
    import os
    import sys
    from functools import partial
    from tools.process_tree import PeakSampler
    renderer = render
    backend = 'native-sandboxed-worker'
    if sys.platform in ('win32', 'darwin'):
        from desmou.api.pdf_compile_cache import CompiledPDF
        renderer = partial(render, compiled_cache=CompiledPDF())
        backend = 'portable-wasm-worker'
        started = time.perf_counter()
        renderer(fixture(0), 1, 100)  # session compile, reported separately from the burst
        warmup_ms = round((time.perf_counter() - started) * 1000, 2)
    else:
        warmup_ms = None

    def one(i, submitted):
        page, zoom = 1+i%2, 100+25*(i%3)
        start = time.perf_counter()
        try:
            result = renderer(fixture(i%32), page, zoom)
        except OSError as error:  # recorded and reported; the run still fails at the end
            failed_at = time.perf_counter()
            try:  # transient or deterministic? one immediate retry of the same request
                renderer(fixture(i%32), page, zoom)
                retry = 'succeeded'
            except OSError:
                retry = 'failed'
            return {'index':i,'failed':str(error),'page':page,'zoom':zoom,'after_ms':round((failed_at-start)*1000,2),'retry':retry}
        assert result['page'] == page and result['pages'] == 2
        assert struct.unpack('>II', result['png'][16:24]) == (320*zoom//100, 240*zoom//100)
        done = time.perf_counter()
        return {'index':i,'queue_ms':round((start-submitted)*1000,2),'render_ms':round((done-start)*1000,2),'end_to_end_ms':round((done-submitted)*1000,2)}
    # Only the disposable workers: a child between fork and exec still looks like 'python'.
    with PeakSampler([os.getpid()], interval=.02, include={'pdf_worker'}) as peak:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(one, i, time.perf_counter()) for i in range(100)]
            outcomes = [future.result() for future in futures]
    failures = [v for v in outcomes if 'failed' in v]
    values = [v for v in outcomes if 'failed' not in v]
    cancelled = []
    for i in range(10):
        start = time.monotonic()
        try:
            renderer(fixture(i), 1, 100, cancelled=lambda: time.monotonic()-start >= .02)
        except RenderCancelled:
            cancelled.append((time.monotonic()-start)*1000)
        else:
            raise AssertionError('cancellation did not reach worker')
    from tools.process_tree import sample
    leftover = sample([os.getpid()], full=False, include={'pdf_worker'})['processes']
    assert leftover == 0, 'orphan PDF worker after cancellations'
    report = {'distinct_documents':32, 'workers':2, 'backend': backend, 'session_compile_warmup_ms': warmup_ms,
              'failed_renders': failures,
              'render':stats([v['render_ms'] for v in values]),'queue':stats([v['queue_ms'] for v in values]),'end_to_end':stats([v['end_to_end_ms'] for v in values]),'raw_render_samples':values,
              'cancel_from_submission':stats(cancelled),'raw_cancel_ms':[round(v,2) for v in cancelled],
              'worker_tree_peak': peak.peak, 'orphan_workers_after_cancel': leftover,
              'platform':platform.platform(),'python':platform.python_version()}
    import psutil
    peak_wset = getattr(psutil.Process().memory_info(), 'peak_wset', None)  # Windows only
    if peak_wset is not None:
        report['parent_peak_working_set_kib'] = peak_wset // 1024
    try:
        import resource
        report['parent_peak_rss_kib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        report['child_peak_rss_kib'] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        if sys.platform == 'darwin':  # macOS reports bytes
            report['parent_peak_rss_kib'] //= 1024
            report['child_peak_rss_kib'] //= 1024
    except ImportError:  # Windows
        pass
    print(json.dumps(report))
    if failures:
        raise SystemExit('%d of 100 renders failed (see failed_renders)' % len(failures))


if __name__ == '__main__':
    main()
