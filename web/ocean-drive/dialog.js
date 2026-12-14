'use strict';

function oceanDriveOpen(greek) {
  const t = (el, en) => greek ? el : en;
  const previous = document.activeElement;
  const dialog = document.createElement('dialog');
  dialog.className = 'od-dialog';
  const lifetime = new AbortController();
  const options = { signal: lifetime.signal };
  let sceneLifetime = new AbortController();
  let drive = null, isNight = false, auto = false, physicsEnabled = false;
  function item(tag, cls, text) {
    const element = document.createElement(tag);
    if (cls) element.className = cls;
    if (text) element.textContent = text;
    return element;
  }
  function action(label, run) {
    const b = item('button', '', label);
    b.type = 'button';
    b.addEventListener('click', run, options);
    return b;
  }

  const header = item('header','od-header'), words = item('div','od-title');
  const title = item('h2','', 'Ocean Drive'); title.id = 'od-title';
  const route=item('select','od-route');
  route.disabled=true;
  route.setAttribute('aria-label',t('Διαδρομή','Route'));
  for(const [key,name] of [['ibiza',t('Ίμπιζα · Ακτή','Ibiza · Coast')],['miami','Miami · 7th Street']]){
    const choice=item('option','',name);choice.value=key;route.append(choice);
  }
  words.append(title,route);
  const close = action(t('Κλείσιμο','Close'), dismiss);
  close.autofocus = true;
  header.append(words,close);
  const view = item('div','od-view');
  view.tabIndex = 0;
  const poster = item('img','od-poster'); poster.src = OCEAN_DRIVE_MEDIA + 'day.webp'; poster.alt = '';
  const status = item('p','od-status',t('Έλεγχος του 3D…','Checking 3D…')); status.setAttribute('role','status');
  const install = action(t('Εγκατάσταση 3D','Install 3D'),installEngine);
  install.hidden = true;
  const message = item('div','od-message'); message.append(status,install);
  view.append(poster,message);

  const hud = item('div','od-hud');
  const pace = item('span','od-pace','0 km/h');
  const progress = item('progress',''); progress.max = 125; progress.value = 0;
  progress.setAttribute('aria-label',t('Πρόοδος διαδρομής','Route progress'));
  const timer=item('span','od-time');
  const record=item('span','od-best');
  hud.append(pace,progress,timer,record); view.append(hud);
  const toolbar = item('div','od-controls');
  const autoButton = action(t('Αυτόματη βόλτα','Auto drive'), () => drive?.ride(!auto));
  autoButton.setAttribute('aria-pressed','false');
  let atDusk=false;
  const twilight=action(t('Σούρουπο','Dusk'),()=>{
    atDusk=!atDusk;isNight=false;
    light.textContent=t('Νύχτα','Night');
    light.setAttribute('aria-pressed','false');
    twilight.setAttribute('aria-pressed',String(atDusk));
    drive?.setDusk(atDusk);
  });
  twilight.setAttribute('aria-pressed','false');
  const light = action(t('Νύχτα','Night'), () => {
    atDusk=false;twilight.setAttribute('aria-pressed','false');
    isNight = !isNight;
    light.textContent = isNight ? t('Ημέρα','Day') : t('Νύχτα','Night');
    light.setAttribute('aria-pressed',String(isNight));
    drive?.setNight(isNight);
  });
  const reset = action(t('Αρχή διαδρομής','Reset drive'), () => drive?.reset());
  light.setAttribute('aria-pressed','false');
  const physics = action(t('Φυσική οχήματος','Vehicle physics'),togglePhysics);
  physics.setAttribute('aria-pressed','false');
  const physicsStatus = item('span','od-note');
  physicsStatus.setAttribute('role','status');
  physicsStatus.hidden = true;
  const pedals = item('div','od-pedals');
  const keys = { ArrowUp:'forward',w:'forward',ArrowDown:'back',s:'back',ArrowLeft:'left',a:'left',ArrowRight:'right',d:'right',' ':'brake' };
  const labels = [['left','←',t('Αριστερά','Steer left')],['forward','↑',t('Μπροστά','Drive forward')],
    ['back','↓',t('Όπισθεν','Reverse')],['right','→',t('Δεξιά','Steer right')]];
  function hold(driveKey,b,event) {
    if (event.button !== 0 || !drive) return;
    b.setPointerCapture(event.pointerId);
    drive.input(driveKey,true);
  }
  for (const [driveKey,label,a11y] of labels) {
    const b = item('button','',label);
    b.type = 'button';
    b.setAttribute('aria-label',a11y);
    b.addEventListener('pointerdown', e => hold(driveKey,b,e), options);
    for (const event of ['pointerup','pointercancel','lostpointercapture']) b.addEventListener(event,() => drive?.input(driveKey,false),options);
    b.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); drive?.input(driveKey,true); }
    },options);
    b.addEventListener('keyup', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); drive?.input(driveKey,false); }
    },options);
    b.addEventListener('blur', () => drive?.input(driveKey,false),options);
    pedals.append(b);
  }
  const sound=action(t('Ήχος','Audio'),()=>{
    if(!drive)return;
    const enabled=sound.getAttribute('aria-pressed')!=='true';
    try{
      drive.sound(enabled);sound.setAttribute('aria-pressed',String(enabled));
    }catch{showPhysicsStatus(t('Ο ήχος δεν είναι διαθέσιμος.','Audio unavailable.'));}
  });
  sound.setAttribute('aria-pressed','false');
  const cameras = item('div','od-cameras');
  cameras.setAttribute('role','group');
  cameras.setAttribute('aria-label',t('Κάμερα','Camera'));
  for (const [mode,label] of [['road',t('Δρόμος','Road')],['cockpit',t('Καμπίνα','Cockpit')],['chase',t('Εξωτερική','Chase')],
    ['driver',t('Οδηγός','Driver')],['coast',t('Ακτή','Coast')],['pearl',t('Περλέ','Pearl')],['pass',t('Πέρασμα','Flyby')]]) {
    const b = action(label,() => {
      for (const other of cameras.children) other.setAttribute('aria-pressed',String(other===b));
      drive?.setCamera(mode);
      if((mode==='pass'||mode==='pearl')&&drive){
        drive.reset();
        if(mode==='pearl'&&isNight)light.click();
        if(atDusk!==(mode==='pass'))twilight.click();
        drive.ride(true);
      }
      view.focus({preventScroll:true});
    });
    b.setAttribute('aria-pressed',String(mode==='road'));
    cameras.append(b);
  }
  const quality=item('select','od-quality');
  quality.setAttribute('aria-label',t('Ποιότητα γραφικών','Graphics quality'));
  for(const name of ['Low','Medium','High','Ultra'])quality.append(item('option','',name));
  quality.selectedIndex=navigator.deviceMemory && navigator.deviceMemory<4 ? 1 : 2;
  function remount(){
    if(physics.disabled||route.disabled)return;
    sceneLifetime.abort();drive?.close();drive=null;
    sceneLifetime=new AbortController();physicsEnabled=auto=atDusk=false;
    for(const control of [autoButton,physics,twilight,sound])control.setAttribute('aria-pressed','false');
    for(const b of cameras.children)b.setAttribute('aria-pressed',String(b===cameras.children[route.value==='ibiza'?2:0]));
    showPhysicsStatus('');
    progress.value=0;pace.textContent='0 km/h';
    toolbar.hidden=hud.hidden=true;message.hidden=false;
    launch();
  }
  route.addEventListener('change',remount,options);
  quality.addEventListener('change',remount,options);
  cameras.firstChild.setAttribute('aria-pressed','false');
  cameras.children[2].setAttribute('aria-pressed','true');
  toolbar.append(autoButton,light,twilight,reset,physics,sound,cameras,quality,physicsStatus,pedals);
  toolbar.hidden = hud.hidden = true;
  const note = item('p','od-note',t('Οδήγηση με βέλη ή WASD · φρένο με Space · σύρε την εικόνα για να κοιτάξεις γύρω.',
    'Drive with arrow keys or WASD · brake with Space · drag the picture to look around.'));
  const credits = oceanFilmCredit(document);
  credits.className = 'od-credit';
  credits.textContent = t('Πηγές και άδειες','Sources and licences');
  const footer = item('footer','od-footer'); footer.append(note,credits);
  dialog.setAttribute('aria-labelledby',title.id);
  dialog.append(header,view,toolbar,footer);
  document.body.append(dialog);

  function keyboard(event,down) {
    const key = keys[event.key] || keys[event.key.toLowerCase()];
    if (!drive || !key || event.target===quality || event.target===route || (event.key === ' ' && event.target instanceof HTMLButtonElement)) return;
    event.preventDefault();
    drive.input(key,down);
  }
  dialog.addEventListener('keydown',e => keyboard(e,true),options);
  dialog.addEventListener('keyup',e => keyboard(e,false),options);
  window.addEventListener('blur',() => drive?.clear(),options);
  function dismiss() {
    if (lifetime.signal.aborted) return;
    lifetime.abort();sceneLifetime.abort();
    dialog.close();
    dialog.remove();
    try { drive?.close(); }
    finally {
      document.dispatchEvent(new Event('dm-ocean-drive-visibility'));
      previous?.focus();
    }
  }
  dialog.addEventListener('cancel', event => { event.preventDefault(); dismiss(); }, options);
  dialog.addEventListener('close', dismiss, options);
  dialog.showModal();
  document.dispatchEvent(new Event('dm-ocean-drive-visibility'));

  async function checkEngine() {
    try {
      const r = await fetch('/scene-lib/', { signal:lifetime.signal });
      if (!r.ok) throw Error('engine state');
      if ((await r.json()).core) return launch();
      status.textContent = t('Η οδήγηση χρειάζεται τον τοπικό πυρήνα Three.js.','The drive needs the local Three.js engine.');
      install.hidden = false;
    } catch (error) {
      if (!lifetime.signal.aborted) status.textContent = t('Δεν βρέθηκε ο τοπικός πυρήνας 3D.','The local 3D engine is unavailable.');
    }
  }

  async function installEngine() {
    install.disabled = true;
    status.textContent = t('Εγκατάσταση του πυρήνα 3D…','Installing the 3D engine…');
    try {
      if (await installGroup('core')) {
        document.dispatchEvent(new Event('dm-ocean-engine-ready'));
        return launch();
      }
    } catch { /* Leave a retry action in the open dialog. */ }
    if (lifetime.signal.aborted) return;
    status.textContent = t('Η εγκατάσταση του πυρήνα 3D δεν ολοκληρώθηκε.','The 3D engine could not be installed.');
    install.disabled = false;
  }

  async function installGroup(group) {
    const current = await api('/api/scene-engine');
    if (current.groups?.[group]?.installed) return true;
    if (lifetime.signal.aborted) return false;
    await api('/api/scene-engine/install',{ groups:[group] });
    for (let attempt=0; attempt<100 && !lifetime.signal.aborted; attempt++) {
      const state = await api('/api/scene-engine');
      if (state.groups?.[group]?.installed) return true;
      if (state.job?.state === 'failed') break;
      await new Promise(resolve => setTimeout(resolve,400));
    }
    return false;
  }

  function showPhysicsStatus(text) {
    physicsStatus.textContent = text;
    physicsStatus.hidden = !text;
  }

  function physicsFailed() {
    physicsEnabled = false;
    physics.setAttribute('aria-pressed','false');
    showPhysicsStatus(t('Η φυσική οχήματος δεν άνοιξε. Μπορείς να συνεχίσεις με τη βασική οδήγηση.',
      'Vehicle physics could not start. Basic driving is available.'));
  }

  async function togglePhysics() {
    if (!drive) return;
    const enabled = !physicsEnabled;
    route.disabled=quality.disabled=physics.disabled = true;
    if (enabled) showPhysicsStatus(t('Προετοιμασία φυσικής οχήματος…','Preparing vehicle physics…'));
    try {
      if (enabled && !await installGroup('physics')) {
        if (!lifetime.signal.aborted) physicsFailed();
        return;
      }
      if (lifetime.signal.aborted) return;
      await drive.setPhysics(enabled);
      if (lifetime.signal.aborted) return;
      physicsEnabled = enabled;
      physics.setAttribute('aria-pressed',String(enabled));
      showPhysicsStatus('');
      view.focus({ preventScroll:true });
    } catch {
      if (!lifetime.signal.aborted) physicsFailed();
    } finally { route.disabled=quality.disabled=physics.disabled = false; }
  }

  async function launch() {
    if (lifetime.signal.aborted) return;
    install.hidden = true;
    route.disabled=true;
    const island=route.value==='ibiza';
    timer.hidden=record.hidden=!island;
    cameras.lastElementChild.hidden=cameras.lastElementChild.previousElementSibling.hidden=!island;
    note.textContent=island?t('Βέλη ή WASD · Space για φρένο · +2 s στην άκρη · Πέρασμα για την κάμερα στη στροφή.',
      'Arrows or WASD · Space to brake · +2 s at the edge · Flyby for the roadside camera.'):
      t('Βέλη ή WASD · Space για φρένο · σύρε για να κοιτάξεις γύρω.','Arrows or WASD · Space to brake · drag to look around.');
    status.textContent=t('Φόρτωση','Loading')+' '+route.selectedOptions[0].textContent+'…';
    try {
      const { mountOceanDrive } = await import('/ocean-drive/drive.js');
      if (lifetime.signal.aborted) return;
      drive = await mountOceanDrive(view,{
        signal:sceneLifetime.signal, route:route.value, night:isNight, quality:quality.selectedIndex,
        onAsset:(loaded,total)=>{
          const percent=Math.round(100*loaded/total);
          if(Number.isFinite(percent))status.textContent=t('Φόρτωση','Loading')+' '+percent+'%';
        },
        onPhysicsFailure:physicsFailed,
        onPosition(state) {
          progress.max=state.total;
          progress.value=state.distance;
          if(state.sprint){
            const s=state.sprint;
            const mode=s.assisted?t('Βόλτα','Tour'):s.finish?t('Τερματισμός','Finish'):t('Χρόνος','Time');
            const value=mode+'  '+s.time.toFixed(1)+' s'+(s.penalty&&!s.assisted?'  (+'+s.penalty+')':'');
            if(timer.textContent!==value)timer.textContent=value;
            const best=s.best===null?'':t('Καλύτερος ','Best ')+s.best.toFixed(2)+' s';
            if(record.textContent!==best)record.textContent=best;
          }
          pace.textContent = Math.round(state.speed) + ' km/h';
          if (auto !== state.automatic) { auto=state.automatic; autoButton.setAttribute('aria-pressed',String(auto)); }
        },
      });
      if (!drive || lifetime.signal.aborted) return;
      route.disabled=false;
      message.hidden = true;
      toolbar.hidden = hud.hidden = false;
      view.focus({ preventScroll:true });
    } catch {
      if (lifetime.signal.aborted) return;
      route.disabled=false;
      status.textContent = t('Η διαδρομή δεν άνοιξε. Απαιτούνται WebGL 2 και τα τοπικά αρχεία 3D.',
        'The drive could not open. WebGL 2 and local 3D assets are required.');
    }
  }
  checkEngine();
}
