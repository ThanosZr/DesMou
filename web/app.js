'use strict';
const $ = id => document.getElementById(id);
const [token, initial] = location.hash.slice(1).split(':');
history.replaceState(null, '', location.pathname);
const words = {
 en:{home:'Workspace',help:'Help',exit:'Exit',jobs:'Job engine',demo:'Synthetic local job demonstration',start:'Start job',cancel:'Cancel',intro:'Offline foundation · no account or network required. Catalogue and editor follow in later versions.',guide:'Start a synthetic job, observe progress, or cancel. Exit closes the local application. No educational data is loaded.',connected:'Local session connected',error:'Local session unavailable. Restart the launcher.',queued:'Queued',running:'Running',cancelling:'Cancelling',succeeded:'Completed',failed:'Failed',cancelled:'Cancelled',timed_out:'Timed out',stale:'Superseded'},
 el:{home:'Χώρος εργασίας',help:'Βοήθεια',exit:'Έξοδος',jobs:'Μηχανισμός εργασιών',demo:'Δοκιμαστική τοπική εργασία',start:'Έναρξη',cancel:'Ακύρωση',intro:'Τοπική βάση · χωρίς λογαριασμό ή δίκτυο. Ο κατάλογος και ο editor ακολουθούν σε επόμενες εκδόσεις.',guide:'Εκκινήστε μια δοκιμαστική εργασία, παρακολουθήστε την πρόοδο ή ακυρώστε. Η Έξοδος κλείνει την εφαρμογή. Δεν φορτώνεται εκπαιδευτικό υλικό.',connected:'Τοπική σύνδεση ενεργή',error:'Η τοπική σύνδεση δεν είναι διαθέσιμη. Επανεκκινήστε την εφαρμογή.',queued:'Σε αναμονή',running:'Εκτελείται',cancelling:'Ακυρώνεται',succeeded:'Ολοκληρώθηκε',failed:'Απέτυχε',cancelled:'Ακυρώθηκε',timed_out:'Υπέρβαση χρόνου',stale:'Παρωχημένη εργασία'}
};
let lang=initial==='el'?'el':'en', page='home', revision=0, active=null, state='connected', connected=false;
const terminal=new Set(['succeeded','failed','cancelled','timed_out','stale']);
function draw(){const w=words[lang];document.documentElement.lang=lang;$('lang').value=lang;document.querySelectorAll('[data-label]').forEach(e=>e.textContent=w[e.dataset.label]);$('heading').textContent=w[page];$('intro').textContent=w[page==='home'?'intro':'guide'];$('work').hidden=page!=='home';$('state').textContent=w[state]||w.error;$('start').disabled=!connected;$('exit').disabled=!connected;$('cancel').disabled=!connected||!active;}
async function api(path,data){const options={headers:{'X-DesMou-Session':token},cache:'no-store',credentials:'omit'};if(data!==undefined){options.method='POST';options.headers['Content-Type']='application/json';options.body=JSON.stringify(data);}const r=await fetch(path,options);if(!r.ok)throw Error('request failed');return r.json();}
function fail(){state='error';connected=false;active=null;draw();}
async function poll(id,rev){try{const j=await api('/api/jobs/'+id);if(active!==id||rev!==revision)return;state=j.current?j.state:'stale';$('progress').value=j.progress;if(terminal.has(state))active=null;draw();if(active===id)setTimeout(()=>poll(id,rev),100);}catch(e){if(active===id)fail();}}
$('lang').onchange=()=>{lang=$('lang').value;draw();};$('home').onclick=()=>{page='home';draw();};$('help').onclick=()=>{page='help';draw();};
$('start').onclick=async()=>{const rev=++revision;active=null;state='queued';$('progress').value=0;draw();try{const j=await api('/api/jobs',{revision:rev,steps:100});if(rev!==revision)return;active=j.id;draw();poll(j.id,rev);}catch(e){if(rev===revision)fail();}};
$('cancel').onclick=async()=>{const id=active;if(id)try{await api('/api/jobs/'+id+'/cancel',{});}catch(e){if(active===id)fail();}};
$('exit').onclick=async()=>{try{await api('/api/shutdown',{});connected=false;active=null;draw();}catch(e){fail();}};
draw();api('/api/ready',{}).then(()=>{connected=true;draw();}).catch(fail);
