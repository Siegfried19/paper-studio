'use strict';
/* Paper Studio — the page. No libraries. Talks to server.py over /api/... .
   Routes:  #/  home · #/p/<id>/outline · #/p/<id>/para[/<zh file>] · #/p/<id>/latex
   Only the program's own words switch language (T below); what is written in the paper is shown as it is. */

// ------------------------------------------------------------------ words of the interface
const T = {
  zh: {
    brand: '论文工作台', papersOn: '这台电脑上的 {0} 篇', myPapers: '我的论文', open: '打开',
    addPaper: '＋ 加一篇', addHint: '贴这台电脑上论文文件夹的路径（贴 Overleaf 链接要等接上 Overleaf 以后）',
    add: '加', remove: '从列表拿掉', removeAsk: '把“{0}”从列表拿掉？硬盘上的文件不动。',
    notSynced: '还没接上 Overleaf', folderGone: '文件夹不在了', noPapers: '还没有论文。',
    outline: '大纲', paras: '逐段', latex: 'LaTeX 和 PDF',
    tabNotes: '材料', notesHd: '材料', noNotes: '材料的文件夹里还没有 Markdown 文件。',
    saved: '已存 {0}', saving: '在存…', pull: '↓ 拉下来', push: '↑ 推上去', compile: '编译',
    notYetSync: '接上 Overleaf 以后才能用（下一步做）', notYetLatex: '编译和看 PDF 还没做',
    savedIn: '这一页存在', sameCopy: '· 你在这里改、Claude 直接改文件，都是这一份',
    clickToEdit: '点一下就能改，停手一秒自动存；Esc 撤回', noOutline: '这一篇还没有中文大纲。', makeOutline: '建一个',
    sections: '节和段', nParas: '{0} 段', paraN: '第 {0} 段', match: '对上了', follow: '要跟着改', none: '英文没写',
    cMatch: '对上 {0}', cFollow: '要跟着改 {0}', cNone: '没写 {0}',
    lgMatch: '中英对上了', lgFollow: '中文改过，英文要跟着改', lgNone: '英文还没写',
    zhFirst: '中文（先写这边）', enLatex: 'English · LaTeX', comments: '批注（你和 Claude 都看得到）',
    stale: '中文改过，这段英文还是改以前的', markMatch: '标成对上了', neverMarked: '还没对过中文；对完点右边',
    enEmpty: '英文还没写，点这里写', lines: '{0} 第 {1}–{2} 行', addComment: '写一句批注，回车发出',
    you: '你', addPara: '+ 加一段', newPara: '新的一段', onlyFollow: '只看要跟着改的', showAll: '全部显示',
    noSections: '还没有按节写的中文：在中文文件夹里放 01_introduction.md 这样的文件，段落用“## ¶ 编号 标题”开头。',
    extChanged: '文件在外面改过（可能是 Claude），已经重新载入', extChangedEditing: '你正在改的这个文件在外面也改了，存的时候会先对一下',
    conflict: '没存上：这个文件在外面改过。你改的在下面，先复制出来，再载入新的。', loadNew: '载入新的',
    latexLater: '改 .tex、编译、看 PDF 还没做，排在接上 Overleaf 之后。', error: '出错了：{0}',
    titleEmpty: '（没有标题）', emptyBlock: '（空）', notes: '说明', notesCount: '{0}（{1} 行）',
  },
  en: {
    brand: 'Paper Studio', papersOn: '{0} papers on this computer', myPapers: 'My papers', open: 'Open',
    addPaper: '+ Add a paper', addHint: 'Paste the path of a paper folder on this computer (Overleaf links come once Overleaf is connected)',
    add: 'Add', remove: 'Take off the list', removeAsk: 'Take "{0}" off the list? Nothing on disk is touched.',
    notSynced: 'Not connected to Overleaf yet', folderGone: 'Folder is gone', noPapers: 'No papers yet.',
    outline: 'Outline', paras: 'Paragraphs', latex: 'LaTeX & PDF',
    tabNotes: 'Notes', notesHd: 'Notes', noNotes: 'No Markdown files in the notes folder yet.',
    saved: 'Saved {0}', saving: 'Saving…', pull: '↓ Pull', push: '↑ Push', compile: 'Compile',
    notYetSync: 'Available once Overleaf is connected (next step)', notYetLatex: 'Compiling and the PDF are not built yet',
    savedIn: 'This page is saved in', sameCopy: "· your edits here and Claude's edits to the file are one and the same copy",
    clickToEdit: 'Click to edit; saved a second after you stop; Esc to undo', noOutline: 'This paper has no Chinese outline yet.', makeOutline: 'Create one',
    sections: 'Sections & paragraphs', nParas: '{0} ¶', paraN: '¶{0}', match: 'Match', follow: 'To follow', none: 'English not written',
    cMatch: 'Match {0}', cFollow: 'To follow {0}', cNone: 'Not written {0}',
    lgMatch: 'Chinese and English match', lgFollow: 'Chinese changed · English to follow', lgNone: 'English not written',
    zhFirst: 'Chinese (write this first)', enLatex: 'English · LaTeX', comments: 'Comments (seen by you and Claude)',
    stale: 'The Chinese changed; this English is from before', markMatch: 'Mark as matching', neverMarked: 'Not checked against the Chinese yet; mark it when done',
    enEmpty: 'No English yet — click to write', lines: '{0} lines {1}–{2}', addComment: 'Add a comment, Enter to send',
    you: 'You', addPara: '+ Paragraph', newPara: 'New paragraph', onlyFollow: 'Only those to follow', showAll: 'Show all',
    noSections: 'No per-section Chinese yet: put files like 01_introduction.md in the Chinese folder, each paragraph starting with "## ¶ id title".',
    extChanged: 'A file was changed outside (maybe by Claude) and has been reloaded', extChangedEditing: 'The file you are editing was changed outside too; it will be checked when saving',
    conflict: 'Not saved: the file was changed outside. Your text is below; copy it, then load the new version.', loadNew: 'Load the new version',
    latexLater: 'Editing .tex, compiling and the PDF are not built yet; they come after the Overleaf connection.', error: 'Error: {0}',
    titleEmpty: '(no title)', emptyBlock: '(empty)', notes: 'Notes', notesCount: '{0} ({1} lines)',
  },
};
// Overleaf
Object.assign(T.zh, {
  addHint: '贴这台电脑上论文文件夹的路径',
  vcsNone: '还没接上 Overleaf', vcsSame: '和 Overleaf 一样', vcsLocal: '本地改了 {0} 处没推上去',
  vcsBehind: 'Overleaf 上有新的', vcsBoth: '本地改了 {0} 处 · Overleaf 上也有新的',
  connect: '接上 Overleaf', connectTitle: '把这一篇接上 Overleaf',
  connectHint: '贴这篇在 Overleaf 上的项目链接（打开项目时浏览器地址栏里 https://www.overleaf.com/project/… 那一串）。这台电脑上的中文文件夹不会传上去，合作者看不到。',
  connectGo: '接上', pulling: '在拉…', pushing: '在推…', pulled: '已经从 Overleaf 拉下来', pushed: '已经推上 Overleaf',
  loginTitle: 'Overleaf 要令牌',
  loginHint: '在 Overleaf 账号设置 → Git Integration 里生成一个令牌，贴在这里。这台电脑会记住它，以后不再问。',
  loginGo: '存好，接着做', cancel: '先不动',
  conflictsTitle: '两边改了同一个文件',
  conflictsHint: '你这边和 Overleaf 上都改了下面这些文件。每个文件挑一边留下。现在两边的内容都还在，没挑完不会合并。',
  mine: '留我这边的', theirs: '留 Overleaf 上的', gone: '（这一边删掉了这个文件）', resolveGo: '按选的合并',
  lastSync: '上次和 Overleaf 同步 {0}', unpushed: '本地有 {0} 处没推上去', neverSynced: '接上了，还没同步过',
});
Object.assign(T.en, {
  addHint: 'Paste the path of a paper folder on this computer',
  vcsNone: 'Not connected to Overleaf', vcsSame: 'Same as Overleaf', vcsLocal: '{0} changes here not pushed',
  vcsBehind: 'New changes on Overleaf', vcsBoth: '{0} changes here · new changes on Overleaf too',
  connect: 'Connect Overleaf', connectTitle: 'Connect this paper to Overleaf',
  connectHint: "Paste the link of this paper's Overleaf project (the https://www.overleaf.com/project/… address of the open project). The Chinese folder on this computer is never sent; collaborators cannot see it.",
  connectGo: 'Connect', pulling: 'Pulling…', pushing: 'Pushing…', pulled: 'Pulled from Overleaf', pushed: 'Pushed to Overleaf',
  loginTitle: 'Overleaf needs a token',
  loginHint: 'Create a token in Overleaf: Account Settings → Git Integration, and paste it here. This computer remembers it.',
  loginGo: 'Save and go on', cancel: 'Not now',
  conflictsTitle: 'The same file was changed on both sides',
  conflictsHint: 'These files were changed both here and on Overleaf. Pick which version to keep for each. Both versions are still there; nothing is merged until every file has a pick.',
  mine: 'Keep mine', theirs: 'Keep Overleaf’s', gone: '(this side deleted the file)', resolveGo: 'Merge as picked',
  lastSync: 'Last synced with Overleaf {0}', unpushed: '{0} changes here not pushed', neverSynced: 'Connected, not synced yet',
});
let lang = localStorage.getItem('ps-lang') === 'en' ? 'en' : 'zh';
function t(k, ...a) {
  let s = (T[lang][k] ?? T.zh[k] ?? k);
  a.forEach((v, i) => { s = s.split('{' + i + '}').join(String(v)); });
  return s;
}

