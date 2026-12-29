"use strict";
// DesMou placement model (layout schema v4, R41/R49). Three docked areas (left, right,
// bottom) are always groups 0-2; extra tab groups are in-app floating windows or separate
// OS windows. Separate windows are auxiliary documents of this same realm (D064,
// windows.js): a view is moved, never copied, so its state and listeners stay here.
// View identity and saved layout are independent of mounted DOM. Interaction pattern
// (card tools ⠿ ⇱/⇲ ⛶ ▾, edge/centre/title drop zones, anchors) follows the user's Power
// Control Lab reference; no PCL code is copied (PolyForm Noncommercial, patterns only).
const dockWords = {
  en: {
    view: "View",
    panels: "Panels",
    sidebar: "Course sidebar",
    planner: "Planner",
    help: "Help",
    presets: "Saved layouts",
    name: "Layout name",
    save: "Save preset",
    load: "Load preset",
    remove: "Delete preset",
    reset: "Reset layout",
    saveCurrent: "Save current layout",
    reload: "Reload saved layout",
    saved: "Layout saved locally",
    unsaved: "Layout not yet saved",
    loading: "Loading layout",
    error: "Layout save failed; retry or reload",
    conflict: "Layout changed elsewhere; reload before saving",
    unsupported: "Unsupported layout preserved; reset explicitly to replace",
    pending: "Wait for the active planner operation to finish",
    exitUnsaved: "Exit without saving the current layout?",
    limit: "View limit reached",
    choose: "Choose a layout",
    confirm: "Replace the current layout?",
    delete: "Delete this preset?",
    unavailable: "Unavailable saved layouts",
    document: "Document",
    renderer: "Document renderer not yet available",
    source: "Pinned source",
    dragView: "Drag to move this view (Enter: placement menu)",
    floatIn: "Float in an in-app window",
    toDefault: "Return to its default position",
    placement: "Placement",
    dockLeft: "Dock left",
    dockRight: "Dock right",
    dockBottom: "Dock at the bottom",
    window: "Separate window",
    screen: "Second screen",
    tabWith: "As tab with",
    closeOthers: "Close the other tabs here",
    closeRight: "Close the tabs to the right",
    closeAll: "Close all tabs here",
    side: "Side by side",
    setDefault: "Make this its default position",
    resetPositions: "↺ All to default positions",
    positionsReset: "All views returned to their default positions",
    reopen: "Open saved window",
    savedWindow: "Saved separate window (not open)",
    floatLimit: "In-app window limit reached",
    area_left: "left",
    area_right: "right",
    area_bottom: "bottom",
    inApp: "In-app window",
    bottomSize: "Bottom panel height",
    sidebarSize: "Course sidebar width",
    splitSize: "Width of the left and right panels",
    zoneTab: "As tab here",
    zoneDefault: "Default position",
    zoneFloat: "In-app window here",
    zoneWindow: "New separate window",
    zoneNone: "Release to cancel",
    empty: "All views are in separate windows.",
    resize: "Resize",
  },
  el: {
    view: "Προβολή",
    panels: "Πάνελ",
    sidebar: "Πλευρική λίστα μαθημάτων",
    planner: "Planner",
    help: "Βοήθεια",
    presets: "Αποθηκευμένες διατάξεις",
    name: "Όνομα διάταξης",
    save: "Αποθήκευση προτύπου",
    load: "Φόρτωση προτύπου",
    remove: "Διαγραφή προτύπου",
    reset: "Επαναφορά διάταξης",
    saveCurrent: "Αποθήκευση διάταξης",
    reload: "Επαναφόρτωση διάταξης",
    saved: "Η διάταξη αποθηκεύτηκε τοπικά",
    unsaved: "Η διάταξη δεν έχει αποθηκευτεί",
    loading: "Φόρτωση διάταξης",
    error: "Αποτυχία αποθήκευσης· επανάληψη ή επαναφόρτωση",
    conflict: "Η διάταξη άλλαξε αλλού· απαιτείται επαναφόρτωση",
    unsupported: "Η παλιά διάταξη διατηρείται· ρητή επαναφορά για αντικατάσταση",
    pending: "Αναμένεται ολοκλήρωση ενεργής εργασίας του planner",
    exitUnsaved: "Έξοδος χωρίς αποθήκευση της διάταξης;",
    limit: "Μέγιστος αριθμός προβολών",
    choose: "Επιλογή διάταξης",
    confirm: "Αντικατάσταση της τρέχουσας διάταξης;",
    delete: "Διαγραφή αυτού του προτύπου;",
    unavailable: "Μη διαθέσιμες διατάξεις",
    document: "Έγγραφο",
    renderer: "Η προβολή εγγράφου δεν είναι ακόμη διαθέσιμη",
    source: "Δεσμευμένη πηγή",
    dragView: "Σύρετε για μετακίνηση της προβολής (Enter: μενού τοποθέτησης)",
    floatIn: "Σε παράθυρο εντός εφαρμογής",
    toDefault: "Επιστροφή στην προεπιλεγμένη θέση",
    placement: "Τοποθέτηση",
    dockLeft: "Κούμπωμα αριστερά",
    dockRight: "Κούμπωμα δεξιά",
    dockBottom: "Κούμπωμα κάτω",
    window: "Σε ξεχωριστό παράθυρο",
    screen: "Σε δεύτερη οθόνη",
    tabWith: "Ως καρτέλα μαζί με",
    closeOthers: "Κλείσιμο των άλλων καρτελών εδώ",
    closeRight: "Κλείσιμο των καρτελών δεξιά",
    closeAll: "Κλείσιμο όλων των καρτελών εδώ",
    side: "Δίπλα δίπλα",
    setDefault: "Ορισμός ως προεπιλεγμένης θέσης",
    resetPositions: "↺ Όλα στη θέση τους",
    positionsReset: "Όλες οι προβολές επέστρεψαν στη θέση τους",
    reopen: "Άνοιγμα αποθηκευμένου παραθύρου",
    savedWindow: "Αποθηκευμένο ξεχωριστό παράθυρο (κλειστό)",
    floatLimit: "Μέγιστος αριθμός παραθύρων εντός εφαρμογής",
    area_left: "αριστερά",
    area_right: "δεξιά",
    area_bottom: "κάτω",
    inApp: "Παράθυρο εντός εφαρμογής",
    bottomSize: "Ύψος κάτω πάνελ",
    sidebarSize: "Πλάτος πλευρικής λίστας μαθημάτων",
    splitSize: "Πλάτος αριστερού και δεξιού πάνελ",
    zoneTab: "Ως καρτέλα εδώ",
    zoneDefault: "Προεπιλεγμένη θέση",
    zoneFloat: "Παράθυρο εντός εφαρμογής εδώ",
    zoneWindow: "Νέο ξεχωριστό παράθυρο",
    zoneNone: "Αφήστε για ακύρωση",
    empty: "Όλες οι προβολές βρίσκονται σε ξεχωριστά παράθυρα.",
    resize: "Αλλαγή μεγέθους",
  },
};
const dw = (k) => dockWords[lang][k] || k;
// USER D188: the tab strip at the top (like Chrome's tabs) with tab groups, beside the areas and windows.
Object.assign(dockWords.en, {
  strip: "Tabs at the top", stripMove: "Tab at the top", stripWorkspace: "Workspace", stripHint: "Drag a view here to keep it as a tab at the top",
  zoneStrip: "As a tab at the top", stripLabel: "Tabs", newGroup: "Add to a new tab group", toGroup: "Add to group", leaveGroup: "Remove from the group",
  groupName: "Name of the group", groupUnnamed: "Group", ungroup: "Ungroup", closeGroup: "Close the group", groupMenu: "Tab group",
  collapseGroup: "Collapse or expand the group", closeTab: "Close", groupColor: "Colour",
  c_grey: "Grey", c_blue: "Blue", c_red: "Red", c_yellow: "Yellow", c_green: "Green", c_pink: "Pink", c_purple: "Purple", c_cyan: "Cyan", c_orange: "Orange",
});
Object.assign(dockWords.el, {
  strip: "Καρτέλες πάνω", stripMove: "Καρτέλα πάνω", stripWorkspace: "Χώρος εργασίας", stripHint: "Σύρε εδώ μια προβολή για να μείνει καρτέλα πάνω",
  zoneStrip: "Ως καρτέλα πάνω", stripLabel: "Καρτέλες", newGroup: "Σε νέα ομάδα καρτελών", toGroup: "Στην ομάδα", leaveGroup: "Αφαίρεση από την ομάδα",
  groupName: "Όνομα ομάδας", groupUnnamed: "Ομάδα", ungroup: "Κατάργηση ομάδας", closeGroup: "Κλείσιμο της ομάδας", groupMenu: "Ομάδα καρτελών",
  collapseGroup: "Σύμπτυξη ή ανάπτυξη της ομάδας", closeTab: "Κλείσιμο", groupColor: "Χρώμα",
  c_grey: "Γκρι", c_blue: "Μπλε", c_red: "Κόκκινο", c_yellow: "Κίτρινο", c_green: "Πράσινο", c_pink: "Ροζ", c_purple: "Μωβ", c_cyan: "Κυανό", c_orange: "Πορτοκαλί",
});
// USER D247/D249: the open views grouped by course (or by kind), and gathered.
Object.assign(dockWords.en, {
  duplicate: "A second view of it", grouping: "Group the open views", g_course: "By course", g_kind: "By kind", g_manual: "By hand (tab groups)",
  foldOthers: "Fold the other courses’ tabs", gather: "⤓ Gather every window here", gathered: "Every window is back in the main window",
  nothingToGather: "No separate or in-app window is open", openViews: "Open", viewsCount: "{n} open views", closeKey: "Close all of these",
  coursePage: "The course’s page", expand: "Show the tabs", collapse: "Fold the tabs", chipHint: "click: fold or show the tabs · right click: more",
  k_courses: "Courses", k_files: "Files", k_writing: "Writing", k_community: "Community", k_tools: "Tools",
});
Object.assign(dockWords.el, {
  duplicate: "Δεύτερη προβολή του", grouping: "Ομαδοποίηση ανοιχτών προβολών", g_course: "Ανά μάθημα", g_kind: "Ανά είδος", g_manual: "Χειροκίνητα (ομάδες καρτελών)",
  foldOthers: "Σύμπτυξη των καρτελών των άλλων μαθημάτων", gather: "⤓ Μάζεμα όλων των παραθύρων εδώ", gathered: "Όλα τα παράθυρα γύρισαν στο κύριο παράθυρο",
  nothingToGather: "Δεν υπάρχει ανοιχτό ξεχωριστό ή εσωτερικό παράθυρο", openViews: "Ανοιχτά", viewsCount: "{n} ανοιχτές προβολές", closeKey: "Κλείσιμο όλων αυτών",
  coursePage: "Η σελίδα του μαθήματος", expand: "Εμφάνιση των καρτελών", collapse: "Σύμπτυξη των καρτελών", chipHint: "κλικ: σύμπτυξη ή εμφάνιση των καρτελών · δεξί κλικ: περισσότερα",
  k_courses: "Μαθήματα", k_files: "Αρχεία", k_writing: "Γραφή", k_community: "Κοινότητα", k_tools: "Εργαλεία",
});
const STRIP_ID = "strip";
const STRIP_COLORS = ["grey", "blue", "red", "yellow", "green", "pink", "purple", "cyan", "orange"]; // desmou.core.docking.STRIP_COLORS
const dockStrip = { shown: false, groups: [] }; // shown: a strip tab (not the workspace) fills the main area
const DOCK_AREAS = ["left", "right", "bottom"];
const DOCK_LIMIT = { views: 32, floats: 6 };
const dockClamp = (v, low, high) => Math.max(low, Math.min(high, v));
let dockFocus = null,
  dockSidebar = true,
  dockReady = false,
  dockDirty = false,
  dockTimer = 0,
  dockWriting = null,
  dockBlocked = false,
  dockRevision = null,
  dockPresets = [],
  dockUnavailable = 0,
  dockMessage = "loading",
  dockPresetBusy = false,
  dockTouched = false,
  dockBottom = 35,
  dockSidebarWidth = 270, // USER D173 (D175): the course sidebar's width (px), dragged at its edge
  dockGroupSerial = 0,
  dockDrag = null,
  dockMenuState = null,
  dockFrameZ = 10;
