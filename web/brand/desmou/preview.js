(() => {
  const replay = document.getElementById('replay');
  const stage = document.getElementById('animation-stage');
  if (!replay || !stage) return;
  let count = 0;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  function show() {
    const img = document.createElement('img');
    img.id = 'intro-art';
    img.alt = 'DesMou — Connect. Study. Create.';
    img.width = 850;
    img.height = 280;
    img.src = reduced.matches ? 'logo-dark.svg' : `intro.svg?replay=${++count}`;
    stage.replaceChildren(img);
  }
  replay.addEventListener('click', show);
  if (reduced.matches) show();
  reduced.addEventListener?.('change', show);
})();