// ------------------------------------------------------------------ state and small helpers
const S = { papers: [], paper: null, route: null, known: {}, viewFiles: [], editing: null, filter: false };
const $ = (sel, el = document) => el.querySelector(sel);

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k === 'html') el.innerHTML = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const kid of kids.flat()) if (kid !== null && kid !== undefined && kid !== false)
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  return el;
}
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function inline(md) {
  let x = esc(md);
  x = x.replace(/`([^`]+)`/g, '<code>$1</code>');
  x = x.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
  x = x.replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  x = x.replace(/〔[^〕]*〕/g, m => `<span class="todo">${m}</span>`);
  return x;
}

function texHtml(src) {
  return src.split('\n').map(line => {
    let i = -1;
    for (let k = 0; k < line.length; k++) if (line[k] === '%' && (k === 0 || line[k - 1] !== '\\')) { i = k; break; }
    const code = i >= 0 ? line.slice(0, i) : line, cm = i >= 0 ? line.slice(i) : '';
    const x = esc(code).replace(/(\\pending\{[^}]*\})|(\\cite[a-zA-Z]*\{[^}]*\})|(\\[A-Za-z]+)/g,
      (m, p, c) => `<span class="${p ? 'pend' : c ? 'cite' : 'cmd'}">${m}</span>`);
    return x + (cm ? `<span class="cm">${esc(cm)}</span>` : '');
  }).join('\n');
}

let toastTimer = null;
function toast(msg, warn = false) {
  const el = $('#toast');
  el.textContent = msg;
  el.className = 'toast on' + (warn ? ' warn' : '');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.className = 'toast'; }, warn ? 6000 : 3000);
}

function hhmm() { const d = new Date(); return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); }
function setSaved(state) {
  const el = $('#saved');
  if (state === 'busy') { el.className = 'saved busy'; el.textContent = t('saving'); return; }
  S.savedAt = hhmm();
  el.className = 'saved on';
  el.textContent = t('saved', S.savedAt);
}

async function api(path, body) {
  const opt = body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
  const r = await fetch(path, opt);
  let data;
  try { data = await r.json(); } catch { data = { error: r.statusText }; }
  if (!r.ok) { const e = new Error(data.error || r.statusText); e.status = r.status; e.data = data; throw e; }
  return data;
}
async function op(body) {
  const r = await api(`/api/p/${encodeURIComponent(S.paper.id)}/op`, body);
  Object.assign(S.known, r.versions || {});
  return r;
}

// ------------------------------------------------------------------ editing in place
function autosize(ta) { ta.style.height = 'auto'; ta.style.height = (ta.scrollHeight + 2) + 'px'; }

/* Make `el` editable: click → a textarea with raw(); typing saves after a second's pause; leaving the box
   (or Ctrl+Enter; Enter for one-line fields) saves and redraws; Esc puts back what was there. */
function editable(el, { raw, save, file, mono = false, single = false, empty = '' }) {
  el.classList.add('ed');
  el.title = t('clickToEdit');
  if (empty && !raw().trim()) { el.classList.add('empty'); el.dataset.empty = empty; }
  el.addEventListener('click', e => {
    if (e.target.closest('a') || S.editing) return;
    start();
  });
  function start() {
    const original = raw();
    const ta = h('textarea', { class: 'editing' + (mono ? ' mono' : ''), spellcheck: mono ? 'true' : 'false' });
    ta.value = original;
    el.replaceWith(ta);
    autosize(ta);
    ta.focus();
    ta.setSelectionRange(ta.value.length, ta.value.length);
    S.editing = { file, warned: false };
    let timer = null, chain = Promise.resolve(), last = original, failed = false, closing = false;
    const flush = () => {
      clearTimeout(timer);
      chain = chain.then(async () => {
        const v = ta.value;
        if (failed || v === last) return;
        setSaved('busy');
        try { await save(v); last = v; setSaved(); }
        catch (err) { failed = true; showConflict(ta, v, err); }
      });
      return chain;
    };
    ta.addEventListener('input', () => { autosize(ta); clearTimeout(timer); timer = setTimeout(flush, 1000); });
    ta.addEventListener('keydown', e => {
      if (e.isComposing) return;
      if (e.key === 'Escape') { e.preventDefault(); ta.value = original; ta.blur(); }
      else if (e.key === 'Enter' && (single || e.ctrlKey || e.metaKey)) { e.preventDefault(); ta.blur(); }
    });
    ta.addEventListener('blur', async () => {
      if (closing) return;
      closing = true;
      await flush();
      if (failed) return;
      S.editing = null;
      render(true);
    });
  }
}

function showConflict(ta, text, err) {
  const box = h('div', { class: 'conflict' },
    err.status === 409 ? t('conflict') : t('error', err.message),
    h('pre', { text }),
    h('button', { class: 'btn small', onclick: () => { S.editing = null; render(true); } }, t('loadNew')));
  ta.after(box);
  setSaved();
  $('#saved').textContent = '';
}

// ------------------------------------------------------------------ routing and the top bar
function parseRoute() {
  const parts = location.hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent);
  if (parts[0] === 'p' && parts[1]) return { pid: parts[1], view: parts[2] || 'outline', arg: parts.slice(3).join('/') || null };
  return { pid: null, view: 'home' };
}

function renderTop() {
  $('#brand-name').textContent = t('brand');
  $('#brand-sub').textContent = S.paper ? S.paper.name : t('papersOn', S.papers.length);
  document.title = S.paper ? `${S.paper.name} · ${t('brand')}` : t('brand');
  document.documentElement.lang = lang === 'en' ? 'en' : 'zh-CN';
  const tabs = $('#tabs');
  tabs.replaceChildren();
  const sync = $('#sync');
  sync.replaceChildren();
  if (S.paper) {
    const base = `#/p/${encodeURIComponent(S.paper.id)}/`;
    const views = [['outline', 'outline'], ['para', 'paras'], ['latex', 'latex']];
    if (S.paper.has_notes) views.splice(2, 0, ['notes', 'tabNotes']);   // only for a paper that keeps notes
    for (const [v, k] of views)
      tabs.append(h('a', { class: 'tab' + (S.route.view === v ? ' on' : ''), href: base + v }, t(k)));
    const v = S.paper.vcs || {};
    if (!v.connected) {
      sync.append(h('span', { class: 'pill none' }, t('vcsNone')),
        h('button', { class: 'btn', onclick: openConnect }, t('connect')));
    } else {
      const local = v.changed.length + v.ahead;
      const [cls, text] = local && v.behind ? ['follow', t('vcsBoth', local)] : local ? ['follow', t('vcsLocal', local)]
        : v.behind ? ['blue', t('vcsBehind')] : ['match', t('vcsSame')];
      const busy = S.vcsBusy;
      sync.append(h('span', { class: 'pill ' + cls, title: v.last_fetch_text ? t('lastSync', v.last_fetch_text) : '' }, text),
        h('button', { class: 'btn', disabled: !!busy, onclick: () => doVcs('pull') }, busy === 'pull' ? t('pulling') : t('pull')),
        h('button', { class: 'btn', disabled: !!busy, onclick: () => doVcs('push') }, busy === 'push' ? t('pushing') : t('push')));
    }
    sync.append(h('button', { class: 'btn primary', disabled: !S.paper.tex, title: S.paper.tex ? 'Ctrl+Enter' : t('noTexShort'), onclick: () => {
      if (S.route.view === 'latex' && S.tex) S.tex.compile();
      else { S.compileOnOpen = true; location.hash = `#/p/${encodeURIComponent(S.paper.id)}/latex`; }
    } }, t('compile')));
  }
  const s = $('#saved');
  if (S.savedAt && s.classList.contains('on')) s.textContent = t('saved', S.savedAt);
  $('#lang').textContent = lang === 'en' ? '中' : 'EN';
}

