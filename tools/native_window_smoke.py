"""Headed Linux/X11 native app-mode identity, claim, and clean close smoke."""
import json
import subprocess
import tempfile
import time
from pathlib import Path

from desmou.api.launcher import NativeApp, command, find_browser
from desmou.api.startup_profile import StartupProfile
from desmou.api.workspace import read_catalogue
from tools.browser_e2e import running_server
from tools.pdf_portable_e2e import seed


def titles():
    raw = subprocess.check_output(['xwininfo','-root','-tree'],encoding='utf-8',errors='replace')
    return {line.strip().split()[0] for line in raw.splitlines() if '"DesMou' in line and line.strip().startswith('0x')}


def wait(predicate, timeout=20):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if predicate(): return
        time.sleep(.1)
    raise AssertionError('native app window lifecycle timed out')


def main():
    exe=find_browser();assert exe,'Chromium executable absent'
    with tempfile.TemporaryDirectory(prefix='desmou-native-e2e-') as root, tempfile.TemporaryDirectory(prefix='desmou-main-profile-') as profile:
        root=Path(root).resolve();seed(root)
        with running_server(root) as server:
            server.native_windows.launch=lambda ticket,geometry:NativeApp(exe,server.origin,ticket,geometry)
            server.startup_profile=StartupProfile();server.startup_profile.mark('spawn')
            proc=subprocess.Popen(command(exe,server.origin+'/#'+server.secret+':en',profile),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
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
                print(json.dumps({'native_linux_x11':'passed','distinct_os_window':True,'scoped_claim':True,'child_return_ack_ms':ack_ms,'child_reaped':True,'main_remains':True,'manual_drag_multimonitor':'open'}))
            finally:
                server.native_windows.shutdown();proc.terminate()
                try:proc.wait(5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()


if __name__=='__main__':main()
