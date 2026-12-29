'use strict';

const OCEAN_DRIVE_MEDIA = '/ocean-drive/media/';

function legacyIbiza(doc = globalThis.document) {
  return doc?.documentElement?.dataset?.legacyIbiza === 'on';
}

function oceanPresentation(doc = document) {
  const { scene, sceneEngine } = doc.documentElement.dataset;
  if (!legacyIbiza(doc) && !['miami', 'classic', 'new'].includes(sceneEngine)) return 'poster';
  if (sceneEngine === 'poster' || sceneEngine === 'miami') return sceneEngine;
  if (sceneEngine === 'classic' || sceneEngine === 'film' || sceneEngine === 'still') return sceneEngine;
  return scene === 'on' && sceneEngine === 'new' ? 'new' : legacyIbiza(doc) ? 'street' : 'poster';
}

function oceanWanted(doc) {
  if (!doc?.documentElement) return false;
  const mode = oceanPresentation(doc);
  return mode === 'miami' || mode === 'classic' || mode === 'new';
}

function oceanSceneSelection(workspace, doc = globalThis.document) {
  const choice = workspace.scene_engine;
  if (choice === 'ibiza-poster' || choice === 'miami-3d') return choice;
  if (choice === 'classic-scene') return choice;
  if (legacyIbiza(doc) && (choice === 'photo-film' || choice === 'still')) return choice;
  if (choice === 'deprecated-procedural' && workspace.scene) return choice;
  return legacyIbiza(doc) ? 'street' : 'ibiza-poster';
}

function oceanApplyPresentation(workspace) {
  const root = document.documentElement;
  workspace = {...workspace, ...flightChanges};
  const previous = oceanPresentation();
  const choice = oceanSceneSelection(workspace);
  delete root.dataset.scene;
  delete root.dataset.sceneEngine;
  delete root.dataset.sceneQuality;
  root.dataset.flightHd = workspace.flight_hd ? 'on' : 'off';
  root.dataset.flightLoop = workspace.flight_loop === false ? 'off' : 'on';
  root.dataset.flightMusic = workspace.flight_music === false ? 'off' : 'on';
  root.dataset.flightSound = workspace.flight_sound ? 'on' : 'off';
  root.dataset.flightEffects = workspace.flight_effects === false ? 'off' : 'on';
  root.dataset.flightPhoto = workspace.flight_photo === 'toast' ? 'toast' : 'panorama';
  if (choice === 'miami-3d') root.dataset.sceneEngine = 'miami';
  if (choice === 'ibiza-poster') root.dataset.sceneEngine = 'poster';
  if (choice === 'classic-scene') root.dataset.sceneEngine = 'classic';
  if (choice === 'photo-film') root.dataset.sceneEngine = 'film';
  if (choice === 'still') root.dataset.sceneEngine = 'still';
  if (choice === 'deprecated-procedural') {
    root.dataset.scene = 'on';
    root.dataset.sceneEngine = 'new';
    if (workspace.scene_quality !== 'auto') root.dataset.sceneQuality = workspace.scene_quality;
  }
  if (previous !== oceanPresentation()) document.dispatchEvent(new Event('dm-ocean-settings'));
  document.dispatchEvent?.(new Event('dm-flight-options'));
}