const dockMounts = new Map(); // view id -> mounted panel (moved between documents, never copied)
const dockFrames = new Map(); // group id -> in-app frame element in the main document
const dockArea = (id) => ({ id, place: id, tabs: [], active: null, geometry: null });
const dockTabs = () => groups.flatMap((g) => g.tabs);
// S2b (web/spaces.js): a view outside the current space is filtered out here, not closed; a separate window's are not filtered.
const dockVisible = (g) => g.tabs.filter((t) => t.visible !== false && !t.detached && (typeof spaceShows !== "function" || spaceShows(g, t)));
function dockGroup(x) {
  if (typeof x === "number") return groups[x];
  if (typeof x === "string") return groups.find((g) => g.id === x);
  return x && groups.includes(x) ? x : null;
}
const dockGroupOf = (id) => groups.find((g) => g.tabs.some((t) => t.id === id));
function dockGroupId(place) {
  let id;
  do id = place + "-" + ++dockGroupSerial;
  while (groups.some((g) => g.id === id));
  return id;
}
function dockNew(kind, ref = null) {
  let id;
  do {
    id = "view-" + ++serial;
  } while (dockTabs().some((t) => t.id === id));
  return {
    id,
    kind,
    course: kind === "course" || kind === "docs" ? ref : null, // docs: USER D249, one per course (or of all)
    ref: kind === "document" || kind === "editor" || kind === "profile" ? ref : null, // profile: D413 (a friend's id, or null for mine)
    visible: true,
    year: "",
    period: "",
    page: 1,
    zoom: 100,
    anchor: "left",
  };
}
function dockNormalize() {
  const mode = dockGrouping();
  dockGroupingNormalize(mode); // USER D249: by course or by kind, the tabs of one key side by side
  for (const g of groups) {
    const tabs = dockVisible(g);
    if (!tabs.some((t) => t.id === g.active)) g.active = tabs.at(-1)?.id ?? null;
  }
  for (let i = groups.length - 1; i >= DOCK_AREAS.length; i--)
    if (!groups[i].tabs.length) {
      const [g] = groups.splice(i, 1);
      windowsRelease(g);
      dockFrames.get(g.id)?.remove();
      dockFrames.delete(g.id);
    }
  dockStripNormalize();
  if (!groups.some((g) => g.active !== null)) {
    let t = dockTabs().find((t) => t.kind === "home" && !t.detached) || dockTabs().find((t) => !t.detached);
    if (!t) {
      t = dockNew("home");
      groups[0].tabs.push(t);
    }
    t.visible = true;
    dockGroupOf(t.id).active = t.id;
  }
  const max = maximized === null ? null : dockGroup(maximized);
  if (!max || max.place === "window" || max.place === STRIP_ID || !max.active) maximized = null;
  if (dockStrip.shown) dockFocus = dockGroup(STRIP_ID).active;
  else if (maximized !== null) dockFocus = max.active;
  else if (dockFocus === null || !groups.some((g) => g.active === dockFocus)) dockFocus = groups.find((g) => g.active !== null).active;
  dockGroupingFocus(mode);
}
function dockOpen(kind, ref = null, selection = null) {
  if (typeof spaceFor === "function") spaceFor(kind); // S2b: a view of the other space switches to it, and says so
  const mode = dockGrouping();
  let created = false;
  let t = ["home", "planner", "help", "navigator", "forum", "inbox", "coursemap", "organize", "github", "chat", "features", "connections", "feed", "imgtex"].includes(kind)
    ? dockTabs().find((v) => v.kind === kind)
    : kind === "docs"
      ? dockTabs().find((v) => v.kind === kind && (v.course || null) === (ref || null))
      : kind === "editor" || kind === "profile"
        ? dockTabs().find((v) => v.kind === kind && (v.ref || null) === (ref || null)) // D413: one view per profile (mine, or a friend's)
        : mode !== "manual" && (kind === "course" || kind === "document")
          ? dockReusable(kind, ref) // USER D249: the open view again, not a copy
          : null;
  if (t) {
    t.visible = true;
    dockGroupOf(t.id).active = t.id;
  } else {
    if (dockTabs().length >= DOCK_LIMIT.views) {
      dockMessage = "limit";
      dockStatus();
      return;
    }
    t = dockNew(kind, ref);
    created = true;
    const strip = dockStrip.shown && dockGroup(STRIP_ID);
    if (mode !== "manual" && dockPlaceNew(t, mode)) {
      // USER D249: beside the views of its course (or kind), wherever they are.
    } else if (strip) {
      // D188: while a strip tab is shown, a new view opens as the next tab at the top.
      strip.tabs.splice(strip.tabs.findIndex((v) => v.id === strip.active) + 1, 0, t);
      strip.active = t.id;
    } else {
      groups[0].tabs.push(t);
      groups[0].active = t.id;
    }
  }
  dockStripFollow(dockGroupOf(t.id));
  if (kind === "course" && selection) {
    t.year = selection.year || "";
    t.period = selection.period || "";
  }
  dockFocus = t.id;
  maximized = null;
  dockNormalize();
  render();
  dockChanged();
  windowsReveal(dockGroupOf(t.id));
  if (created && kind === "imgtex" && typeof imgtexPlaced === "function") imgtexPlaced(t.id); // D396 (I4): where the box opens is a setting
  if (typeof histNote === "function") histNote(); // S2a: back and forward (web/navhistory.js)
}
function dockMove(id, target, before = null) {
  const from = dockGroupOf(id),
    to = dockGroup(target);
  if (!from || !to || before === id) return false;
  const t = from.tabs.find((t) => t.id === id);
  if (t.visible === false || t.detached) return false;
  const at = from.tabs.indexOf(t);
  from.tabs = from.tabs.filter((v) => v !== t);
  if (from.active === id) from.active = dockSuccessor(from, t, at);
  const index = before === null ? -1 : to.tabs.findIndex((v) => v.id === before);
  to.tabs.splice(index < 0 ? to.tabs.length : index, 0, t);
  to.active = id;
  dockStripFollow(to); // D188: into the strip shows it; into an area shows the workspace
  dockFocus = id;
  maximized = null;
  dockNormalize();
  render();
  dockChanged();
  windowsReveal(to);
  if (typeof histNote === "function") histNote(); // S2a: back and forward (web/navhistory.js)
  return true;
}
function dockActivate(group, id) {
  const g = dockGroup(group);
  if (!g) return;
  const k = g.tabs.find((v) => v.id === id)?.kind;
  if (k && typeof spaceFor === "function" && g.place !== "window") spaceFor(k); // S2b
  g.active = id;
  dockStripFollow(g);
  dockFocus = id;
  dockNormalize();
  render();
  dockChanged();
  if (typeof histNote === "function") histNote(); // S2a: back and forward (web/navhistory.js)
}
function dockClose(group, t) {
  if (windowRecords.has(t.id)) {
    windowStatus("returnFirst");
    return;
  }
  windowHints.delete(t.id);
  if (t.planner?.pending) {
    dockMessage = "pending";
    dockStatus();
    return;
  }
  if (t.kind === "planner" && !plannerMayClose(t)) return;
  if (t.kind === "editor" && !docsMayClose(t)) return; // saves first, then closes itself
  const g = dockGroupOf(t.id);
  if (!g) return;
  const at = g.tabs.indexOf(t),
    was = g.active;
  g.tabs = g.tabs.filter((v) => v !== t);
  g.active = dockGrouping() === "manual" ? null : was === t.id ? dockSuccessor(g, t, at) : was; // by hand: as before
  maximized = null;
  dockUnmount(t.id);
  dockNormalize();
  render();
  dockChanged();
  if (typeof histNote === "function") histNote(); // S2a: back and forward (web/navhistory.js)
}
function dockToggle(kind) {
  const tabs = dockTabs().filter((t) => t.kind === kind);
  if (!tabs.length) {
    dockOpen(kind);
    return;
  }
  const show = !tabs.some((t) => t.visible !== false);
  for (const t of tabs) t.visible = show;
  if (show) {
    const t = tabs[0];
    dockGroupOf(t.id).active = t.id;
    dockFocus = t.id;
    maximized = null;
  }
  dockNormalize();
  render();
  dockChanged();
}
function dockViewport() {
  return { width: globalThis.innerWidth || 1280, height: globalThis.innerHeight || 800 };
}
function dockFloatGeometry(o = {}) {
  const { width: W, height: H } = dockViewport();
  const n = groups.filter((g) => g.place === "float").length;
  const width = Math.round(dockClamp(o.width ?? W * 0.42, 260, Math.max(260, W - 16)));
  const height = Math.round(dockClamp(o.height ?? H * 0.52, 180, Math.max(180, H - 16)));
  const x = Math.round(dockClamp(o.x ?? (W - width) / 2 + n * 28, 0, Math.max(0, W - width)));
  const y = Math.round(dockClamp(o.y ?? (H - height) / 3 + n * 28, 0, Math.max(0, H - 40)));
  return { x, y, width, height };
}
// One entry point for menu actions, keyboard alternatives and drag drops.
function dockPlace(id, place, opts = {}) {
  const t = dockTabs().find((v) => v.id === id),
    from = t && dockGroupOf(id);
  if (!t || t.visible === false || t.detached) return false;
  if (DOCK_AREAS.includes(place)) return dockMove(id, place, opts.before ?? null);
  if (place === "default") return dockMove(id, t.anchor || "left");
  if (place === "tab") return windowsState(dockGroup(opts.group)) !== "opening" && dockMove(id, opts.group, opts.before ?? null);
  if (place === "side") return dockMove(id, from.id === "left" ? "right" : "left");
  if (place === STRIP_ID) return dockStripPlace(id, opts.before ?? null);
  if (place === "float") {
    const geometry = dockFloatGeometry(opts);
    if (from.place === "float" && from.tabs.length === 1) {
      from.geometry = geometry;
      render();
      dockChanged();
      return true;
    }
    if (groups.filter((g) => g.place === "float").length >= DOCK_LIMIT.floats) {
      dockMessage = "floatLimit";
      dockStatus();
      return false;
    }
    const g = { id: dockGroupId("float"), place: "float", tabs: [], active: null, geometry };
    groups.push(g);
    if (!dockMove(id, g)) {
      dockNormalize();
      return false;
    }
    return true;
  }
  if (place === "window") return opts.screen ? (windowsOpenOnScreen(t), true) : windowsOpenView(t, opts);
  if (place === "anchor") {
    if (DOCK_AREAS.includes(from.id)) t.anchor = from.id;
    render();
    dockChanged();
    return true;
  }
  if (place === "max") return dockToggleMax(from), true;
  if (place === "close") return dockClose(from, t), true;
  return false;
}
function dockToggleMax(g) {
  if (!g?.active) return;
  if (g.place === "window" && windowsState(g) === "open") {
    windowsToggleMax(g);
    return;
  }
  if (g.place === "window" || g.place === STRIP_ID) return;
  if (DOCK_AREAS.includes(g.place)) dockStrip.shown = false; // D188: maximizing is about the workspace
  maximized = maximized === g.id ? null : g.id;
  dockFocus = g.active;
  render();
  dockChanged();
}
function dockResetPositions() {
  for (const g of [...groups])
    for (const t of [...g.tabs]) {
      if (t.detached) continue; // legacy native windows are returned explicitly
      const target = dockGroup(t.anchor || "left");
      if (target === g) continue;
      g.tabs = g.tabs.filter((v) => v !== t);
      if (g.active === t.id) g.active = null;
      target.tabs.push(t);
      if (t.visible !== false) target.active = t.id;
    }
  maximized = null;
  dockNormalize();
  render();
  dockChanged();
  dockMessage = "positionsReset";
  dockStatus();
}
// The saved in-app frame stays inside the bounds of desmou.core.docking (CSS pixels): at a
// very low browser zoom on a large display the viewport can exceed 16384 CSS pixels, and a
// frame beyond the bounds made every later layout save fail (D160). Restore clamps to the
// viewport anyway, so nothing visible is lost.
const dockFloatSaved = (q) => ({
  x: boundedInt(Math.round(q.x), -4096, 16384, 0),
  y: boundedInt(Math.round(q.y), -4096, 16384, 0),
  width: boundedInt(Math.round(q.width), 160, 16384, 640),
  height: boundedInt(Math.round(q.height), 120, 16384, 480),
});
function dockSavedGeometry(g) {
  if (DOCK_AREAS.includes(g.place) || g.place === STRIP_ID) return null;
  return g.place === "window" ? { ...windowsGeometry(g) } : dockFloatSaved(g.geometry);
}
function dockSnapshot(name = "Current") {
  dockNormalize();
  return {
    schema_version: 4,
    name,
    views: dockTabs().map((t) => ({
      id: t.id,
      kind: t.kind,
      ref: t.kind === "course" || t.kind === "docs" ? (t.course ?? null) : t.kind === "document" || t.kind === "editor" || t.kind === "profile" ? t.ref : null,
      visible: t.visible !== false,
      year: t.year,
      period: t.period,
      page: t.page,
      zoom: t.zoom,
      anchor: DOCK_AREAS.includes(t.anchor) ? t.anchor : "left",
    })),
    // A persisted snapshot is always restorable, even if separate windows are blocked.
    groups: groups.map((g) => ({
      id: g.id,
      place: g.place,
      tabs: g.tabs.map((t) => t.id),
      active: g.active ?? g.tabs.filter((t) => t.visible !== false).at(-1)?.id ?? null,
      geometry: dockSavedGeometry(g),
    })),
    split: Number($("split").value),
    bottom: dockBottom,
    maximized,
    active_view: dockFocus,
    sidebar_visible: dockSidebar,
    sidebar_width: dockSidebarWidth,
    ...(dockGroup(STRIP_ID)
      ? { strip: { shown: dockStrip.shown, groups: dockStrip.groups.map((g) => ({ id: g.id, name: g.name, color: g.color, collapsed: g.collapsed, views: [...g.views] })) } }
      : {}),
  };
}
// v2/v3 -> v4 (mirrors desmou.core.docking.migrate). v3 popup hints stay runtime hints.
function dockMigrate(value) {
  if (value?.schema_version === 4) return value;
  if (![2, 3].includes(value?.schema_version) || !Array.isArray(value.views) || value.groups?.length !== 2)
    throw Error("unsupported layout");
  return {
    schema_version: 4,
    name: value.name,
    views: value.views.map((v) => ({ ...v, anchor: "left" })),
    groups: [
      { id: "left", place: "left", tabs: value.groups[0].tabs, active: value.groups[0].active, geometry: null },
      { id: "right", place: "right", tabs: value.groups[1].tabs, active: value.groups[1].active, geometry: null },
      { id: "bottom", place: "bottom", tabs: [], active: null, geometry: null },
    ],
    split: value.split,
    bottom: 35,
    maximized: value.maximized === null || value.maximized === undefined ? null : DOCK_AREAS[value.maximized] ?? null,
    active_view: value.active_view,
    sidebar_visible: value.sidebar_visible,
    hints: value.floating || [],
  };
}
function dockRestore(value) {
  const v = dockMigrate(value);
  if (!Array.isArray(v.views) || !Array.isArray(v.groups) || v.groups.length < 3) throw Error("unsupported layout");
  const views = new Map(
    v.views.map((x) => [
      x.id,
      {
        id: x.id,
        kind: x.kind,
        course: x.kind === "course" || x.kind === "docs" ? x.ref : null,
        ref: x.kind === "document" || x.kind === "editor" || x.kind === "profile" ? x.ref : null,
        visible: x.visible,
        year: x.year,
        period: x.period,
        page: x.page,
        zoom: x.zoom,
        anchor: DOCK_AREAS.includes(x.anchor) ? x.anchor : "left",
      },
    ]),
  );
  const next = v.groups.map((g, i) => {
    if (i < 3 ? g.id !== DOCK_AREAS[i] || g.place !== DOCK_AREAS[i] : !["float", "window", STRIP_ID].includes(g.place)) throw Error("unsupported layout");
    return {
      id: g.id,
      place: g.place,
      tabs: g.tabs.map((id) => {
        const t = views.get(id);
        if (!t) throw Error("missing view");
        return t;
      }),
      active: g.active,
      geometry: g.geometry ? { ...g.geometry } : null,
    };
  });
  windowsReleaseAll();
  for (const id of [...dockMounts.keys()]) dockUnmount(id);
  groups.splice(0, groups.length, ...next);
  dockGroupSerial = 0;
  windowHints.clear();
  for (const hint of v.hints || []) {
    const { id, ...geometry } = hint;
    windowHints.set(id, geometry);
  }
  dockFocus = v.active_view;
  dockSidebar = v.sidebar_visible;
  maximized = v.maximized;
  dockBottom = v.bottom;
  dockSidebarWidth = v.sidebar_width ?? 270; // layouts saved before D175 have none
  dockStrip.shown = !!v.strip?.shown; // layouts saved before D188 have no strip
  dockStrip.groups = (v.strip?.groups || []).map((g) => ({ id: g.id, name: g.name, color: g.color, collapsed: g.collapsed, views: [...g.views] }));
  serial = 0;
  $("split").value = String(v.split);
  document.documentElement.style.setProperty("--split", v.split + "%");
  document.documentElement.style.setProperty("--bottom", v.bottom + "%");
  document.documentElement.style.setProperty("--sidebar", dockSidebarWidth + "px");
  dockNormalize();
  render();
}
function dockStatus() {
  const e = $("dock-status");
  if (e) e.textContent = dw(dockMessage) + (dockUnavailable ? " · " + dw("unavailable") + ": " + dockUnavailable : "");
}
function dockChanged() {
  if (childNonce) {
    childChanged();
    return;
  }
  dockTouched = true;
  if (!dockReady) return;
  dockDirty = true;
  if (dockBlocked) {
    dockStatus();
    return;
  }
  dockMessage = "unsaved";
  dockStatus();
  clearTimeout(dockTimer);
  dockTimer = setTimeout(() => {
    dockFlush();
  }, 300);
}
async function dockFlush() {
  clearTimeout(dockTimer);
  if (!dockReady || dockBlocked) return !dockDirty;
  if (dockPresetBusy) return false;
  if (dockWriting) {
    const ok = await dockWriting;
    return ok && (!dockDirty || (await dockFlush()));
  }
  if (!dockDirty) return true;
  dockDirty = false;
  const value = dockSnapshot();
  dockWriting = (async () => {
    try {
      const row = await api("/api/layout", { id: "current-layout", expected: dockRevision, value });
      dockRevision = row.revision;
      dockMessage = dockDirty ? "unsaved" : "saved";
      return true;
    } catch (e) {
      dockDirty = true;
      dockBlocked = e.status === 409;
      dockMessage = dockBlocked ? "conflict" : "error";
      return false;
    } finally {
      dockStatus();
    }
  })();
  const ok = await dockWriting;
  dockWriting = null;
  if (ok && dockDirty && !dockPresetBusy) {
    clearTimeout(dockTimer);
    dockTimer = setTimeout(() => {
      dockFlush();
    }, 300);
  }
  return ok && !dockDirty;
}
function dockMayReplace() {
  if (windowRecords.size) {
    windowStatus("returnFirst");
    return false;
  }
  if (dockTabs().some((t) => t.planner?.pending)) {
    dockMessage = "pending";
    dockStatus();
    return false;
  }
  return !dockTabs().some((t) => t.kind === "planner" && !plannerMayClose(t)) && confirm(dw("confirm"));
}
async function dockLoadState(initial = false) {
  if (!initial && !dockMayReplace()) return;
  clearTimeout(dockTimer);
  if (dockWriting) await dockWriting;
  try {
    const result = await (initial ? bootstrapAPI("/api/layout") : api("/api/layout"));
    dockRevision = result.revision;
    dockPresets = result.presets;
    dockUnavailable = result.unavailable;
    dockReady = true;
    dockBlocked = result.status === "unsupported";
    dockDirty = false;
    dockMessage = dockBlocked ? "unsupported" : "saved";
    if (!initial || !dockTouched) dockRestore(result.current);
    else {
      dockDirty = true;
      dockBlocked = true;
      dockMessage = "conflict";
    }
  } catch {
    dockReady = false;
    dockBlocked = true;
    dockMessage = "error";
  }
  dockToolbarUpdate();
  dockStatus();
}
async function dockSavePreset() {
  const name = $("layout-name").value.trim();
  if (!name || !dockReady || dockBlocked || dockPresetBusy || !(await dockFlush())) return;
  dockPresetBusy = true;
  dockToolbarUpdate();
  try {
    const row = await api("/api/layout", { id: crypto.randomUUID(), expected: null, value: dockSnapshot(name) });
    dockPresets.push(row);
    $("layout-name").value = "";
    dockMessage = "saved";
    dockToolbarUpdate();
    $("layout-presets").value = row.entity_id;
  } catch {
    dockMessage = "error";
  } finally {
    dockPresetBusy = false;
    dockToolbarUpdate();
    dockStatus();
    if (dockDirty) dockChanged();
  }
}
async function dockDeletePreset() {
  const row = dockPresets.find((r) => r.entity_id === $("layout-presets").value);
  if (!row || dockPresetBusy || !confirm(dw("delete")) || !(await dockFlush())) return;
  dockPresetBusy = true;
  dockToolbarUpdate();
  try {
    await api("/api/layout", { id: row.entity_id, expected: row.revision, value: null });
    dockPresets = dockPresets.filter((r) => r !== row);
    dockMessage = "saved";
  } catch {
    dockMessage = "error";
  } finally {
    dockPresetBusy = false;
    dockToolbarUpdate();
    dockStatus();
    if (dockDirty) dockChanged();
  }
}
function dockLoadPreset() {
  const row = dockPresets.find((r) => r.entity_id === $("layout-presets").value);
  if (!row || !dockMayReplace()) return;
  dockRestore(row.value);
  dockChanged();
}
function dockReset() {
  if (!dockReady || !dockMayReplace()) return;
  if (dockBlocked && dockMessage === "conflict") return;
  dockBlocked = false;
  windowHints.clear();
  windowsReleaseAll();
  groups.splice(DOCK_AREAS.length);
  dockStrip.shown = false;
  dockStrip.groups = [];
  groups.forEach((g) => {
    g.tabs = [];
    g.active = null;
  });
  dockSidebar = true;
  maximized = null;
  serial = 0;
  dockBottom = 35;
  dockSidebarWidth = 270;
  $("split").value = "50";
  document.documentElement.style.setProperty("--split", "50%");
  document.documentElement.style.setProperty("--bottom", "35%");
  document.documentElement.style.setProperty("--sidebar", "270px");
  dockFocus = null;
  dockOpen("home");
}
function dockToolbar() {
  const menu = node("details");
  menu.id = "view-menu";
  const summary = node("summary");
  summary.dataset.dockLabel = "view";
  menu.append(summary);
  const body = node("div");
  body.className = "view-menu-body";
  menu.append(body);
  const heading = node("strong");
  heading.dataset.dockLabel = "panels";
  body.append(heading);
  for (const [id, label, fn] of [
    [
      "toggle-sidebar",
      "sidebar",
      () => {
        dockSidebar = !dockSidebar;
        render();
        dockChanged();
      },
    ],
    ["toggle-planner", "planner", () => dockToggle("planner")],
    ["toggle-help", "help", () => dockToggle("help")],
    ["reset-positions", "resetPositions", dockResetPositions],
    ["gather-views", "gather", dockGather],
  ]) {
    const b = button("", fn);
    b.id = id;
    b.dataset.dockLabel = label;
    body.append(b);
  }
  // USER D249: how the open views are grouped (also in Settings).
  const glabel = node("label");
  glabel.htmlFor = "dock-grouping";
  glabel.dataset.dockLabel = "grouping";
  const grouping = node("select");
  grouping.id = "dock-grouping";
  grouping.onchange = () => dockSetGrouping({ grouping: grouping.value });
  const flabel = node("label");
  flabel.className = "dock-fold-label";
  const fold = node("input");
  fold.type = "checkbox";
  fold.id = "dock-fold";
  fold.onchange = () => dockSetGrouping({ collapse_others: fold.checked });
  const ftext = node("span");
  ftext.dataset.dockLabel = "foldOthers";
  flabel.append(fold, ftext);
  body.append(glabel, grouping, flabel);
  const label = node("label");
  label.htmlFor = "layout-presets";
  label.dataset.dockLabel = "presets";
  const presets = node("select");
  presets.id = "layout-presets";
  body.append(label, presets);
  const name = node("input");
  name.id = "layout-name";
  name.maxLength = 100;
  body.append(name);
  const actions = node("div");
  actions.className = "view-menu-actions";
  for (const [id, label, fn] of [
    ["save-layout", "save", dockSavePreset],
    ["load-layout", "load", dockLoadPreset],
    ["delete-layout", "remove", dockDeletePreset],
    ["reset-layout", "reset", dockReset],
    ["save-current", "saveCurrent", dockFlush],
    ["reload-layout", "reload", () => dockLoadState()],
  ]) {
    const b = button("", fn);
    b.id = id;
    b.dataset.dockLabel = label;
    actions.append(b);
  }
  body.append(actions);
  const status = node("span");
  status.id = "dock-status";
  status.setAttribute("role", "status");
  document.querySelector(".toolbar").append(menu, status);
  menusAutoClose(document);
  foldObserve(document);
  dockBoot();
}
// USER D111 (D112): every section heading of a view (h2/h3/h4) gets ▾/▸ that hides what follows it,
// up to the next heading (or section box) of the same or a higher level. Remembered per view
// kind and heading text for this session; re-applied when a view redraws itself.
const foldState = new Map();
const FOLD_SKIP = ".cm-big-head,.dock-head,.planner-head,.docs-head,.docs-ed-head,.navigator-a,.md-preview,.fv-text,dialog,.dock-menu,.dt-panel,.chat-root,.k-course-h,.k-stats,.pp-root,.pp-feed-head"; // .pp-root, .pp-feed-head: D413; .chat-root: USER D186; .k-course-h, .k-stats: D3d, G3 (web/shell.js)
function foldKey(h) {
  const panel = h.closest(".panel");
  const t = panel?.dataset.panelView ? dockTabs().find((v) => v.id === panel.dataset.panelView) : null;
  return (t?.kind || "") + "\n" + h.dataset.foldText;
}
function foldLevel(e) {
  return e && /^H[1-6]$/.test(e.tagName) ? +e.tagName[1] : 0;
}
function foldApply(h) {
  const closed = foldState.get(foldKey(h)) === true,
    level = foldLevel(h);
  for (let n = h.nextElementSibling; n; n = n.nextElementSibling) {
    const own = foldLevel(n) || foldLevel(n.firstElementChild);
    if (own && own <= level) break;
    n.classList.toggle("fold-hidden", closed);
  }
  h.querySelector(":scope > .fold-toggle")?.setAttribute("aria-expanded", String(!closed)); // ▾/▸ drawn by CSS
}
let foldSeq = 0;
function foldEnhance(root) {
  const heads = root.matches?.("h2,h3,h4") ? [root] : [...(root.querySelectorAll?.("h2,h3,h4") || [])];
  for (const h of heads) {
    if (!h.closest(".panel") || h.querySelector(":scope > .fold-toggle") || h.closest(FOLD_SKIP) || !h.nextElementSibling) continue;
    if (h.parentElement?.classList.contains("panel") && h === h.parentElement.firstElementChild) continue; // the view's title
    h.dataset.foldText = h.textContent.trim().slice(0, 120);
    // The heading keeps its own text as its accessible name and textContent: the toggle has
    // no text (CSS draws the arrow) and the heading is labelled by a span with its words.
    const words = h.ownerDocument.createElement("span");
    words.id = "fold-" + ++foldSeq;
    words.append(...h.childNodes);
    h.append(words);
    h.setAttribute("aria-labelledby", words.id);
    const b = h.ownerDocument.createElement("button");
    b.type = "button";
    b.className = "fold-toggle";
    b.setAttribute("aria-label", (lang === "el" ? "Απόκρυψη / εμφάνιση: " : "Hide / show: ") + h.dataset.foldText);
    b.onclick = (e) => {
      e.stopPropagation();
      const k = foldKey(h);
      foldState.set(k, foldState.get(k) !== true);
      foldApply(h);
    };
    h.prepend(b);
    foldApply(h);
  }
}
function foldObserve(doc) {
  if (doc.foldObserved || !doc.body) return;
  doc.foldObserved = true;
  const seen = new Set();
  const flush = () => {
    const roots = [...seen];
    seen.clear();
    for (const r of roots) if (r.isConnected) foldEnhance(r);
    // A heading drawn before its section's content: re-apply the remembered state.
    for (const h of doc.querySelectorAll(".panel .fold-toggle")) if (foldState.get(foldKey(h.parentElement)) === true) foldApply(h.parentElement);
  };
  new (doc.defaultView || window).MutationObserver((records) => {
    let queued = seen.size > 0;
    for (const r of records) for (const n of r.addedNodes) if (n.nodeType === 1 && !n.classList?.contains("fold-toggle")) seen.add(n);
    if (!queued && seen.size) queueMicrotask(flush);
  }).observe(doc.body, { childList: true, subtree: true });
  foldEnhance(doc.body);
}
// USER D111: the toolbar menus (<details>: View, Windows) close on Escape or a click
// elsewhere, and opening one closes the other. Escape goes to an open menu first.
function menusAutoClose(doc) {
  if (doc.menusAutoClose) return;
  doc.menusAutoClose = true;
  const open = () => [...doc.querySelectorAll(".toolbar details[open]")];
  doc.addEventListener(
    "pointerdown",
    (e) => {
      // D346: a press on another menu's own summary does not close the open one: in the «⋮» menu the open body would collapse, the
      // summary would move away under the pointer and the click would be lost; the other menu's `toggle` (below) closes it instead.
      for (const d of open()) if (!d.contains(e.target) && !e.target.closest?.('.toolbar summary')) d.open = false;
    },
    true,
  );
  doc.addEventListener(
    "keydown",
    (e) => {
      if (e.key !== "Escape" || doc.querySelector("dialog[open]")) return; // a dialog takes Escape first
      const list = open();
      if (!list.length) return;
      e.preventDefault();
      e.stopPropagation();
      for (const d of list) {
        d.open = false;
        d.querySelector("summary")?.focus({ preventScroll: true });
      }
    },
    true,
  );
  doc.addEventListener(
    "toggle",
    (e) => {
      const d = e.target;
      if (d?.tagName === "DETAILS" && d.open && d.closest(".toolbar")) for (const o of open()) if (o !== d) o.open = false;
    },
    true,
  );
}
function dockToolbarUpdate() {
  if (!$("view-menu")) return;
  document.querySelectorAll("[data-dock-label]").forEach((e) => (e.textContent = dw(e.dataset.dockLabel)));
  $("layout-name").placeholder = dw("name");
  $("layout-name").setAttribute("aria-label", dw("name"));
  const p = $("layout-presets"),
    old = p.value;
  p.replaceChildren(...select([["", dw("choose")], ...dockPresets.map((r) => [r.entity_id, r.value.name])], old, () => {}).children);
  p.value = old;
  for (const id of ["save-layout", "load-layout", "delete-layout", "save-current"])
    $(id).disabled = !dockReady || dockBlocked || dockPresetBusy;
  $("reset-layout").disabled = !dockReady || dockPresetBusy || (dockBlocked && dockMessage === "conflict");
  $("reload-layout").disabled = dockPresetBusy;
  const grouping = $("dock-grouping");
  if (grouping) {
    const mode = dockGrouping();
    grouping.replaceChildren(...["course", "kind", "manual"].map((v) => {
      const o = node("option", dw("g_" + v));
      o.value = v;
      return o;
    }));
    grouping.value = mode;
    grouping.disabled = typeof settingsLoaded === "undefined" || !settingsLoaded;
    $("dock-fold").checked = dockFoldOthers();
    $("dock-fold").disabled = grouping.disabled || mode !== "course";
  }
  for (const [id, on] of [
    ["toggle-sidebar", dockSidebar],
    ["toggle-planner", dockTabs().some((t) => t.kind === "planner" && t.visible !== false)],
    ["toggle-help", dockTabs().some((t) => t.kind === "help" && t.visible !== false)],
  ])
    $(id).setAttribute("aria-pressed", String(on));
  const resize = $("bottom-resize");
  if (resize) {
    resize.setAttribute("aria-label", dw("bottomSize"));
    resize.setAttribute("aria-valuenow", String(dockBottom));
  }
  const side = $("sidebar-resize");
  if (side) {
    side.setAttribute("aria-label", dw("sidebarSize"));
    side.setAttribute("aria-valuenow", String(dockSidebarWidth));
  }
  const split = $("split-resize");
  if (split) {
    split.setAttribute("aria-label", dw("splitSize"));
    split.setAttribute("aria-valuenow", $("split").value);
  }
  dockStatus();
}
function dockTitle(t) {
  return t.kind === "course"
    ? data?.courses.find((c) => c.id === t.course)?.title || tr("unknown")
    : t.kind === "document"
      ? dw("document") + " · " + (t.ref.path || t.ref.name).split("/").at(-1)
      : t.kind === "editor"
        ? "✎ " + docsTitle(t.ref)
        : t.kind === "profile" && typeof peopleTitle === "function"
          ? peopleTitle(t.ref)
        : t.kind === "docs" && t.course
          ? tr(t.kind) + " · " + dockCourseTitle(t.course)
          : tr(t.kind);
}
function dockPlaceName(g) {
  if (DOCK_AREAS.includes(g.place)) return dw("area_" + g.place);
  return g.place === "float" ? dw("inApp") : dw("window");
}
function dockDocument(panel, t) {
  // T007 slice 2 (D109): PDFs in the sandboxed PDF viewer, every other file in the file viewer.
  if (typeof fvIsPdf !== "function" || fvIsPdf(t.ref)) pdfPanel(panel, t);
  else filePanel(panel, t);
}
// ---------------------------------------------------------------- mounting
function dockMountContent(panel, t) {
  if (t.kind === "home") home(panel);
  else if (t.kind === "help") helpPanel(panel);
  else if (t.kind === "planner") plannerPanel(panel, t);
  else if (t.kind === "document") dockDocument(panel, t);
  else if (t.kind === "navigator") navigatorPanel(panel, t);
  else if (t.kind === "forum") forumPanel(panel, t);
  else if (t.kind === "inbox") inboxPanel(panel, t);
  else if (t.kind === "docs") docsPanel(panel, t);
  else if (t.kind === "editor") docsEditorPanel(panel, t);
  else if (t.kind === "coursemap") coursemapPanel(panel, t);
  else if (t.kind === "organize") organizePanel(panel, t);
  else if (t.kind === "github") wfPanel(panel, t);
  else if (t.kind === "chat") chatPanel(panel, t); // USER D186
  else if (t.kind === "features") featuresPanel(panel, t); // USER D216
  else if (t.kind === "connections") connectionsPanel(panel, t); // D7 (D325)
  else if (t.kind === "feed") feedPanel(panel, t); // plan D (D360)
  else if (t.kind === "profile") profilePanel(panel, t); // D413 (S1): my profile or a friend's
  else if (t.kind === "imgtex") imgtexPanel(panel, t); // image → equation (D386)
  else coursePanel(panel, t);
}
function dockUnmount(id) {
  const m = dockMounts.get(id);
  if (!m) return;
  dockMounts.delete(id);
  stopMotion(m.panel);
  m.panel.remove();
}
function dockDetachPanel(panel) {
  const m = dockMounts.get(panel.dataset.panelView);
  if (m && panel.isConnected) m.scroll = panel.scrollTop;
  panel.remove();
}
// Places [head, panel] in a group section, moving (adopting) the mounted panel when it
// changes document instead of re-creating it; the scroll offset survives the move.
function dockPlaceChildren(section, head, panel) {
  for (const c of [...section.children]) {
    if (c === panel) continue;
    if (c.classList.contains("panel")) dockDetachPanel(c);
    else if (c.classList.contains("dock-head")) c.remove();
  }
  const before = section.querySelector(":scope > .frame-h");
  if (panel.parentNode !== section) {
    const m = dockMounts.get(panel.dataset.panelView);
    if (panel.isConnected && m) m.scroll = panel.scrollTop;
    if (panel.ownerDocument !== section.ownerDocument) {
      section.ownerDocument.adoptNode(panel);
      panel.onDocumentChange?.();
    }
    section.insertBefore(panel, before);
    if (m?.scroll) panel.scrollTop = m.scroll;
  }
  section.insertBefore(head, panel);
}
function dockClearSection(section) {
  for (const c of [...section.children]) {
    if (c.classList.contains("panel")) dockDetachPanel(c);
    else if (c.classList.contains("dock-head") || c.classList.contains("frame-banner")) c.remove();
  }
}
function dockRenderGroup(g, section, t) {
  const head = dockHead(g, t);
  const key = [t, lang, data, t.year, t.period, connected, active, reading, staticHome];
  let m = dockMounts.get(t.id);
  // Home owns a WebGL canvas and document-bound listeners: remount it in a new document.
  if (m && !(m.key.every((v, j) => v === key[j]) && (m.panel.ownerDocument === section.ownerDocument || t.kind !== "home"))) {
    dockUnmount(t.id);
    m = null;
  }
  let fresh = false;
  if (!m) {
    const panel = node("div");
    panel.className = "panel";
    panel.dataset.panelView = t.id;
    m = { panel, key, scroll: 0 };
    dockMounts.set(t.id, m);
    fresh = true;
  }
  dockPlaceChildren(section, head, m.panel);
  const banner = section.querySelector(":scope > .frame-banner");
  if (banner) section.insertBefore(banner, head);
  if (fresh) dockMountContent(m.panel, t);
}
function dockTool(action, symbol, label, fn, t) {
  const b = button(symbol, fn);
  b.dataset.dockAction = action;
  b.dataset.actionView = t.id;
  b.title = label;
  b.setAttribute("aria-label", label);
  b.className = "dock-tool";
  return b;
}
// A restored tab can be outside the strip after a viewport resize without a render.
function dockRevealTab(tabs, open) {
  if (!open || !tabs.isConnected || tabs.scrollWidth <= tabs.clientWidth) return;
  const r = open.getBoundingClientRect(), box = tabs.getBoundingClientRect();
  const margin = Math.min(24, Math.max(0, box.width - r.width));
  if (r.left < box.left || r.width > box.width) tabs.scrollLeft += r.left - box.left - margin;
  else if (r.right > box.right) tabs.scrollLeft += r.right - box.right + margin;
}
function dockHead(g, t) {
  const head = node("div");
  head.className = "dock-head";
  head.dataset.group = g.id;
  const tabs = node("div");
  tabs.className = "tabs";
  const grip = dockTool("drag", "⠿", dw("dragView"), (e) => dockMenuOpen(g.id, t.id, e.currentTarget), t);
  grip.classList.add("dock-grip");
  dockDragSource(grip, t.id, g.id);
  tabs.append(grip);
  if (g.place === STRIP_ID) {
    // D188: the strip itself lists the tabs; the view's head keeps its title and tools.
    const title = node("span", dockTitle(t));
    title.className = "dock-strip-title";
    tabs.append(title);
  }
  const mode = dockGrouping();
  let lastKey;
  for (const v of g.place === STRIP_ID ? [] : dockVisible(g)) {
    // USER D249: a chip before the tabs of each course (or kind); a folded run shows only its shown tab.
    const key = dockKeyOf(v, mode);
    if (key !== null && key !== lastKey) tabs.append(dockChip(g, key));
    lastKey = key;
    if (dockFolded(key) && v !== t) continue;
    const b = button(dockTabTitle(v, key), () => dockActivate(g.id, v.id));
    b.dataset.view = v.id;
    b.title = dockTitle(v);
    b.className = "dock-tab" + (key === null ? "" : " keyed tg-" + dockKeyColor(key));
    b.setAttribute("aria-pressed", String(v === t));
    dockDragSource(b, v.id, g.id);
    // USER D113: right click (or the context-menu key) on a tab opens its menu with the close options.
    b.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      dockMenuOpen(g.id, v.id, b, { tab: true });
    });
    tabs.append(b);
  }
  const actions = node("div");
  actions.className = "tabs dock-actions";
  const docked = DOCK_AREAS.includes(g.place);
  const tools = [
    docked
      ? ["float", "⇱", dw("floatIn"), () => dockPlace(t.id, "float")]
      : ["home", "⇲", dw("toDefault") + " (" + dw("area_" + t.anchor) + ")", () => dockPlace(t.id, "default")],
  ];
  if (g.place !== "window" && windowsCanOpen(t)) tools.push(["detach", "⧉", ww("detach"), () => windowsDetach(t)]);
  if (g.id === "left" || g.id === "right") tools.push(["move", "⇆", tr("move"), () => dockMove(t.id, g.id === "left" ? "right" : "left")]);
  if (g.place !== STRIP_ID) tools.push(["max", "⛶", tr("max"), () => dockToggleMax(g)]);
  tools.push(
    ["menu", "▾", dw("placement"), (e) => dockMenuOpen(g.id, t.id, e.currentTarget)],
    ["close", "✕", tr("close"), () => dockClose(g, t)],
  );
  for (const [action, symbol, label, fn] of tools) actions.append(dockTool(action, symbol, label, fn, t));
  head.append(tabs, actions);
  // D385: tabs keep a width that reads and the strip scrolls sideways (web/social.css); the open tab is brought into view, only the strip scrolls.
  tabs.addEventListener("focusin", (event) => dockRevealTab(tabs, event.target));
  if (typeof requestAnimationFrame === "function")
    requestAnimationFrame(() => dockRevealTab(tabs, tabs.querySelector(".dock-tab[aria-pressed=true]")));
  if (g.place === "float")
    head.addEventListener("pointerdown", (e) => {
      if (e.target === head || e.target === tabs) dockDragBegin(e, head, t.id, g.id, true);
    });
  return head;
}
function dockSection(g) {
  if (DOCK_AREAS.includes(g.place)) return $(g.place);
  if (g.place === STRIP_ID) return $("strip-page");
  if (g.place === "window") {
    const state = windowsState(g);
    if (state === "open") return windowsSection(g);
    if (state === "opening") return null;
  }
  let frame = dockFrames.get(g.id);
  if (!frame) {
    frame = dockFrameCreate(g.id);
    dockFrames.set(g.id, frame);
    $("floats").append(frame);
  }
  const pending = g.place === "window";
  frame.classList.toggle("pending-window", pending);
  let banner = frame.querySelector(":scope > .frame-banner");
  if (pending && !banner) {
    banner = node("div");
    banner.className = "frame-banner";
    frame.prepend(banner);
  }
  if (!pending) banner?.remove();
  if (banner) {
    const reopen = button("↗ " + dw("reopen"), () => windowsOpenGroup(dockGroup(g.id)));
    reopen.dataset.dockAction = "reopen";
    banner.replaceChildren(node("span", dw("savedWindow")), reopen);
  }
  dockFrameApply(g, frame);
  return frame;
}
function dockRender() {
  // Replacing a captured tab during a background redraw cancels its release
  // (and with it the user gesture needed by window.open). Coalesce redraws
  // until release, but cancel immediately if the underlying view went away.
  if (dockDrag) {
    const d = dockDrag;
    if (d.el.isConnected && dockTabs().includes(d.t) && dockGroup(d.g.id) === d.g &&
        d.g.tabs.includes(d.t) && d.t.visible !== false && !d.t.detached && connected) {
      d.repaint = true;
      return;
    }
    dockDragEnd(d, null, true);
  }
  dockMenuClose();
  dockNormalize();
  const focus = windowsDocs().map((doc) => {
    const a = doc.activeElement;
    return {
      doc,
      el: a,
      view: a?.dataset?.view,
      action: a?.dataset?.dockAction,
      actionView: a?.dataset?.actionView,
      panelView: a?.closest?.(".panel")?.dataset?.panelView,
      field: a?.getAttribute?.("aria-label"),
    };
  });
  const shown = new Set();
  for (const g of groups) {
    const section = dockSection(g);
    if (!section) {
      if (g.active) shown.add(g.active); // window still opening: keep the mounted panel alive
      continue;
    }
    section.dataset.group = g.id;
    if (DOCK_AREAS.includes(g.place)) dockNativeDropTarget(section, g.id);
    const t = dockVisible(g).find((v) => v.id === g.active);
    const hidden = !t || (DOCK_AREAS.includes(g.place) && maximized !== null && maximized !== g.id) || (g.place === STRIP_ID && !dockStrip.shown);
    section.hidden = hidden;
    section.classList.toggle("maximized", maximized === g.id);
    if (hidden) {
      dockClearSection(section);
      continue;
    }
    dockRenderGroup(g, section, t);
    shown.add(t.id);
  }
  for (const id of [...dockMounts.keys()]) if (!shown.has(id)) dockUnmount(id);
  for (const [id, frame] of dockFrames)
    if (!groups.some((g) => g.id === id && (g.place === "float" || windowsState(g) === "pending"))) {
      dockClearSection(frame);
      frame.remove();
      dockFrames.delete(id);
    }
  const stripPage = $("strip-page");
  if (stripPage && !dockGroup(STRIP_ID)) {
    stripPage.hidden = true;
    dockClearSection(stripPage);
  }
  $("docks").classList.toggle("strip-covered", dockStrip.shown);
  dockStripRender();
  const docks = $("docks"),
    shownArea = (id) => !$(id).hidden;
  docks.classList.toggle("single", !(shownArea("left") && shownArea("right")));
  docks.classList.toggle("no-top", !shownArea("left") && !shownArea("right"));
  docks.classList.toggle("no-bottom", !shownArea("bottom"));
  const resize = $("bottom-resize");
  if (resize) resize.hidden = !shownArea("bottom") || (!shownArea("left") && !shownArea("right"));
  const splitResize = $("split-resize");
  if (splitResize) splitResize.hidden = !(shownArea("left") && shownArea("right"));
  const empty = $("docks-empty");
  if (empty) {
    empty.hidden = DOCK_AREAS.some(shownArea) || [...dockFrames.values()].some((f) => !f.hidden);
    empty.replaceChildren(node("p", dw("empty")), button(dw("resetPositions"), dockResetPositions));
  }
  const sidebar = document.querySelector("aside");
  sidebar.hidden = !dockSidebar;
  const sideResize = $("sidebar-resize");
  if (sideResize) sideResize.hidden = !dockSidebar;
  document.querySelector(".layout").classList.toggle("sidebar-hidden", !dockSidebar);
  dockOpenList();
  windowsRenderTitles();
  dockToolbarUpdate();
  windowMenuUpdate();
  for (const f of focus) {
    if (!f.el || f.el.isConnected) continue;
    const all = (sel) => windowsDocs().flatMap((doc) => [...doc.querySelectorAll(sel)]);
    let next = f.view ? all("[data-view]").find((b) => b.dataset.view === f.view) : null;
    if (!next && f.action)
      next = all("[data-dock-action]").find((b) => b.dataset.dockAction === f.action && b.dataset.actionView === f.actionView);
    if (!next && f.panelView && f.field) {
      const panel = all("[data-panel-view]").find((p) => p.dataset.panelView === f.panelView);
      next = [...(panel?.querySelectorAll("[aria-label]") || [])].find((e) => e.getAttribute("aria-label") === f.field);
    }
    if (!next && (f.action || f.view)) next = all("[data-view]").find((b) => b.dataset.view === dockFocus);
    if (next && (next.ownerDocument === f.doc || f.doc === document)) next.focus({ preventScroll: true });
  }
}
// ---------------------------------------------------------------- in-app frames
function dockFrameCreate(id) {
  const f = node("section");
  f.className = "dock-group dock-float";
  f.dataset.group = id;
  f.setAttribute("aria-label", dw("inApp"));
  for (const dir of ["n", "s", "e", "w", "ne", "nw", "se", "sw"]) {
    const h = node("div");
    h.className = "frame-h frame-" + dir;
    h.dataset.frame = dir;
    h.title = dw("resize");
    h.addEventListener("pointerdown", (e) => dockFrameResize(e, id, dir));
    f.append(h);
  }
  f.addEventListener("pointerdown", () => (f.style.zIndex = String(++dockFrameZ)), true);
  f.addEventListener("dblclick", (e) => {
    if (e.target.closest(".dock-head") && !e.target.closest("button")) dockToggleMax(dockGroup(id));
  });
  return f;
}
// D355: the header's buttons (☰, the search, «⋮») must stay reachable, so a saved window that is not open, a placeholder shown where the
// window would appear, never covers the header. (A floating view the person placed is theirs to move.)
function dockHeaderBottom() {
  return Math.ceil(document.querySelector("body>header")?.getBoundingClientRect().bottom || 0);
}
function dockFrameRect(g) {
  const { width: W, height: H } = dockViewport();
  if (maximized === g.id) {
    const r = $("docks").getBoundingClientRect();
    return { x: r.left, y: r.top, width: r.width, height: r.height };
  }
  let q = g.geometry;
  if (g.place === "window") {
    // A saved window that is not open is shown where it would appear, inside the app.
    const o = windowsOrigin(window);
    q = { x: q.x - o.x, y: q.y - o.y, width: Math.min(q.width, W * 0.6), height: Math.min(q.height, H * 0.6) };
  }
  const width = dockClamp(q.width, 240, Math.max(240, W - 8)),
    height = dockClamp(q.height, 160, Math.max(160, H - 8));
  const top = g.place === "window" ? dockHeaderBottom() : 0;
  return { x: dockClamp(q.x, 0, Math.max(0, W - width)), y: dockClamp(q.y, top, Math.max(top, H - 40)), width, height };
}
function dockFrameApply(g, frame = dockFrames.get(g.id), rect = dockFrameRect(g)) {
  if (!frame) return;
  frame.style.left = Math.round(rect.x) + "px";
  frame.style.top = Math.round(rect.y) + "px";
  frame.style.width = Math.round(rect.width) + "px";
  frame.style.height = Math.round(rect.height) + "px";
}
function dockFrameResize(e, id, dir) {
  const g = dockGroup(id),
    h = e.currentTarget;
  if (e.button !== 0 || !g || g.place !== "float" || maximized === g.id) return;
  e.preventDefault();
  e.stopPropagation();
  try {
    h.setPointerCapture(e.pointerId);
  } catch {
    return;
  }
  const r0 = dockFrameRect(g),
    x0 = e.clientX,
    y0 = e.clientY,
    { width: W, height: H } = dockViewport();
  let q = null,
    raf = 0;
  const move = (ev) => {
    const dx = ev.clientX - x0,
      dy = ev.clientY - y0;
    let { x, y, width, height } = r0;
    if (dir.includes("e")) width = dockClamp(r0.width + dx, 240, W - x);
    if (dir.includes("s")) height = dockClamp(r0.height + dy, 160, H - y);
    if (dir.includes("w")) {
      x = dockClamp(r0.x + dx, 0, r0.x + r0.width - 240);
      width = r0.width + r0.x - x;
    }
    if (dir.includes("n")) {
      y = dockClamp(r0.y + dy, 0, r0.y + r0.height - 160);
      height = r0.height + r0.y - y;
    }
    q = { x: Math.round(x), y: Math.round(y), width: Math.round(width), height: Math.round(height) };
    if (!raf) raf = requestAnimationFrame(() => ((raf = 0), q && dockFrameApply(g, undefined, q)));
  };
  const up = () => {
    h.removeEventListener("pointermove", move);
    h.removeEventListener("pointerup", up);
    h.removeEventListener("pointercancel", up);
    if (raf) cancelAnimationFrame(raf);
    if (q && dockGroup(id) === g) {
      g.geometry = q;
      dockFrameApply(g);
      dockChanged();
    }
  };
  h.addEventListener("pointermove", move);
  h.addEventListener("pointerup", up);
  h.addEventListener("pointercancel", up);
}
// ---------------------------------------------------------------- placement menu
function dockMenuClose(refocus = false) {
  const s = dockMenuState;
  if (!s) return;
  dockMenuState = null;
  s.off();
  s.menu.remove();
  if (refocus)
    windowsDocs()
      .flatMap((doc) => [...doc.querySelectorAll('[data-dock-action="menu"]')])
      .find((b) => b.dataset.actionView === s.view)
      ?.focus();
}
function dockMenuOpen(gid, id, anchor, how = {}) {
  dockMenuClose();
  const g = dockGroup(gid),
    t = dockTabs().find((v) => v.id === id);
  if (!g || !t || !anchor?.isConnected) return;
  const doc = anchor.ownerDocument,
    win = doc.defaultView;
  const menu = node("div");
  menu.className = "dock-menu";
  menu.setAttribute("role", "menu");
  menu.setAttribute("aria-label", dw("placement") + ": " + dockTitle(t));
  menu.dataset.menuView = id;
  const item = (place, label, opts = {}, disabled = false) => {
    const b = button(label, () => {
      dockMenuClose();
      dockPlace(id, place, opts);
    });
    b.setAttribute("role", "menuitem");
    b.dataset.place = opts.screen ? "screen" : place + (opts.group ? ":" + opts.group : "");
    b.disabled = disabled;
    menu.append(b);
  };
  const single = g.tabs.length === 1;
  item("default", "⇲ " + dw("toDefault") + " · " + dw("area_" + t.anchor), {}, g.id === t.anchor);
  item("left", dw("dockLeft"), {}, g.id === "left");
  item("right", dw("dockRight"), {}, g.id === "right");
  item("bottom", dw("dockBottom"), {}, g.id === "bottom");
  item("float", "⇱ " + dw("floatIn"), {}, g.place === "float" && single);
  item("window", "⧉ " + dw("window"), {}, !windowsCanOpen(t) || (g.place === "window" && single));
  item("window", "🖵 " + dw("screen"), { screen: true }, !windowsCanOpen(t) || (g.place === "window" && single));
  for (const o of groups) {
    const other = o.active && dockTabs().find((v) => v.id === o.active);
    if (o !== g && other && windowsState(o) !== "opening")
      item("tab", dw("tabWith") + " " + dockTitle(other) + " · " + dockPlaceName(o), { group: o.id });
  }
  item(STRIP_ID, "⤒ " + dw("stripMove"), {}, g.place === STRIP_ID);
  item("side", dw("side"));
  if (DOCK_AREAS.includes(g.id) && t.anchor !== g.id) item("anchor", dw("setDefault"));
  item("max", "⛶ " + tr("max"), {}, g.place === "window" && windowsState(g) !== "open");
  item("close", "✕ " + tr("close"));
  // Closing several tabs of this group (D113): the others, those to the right, all.
  const others = dockVisible(g).filter((v) => v.id !== id),
    right = dockVisible(g).slice(dockVisible(g).findIndex((v) => v.id === id) + 1);
  const closeMany = (key, list) => {
    const b = button(dw(key), () => {
      dockMenuClose();
      for (const v of [...list]) if (dockTabs().includes(v)) dockClose(dockGroupOf(v.id) || g, v);
    });
    b.setAttribute("role", "menuitem");
    b.dataset.place = key;
    b.disabled = !list.length;
    menu.append(b);
  };
  closeMany("closeOthers", others);
  closeMany("closeRight", right);
  closeMany("closeAll", dockVisible(g));
  if (g.place === STRIP_ID) dockStripMenuItems(menu, t);
  if (t.kind === "course" || t.kind === "document") {
    // USER D249: a course or a PDF opened again shows the open view; a second one is asked for here.
    const b = button("⊕ " + dw("duplicate"), () => {
      dockMenuClose();
      dockDuplicate(id);
    });
    b.setAttribute("role", "menuitem");
    b.dataset.place = "duplicate";
    b.disabled = dockTabs().length >= DOCK_LIMIT.views;
    menu.append(b);
  }
  if (how.tab) menu.dataset.menuTab = "1";
  doc.body.append(menu);
  const r = anchor.getBoundingClientRect(),
    w = menu.offsetWidth,
    h = menu.offsetHeight;
  menu.style.left = Math.round(dockClamp(r.right - w, 4, Math.max(4, win.innerWidth - w - 4))) + "px";
  menu.style.top = Math.round(r.bottom + 4 + h > win.innerHeight ? Math.max(4, r.top - h - 4) : r.bottom + 4) + "px";
  const items = () => [...menu.querySelectorAll("button:not(:disabled)")];
  const key = (e) => {
    const list = items(),
      i = list.indexOf(doc.activeElement);
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      dockMenuClose(true);
    } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      list[(i + (e.key === "ArrowDown" ? 1 : -1) + list.length) % list.length]?.focus();
    } else if (e.key === "Home" || e.key === "End") {
      e.preventDefault();
      (e.key === "Home" ? list[0] : list.at(-1))?.focus();
    }
  };
  const outside = (e) => {
    if (!menu.contains(e.target) && e.target !== anchor) dockMenuClose();
  };
  menu.addEventListener("keydown", key);
  doc.addEventListener("pointerdown", outside, true);
  dockMenuState = { menu, view: id, off: () => doc.removeEventListener("pointerdown", outside, true) };
  items()[0]?.focus();
}
// ---------------------------------------------------------------- pointer drag
// One controller for tabs, grips and frame headers in every window of the session. The
// pointer stays captured by the source element, so a release outside the window still
// arrives; the drop target is found by screen hit-testing the session's windows.
function dockDragSource(el, id, gid) {
  el.addEventListener("pointerdown", (e) => dockDragBegin(e, el, id, gid, false));
  el.addEventListener(
    "click",
    (e) => {
      if (el.dataset.suppressClick) {
        delete el.dataset.suppressClick;
        e.preventDefault();
        e.stopImmediatePropagation();
      }
    },
    true,
  );
}
function dockDragBegin(e, el, id, gid, frameOnly) {
  const t = dockTabs().find((v) => v.id === id),
    g = dockGroup(gid);
  if (e.button !== 0 || !e.isPrimary || dockDrag || !t || !g || t.visible === false || t.detached || !connected) return;
  // A lone view in an in-app window moves its frame live, as an IDE tool window does.
  const frame = g.place === "float" && dockVisible(g).length === 1 && maximized !== g.id ? dockFrames.get(g.id) : null;
  if (frameOnly && !frame) return;
  try {
    el.setPointerCapture(e.pointerId);
  } catch {
    return;
  }
  const d = {
    t,
    g,
    el,
    doc: el.ownerDocument,
    win: el.ownerDocument.defaultView,
    frame,
    rect: frame ? dockFrameRect(g) : null,
    pointer: e.pointerId,
    sx: e.screenX,
    sy: e.screenY,
    // USER D257: distances and positions inside this window from the event's own client
    // coordinates, which every engine reports alike; screen coordinates only between windows.
    cx: e.clientX,
    cy: e.clientY,
    live: false,
    zone: null,
    ghost: null,
    done: false,
  };
  windowsCalibrate(d.win, e);
  const move = (ev) => dockDragMove(d, ev),
    up = (ev) => ev.pointerId === d.pointer && dockDragEnd(d, ev, false),
    cancel = () => dockDragEnd(d, null, true);
  d.key = (ev) => {
    if (ev.key === "Escape") {
      ev.preventDefault();
      ev.stopPropagation();
      dockDragEnd(d, null, true);
    }
  };
  d.docs = windowsDocs();
  d.off = () => {
    el.removeEventListener("pointermove", move);
    el.removeEventListener("pointerup", up);
    el.removeEventListener("pointercancel", cancel);
    el.removeEventListener("lostpointercapture", cancel);
    for (const doc of d.docs) doc.removeEventListener("keydown", d.key, true);
  };
  el.addEventListener("pointermove", move);
  el.addEventListener("pointerup", up);
  el.addEventListener("pointercancel", cancel);
  el.addEventListener("lostpointercapture", cancel);
  for (const doc of d.docs) doc.addEventListener("keydown", d.key, true);
  dockDrag = d;
}
function dockDragMove(d, ev) {
  if (ev.pointerId !== d.pointer || d.done) return;
  windowsCalibrate(d.win, ev);
  if (!d.live) {
    if (Math.hypot(ev.clientX - d.cx, ev.clientY - d.cy) < 9) return;
    d.live = true;
    d.el.dataset.suppressClick = "1";
    dockMenuClose();
    document.body.classList.add("dock-dragging");
    if (!d.frame) {
      d.ghost = node("div");
      d.ghost.className = "native-drag-ghost dock-overlay";
      d.doc.body.append(d.ghost);
    }
  }
  ev.preventDefault();
  d.zone = dockZoneAt(d, ev.screenX, ev.screenY, ev);
  if (d.frame) {
    const r = d.rect,
      { width: W, height: H } = dockViewport();
    dockFrameApply(d.g, d.frame, {
      x: dockClamp(r.x + ev.clientX - d.cx, 0, Math.max(0, W - r.width)),
      y: dockClamp(r.y + ev.clientY - d.cy, 0, Math.max(0, H - 40)),
      width: r.width,
      height: r.height,
    });
  } else {
    d.ghost.textContent = dockTitle(d.t) + " · " + dw(d.zone.label);
    d.ghost.style.left = Math.max(5, Math.min(d.win.innerWidth - 40, ev.clientX + 14)) + "px";
    d.ghost.style.top = Math.max(5, Math.min(d.win.innerHeight - 30, ev.clientY + 12)) + "px";
  }
  dockPreview(d.zone);
}
// Screen point -> drop zone. Edges dock, the centre returns to the default position, a
// title bar adds a tab, elsewhere in the app floats, outside every window opens one.
function dockZoneAt(d, sx, sy, ev) {
  // USER D257: the window the pointer is in is the drag's own window when the event's client
  // point lies inside it (exact in every engine); other windows are found by screen position.
  const own = !!ev && ev.clientX >= 0 && ev.clientY >= 0 && ev.clientX < d.win.innerWidth && ev.clientY < d.win.innerHeight;
  const hosts = windowsHosts(d.win);
  for (const host of own ? hosts.filter((h) => h.win === d.win) : hosts) {
    const w = host.win;
    if (!(own && w === d.win) && (sx < w.screenX || sx >= w.screenX + w.outerWidth || sy < w.screenY || sy >= w.screenY + w.outerHeight)) continue;
    const o = w === d.win && ev ? { x: ev.screenX - ev.clientX, y: ev.screenY - ev.clientY } : windowsOrigin(w);
    const cx = w === d.win && ev ? ev.clientX : sx - o.x,
      cy = w === d.win && ev ? ev.clientY : sy - o.y;
    if (cx < 0 || cy < 0 || cx >= w.innerWidth || cy >= w.innerHeight) return { type: "none", label: "zoneNone" };
    const hit = host.doc
      .elementsFromPoint(cx, cy)
      .find((e) => !(d.frame && d.frame.contains(e)) && !e.closest(".dock-overlay, .dock-menu"));
    const strip = host.doc === document ? hit?.closest("#strip") : null;
    if (strip)
      return {
        type: "strip",
        before: hit.closest("[data-view]")?.dataset.view ?? null,
        tgroup: hit.closest("[data-tgroup]")?.dataset.tgroup ?? null,
        label: "zoneStrip",
        doc: document,
        rect: strip.getBoundingClientRect(),
      };
    const head = hit?.closest(".dock-head");
    if (head && dockGroup(head.dataset.group) && windowsState(dockGroup(head.dataset.group)) !== "opening")
      return {
        type: "tab",
        group: head.dataset.group,
        before: hit.closest("[data-view]")?.dataset.view ?? null,
        label: "zoneTab",
        doc: host.doc,
        rect: head.getBoundingClientRect(),
      };
    if (host.group) return { type: "tab", group: host.group.id, before: null, label: "zoneTab", doc: host.doc, rect: host.section.getBoundingClientRect() };
    const r = $("docks").getBoundingClientRect();
    if (cx >= r.left && cx <= r.right && cy >= r.top && cy <= r.bottom) {
      const bw = dockClamp(r.width * 0.14, 60, 200),
        bh = dockClamp(r.height * 0.18, 50, 170),
        mx = r.left + r.width / 2,
        my = r.top + r.height / 2,
        cw = Math.max(56, r.width * 0.1),
        ch = Math.max(44, r.height * 0.1);
      const box = (x, y, width, height) => ({ left: x, top: y, width, height });
      if (Math.abs(cx - mx) < cw && Math.abs(cy - my) < ch) {
        const a = $(d.t.anchor || "left").getBoundingClientRect();
        return { type: "default", label: "zoneDefault", doc: document, rect: a.width ? a : box(mx - cw, my - ch, 2 * cw, 2 * ch) };
      }
      if (cx < r.left + bw) return { type: "area", area: "left", label: "dockLeft", doc: document, rect: box(r.left, r.top, r.width * 0.45, r.height) };
      if (cx > r.right - bw)
        return { type: "area", area: "right", label: "dockRight", doc: document, rect: box(r.right - r.width * 0.45, r.top, r.width * 0.45, r.height) };
      if (cy > r.bottom - bh)
        return { type: "area", area: "bottom", label: "dockBottom", doc: document, rect: box(r.left, r.bottom - r.height * 0.35, r.width, r.height * 0.35) };
    }
    const x = Math.round(cx - 140),
      y = Math.round(cy - 16);
    return { type: "float", x, y, label: "zoneFloat", doc: document, rect: { left: x, top: y, width: 380, height: 260 } };
  }
  return { type: "window", x: Math.round(sx - 160), y: Math.round(sy - 20), label: "zoneWindow" };
}
function dockPreview(zone) {
  for (const doc of windowsDocs()) {
    let p = doc.getElementById("dock-preview");
    const on = zone && zone.doc === doc && zone.rect && !(dockDrag?.frame && zone.type === "float");
    if (!on) {
      if (p) p.hidden = true;
      continue;
    }
    if (!p) {
      p = node("div");
      p.id = "dock-preview";
      p.className = "dock-preview dock-overlay";
      doc.body.append(p);
    }
    p.hidden = false;
    p.textContent = dw(zone.label);
    p.style.left = Math.round(zone.rect.left) + "px";
    p.style.top = Math.round(zone.rect.top) + "px";
    p.style.width = Math.round(zone.rect.width) + "px";
    p.style.height = Math.round(zone.rect.height) + "px";
  }
  const zones = $("dock-zones");
  if (zones) zones.hidden = !dockDrag?.live;
}
function dockDragEnd(d, ev, cancelled) {
  if (d.done) return;
  d.done = true;
  if (dockDrag === d) dockDrag = null;
  d.off();
  try {
    if (d.el.hasPointerCapture(d.pointer)) d.el.releasePointerCapture(d.pointer);
  } catch {}
  d.ghost?.remove();
  document.body.classList.remove("dock-dragging");
  dockPreview(null);
  if (d.repaint) queueMicrotask(() => { if (!dockDrag) render(); });
  if (!d.live) return;
  if (cancelled || !ev) {
    if (d.frame) dockFrameApply(d.g, d.frame);
    render();
    return;
  }
  windowsCalibrate(d.win, ev);
  dockDrop(d, dockZoneAt(d, ev.screenX, ev.screenY, ev), ev);
}
function dockDrop(d, zone, ev) {
  const { t, g } = d;
  if (!dockGroup(g.id) || !dockTabs().includes(t)) return render();
  if (zone.type === "tab") {
    if (zone.group === g.id && (zone.before === t.id || (dockVisible(g).length === 1 && !zone.before))) return render();
    if (!dockMove(t.id, zone.group, zone.before)) render();
    return;
  }
  if (zone.type === "strip") return dockStripDrop(t, zone) || render();
  if (zone.type === "area") return dockPlace(t.id, zone.area) || render();
  if (zone.type === "default") return dockPlace(t.id, "default") || render();
  if (zone.type === "float") {
    if (d.frame) {
      const r = d.rect,
        { width: W, height: H } = dockViewport();
      g.geometry = {
        x: Math.round(dockClamp(r.x + ev.screenX - d.sx, 0, Math.max(0, W - r.width))),
        y: Math.round(dockClamp(r.y + ev.screenY - d.sy, 0, Math.max(0, H - 40))),
        width: Math.round(r.width),
        height: Math.round(r.height),
      };
      render();
      dockChanged();
      return;
    }
    return dockPlace(t.id, "float", { x: zone.x, y: zone.y }) || render();
  }
  if (zone.type === "window") {
    if (g.place === "window" && windowsState(g) === "open" && g.tabs.length === 1) return windowsMove(g, zone);
    // Synchronous within the release handler: the press is the user gesture.
    return windowsOpenView(t, { x: zone.x, y: zone.y }) || render();
  }
  render();
}
// ---------------------------------------------------------------- tab strip (USER D188)
// A strip of tabs at the top of the main area, like Chrome's: its first tab is the docked
// workspace (the areas, as before); the others are views shown full-size. Tab groups have a
// name, a colour and collapse; their tabs stay side by side. A view moves between the strip,
// the areas and the windows by drag, by its menu or by "⇲" (back to its area).
function dockStripFollow(g) {
  if (!g) return;
  if (g.place === STRIP_ID) dockStrip.shown = true;
  else if (DOCK_AREAS.includes(g.place)) dockStrip.shown = false;
}
function dockStripGroupOf(id) {
  return dockStrip.groups.find((g) => g.views.includes(id)) || null;
}
function dockStripNormalize() {
  const g = dockGroup(STRIP_ID);
  if (!g) {
    dockStrip.shown = false;
    dockStrip.groups = [];
    return;
  }
  const ids = new Set(g.tabs.map((t) => t.id)),
    seen = new Set();
  dockStrip.groups = dockStrip.groups
    .map((tg) => ({ ...tg, views: tg.views.filter((id) => ids.has(id) && !seen.has(id) && seen.add(id)) }))
    .filter((tg) => tg.views.length)
    .slice(0, 16);
  if (dockGrouping() !== "manual") {
    // USER D249: by course or kind the strip is ordered by its keys; its own groups are kept for "by hand".
    if (dockStrip.shown && !dockVisible(g).some((t) => t.id === g.active)) dockStrip.shown = false;
    return;
  }
  // The tabs of a group side by side, where its first tab is.
  const of = new Map();
  for (const tg of dockStrip.groups) for (const id of tg.views) of.set(id, tg);
  const out = [],
    done = new Set();
  for (const t of g.tabs) {
    if (done.has(t.id)) continue;
    const tg = of.get(t.id);
    for (const u of tg ? g.tabs.filter((u) => of.get(u.id) === tg) : [t]) {
      out.push(u);
      done.add(u.id);
    }
  }
  g.tabs = out;
  for (const tg of dockStrip.groups) tg.views = g.tabs.filter((t) => of.get(t.id) === tg).map((t) => t.id);
  if (dockStrip.shown && !dockVisible(g).some((t) => t.id === g.active)) dockStrip.shown = false;
}
function dockStripPlace(id, before = null) {
  const t = dockTabs().find((v) => v.id === id),
    from = t && dockGroupOf(id);
  if (!t || t.visible === false || t.detached || (from.place === "window" && windowsState(from) === "opening")) return false;
  if (!dockGroup(STRIP_ID)) groups.push({ id: STRIP_ID, place: STRIP_ID, tabs: [], active: null, geometry: null });
  if (from.id === STRIP_ID && before === null && from.tabs.at(-1) === t) {
    dockActivate(STRIP_ID, id);
    return true;
  }
  if (dockMove(id, STRIP_ID, before)) return true;
  dockNormalize();
  render();
  return false;
}
function dockStripShow(id) {
  const g = dockGroup(STRIP_ID);
  if (id && g?.tabs.some((t) => t.id === id)) return dockActivate(STRIP_ID, id);
  dockStrip.shown = false;
  dockFocus = null;
  dockNormalize();
  render();
  dockChanged();
}
// A drop on the strip: before a tab, at the end, or on a group's chip (to the end of that group).
// Inside a group's run of tabs the view joins that group, Chrome-like; elsewhere it leaves its group.
function dockStripDrop(t, zone) {
  const strip = dockGroup(STRIP_ID),
    target = zone.tgroup ? dockStrip.groups.find((g) => g.id === zone.tgroup) : null;
  let before = zone.before;
  if (target && strip) {
    const i = strip.tabs.findIndex((v) => v.id === target.views.at(-1));
    before = strip.tabs[i + 1]?.id ?? null;
    if (before === t.id) before = strip.tabs[i + 2]?.id ?? null;
  }
  if (before === t.id) return false;
  for (const g of dockStrip.groups) g.views = g.views.filter((id) => id !== t.id);
  if (!dockStripPlace(t.id, before)) return false;
  const s = dockGroup(STRIP_ID),
    i = s.tabs.findIndex((v) => v.id === t.id),
    prev = s.tabs[i - 1] && dockStripGroupOf(s.tabs[i - 1].id),
    next = s.tabs[i + 1] && dockStripGroupOf(s.tabs[i + 1].id);
  const join = dockGrouping() !== "manual" ? null : target || (prev && prev === next ? prev : null);
  if (join) {
    join.views.push(t.id);
    dockNormalize();
    render();
    dockChanged();
  }
  return true;
}
function dockStripNewGroup(id) {
  if (dockStrip.groups.length >= 16 || !dockGroup(STRIP_ID)?.tabs.some((t) => t.id === id)) return null;
  for (const g of dockStrip.groups) g.views = g.views.filter((v) => v !== id);
  let gid,
    n = 0;
  do gid = "tg-" + ++n;
  while (dockStrip.groups.some((g) => g.id === gid));
  const used = new Set(dockStrip.groups.map((g) => g.color));
  dockStrip.groups.push({ id: gid, name: "", color: STRIP_COLORS.find((c) => c !== "grey" && !used.has(c)) || "blue", collapsed: false, views: [id] });
  dockNormalize();
  render();
  dockChanged();
  return gid;
}
function dockStripJoin(id, gid) {
  const tg = dockStrip.groups.find((g) => g.id === gid),
    strip = dockGroup(STRIP_ID),
    t = strip?.tabs.find((v) => v.id === id);
  if (!tg || !t) return;
  for (const g of dockStrip.groups) g.views = g.views.filter((v) => v !== id);
  strip.tabs = strip.tabs.filter((v) => v !== t);
  const last = Math.max(-1, ...tg.views.map((v) => strip.tabs.findIndex((x) => x.id === v)));
  strip.tabs.splice(last + 1, 0, t);
  tg.views.push(id);
  dockNormalize();
  render();
  dockChanged();
}
function dockStripLeave(id) {
  const tg = dockStripGroupOf(id);
  if (!tg) return;
  tg.views = tg.views.filter((v) => v !== id); // the group's other tabs close up around it
  dockNormalize();
  render();
  dockChanged();
}
function dockStripSetGroup(gid, changes) {
  const tg = dockStrip.groups.find((g) => g.id === gid),
    strip = dockGroup(STRIP_ID);
  if (!tg) return;
  Object.assign(tg, changes);
  // Collapsing the group of the shown tab shows a tab outside it, or the workspace (as Chrome).
  if (changes.collapsed && dockStrip.shown && tg.views.includes(strip.active)) {
    const other = dockVisible(strip).find((t) => !tg.views.includes(t.id));
    if (other) strip.active = other.id;
    else dockStrip.shown = false;
  }
  dockNormalize();
  render();
  dockChanged();
}
function dockStripUngroup(gid) {
  dockStrip.groups = dockStrip.groups.filter((g) => g.id !== gid);
  dockNormalize();
  render();
  dockChanged();
}
function dockStripCloseGroup(gid) {
  const tg = dockStrip.groups.find((g) => g.id === gid);
  for (const id of [...(tg?.views || [])]) {
    const t = dockTabs().find((v) => v.id === id);
    if (t) dockClose(dockGroupOf(id), t);
  }
}
const dockStripGroupLabel = (tg) => tg.name || dw("c_" + tg.color);
function dockStripMenuItems(menu, t) {
  const add = (label, fn, key) => {
    const b = button(label, () => {
      dockMenuClose();
      fn();
    });
    b.setAttribute("role", "menuitem");
    b.dataset.place = key;
    menu.append(b);
  };
  if (dockGrouping() !== "manual") return; // USER D249: grouped by course or kind instead
  const own = dockStripGroupOf(t.id);
  if (dockStrip.groups.length < 16) add("＋ " + dw("newGroup"), () => dockStripNewGroup(t.id), "strip-new-group");
  for (const tg of dockStrip.groups) if (tg !== own) add(dw("toGroup") + ": " + dockStripGroupLabel(tg), () => dockStripJoin(t.id, tg.id), "strip-join:" + tg.id);
  if (own) add(dw("leaveGroup"), () => dockStripLeave(t.id), "strip-leave");
}
function dockStripGroupMenu(tg, anchor) {
  dockMenuClose();
  const doc = anchor.ownerDocument,
    menu = node("div");
  menu.className = "dock-menu strip-group-menu";
  menu.setAttribute("role", "dialog");
  menu.setAttribute("aria-label", dw("groupMenu") + ": " + dockStripGroupLabel(tg));
  const name = node("input");
  name.type = "text";
  name.maxLength = 40;
  name.value = tg.name;
  name.placeholder = dw("groupName");
  name.setAttribute("aria-label", dw("groupName"));
  name.dataset.stripName = tg.id;
  const apply = () => {
    const v = name.value.replace(/[\x00-\x1f\x7f]/g, "").trim().slice(0, 40);
    if (v !== tg.name) dockStripSetGroup(tg.id, { name: v });
  };
  name.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      apply();
      dockMenuClose();
      dockStripFocusChip(tg.id);
    }
  });
  name.addEventListener("change", apply);
  const colors = node("div");
  colors.className = "strip-colors";
  colors.setAttribute("role", "group");
  colors.setAttribute("aria-label", dw("groupColor"));
  for (const c of STRIP_COLORS) {
    const b = button("", () => {
      apply();
      dockStripSetGroup(tg.id, { color: c });
      dockMenuClose();
      dockStripFocusChip(tg.id);
    });
    b.className = "strip-color tg-" + c;
    b.title = dw("c_" + c);
    b.setAttribute("aria-label", dw("c_" + c));
    b.setAttribute("aria-pressed", String(c === tg.color));
    b.dataset.stripColor = c;
    colors.append(b);
  }
  const ungroup = button(dw("ungroup"), () => {
    dockMenuClose();
    dockStripUngroup(tg.id);
  });
  ungroup.dataset.place = "strip-ungroup";
  const close = button("✕ " + dw("closeGroup"), () => {
    dockMenuClose();
    dockStripCloseGroup(tg.id);
  });
  close.dataset.place = "strip-close-group";
  menu.append(name, colors, ungroup, close);
  doc.body.append(menu);
  const r = anchor.getBoundingClientRect();
  menu.style.left = Math.round(dockClamp(r.left, 4, Math.max(4, doc.defaultView.innerWidth - menu.offsetWidth - 4))) + "px";
  menu.style.top = Math.round(r.bottom + 4) + "px";
  const outside = (e) => {
    if (!menu.contains(e.target) && e.target !== anchor) {
      apply();
      dockMenuClose();
    }
  };
  menu.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      dockMenuClose();
      dockStripFocusChip(tg.id);
    }
  });
  doc.addEventListener("pointerdown", outside, true);
  dockMenuState = { menu, view: null, off: () => doc.removeEventListener("pointerdown", outside, true) };
  name.focus();
  name.select();
}
function dockStripFocusChip(gid) {
  requestAnimationFrame(() => document.querySelector('#strip [data-tgroup="' + CSS.escape(gid) + '"].strip-chip')?.focus());
}
function dockStripRender() {
  const bar = $("strip");
  if (!bar) return;
  const g = dockGroup(STRIP_ID),
    current = dockStrip.shown ? g?.active : null;
  const items = [];
  const home = button("", () => dockStripShow(null));
  home.className = "strip-tab strip-home";
  home.setAttribute("role", "tab");
  home.setAttribute("aria-selected", String(!current));
  home.dataset.strip = "workspace";
  home.append(node("span", "⌂"), node("span", dw("stripWorkspace")));
  items.push(home);
  let last = null;
  const mode = dockGrouping();
  for (const v of g ? dockVisible(g) : []) {
    if (mode !== "manual") {
      // USER D249: the strip groups by course or kind too; its own tab groups wait for "by hand".
      const key = dockKeyOf(v, mode);
      if (key !== null && key !== last) items.push(dockChip(g, key, true));
      last = key;
      if (dockFolded(key) && v.id !== current) continue;
      items.push(dockStripItem(g, v, current, key));
      continue;
    }
    const tg = dockStripGroupOf(v.id);
    if (tg && tg !== last) {
      const chip = button(dockStripGroupLabel(tg), () => dockStripSetGroup(tg.id, { collapsed: !tg.collapsed }));
      chip.className = "strip-chip tg-" + tg.color + (tg.name ? "" : " unnamed");
      chip.dataset.tgroup = tg.id;
      chip.dataset.view = tg.views[0];
      chip.title = dw("collapseGroup") + " · " + dw("groupMenu");
      chip.setAttribute("aria-expanded", String(!tg.collapsed));
      chip.addEventListener("contextmenu", (e) => {
        e.preventDefault();
        dockStripGroupMenu(tg, chip);
      });
      chip.addEventListener("keydown", (e) => {
        if (e.key === "ContextMenu" || (e.shiftKey && e.key === "F10")) {
          e.preventDefault();
          dockStripGroupMenu(tg, chip);
        }
      });
      items.push(chip);
    }
    last = tg;
    if (tg?.collapsed) continue;
    items.push(dockStripItem(g, v, current, null, tg));
  }
  if (!g) {
    const hint = node("span", dw("stripHint"));
    hint.className = "strip-hint";
    items.push(hint);
  }
  bar.setAttribute("aria-label", dw("stripLabel"));
  bar.replaceChildren(...items);
  // Replacing a group can shift the selected tab out of its hit area before a drag.
  if (current) dockRevealTab(bar, bar.querySelector(".strip-item.current"));
}
function dockStripItem(g, v, current, key, tg = null) {
  const color = tg ? tg.color : key !== null ? dockKeyColor(key) : null;
  const item = node("div");
  item.className = "strip-item" + (color ? " grouped tg-" + color : "") + (v.id === current ? " current" : "");
  item.dataset.view = v.id;
  if (tg) item.dataset.tgroup = tg.id;
  const tab = button(dockTabTitle(v, key), () => dockStripShow(v.id));
  tab.className = "strip-tab";
  tab.dataset.view = v.id;
  tab.setAttribute("role", "tab");
  tab.setAttribute("aria-selected", String(v.id === current));
  tab.title = dockTitle(v);
  dockDragSource(tab, v.id, STRIP_ID);
  tab.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    dockMenuOpen(STRIP_ID, v.id, tab, { tab: true });
  });
  tab.addEventListener("auxclick", (e) => {
    if (e.button === 1) dockClose(g, v);
  });
  const x = button("✕", () => dockClose(g, v));
  x.className = "strip-x";
  x.title = dw("closeTab");
  x.setAttribute("aria-label", dw("closeTab") + " · " + dockTitle(v));
  x.dataset.stripClose = v.id;
  item.append(tab, x);
  return item;
}
// Ctrl+PageUp / Ctrl+PageDown: the previous or next page of the strip (the workspace first).
function dockStripCycle(dir) {
  const g = dockGroup(STRIP_ID);
  if (!g) return false;
  const folded = dockGrouping() === "manual" ? (t) => dockStripGroupOf(t.id)?.collapsed : (t) => dockFolded(dockKeyOf(t)) && t.id !== g.active;
  const pages = [null, ...dockVisible(g).filter((t) => !folded(t)).map((t) => t.id)],
    at = pages.indexOf(dockStrip.shown ? g.active : null);
  dockStripShow(pages[(at + dir + pages.length) % pages.length]);
  return true;
}
// ---------------------------------------------------------------- grouping (USER D247/D249)
// The open views are grouped in every tab bar by course (the default), by kind, or by hand
// (the earlier behaviour, with the strip's own tab groups of D188). By course or by kind, the
// tabs of one key sit together behind a coloured chip that folds them away; a new view of a
// course opens where that course already is; opening a course, a document or a course's
// Documents · Editor again shows the open view instead of a copy; the sidebar lists the open
// views under their course; and (an option) the other courses fold away while one is in use,
// so the editor of course A stays as it was while course B is used. Nothing of this is
// stored beyond the order of the tabs in the layout; the folds live in this session only (no browser
// storage: a separate window's storage stays empty, tools/windows_e2e.py).
const DOCK_KIND_KEYS = { course: "k_courses", document: "k_files", docs: "k_writing", editor: "k_writing", forum: "k_community", chat: "k_community", github: "k_community" };
const DOCK_KIND_COLORS = { k_courses: "blue", k_files: "orange", k_writing: "green", k_community: "purple", k_tools: "cyan" };
const dockCollapsed = new Map(); // key -> folded (this session only)
const dockLastOf = new Map(); // key -> the view last in use under it
let dockFocusKey = null,
  dockKeysSeen = "",
  dockGroupingReady = false; // until the settings are read nothing is re-arranged (a layout kept by hand stays)
