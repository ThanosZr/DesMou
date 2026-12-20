// Entry and Home each own a short-lived player. A saved preference cannot start it.
function oceanFlightMount(host, intro, ready) {
  const doc = host.ownerDocument;
  const el = doc.documentElement.lang === 'el' || location.hash.endsWith(':el');
  const lifetime = new AbortController();
  const options = {signal: lifetime.signal};
  let movie = null;
  const poster = host.querySelector(intro ? '.dm-scene' : '.sky-ibiza-photo');
  host.classList.add('ff-host');
  if (poster) {
    poster.classList.add('ff-poster');
    if (poster.complete && poster.naturalWidth) ready();
    else poster.addEventListener('load', ready, {once:true, ...options});
  } else ready();
  function add(tag, name, parent, label) {
    const node = doc.createElement(tag);
    node.className = name;
    if (tag === 'button') node.type = 'button';
    if (label) node.textContent = label;
    parent.append(node);
    return node;
  }
  const tools = add('div', 'flight-tools ff-tools', host);
  const toggle = add('button', 'ff-toggle', tools, el ? 'Προβολή' : 'View');
  const menu = add('div', 'ff-menu', tools);
  menu.id = intro ? 'ff-entry' : 'ff-home';
  toggle.setAttribute('aria-controls', menu.id);
  const still = add('button', 'ff-still', menu, el ? 'Φωτογραφία' : 'Photo');
  const play = add('button', 'ff-play', menu, el ? 'Μία θέση' : 'A Seat');
  add('small', 'ff-hd', play, '1080p');
  const loop = add('button', 'ff-loop', menu, el ? 'Επανάληψη' : 'Repeat');
  loop.setAttribute('aria-pressed', 'false');
  const back = add('button', 'flight-stop ff-back', host, '×');
  back.title = el ? 'Επιστροφή στη φωτογραφία' : 'Back to photo';
  back.setAttribute('aria-label', back.title);
  const notice = add('div', 'ff-notice', host);
  notice.setAttribute('role','status');
  function state() {
    host.classList.toggle('ff-playing', !!movie);
    still.setAttribute('aria-pressed', String(!movie));
    play.setAttribute('aria-pressed', String(!!movie));
    back.hidden = !movie;
    loop.hidden = !movie;
  }
  function expand(on) {
    menu.hidden = !on;
    toggle.setAttribute('aria-expanded', String(on));
  }
  function collapse() {
    if (menu.hidden) return false;
    expand(false);
    toggle.focus({preventScroll:true});
    return true;
  }
  function photo() {
    const old = movie;
    movie = null;
    if (old) {
      old.pause();
      old.removeAttribute('src');
      old.load();
      old.remove();
    }
    notice.textContent = '';
    state();
  }
  function start() {
    collapse();
    if (!movie) {
      notice.textContent = '';
      const v = movie = add('video', 'ff-video', host);
      v.playsInline = true;
      v.controls = true;
      v.loop = loop.getAttribute('aria-pressed') === 'true';
      v.setAttribute('aria-label', el ? 'Μία θέση' : 'A Seat');
      v.addEventListener('ended', () => { if (movie === v) photo(); });
      v.addEventListener('error', () => {
        if (movie !== v) return;
        photo();
        notice.textContent = el ? 'Η αναπαραγωγή απέτυχε. Έλεγξε την εξαγωγή του ZIP.' : 'Playback failed. Check ZIP extraction.';
      });
      v.src = OCEAN_DRIVE_MEDIA + 'Mia-Thesi-Final-1080p.mp4';
      state();
    }
    const current = movie;
    current.play().catch(() => { if (current === movie) current.focus({preventScroll:true}); });
  }
  toggle.addEventListener('click', () => expand(menu.hidden));
  still.addEventListener('click', () => { collapse(); photo(); });
  play.addEventListener('click', start);
  back.addEventListener('click', () => { photo(); toggle.focus({preventScroll:true}); });
  loop.addEventListener('click', () => {
    if (movie) {
      movie.loop = !movie.loop;
      loop.setAttribute('aria-pressed', String(movie.loop));
    }
  });
  doc.addEventListener('pointerdown', e => { if (!tools.contains(e.target)) expand(false); }, options);
  tools.addEventListener('keydown', e => { if (e.key === 'Escape' && collapse()) e.stopPropagation(); });
  doc.addEventListener('visibilitychange', () => { if (doc.hidden) movie?.pause(); }, options);
  expand(false);
  state();
  return {
    flight:true, collapse, update:state,
    pause(value) { if (value) movie?.pause(); },
    stop() {
      lifetime.abort();
      photo();
      tools.remove(); back.remove(); notice.remove();
      poster?.classList.remove('ff-poster');
      host.classList.remove('ff-host');
    }
  };
}