function oceanStreetMount(host, { statusHost = host, onReady, onFallback } = {}) {
  const doc = host.ownerDocument;
  const greek = doc.documentElement.lang === 'el' || location.hash.endsWith(':el');
  const label = greek ? 'Φόρτωση Miami' : 'Loading Miami';
  const canvasHost = doc.createElement('div'), badge = doc.createElement('span');
  const lifetime = new AbortController();
  const { signal } = lifetime;
  let state = 'idle', paused = false, drive = null, badgeTimer = 0;
  canvasHost.className = 'od-background';
  canvasHost.setAttribute('aria-hidden', 'true');
  badge.className = 'od-background-status';
  host.append(canvasHost);
  statusHost.append(badge);

  function progress(value) {
    if (signal.aborted) return;
    badge.hidden = false;
    badge.setAttribute('role', 'progressbar');
    badge.setAttribute('aria-label', label);
    badge.setAttribute('aria-valuenow', String(value));
    badge.textContent = label + ' · ' + value + '%';
  }

  function fallback(missingCore) {
    if (signal.aborted) return;
    state = missingCore ? 'missing' : 'failed';
    clearTimeout(badgeTimer);
    canvasHost.classList.remove('od-background-ready');
    badge.hidden = false;
    badge.setAttribute('role', 'status');
    badge.removeAttribute('aria-label');
    badge.removeAttribute('aria-valuenow');
    badge.textContent = missingCore
      ? (greek ? 'Miami · Εγκατάσταση 3D από «Οδήγηση στο Ocean Drive»' : 'Miami · Install 3D from Drive Ocean Drive')
      : (greek ? 'Το animation του Miami δεν άνοιξε.' : 'The Miami animation could not start.');
    onFallback?.();
  }

  async function load() {
    if (paused || state !== 'idle' || signal.aborted) return;
    state = 'loading';
    progress(0);
    try {
      const response = await fetch('/scene-lib/', { signal, cache: 'no-store', credentials: 'omit' });
      if (!response.ok) throw Error('Scene engine status');
      const { core } = await response.json();
      if (signal.aborted) return;
      if (!core) { fallback(true); return; }
      progress(5);
      const { mountOceanDrive } = await import('/ocean-drive/drive.js');
      if (signal.aborted) return;
      progress(10);
      const hour = new Date().getHours();
      drive = await mountOceanDrive(canvasHost, {
        signal, route: 'miami', background: true, isPaused: () => paused,
        night: hour < 7 || hour >= 19,
        onAsset(loaded, total) {
          if (state === 'loading') progress(10 + Math.floor(80 * loaded / total));
        },
        onFirstFrame() {
          if (signal.aborted) return;
          state = 'ready';
          canvasHost.classList.add('od-background-ready');
          progress(100);
          onReady?.();
          badgeTimer = setTimeout(() => { badge.hidden = true; }, 700);
        },
        onFailure: () => fallback(false),
      });
      if (drive && state === 'loading') progress(95);
    } catch { fallback(false); }
  }

  doc.addEventListener('dm-ocean-engine-ready', () => {
    if (state !== 'missing') return;
    state = 'idle';
    load();
  }, { signal });
  load();
  return {
    pause(on) { paused = on; drive?.pause(on); if (!on) load(); },
    moveStatus(parent) { if (badge.parentNode !== parent) parent.append(badge); },
    stop() {
      lifetime.abort();
      clearTimeout(badgeTimer);
      drive?.close();
      canvasHost.remove();
      badge.remove();
    },
  };
}

function oceanFilmMount(host, { still = false, onReady } = {}) {
  const doc = host.ownerDocument;
  const localHour = new Date().getHours();
  const base = OCEAN_DRIVE_MEDIA + (localHour >= 7 && localHour < 19 ? 'day' : 'night');
  const poster = doc.createElement('img');
  poster.className = 'ocean-film-poster';
  poster.alt = '';
  poster.draggable = false;
  poster.decoding = 'async';
  poster.addEventListener('load', () => onReady?.(), { once: true });
  poster.src = base + '.webp';
  host.prepend(poster);

  let video = null, failed = false;
  function pause(paused) {
    if (paused) { video?.pause(); return; }
    if (still || failed) return;
    if (!video) {
      video = doc.createElement('video');
      video.className = 'ocean-film-video';
      video.loop = video.muted = video.defaultMuted = video.playsInline = true;
      video.setAttribute('aria-hidden', 'true');
      video.preload = 'none';
      video.addEventListener('playing', () => { video?.classList.add('is-playing'); onReady?.(); });
      video.addEventListener('error', () => { failed = true; video?.remove(); video = null; });
      for (const [extension, type] of [['mp4', 'video/mp4; codecs="avc1.64001f"'], ['webm', 'video/webm; codecs="vp9"']]) {
        const source = doc.createElement('source');
        source.src = base + '.' + extension;
        source.type = type;
        video.append(source);
      }
      poster.after(video);
    }
    video.play()?.catch(() => {}); // The poster stays visible if autoplay is blocked.
  }

  return { pause, stop() {
    if (video) {
      video.pause();
      video.replaceChildren();
      video.load();
      video.remove();
      video = null;
    }
    poster.remove();
  } };
}

function oceanFilmCredit(doc = document) {
  const link = doc.createElement('a');
  link.className = 'ocean-film-credit';
  link.textContent = 'Dough4872 · CC BY-SA 4.0';
  link.href = '/ocean-drive/credits.html';
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  return link;
}

