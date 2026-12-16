'use strict';
/* The LaTeX page: the paper's files on the left, an editor in the middle, the compiled PDF on the right.
   Loaded after app.js and uses its helpers (h, t, api, op, toast, setSaved, S, texHtml, esc).
   The editor is a textarea over a coloured copy of the same text (same font and wrapping), so typing,
   selection, undo and the browser's Ctrl+F all stay the browser's own. */

Object.assign(T.zh, {
  files: '文件', mainFile: '编译哪个', compileNow: '编译', compiling: '在编译…',
  noTex: '这台电脑没装 TeX，编译不了（工作机上可以）', noTexShort: '这台电脑没装 TeX',
  notCompiled: '还没编译过。点“编译”。', compiledOk: '编译完成', compiledErr: '编译出错',
  pagesN: '{0} 页', errorsN: '{0} 个错误', warningsN: '{0} 个警告', secondsN: '{0} 秒',
  showLog: '看细节', hideLog: '收起', unsaved: '还没存', zhNote: '中文，不传 Overleaf',
  openPdfTab: '新标签页打开', backToPdf: '回到 PDF', cantEdit: '这个文件不能在这里改', pickFile: '左边点一个文件',
  conflictTex: '没存上：这个文件在外面改过（别处的改动、Overleaf 拉下来的、或者 Claude）。你改的在下面，先复制出来，再载入新的。',
  reloaded: '文件在外面改过，已经载入新的', fit: '适合宽度', mainTag: '主文件', notSaved: '没存上',
});
Object.assign(T.en, {
  files: 'Files', mainFile: 'Compile', compileNow: 'Compile', compiling: 'Compiling…',
  noTex: 'No TeX on this computer, so it cannot compile here', noTexShort: 'No TeX on this computer',
  notCompiled: 'Not compiled yet. Press Compile.', compiledOk: 'Compiled', compiledErr: 'Compile errors',
  pagesN: '{0} pages', errorsN: '{0} errors', warningsN: '{0} warnings', secondsN: '{0} s',
  showLog: 'Details', hideLog: 'Hide', unsaved: 'Not saved', zhNote: 'Chinese, not sent to Overleaf',
  openPdfTab: 'Open in a new tab', backToPdf: 'Back to the PDF', cantEdit: 'This file cannot be edited here', pickFile: 'Pick a file on the left',
  conflictTex: 'Not saved: the file was changed outside (elsewhere, pulled from Overleaf, or by Claude). Your text is below; copy it, then load the new version.',
  reloaded: 'The file was changed outside; the new version is loaded', fit: 'Fit width', mainTag: 'MAIN', notSaved: 'Not saved',
});

// ------------------------------------------------------------------ the editor
function hlLine(line, mode) {
  if (mode === 'tex') return texHtml(line);
  if (mode === 'md') return /^#{1,6}\s/.test(line) ? `<b>${esc(line)}</b>` : inline(line);
  return esc(line);
}

