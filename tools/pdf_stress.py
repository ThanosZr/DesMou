"""Repeatable synthetic raster stress, two concurrent disposable workers."""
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
    import resource
    def one(i, submitted):
        page, zoom = 1+i%2, 100+25*(i%3)
        start = time.perf_counter()
        result = render(fixture(i%32), page, zoom)
        assert result['page'] == page and result['pages'] == 2
        assert struct.unpack('>II', result['png'][16:24]) == (320*zoom//100, 240*zoom//100)
        done = time.perf_counter()
        return {'index':i,'queue_ms':round((start-submitted)*1000,2),'render_ms':round((done-start)*1000,2),'end_to_end_ms':round((done-submitted)*1000,2)}
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(one, i, time.perf_counter()) for i in range(100)]
        values = [future.result() for future in futures]
    cancelled = []
    for i in range(10):
        start = time.monotonic()
        try:
            render(fixture(i), 1, 100, cancelled=lambda: time.monotonic()-start >= .02)
        except RenderCancelled:
            cancelled.append((time.monotonic()-start)*1000)
        else:
            raise AssertionError('cancellation did not reach worker')
    print(json.dumps({'distinct_documents':32, 'workers':2, 'render':stats([v['render_ms'] for v in values]),'queue':stats([v['queue_ms'] for v in values]),'end_to_end':stats([v['end_to_end_ms'] for v in values]),'raw_render_samples':values,
                      'cancel_from_submission':stats(cancelled),'raw_cancel_ms':[round(v,2) for v in cancelled],'parent_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'child_peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                      'platform':platform.platform(),'python':platform.python_version()}))


if __name__ == '__main__':
    main()