// The last frame belongs to the master. Never sample the video decoder for it.
const FLIGHT_TOAST = OCEAN_DRIVE_MEDIA + 'toast.png';
const flightPosition = { seconds: 0, ended: false, hold: false };
let flightChanges = {}, flightSaving = false;

// Serialize fast gestures so an earlier response cannot repaint stale settings.
async function flightSave(patch) {
  Object.assign(flightChanges, patch);
  oceanApplyPresentation(settingsValue.workspace);
  if (flightSaving) return;
  flightSaving = true;
  try {
    while (Object.keys(flightChanges).length) {
      if (!settingsLoaded || settingsBusy || settingsMenuSaving) {
        await new Promise(resolve => setTimeout(resolve, 50));
        continue;
      }
      const sent = {...flightChanges};
      const saved = await settingsWorkspaceSave(sent);
      for (const [k,v] of Object.entries(sent)) if (flightChanges[k] === v) delete flightChanges[k];
      if (!saved) {
        oceanApplyPresentation(settingsValue.workspace);
        document.dispatchEvent(new Event('dm-flight-unsaved'));
      }
    }
  } finally { flightSaving = false; }
}

// Mute the decoder even for the HD master. Start both FLAC buffers at one sample
// offset on one clock. Channel switches only change gain. A seek, stall,
// loop boundary or drift reanchors both channels to the visible frame.
function flightMixer(signal, report) {
  let context, loading, buffers, sources = [], gains = [], origin = 0, speed = 1;
  function silence() {
    for (const source of sources) { source.stop(); source.disconnect(); }
    sources = [];
  }
  signal.addEventListener('abort', () => { silence(); context?.close(); }, { once:true });
  function prepare(gesture, done) {
    if (!window.AudioContext) { report('error'); return; }
    if (!context) {
      context = new AudioContext({sampleRate:48000});
      gains = [context.createGain(), context.createGain()];
      for (const gain of gains) gain.connect(context.destination);
      context.addEventListener('statechange', () => {
        if (context.state === 'running') { report(''); done(); }
        else if (!signal.aborted) { silence(); report('blocked'); }
      }, {signal});
    }
    if (context.state !== 'running') {
      report('blocked');
      if (gesture) context.resume().then(done).catch(() => report('blocked'));
    }
    if (!loading) loading = Promise.all(['music','effects'].map(async name => {
      const r = await fetch(OCEAN_DRIVE_MEDIA + name + '.flac', {signal});
      if (!r.ok) throw Error('Missing local audio channel');
      return context.decodeAudioData(await r.arrayBuffer());
    })).then(data => {
      buffers = data;
      if (!signal.aborted) done();
    }).catch(() => { if (!signal.aborted) { loading = null; report('error'); } });
  }
  function sync(v, music, effects) {
    if (!buffers || context.state !== 'running' || !v || v.paused || v.seeking ||
        v.ended || v.readyState < 3 || !(music || effects)) return silence();
    gains[0].gain.value = Number(music);
    gains[1].gain.value = Number(effects);
    const now = context.currentTime, t = v.currentTime;
    if (sources.length && speed === v.playbackRate && Math.abs((now - origin) * speed - t) < .065) return;
    silence();
    speed = v.playbackRate;
    origin = now - t / speed;
    sources = buffers.map((buffer,i) => {
      const source = context.createBufferSource();
      source.buffer = buffer;
      source.playbackRate.value = speed;
      source.connect(gains[i]);
      source.start(now, Math.min(t,buffer.duration));
      return source;
    });
  }
  return { prepare, sync, silence };
}

