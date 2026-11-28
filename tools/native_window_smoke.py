"""Headed Linux/X11 native app-mode identity, claim, and clean close smoke."""
import json
import os
import signal
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

from desmou.api.launcher import NativeApp, command, find_browser
from desmou.api.startup_profile import StartupProfile
from desmou.api.workspace import read_catalogue
from tools.browser_e2e import running_server
from tools.pdf_portable_e2e import seed


def titles():
    for attempt in range(5):
        try:  # a window destroyed during the tree query makes xwininfo fail (BadWindow): retry
            raw = subprocess.check_output(['xwininfo','-root','-tree'],encoding='utf-8',errors='replace',stderr=subprocess.DEVNULL)
            break
        except subprocess.CalledProcessError:
            if attempt == 4:
                raise
            time.sleep(.05)
    return {line.strip().split()[0] for line in raw.splitlines() if '"DesMou' in line and line.strip().startswith('0x')}


def wait(predicate, timeout=20):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if predicate(): return
        time.sleep(.1)
    raise AssertionError('native app window lifecycle timed out')


def active_pdf_lifecycle(server, main_ids, refs):
    """Real app window + real raster child, held to measure teardown.

    The OS window is exercised on Xvfb; physical dragging and DPI are separate.
    """
    from desmou.api.pdf_raster_cache import RasterCache
    server.pdf_rasters = RasterCache(max_entries=0, max_bytes=0)
    timings = {}
    for index, mode in enumerate(('return', 'close')):
        spawned = threading.Event()
        children = []
        popen = subprocess.Popen
        def observed(command, *args, **kwargs):
            child = popen(command, *args, **kwargs)
            if not spawned.is_set() and any(str(arg).endswith('pdf_worker.py') for arg in command):
                children.append(child)
                os.kill(child.pid, signal.SIGSTOP)
                spawned.set()
            return child
        ident = 'native-pdf-' + str(index)
        view = {'id':ident, 'kind':'document', 'ref':refs[index], 'visible':True,
                'page':1, 'zoom':100, 'year':'', 'period':''}
        try:
            with patch('desmou.api.pdf_process.subprocess.Popen', side_effect=observed):
                server.native_windows.create({'view':view,'geometry':{'x':40,'y':50,'width':800,'height':600},'lang':'en'})
                wait(lambda: len(titles()-main_ids)>=1)
                assert spawned.wait(15), 'actual native-window raster child not started'
                assert children[0].poll() is None, 'raster already finished before lifecycle action'
                host = server.native_windows.records[ident]['host']
                started = time.monotonic()
                if mode == 'return':
                    server.native_windows.request_return(ident)
                else:
                    host.close()
                wait(lambda: server.native_windows.list()['windows'][0]['state']=='closed')
                wait(lambda: all(child.poll() is not None for child in children))
                def slots_free():
                    one=server.pdf_slot.acquire(blocking=False)
                    two=one and server.pdf_slot.acquire(blocking=False)
                    if two: server.pdf_slot.release()
                    if one: server.pdf_slot.release()
                    return two
                wait(slots_free, 5)
                timings[mode+'_to_reap_ms'] = round((time.monotonic()-started)*1000,2)
                server.native_windows.close(ident)
                wait(lambda: not titles()-main_ids)
                assert host.exited() and not server.native_windows.list()['windows']
        finally:
            if ident in server.native_windows.records: server.native_windows.close(ident)
            for child in children:
                if child.poll() is None: child.kill();child.wait()
    return timings


def main():
    exe=find_browser();assert exe,'Chromium executable absent'
    with tempfile.TemporaryDirectory(prefix='desmou-native-e2e-') as root, tempfile.TemporaryDirectory(prefix='desmou-main-profile-') as profile:
        root=Path(root).resolve();refs=seed(root)
        with running_server(root) as server:
            server.native_windows.launch=lambda ticket,geometry:NativeApp(exe,server.origin,ticket,geometry)
            server.startup_profile=StartupProfile();server.startup_profile.mark('spawn')
            proc=subprocess.Popen(command(exe,server.origin+'/#boot:'+server.issue_launch_ticket()+':en',profile),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                assert server.ready.wait(20),'main app did not authenticate'
                assert server.startup_profile.usable.wait(20),'main app bootstrap did not settle'
                wait(lambda:len(titles())>=1);main_ids=titles()
                course=read_catalogue(root)['courses'][0]['id']
                view={'id':'native-smoke','kind':'course','ref':course,'visible':True,'page':1,'zoom':100,'year':'','period':''}
                server.native_windows.create({'view':view,'geometry':{'x':40,'y':50,'width':800,'height':600},'lang':'en'})
                wait(lambda:server.native_windows.list()['windows'][0]['state']=='active')
                wait(lambda:len(titles()-main_ids)>=1)
                child=server.native_windows.records[view['id']]['host'];assert not child.exited()
                # Exercise the real Chromium child's acknowledgement before terminating it.
                start=time.monotonic();server.native_windows.request_return(view['id'])
                wait(lambda:server.native_windows.list()['windows'][0]['state']=='closed')
                ack_ms=round((time.monotonic()-start)*1000,2)
                server.native_windows.close(view['id']);assert child.exited()
                wait(lambda:not titles()-main_ids)
                assert proc.poll() is None
                pdf_teardown=active_pdf_lifecycle(server, main_ids, refs)
                assert proc.poll() is None
                print(json.dumps({'native_linux_x11':'passed','distinct_os_window':True,'scoped_claim':True,'child_return_ack_ms':ack_ms,'child_reaped':True,'main_remains':True,'active_pdf_teardown':pdf_teardown,'both_slots_reclaimed':True,'manual_drag_multimonitor':'open'}))
            finally:
                server.native_windows.shutdown();proc.terminate()
                try:proc.wait(5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()


if __name__=='__main__':main()
