'use strict';

const OCEAN_DRIVE_MEDIA = '/ocean-drive/media/';

function oceanPresentation(doc = document) {
  const { scene, sceneEngine } = doc.documentElement.dataset;
  if (sceneEngine === 'classic' || sceneEngine === 'film' || sceneEngine === 'still') return sceneEngine;
  return scene === 'on' && sceneEngine === 'new' ? 'new' : 'street';
}

function oceanWanted(doc) {
  if (!doc?.documentElement) return false;
  const mode = oceanPresentation(doc);
  return mode === 'street' || mode === 'classic' || mode === 'new';
}

function oceanSceneSelection(workspace) {
  const choice = workspace.scene_engine;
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
  if (choice === 'classic-scene') root.dataset.sceneEngine = 'classic';
  if (choice === 'photo-film') root.dataset.sceneEngine = 'film';
  if (choice === 'still') root.dataset.sceneEngine = 'still';
  if (choice === 'deprecated-procedural') {
    root.dataset.scene = 'on';
    root.dataset.sceneEngine = 'new';
    if (workspace.scene_quality !== 'auto') root.dataset.sceneQuality = workspace.scene_quality;
  }
  if (previous !== oceanPresentation()) document.dispatchEvent(new Event('dm-ocean-settings'));
}

function oceanStreetMount(host, { statusHost = host, onReady, onFallback } = {}) {
  const doc = host.ownerDocument;
  const greek = doc.documentElement.lang === 'el' || location.hash.endsWith(':el');
  const label = greek ? 'Φόρτωση της 7th Street' : 'Loading 7th Street';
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
      ? (greek ? '7th Street · Εγκατάσταση 3D από «Οδήγηση στο Ocean Drive»' : '7th Street · Install 3D from Drive Ocean Drive')
      : (greek ? 'Το animation της 7th Street δεν άνοιξε.' : 'The 7th Street animation could not start.');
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
        signal, background: true, isPaused: () => paused,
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
