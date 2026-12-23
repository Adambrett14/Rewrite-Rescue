import {diff} from './diff.mjs';

const $ = id => document.getElementById(id);
const draft = $('draft');
const styleForm = $('styleForm');
const example = 'It is important to note that our library plays a pivotal role in fostering a vibrant community. In an effort to expand access to our resources, we are extending our hours on Thursdays.\n\nStarting May 1, the library will stay open until 8 p.m. on Thursdays. The change will allow more people to utilize our services after work. As one reader put it, “I can finally bring my kids after dinner.”';
let provider = 'ollama', personalKey = '', job = null, version = 0;
let current = null, original = '', style = {};

const menus = {
  text_type: {auto:'Match the draft',general:'General prose',essay_article:'Essay or article',
    email_message:'Email or message',report_memo:'Report or memo',web_text:'Web page',
    script_dialogue:'Script or dialogue',fiction_narrative:'Fiction or narrative',
    social_post:'Social post',technical_explanatory:'Technical writing'},
  register: {auto:'Match the draft',plain:'Plain',conversational:'Conversational',
    formal:'Formal',technical:'Technical',essayistic:'Essayistic',narrative:'Narrative'},
  structure_mode: {light_restructure:'Lightly reshape',preserve_structure:'Keep the structure',
    free_restructure:'Reshape freely'},
  specificity_mode: {prompt_user:'Ask for specifics',source_only:'Use existing details',preserve_abstractions:'Keep vague lines'},
  artifact_cleanup: {safe:'Safe cleanup',off:'Leave as written',aggressive:'Thorough cleanup'},
  audit_mode: {strict:'Strict',standard:'Standard'},
};
const strengthHints = {
  light:'Keep your phrasing and make the smallest useful edits.',
  standard:'Tighten wordy lines and keep the rhythm of your draft.',
  heavy:'Rework sentences more freely while keeping the meaning.',
  surgical:'Change only the passages flagged by the scan.',
};
for (const [field,options] of Object.entries(menus)) {
  for (const [value,name] of Object.entries(options)) {
    styleForm.elements[field].add(new Option(name,value));
  }
}
const readStyle = () => Object.fromEntries(new FormData(styleForm));
style = readStyle();
const defaults = {...style};
function hint() { $('strengthHelp').textContent = strengthHints[styleForm.elements.revision_strength.value]; }
styleForm.onchange = hint;
for (const dialog of document.querySelectorAll('dialog')) {
  dialog.querySelector('.close').onclick = () => dialog.close();
  dialog.onclick = event => { if (event.target === dialog) dialog.close(); };
}
$('privacy').onclick = () => $('data').showModal();
$('help').onclick = () => $('guide').showModal();
$('tune').onclick = () => {
  for (const [field,value] of Object.entries(style)) styleForm.elements[field].value = value;
  $('voice').setCustomValidity('');
  hint();
  $('more').open = false;
  $('preferences').showModal();
};
$('resetStyle').onclick = () => { styleForm.reset(); $('voice').setCustomValidity(''); hint(); };
$('voice').oninput = () => $('voice').setCustomValidity('');
styleForm.onsubmit = event => {
  event.preventDefault();
  if (Array.from($('voice').value).length > 2000) {
    $('voice').setCustomValidity('Use a sample of up to 2,000 characters.');
    $('voice').reportValidity();
    return;
  }
  style = readStyle();
  style.style_sample = style.style_sample.trim();
  const custom = Object.entries(style).some(([k,v]) => defaults[k] !== v);
  $('tuneName').textContent = style.style_sample ? 'Voice added' : custom ? 'Custom style' : 'Editing style';
  $('preferences').close();
  update();
};

const choose = $('choose'), key = $('key');
function keyState() {
  const personal = choose.elements.model.value === 'openai';
  $('keyRow').hidden = key.disabled = !personal;
  key.required = personal;
  key.setCustomValidity('');
}
$('model').onclick = () => {
  choose.elements.model.value = provider;
  key.value = personalKey;
  keyState();
  $('provider').showModal();
};
choose.onchange = keyState;
key.oninput = keyState;
$('provider').onclose = () => {key.value = '';};
choose.onsubmit = event => {
  event.preventDefault();
  const next = choose.elements.model.value;
  const token = next === 'openai' ? key.value.trim() : '';
  if (next === 'openai' && !/^sk-[\w-]{12,500}$/.test(token)) {
    key.setCustomValidity('Enter a full OpenAI API key beginning with sk-.');
    key.reportValidity();
    return;
  }
  provider = next;
  personalKey = token;
  $('modelName').textContent = token ? 'My OpenAI key' : 'Gemma 4 31B';
  $('provider').close();
  update();
};