function dockGrouping() {
  if (!dockGroupingReady) return "manual";
  const w = typeof settingsValue === "object" && settingsValue ? settingsValue.workspace : null;
  return w && ["course", "kind", "manual"].includes(w.grouping) ? w.grouping : "course";
}
function dockFoldOthers() {
  const w = typeof settingsValue === "object" && settingsValue ? settingsValue.workspace : null;
  return !w || w.collapse_others !== false;
}
// The course a view belongs to, from what the layout keeps and the catalogue, documents and
// attachments already loaded (never from where it was opened, so a restored layout groups alike).
function dockCourseOf(t) {
  if (!t) return null;
  if (t.kind === "course" || t.kind === "docs") return t.course || null;
  const meta = (id) => (typeof docsMeta === "function" ? docsMeta(id)?.course_id || null : null);
  if (t.kind === "editor") return meta(t.ref);
  if (t.kind !== "document" || !t.ref) return null;
  if (t.ref.doc) return meta(t.ref.doc);
  if (t.ref.file) {
    const rows = (typeof inboxFiles === "object" && inboxFiles?.attachments) || [];
    const ids = new Set(rows.filter((a) => a.sha256 === t.ref.file).map((a) => a.course_id));
    return ids.size === 1 ? [...ids][0] : null;
  }
  const rows = typeof data === "object" && data?.artifacts;
  return rows ? dockArtifactIndex(rows).get(t.ref.path) || null : null;
}
// OPT-053: the catalogue's path -> course, built once per catalogue array (a new catalogue is a
// new array), instead of a scan of every file for every view at every arrangement.
const dockArtifactIndexes = new WeakMap();
function dockArtifactIndex(rows) {
  let index = dockArtifactIndexes.get(rows);
  if (!index || index.rows !== rows.length) {
    index = new Map();
    for (const a of rows) if (a && typeof a.path === "string" && !index.has(a.path)) index.set(a.path, a.course_id || null);
    index.rows = rows.length; // an array changed in place (push/pop) is indexed again
    dockArtifactIndexes.set(rows, index);
  }
  return index;
}
function dockKeyOf(t, mode = dockGrouping()) {
  if (mode === "course") {
    const c = dockCourseOf(t);
    return c ? "c:" + c : null;
  }
  if (mode === "kind") return t.kind === "home" ? null : DOCK_KIND_KEYS[t.kind] || "k_tools";
  return null;
}
function dockCourseTitle(id) {
  return (typeof data === "object" && data?.courses?.find((c) => c.id === id)?.title) || id;
}
const dockKeyLabel = (key) => (key.startsWith("c:") ? dockCourseTitle(key.slice(2)) : dw(key));
function dockKeyColor(key) {
  if (!key.startsWith("c:")) return DOCK_KIND_COLORS[key] || "grey";
  let h = 0;
  for (const ch of key) h = (h * 31 + ch.codePointAt(0)) >>> 0;
  const colors = STRIP_COLORS.filter((c) => c !== "grey");
  return colors[h % colors.length];
}
// A tab's text inside a course's run: the chip before it names the course, so the course is not
// repeated (the full title stays the tooltip and the window title).
function dockTabTitle(v, key) {
  if (!key?.startsWith("c:") || v.kind === "course") return dockTitle(v);
  const course = dockCourseTitle(key.slice(2));
  if (v.kind === "docs") return tr("docs");
  if (v.kind === "editor") {
    const title = typeof docsTitle === "function" ? docsTitle(v.ref) : "";
    const rest = course && title.startsWith(course + " — ") ? title.slice(course.length + 3) : title;
    return "✎ " + (rest || title);
  }
  return dockTitle(v);
}
// The tabs of one key side by side, the views of no key first; otherwise the order is kept.
function dockArrange(tabs, mode) {
  if (mode === "manual") return tabs;
  const runs = new Map([[null, []]]);
  for (const t of tabs) {
    const k = dockKeyOf(t, mode);
    if (!runs.has(k)) runs.set(k, []);
    runs.get(k).push(t);
  }
  return [...runs.values()].flat();
}
function dockCollapsedLoad() {}
function dockCollapsedSave() {
  if (dockCollapsed.size > 500) for (const [k] of [...dockCollapsed].slice(0, dockCollapsed.size - 500)) dockCollapsed.delete(k);
}
const dockFolded = (k) => k !== null && dockCollapsed.get(k) === true;
// Called by dockNormalize: the order of every bar, the view last in use per key, and the
// folding of the other courses when the focus moves to another course.
function dockGroupingNormalize(mode) {
  dockCollapsedLoad();
  if (mode !== "manual") for (const g of groups) g.tabs = dockArrange(g.tabs, mode);
}
const dockShownOf = new Map(); // group id -> its shown tab at the last normalization
function dockGroupingFocus(mode) {
  for (const g of groups) {
    const was = dockShownOf.get(g.id);
    if (was !== g.active) {
      if (was && g.tabs.some((t) => t.id === was)) dockPrevOf.set(g.id, was);
      dockShownOf.set(g.id, g.active);
    }
  }
  if (mode === "manual") return;
  const ft = dockTabs().find((v) => v.id === dockFocus),
    fk = ft ? dockKeyOf(ft, mode) : null;
  if (fk === null) return;
  dockLastOf.set(fk, ft.id);
  if (fk === dockFocusKey) return;
  dockFocusKey = fk;
  if (mode !== "course" || !dockFoldOthers()) {
    if (dockFolded(fk)) dockCollapsed.set(fk, false), dockCollapsedSave();
    return;
  }
  for (const t of dockTabs()) {
    const k = dockKeyOf(t, mode);
    if (k !== null) dockCollapsed.set(k, k !== fk);
  }
  dockCollapsedSave();
}
// Where a new view of `key` goes: beside the view last in use under it, or where it already is.
function dockHomeOf(key, mode) {
  const last = dockLastOf.get(key),
    ok = (g) => g && !(g.place === "window" && windowsState(g) === "opening") && (g.place !== STRIP_ID || dockStrip.shown);
  let g = last && dockGroupOf(last);
  if (!ok(g) || !g.tabs.some((t) => t.id === last && !t.detached)) g = groups.find((x) => ok(x) && x.tabs.some((t) => !t.detached && dockKeyOf(t, mode) === key));
  return ok(g) ? g : null;
}
// The view whose panel holds the focused element (the button just clicked), in any DesMou window.
function dockSourceView() {
  for (const doc of typeof windowsDocs === "function" ? windowsDocs() : [document]) {
    if (doc !== document && doc.hasFocus && !doc.hasFocus()) continue;
    const id = doc?.activeElement?.closest?.(".panel")?.dataset?.panelView;
    if (id) return id;
  }
  return null;
}
// A new view of a course opens beside the view it was opened from when that is of the same
// course (where the person clicked), else beside the course's view last in use.
function dockPlaceNew(t, mode) {
  const key = dockKeyOf(t, mode);
  if (key === null) return false;
  const src = dockSourceView(),
    sg = src && dockGroupOf(src),
    sv = sg?.tabs.find((v) => v.id === src);
  const same = sv && !sv.detached && dockKeyOf(sv, mode) === key && !(sg.place === "window" && windowsState(sg) === "opening") && (sg.place !== STRIP_ID || dockStrip.shown);
  const g = same ? sg : dockHomeOf(key, mode);
  if (!g) return false;
  let at = -1;
  g.tabs.forEach((v, i) => {
    if (dockKeyOf(v, mode) === key) at = i;
  });
  g.tabs.splice(at + 1, 0, t);
  g.active = t.id;
  return true;
}
// USER D249: a tab that leaves its group (closed or moved) gives its place to the tab shown
// there before it (back where the person was), else to the nearest tab of the same course (or
// kind); by hand the group shows its last tab, as before.
const dockPrevOf = new Map(); // group id -> the tab shown there before the current one
function dockSuccessor(g, t, at) {
  const mode = dockGrouping();
  if (mode === "manual") return null;
  const shown = dockVisible(g),
    prev = dockPrevOf.get(g.id);
  if (prev && prev !== t.id && shown.some((v) => v.id === prev)) return prev;
  const key = dockKeyOf(t, mode),
    near = shown.filter((v) => dockKeyOf(v, mode) === key);
  return near.length ? (near.find((v) => g.tabs.indexOf(v) >= at) || near.at(-1)).id : null;
}
const dockSameRef = (a, b) => !!a && !!b && JSON.stringify(Object.entries(a).sort()) === JSON.stringify(Object.entries(b).sort());
// The open view to show again instead of a copy (USER D249), by course or by kind only.
function dockReusable(kind, ref) {
  return dockTabs().find(
    (v) =>
      !v.detached &&
      v.kind === kind &&
      ((kind === "course" && v.course === ref) || (kind === "document" && dockSameRef(v.ref, ref))),
  );
}
// A second, independent view of a course or a PDF (its own year, period, page and zoom), beside it.
function dockDuplicate(id) {
  const t = dockTabs().find((v) => v.id === id),
    g = t && dockGroupOf(id);
  if (!t || !g || t.detached || !["course", "document"].includes(t.kind) || dockTabs().length >= DOCK_LIMIT.views) return null;
  const copy = { ...dockNew(t.kind, t.kind === "course" ? t.course : JSON.parse(JSON.stringify(t.ref))), year: t.year, period: t.period, page: t.page, zoom: t.zoom, anchor: t.anchor };
  g.tabs.splice(g.tabs.indexOf(t) + 1, 0, copy);
  g.active = copy.id;
  dockFocus = copy.id;
  dockNormalize();
  render();
  dockChanged();
  return copy.id;
}
// Shows one view wherever it is (an area, the strip, an in-app or a separate window).
function dockShowView(id) {
  const g = dockGroupOf(id),
    t = g?.tabs.find((v) => v.id === id);
  if (!t || t.detached) return;
  if (typeof spaceFor === "function" && g.place !== "window") spaceFor(t.kind); // S2b
  t.visible = true;
  g.active = id;
  dockStripFollow(g);
  if (maximized !== null && maximized !== g.id) maximized = null;
  dockFocus = id;
  dockNormalize();
  render();
  dockChanged();
  windowsReveal(g);
  if (typeof histNote === "function") histNote(); // S2a: back and forward (web/navhistory.js)
}
function dockFold(key, on) {
  dockCollapsed.set(key, on);
  dockCollapsedSave();
  render();
}
function dockCloseKey(key) {
  const mode = key.startsWith("c:") ? "course" : "kind";
  for (const t of dockTabs().filter((v) => !v.detached && dockKeyOf(v, mode) === key)) {
    const g = dockGroupOf(t.id);
    if (g) dockClose(g, t);
  }
}
function dockChip(g, key, strip = false) {
  const n = dockVisible(g).filter((v) => dockKeyOf(v) === key).length,
    folded = dockFolded(key),
    label = dockKeyLabel(key);
  const b = button(label + (folded ? " · " + n : ""), () => dockFold(key, !folded));
  b.className = (strip ? "strip-chip auto-chip" : "dock-chip") + " tg-" + dockKeyColor(key);
  b.dataset.chip = key;
  b.title = label + " · " + dw("chipHint");
  b.setAttribute("aria-expanded", String(!folded));
  const menu = (e) => {
    e.preventDefault();
    dockChipMenu(key, b);
  };
  b.addEventListener("contextmenu", menu);
  b.addEventListener("keydown", (e) => {
    if (e.key === "ContextMenu" || (e.shiftKey && e.key === "F10")) menu(e);
  });
  return b;
}
function dockChipMenu(key, anchor) {
  dockMenuClose();
  const doc = anchor.ownerDocument,
    menu = node("div");
  menu.className = "dock-menu";
  menu.setAttribute("role", "menu");
  menu.setAttribute("aria-label", dockKeyLabel(key));
  const add = (label, fn, name) => {
    const b = button(label, () => {
      dockMenuClose();
      fn();
    });
    b.setAttribute("role", "menuitem");
    b.dataset.chipAction = name;
    menu.append(b);
  };
  if (key.startsWith("c:")) add("🏛 " + dw("coursePage"), () => workspaceOpen("course", key.slice(2)), "page");
  add(dockFolded(key) ? dw("expand") : dw("collapse"), () => dockFold(key, !dockFolded(key)), "fold");
  add("✕ " + dw("closeKey"), () => dockCloseKey(key), "close");
  doc.body.append(menu);
  const r = anchor.getBoundingClientRect();
  menu.style.left = Math.round(dockClamp(r.left, 4, Math.max(4, doc.defaultView.innerWidth - menu.offsetWidth - 4))) + "px";
  menu.style.top = Math.round(r.bottom + 4) + "px";
  const outside = (e) => {
    if (!menu.contains(e.target) && e.target !== anchor) dockMenuClose();
  };
  menu.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      dockMenuClose();
      anchor.focus();
    }
  });
  doc.addEventListener("pointerdown", outside, true);
  dockMenuState = { menu, view: null, off: () => doc.removeEventListener("pointerdown", outside, true) };
  menu.querySelector("button")?.focus();
}
// Every separate or in-app window back into the main window (the areas), in one action.
function dockGather() {
  let moved = 0;
  for (const g of [...groups]) {
    if (g.place !== "float" && g.place !== "window") continue;
    if (g.place === "window" && windowsState(g) === "opening") continue;
    for (const t of [...g.tabs]) {
      if (t.detached) continue;
      const target = dockGroup(t.anchor || "left");
      g.tabs = g.tabs.filter((v) => v !== t);
      target.tabs.push(t);
      if (t.visible !== false) target.active = t.id;
      moved++;
    }
    g.active = null;
  }
  maximized = null;
  dockNormalize();
  render();
  dockChanged();
  dockMessage = moved ? "gathered" : "nothingToGather";
  dockStatus();
  return moved;
}
// The layout changes when keys appear later (the catalogue, the documents or the attachments
// loaded after the layout): arranged again and saved once.
function dockGroupingRefresh() {
  const mode = dockGrouping();
  if (mode === "manual") return;
  const seen = dockTabs()
    .map((t) => t.id + "=" + dockKeyOf(t, mode))
    .join(",");
  if (seen === dockKeysSeen) return;
  dockKeysSeen = seen;
  const before = groups.map((g) => g.tabs.map((t) => t.id).join(",")).join("|");
  dockNormalize();
  render();
  if (groups.map((g) => g.tabs.map((t) => t.id).join(",")).join("|") !== before) dockChanged();
}
// "What DesMou does" → Open: the View menu with the grouping choice focused.
function dockGroupingMenu() {
  const menu = $("view-menu");
  if (!menu) return;
  menu.open = true;
  $("dock-grouping")?.focus();
}
// The person's choice from the View menu (also in Settings): saved with the settings.
async function dockSetGrouping(changes) {
  if (typeof settingsSave !== "function" || !settingsLoaded) return false;
  const next = settingsCopy();
  Object.assign(next.workspace, changes);
  const ok = await settingsSave(next);
  if (!ok) dockToolbarUpdate();
  return ok;
}
function dockGroupingApplied(previous) {
  const a = previous?.workspace,
    b = typeof settingsValue === "object" ? settingsValue?.workspace : null,
    first = !dockGroupingReady;
  dockGroupingReady = true;
  if (!first && a && b && a.grouping === b.grouping && a.collapse_others === b.collapse_others) return;
  dockFocusKey = null;
  dockKeysSeen = "";
  const before = groups.map((g) => g.tabs.map((t) => t.id).join(",")).join("|");
  dockNormalize();
  render();
  if (groups.map((g) => g.tabs.map((t) => t.id).join(",")).join("|") !== before) dockChanged();
}
// The sidebar's «Open» list: every course with open views, and its views under it (USER D249).
function dockOpenList() {
  const box = $("open-views");
  if (!box) return;
  const mode = dockGrouping();
  const courses = new Map();
  if (mode !== "manual")
    for (const g of groups)
      for (const t of g.tabs) {
        if (t.detached || t.visible === false) continue;
        const c = dockCourseOf(t);
        if (!c) continue;
        if (!courses.has(c)) courses.set(c, []);
        courses.get(c).push(t);
      }
  box.hidden = !courses.size;
  if (!courses.size) {
    box.replaceChildren();
    return;
  }
  const head = node("h2", dw("openViews"));
  const list = node("ul");
  list.className = "ov-list";
  // D426 (USER 14:35, «να εμφανίζεται σωστά η πληροφορία»): a course's page says which of its tabs is open, with the shell's quiet
  // symbols instead of emoji.
  const tabName = (c) => {
    const k = typeof shellCourseTab !== "undefined" ? shellCourseTab.get(c) || "exams" : null;
    const w = { exams: "tabExams", solutions: "tabSolutions", files: "tabFiles", forum: "tabForum", stats: "tabStats", channel: null }[k];
    return k === "channel" ? "#" : w && typeof shw === "function" ? shw(w) : "";
  };
  const short = (v) =>
    v.kind === "course"
      ? [dw("coursePage"), tabName(dockCourseOf(v))].filter(Boolean).join(" · ")
      : v.kind === "document"
        ? (v.ref.path || v.ref.name || "").split("/").at(-1)
        : v.kind === "docs"
          ? tr("docs")
          : dockTabTitle(v, "c:" + dockCourseOf(v));
  const symbol = (v) => ({ course: "grid", document: "doc", docs: "folder", chat: "chat", forum: "forum", github: "branch" })[v.kind] || null;
  for (const [c, views] of courses) {
    const key = "c:" + c,
      title = dockCourseTitle(c);
    const li = node("li");
    li.className = "ov-course tg-" + dockKeyColor(key);
    li.dataset.ovCourse = c;
    const row = node("div");
    row.className = "ov-row";
    const last = dockLastOf.get(key),
      target = views.some((v) => v.id === last) ? last : views[0].id;
    const go = button(title, () => dockShowView(target));
    go.className = "ov-title";
    go.title = title;
    if (views.some((v) => v.id === dockFocus)) go.setAttribute("aria-current", "true");
    const count = node("span", String(views.length));
    count.className = "ov-count";
    count.setAttribute("aria-label", dw("viewsCount").replace("{n}", String(views.length)));
    const close = button("✕", () => dockCloseKey(key));
    close.className = "ov-close";
    close.title = dw("closeKey") + " · " + title;
    close.setAttribute("aria-label", dw("closeKey") + " · " + title);
    row.append(go, count, close);
    const sub = node("ul");
    for (const v of views) {
      const item = node("li"),
        b = button(short(v), () => dockShowView(v.id));
      if (symbol(v) && typeof shellIconize === "function") shellIconize(b, symbol(v));
      b.dataset.ovView = v.id;
      b.title = dockTitle(v);
      if (v.id === dockFocus) b.setAttribute("aria-current", "true");
      item.append(b);
      sub.append(item);
    }
    li.append(row, sub);
    list.append(li);
  }
  box.setAttribute("aria-label", dw("openViews"));
  box.replaceChildren(head, list);
}
// ---------------------------------------------------------------- boot
function dockNativeDropTarget(section, gid) {
  // Legacy separate-Chromium windows (DESMOU_NATIVE_WINDOWS=1) return by OS drag and drop.
  section.ondragover = (e) => {
    if (nativeDropType(e)) {
      e.preventDefault();
      e.dataTransfer.dropEffect = "move";
    }
  };
  section.ondrop = (e) => nativeDrop(e, gid, e.target.closest?.("[data-view]")?.dataset.view ?? null);
}
// USER D173 (D175): a separator dragged with the mouse (pointer capture) or moved with the
// arrow keys (Shift: larger steps; Home/End: the limits); the layout is saved when it ends.
function dockSeparator(el, { get, set, from, keys }) {
  if (!el) return;
  el.addEventListener("keydown", (e) => {
    const step = keys[e.key];
    if (step === undefined) return;
    e.preventDefault();
    set(typeof step === "function" ? step() : get() + step * (e.shiftKey ? 4 : 1));
    dockChanged();
  });
  el.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    el.setPointerCapture(e.pointerId);
    el.classList.add("resizing");
    const move = (ev) => set(from(ev));
    const up = () => {
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", up);
      el.classList.remove("resizing");
      dockChanged();
    };
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
  });
}
function dockSetSidebarWidth(value) {
  dockSidebarWidth = Math.round(dockClamp(value, 180, Math.max(180, Math.min(560, innerWidth - 360))));
  document.documentElement.style.setProperty("--sidebar", dockSidebarWidth + "px");
  $("sidebar-resize")?.setAttribute("aria-valuenow", String(dockSidebarWidth));
}
function dockSetSplit(value) {
  const v = Math.round(dockClamp(value, 25, 75));
  $("split").value = String(v);
  document.documentElement.style.setProperty("--split", v + "%");
  $("split-resize")?.setAttribute("aria-valuenow", String(v));
}
function dockBoot() {
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && (e.key === "PageUp" || e.key === "PageDown") && dockStripCycle(e.key === "PageUp" ? -1 : 1)) {
      e.preventDefault();
      requestAnimationFrame(() => document.querySelector('#strip [aria-selected="true"]')?.focus());
    }
  });
  document.documentElement.style.setProperty("--bottom", dockBottom + "%");
  document.documentElement.style.setProperty("--sidebar", dockSidebarWidth + "px");
  dockSeparator($("sidebar-resize"), {
    get: () => dockSidebarWidth,
    set: dockSetSidebarWidth,
    // D346: «Νέα» keeps the rail in the layout's padding; the sidebar's width starts where the rail ends.
    from: (ev) => {
      const layout = document.querySelector(".layout");
      return ev.clientX - layout.getBoundingClientRect().left - (parseFloat(getComputedStyle(layout).paddingLeft) || 0);
    },
    keys: { ArrowLeft: -10, ArrowRight: 10, Home: () => 180, End: () => 560 },
  });
  dockSeparator($("split-resize"), {
    get: () => Number($("split").value),
    set: dockSetSplit,
    from: (ev) => {
      const r = $("docks").getBoundingClientRect();
      return ((ev.clientX - r.left) / r.width) * 100;
    },
    keys: { ArrowLeft: -2, ArrowRight: 2, Home: () => 25, End: () => 75 },
  });
  const resize = $("bottom-resize");
  if (resize) {
    const set = (value) => {
      dockBottom = Math.round(dockClamp(value, 15, 70));
      document.documentElement.style.setProperty("--bottom", dockBottom + "%");
      resize.setAttribute("aria-valuenow", String(dockBottom));
    };
    resize.addEventListener("keydown", (e) => {
      const step = { ArrowUp: 5, ArrowDown: -5, PageUp: 10, PageDown: -10 }[e.key];
      if (step === undefined) return;
      e.preventDefault();
      set(dockBottom + step);
      dockChanged();
    });
    resize.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      resize.setPointerCapture(e.pointerId);
      const r = $("docks").getBoundingClientRect();
      const move = (ev) => set(((r.bottom - ev.clientY) / r.height) * 100);
      const up = () => {
        resize.removeEventListener("pointermove", move);
        resize.removeEventListener("pointerup", up);
        resize.removeEventListener("pointercancel", up);
        dockChanged();
      };
      resize.addEventListener("pointermove", move);
      resize.addEventListener("pointerup", up);
      resize.addEventListener("pointercancel", up);
    });
  }
  window.addEventListener("resize", () => {
    for (const g of groups) if (dockFrames.has(g.id)) dockFrameApply(g);
    for (const tabs of document.querySelectorAll(".dock-head>.tabs:not(.dock-actions)"))
      dockRevealTab(tabs, tabs.querySelector(":focus") || tabs.querySelector(".dock-tab[aria-pressed=true]"));
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || e.defaultPrevented || dockDrag || dockMenuState || maximized === null) return;
    if (document.querySelector("dialog[open]")) return;
    maximized = null;
    render();
    dockChanged();
  });
}