const FLIGHT_HD = OCEAN_DRIVE_MEDIA + 'sirtaki-1080.mp4';
// Entry and Home share one transfer. A later choice of 720p wins over a late download.
const flightHD = {installed:false, busy:false, select:false, error:'', revision:0};
function flightNotify() { document.dispatchEvent(new Event('dm-flight-hd')); }
async function flightCheckHD() {
  const revision = flightHD.revision;
  if (flightHD.busy) return;
  try {
    const {installed} = await api('/api/flight-hd');
    if (revision !== flightHD.revision) return;
    flightHD.installed = installed;
    flightNotify();
  } catch { /* Bundled playback also works without the install API. */ }
}
async function flightInstall(file) {
  if (flightHD.busy) return;
  flightHD.revision++;
  flightHD.busy = flightHD.select = true;
  flightHD.error = '';
  flightNotify();
  try {
    if (file) {
      if (file.size !== 71241984) throw Error('size');
      const r = await fetch('/api/flight-hd/import', {method:'POST', credentials:'omit',
        headers:{'X-DesMou-Session':session,'Content-Type':'video/mp4'},body:file});
      if (!r.ok) throw Error('video');
    } else await api('/api/flight-hd/install',{});
    flightHD.installed = true;
    if (flightHD.select) flightSave({flight_hd:true});
  } catch {
    flightHD.error = file ? 'file' : 'network';
  } finally { flightHD.busy = false; flightNotify(); }
}