function notice(message='') {
  $('error').textContent = message;
  $('error').hidden = !message;
  if (message) $('error').scrollIntoView({block:'nearest'});
}
const plural = (n, noun) => n.toLocaleString('en-US') + ' ' + noun + (n === 1 ? '' : 's');
function update() {
  version++;
  notice();
  const text = draft.value.trim();
  const n = Array.from(text).length;
  // Match count_words in src/utils/text_segments.py, including dotted abbreviations.
  const words = text.match(/[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*/g);
  $('count').textContent = plural(words?.length ?? 0,'word');
  $('clear').hidden = !draft.value;
  $('length').hidden = n <= 4500;
  $('length').textContent = n > 30000 ? 'Choose up to 30,000 characters to scan or 10,000 to rewrite.' :
    n > 10000 ? 'This draft fits a scan. For a rewrite, choose up to 10,000 characters.' :
    'Long drafts can exceed the model’s reply limit. For best results, try 4,500 characters at a time.';
  $('sent').textContent = (style.style_sample ? 'Draft and sample go to ' : 'Rewrites use ') +
    (personalKey ? 'OpenAI.' : 'Ollama Cloud.');
}
function enter(text) {
  if (text && draft.value.trim() && draft.value !== text && !confirm('Replace your current draft?')) return;
  draft.value = text;
  update();
  draft.focus();
  draft.setSelectionRange(0,0);
  draft.scrollTop = 0;
}
draft.oninput = update;
$('example').onclick = () => enter(example);
$('clear').onclick = () => enter('');
$('upload').onclick = () => $('file').click();
$('file').onchange = e => { addFile([...e.target.files]); e.target.value = ''; };
async function addFile(files) {
  if (!files.length || job || $('editor').hidden) return;
  const file = files[0], start = version;
  if (files.length !== 1 || !/\.(md|txt)$/i.test(file.name)) return notice('Choose one .txt or .md file.');
  if (file.size > 128 * 1024) return notice('This file is too large. Paste a shorter section.');
  try {
    const text = new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
    if (!text.trim() || text.includes('\0')) throw Error();
    if (!job && !$('editor').hidden && start === version) enter(text);
  } catch { notice('Choose a UTF-8 text file or paste the draft.'); }
}
for (const name of ['dragover','drop']) document.addEventListener(name, e => {
  if (!e.dataTransfer.types.includes('Files')) return;
  e.preventDefault();
  const open = !!document.querySelector('dialog[open]');
  $('paper').classList.toggle('drop',name === 'dragover' && !open);
  if (!open && name === 'drop') addFile([...e.dataTransfer.files]);
});
document.ondragleave = e => { if (!e.relatedTarget) $('paper').classList.remove('drop'); };

function show(id) {
  for (const section of ['editor','working','result']) $(section).hidden = section !== id;
  $('model').disabled = id === 'working';
  window.scrollTo(0,0);
}
function node(type,text) {
  const el = document.createElement(type);
  el.textContent = text;
  return el;
}
function list(id,values) {
  const target = $(id);
  target.hidden = !values.length;
  target.querySelector('ul').replaceChildren(...values.map(text=>node('li',text)));
}
function view(name) {
  const box = $('reading');
  for (const button of document.querySelectorAll('[data-view]')) {
    button.setAttribute('aria-pressed',String(button.dataset.view === name));
  }
  $('legend').hidden = name !== 'diff';
  if (name === 'diff') {
    const fragment = document.createDocumentFragment();
    for (const part of diff(original,current.revised)) {
      if (part.kind === 'same') fragment.append(document.createTextNode(part.text));
      else fragment.append(node(part.kind === 'add' ? 'ins' : 'del',part.text));
    }
    box.replaceChildren(fragment);
  } else box.textContent = name === 'original' ? original : current.revised;
  box.scrollTop = 0;
}
for (const button of document.querySelectorAll('[data-view]')) button.onclick = () => view(button.dataset.view);
const actions = {delete:'Cut if redundant',simplify:'Simplify',specify:'Make more specific',
  restructure:'Restructure',preserve:'Keep',ask_for_specific:'Supply a real detail'};
function scanReport(data,title) {
  const section = node('section','');
  section.append(node('h3',title + ' · ' + plural(data.findings.length,'finding')));
  const metrics = [plural(data.word_count,'word'),plural(data.sentence_count,'sentence'),
    data.lexicon_hits_per_100_words + ' vocabulary matches per 100 words',
    data.overall_density + ' pattern density'];
  if (data.sentence_length_cv != null) metrics.push('Sentence length variation ' + data.sentence_length_cv.toFixed(2));
  section.append(node('small',metrics.join(' · ')));
  if (!data.findings.length) section.append(node('p','The scanner found no matching patterns in this passage.'));
  let shown = 0;
  const more = node('button','Show more findings');
  more.className = 'outline';
  function chunk() {
    more.remove();
    for (const f of data.findings.slice(shown,shown + 30)) {
      const line = node('div','');
      line.className = 'finding';
      line.append(node('b', f.name), node('small', [f.layer,f.severity+' priority',actions[f.action]].join(' · ')));
      const words = node('p','');
      words.append(node('q',f.span),' — ',f.explanation);
      line.append(words);
      section.append(line);
    }
    shown += 30;
    if (shown < data.findings.length) section.append(more);
  }
  more.onclick = chunk;
  chunk();
  return section;
}
function render(data,text) {
  current = data;
  original = text;
  const scan = !data.revised;
  $('title').textContent = scan ? 'Draft scan' : 'Your rewrite';
  $('summary').textContent = scan ? 'No model call · Original unchanged' :
    data.before.word_count + ' → ' + plural(data.after.word_count,'word') + ' · ' + data.model;
  for (const id of ['download','copy','sheet','audit']) $(id).hidden = scan;
  $('rewriteScan').hidden = !scan || Array.from(text).length > 10000;
  $('copied').textContent = '';
  $('reading').replaceChildren();
  if (!scan) view('revised');
  const warnings = (data.checks || []).filter(check=>check.status === 'warning');
  $('warning').hidden = !warnings.length;
  $('warnings').replaceChildren(...warnings.map(check=>node('li',check.label+' — '+check.note)));
  list('changes',data.changes || []);
  list('questions',data.questions || []);
  list('notes',data.notes || []);
  $('checks').replaceChildren(...(data.checks || []).map(check=>{
    const line = node('div','');
    line.className = 'check';
    line.append(node('b',check.label+(check.status==='warning'?' · Review':'')),node('p',check.note));
    return line;
  }));
  $('changes').open = $('audit').open = false;
  $('report').open = scan;
  $('reportTitle').textContent = scan ? 'Pattern scan' : 'Pattern scan · Before and after';
  $('reports').replaceChildren(scanReport(data.before,'Original'));
  if (!scan) $('reports').append(scanReport(data.after,'Rewrite'));
  show('result');
  $('title').focus({preventScroll:true});
}
function back(clear=false) {
  current = null;
  original = '';
  for (const id of ['reading','reports','warnings','checks']) $(id).replaceChildren();
  for (const id of ['changes','questions','notes']) list(id,[]);
  show('editor');
  if (clear) enter('');
  else draft.focus({preventScroll:true});
}
$('back').onclick = () => back();
$('new').onclick = () => back(true);
$('copy').onclick = async () => {
  const data = current;
  try {
    await navigator.clipboard.writeText(data.revised);
    if (current === data) $('copied').textContent = 'Rewrite copied.';
  } catch {
    if (current !== data) return;
    view('revised');
    const range = document.createRange();
    range.selectNodeContents($('reading'));
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    $('copied').textContent = 'Text selected. Use your device’s Copy command.';
  }
};
$('download').onclick = () => {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([current.revised],{type:'text/plain;charset=utf-8'}));
  a.download = 'rewrite-rescue.txt';
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),60000);
};
async function run(scan) {
  if (job) return;
  notice();
  const text = draft.value.trim();
  if (!text) {draft.focus();return notice('Paste your writing, add a file or try the example.');}
  if (Array.from(text).length > (scan ? 30000 : 10000)) {
    draft.focus();
    return notice($('length').textContent);
  }
  const headers = {'Content-Type':'application/json'};
  if (!scan) {
    headers['X-Rescue-Provider'] = provider;
    if (personalKey) headers.Authorization = 'Bearer ' + personalKey;
  }
  job = new AbortController();
  const signal = job.signal;
  $('progress').textContent = scan ? 'Scanning your draft…' : 'Editing your draft…';
  $('workingNote').textContent = scan ? 'Checking wording, structure, rhythm and formatting.' :
    'The editor uses your pattern scan, revises the draft and checks what changed.';
  show('working');
  $('progress').focus({preventScroll:true});
  let error = '';
  try {
    const res = await fetch('/api/rescue',{
      method:'POST',cache:'no-store',redirect:'error',headers,
      body:JSON.stringify(scan ? {text,mode:'scan'} : {text,...style}),
      signal:AbortSignal.any([signal,AbortSignal.timeout(108000)]),
    });
    const data = await res.json();
    signal.throwIfAborted();
    if (res.ok && data.before && (scan || data.revised)) render(data,text);
    else error = data.error || 'The editor could not finish. Try a shorter section.';
  } catch {
    error = signal.aborted ? 'Stopped. Your draft is still here.' : 'The connection was interrupted. Your draft is still here.';
  } finally {
    job = null;
    if (error) { show('editor');notice(error); }
  }
}
$('compose').onsubmit = event => {event.preventDefault();run(false);};
$('scan').onclick = () => run(true);
$('rewriteScan').onclick = () => {back();run(false);};
$('cancel').onclick = () => job?.abort();
update();