async function render(keepScroll = false) {
  const scroller = $('#view .main') || $('#view .scroll');
  const top = keepScroll && scroller ? scroller.scrollTop : 0;
  S.route = parseRoute();
  try {
    S.papers = await api('/api/papers');
    S.paper = S.route.pid ? S.papers.find(p => p.id === S.route.pid) || null : null;
    if (S.route.pid && !S.paper) { location.hash = '#/'; return; }
    renderTop();
    // opening a paper pulls from Overleaf once, so what is shown starts from the latest
    if (S.paper && S.paper.id !== S.pulledFor && S.paper.vcs && S.paper.vcs.connected) {
      S.pulledFor = S.paper.id;
      setTimeout(() => doVcs('pull', {}, true), 0);
    }
    S.viewFiles = [];
    S.alsoFile = null;
    S.tex = null;
    let node;
    if (!S.paper) node = await viewHome();
    else if (S.route.view === 'para') node = await viewPara(S.route.arg);
    else if (S.route.view === 'latex') node = await viewLatex(S.route.arg);
    else if (S.route.view === 'notes') node = await viewNotes(S.route.arg);
    else node = await viewOutline();
    $('#view').replaceChildren(node);
  } catch (err) {
    $('#view').replaceChildren(h('div', { class: 'scroll' }, h('div', { class: 'lib' }, h('p', { class: 'err' }, t('error', err.message)))));
  }
  const sc = $('#view .main') || $('#view .scroll');
  if (sc && top) sc.scrollTop = top;
}