function oceanFlightMount(host, intro, ready) {
  if (!legacyIbiza(host.ownerDocument)) return fireflyMount(host, intro, ready);
  const doc = host.ownerDocument, root = doc.documentElement, prefs = root.dataset;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const scope = new AbortController(), events = {signal:scope.signal};
  const text = (el,en) => root.lang === 'el' || (intro && location.hash.endsWith(':el')) ? el : en;
  const create = (tag, cls, parent) => {
    const n = doc.createElement(tag);
    n.className = cls;
    parent?.append(n);
    return n;
  };
  const still = intro ? create('img','ocean-film-poster ibiza-panorama',host) : host.querySelector('.sky-ibiza-photo');
  still.alt = '';
  still.addEventListener('load', ready, events);
  const tools = create('div','flight-tools',host);
  tools.setAttribute('role','group');
  const button = (parent, name, click) => {
    const b = create('button','flight-' + name,parent);
    b.type = 'button';
    b.addEventListener('click',click,events);
    return b;
  };
  function finish() {
    flightPosition.ended = true;
    restore = flightPosition.seconds = 0;
    pauseMedia();
    frame();
  }
  const stop = button(host,'stop',() => {
    const focus = doc.activeElement === stop;
    finish();
    if (focus) toggle.focus({preventScroll:true});
  });
  stop.hidden = true;
  const bar = create('div','flight-bar',tools);
  const toggle = button(bar,'toggle',() => expand(panel.hidden));
  const arrow = create('span','flight-arrow',toggle);
  const icon = (path,parent=toggle) => {
    const svg = doc.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 24 24');
    svg.setAttribute('aria-hidden','true');
    const n = doc.createElementNS(svg.namespaceURI,'path');
    n.setAttribute('d',path);
    svg.append(n);
    parent.append(svg);
    return svg;
  };
  const movieIcon = icon('M3 5h12v14H3z M15 10l6-4v12l-6-4z');
  const photoIcon = icon('M3 4h18v16H3z M3 17l6-6 4 4 3-3 5 5 M15 8h1');
  const title = create('span','flight-title',toggle);
  const sound = button(bar,'sound',() => {
    if (outputOn()) return flightSave({flight_sound:false});
    unlock();
    const empty = prefs.flightMusic === 'off' && prefs.flightEffects === 'off';
    flightSave(empty ? {flight_sound:true,flight_music:true,flight_effects:true} : {flight_sound:true});
  });
  const speaker = icon('M3 9h4l5-4v14l-5-4H3z',sound).firstChild;
  const loop = button(bar,'loop',() => flightSave({flight_loop:prefs.flightLoop === 'off'}));
  icon('M17 2l4 4-4 4 M3 11V9a3 3 0 0 1 3-3h15 M7 22l-4-4 4-4 M21 13v2a3 3 0 0 1-3 3H3',loop);
  const noRepeat = doc.createElementNS('http://www.w3.org/2000/svg','path');
  noRepeat.setAttribute('d','M3 3l18 18');
  loop.querySelector('svg').append(noRepeat);
  const panel = create('div','flight-panel',tools);
  panel.id = intro ? 'entry-presentation' : 'home-presentation';
  toggle.setAttribute('aria-controls',panel.id);
  const choices = create('div','flight-row',panel);
  const film = button(choices,'film',() => { flightSave({scene:true,scene_engine:'street'}); flightCheckHD(); });
  const photo = button(choices,'photo',() => flightSave({scene:false,scene_engine:'ibiza-poster'}));
  const photos = create('div','flight-row',panel);
  const panorama = button(photos,'panorama',() => flightSave({flight_photo:'panorama'}));
  const toast = button(photos,'toast',() => flightSave({flight_photo:'toast'}));
  const controls = create('div','flight-controls',panel);
  function outputOn() {
    return prefs.flightSound === 'on' && audioState !== 'blocked' &&
      (prefs.flightMusic !== 'off' || prefs.flightEffects !== 'off');
  }
  function channel(key) {
    const enabled = outputOn();
    const patch = {flight_music:enabled && prefs.flightMusic !== 'off',
                   flight_effects:enabled && prefs.flightEffects !== 'off'};
    patch[key] = !patch[key];
    if (patch[key]) unlock();
    flightSave({...patch,flight_sound:patch.flight_music || patch.flight_effects});
  }
  const music = button(controls,'music',() => channel('flight_music'));
  const effects = button(controls,'effects',() => channel('flight_effects'));
  const play = button(controls,'play',() => {
    if (!video || video.paused || flightPosition.ended) start();
    else { flightPosition.hold = true; pauseMedia(); }
  });
  const quality = create('div','flight-row flight-quality',panel);
  const standard = button(quality,'standard',() => {
    flightHD.select = false;
    flightHD.error = '';
    flightSave({flight_hd:false});
  });
  const hd = button(quality,'hd',() => {
    if (!flightHD.installed) return flightInstall();
    flightHD.error = '';
    flightSave({flight_hd:true});
  });
  const fromFile = button(quality,'import',() => picker.click());
  const picker = create('input','flight-file',quality);
  picker.type = 'file';
  picker.accept = 'video/mp4,.mp4';
  picker.hidden = true;
  picker.addEventListener('change',() => {
    const file = picker.files[0];
    picker.value = '';
    if (file) flightInstall(file);
  },events);
  const save = create('a','flight-download',quality);
  save.href = FLIGHT_HD;
  save.download = 'DesMou-Sirtaki-Final.mp4';
  const status = create('span','flight-status',panel);
  status.setAttribute('role','status');

  let video = null, active = false, explicit = false, failed = false, waiting = false;
  let audioState = '', playBlocked = false, restore = 0, unsaved = false;
  const mixer = flightMixer(scope.signal, state => { audioState = state; labels(); });
  const picture = () => oceanPresentation(doc) === 'poster';
  const reduced = () => motion.matches && !explicit;
  const audible = () => active && !picture() && !reduced() && prefs.flightSound === 'on';
  function sync() {
    if (!audible() || waiting) return mixer.silence();
    mixer.sync(video,prefs.flightMusic !== 'off',prefs.flightEffects !== 'off');
  }
  function unlock() { mixer.prepare(true,sync); }
  function expand(open) {
    panel.hidden = !open;
    if (open && !picture()) flightCheckHD();
    toggle.setAttribute('aria-expanded',String(open));
    arrow.textContent = open ? '→' : '←';
  }
  function collapse() {
    if (panel.hidden) return false;
    expand(false);
    toggle.focus({preventScroll:true});
    return true;
  }
  expand(false);
  tools.addEventListener('keydown',e => {
    if (e.key === 'Escape' && collapse()) { e.stopPropagation(); e.preventDefault(); }
  },events);
  doc.addEventListener('pointerdown', e => { if (!tools.contains(e.target)) expand(false); },events);
  doc.addEventListener('focusin', e => { if (!tools.contains(e.target)) expand(false); },events);
  doc.addEventListener('dm-flight-unsaved',() => { unsaved = true; labels(); },events);
  function label(b,value,on) {
    if (b.textContent !== value) b.textContent = value;
    if (on !== undefined) b.setAttribute('aria-pressed',String(on));
  }
  function labels() {
    const photoMode = picture(), final = prefs.flightPhoto === 'toast';
    const name = text('Προβολή','Presentation');
    tools.setAttribute('aria-label',name);
    stop.setAttribute('aria-label',text('Διακοπή και προβολή τελευταίας εικόνας','Stop and show final frame'));
    label(film,text('Βίντεο','Video'),!photoMode);
    label(photo,text('Φωτογραφία','Photo'),photoMode);
    label(panorama,text('Πανόραμα Ίμπιζας','Ibiza panorama'),!final);
    label(toast,text('Πρόποση','Toast'),final);
    const selectedTitle = !photoMode ? film.textContent : final ? toast.textContent : text('Πανόραμα','Panorama');
    label(title,selectedTitle);
    toggle.setAttribute('aria-label', name + ' · ' + title.textContent);
    movieIcon.classList.toggle('selected',!photoMode);
    photoIcon.classList.toggle('selected',photoMode);
    photos.hidden = !photoMode;
    controls.hidden = photoMode;
    sound.hidden = loop.hidden = quality.hidden = photoMode;
    const on = outputOn(), repeat = prefs.flightLoop !== 'off', high = prefs.flightHd === 'on';
    function quick(b,name,pressed,hint) {
      b.setAttribute('aria-label',name);
      b.setAttribute('aria-pressed',String(pressed));
      b.title = hint;
    }
    quick(sound,text('Ήχος','Sound'),on,on ? text('Σίγαση','Mute') : text('Ενεργοποίηση ήχου','Enable sound'));
    speaker.setAttribute('d','M3 9h4l5-4v14l-5-4H3z ' + (on ?
      'M15.5 8a6 6 0 0 1 0 8 M18 5a10 10 0 0 1 0 14' : 'M16 9l6 6 M22 9l-6 6'));
    noRepeat.setAttribute('visibility',repeat ? 'hidden' : 'visible');
    quick(loop,text('Αυτόματη επανάληψη','Auto replay'),repeat,
      repeat ? text('Διακοπή στο τέλος','Stop at the end') : text('Αυτόματη επανάληψη','Repeat automatically'));
    label(music,text('Μουσική','Music'),on && prefs.flightMusic !== 'off');
    label(effects,text('Εφέ','Effects'),on && prefs.flightEffects !== 'off');
    label(standard,'720p',!high);
    label(hd,flightHD.busy ? '1080p…' : flightHD.installed || high ? '1080p' : text('Λήψη 1080p','Get 1080p'),high);
    hd.disabled = fromFile.disabled = flightHD.busy;
    label(fromFile,text('Από αρχείο…','Open file…'));
    label(save,text('Αποθήκευση MP4','Save MP4'));
    save.hidden = !flightHD.installed;
    fromFile.hidden = flightHD.installed;
    label(play,video && !video.paused && !flightPosition.ended ? text('Παύση','Pause') : text('Έναρξη','Play'));

    status.textContent = unsaved ? text('Η επιλογή δεν αποθηκεύτηκε.','Could not save this choice.') :
      photoMode ? '' : failed ? text('Αδυναμία φόρτωσης βίντεο.','Video unavailable.') :
      flightHD.busy ? text('Λήψη και έλεγχος 1080p…','Loading and verifying 1080p…') :
      flightHD.error === 'file' ? text('Επιλέξτε το αυθεντικό DesMou-Sirtaki-Final.mp4.','Select the original DesMou-Sirtaki-Final.mp4.') :
      flightHD.error ? text('Τα 1080p δεν είναι διαθέσιμα. Παραμένουν τα 720p.','1080p unavailable. Using 720p.') :
      prefs.flightSound === 'on' && audioState === 'error' ? text('Ο ήχος δεν φορτώθηκε.','Audio unavailable.') :
      playBlocked || reduced() ? text('Πατήστε Έναρξη για προβολή.','Press Play to watch.') : '';
    hd.title = text('1080p από GitHub Releases · 71,2 MB','1080p from GitHub Releases · 71.2 MB');
    if (!photoMode && !flightHD.installed && !high && !flightHD.busy && !flightHD.error) {
      status.textContent += (status.textContent ? ' ' : '') + hd.title;
    }
  }
  function frame() {
    const frozen = picture() || reduced() || failed || flightPosition.ended || playBlocked;
    const final = picture() ? prefs.flightPhoto === 'toast' : flightPosition.ended;
    const src = final ? FLIGHT_TOAST : OCEAN_DRIVE_MEDIA + 'ibiza-home.webp';
    if (still.getAttribute('src') !== src) still.src = src;
    stop.hidden = frozen || !active || !video || video.readyState < 2;
    host.classList.toggle('flight-finale',final || (!frozen && video?.currentTime >= 26.1));
    host.classList.toggle('flight-toast',final);
    host.classList.toggle('flight-still',frozen);
    if (!intro) host.classList.toggle('sky-wide',!frozen);
    video?.classList.toggle('is-playing',!frozen && video.readyState >= 2);
  }
  function pauseMedia() {
    mixer.silence();
    if (video) {
      if (!restore && video.readyState && !flightPosition.ended) flightPosition.seconds = video.currentTime;
      video.pause();
    }
    labels();
  }
  function mount() {
    const v = video = create('video','ocean-film-video flight-video',host);
    v.muted = v.defaultMuted = v.playsInline = true;
    v.preload = 'metadata';
    v.setAttribute('aria-hidden','true');
    restore = flightPosition.seconds;
    const base = OCEAN_DRIVE_MEDIA + 'ibiza-flight.';
    v.addEventListener('loadedmetadata',() => {
      if (restore && restore < v.duration) v.currentTime = restore;
      restore = 0;
    },events);
    v.addEventListener('loadeddata',frame,events);
    v.addEventListener('playing',() => {
      if (!active || picture() || reduced() || flightPosition.hold) return pauseMedia();
      waiting = playBlocked = false;
      frame(); ready(); sync(); labels();
    },events);
    for (const name of ['seeking','waiting','pause']) v.addEventListener(name,() => {
      waiting = true;
      mixer.silence();
      labels();
    },events);
    v.addEventListener('seeked',() => { waiting = false; sync(); frame(); },events);
    v.addEventListener('ended',finish,events);
    v.addEventListener('timeupdate',() => { sync(); frame(); },events);
    v.addEventListener('error',() => {
      if (v.getAttribute('src') === FLIGHT_HD) {
        if (!restore && v.currentTime > 0) flightPosition.seconds = restore = v.currentTime;
        flightHD.revision++;
        flightHD.installed = false;
        flightHD.error = 'decode';
        flightSave({flight_hd:false});
        return;
      }
      if (v.src.endsWith('.mp4') && v.canPlayType('video/webm; codecs="vp9"')) {
        v.src = base + 'webm'; update(); return;
      }
      failed = true; pauseMedia(); frame();
    },events);
    chooseSource();
  }
  function chooseSource() {
    const high = prefs.flightHd === 'on';
    if (video.hasAttribute('src') && (video.getAttribute('src') === FLIGHT_HD) === high) return;
    pauseMedia();
    restore = flightPosition.seconds;
    waiting = true;
    video.src = high ? FLIGHT_HD : OCEAN_DRIVE_MEDIA + 'ibiza-flight.' +
      (video.canPlayType('video/mp4; codecs="avc1.64001f"') ? 'mp4' : 'webm');
  }
  function start() {
    explicit = true;
    if (failed && video) {
      video.src = OCEAN_DRIVE_MEDIA + 'ibiza-flight.' + (video.canPlayType('video/mp4') ? 'mp4' : 'webm');
    }
    failed = playBlocked = flightPosition.hold = false;
    if (flightPosition.ended) {
      flightPosition.ended = false;
      restore = flightPosition.seconds = 0;
      if (video) video.currentTime = 0;
    }
    if (prefs.flightSound === 'on') unlock();
    update();
  }
  function update() {
    if (scope.signal.aborted) return;
    if (video) video.loop = prefs.flightLoop !== 'off';
    frame(); labels();
    if (!active || reduced() || picture() || failed || flightPosition.ended) return pauseMedia();
    if (!video) mount();
    else chooseSource();
    video.loop = prefs.flightLoop !== 'off';
    if (flightPosition.hold) return pauseMedia();
    if (audible()) mixer.prepare(false,sync);
    sync();
    if (video.paused && !playBlocked) video.play().catch(e => {
      if (scope.signal.aborted || e.name === 'AbortError') return;
      playBlocked = true; frame(); labels();
    });
  }
  function pause(on) { active = !on && !doc.hidden; update(); }
  doc.addEventListener('dm-flight-options',update,events);
  doc.addEventListener('dm-flight-hd',labels,events);
  motion.addEventListener('change',() => { explicit = false; update(); },events);
  if (intro) doc.addEventListener('visibilitychange',() => pause(host.classList.contains('dm-out')),events);
  update();
  return {flight:true, update, pause, collapse, stop() {
    active = false;
    pauseMedia();
    scope.abort();
    if (video) { video.removeAttribute('src'); video.load(); video.remove(); }
    if (intro) still.remove();
    stop.remove();
    tools.remove();
    host.classList.remove('flight-finale','flight-still','flight-toast');
  }};
}
