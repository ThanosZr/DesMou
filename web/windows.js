"use strict";
// D064 separate windows. A view placed in a separate OS window moves into an auxiliary
// same-origin document (/viewhost.html, opened by window.open from a user gesture). The aux
// page holds no credential and no application state: this realm keeps the views, their
// listeners, requests and unsaved work, and only adopts their DOM into that document.
// One engine, one browser process tree, no polling and no child session protocol.
// The earlier separate-Chromium host (NativeApp) stays available behind the launcher
// flag DESMOU_NATIVE_WINDOWS=1 until the new path passes physical desktop acceptance.
const windowRecords = new Map(), // legacy native child windows (flag only), by view id
  windowHints = new Map(), // runtime geometry hints (v3 migration, legacy native path)
  windowLimit = 4;
const auxHosts = new Map(), // window group id -> auxiliary window host
  auxOrigins = new WeakMap(), // Window -> last measured screen origin of its viewport
  // Why separate windows did not open, by cause (in memory only, no URLs or content):
  // "blocked" = window.open returned no window (popup blocking), "load_timeout" = the window
  // was created but its document did not report ready in time.
  auxFailures = { blocked: 0, load_timeout: 0, last: null, ready_fallback: 0, last_fallback: null };
// While a window opens, this realm checks the same-origin document itself (bounded: every
// AUX_CHECK_MS until AUX_LOAD_MS), so readiness does not depend only on the page's ping.
const AUX_CHECK_MS = 200,
  AUX_LOAD_MS = 10000;
let auxOrder = [], // focus recency, most recent first
  auxMeasure = null; // last detach/attach timing sample (OPT-030 instrumentation)
let windowClosing = false,
  childView = null,
  childKey = null,
  childTimer = null,
  childLast = null,
  childReturning = false;
// USER D257: where DesMou runs ('app': a Chromium app window, 'window': DesMou's own window with the
// system web view, which opens no other windows, 'tab': a browser tab), from the ready reply.
let appHost = "app";
let windowNative = false,
  nativePolling = false,
  nativeDrag = null,
  nativeFocus = 0,
  nativeWrites = null,
  nativeErrors = 0,
  nativeChildPolling = false;
const windowWords = {
  en: {
    menu: "Windows / open views",
    detach: "Open in separate window",
    dock: "Return to default position",
    focus: "Focus",
    saved: "Reopen saved window",
    opening: "Opening",
    floating: "Separate window",
    savedWindow: "Separate window (saved, not open)",
    inApp: "In-app window",
    tab: "Tab",
    hidden: "Hidden tab",
    failed: "Window unavailable; view retained in dock",
    loadFailed: "Window did not load; view returned to its default position",
    returnFirst: "Return separate windows to dock before replacing the layout",
    limit: "Four separate windows maximum",
    waiting: "Waiting for main workspace",
    closed: "Main workspace unavailable",
    returning: "Returning to dock",
    returned: "View returned to its default position",
    returnSlow: "Window has not acknowledged return; view remains separate. Retry or close it normally.",
    screenHint: "Opened beside the workspace: move it to the second screen. Automatic placement needs the browser's window-management permission.",
    main: "Main window",
    area: "Docked",
  },
  el: {
    menu: "Παράθυρα / ανοιχτές προβολές",
    detach: "Άνοιγμα σε ξεχωριστό παράθυρο",
    dock: "Επιστροφή στην προεπιλεγμένη θέση",
    focus: "Εστίαση",
    saved: "Άνοιγμα αποθηκευμένου παραθύρου",
    opening: "Ανοίγει",
    floating: "Ξεχωριστό παράθυρο",
    savedWindow: "Ξεχωριστό παράθυρο (αποθηκευμένο, κλειστό)",
    inApp: "Παράθυρο εντός εφαρμογής",
    tab: "Καρτέλα",
    hidden: "Κρυφή καρτέλα",
    failed: "Το παράθυρο δεν άνοιξε· η προβολή παραμένει στο dock",
    loadFailed: "Το παράθυρο δεν φόρτωσε· η προβολή επέστρεψε στην προεπιλεγμένη θέση",
    returnFirst: "Επιστρέψτε τα παράθυρα στο dock πριν αλλάξετε διάταξη",
    limit: "Έως τέσσερα ξεχωριστά παράθυρα",
    waiting: "Αναμονή κεντρικού χώρου εργασίας",
    closed: "Ο κεντρικός χώρος εργασίας δεν είναι διαθέσιμος",
    returning: "Επιστρέφει στο dock",
    returned: "Η προβολή επέστρεψε στην προεπιλεγμένη θέση",
    returnSlow: "Δεν επιβεβαιώθηκε η επιστροφή· η προβολή παραμένει ξεχωριστή. Δοκιμάστε ξανά ή κλείστε το παράθυρο.",
    screenHint: "Άνοιξε δίπλα στον χώρο εργασίας: μετακινήστε το στη δεύτερη οθόνη. Η αυτόματη τοποθέτηση απαιτεί άδεια διαχείρισης παραθύρων του browser.",
    main: "Κύριο παράθυρο",
    area: "Κούμπωμα",
  },
};
const ww = (k) => windowWords[lang][k] || k;
const boundedInt = (v, min, max, fallback) => (Number.isSafeInteger(v) ? Math.max(min, Math.min(max, v)) : fallback);
const windowsCanOpen = (t) =>
  connected && !nativeChild && appHost !== "window" && t.visible !== false && !t.detached && (!windowNative || ["course", "document"].includes(t.kind));
