'use strict';

const OCEAN_DRIVE_MEDIA = '/ocean-drive/media/';

function oceanPresentation(doc = document) {
  const { scene, sceneEngine } = doc.documentElement.dataset;
  if (sceneEngine === 'poster' || sceneEngine === 'miami') return sceneEngine;
  if (sceneEngine === 'classic' || sceneEngine === 'film' || sceneEngine === 'still') return sceneEngine;
  return scene === 'on' && sceneEngine === 'new' ? 'new' : 'street';
}

function oceanWanted(doc) {
  if (!doc?.documentElement) return false;
  const mode = oceanPresentation(doc);
  return mode === 'miami' || mode === 'classic' || mode === 'new';
}

function oceanSceneSelection(workspace) {
  const choice = workspace.scene_engine;
  if (choice === 'ibiza-poster' || choice === 'miami-3d') return choice;
  if (choice === 'classic-scene' || choice === 'photo-film' || choice === 'still') return choice;
  if (choice === 'deprecated-procedural' && workspace.scene) return choice;
  return 'street';
}

function oceanApplyPresentation(workspace) {
  const root = document.documentElement;
  const previous = oceanPresentation();
  const choice = oceanSceneSelection(workspace);
  delete root.dataset.scene;
  delete root.dataset.sceneEngine;
  delete root.dataset.sceneQuality;
  root.dataset.flightLoop = workspace.flight_loop === false ? 'off' : 'on';
  root.dataset.flightMusic = workspace.flight_music ? 'on' : 'off';
  root.dataset.flightSound = workspace.flight_sound ? 'on' : 'off';
  root.dataset.flightEffects = workspace.flight_effects === false ? 'off' : 'on';
  root.dataset.flightPhoto = workspace.home_photo === 'toast' ? 'toast' : 'panorama';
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
  document.dispatchEvent(new Event('dm-sirtaki-preferences'));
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

// D476. The film and its score are local media. Only the visible player owns audio.
// Start silently. Browser autoplay policy may require a gesture for the saved score.
function oceanFlightMount(host, intro, ready) {
  const doc = host.ownerDocument;
  const root = doc.documentElement;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const scope = new AbortController();
  const events = { signal: scope.signal };
  const still = oceanPresentation() === 'poster';
  const image = intro ? doc.createElement('img') : null;
  if (image) {
    image.className = 'ocean-film-poster ibiza-panorama';
    image.alt = '';
    image.src = OCEAN_DRIVE_MEDIA + 'ibiza-home.webp';
    image.addEventListener('load', ready, events);
    host.prepend(image);
  }
  let video = null, score = null, tools = null, hold = false, blocked = false;
  let active = false, failed = false, music = false, effects = false;
  let playButton, musicButton, loopButton, effectsButton;
  const greek = () => root.lang === 'el' || (intro && (location.hash.endsWith(':el') || (typeof lang === 'string' && lang === 'el')));
  const text = (el, en) => greek() ? el : en;
  function refresh() {
    if (!tools || !video) return;
    const play = video.ended ? text('Ξανά', 'Replay') : hold || video.paused ? text('Έναρξη', 'Play') : text('Παύση', 'Pause');
    tools.setAttribute('aria-label', text('Πτήση στην Ίμπιζα','Ibiza flight'));
    playButton.textContent = play;
    playButton.setAttribute('aria-label', play);
    playButton.title = play;
    playButton.dataset.symbol = video.ended ? '\u21ba' : hold || video.paused ? '\u25b6' : '\u2016';
    for (const [b, label, on] of [[musicButton, text('Μουσική','Music'), music],
      [effectsButton, text('Εφέ','Effects'), effects], [loopButton, text('Επανάληψη','Loop'), video.loop]]) {
      b.setAttribute('aria-pressed', String(on));
      b.textContent = label;
      b.setAttribute('aria-label',label);
      b.title = label + ' · ' + (on ? text('Ενεργό','On') : text('Ανενεργό','Off'));
    }
    host.classList.toggle('flight-finale', video.currentTime >= 26.1);
  }
  function save(key, value) {
    if (typeof settingsWorkspaceSave === 'function') settingsWorkspaceSave({[key]:value});
  }
  function sync(force) {
    if (!score || !music || !video || !active || video.paused || video.ended || video.seeking || video.readyState < 3) return;
    if (force || Math.abs(score.currentTime - video.currentTime) > .16) score.currentTime = video.currentTime;
    if (score.paused) score.play().catch(error => {
      if (error.name === 'AbortError' || !score || !music) return;
      blocked = true;
      music = false;
      refresh();
    });
  }
  function soundtrack(enabled) {
    music = enabled;
    if (music) {
      if (!score) {
        score = doc.createElement('audio');
        const ext = score.canPlayType('audio/mp4; codecs="mp4a.40.2"') ? 'm4a' : 'ogg';
        score.src = OCEAN_DRIVE_MEDIA + 'ibiza-score.' + ext;
        score.addEventListener('loadedmetadata', () => sync(true), events);
        score.addEventListener('error', () => { music = false; musicButton.disabled = true; refresh(); }, events);
      }
      sync(true);
    } else score?.pause();
    refresh();
  }
  function resume() {
    if (!active || hold || !video || video.ended || !video.paused) return;
    video.play().catch(error => {
      if (error.name !== 'AbortError' && video && video.paused) refresh();
    });
  }
  function button(id, fn) {
    const b = doc.createElement('button');
    b.type = 'button';
    b.dataset.symbol = {music:'\u266b', effects:'\u224b', loop:'\u21bb'}[id] || '';
    b.className = 'flight-' + id;
    b.addEventListener('click', fn, events);
    tools.append(b);
    return b;
  }
  function mount() {
    video = doc.createElement('video');
    video.className = 'ocean-film-video flight-video';
    video.muted = video.defaultMuted = video.playsInline = true;
    video.loop = root.dataset.flightLoop !== 'off';
    video.setAttribute('aria-hidden','true');
    video.preload = 'none';
    tools = doc.createElement('div');
    tools.className = 'flight-tools';
    tools.setAttribute('role','group');
    playButton = button('play', () => {
      hold = !video.paused && !video.ended;
      if (hold) video.pause();
      else {
        if (video.ended) video.currentTime = 0;
        resume();
      }
      refresh();
    });
    musicButton = button('music', () => {
      blocked = false;
      root.dataset.flightMusic = music ? 'off' : 'on';
      soundtrack(!music);
      save('flight_music', music);
    });
    effectsButton = button('effects', () => {
      effects = !effects;
      video.muted = !effects;
      refresh();
    });
    loopButton = button('loop', () => {
      video.loop = !video.loop;
      root.dataset.flightLoop = video.loop ? 'on' : 'off';
      save('flight_loop', video.loop);
      refresh();
    });
    video.addEventListener('playing', () => {
      if (!active || hold) { video.pause(); return; }
      video.classList.add('is-playing');
      ready();
      if (!music && !blocked && root.dataset.flightMusic === 'on') soundtrack(true);
      else sync(true);
      refresh();
    }, events);
    for (const name of ['pause','waiting','seeking','ended']) {
      video.addEventListener(name, () => { score?.pause(); refresh(); }, events);
    }
    video.addEventListener('timeupdate', () => { sync(false); refresh(); }, events);
    const mp4 = video.canPlayType('video/mp4; codecs="avc1.64001f, mp4a.40.2"');
    const base = OCEAN_DRIVE_MEDIA + 'ibiza-flight.';
    video.addEventListener('error', () => {
      if (video.src.endsWith('.mp4') && video.canPlayType('video/webm; codecs="vp9, opus"')) {
        video.src = base + 'webm';
        resume();
        return;
      }
      failed = true;
      score?.pause();
      tools.remove();
      video.remove();
      host.classList.remove('flight-finale');
    }, events);
    video.src = base + (mp4 ? 'mp4' : 'webm');
    host.append(video, tools);
    refresh();
  }
  function pause(on) {
    active = !on && !doc.hidden && !motion.matches && !still && !failed && !scope.signal.aborted;
    if (tools) tools.hidden = motion.matches;
    if (!active) {
      score?.pause();
      video?.pause();
      if (motion.matches) {
        video?.classList.remove('is-playing');
        host.classList.remove('flight-finale');
      }
      return;
    }
    if (!video) mount();
    video.loop = root.dataset.flightLoop !== 'off';
    if (video.readyState >= 2 && (video.ended || hold)) video.classList.add('is-playing');
    refresh();
    resume();
  }
  doc.addEventListener('dm-ocean-settings', refresh, events);
  if (intro) {
    const update = () => pause(!!host.classList.contains('dm-out'));
    doc.addEventListener('visibilitychange', update, events);
    motion.addEventListener('change', update, events);
  }
  return { pause, stop() {
    scope.abort();
    active = false;
    for (const media of [score, video]) {
      if (!media) continue;
      media.pause();
      media.removeAttribute('src');
      media.load();
      media.remove();
    }
    score = video = null;
    tools?.remove();
    image?.remove();
    host.classList.remove('flight-finale');
  } };
}
