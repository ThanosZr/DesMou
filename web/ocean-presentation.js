'use strict';

const OCEAN_DRIVE_MEDIA = '/ocean-drive/media/';

function oceanPresentation(doc = document) {
  const { scene, sceneEngine } = doc.documentElement.dataset;
  if (sceneEngine === 'film' || sceneEngine === 'still') return sceneEngine;
  return scene === 'on' && sceneEngine === 'new' ? 'new' : 'classic';
}

function oceanWanted(doc) {
  if (!doc?.documentElement) return false;
  const mode = oceanPresentation(doc);
  return mode === 'classic' || mode === 'new';
}

function oceanSceneSelection(workspace) {
  const choice = workspace.scene_engine;
  if (choice === 'photo-film' || choice === 'still') return choice;
  if (choice === 'deprecated-procedural' && workspace.scene) return choice;
  return 'classic';
}

function oceanApplyPresentation(workspace) {
  const root = document.documentElement;
  const previous = oceanPresentation();
  const choice = oceanSceneSelection(workspace);
  delete root.dataset.scene;
  delete root.dataset.sceneEngine;
  delete root.dataset.sceneQuality;
  if (choice === 'photo-film') root.dataset.sceneEngine = 'film';
  if (choice === 'still') root.dataset.sceneEngine = 'still';
  if (choice === 'deprecated-procedural') {
    root.dataset.scene = 'on';
    root.dataset.sceneEngine = 'new';
    if (workspace.scene_quality !== 'auto') root.dataset.sceneQuality = workspace.scene_quality;
  }
  if (previous !== oceanPresentation()) document.dispatchEvent(new Event('dm-ocean-settings'));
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
