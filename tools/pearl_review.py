"""Capture the production scene at controlled cameras, also usable against the base worktree.

Use PYTHONPATH of the worktree under review. Reflections remain at the mount location;
lighting shadows follow the controlled station. Clips are frame sequences, not FPS evidence.
"""
import argparse, base64, json, shutil, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from tools.browser_e2e import running_server
from tools.synthetic_cache import seed, offline_public_sources
from tools.human_model_e2e import HTML

parser=argparse.ArgumentParser(description='Controlled actual-renderer Pearl review; not a frame-rate benchmark.')
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--core',type=Path,required=True)
parser.add_argument('--browser',required=True)
parser.add_argument('--motion',action='store_true',help='Also save 72 controlled-motion frames for a 12 fps review clip')
args=parser.parse_args()
out=args.output;out.mkdir(parents=True,exist_ok=True)
engine=args.core
with tempfile.TemporaryDirectory() as name, offline_public_sources(), sync_playwright() as pw:
    root=Path(name);seed(root)
    shutil.copytree(engine,root/'cache/assets/scene-engine-v1')
    with running_server(root) as server:
        browser=pw.chromium.launch(executable_path=args.browser,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        page=browser.new_page(viewport={'width':1280,'height':720})
        page.set_default_timeout(120000)
        errors=[];page.on('pageerror',lambda e: (errors.append(str(e)),print('PAGE ERROR',str(e),flush=True)))
        page.on('console',lambda m: (errors.append(m.text) if m.type=='error' else None, print(m.type,m.text,flush=True)))
        page.on('requestfailed',lambda r:print('FAILED',r.url,r.failure,flush=True))
        page.route('**/pearl-review',lambda r:r.fulfill(body=HTML,content_type='text/html'))
        page.goto(server.origin+'/pearl-review')
        print('Loading actual engine',flush=True)
        page.evaluate('''async()=>{
          const {mountOceanDrive}=await import('/ocean-drive/drive.js');
          const host=document.createElement('div');host.style.cssText='width:100vw;height:100vh';document.body.append(host);
          window.controller=new AbortController();window.frames=0;window.start=performance.now();
          window.drive=await mountOceanDrive(host,{route:'ibiza',signal:controller.signal,quality:2,
            onFrame:s=>{window.frameState=s;frames++;if(frames===1)window.firstFrame=performance.now()-start;}});
          drive.setCamera('driver');
        }''')
        print('Waiting for first frames',flush=True)
        page.wait_for_function('frames>2')
        page.evaluate('drive.pause(true)')
        result=page.evaluate('''()=>{const {renderer:r}=frameState;const gl=r.getContext();return {firstFrame,
          gpu:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),draws:r.info.render.calls,triangles:r.info.render.triangles,memory:r.info.memory}}''')
        for shot in ['driver','car','village']:
            print('Rendering '+shot,flush=True)
            data=page.evaluate('''async name=>{
              const {renderer:r,world:w,camera:c}=frameState;
              const {center,tangent}=await import('/ocean-drive/route.js');
              const n=name==='village'?69:0,x=center(n)-1.9;
              const scene=w.terrain.parent,sun=scene.children.find(o=>o.isDirectionalLight&&o.castShadow);
              const v=sun.position.clone().sub(sun.target.position);sun.target.position.set(x,0,-n-23);sun.position.copy(sun.target.position).add(v);sun.target.updateMatrixWorld();
              w.updateView(n,0,{x,heading:tangent(n),speed:0,steering:0,distance:0,braking:false},'chase',false);
              if(name==='driver'){c.position.set(x-1.42,1.61,-n-1.04);c.lookAt(x-.34,1.037,-n);}
              if(name==='car'){c.position.set(x-5.3,1.56,-n-2.1);c.lookAt(x, .8,-n);}
              if(name==='village'){c.position.set(center(n)+2.5,2.4,-n+15);c.lookAt(center(n)-10,1.9,-n);}
              c.up.set(0,1,0);r.render(w.terrain.parent,c);r.getContext().finish();return r.domElement.toDataURL('image/png');
            }''',shot)
            (out/(shot+'.png')).write_bytes(base64.b64decode(data.split(',',1)[1]))
            result.setdefault('views',{})[shot]=page.evaluate('({calls:frameState.renderer.info.render.calls,triangles:frameState.renderer.info.render.triangles,memory:{...frameState.renderer.info.memory}})')
        if args.motion:
            frames_path=out/'frames';frames_path.mkdir(exist_ok=True)
            for i in range(72):
                data=page.evaluate('''async i=>{
                    const {renderer:r,world:w,camera:c}=frameState;
                    const {center,tangent}=await import('/ocean-drive/route.js');
                    const village=i>=36,t=(i%36)/35,n=village?59+20*t:0,x=center(n)-1.9;
                    w.updateView(n,1/12,{x,heading:tangent(n),speed:village?6.86:0,steering:0,distance:village?20*t:0,braking:false},'chase',true);
                    const scene=w.terrain.parent,sun=scene.children.find(o=>o.isDirectionalLight&&o.castShadow);
                    const v=sun.position.clone().sub(sun.target.position);sun.target.position.set(x,0,-n-23);sun.position.copy(sun.target.position).add(v);sun.target.updateMatrixWorld();
                    if(village){c.position.set(center(n)+2.5,2.4,-n+15);c.lookAt(center(n)-10,1.9,-n);}
                    else{c.position.set(x-1.42-.08*Math.sin(t*6.28),1.61,-n-1.04+.08*Math.cos(t*6.28));c.lookAt(x-.34,1.037,-n);}
                    c.up.set(0,1,0);r.render(scene,c);r.getContext().finish();return r.domElement.toDataURL('image/png');
                }''',i)
                (frames_path/(f'{i:03}.png')).write_bytes(base64.b64decode(data.split(',',1)[1]))
            result['motion']={'frames':72,'review_fps':12,'mode':'controlled geometry animation, not real-time playback or physics timing'}
        result['errors']=errors;(out/'metrics.json').write_text(json.dumps(result,indent=2))
        page.evaluate('drive.close();controller.abort()');browser.close()
        print(json.dumps(result),flush=True)
        assert not errors,errors