function makeEditor({ text, mode, onInput, onSave, onCompile }) {
  const hl = h('div', { class: 'ed-hl', 'aria-hidden': 'true' });
  const ta = h('textarea', { class: 'ed-ta', spellcheck: 'false', autocomplete: 'off', autocapitalize: 'off' });
  const wrap = h('div', { class: 'ed-wrap' }, hl, ta);
  const scroller = h('div', { class: 'ed-scroll' }, wrap);
  ta.value = text;
  // The textarea is stretched over the coloured copy by CSS (top:0; bottom:0), so its height follows
  // the copy's without any measuring; repainting only redraws the copy.
  let pending = false;
  const paint = () => {
    pending = false;
    const lines = ta.value.split('\n');
    hl.innerHTML = lines.map((l, i) => `<div class="ln"><span class="no">${i + 1}</span><span class="tx">${hlLine(l, mode) || ' '}</span></div>`).join('');
  };
  const repaint = () => { if (!pending) { pending = true; setTimeout(paint, 0); } };
  ta.addEventListener('input', () => { repaint(); onInput(); });
  ta.addEventListener('keydown', e => {
    const mod = e.ctrlKey || e.metaKey;
    if (mod && (e.key === 's' || e.key === 'S')) { e.preventDefault(); onSave(); }
    else if (mod && e.key === 'Enter') { e.preventDefault(); onCompile(); }
    else if (e.key === 'Tab' && !e.shiftKey && !mod && !e.isComposing) {
      e.preventDefault();
      document.execCommand('insertText', false, '  ');      // keeps the browser's undo working
    }
  });
  paint();
  return {
    el: scroller,
    get text() { return ta.value; },
    setText(v) {                                           // keep the caret and the scroll where they were
      const pos = ta.selectionStart, top = scroller.scrollTop;
      ta.value = v;
      paint();
      ta.setSelectionRange(Math.min(pos, v.length), Math.min(pos, v.length));
      scroller.scrollTop = top;
    },
    gotoLine(n) {
      const lines = ta.value.split('\n');
      const k = Math.max(1, Math.min(n, lines.length));
      let off = 0;
      for (let i = 0; i < k - 1; i++) off += lines[i].length + 1;
      ta.focus();
      ta.setSelectionRange(off, off + lines[k - 1].length);
      const row = hl.children[k - 1];
      if (row) scroller.scrollTop = Math.max(0, row.offsetTop - scroller.clientHeight / 3);
    },
    focus() { ta.focus(); },
  };
}

// ------------------------------------------------------------------ the PDF
let pdfjsLib = null;
async function pdfLib() {
  if (!pdfjsLib) {
    pdfjsLib = await import('./vendor/pdfjs/pdf.mjs');
    pdfjsLib.GlobalWorkerOptions.workerSrc = new URL('vendor/pdfjs/pdf.worker.mjs', location.href).href;
  }
  return pdfjsLib;
}

function makePdfView() {
  const pages = h('div', { class: 'pdf-pages' });
  const scroller = h('div', { class: 'pdf-scroll' }, pages);
  const info = h('span', { class: 'pdf-info' });
  let url = null, zoom = 1, doc = null, rendering = 0;
  const z = d => { zoom = d === 0 ? 1 : Math.max(0.4, Math.min(3, zoom * d)); if (doc) draw(); };
  const bar = h('div', { class: 'pdf-bar' }, info, h('span', { class: 'grow' }),
    h('button', { class: 'btn small', onclick: () => z(1 / 1.15) }, '−'),
    h('button', { class: 'btn small', onclick: () => z(0) }, t('fit')),
    h('button', { class: 'btn small', onclick: () => z(1.15) }, '+'),
    h('a', { class: 'btn small', target: '_blank', rel: 'noopener', onclick: e => { if (!url) e.preventDefault(); else e.currentTarget.href = url; } }, '↗ ' + t('openPdfTab')));
  const el = h('div', { class: 'pdfpane' }, bar, scroller);

  /* Lay every page out at its size first (cheap), draw the pages that will be on screen, swap them in
     (so the old pages stay up until then: no white flash), then draw the rest behind. */
  async function draw() {
    const my = ++rendering;
    const ratio = scroller.scrollHeight > scroller.clientHeight ? scroller.scrollTop / (scroller.scrollHeight - scroller.clientHeight) : 0;
    const fresh = h('div', { class: 'pdf-pages' });
    const width = Math.max(200, scroller.clientWidth - 28) * zoom;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const items = [];
    let y = 0;
    for (let n = 1; n <= doc.numPages; n++) {
      const page = await doc.getPage(n);
      if (my !== rendering) return;
      const vp1 = page.getViewport({ scale: 1 });
      const vp = page.getViewport({ scale: width / vp1.width });
      const canvas = h('canvas', { class: 'pdf-page' });
      canvas.width = Math.floor(vp.width * dpr);
      canvas.height = Math.floor(vp.height * dpr);
      canvas.style.width = Math.floor(vp.width) + 'px';
      canvas.style.height = Math.floor(vp.height) + 'px';
      fresh.append(canvas);
      items.push({ page, vp, canvas, top: y });
      y += Math.floor(vp.height) + 12;
    }
    const view = scroller.clientHeight;
    const target = ratio * Math.max(0, y + 28 - view);
    const onScreen = items.filter(it => it.top + it.vp.height >= target - 40 && it.top <= target + view + 40);
    const paint = it => it.page.render({ canvasContext: it.canvas.getContext('2d'), viewport: it.vp,
      transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : null }).promise;
    for (const it of onScreen) { await paint(it); if (my !== rendering) return; }
    scroller.replaceChildren(fresh);
    if (scroller.scrollHeight > scroller.clientHeight) scroller.scrollTop = ratio * (scroller.scrollHeight - scroller.clientHeight);
    info.textContent = t('pagesN', doc.numPages);
    for (const it of items) {
      if (onScreen.includes(it)) continue;
      await paint(it);
      if (my !== rendering) return;
    }
  }

  return {
    el,
    async load(u) {
      url = u;
      try {
        const lib = await pdfLib();
        const d = await lib.getDocument({ url: u + (u.includes('?') ? '&' : '?') + 't=' + Date.now() }).promise;
        if (doc) doc.destroy();
        doc = d;
        await draw();
      } catch (err) { scroller.replaceChildren(h('div', { class: 'pdf-msg err' }, t('error', err.message))); }
    },
    message(text) { url = null; doc = null; info.textContent = ''; scroller.replaceChildren(h('div', { class: 'pdf-msg' }, text)); },
    image(src, back) {
      scroller.replaceChildren(h('div', { class: 'pdf-msg' }, h('button', { class: 'btn small', onclick: back }, t('backToPdf'))), h('img', { class: 'pdf-img', src }));
    },
    redraw() {                                             // after a resize: wait until it settles
      clearTimeout(this._t);
      this._t = setTimeout(() => { if (doc) draw(); }, 250);
    },
    get top() { return scroller.scrollTop; },
    set top(v) { scroller.scrollTop = v; },
  };
}

