"""Check the local Ocean Drive films and interactive 7th Street scene on Chromium."""
import argparse
import io
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, running_server
from tools.e2e_engine import chromium, launch as launch_engine
from tools.e2e_wait import wait_js
from tools.intro_e2e import HUMAN
from tools.scene_p1_e2e import choose
from tools.synthetic_cache import offline_public_sources, seed


def run_background(browser, server, screenshots):
    """Check startup progress with a real pending texture, then the explicit Miami background."""
    from playwright.sync_api import expect

    origin = server.origin + '/'
    texture = origin + 'ocean-drive/assets/asphalt.webp'

    def verify_surface(host, fallback, name):
        # A cold context makes the held request observable even if startup warmed Home's image cache.
        choose(server, intro=(name == 'startup'), scene=True, scene_engine='miami-3d')
        context = browser.new_context(viewport={'width': 820, 'height': 590}, service_workers='block')
        context.add_init_script(HUMAN + '\nDate.prototype.getHours = () => 12;')
        page = context.new_page()
        held, errors, foreign = [], [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', lambda request: foreign.append(request.url) if foreign_request(request.url, urlsplit(origin)) else None)
        page.route(texture, lambda route: held.append(route))
        try:
            page.goto(origin + '#' + server.secret + ':en', wait_until='domcontentloaded')
            assert page.evaluate('oceanPresentation()') == 'miami'
            status = page.locator(host + ' .od-background-status')
            expect(status).to_have_attribute('aria-valuenow', re.compile(r'^[5-8][0-9]$'), timeout=45000)
            expect(page.locator(fallback)).to_be_visible()
            expect(page.locator(host + ' .od-background-ready')).to_have_count(0)
            loading = int(status.get_attribute('aria-valuenow'))
            if screenshots:
                page.screenshot(path=screenshots / (name + '-loading.png'))
            assert len(held) == 1
            held.pop().continue_()
            canvas = page.locator(host + ' .od-background-ready canvas.od-live')
            canvas.wait_for(timeout=90000)
            expect(status).to_have_attribute('aria-valuenow', '100')
            first = canvas.screenshot(timeout=25000)
            for _ in range(5):
                page.wait_for_timeout(350)
                if canvas.screenshot(timeout=25000) != first:
                    break
            else:
                raise AssertionError(name + ' background has no moving frames')
            if screenshots:
                page.screenshot(path=screenshots / (name + '-live.png'))
            if name == 'startup':
                page.unroute(texture)
                page.locator('#dm-intro .dm-enter').click()
                photo = page.locator('.hero.sky-live .sky-ibiza-photo')
                expect(photo).to_be_visible(timeout=15000)
                expect(photo).to_have_attribute('src', '/ocean-drive/media/nephele.webp')
                expect(photo).to_have_js_property('naturalWidth', 1920)
                expect(photo).to_have_js_property('naturalHeight', 1080)
                expect(page.locator('.hero .od-background-ready canvas.od-live')).to_have_count(1, timeout=90000)
                expect(page.locator('.hero video')).to_have_count(0)
            assert not errors, errors
            assert not foreign, foreign
            return loading
        finally:
            context.close()

    startup = verify_surface('#dm-intro', '#dm-intro .dm-scene', 'startup')
    return {'startup_loading_percent': startup, 'home': 'miami-3d', 'first_frame_percent': 100}


def check_wheels(page):
    """Check all four rolling rigs, then measure the driver through a full steering sweep."""
    return page.evaluate("""async () => {
      const T = await import('/scene-lib/three/build/three.module.js');
      const {GLTFLoader} = await import('/scene-lib/three/examples/jsm/loaders/GLTFLoader.js');
      const {vehicleFactory} = await import('/ocean-drive/vehicles.js');
      const loader = new GLTFLoader();
      loader.register(parser=>({name:'TestEmbeddedImages',
        beforeRoot(){parser.textureLoader=new T.TextureLoader(parser.options.manager);}}));
      const car = await loader.loadAsync('/ocean-drive/assets/car.glb');
      const humanHead = await loader.loadAsync('/ocean-drive/assets/human-head.glb');
      const {makeVehicle} = vehicleFactory(T,car.scene,humanHead.scene);
      const report = {wheels:{}, driver_poses:0};
      function checkDriver(rig) {
        const {arms,wheel,speed,mirror,mirrors,setView}=rig.cockpit;
        setView('cockpit');
        if (mirrors.length!==3 || mirrors.some(m=>m.material!==mirror)) throw Error('live mirrors');
        for (const mesh of mirrors) {
          const u=mesh.geometry.attributes.uv;
          const values=Array.from({length:u.count},(_,i)=>u.getX(i));
          const centre=(Math.min(...values)+Math.max(...values))/2;
          const expected=mesh.position.x>0 ? .155 : mesh.position.x<0 ? .845 : .5;
          if (!(Math.abs(centre-expected)<1e-5)) throw Error('mirror crop');
        }
        setView('chase');
        if (mirrors.some(m=>m.material===mirror)) throw Error('stale cockpit reflection');
        const V=(...p)=>new T.Vector3(...p);
        const near=(a,b,label)=>{
          if (!(a.distanceTo(b)<1e-6)) throw Error(label+' gap '+a.distanceTo(b));
        };
        if (arms.length!==2 || arms[0].side===arms[1].side) throw Error('two hands');
        rig.reset();rig.update(0,{steering:0,speed:0,distance:0},false);
        const zero=arms.map(a=>a.elbow.clone()),middle=arms.map(a=>a.elbow.clone());
        for (let k=-17;k<=17;k++) {
          const steering=k*.02, velocity=k*.5;
          rig.update(1/60,{steering,speed:velocity,distance:k*.2,
            physics:{heave:.019,roll:.021,pitch:-.017}},k<0);
          rig.root.updateMatrixWorld(true);
          if (Math.abs(wheel.rotation.z-3.1*steering)>1e-8) throw Error('steering ratio');
          if (Math.abs(speed.rotation.z-(-2.35+4.7*Math.abs(velocity)*3.6/60))>1e-8) throw Error('speed scale');
          arms.forEach(({side,upper,lower,hand,elbow,wrist,shoulder},i)=>{
            const anchor=hand.localToWorld(V(.021,-.006,-.104));
            const rim=wheel.worldToLocal(hand.localToWorld(V()));
            if (Math.abs(rim.length()-.177)>1e-7 || Math.abs(rim.z)>1e-7 || side*rim.x<=0)
              throw Error('grip left the rim');
            near(upper.position,shoulder,'shoulder');
            near(upper.localToWorld(V(0,.315,0)),lower.localToWorld(V()),'elbow');
            near(lower.localToWorld(V(0,.285,0)),anchor,'glove');
            near(rig.body.localToWorld(wrist.clone()),anchor,'wrist');
            if (k===0) middle[i].copy(elbow);
            if (k===17 && middle[i].distanceTo(elbow)<.035) throw Error('fixed elbow');
          });
          report.driver_poses++;
        }
        rig.reset();
        rig.update(0,{steering:0,speed:0,distance:0},false);
        arms.forEach((a,i)=>near(a.elbow,zero[i],'reset'));
      }
      for (const type of ['coupe','sedan','crossover','roadster']) {
        const rig = makeVehicle(type,0x337777,0);
        const wheels = rig.wheels;
        if(wheels.length!==4 || wheels.filter(w=>w.front).length!==2) throw Error(type+' axles');
        let previous=0;
        const paths=new Map();
        for (const distance of [0,.45,.45,.18,0]) {
          const steering = distance===.18 ? -.19 : .21;
          rig.update(1/30,{distance,steering,speed:(distance-previous)*30},false);
          rig.root.updateMatrixWorld(true);
          for (const w of wheels) {
            const l=wheels.find(a=>a.front).hub.position.z-wheels.find(a=>!a.front).hub.position.z;
            const r=1+w.hub.position.x*Math.tan(steering)/l;
            const expected=(paths.get(w)||0)+(distance-previous)*Math.hypot(r,w.front?Math.tan(steering):0);
            paths.set(w,expected);
            if (Math.abs(w.rotor.rotation.x*w.radius-expected)>1e-8 ||
                Math.abs(w.hub.rotation.y+(w.front ? Math.atan(Math.tan(steering)/r) : 0))>1e-8) throw Error(type+' wheel pose');
            const bottom = new T.Box3().setFromObject(w.rotor,true).min.y;
            if (Math.abs(bottom)>.008) throw Error(type+' contact gap '+bottom);
          }
          previous=distance;
        }
        report.wheels[type] = wheels.length;
        if (type==='roadster') checkDriver(rig);
      }
      return report;
    }""")


# Observe the real DOM events, including changes between two Playwright polls.
# The old progress maximum survives the remount until drive.js sends onPosition.
WATCH_ROUTE = r"""() => {
    const route = document.querySelector('.od-route'), dialog = route.closest('dialog');
    const hud = dialog.querySelector('.od-hud'), bar = hud.querySelector('progress');
    const message = dialog.querySelector('.od-message');
    route.addEventListener('change', () => {
        const started = performance.now(), old = dialog.querySelector('canvas.od-live');
        const times = {enabledMs:null, hudMs:null};
        const observer = new MutationObserver(changes => {
            const ms = Math.round(performance.now()-started);
            if (!route.disabled && times.enabledMs === null) times.enabledMs = ms;
            if (times.hudMs === null && changes.some(c => c.target===bar && c.attributeName==='max'))
                times.hudMs = ms;
        });
        observer.observe(route, {attributes:true, attributeFilter:['disabled']});
        observer.observe(bar, {attributes:true, attributeFilter:['max']});
        route.transitionReport = () => {
            const canvases = dialog.querySelectorAll('canvas.od-live');
            return {...times, ms:Math.round(performance.now()-started), route:route.value,
                enabled:!route.disabled, maximum:bar.max, hudVisible:!hud.hidden,
                canvases:canvases.length, replaced:!old.isConnected,
                status:message.hidden ? null : dialog.querySelector('.od-status').textContent};
        };
        route.endReport = () => {
            observer.disconnect();
            delete route.transitionReport;
            delete route.endReport;
        };
    }, {capture:true, once:true});
}"""


def route_stage(state, target):
    """Distinguish a pending mount, failed mount and the first actual HUD update."""
    if state['route'] != target:
        return 'wrong selection'
    if not state['enabled']:
        return 'mount pending'
    if not state['hudVisible'] or state['canvases'] != 1 or not state['replaced']:
        return 'mount failed'
    if state['hudMs'] is None:
        return 'first position pending'
    correct = state['maximum'] == 125 if target == 'miami' else state['maximum'] > 600
    return 'ready' if correct else 'wrong maximum'


def check_route_time(state, label):
    # The browser can block the next poll. Apply the bounds to the recorded
    # DOM event times even when both events happened between samples.
    enabled, hud = state['enabledMs'], state['hudMs']
    mount = state['ms'] if enabled is None else enabled
    if mount >= 90000:
        raise TimeoutError(f'{label} selector after {mount} ms: {state}')
    if enabled is not None:
        delay = (state['ms'] if hud is None else hud) - enabled
        if delay >= 45000:
            raise TimeoutError(f'{label} first position after {delay} ms: {state}')


def switch_route(page, route, target, index):
    label = f'route {index} -> {target}'
    print(label, 'selecting', flush=True)
    page.evaluate(WATCH_ROUTE)
    route.select_option(target)
    last = None
    try:
        while True:
            state = page.evaluate("() => document.querySelector('.od-route').transitionReport()")
            stage = route_stage(state, target)
            if stage != last:
                print(label, stage, json.dumps(state), flush=True)
                last = stage
            if stage not in ('ready', 'mount pending', 'first position pending'):
                raise AssertionError(f'{label} {stage}: {state}')
            check_route_time(state, label)
            if stage == 'ready':
                return
            page.wait_for_timeout(100)
    finally:
        page.evaluate("() => document.querySelector('.od-route')?.endReport?.()")


def run(browser, server, screenshots):
    server.legacy_ibiza = True  # Explicitly exercise the archived photo film.
    from PIL import Image, ImageChops, ImageStat
    from playwright.sync_api import expect

    origin = server.origin + '/'
    url = origin + '#' + server.secret + ':en'
    request = origin + 'ocean-drive/media/day.mp4'
    viewport = {'width': 1180, 'height': 850} if screenshots else {'width': 800, 'height': 690}
    context = browser.new_context(viewport=viewport, reduced_motion='reduce')
    page = context.new_page()
    foreign = []
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda req: foreign.append(req.url) if foreign_request(req.url, urlsplit(origin)) else None)
    response = page.request.get(request, headers={'Range': 'bytes=0-31'})
    assert response.status == 206 and len(response.body()) == 32 and b'ftyp' in response.body()
    assert response.headers['content-type'] == 'video/mp4'
    assert page.request.get(request, headers={'Range': 'bytes=-0'}).status == 416
    webm = page.request.get(request.replace('.mp4', '.webm'), headers={'Range': 'bytes=0-31'})
    assert webm.status == 206 and webm.body().startswith(bytes.fromhex('1a45dfa3'))
    assert webm.headers['content-type'] == 'video/webm'
    page.route(origin + 'ocean-drive/media/*.mp4', lambda route: route.abort())

    # The photographic background is available as an explicit choice.
    choose(server, scene=False, scene_engine='photo-film')
    page.goto(url)
    page.locator('.hero.sky-live .ocean-film-poster').wait_for()
    assert page.locator('.hero video').count() == 0
    assert page.locator('.hero canvas').count() == 0
    page.emulate_media(reduced_motion='no-preference')
    page.locator('.hero video.is-playing').wait_for()
    wait_js(page, '''() => {
        const video = document.querySelector('.hero video');
        return video.currentSrc.endsWith('.webm') && video.currentTime > .15;
    }''')
    if screenshots:
        page.screenshot(path=screenshots / 'home-photo-film.png')

    page.emulate_media(reduced_motion='reduce')
    page.get_by_role('button', name='Drive Ocean Drive').click()
    canvas = page.locator('canvas.od-live')
    canvas.wait_for(timeout=90000)
    page.locator('.od-controls').wait_for()
    route = page.get_by_label('Route', exact=True)
    expect(route).to_have_value('ibiza')
    wait_js(page, '() => document.querySelector(".od-hud progress").max > 600')
    expect(page.get_by_role('button', name='Chase', exact=True)).to_have_attribute('aria-pressed', 'true')
    page.get_by_role('button', name='Flyby', exact=True).click()
    wait_js(page, '() => document.querySelector(".od-hud progress").value > 1', timeout=60_000)
    expect(page.get_by_role('button', name='Dusk', exact=True)).to_have_attribute('aria-pressed', 'true')
    pearl = page.get_by_role('button', name='Pearl', exact=True)
    pearl.click()
    expect(pearl).to_have_attribute('aria-pressed', 'true')
    expect(page.get_by_role('button', name='Dusk', exact=True)).to_have_attribute('aria-pressed', 'false')
    wait_js(page, '() => document.querySelector(".od-hud progress").value > 1', timeout=60_000)
    # Exercise disposal across successive mounts and finish on Miami for the checks below.
    for index, target in enumerate(('miami', 'ibiza', 'miami'), 1):
        switch_route(page, route, target, index)
        expect(canvas).to_have_count(1)
        expect(route).to_have_value(target)
        expect(page.locator('.od-cameras button').filter(has_text='Pearl')).to_be_visible(visible=target == 'ibiza')
    wait_js(page, '() => document.querySelector(".od-hud progress").max === 125', timeout=90000)
    expect(canvas).to_have_count(1)
    physics = page.get_by_role('button', name='Vehicle physics')
    assert page.get_by_label('Graphics quality').locator('option').all_text_contents() == ['Low', 'Medium', 'High', 'Ultra']
    for mode in ('Dusk', 'Driver', 'Coast'):
        expect(page.get_by_role('button', name=mode, exact=True)).to_be_visible()
    expect(physics).to_have_attribute('aria-pressed', 'false')
    assert page.request.get(origin + 'scene-lib/').json().get('physics') is False

    def camera_image():
        return Image.open(io.BytesIO(canvas.screenshot(timeout=25000))).convert('RGB')

    def rgb_difference(first, second):
        return sum(ImageStat.Stat(ImageChops.difference(first, second)).mean) / 3

    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    still = camera_image()
    expect(page.locator('.od-hud progress')).to_have_js_property('value', 0)
    page.emulate_media(reduced_motion='no-preference')
    # Scene time advances while the driver and camera are stationary.
    traffic_difference = 0
    for _ in range(6):
        page.wait_for_timeout(340)
        traffic_difference = rgb_difference(still, camera_image())
        if traffic_difference > .18:
            break
    assert traffic_difference > .18, f'Traffic must move with the driver stopped: {traffic_difference:.3f}'
    expect(page.locator('.od-hud progress')).to_have_js_property('value', 0)
    page.emulate_media(reduced_motion='reduce')
    page.get_by_role('button', name='Reset drive').click()
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    day = camera_image()
    if screenshots:
        day.save(screenshots / 'day.png')
    rigs = check_wheels(page)
    for name in ['Chase', 'Cockpit', 'Road']:
        button = page.get_by_role('button', name=name, exact=True)
        button.click()
        expect(button).to_have_attribute('aria-pressed', 'true')
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        image = camera_image()
        if name != 'Road':
            assert rgb_difference(day, image) > 5, name
        if screenshots:
            image.save(screenshots / (name.lower() + '.png'))
    night_button = page.get_by_role('button', name='Night', exact=True)
    night_button.click()
    expect(page.get_by_role('button', name='Day', exact=True)).to_have_attribute('aria-pressed', 'true')
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    night = camera_image()
    if screenshots:
        night.save(screenshots / 'night.png')
    difference = rgb_difference(day, night)
    assert difference > 12, f'Night should change the view, got {difference:.2f} on a 0–255 scale'

    page.locator('.od-view').focus()
    page.keyboard.down('ArrowUp')
    wait_js(page, '() => document.querySelector(".od-hud progress").value > 3', timeout=60_000)
    page.keyboard.up('ArrowUp')
    page.get_by_role('button', name='Reset drive').click()
    wait_js(page, '() => document.querySelector(".od-hud progress").value === 0')
    auto = page.get_by_role('button', name='Auto drive')
    auto.click()
    # SwiftShader can take seconds per night frame. Check real movement after engagement.
    expect(auto).to_have_attribute('aria-pressed', 'true', timeout=60_000)
    wait_js(page, '() => document.querySelector(".od-hud progress").value > 2', timeout=60_000)
    page.get_by_role('button', name='Day', exact=True).click()
    page.get_by_role('button', name='Reset drive').click()
    physics.click()
    expect(physics).to_have_attribute('aria-pressed', 'true', timeout=65_000)
    assert page.request.get(origin + 'scene-lib/').json().get('physics') is True
    page.locator('.od-view').focus()
    page.keyboard.down('ArrowUp')
    wait_js(page, '() => document.querySelector(".od-hud progress").value > 1', timeout=60_000)
    page.keyboard.up('ArrowUp')
    page.get_by_role('button', name='Reset drive').click()
    expect(page.locator('.od-hud progress')).to_have_js_property('value', 0)
    physics.click()
    expect(physics).to_have_attribute('aria-pressed', 'false')
    page.keyboard.press('Escape')
    page.locator('.od-dialog').wait_for(state='detached')
    assert not errors, errors
    assert not foreign, foreign
    context.close()
    return {
        **rigs,
        'night_day_mean_rgb_difference': round(difference, 2),
        'stationary_driver_traffic_rgb_difference': round(traffic_difference, 3),
        'video_range': 206, 'fallback': 'WebM',
        'vehicle_physics': 'installed, driven, reset, disabled',
    }


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', help='Optional local Chromium executable')
    parser.add_argument('--screenshots', type=Path)
    args = parser.parse_args()
    if not chromium():
        print(json.dumps({'ocean_drive': 'skipped', 'reason': 'Chromium required for the SwiftShader flags'}))
        return
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='desmou-ocean-drive-') as root, sync_playwright() as pw, offline_public_sources():
        seed(root)
        with running_server(Path(root)) as server:
            assert server.scene_engine.install(['core'])['groups']['core']['installed']
            flags = ['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']
            options = {'executable_path': args.browser} if args.browser else {}
            browser = launch_engine(pw, args=flags, **options)
            try:
                result = {'live_background': run_background(browser, server, args.screenshots),
                          **run(browser, server, args.screenshots)}
            finally:
                browser.close()
    print(json.dumps({'ocean_drive': 'passed', **result}))


if __name__ == '__main__':
    main()