// ------------------------------------------------------------------ Overleaf: buttons and dialogs
function homeSyncText(v) {
  if (!v || !v.connected) return t('notSynced');
  const local = v.changed.length + v.ahead;
  const when = v.last_fetch_text ? t('lastSync', v.last_fetch_text) : t('neverSynced');
  return local ? `${when} · ${t('unpushed', local)}` : when;
}

function modal(title, ...body) {
  const box = h('div', { class: 'modal' }, h('h3', {}, title), ...body);
  const bg = h('div', { class: 'modal-bg' }, box);
  document.body.append(bg);
  return () => bg.remove();
}

/* pull | push | connect | resolve. A missing token opens the token box and then tries again; a
   conflict opens the conflict box. quiet: the automatic pull on opening a paper says nothing on success. */
async function doVcs(opName, extra = {}, quiet = false) {
  if (S.vcsBusy || !S.paper) return;
  S.vcsBusy = opName;
  renderTop();
  let ok = false, after = null;
  try {
    const r = await api(`/api/p/${encodeURIComponent(S.paper.id)}/vcs`, { op: opName, ...extra });
    S.paper.vcs = r;
    ok = true;
    if (!quiet) toast(opName === 'push' ? t('pushed') : t('pulled'));
  } catch (e) {
    if (e.status === 401) after = () => openLogin(() => doVcs(opName, extra, quiet));
    else if (e.status === 409 && e.data && e.data.error === 'conflicts') after = () => openConflicts(e.data, opName);
    else toast(t('error', e.message), true);
  } finally {
    S.vcsBusy = null;
  }
  if (after) after();
  if (ok && !S.editing) await render(true); else renderTop();
}

