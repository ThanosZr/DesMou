"""Explicit live read-only sync; temporary cache, no runtime credentials."""
import tempfile
import time
from desmou.sync import SyncService, PublicTransport, Unavailable
from desmou.workers.scheduler import Scheduler, TERMINAL


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


class Offline(PublicTransport):
    def head(self, *args, **kwargs):
        raise Unavailable('controlled offline replay')


def main():
    with tempfile.TemporaryDirectory() as root:
        service = SyncService(root)
        scheduler = Scheduler(service.handlers(), workers=1)
        def run(revision):
            key = scheduler.submit('public-sync','public-catalogue',revision,{},timeout=60)
            while True:
                status = scheduler.status(key)
                if status['state'] in TERMINAL:
                    require(status['state']=='succeeded','live job '+status['state'])
                    return status['result']
                time.sleep(.05)
        try:
            first=run(1)
            require(not first['offline'] and first['courses']>0 and first['exams']>0,'first live source sync')
            second=run(2)
            require(not second['offline'],'incremental live sync')
            old=service.cache.snapshot(first['snapshot'])
            catalogue,exams,folders,artifacts,_=service.catalogue(old)
            require(all(e.identity(catalogue) for e in exams),'exam identities')
            require(all(catalogue.resolve('guide',x).startswith('unresolved:') for x in ('3.1.3340.4','3.1.3340.5','3.1.3342.4','3.1.3342.5')),'quarantined historical identities')
            service.transport=Offline()
            fallback=run(3)
            require(fallback=={'snapshot':second['snapshot'],'offline':True},'last good offline fallback')
            print('Live accountless sync, second refresh and offline recovery passed; counts:',first['courses'],first['exams'],first['folders'],first['artifacts'])
        finally:
            scheduler.close()


if __name__=='__main__': main()
