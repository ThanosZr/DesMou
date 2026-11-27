"""Real authenticated HTTP cache cold/hit comparison with synthetic pinned PDFs."""
import hashlib
import http.client
import json
import platform
import tempfile
import time
from pathlib import Path

from desmou.sync import PublicCache
from tools.browser_e2e import running_server
from tools.pdf_portable_e2e import seed
from tools.pdf_stress import stats


def main():
    with tempfile.TemporaryDirectory(prefix='desmou-raster-cache-') as directory:
        root=Path(directory).resolve(strict=True)
        refs=seed(root)
        with running_server(root) as server:
            def request(ref,page=1,zoom=100,auth=True):
                headers={'Content-Type':'application/json','Origin':server.origin}
                if auth: headers['X-DesMou-Session']=server.secret
                conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=40)
                try:
                    start=time.perf_counter()
                    conn.request('POST','/api/pdf-preview',json.dumps({'ref':ref,'page':page,'zoom':zoom}),headers)
                    response=conn.getresponse(); body=response.read()
                    return response.status,hashlib.sha256(body).hexdigest(),(time.perf_counter()-start)*1000
                finally: conn.close()
            cold=[];warm=[];digests={}
            for i,ref in enumerate(refs[:2]):
                for p,z in ((1,100),(2,100),(1,150)):
                    status,digest,elapsed=request(ref,p,z)
                    assert status==200
                    digests[i,p,z]=digest;cold.append(elapsed)
            for _ in range(4):
                for (i,p,z),expected in digests.items():
                    status,digest,elapsed=request(refs[i],p,z)
                    assert status==200 and digest==expected
                    warm.append(elapsed)
            assert digests[0,1,100]!=digests[0,2,100]
            assert digests[0,1,100]!=digests[1,1,100]
            before=server.pdf_rasters.stats()
            assert before['hits']==24 and before['misses']==6 and before['entries']==6
            assert request(refs[0],auth=False)[0]==403
            assert request(dict(refs[0],blob='a'*40))[0]==400
            assert request(refs[2])[0]==404
            # Cache hits must not bypass corrupted or deleted source validation.
            cache=PublicCache(root)
            with cache.db() as db:
                db.execute('DELETE FROM blobs WHERE sha=?',(refs[0]['blob'],))
            assert request(refs[0])[0]==404
            assert server.pdf_rasters.stats()==before
            print(json.dumps({'raster_cache_http':'passed','platform':platform.platform(),
                'cold_http':stats(cold),'warm_http':stats(warm),'cache':before,
                'raw_cold_ms':[round(v,2) for v in cold],'raw_warm_ms':[round(v,2) for v in warm],
                'auth_and_source_validation':'passed'}))


if __name__=='__main__': main()