function openConnect() {
  const input = h('input', { class: 'wide', placeholder: 'https://www.overleaf.com/project/…', spellcheck: 'false' });
  const err = h('div', { class: 'err' });
  const go = h('button', { class: 'btn primary' }, t('connectGo'));
  const close = modal(t('connectTitle'), h('p', {}, t('connectHint')), input, err,
    h('div', { class: 'modal-act' }, h('button', { class: 'btn', onclick: () => close() }, t('cancel')), go));
  go.onclick = async () => {
    err.textContent = '';
    go.disabled = true;
    try {
      S.paper.vcs = await api(`/api/p/${encodeURIComponent(S.paper.id)}/vcs`, { op: 'connect', link: input.value });
      close();
      S.pulledFor = S.paper.id;
      render(true);
    } catch (e) {
      go.disabled = false;
      if (e.status === 401) { close(); openLogin(openConnect); }
      else err.textContent = e.message;
    }
  };
  input.focus();
}

function openLogin(retry) {
  const input = h('input', { class: 'wide', type: 'password', autocomplete: 'off', spellcheck: 'false' });
  const err = h('div', { class: 'err' });
  const go = h('button', { class: 'btn primary' }, t('loginGo'));
  const close = modal(t('loginTitle'), h('p', {}, t('loginHint')), input, err,
    h('div', { class: 'modal-act' }, h('button', { class: 'btn', onclick: () => close() }, t('cancel')), go));
  go.onclick = async () => {
    err.textContent = '';
    try {
      await api(`/api/p/${encodeURIComponent(S.paper.id)}/vcs`, { op: 'login', token: input.value });
      input.value = '';
      close();
      retry();
    } catch (e) { err.textContent = e.message; }
  };
  input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) go.click(); });
  input.focus();
}

function openConflicts(data, thenOp) {
  const picks = {};
  const go = h('button', { class: 'btn primary', disabled: true }, t('resolveGo'));
  const rows = data.both.map(f => {
    const pane = (side, text) => h('label', { class: 'side' },
      h('div', { class: 'side-hd' }, h('input', { type: 'radio', name: 'pick-' + f.file, onchange: () => {
        picks[f.file] = side;
        go.disabled = data.both.some(x => !picks[x.file]);
      } }), ' ', t(side)),
      h('pre', {}, text === null ? t('gone') : text));
    return h('div', { class: 'conf' }, h('div', { class: 'conf-file' }, f.file), h('div', { class: 'sides' }, pane('mine', f.mine), pane('theirs', f.theirs)));
  });
  const close = modal(t('conflictsTitle'), h('p', {}, t('conflictsHint')), ...rows,
    h('div', { class: 'modal-act' }, h('button', { class: 'btn', onclick: () => close() }, t('cancel')), go));
  go.onclick = async () => {
    close();
    await doVcs('resolve', { picks });
    if (thenOp === 'push') await doVcs('push');
  };
}

// ------------------------------------------------------------------ home
async function viewHome() {
  const list = S.papers.map(p => h('div', { class: 'strip' + (p.exists ? '' : ' gone') },
    h('div', { class: 's-main' },
      h('div', { class: 's-name' }, p.name),
      h('div', { class: 's-title' }, p.title || '')),
    h('div', { class: 's-info' },
      h('div', {}, h('code', {}, p.path)),
      h('div', {}, !p.exists ? t('folderGone') : homeSyncText(p.vcs),
        ' · ', h('a', { href: '#', onclick: async e => {
          e.preventDefault();
          if (!confirm(t('removeAsk', p.name))) return;
          await api('/api/papers/remove', { id: p.id });
          render();
        } }, t('remove')))),
    p.exists ? h('a', { class: 'btn primary', href: `#/p/${encodeURIComponent(p.id)}/outline` }, t('open')) : null));
  const input = h('input', { placeholder: '~/Projects/overleaf/…', spellcheck: 'false' });
  const err = h('div', { class: 'err' });
  const addIt = async () => {
    err.textContent = '';
    try { await api('/api/papers', { path: input.value }); render(); }
    catch (e) { err.textContent = e.message; }
  };
  input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) addIt(); });
  return h('div', { class: 'scroll' }, h('div', { class: 'lib' },
    h('h2', {}, t('myPapers')),
    S.papers.length ? list : h('p', { class: 'blank' }, t('noPapers')),
    h('div', { class: 'strip add' },
      h('div', { class: 's-main' }, h('div', { class: 's-name' }, t('addPaper')), h('div', { class: 's-title' }, t('addHint')), err),
      input, h('button', { class: 'btn', onclick: addIt }, t('add')))));
}