const windowCanDetach = windowsCanOpen;
function windowGeometry(w = window) {
  return {
    x: boundedInt(w.screenX, -32768, 32768, 0),
    y: boundedInt(w.screenY, -32768, 32768, 0),
    width: boundedInt(w.outerWidth, 320, 8192, 960),
    height: boundedInt(w.outerHeight, 240, 8192, 720),
  };
}
function windowStatus(key) {
  const e = $("window-status");
  if (e) e.textContent = ww(key);
}
// ---------------------------------------------------------------- session windows
function windowsDocs() {
  const docs = [document];
  for (const h of auxHosts.values()) if (h.state === "open" && h.doc) docs.push(h.doc);
  return docs;
}
function auxFindId(id) {
  for (const h of auxHosts.values()) {
    const e = h.state === "open" && h.doc?.getElementById(id);
    if (e) return e;
  }
  return null;
}
function dockQueryAll(selector) {
  return windowsDocs().flatMap((doc) => [...doc.querySelectorAll(selector)]);
}
function windowsHosts(first = window) {
  const hosts = [{ kind: "main", win: window, doc: document, group: null }];
  for (const h of auxHosts.values())
    if (h.state === "open" && h.doc) hosts.push({ kind: "aux", win: h.win, doc: h.doc, group: dockGroup(h.g), section: h.section });
  const rank = (w) => (w === first ? -1 : auxOrder.indexOf(w) < 0 ? 1e6 : auxOrder.indexOf(w));
  return hosts.filter((h) => h.kind === "main" || h.group).sort((a, b) => rank(a.win) - rank(b.win));
}
function windowsCalibrate(w, e) {
  // Stored relative to the window position, so the measurement survives window moves.
  if (w && Number.isFinite(e?.screenX) && Number.isFinite(e?.clientX))
    auxOrigins.set(w, { dx: e.screenX - e.clientX - (w.screenX || 0), dy: e.screenY - e.clientY - (w.screenY || 0) });
}
// Screen position of a window's viewport: frame offset measured from a pointer event in
// that window, else estimated from its frame (symmetric side borders, title bar on top).
function windowsOrigin(w) {
  const known = auxOrigins.get(w);
  if (known) return { x: (w.screenX || 0) + known.dx, y: (w.screenY || 0) + known.dy };
  const side = Math.max(0, ((w.outerWidth || 0) - (w.innerWidth || 0)) / 2);
  return { x: (w.screenX || 0) + side, y: (w.screenY || 0) + Math.max(0, (w.outerHeight || 0) - (w.innerHeight || 0) - side) };
}
function windowsState(g) {
  if (!g || g.place !== "window") return null;
  return auxHosts.get(g.id)?.state ?? "pending";
}
function windowsSection(g) {
  return auxHosts.get(g.id)?.section ?? null;
}
function windowsWindowOf(t) {
  const g = t && dockGroupOf(t.id),
    h = g && auxHosts.get(g.id);
  return h?.state === "open" ? h.win : window;
}
function windowsGeometry(g) {
  const h = auxHosts.get(g.id);
  if (h?.state === "open") {
    try {
      return windowGeometry(h.win);
    } catch {}
  }
  return { ...g.geometry };
}
// Clamp requested outer geometry to one screen's available area (an unplugged monitor
// or a different arrangement must not leave a window off-screen).
function windowsClamp(q, screenInfo = null) {
  const s = screenInfo || window.screen || {},
    left = s.availLeft ?? 0,
    top = s.availTop ?? 0,
    aw = s.availWidth || 1280,
    ah = s.availHeight || 800;
  const width = boundedInt(Math.round(Math.min(q.width ?? 960, aw)), 320, 8192, 960),
    height = boundedInt(Math.round(Math.min(q.height ?? 720, ah)), 240, 8192, 720);
  return {
    x: boundedInt(Math.round(Math.max(left, Math.min(q.x ?? left, left + Math.max(0, aw - width)))), -32768, 32768, 0),
    y: boundedInt(Math.round(Math.max(top, Math.min(q.y ?? top, top + Math.max(0, ah - height)))), -32768, 32768, 0),
    width,
    height,
  };
}
function windowsFeatures(q) {
  // Features take the viewport size; the saved geometry is the outer frame. An aux window
  // has the same frame as this application window (no tabs, no location bar).
  const frameW = Math.max(0, (window.outerWidth || 0) - (window.innerWidth || 0)),
    frameH = Math.max(0, (window.outerHeight || 0) - (window.innerHeight || 0));
  return `popup=yes,width=${Math.max(240, q.width - frameW)},height=${Math.max(160, q.height - frameH)},left=${q.x},top=${q.y}`;
}
function windowsDetach(t) {
  if (windowNative) windowDetach(t);
  else windowsOpenView(t);
}
// Must run synchronously inside the user's gesture (click or the release of a drag).
function windowsOpenView(t, opts = {}) {
  if (!t || !windowsCanOpen(t)) return false;
  if (windowNative) {
    windowDetach(t, opts.x === undefined ? null : { x: opts.x, y: opts.y, width: 960, height: 720 });
    return true;
  }
  const from = dockGroupOf(t.id);
  if (!from || windowsState(from) === "opening") return false;
  if (auxHosts.size >= windowLimit) {
    windowStatus("limit");
    return false;
  }
  const hint = windowHints.get(t.id);
  const g = {
    id: dockGroupId("window"),
    place: "window",
    tabs: [],
    active: null,
    geometry: windowsClamp(
      {
        x: opts.x ?? hint?.x ?? window.screenX + 48,
        y: opts.y ?? hint?.y ?? window.screenY + 48,
        width: opts.width ?? hint?.width ?? 960,
        height: opts.height ?? hint?.height ?? 720,
      },
      opts.screenInfo,
    ),
  };
  const started = performance.now();
  if (!auxOpen(g, started)) {
    windowStatus("failed"); // visible docked fallback: the view stays where it was
    render();
    return false;
  }
  groups.push(g);
  windowHints.delete(t.id);
  if (!dockMove(t.id, g)) {
    windowsRelease(g);
    dockNormalize();
    render();
    return false;
  }
  return true;
}
async function windowsOpenOnScreen(t) {
  // The click's transient activation (about five seconds) outlives these queries; a
  // permission prompt is never requested here.
  let screenInfo = null;
  try {
    if ("getScreenDetails" in window && navigator.permissions) {
      const state = await navigator.permissions.query({ name: "window-management" });
      if (state.state === "granted") {
        const details = await window.getScreenDetails();
        screenInfo = details.screens.find((s) => s !== details.currentScreen) || null;
      }
    }
  } catch {}
  const opts = screenInfo
    ? {
        x: screenInfo.availLeft + 40,
        y: screenInfo.availTop + 40,
        width: Math.min(1280, screenInfo.availWidth - 80),
        height: Math.min(900, screenInfo.availHeight - 80),
        screenInfo,
      }
    : { x: window.screenX + window.outerWidth - 320, y: window.screenY + 60 };
  if (windowsOpenView(t, opts) && !screenInfo) windowStatus("screenHint");
}
function windowsOpenGroup(g) {
  // Reopen a saved (pending) window from an explicit click; it keeps its tabs.
  if (!g || g.place !== "window" || windowsState(g) !== "pending") return false;
  if (auxHosts.size >= windowLimit) {
    windowStatus("limit");
    return false;
  }
  g.geometry = windowsClamp(g.geometry);
  if (!auxOpen(g, performance.now())) {
    windowStatus("failed");
    return false;
  }
  render();
  return true;
}
function auxOpen(g, started) {
  let win = null;
  try {
    // Fixed same-origin page; no session, view or path in the URL.
    win = window.open("/viewhost.html", "desmou-" + g.id + "-" + crypto.randomUUID().slice(0, 8), windowsFeatures(g.geometry));
  } catch {}
  if (!win) {
    auxFailures.blocked++;
    let focused = null;
    try {
      focused = document.hasFocus();
    } catch {}
    auxFailures.last = { reason: "blocked", open_windows: auxHosts.size, visibility: document.visibilityState ?? null, focused };
    return null;
  }
  const host = { g: g.id, win, doc: null, section: null, state: "opening", closing: false, started, timer: 0, max: null, readyMs: null };
  host.timer = setTimeout(() => auxCheck(host), AUX_CHECK_MS);
  auxHosts.set(g.id, host);
  return host;
}
function auxCheck(host) {
  if (auxHosts.get(host.g) !== host || host.state !== "opening") return;
  // "complete" means the deferred /viewhost.js has run or failed; had it run, its ping would
  // already have attached the window. So a loaded viewhost document still opening here lost
  // its ping (Windows CI, iteration 06): attach it from this realm and record the case.
  const p = auxProbe(host.win);
  if (p.page === "viewhost" && p.root && p.ready === "complete") {
    auxFailures.ready_fallback++;
    auxFailures.last_fallback = { ...p, after_ms: Math.round(performance.now() - host.started) };
    auxAttach(host);
    return;
  }
  if (performance.now() - host.started >= AUX_LOAD_MS) {
    auxTimeout(host);
    return;
  }
  host.timer = setTimeout(() => auxCheck(host), AUX_CHECK_MS);
}
// Called by /viewhost.js in the new window (same origin) once its document is parsed.
globalThis.desmouAuxReady = function (w) {
  const host = [...auxHosts.values()].find((h) => h.win === w && h.state === "opening");
  if (!host) {
    try {
      w.close();
    } catch {}
    return;
  }
  auxAttach(host);
};
function auxAttach(host) {
  const w = host.win,
    doc = w.document,
    root = doc.getElementById("aux-root");
  if (!root) return;
  clearTimeout(host.timer);
  host.doc = doc;
  if (doc.documentElement?.dataset) doc.documentElement.dataset.font = document.documentElement?.dataset?.font || "system"; // USER D250
  if (doc.documentElement?.dataset) doc.documentElement.dataset.size = document.documentElement?.dataset?.size || "normal"; // D365
  if (doc.documentElement?.dataset) doc.documentElement.dataset.theme = document.documentElement?.dataset?.theme || "system"; // D2
  if (doc.documentElement?.dataset) doc.documentElement.dataset.shell = document.documentElement?.dataset?.shell || "new"; // D3, D345
  host.state = "open";
  host.readyMs = Math.round(performance.now() - host.started);
  const section = doc.createElement("section");
  section.className = "dock-group dock-window";
  section.dataset.group = host.g;
  root.replaceChildren(section);
  host.section = section;
  if (typeof foldObserve === "function") foldObserve(doc); // ▾/▸ section folding in separate windows too (D112)
  doc.documentElement.lang = lang;
  w.addEventListener("keydown", auxKey, true);
  w.addEventListener("focus", () => auxFocused(w));
  w.addEventListener("resize", () => auxSaveGeometry(host));
  w.addEventListener("blur", () => auxSaveGeometry(host));
  w.addEventListener("pagehide", () => auxClosed(host));
  doc.addEventListener("pointermove", (e) => windowsCalibrate(w, e), { capture: true, passive: true });
  doc.addEventListener("pointerdown", (e) => windowsCalibrate(w, e), { capture: true, passive: true });
  auxFocused(w);
  auxSaveGeometry(host); // record the geometry the OS actually granted
  settingsAttachRender(host); // full render() unless the D087 opt-in setting chose targeted
  auxMeasure = { group: host.g, open_to_first_render_ms: Math.round((performance.now() - host.started) * 100) / 100 };
}
function auxFocused(w) {
  auxOrder = [w, ...auxOrder.filter((x) => x !== w && (x === window || [...auxHosts.values()].some((h) => h.win === x)))];
}
function auxKey(e) {
  if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "k") {
    e.preventDefault();
    window.focus();
    discoveryOpen();
  }
}
function auxSaveGeometry(host) {
  const g = dockGroup(host.g);
  if (!g || host.state !== "open") return;
  let q;
  try {
    q = windowGeometry(host.win);
  } catch {
    return;
  }
  if (JSON.stringify(q) !== JSON.stringify(g.geometry)) {
    g.geometry = q;
    dockChanged();
  }
}
// Move every mounted panel out of a closing auxiliary document so it is not destroyed.
function auxEvacuate(host) {
  if (!host.doc) return;
  if (dockDrag && dockDrag.doc === host.doc) dockDragEnd(dockDrag, null, true);
  if (dockMenuState?.menu.ownerDocument === host.doc) dockMenuClose();
  for (const m of dockMounts.values())
    if (m.panel.ownerDocument === host.doc) {
      if (m.panel.isConnected) m.scroll = m.panel.scrollTop;
      document.adoptNode(m.panel);
      m.panel.onDocumentChange?.();
    }
}
function auxClosed(host) {
  // pagehide of the aux document: the user closed (or reloaded) the window.
  if (auxHosts.get(host.g) !== host) return;
  const g = dockGroup(host.g);
  if (g && !host.closing && !windowClosing) auxSaveGeometry(host);
  auxHosts.delete(host.g);
  clearTimeout(host.timer);
  auxEvacuate(host);
  auxOrder = auxOrder.filter((w) => w !== host.win);
  if (host.closing || windowClosing || !g) return;
  const started = performance.now();
  for (const t of [...g.tabs]) {
    const target = dockGroup(t.anchor || "left");
    g.tabs = g.tabs.filter((v) => v !== t);
    target.tabs.push(t);
    if (t.visible !== false) {
      target.active = t.id;
      dockFocus = t.id;
    }
  }
  maximized = null;
  dockNormalize();
  render();
  dockChanged();
  windowStatus("returned");
  auxMeasure = { group: host.g, close_to_return_render_ms: Math.round((performance.now() - started) * 100) / 100 };
}
function auxTimeout(host) {
  if (auxHosts.get(host.g) !== host || host.state !== "opening") return;
  // The window never loaded: return its views to their default positions. Record what the
  // window showed (document kind and state only), so this is not mistaken for popup blocking.
  auxFailures.load_timeout++;
  auxFailures.last = { reason: "load_timeout", open_windows: auxHosts.size - 1, ...auxProbe(host.win) };
  host.state = "failed";
  auxClosed(host);
  try {
    host.win.close();
  } catch {}
  windowStatus("loadFailed");
}
function auxProbe(w) {
  // "viewhost": our page loaded; "initial": still the initial empty document; "inaccessible":
  // not same-origin (for example a browser error page); "closed": the window is gone.
  // script: response status of /viewhost.js from the page's resource timing ("none": no
  // entry); waiting: the page showed its "opens from the main workspace" text (no opener).
  const r = { page: "closed", ready: null, visibility: null, root: false, script: null, resources: null, styles: null, waiting: null };
  try {
    if (w.closed) return r;
    const d = w.document;
    r.page = d.location?.pathname === "/viewhost.html" ? "viewhost" : d.URL === "about:blank" ? "initial" : "other";
    r.ready = d.readyState;
    r.visibility = d.visibilityState;
    r.root = !!d.getElementById("aux-root");
  } catch {
    r.page = "inaccessible";
    return r;
  }
  try {
    const d = w.document,
      entries = w.performance?.getEntriesByType?.("resource") ?? [],
      script = entries.find((e) => String(e.name).endsWith("/viewhost.js"));
    r.script = script ? script.responseStatus || "loaded" : "none";
    r.resources = entries.length;
    r.styles = d.styleSheets?.length ?? null;
    r.waiting = d.getElementById("aux-wait")?.textContent?.startsWith("DesMou:") ?? null;
  } catch {}
  return r;
}
function windowsRelease(g) {
  // The window group became empty or the layout is replaced: close without returning views.
  const host = g && auxHosts.get(g.id);
  if (!host) return;
  auxHosts.delete(g.id);
  host.closing = true;
  clearTimeout(host.timer);
  auxEvacuate(host);
  auxOrder = auxOrder.filter((w) => w !== host.win);
  try {
    host.win.close();
  } catch {}
}
function windowsReleaseAll() {
  for (const id of [...auxHosts.keys()]) windowsRelease({ id });
}
function windowsReveal(g) {
  const h = g && auxHosts.get(g.id);
  if (h?.state === "open")
    try {
      h.win.focus();
    } catch {}
}
function windowsMove(g, zone) {
  const h = auxHosts.get(g.id);
  if (!h || h.state !== "open") return;
  try {
    h.win.moveTo(zone.x, zone.y);
  } catch {}
  auxSaveGeometry(h);
}
function windowsToggleMax(g) {
  const h = auxHosts.get(g.id);
  if (!h || h.state !== "open") return;
  const w = h.win,
    s = w.screen;
  try {
    if (h.max) {
      w.moveTo(h.max.x, h.max.y);
      w.resizeTo(h.max.width, h.max.height);
      h.max = null;
    } else {
      h.max = windowGeometry(w);
      w.moveTo(s.availLeft ?? 0, s.availTop ?? 0);
      w.resizeTo(s.availWidth, s.availHeight);
    }
  } catch {}
  auxSaveGeometry(h);
}
function windowsRenderTitles() {
  for (const h of auxHosts.values()) {
    if (h.state !== "open" || !h.doc) continue;
    const g = dockGroup(h.g),
      t = g && dockTabs().find((v) => v.id === g.active);
    h.doc.title = (typeof appName === "function" ? appName() : "DesMou") + " — " + (t ? dockTitle(t) : ww("floating"));
    h.doc.documentElement.lang = lang;
  }
}
function windowsFocusView(t) {
  const rec = windowRecords.get(t.id);
  if (rec?.native) {
    api("/api/windows/focus", { id: t.id }).catch(() => windowStatus("failed"));
    return;
  }
  const g = dockGroupOf(t.id);
  if (!g) return;
  t.visible = true;
  if (maximized !== null && maximized !== g.id) maximized = null;
  dockActivate(g.id, t.id);
  windowsReveal(g);
  if (dockFrames.has(g.id)) dockFrames.get(g.id).style.zIndex = String(++dockFrameZ);
}
function windowsPlaceLabel(g) {
  if (DOCK_AREAS.includes(g.place)) return ww("main") + " · " + dw("area_" + g.place);
  if (g.place === "float") return ww("inApp");
  if (g.place === STRIP_ID) return dw("strip"); // D188
  return ww(windowsState(g) === "open" ? "floating" : windowsState(g) === "opening" ? "opening" : "savedWindow");
}
function windowMenuUpdate() {
  const list = $("window-list");
  if (!list) return;
  const views = dockTabs().length;
  $("window-summary").textContent = ww("menu") + " (" + views + ")";
  $("window-summary").dataset.count = String(views); // D212: the count beside the icon in the header
  const old = document.activeElement?.dataset?.windowAction,
    oldId = document.activeElement?.dataset?.windowId;
  list.replaceChildren();
  const reset = button(dw("resetPositions"), dockResetPositions);
  reset.dataset.windowAction = "reset-positions";
  list.append(reset);
  for (const g of groups) {
    if (!g.tabs.length) continue;
    const heading = node("div", windowsPlaceLabel(g));
    heading.className = "window-group";
    heading.dataset.windowGroup = g.id;
    list.append(heading);
    for (const t of g.tabs) {
      const rec = windowRecords.get(t.id),
        row = node("div");
      row.className = "window-row";
      row.dataset.windowView = t.id;
      row.dataset.windowGroup = g.id;
      const state = rec
        ? rec.requestedAt
          ? "returning"
          : rec.ready
            ? "floating"
            : "opening"
        : t.visible === false
          ? "hidden"
          : g.place === "window"
            ? windowsState(g) === "open"
              ? "floating"
              : windowsState(g) === "opening"
                ? "opening"
                : "savedWindow"
            : g.place === "float"
              ? "inApp"
              : "tab";
      const focus = button(dockTitle(t) + " · " + ww(state), () => windowsFocusView(t));
      focus.dataset.windowAction = "focus";
      focus.dataset.windowId = t.id;
      row.append(focus);
      if (rec) {
        const b = button(ww("dock"), () => (rec.native ? nativeRequestReturn(rec) : windowRedock(rec)));
        b.dataset.windowAction = "dock";
        b.dataset.windowId = t.id;
        row.append(b);
      } else if (!DOCK_AREAS.includes(g.place) && t.visible !== false) {
        const b = button("⇲ " + ww("dock"), () => dockPlace(t.id, "default"));
        b.dataset.windowAction = "dock";
        b.dataset.windowId = t.id;
        row.append(b);
      } else if (windowsCanOpen(t)) {
        const b = button("⧉ " + ww(windowHints.has(t.id) ? "saved" : "detach"), () => windowsDetach(t));
        b.dataset.windowAction = "detach";
        b.dataset.windowId = t.id;
        row.append(b);
      }
      list.append(row);
    }
  }
  if (old && oldId)
    for (const b of list.querySelectorAll("button"))
      if (b.dataset.windowAction === old && b.dataset.windowId === oldId) b.focus({ preventScroll: true });
}
function windowMainBoot() {
  const menu = node("details");
  menu.id = "window-menu";
  const summary = node("summary");
  summary.id = "window-summary";
  menu.append(summary);
  const body = node("div");
  body.className = "view-menu-body";
  const list = node("div");
  list.id = "window-list";
  const status = node("span");
  status.id = "window-status";
  status.setAttribute("role", "status");
  body.append(list, status);
  menu.append(body);
  document.querySelector(".toolbar").append(menu);
  window.addEventListener("focus", () => auxFocused(window));
  document.addEventListener("pointermove", (e) => windowsCalibrate(window, e), { capture: true, passive: true });
  document.addEventListener("pointerdown", (e) => windowsCalibrate(window, e), { capture: true, passive: true });
  auxFocused(window);
  // Legacy native windows (flag only) are still supervised through the local service.
  setInterval(() => {
    if (!windowClosing && windowNative) nativePoll();
  }, 500);
  window.addEventListener("pagehide", windowShutdown);
}
function windowShutdown() {
  windowClosing = true;
  for (const h of auxHosts.values()) {
    h.closing = true;
    try {
      h.win.close();
    } catch {}
  }
  auxHosts.clear();
  for (const rec of windowRecords.values())
    if (rec.native)
      fetch("/api/windows/close", {
        method: "POST",
        headers: { "X-DesMou-Session": session, "Content-Type": "application/json" },
        body: JSON.stringify({ id: rec.t.id }),
        keepalive: true,
        credentials: "omit",
      }).catch(() => {});
  windowRecords.clear();
}
// ---------------------------------------------------------------- legacy native host (flag)
function windowDetach(t, geometry = null) {
  if (!windowNative || !windowsCanOpen(t) || windowRecords.has(t.id)) return;
  if (windowRecords.size >= windowLimit || (!windowHints.has(t.id) && windowHints.size >= windowLimit)) {
    windowStatus("limit");
    return;
  }
  nativeDetach(t, geometry);
}
function nativeView(t) {
  return {
    id: t.id,
    kind: t.kind,
    ref: t.kind === "course" ? t.course : t.ref,
    visible: true,
    year: t.year,
    period: t.period,
    page: t.page,
    zoom: t.zoom,
  };
}
async function nativeRecover() {
  if (!windowNative) return;
  try {
    const result = await api("/api/windows");
    for (const row of result.windows) {
      const t = dockTabs().find((v) => v.id === row.view.id);
      if (t) windowUpdate({ t }, row);
      await api("/api/windows/close", { id: row.view.id }).catch((e) => {
        if (e.status !== 404) throw e;
      });
    }
    render();
  } catch {
    windowStatus("failed");
  }
}
async function nativeDetach(t, geometry) {
  const rec = { native: true, t, ready: false, pending: true };
  windowRecords.set(t.id, rec);
  windowMenuUpdate();
  try {
    const response = await api("/api/windows/create", {
      view: nativeView(t),
      geometry: geometry || windowHints.get(t.id) || { x: window.screenX + 40, y: window.screenY + 40, width: 960, height: 720 },
      lang,
    });
    rec.drag = response.drag;
    rec.pending = false;
  } catch {
    windowRecords.delete(t.id);
    windowStatus("failed");
    windowMenuUpdate();
  }
}
async function nativePoll() {
  if (!windowNative || windowClosing || nativePolling || !windowRecords.size) return;
  nativePolling = true;
  try {
    const result = await api("/api/windows");
    for (const rec of [...windowRecords.values()]) {
      if (!rec.native || rec.pending || rec.returning || rec.requesting) continue;
      const row = result.windows.find((w) => w.view.id === rec.t.id);
      if (!row) {
        windowRedock(rec, true);
        continue;
      }
      if (row.state === "active") {
        windowUpdate(rec, row);
        if (!rec.ready) {
          rec.ready = true;
          rec.t.detached = true;
          maximized = null;
          render();
          dockChanged();
        }
        if (rec.requestedAt && performance.now() - rec.requestedAt > 10000) {
          rec.requestedAt = null;
          windowStatus("returnSlow");
          windowMenuUpdate();
        }
        if (row.open) {
          const result = await api("/api/windows/consume", { id: rec.t.id });
          const r = result.ref;
          if (r && data?.snapshot === r.snapshot && data.artifacts.some((a) => a.path === r.path && a.blob === r.blob))
            dockOpen("document", r);
        }
      } else if (row.state === "closed") {
        windowUpdate(rec, row);
        windowRedock(rec, !rec.ready, rec.destination);
      }
    }
  } catch {
    windowStatus("failed");
  } finally {
    nativePolling = false;
  }
}
async function nativeRequestReturn(rec, destination = null) {
  if (rec.pending || rec.returning || rec.requesting) return;
  rec.requesting = true;
  try {
    const row = await api("/api/windows/return", { id: rec.t.id, ...(destination ? { drag: destination.drag } : {}) });
    rec.destination = destination || rec.destination;
    if (row.state !== "active") {
      windowUpdate(rec, row);
      await windowRedock(rec, !rec.ready, rec.destination);
    } else {
      rec.requestedAt = performance.now();
      windowStatus("returning");
      windowMenuUpdate();
    }
  } catch {
    windowStatus("failed");
  } finally {
    rec.requesting = false;
  }
}
async function windowRedock(rec, failed = false, destination = null) {
  if (windowRecords.get(rec.t.id) !== rec) return;
  if (rec.returning) return;
  rec.returning = true;
  try {
    const row = await api("/api/windows/close", { id: rec.t.id });
    windowUpdate(rec, row);
  } catch (e) {
    if (e.status !== 404) {
      rec.returning = false;
      windowStatus("failed");
      return;
    }
  }
  windowRecords.delete(rec.t.id);
  if (!failed) windowHints.delete(rec.t.id);
  rec.t.detached = false;
  rec.t.visible = true;
  const g = dockGroupOf(rec.t.id);
  if (g) {
    g.active = rec.t.id;
    dockFocus = rec.t.id;
    maximized = null;
    render();
    dockChanged();
  }
  if (destination) dockMove(rec.t.id, destination.target, destination.before);
  windowStatus(failed ? "failed" : "returned");
}
function windowUpdate(rec, msg) {
  const t = rec.t,
    v = msg.view,
    h = msg.geometry;
  if (!v || !h || v.id !== t.id) return false;
  const page = boundedInt(v.page, 1, 100000, t.page),
    zoom = boundedInt(v.zoom, 10, 1000, t.zoom);
  const year = typeof v.year === "string" && /^(?:[0-9]{4}|\?|)$/.test(v.year) ? v.year : t.year;
  const period = typeof v.period === "string" && v.period.length <= 80 && !/[\x00-\x1f\x7f]/.test(v.period) ? v.period : t.period;
  const geometry = {
    x: boundedInt(h.x, -32768, 32768, 0),
    y: boundedInt(h.y, -32768, 32768, 0),
    width: boundedInt(h.width, 320, 8192, 960),
    height: boundedInt(h.height, 240, 8192, 720),
  };
  const previous = windowHints.get(t.id);
  let changed = JSON.stringify(previous) !== JSON.stringify(geometry);
  windowHints.set(t.id, geometry);
  if (t.kind === "document") {
    changed = changed || t.page !== page || t.zoom !== zoom;
    t.page = page;
    t.zoom = zoom;
  }
  if (t.kind === "course") {
    changed = changed || t.year !== year || t.period !== period;
    t.year = year;
    t.period = period;
  }
  if (changed) dockChanged();
  return true;
}
function childSend(type, payload = {}) {
  if (!nativeChild) return;
  if (type === "state" && !nativeWrites) {
    nativeWrites = api("/api/window-state", payload)
      .then((row) => {
        if (row.focus !== nativeFocus) {
          nativeFocus = row.focus;
          window.focus();
        }
      })
      .catch(() => {
        childLast = null;
      })
      .finally(() => {
        nativeWrites = null;
      });
  }
  if (type === "open" && payload.kind === "document") api("/api/window-open", payload.ref).catch(() => windowStatus("failed"));
}
function childState() {
  return {
    view: { id: childView.id, page: childView.page, zoom: childView.zoom, year: childView.year, period: childView.period },
    geometry: windowGeometry(),
  };
}
function childChanged() {
  if (!childView || childReturning || (nativeChild && nativeWrites)) return;
  const value = childState(),
    key = JSON.stringify(value);
  if (key !== childLast) {
    childLast = key;
    childSend("state", value);
  }
}
function childRender() {
  if (!childView) return;
  document.title = (typeof appName === "function" ? appName() : "DesMou") + " — " + dockTitle(childView);
  $("exit").textContent = ww("dock");
  const target = $("left"),
    t = childView,
    key = [t, lang, data, t.year, t.period, connected, active, reading];
  if (childKey?.every((v, i) => v === key[i])) return;
  stopMotion(target);
  const panel = node("div");
  panel.className = "panel";
  panel.dataset.panelView = t.id;
  target.replaceChildren(panel);
  childKey = key;
  if (t.kind === "course") coursePanel(panel, t);
  else {
    pdfPanel(panel, t);
    target.cleanup = panel.cleanup;
  }
}
async function childReturn() {
  if (!childView || childReturning) return;
  childReturning = true;
  stopMotion($("left"));
  try {
    await nativeWrites;
    await api("/api/window-return", childState());
  } catch {
    childReturning = false;
    childLast = null;
    windowStatus("failed");
    childKey = null;
    childRender();
    return;
  }
  session = null;
  window.close();
}
function nativeDropType(event) {
  return (
    windowNative &&
    [...windowRecords.values()].some((r) => r.native && r.ready) &&
    Array.from(event.dataTransfer?.types || []).some((t) => t === "application/x-desmou-native-dock" || t === "text/plain")
  );
}
function nativeDrop(event, target, before) {
  if (!nativeDropType(event)) return false;
  const value = event.dataTransfer.getData("application/x-desmou-native-dock") || event.dataTransfer.getData("text/plain");
  const [prefix, id, drag] = value.split("|"),
    rec = windowRecords.get(id);
  if (prefix !== "DESMOU-DOCK" || !rec?.native || rec.drag !== drag) return false;
  event.preventDefault();
  event.stopPropagation();
  nativeRequestReturn(rec, { target, before, drag });
  return true;
}
async function nativeChildBoot() {
  try {
    const row = await api("/api/window-claim", {});
    session = row.session;
    nativeDrag = row.drag;
    nativeFocus = row.focus;
    const v = row.view;
    lang = row.lang === "el" ? "el" : "en";
    $("lang").value = lang;
    connected = true;
    // Bootstrap catalogue before mounting the child viewer. Otherwise
    // translate/readCache remounts and cancels the first raster unnecessarily.
    await readCache();
    childView = { ...v, course: v.kind === "course" ? v.ref : null, ref: v.kind === "document" ? v.ref : null };
    const handle = button(lang === "el" ? "⇤ Σύρετε στο dock" : "⇤ Drag to dock", childReturn);
    handle.id = "native-drag";
    handle.draggable = true;
    handle.ondragstart = (e) => {
      const payload = "DESMOU-DOCK|" + childView.id + "|" + nativeDrag;
      e.dataTransfer.setData("application/x-desmou-native-dock", payload);
      e.dataTransfer.setData("text/plain", payload);
      e.dataTransfer.effectAllowed = "move";
      childChanged();
    };
    document.querySelector("header").insertBefore(handle, $("exit"));
    translate();
    childTimer = setInterval(async () => {
      if (childReturning || nativeChildPolling) return;
      nativeChildPolling = true;
      childChanged();
      try {
        const info = await api("/api/window-self");
        nativeErrors = 0;
        if (info.focus !== nativeFocus) {
          nativeFocus = info.focus;
          window.focus();
        }
        if (info.return_requested) await childReturn();
      } catch (e) {
        if (e.status === 403 || ++nativeErrors >= 3) {
          clearInterval(childTimer);
          stopMotion($("left"));
          session = null;
          document.querySelector("#left").textContent = ww("closed");
          window.close();
        }
      } finally {
        nativeChildPolling = false;
      }
    }, 500);
    window.addEventListener("pagehide", () => {
      clearInterval(childTimer);
      if (childView && !childReturning && session) {
        const body = JSON.stringify(childState());
        fetch("/api/window-return", {
          method: "POST",
          headers: { "X-DesMou-Session": session, "Content-Type": "application/json" },
          body,
          keepalive: true,
          credentials: "omit",
        }).catch(() => {});
      }
      stopMotion($("left"));
      session = null;
    });
  } catch {
    session = null;
    $("left").textContent = ww("closed");
  }
}
function childBoot() {
  // Only the legacy native child (#native:ticket) boots as a child; aux windows run no app code.
  document.body.classList.add("detached-workspace");
  $("docks").classList.add("single");
  $("right").hidden = true;
  $("left").append(node("p", ww("waiting")));
  $("exit").disabled = true;
  nativeChildBoot();
}