// ------------------------------------------------------------------ the page
async function viewLatex(fileArg) {
  const pid = encodeURIComponent(S.paper.id);
  const tree = await api(`/api/p/${pid}/tree`);
  const files = tree.files;
  const mains = files.filter(f => f.main).map(f => f.path);
  let main = localStorage.getItem('ps-main-' + S.paper.id);
  if (!mains.includes(main)) main = mains.includes('main.tex') ? 'main.tex' : mains[0] || null;
  let file = fileArg || localStorage.getItem('ps-file-' + S.paper.id) || main;
  if (!files.some(f => f.path === file && f.kind === 'text')) file = main;
  if (file) localStorage.setItem('ps-file-' + S.paper.id, file);

  const X = S.tex = { file, main, dirty: false, version: null, editor: null, compiling: false, result: null };
  // the PDF view and the last compile result outlive switching files, so the PDF keeps its place
  const pdfKey = S.paper.id;
  const reusePdf = S.pdfView && S.pdfView.key === pdfKey;
  const pdf = reusePdf ? S.pdfView : makePdfView();
  const keepTop = reusePdf ? pdf.top : 0;           // read while the old page is still showing
  pdf.key = pdfKey;
  S.pdfView = pdf;
  S.lastCompile = S.lastCompile || {};
  const status = h('span', { class: 'ed-status' });
  const setStatus = (cls, text) => { status.className = 'ed-status ' + cls; status.textContent = text; };
  const logBox = h('div', { class: 'logbox' });
  const compileBtn = h('button', { class: 'btn primary small', disabled: !tree.tex || !main, title: tree.tex ? '' : t('noTex') }, t('compileNow'));
  const mainSel = h('select', { class: 'mainsel' }, mains.map(m => h('option', { value: m, selected: m === main }, m)));
  mainSel.onchange = () => { X.main = mainSel.value; localStorage.setItem('ps-main-' + S.paper.id, X.main); delete S.lastCompile[S.paper.id]; logBox.replaceChildren(); showLastPdf(); };

  // tree, folders first, one level of nesting shown as indentation
  const treeEl = h('div', { class: 'tree' }, h('h3', {}, t('files')));
  const byDir = {};
  for (const f of files) {
    const dir = f.path.includes('/') ? f.path.slice(0, f.path.lastIndexOf('/')) : '';
    (byDir[dir] = byDir[dir] || []).push(f);
  }
  const dirs = Object.keys(byDir).sort((a, b) => (a === '') - (b === '') || a.localeCompare(b));
  const openDirs = JSON.parse(localStorage.getItem('ps-dirs-' + S.paper.id) || '{}');
  for (const dir of dirs.filter(d => d !== '').concat([''])) {
    let box = treeEl;
    if (dir) {
      const isOpen = openDirs[dir] ?? (dir === (file || '').slice(0, (file || '').lastIndexOf('/')));
      const kids = h('div', { class: 'tree-kids' + (isOpen ? '' : ' shut') });
      treeEl.append(h('div', { class: 'f dir', onclick: () => {
        kids.classList.toggle('shut');
        openDirs[dir] = !kids.classList.contains('shut');
        localStorage.setItem('ps-dirs-' + S.paper.id, JSON.stringify(openDirs));
      } }, h('span', { class: 'ic' }, '▸'), dir, dir === S.paper.zh_dir ? h('span', { class: 'note' }, t('zhNote')) : null), kids);
      box = kids;
    }
    for (const f of byDir[dir]) {
      const name = f.path.slice(dir ? dir.length + 1 : 0);
      box.append(h('div', { class: 'f' + (f.path === file ? ' on' : '') + (f.kind === 'other' ? ' dim' : ''), title: f.path, onclick: () => {
        if (f.kind === 'text') location.hash = `#/p/${pid}/latex/${encodeURIComponent(f.path)}`;
        else if (f.kind === 'image' || f.kind === 'pdf') {
          const src = `/api/p/${pid}/raw?path=${encodeURIComponent(f.path)}`;
          if (f.kind === 'image') pdf.image(src, showLastPdf); else pdf.load(src);
        }
      } }, h('span', { class: 'ic' }, f.main ? '◆' : '·'), name, f.main ? h('span', { class: 'main-tag' }, t('mainTag')) : null));
    }
  }

  // the editor
  const edBox = h('div', { class: 'ed-box' });
  const conflictBox = h('div');
  let saveTimer = null, saving = Promise.resolve();
  const save = () => {
    clearTimeout(saveTimer);
    saving = saving.then(async () => {
      if (!X.dirty || !X.editor) return;
      const text = X.editor.text;
      setStatus('busy', t('saving'));
      try {
        const r = await op({ op: 'write_file', file: X.file, version: X.version, text });
        X.version = r.versions[X.file];
        if (X.editor.text === text) { X.dirty = false; S.editing = null; }
        setStatus('ok', t('saved', hhmm()));
        setSaved();
      } catch (err) {
        setStatus('bad', err.status === 409 ? t('notSaved') : t('error', err.message));
        if (err.status === 409) conflictBox.replaceChildren(h('div', { class: 'conflict' }, t('conflictTex'), h('pre', { text }),
          h('button', { class: 'btn small', onclick: () => { X.dirty = false; S.editing = null; conflictBox.replaceChildren(); loadFile(); } }, t('loadNew'))));
        throw err;
      }
    }).catch(() => {});
    return saving;
  };
  async function loadFile(quiet) {
    if (!X.file) { edBox.replaceChildren(h('div', { class: 'pdf-msg' }, t('pickFile'))); return; }
    const d = await api(`/api/p/${pid}/file?path=${encodeURIComponent(X.file)}`);
    X.version = d.version;
    S.known[X.file] = d.version;
    if (X.editor && quiet) { X.editor.setText(d.text); return; }
    const mode = X.file.endsWith('.md') ? 'md' : /\.(tex|sty|cls|bib|bst)$/.test(X.file) ? 'tex' : 'plain';
    X.editor = makeEditor({
      text: d.text, mode,
      onInput: () => { X.dirty = true; S.editing = { file: X.file }; setStatus('dirty', t('unsaved')); clearTimeout(saveTimer); saveTimer = setTimeout(save, 1000); },
      onSave: save,
      onCompile: () => compile(),
    });
    edBox.replaceChildren(X.editor.el);
  }
  X.reload = async () => {                                  // called when the file changed outside
    if (X.dirty) return false;
    await loadFile(true);
    return true;
  };

  // compiling
  async function showLastPdf() {
    if (!X.main) return pdf.message(t('pickFile'));
    const info = await api(`/api/p/${pid}/pdfinfo?main=${encodeURIComponent(X.main)}`);
    if (info.pdf) pdf.load(`/api/p/${pid}/pdf?main=${encodeURIComponent(X.main)}`);
    else pdf.message(info.tex ? t('notCompiled') : t('noTex'));
  }
  function showResult(r) {
    const parts = [h('span', { class: 'pill ' + (r.ok ? 'match' : 'follow') }, r.ok ? t('compiledOk') : t('compiledErr'))];
    if (r.pages) parts.push(t('pagesN', r.pages));
    parts.push(t('errorsN', r.errors.length), t('warningsN', r.warnings.length), t('secondsN', r.seconds));
    const details = h('div', { class: 'logdetails' + (r.errors.length ? '' : ' shut') },
      r.errors.map(e => h('div', { class: 'logline err', onclick: () => jump(e.file, e.line) }, (e.file ? `${e.file}:${e.line}  ` : '') + e.message)),
      r.warnings.slice(0, 30).map(w => h('div', { class: 'logline' + (w.line ? ' link' : ''), onclick: () => w.line && jump(X.main, w.line) }, (w.line ? `l.${w.line}  ` : '') + w.message)),
      r.log_tail ? h('pre', { class: 'logtail' }, r.log_tail) : null);
    const toggle = h('a', { href: '#', onclick: e => { e.preventDefault(); details.classList.toggle('shut'); toggle.textContent = details.classList.contains('shut') ? t('showLog') : t('hideLog'); } },
      details.classList.contains('shut') ? t('showLog') : t('hideLog'));
    logBox.replaceChildren(h('div', { class: 'logbar' }, ...parts.map((p, i) => i ? [' · ', p] : p), h('span', { class: 'grow' }), toggle), details);
  }
  function jump(f, line) {
    if (!f) return;
    if (f !== X.file) { S.pendingJump = line; location.hash = `#/p/${pid}/latex/${encodeURIComponent(f)}`; }
    else if (X.editor) X.editor.gotoLine(line);
  }
  async function compile() {
    if (X.compiling || !X.main || !tree.tex) return;
    X.compiling = true;
    compileBtn.disabled = true;
    compileBtn.textContent = t('compiling');
    try {
      await save();
      const r = await api(`/api/p/${pid}/compile`, { main: X.main });
      X.result = r;
      S.lastCompile[S.paper.id] = r;
      showResult(r);
      if (r.pdf) await pdf.load(`/api/p/${pid}/pdf?main=${encodeURIComponent(X.main)}`);
    } catch (err) { toast(t('error', err.message), true); }
    finally { X.compiling = false; compileBtn.disabled = false; compileBtn.textContent = t('compileNow'); }
  }
  X.compile = compile;
  X.flush = save;
  compileBtn.onclick = compile;

  await loadFile();
  if (S.pendingJump && X.editor) { const n = S.pendingJump; S.pendingJump = null; setTimeout(() => X.editor.gotoLine(n), 0); }
  S.viewFiles = X.file ? [X.file] : [];
  S.alsoFile = X.file;
  if (!reusePdf) setTimeout(showLastPdf, 0);
  if (S.lastCompile[S.paper.id]) showResult(S.lastCompile[S.paper.id]);
  if (S.compileOnOpen) { S.compileOnOpen = false; setTimeout(compile, 0); }

  const edTop = h('div', { class: 'ed-top' }, h('b', { class: 'ed-name' }, X.file || ''), status, h('span', { class: 'grow' }),
    mains.length ? [h('span', { class: 'lbl' }, t('mainFile')), mainSel] : null, compileBtn);
  const code = h('div', { class: 'code' }, edTop, conflictBox, edBox, logBox);
  if (!reusePdf) new ResizeObserver(() => pdf.redraw()).observe(pdf.el);
  else setTimeout(() => { pdf.top = keepTop; }, 0);
  return h('div', { class: 'texpage' }, treeEl, code, pdf.el);
}