// ------------------------------------------------------------------ outline (any Markdown file, block by block)
function lineEditor(file, start, end) {
  const cur = { start, end };
  return async text => {
    await op({ op: 'replace_lines', file, version: S.known[file], start: cur.start, end: cur.end, text });
    cur.end = text === '' ? cur.start : cur.start + text.split('\n').length;
  };
}
const joinRow = cells => '| ' + cells.map(c => c.replace(/\n/g, ' ').replace(/\|/g, '\\|').trim()).join(' | ') + ' |';

function mdBlock(file, b, into) {
  if (b.type === 'h') {
    const save = lineEditor(file, b.start, b.end);
    const el = h('div', { class: b.level === 1 ? 'doc-title' : b.level === 2 ? 'h2' : 'h3', html: inline(b.text) });
    editable(el, { raw: () => b.text, single: true, file, save: v => save('#'.repeat(b.level) + ' ' + v.replace(/\n/g, ' ').trim()) });
    return el;
  }
  if (b.type === 'p' || b.type === 'code') {
    const el = b.type === 'code' ? h('pre', { class: 'code', text: b.text }) : h('div', { class: 'blk', html: inline(b.text).replace(/\n/g, '<br>') });
    editable(el, { raw: () => b.text, file, mono: b.type === 'code', save: lineEditor(file, b.start, b.end) });
    return el;
  }
  if (b.type === 'quote') {
    const save = lineEditor(file, b.start, b.end);
    const el = h('div', { class: 'quote', html: inline(b.text).replace(/\n/g, '<br>') });
    editable(el, { raw: () => b.text, file, save: v => save(v === '' ? '' : v.split('\n').map(l => l ? '> ' + l : '>').join('\n')) });
    return el;
  }
  if (b.type === 'list') {
    const list = h(b.ordered ? 'ol' : 'ul', { class: 'md-list' });
    for (const it of b.items) {
      const save = lineEditor(file, it.start, it.end);
      const body = h('div', { html: inline(it.text).replace(/\n/g, '<br>') });
      const pad = ' '.repeat(it.marker.length + 1);
      editable(body, { raw: () => it.text, file, save: v => save(v.trim() === '' ? '' : it.marker + ' ' + v.split('\n').join('\n' + pad)) });
      list.append(h('li', {}, body));
    }
    return list;
  }
  if (b.type === 'table') {
    const table = h('table', { class: 'md' });
    const rows = b.rows;
    rows.forEach((r, ri) => {
      if (r.sep) return;
      const isHead = rows[ri + 1] && rows[ri + 1].sep;
      const tr = h('tr');
      r.cells.forEach((c, ci) => {
        const save = lineEditor(file, r.line, r.line + 1);
        const cell = h('div', { html: inline(c) });
        editable(cell, { raw: () => r.cells[ci], single: true, file, empty: ' ',
          save: async v => { const cells = [...r.cells]; cells[ci] = v; await save(joinRow(cells)); r.cells = cells; } });
        tr.append(h(isHead ? 'th' : 'td', {}, cell));
      });
      table.append(tr);
    });
    return table;
  }
  if (b.type === 'hr') return h('hr');
  return h('div', { text: JSON.stringify(b) });
}

async function viewOutline() {
  const file = `${S.paper.zh_dir}/outline.md`;
  const d = await api(`/api/p/${encodeURIComponent(S.paper.id)}/md?file=${encodeURIComponent(file)}`);
  S.known[file] = d.version;
  S.viewFiles = [file];
  const page = h('div', { class: 'page' });
  if (!d.exists) {
    page.append(h('p', { class: 'blank' }, t('noOutline'), ' ',
      h('button', { class: 'btn', onclick: async () => { await op({ op: 'create_outline' }); render(); } }, t('makeOutline'))));
    return h('div', { class: 'scroll' }, page);
  }
  mdPage(page, file, d.blocks);
  return h('div', { class: 'scroll' }, page);
}

/* A Markdown file drawn block by block into `page`; every "## " heading starts a card. */
function mdPage(page, file, blocks) {
  page.append(h('div', { class: 'where' }, t('savedIn'), ' ', h('code', {}, file), ' ', t('sameCopy')));
  let box = page;
  for (const b of blocks) {
    if (b.type === 'h' && b.level === 2) { box = h('div', { class: 'card' }); page.append(box); }
    box.append(mdBlock(file, b));
  }
}

// ------------------------------------------------------------------ notes (the Markdown files of the notes folder)
async function viewNotes(fileArg) {
  const pid = encodeURIComponent(S.paper.id);
  const list = await api(`/api/p/${pid}/notes`);
  if (!list.length) return h('div', { class: 'scroll' }, h('div', { class: 'page' }, h('p', { class: 'blank' }, t('noNotes'))));
  const file = list.some(n => n.file === fileArg) ? fileArg : list[0].file;
  const d = await api(`/api/p/${pid}/md?file=${encodeURIComponent(file)}`);
  S.known[file] = d.version;
  S.viewFiles = [file];
  const side = h('div', { class: 'side' }, h('h3', {}, t('notesHd')));
  for (const n of list)
    side.append(h('a', { class: 'sec-item' + (n.file === file ? ' on' : ''), href: `#/p/${pid}/notes/${encodeURIComponent(n.file)}` }, n.title));
  const page = h('div', { class: 'page', style: 'width:min(1080px,calc(100% - 44px))' });
  mdPage(page, file, d.blocks);
  return h('div', { style: 'display:flex;flex:1;min-width:0' }, side, h('div', { class: 'scroll', style: 'min-width:0' }, page));
}

