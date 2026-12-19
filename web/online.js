'use strict';
// A user gesture opens a top-level browsing context. No Web proxy, history,
// shared session, automatic suggestions or network activity on typing.
function onlineTarget(raw, engine) {
    const value = raw.trim();
    if (/^(?:localhost|127(?:\.\d+){0,3})(?:[\/:#]|$)/i.test(value) ||
        /^[A-Z\d]{4}-[A-Z\d]{4}$/.test(value) || value.length > 1024 || /[\u0000-\u001f\u007f\\]/.test(value) ||
        /#(?:boot|native):|^https?:\/\/(?:localhost|127\.)|^\/\/|^[a-z][a-z0-9+.-]*:(?!\/\/)/i.test(value)) return null;
    const direct = /^(?:[a-z][a-z0-9+.-]*:\/\/|(?:[a-z0-9-]+\.)+[a-z]{2,}(?:[\/?#:]|$))/i.test(value);
    if (direct) {
        try {
            const url = new URL(value.includes('://') ? value : 'https://' + value);
            if (url.protocol !== 'https:' || url.username || url.password || url.port ||
                /\s/.test(value) || !/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i.test(url.hostname) ||
                /\.(?:localhost|local|internal)$/i.test(url.hostname)) return null;
            return {url:url.href, name:url.hostname};
        } catch { return null; }
    }
    const google = engine === 'Google';
    const address = new URL(google ? 'https://www.google.com/' : 'https://duckduckgo.com/');
    if (value) {
        if (google) address.pathname = '/search';
        address.searchParams.set('q', value);
    }
    return {url:address.href, name:google ? 'Google' : 'DuckDuckGo'};
}

function onlineLink(url, label) {
    const link = document.createElement('a');
    link.href = url;
    link.rel = 'noopener noreferrer';
    link.referrerPolicy = 'no-referrer';
    link.target = '_blank';
    link.textContent = label;
    return link;
}

function onlineNotice(message, url, failed) {
    const el = document.documentElement.lang === 'el';
    document.getElementById('online-notice')?.remove();
    const box = document.createElement('div');
    box.id = 'online-notice';
    box.setAttribute('role', failed ? 'alert' : 'status');
    box.append(message);
    if (url && /^https:\/\//i.test(url))
        box.append(onlineLink(url, el ? 'Άνοιγμα σε νέα καρτέλα ↗' : 'Open in a new tab ↗'));
    const close = document.createElement('button');
    close.textContent = '×';
    close.setAttribute('aria-label', el ? 'Κλείσιμο' : 'Close');
    close.onclick = () => box.remove();
    box.append(close);
    document.body.append(box);
    if (!failed) setTimeout(() => {
        if (!box.matches(':focus-within,:hover')) box.remove();
    }, 8500);
}

function onlineSearch() {
    const el = document.documentElement.lang === 'el';
    const dialog = document.createElement('dialog');
    dialog.id = 'online-search';
    dialog.setAttribute('aria-labelledby','online-title');
    const heading = document.createElement('h2');
    heading.id = 'online-title';
    heading.textContent = el ? 'Αναζήτηση στο Web' : 'Search the web';
    const close = document.createElement('button');
    close.type = 'button';
    close.textContent = '×';
    close.setAttribute('aria-label', el ? 'Κλείσιμο' : 'Close');
    close.onclick = () => dialog.close();
    const field = document.createElement('input');
    field.type = 'search';
    field.autocomplete = 'off';
    field.spellcheck = false;
    field.maxLength = 1024;
    field.placeholder = el ? 'Λέξεις ή διεύθυνση HTTPS' : 'Search terms or HTTPS address';
    field.setAttribute('aria-label',field.placeholder);
    const select = document.createElement('select');
    select.setAttribute('aria-label',el ? 'Μηχανή αναζήτησης' : 'Search engine');
    for (const name of ['Google','DuckDuckGo']) select.add(new Option(name,name));
    const actions = document.createElement('div');
    const go = document.createElement('button');
    go.type = 'button';
    const hint = document.createElement('p');
    hint.setAttribute('role','status');
    function update() {
        const target = onlineTarget(field.value,select.value);
        go.disabled = !target;
        go.textContent = !target || !field.value.trim() || target.name !== select.value ?
            (el ? 'Άνοιγμα ↗' : 'Open ↗') : (el ? 'Αναζήτηση ↗' : 'Search ↗');
        hint.textContent = !target ? (el ? 'Γράψε όρους αναζήτησης ή δημόσια διεύθυνση HTTPS, χωρίς κωδικούς.' :
            'Enter search terms or a public HTTPS address without login details.') :
            (el ? 'Θα ανοίξει σε νέα καρτέλα · ' : 'Opens in a new tab · ') + target.name;
    }
    go.onclick = () => {
        const target = onlineTarget(field.value,select.value);
        if (!target) return;
        const link = onlineLink(target.url,target.name);
        link.hidden = true;
        dialog.append(link);
        link.click();
        dialog.close();
        onlineNotice(el ? 'Αν δεν άνοιξε η σελίδα' : 'If the page did not open',target.url,false);
    };
    field.oninput = select.onchange = update;
    field.onkeydown = event => {
        if (event.key === 'Enter' && !event.isComposing) {event.preventDefault();go.click();}
    };
    actions.append(select,go);
    dialog.append(close,heading,field,actions,hint);
    dialog.onclose = () => dialog.remove();
    document.body.append(dialog);
    update();
    dialog.showModal();
    field.focus();
}

const onlineButton = document.getElementById('web');
if (onlineButton) onlineButton.addEventListener('click',onlineSearch);
