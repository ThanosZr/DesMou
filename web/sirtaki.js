'use strict';
/* DesMou 0.53: approved Brisa – Sirtaki presentation.  No film production in this module.
 * Video and separately encoded soundtrack stems are local, on the same origin.  The
 * original 1080p master is never a runtime asset and the video element stays muted.
 * UI choices are saved through the existing revision-guarded workspace settings API.
 */
const SIRTAKI_MEDIA = '/ocean-drive/media/';
const SIRTAKI_PHOTOS = Object.freeze({
  panorama: SIRTAKI_MEDIA + 'ibiza-home.webp',
  toast: SIRTAKI_MEDIA + 'sirtaki-frame-0719.webp',
});
function sirtakiCurrent(doc = document) {
  const root = doc.documentElement;
  return {
    mode: root.dataset.sceneEngine === 'poster' ? 'photo' : 'video',
    photo: root.dataset.flightPhoto === 'toast' ? 'toast' : 'panorama',
    sound: root.dataset.flightSound === 'on',
    music: root.dataset.flightMusic === 'on',
    effects: root.dataset.flightEffects !== 'off',
    loop: root.dataset.flightLoop !== 'off',
  };
}
function sirtakiApplyChoice(patch) {
  const root = document.documentElement;
  const saved = (typeof settingsValue !== 'undefined' && settingsValue?.workspace) || {};
  const live = sirtakiCurrent(document);
  const current = { ...saved,
    scene_engine: live.mode === 'photo' ? 'ibiza-poster' : 'street',
    home_photo: live.photo,
    flight_sound: live.sound,
    flight_music: live.music,
    flight_effects: live.effects,
    flight_loop: live.loop,
  };
  const next = { ...current, ...patch };
  // Immediate response, even when the persistent settings request is still in flight.
  if (typeof oceanApplyPresentation === 'function') oceanApplyPresentation(next);
  else {
    root.dataset.sceneEngine = next.scene_engine === 'ibiza-poster' ? 'poster' : 'street';
    root.dataset.flightPhoto = next.home_photo;
    root.dataset.flightSound = next.flight_sound ? 'on' : 'off';
    root.dataset.flightMusic = next.flight_music ? 'on' : 'off';
    root.dataset.flightEffects = next.flight_effects ? 'on' : 'off';
    root.dataset.flightLoop = next.flight_loop ? 'on' : 'off';
  }
  document.dispatchEvent(new Event('dm-sirtaki-preferences'));
  if (typeof settingsWorkspaceSave === 'function') settingsWorkspaceSave(patch);
}
function oceanSirtakiMount(host, intro = false, onReady = () => {}) {
  const doc = host.ownerDocument, root = doc.documentElement;
  const lifetime = new AbortController(), { signal } = lifetime;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const word = (el, en) => (root.lang === 'el' || location.hash.endsWith(':el')) ? el : en;
  const image = doc.createElement('img');
  image.className = 'sirtaki-image'; image.alt = ''; image.draggable = false;
  image.decoding = 'async'; image.src = SIRTAKI_PHOTOS.panorama;
  image.addEventListener('load', onReady, { signal });
  host.append(image);

  const controls = doc.createElement('div');
  controls.className = 'sirtaki-controls'; controls.setAttribute('role', 'group');
  const heading = doc.createElement('div');
  heading.className = 'sirtaki-quick';
  const panel = doc.createElement('section');
  panel.className = 'sirtaki-panel'; panel.hidden = true;
  panel.id = 'sirtaki-panel-' + (intro ? 'entry' : 'home');
  panel.setAttribute('aria-label', word('Επιλογές προβολής', 'Presentation choices'));
  const arrow = doc.createElement('button');
  arrow.type = 'button'; arrow.className = 'sirtaki-arrow';
  arrow.setAttribute('aria-controls', panel.id); arrow.setAttribute('aria-expanded', 'false');
  const modeVideo = make('sirtaki-mode', '▶', () => change({ scene_engine: 'street', scene: true }));
  const modePhoto = make('sirtaki-mode', '▧', () => change({ scene_engine: 'ibiza-poster', scene: false }));
  heading.append(modeVideo, modePhoto, arrow);
  controls.append(heading, panel);
  host.append(controls);

  const title = doc.createElement('p'); title.className = 'sirtaki-title';
  const options = doc.createElement('div'); options.className = 'sirtaki-options';
  const chooseVideo = make('sirtaki-option', '▶', () => change({ scene_engine:'street',scene:true }));
  const choosePhoto = make('sirtaki-option', '▧', () => change({ scene_engine:'ibiza-poster',scene:false }));
  const panorama = make('sirtaki-option', '▤', () => change({ home_photo: 'panorama', scene_engine:'ibiza-poster',scene:false }));
  const toast = make('sirtaki-option', '◫', () => change({ home_photo: 'toast', scene_engine:'ibiza-poster',scene:false }));
  const separator = doc.createElement('hr');
  const buttons = doc.createElement('div'); buttons.className = 'sirtaki-options';
  const sound = make('sirtaki-option', '◖)', () => toggle('flight_sound', 'sound'));
  const music = make('sirtaki-option', '♫', () => toggle('flight_music', 'music'));
  const effects = make('sirtaki-option', '≋', () => toggle('flight_effects', 'effects'));
  const play = make('sirtaki-option', '⏯', () => playPause());
  const replay = make('sirtaki-option', '↺', () => restart());
  const loop = make('sirtaki-option', '⟳', () => toggle('flight_loop', 'loop'));
  const status = doc.createElement('p'); status.className='sirtaki-status'; status.setAttribute('role', 'status');
  options.append(chooseVideo, choosePhoto, panorama, toast);
  buttons.append(sound, music, effects, play, replay, loop);
  panel.append(title, options, separator, buttons, status);
  let video = null, audioMusic = null, audioEffects = null;
  let current = null, active = false, hold = false, blocked = false, failed = false;
  

  function make(cls, icon, onclick) {
    const b = doc.createElement('button'); b.type = 'button'; b.className = cls;
    const ico = doc.createElement('span'); ico.className = 'sirtaki-symbol'; ico.setAttribute('aria-hidden', 'true'); ico.textContent = icon;
    const label = doc.createElement('span'); label.className = 'sirtaki-label';
    b.append(ico, label); b.addEventListener('click', onclick, { signal }); return b;
  }
  function button(b, label, on) {
    b.querySelector('.sirtaki-label').textContent = label;
    b.setAttribute('aria-label', label);
    b.title = label;
    if (typeof on === 'boolean') b.setAttribute('aria-pressed', String(on));
  }
  function announce(message) { status.textContent = message || ''; }
  function closePanel() { panel.hidden = true; arrow.setAttribute('aria-expanded','false'); arrow.textContent = '←'; }
  arrow.addEventListener('click', () => {
    panel.hidden = !panel.hidden;
    arrow.setAttribute('aria-expanded', String(!panel.hidden));
    arrow.textContent = panel.hidden ? '←' : '→';
    if (!panel.hidden) title.focus?.();
  }, { signal });
  controls.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !panel.hidden) {
      event.stopPropagation(); event.preventDefault(); closePanel(); arrow.focus();
    }
  }, { signal });
  doc.addEventListener('pointerdown', (event) => {
    if (!panel.hidden && !controls.contains(event.target)) closePanel();
  }, { signal });
  function change(patch) { sirtakiApplyChoice(patch); }
  function toggle(key, name) {
    const state = sirtakiCurrent(doc);
    change({ [key]: !state[name] });
    if (name === 'sound' && !state.sound) { blocked = false; synchronise(true); }  // a gesture may unlock audio
  }
  function sourceFor(track) {
    const probe = doc.createElement('audio');
    const ext = probe.canPlayType('audio/mp4; codecs="mp4a.40.2"') ? 'm4a' : 'ogg';
    return SIRTAKI_MEDIA + 'sirtaki-' + track + '.' + ext;
  }
  function stem(which) {
    const key = which === 'music' ? 'audioMusic' : 'audioEffects';
    let el = which === 'music' ? audioMusic : audioEffects;
    if (el) return el;
    el = doc.createElement('audio'); el.preload = 'metadata'; el.src = sourceFor(which); el.load();
    el.addEventListener('error', () => announce(word('Το κανάλι ήχου δεν είναι διαθέσιμο.', 'Audio channel unavailable.')), { signal });
    el.addEventListener('loadedmetadata', () => synchronise(true), { signal });
    if (key === 'audioMusic') audioMusic = el; else audioEffects = el;
    return el;
  }
  function pauseAudio() { audioMusic?.pause(); audioEffects?.pause(); }
  function synchronise(force = false) {
    if (!video || !current || !active || blocked || current.mode !== 'video' || !current.sound ||
        hold || video.paused || video.ended || video.seeking || video.readyState < 2) { pauseAudio(); return; }
    for (const [which, enabled, existing] of [['music',current.music,audioMusic],['effects',current.effects,audioEffects]]) {
      if (!enabled) { existing?.pause(); continue; }
      const a = stem(which);
      if (a.readyState < 1) continue;
      if (force || Math.abs(a.currentTime - video.currentTime) > .14) {
        try { a.currentTime = video.currentTime; } catch { /* metadata still loading */ }
      }
      if (a.paused) a.play().catch(err => {
        if (signal.aborted || err?.name === 'AbortError') return;
        blocked = true; pauseAudio();
        announce(word('Ο ήχος χρειάζεται ενέργεια του χρήστη.', 'Audio requires a user gesture.'));
      });
    }
  }
  function createVideo() {
    if (video || failed) return;
    const v = doc.createElement('video'); v.className='sirtaki-video';
    v.muted = v.defaultMuted = v.playsInline = true; v.preload = 'metadata';
    v.setAttribute('aria-hidden','true'); v.loop = sirtakiCurrent(doc).loop;
    const mp4 = v.canPlayType('video/mp4; codecs="avc1.64001f"');
    v.src = SIRTAKI_MEDIA + 'sirtaki-final.' + (mp4 ? 'mp4' : 'webm');
    v.addEventListener('error', () => {
      if (v.src.endsWith('.mp4') && v.canPlayType('video/webm; codecs="vp9"')) {
        v.src = SIRTAKI_MEDIA + 'sirtaki-final.webm'; resume(); return;
      }
      failed = true; pauseAudio(); announce(word('Η φωτογραφία παραμένει διαθέσιμη.', 'Photo fallback remains available.'));
      v.remove(); video = null;
    }, { signal });
    v.addEventListener('playing', () => {
      if (!active || hold || current?.mode !== 'video') { v.pause(); return; }
      v.classList.add('is-playing'); onReady();
      synchronise(true); refresh();
    }, { signal });
    for (const ev of ['pause','waiting','seeking','ended']) v.addEventListener(ev, () => { pauseAudio(); refresh(); }, { signal });
    for (const ev of ['seeked','timeupdate','playing']) v.addEventListener(ev, () => {
      synchronise(ev==='seeked');
      host.classList.toggle('flight-finale', v.currentTime >= 26.1 && current?.mode === 'video');
      if (ev !== 'timeupdate') refresh();
    }, { signal });
    image.after(v); video = v;
  }
  function resume() {
    if (!active || hold || current?.mode !== 'video' || failed || signal.aborted || doc.hidden || motion.matches) return;
    if (!video) createVideo();
    if (!video || (!video.paused && !video.ended)) return;
    if (video.ended) return; // the final frame stays until Replay
    video.play().catch(err => {
      if (err?.name !== 'AbortError') announce(word('Πάτησε Αναπαραγωγή για την έναρξη.', 'Press Play to start.'));
      refresh();
    });
  }
  function playPause() {
    if (current?.mode !== 'video') return;
    blocked = false;
    if (!video) createVideo();
    if (!video) return;
    if (video.ended) { restart(); return; }
    if (!video.paused && !hold) { hold=true; video.pause(); }
    else { hold=false; active=true; resume(); }
    refresh();
  }
  function restart() {
    if (current?.mode !== 'video') return;
    blocked = false;
    if (!video) createVideo();
    if (!video) return;
    hold=false; active=true; pauseAudio(); video.currentTime=0; resume(); refresh();
  }
  function refresh() {
    if (signal.aborted) return;
    const next = sirtakiCurrent(doc);
    const was = current; current = next;
    const isVideo = next.mode === 'video';
    host.dataset.sirtakiMode = next.mode;
    host.dataset.sirtakiPhoto = next.photo;
    const src = isVideo ? SIRTAKI_PHOTOS.panorama : SIRTAKI_PHOTOS[next.photo];
    // The panorama is a safe loading fallback; loop-off preserves the film's final frame.
    if (image.src !== new URL(src,doc.baseURI).href) image.src = src;
    image.classList.toggle('sirtaki-panorama', !isVideo && next.photo === 'panorama');
    host.classList.toggle('sirtaki-toast', !isVideo && next.photo === 'toast');
    if (video) video.loop = next.loop;
    button(modeVideo,word('Βίντεο','Video'),isVideo);
    button(modePhoto,word('Φωτογραφία','Photo'),!isVideo);
    button(chooseVideo,word('Βίντεο','Video'),isVideo);
    button(choosePhoto,word('Φωτογραφία','Photo'),!isVideo);
    button(panorama,word('Πανόραμα Ίμπιζας','Ibiza panorama'),!isVideo&&next.photo==='panorama');
    button(toast,word('Πρόποση · τελικό Full HD καρέ','Toast · final Full HD frame'),!isVideo&&next.photo==='toast');
    button(sound,word('Γενικός ήχος','Master sound'),next.sound);
    button(music,word('Μουσική','Music'),next.music);
    button(effects,word('Εφέ','Effects'),next.effects);
    button(loop,word('Αυτόματη επανάληψη','Auto repeat'),next.loop);
    button(play,video?.ended ? word('Ξανά','Replay') : (hold||video?.paused ? word('Αναπαραγωγή','Play') : word('Παύση','Pause')));
    button(replay,word('Ξανά από την αρχή','Replay from start'));
    title.textContent = word('Εμφάνιση · Βίντεο ή φωτογραφία','Display · Video or photo');
    arrow.setAttribute('aria-label',panel.hidden?word('Άνοιγμα επιλογών προς τα αριστερά','Open options to the left'):
      word('Κλείσιμο επιλογών','Close options'));
    controls.setAttribute('aria-label',word('Ρυθμίσεις Εισόδου και Αρχικής','Entry and Home settings'));
    buttons.hidden = !isVideo;
    if (!isVideo) {
      video?.pause(); video?.classList.remove('is-playing'); pauseAudio();
      host.classList.remove('flight-finale');
    } else if (active && !hold && (was?.mode !== 'video' || !video?.paused)) resume();
    if (isVideo) synchronise(false);
  }
  function pause(on) {
    active = !on && !signal.aborted;
    if (!active || doc.hidden || motion.matches || sirtakiCurrent(doc).mode !== 'video') {
      video?.pause(); pauseAudio();
    } else resume();
    refresh();
  }
  doc.addEventListener('dm-ocean-settings', refresh, { signal });
  doc.addEventListener('dm-sirtaki-preferences', refresh, { signal });
  // Visibility/reduced-motion are temporary suppressions, not a saved user pause.
  doc.addEventListener('visibilitychange', () => {
    if (doc.hidden) { video?.pause(); pauseAudio(); }
    else if (active && !hold) resume();
    refresh();
  }, { signal });
  motion.addEventListener('change', () => {
    if (motion.matches) { video?.pause(); pauseAudio(); }
    else if (active && !hold) resume();
    refresh();
  }, { signal });
  refresh(); closePanel();
  return { pause, refresh, stop() {
    lifetime.abort(); active = false; pauseAudio();
    for (const el of [video,audioMusic,audioEffects]) if (el) {
      el.pause(); el.removeAttribute('src'); el.load(); el.remove();
    }
    host.classList.remove('flight-finale','sirtaki-toast');
    delete host.dataset.sirtakiMode; delete host.dataset.sirtakiPhoto;
    controls.remove(); image.remove();
  } };
}