// ------------------------------------------------------------------ paragraphs
async function viewPara(fileArg) {
  const pid = encodeURIComponent(S.paper.id);
  const secs = await api(`/api/p/${pid}/sections`);
  if (!secs.length) return h('div', { class: 'scroll' }, h('div', { class: 'page' }, h('p', { class: 'blank' }, t('noSections'))));
  const file = secs.some(s => s.file === fileArg) ? fileArg : secs[0].file;
  const d = await api(`/api/p/${pid}/section?file=${encodeURIComponent(file)}`);
  Object.assign(S.known, { [d.file]: d.version, [d.tex_file]: d.tex_version, [d.comments_file]: d.comments_version, [d.status_file]: d.status_version });
  S.viewFiles = [d.file, d.tex_file, d.comments_file, d.status_file];

  // sidebar
  const side = h('div', { class: 'side' }, h('h3', {}, t('sections')));
  for (const s of secs) {
    side.append(h('a', { class: 'sec-item' + (s.file === file ? ' on' : ''), href: `#/p/${pid}/para/${encodeURIComponent(s.file)}` },
      s.title, h('small', {}, t('nParas', s.paras.length))));
    if (s.file === file)
      for (const p of d.paras)
        side.append(h('a', { class: 'p-item', onclick: () => { const r = document.getElementById('row-' + p.id); if (r) r.scrollIntoView({ behavior: 'smooth', block: 'start' }); } },
          h('span', { class: 'dot ' + p.status }), `${p.n} ${p.title}`));
  }
  side.append(h('div', { class: 'legend' },
    h('div', {}, h('span', { class: 'dot match' }), t('lgMatch')),
    h('div', {}, h('span', { class: 'dot follow' }), t('lgFollow')),
    h('div', {}, h('span', { class: 'dot none' }), t('lgNone'))));

  // main
  const count = k => d.paras.filter(p => p.status === k).length;
  const main = h('div', { class: 'main' });
  const titleEl = h('h2', { html: inline(d.title || t('titleEmpty')) });
  if (d.title_line !== null) {
    const save = lineEditor(d.file, d.title_line, d.title_line + 1);
    editable(titleEl, { raw: () => d.title, single: true, file: d.file, save: v => save('# ' + v.replace(/\n/g, ' ').trim()) });
  }
  main.append(h('div', { class: 'bar' }, titleEl,
    h('span', { class: 'pill match' }, t('cMatch', count('match'))),
    h('span', { class: 'pill follow' }, t('cFollow', count('follow'))),
    h('span', { class: 'pill none' }, t('cNone', count('none'))),
    h('span', { class: 'grow' }),
    h('button', { class: 'btn small', onclick: () => { S.filter = !S.filter; render(true); } }, S.filter ? t('showAll') : t('onlyFollow')),
    h('button', { class: 'btn small', onclick: async () => {
      const r = await op({ op: 'add_para', file: d.file, version: S.known[d.file], after: d.paras.length ? d.paras[d.paras.length - 1].id : null, title: t('newPara') });
      await render(true);
      const row = document.getElementById('row-' + r.id);
      if (row) row.scrollIntoView({ block: 'center' });
    } }, t('addPara'))));
  if (d.notes) {
    // Shut unless opened before (one choice for every section, kept in the browser). The notes themselves
    // are only drawn while open, and only this button opens or shuts them.
    const shown = d.notes.text.split('\n').map(l => l.replace(/^\s*>\s?/, ''));
    const open = localStorage.getItem('ps-notes-open') === '1';
    main.append(h('button', { class: 'notes-hd', 'aria-expanded': String(open), onclick: async () => {
      localStorage.setItem('ps-notes-open', open ? '0' : '1');
      if (S.editing) return;                 // an edit is open: no redraw under it; the redraw that ends it reads the choice
      await render(true);
      const hd = $('#view .notes-hd');       // the page was redrawn: put the keyboard back on the new button
      if (hd) hd.focus();
    } }, open ? '▾ ' + t('notes') : '▸ ' + t('notesCount', t('notes'), shown.filter(l => l.trim()).length)));
    if (open) {
      const notes = h('div', { class: 'notes quote', html: inline(shown.join('\n')).replace(/\n/g, '<br>') });
      editable(notes, { raw: () => d.notes.text, file: d.file, save: lineEditor(d.file, d.notes.start, d.notes.end) });
      main.append(notes);
    }
  }
  main.append(h('div', { class: 'colhead' }, h('div', {}, t('zhFirst')), h('div', {}, t('enLatex')), h('div', {}, t('comments'))));

  for (const p of d.paras) {
    if (S.filter && p.status !== 'follow') continue;
    // Chinese
    const ptitle = h('span', { class: 'ptitle', html: inline(p.title || t('titleEmpty')) });
    editable(ptitle, { raw: () => p.title, single: true, file: d.file,
      save: v => op({ op: 'set_title', file: d.file, id: p.id, title: v, version: S.known[d.file] }) });
    const zh = h('div', { class: 'zh', html: inline(p.zh) });
    editable(zh, { raw: () => p.zh, file: d.file, empty: t('emptyBlock'),
      save: v => op({ op: 'set_zh', file: d.file, id: p.id, text: v, version: S.known[d.file] }) });
    const zhCell = h('div', { class: 'cell' },
      h('div', { class: 'hd' }, h('b', {}, t('paraN', p.n) + ' ·'), ptitle, h('span', { class: 'grow' }),
        h('span', { class: 'pill ' + p.status }, t(p.status))),
      zh, h('div', { class: 'files' }, `${d.file} ¶ ${p.id}`));
    // English
    const hasEn = p.en !== null && p.en.trim() !== '';
    const en = hasEn ? h('div', { class: 'en' + (p.status === 'follow' ? ' stale' : ''), html: texHtml(p.en) })
      : h('div', { class: 'emptyen' }, t('enEmpty'));
    editable(en, { raw: () => p.en || '', file: d.tex_file, mono: true,
      save: v => op({ op: 'set_en', file: d.file, id: p.id, text: v, version: S.known[d.tex_file] }) });
    const enCell = h('div', { class: 'cell' },
      h('div', { class: 'hd' }, h('b', {}, '¶ ' + p.id), h('span', { class: 'grow' }),
        p.en_lines ? h('span', { class: 'where2' }, t('lines', d.tex_file, p.en_lines[0], p.en_lines[1])) : null),
      p.status === 'follow' ? h('div', { class: 'stalebar' }, h('span', { class: 'grow' }, p.marked ? t('stale') : t('neverMarked')),
        h('button', { class: 'btn small', onclick: async () => { await op({ op: 'mark_match', file: d.file, id: p.id }); render(true); } }, t('markMatch'))) : null,
      en);
    // comments
    const reply = h('textarea', { class: 'reply', placeholder: t('addComment'), rows: 1 });
    reply.addEventListener('focus', () => { S.editing = { file: d.comments_file }; });
    reply.addEventListener('blur', () => { if (!reply.value.trim()) S.editing = null; });
    reply.addEventListener('input', () => autosize(reply));
    reply.addEventListener('keydown', async e => {
      if (e.key !== 'Enter' || e.shiftKey || e.isComposing) return;
      e.preventDefault();
      if (!reply.value.trim()) return;
      await op({ op: 'add_comment', file: d.file, id: p.id, who: '你', text: reply.value });   // stored as 你 in either language
      setSaved();
      S.editing = null;
      render(true);
    });
    const thread = h('div', { class: 'thread' },
      p.comments.map(c => h('div', { class: 'msg' + (c.who === '你' ? ' me' : /claude/i.test(c.who) ? ' cl' : '') },
        h('div', { class: 'who' }, c.who === '你' ? t('you') : c.who, h('span', {}, c.when)), c.text)),
      reply);
    main.append(h('div', { class: 'row', id: 'row-' + p.id }, zhCell, enCell, h('div', { class: 'cell' }, thread)));
  }
  return h('div', { style: 'display:flex;flex:1;min-width:0' }, side, main);
}

