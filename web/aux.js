"use strict";
// D064 auxiliary DesMou window. This page has no credential, storage or application
// logic: it only tells the main workspace (its same-origin opener) that its document is
// ready. The workspace then moves view DOM in here; the views keep running there.
(function () {
  function ready() {
    let opener = null;
    try {
      opener = window.opener;
      if (opener && !opener.closed && typeof opener.desmouAuxReady === "function") {
        opener.desmouAuxReady(window);
        return;
      }
    } catch {
      opener = null;
    }
    const wait = document.getElementById("aux-wait");
    if (wait) wait.textContent = "DesMou: this window opens from the main workspace. · Το παράθυρο ανοίγει από τον κεντρικό χώρο εργασίας.";
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready, { once: true });
  else ready();
})();
