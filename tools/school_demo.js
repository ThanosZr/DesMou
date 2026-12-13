(() => {
  const button = document.createElement('button');
  button.className = 'demo-local';
  button.textContent = document.documentElement.lang === 'en' ? 'DEMO · Sample statistics' : 'DEMO · Στατιστικά Σημάτων';
  const panel = document.createElement('dialog');
  panel.id = 'demo-grades';
  panel.setAttribute('aria-label', button.textContent);
  button.onclick = () => {
    const close = document.createElement('button');
    close.textContent = 'Κλείσιμο / Close';
    close.onclick = () => panel.close();
    panel.replaceChildren(close, ' DEMO · Συνθετικά δεδομένα / Synthetic data');
    panel.showModal();
    shellStats(panel, {id:'ntua-ece:course:3173', title:'DEMO 3173', name:'DEMO 3173'});
  };
  document.body.append(button, panel);
})();