// ------------------------------------------------------------------ notice changes made outside the page
setInterval(async () => {
  if (!S.paper || document.hidden || !S.viewFiles.length) return;
  let v;
  const also = S.alsoFile ? `?also=${encodeURIComponent(S.alsoFile)}` : '';
  try { v = await api(`/api/p/${encodeURIComponent(S.paper.id)}/versions${also}`); } catch { return; }
  const changed = S.viewFiles.filter(f => (v[f] || 'missing') !== (S.known[f] || 'missing'));
  if (!changed.length) return;
  if (S.editing) {
    if (changed.includes(S.editing.file) && !S.editing.warned) { S.editing.warned = true; toast(t('extChangedEditing'), true); }
    return;
  }
  if (S.tex && S.route.view === 'latex') {                // reload the open file in place, keep the caret
    if (await S.tex.reload()) toast(t('reloaded'));
    return;
  }
  await render(true);
  toast(t('extChanged'));
}, 1500);

// ------------------------------------------------------------------ start
$('#lang').addEventListener('click', () => {
  lang = lang === 'en' ? 'zh' : 'en';
  localStorage.setItem('ps-lang', lang);
  if (!S.editing) render(true); else renderTop();
});
window.addEventListener('hashchange', async () => {
  if (S.tex && S.tex.dirty) await S.tex.flush();          // leaving the LaTeX editor: save first
  if (S.tex && S.tex.dirty) return;                        // could not save (conflict shown): stay
  if (S.tex) S.editing = null;
  if (!S.editing) render();
});
// start once every script (latex.js comes after this one) has run
document.addEventListener('DOMContentLoaded', () => render());
