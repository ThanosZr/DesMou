import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from desmou.api.pdf_raster_cache import RasterCache
from desmou.api.pdf_preview import PNG
from desmou.api.pdf_process import RenderCancelled


class RasterCacheTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
    def render(self, data, page, zoom, cancelled):
        self.calls.append((data,page,zoom))
        return {'pages':2,'page':min(page,2),'png':PNG+data+bytes([zoom%256])}
    def get(self, cache, data=b'a', page=1, zoom=100, cancelled=lambda:False):
        return cache.get_or_render(data,page,zoom,self.render,cancelled)

    def test_identity_and_copy(self):
        c=RasterCache()
        a=self.get(c)
        a['page']=999
        self.assertEqual(self.get(c)['page'],1)
        self.get(c,b'b');self.get(c,page=2);self.get(c,zoom=125)
        self.assertEqual(len(self.calls),4)
        self.assertEqual(c.stats()['hits'],1)

    def test_lru_and_byte_budget(self):
        c=RasterCache(max_entries=2,max_bytes=20)
        self.get(c,b'a');self.get(c,b'b');self.get(c,b'a');self.get(c,b'c')
        self.assertEqual(c.stats(),{'entries':2,'png_bytes':20,'hits':1,'misses':3,'evictions':1})
        self.get(c,b'b')
        self.assertEqual(c.stats()['evictions'],2)
        self.get(c,b'oversized response that exceeds budget')
        self.assertEqual(c.stats()['entries'],2)
        self.assertLessEqual(c.stats()['png_bytes'],20)

    def test_cancel_and_invalid(self):
        c=RasterCache();self.get(c)
        with self.assertRaises(RenderCancelled): self.get(c,cancelled=lambda:True)
        with self.assertRaises(ValueError): self.get(c,page=True)
        def broken(*args,**kwargs): raise OSError('failed render')
        with self.assertRaises(OSError): c.get_or_render(b'b',1,100,broken)
        self.assertEqual(c.stats()['entries'],1)
        event=threading.Event()
        def cancelled_render(*args,**kwargs):
            result=self.render(*args,**kwargs);event.set();return result
        with self.assertRaises(RenderCancelled): c.get_or_render(b'b',1,100,cancelled_render,event.is_set)
        self.assertEqual(c.stats()['entries'],1)

    def test_concurrent_and_clear(self):
        c=RasterCache(max_entries=4,max_bytes=40)
        barrier=threading.Barrier(2)
        def render(*args,**kwargs):
            barrier.wait(timeout=3);return self.render(*args,**kwargs)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs=[pool.submit(c.get_or_render,b'a',1,100,render) for _ in range(2)]
            for job in jobs: self.assertEqual(job.result(timeout=5)['page'],1)
        self.assertEqual(c.stats()['entries'],1)
        self.assertEqual(c.stats()['png_bytes'],10)
        def clear(*args,**kwargs):
            c.clear();return self.render(*args,**kwargs)
        c.get_or_render(b'b',1,100,clear)
        self.assertEqual(c.stats()['entries'],0)

    def test_disabled_and_invalid_response(self):
        c=RasterCache(0,0)
        self.get(c);self.get(c)
        self.assertEqual(c.stats()['entries'],0)
        self.assertEqual(len(self.calls),2)
        with self.assertRaises(OSError):
            c.get_or_render(b'a',1,100,lambda *args,**kwargs:{'page':1,'pages':1,'png':b'bad'})


if __name__=='__main__': unittest.main()
