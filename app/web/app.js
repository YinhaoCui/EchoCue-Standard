/* Local presentation only. Text from models and transcripts is never interpreted as HTML. */
const $ = (id) => document.getElementById(id);
const token = location.hash.slice(1);
history.replaceState(null, '', '/');
let current = null,
  language = 'en',
  inFlight = false;
const pending = new Map();
// A page message stays up for a few seconds before the next poll's status replaces it.
let noticeUntil = 0;
function notice(text) {
  $('status').textContent = text;
  noticeUntil = Date.now() + 4000;
}
const translations = {
  'Caption translation model': '字幕翻译模型',
  'Translation provider': '翻译平台',
  'Translation model': '翻译模型',
  'Translation model ID': '翻译模型 ID',
  'Refresh translation models': '刷新翻译模型',
  'Auto · prefer fast models': '自动 · 优先快速模型',
  'Same provider as answers': '与回答使用相同平台',
  'Independent of answers. Uses the lowest supported thinking level. API keys are shared with the selected provider settings.':
    '字幕翻译可以单独选一个更快的模型，密钥与该平台共用。',
  Transparency: '透明度',
  'Close button': '关闭按钮',
  'Close EchoCue?': '关闭 EchoCue？',
  'Keep it running in the tray, or quit completely.': '可以最小化到托盘继续运行，也可以彻底退出。',
  'Remember my choice': '记住我的选择',
  Quit: '彻底退出',
  'Minimize to tray': '最小化到托盘',
  Analysis: '分析结果',
  Screenshots: '截图',
  On: '已开启',
  Off: '已关闭',
  Background: '背景效果',
  'Microphone device': '麦克风设备',
  'Check APIs': '检测 API',
  'Edit transcript': '编辑转录',
  Vocabulary: '术语词典',
  'Export session': '导出会话',
  'Transcript finalization': '断句速度',
  'Incremental context': '增量上下文',
  'Request timeout': '请求超时',
  'Output tokens': '输出 Token',
  'Cancel answers': '停止',
  'Ask with text': '文字提问',
  'Translate now': '立刻翻译',
  'Your question': '输入问题',
  'Send question': '发送问题',
  Cancel: '取消',
  Settings: '设置',
  Listen: '监听',
  Ready: '待机',
  Listening: '监听中',
  Models: '模型',
  Audio: '音频',
  Context: '上下文',
  Preferences: '偏好',
  Shortcuts: '快捷键',
  'Model speed test': '模型测速',
  'Set up your session': '准备你的会话',
  'AI model': '回答模型',
  Provider: '平台',
  Model: '模型',
  'Refresh models': '刷新模型',
  'Model ID': '模型 ID',
  'Usage & quota': '用量与额度',
  'API key': 'API 密钥',
  'Reasoning effort': '思考强度',
  Thinking: '要求思考',
  'Answer style': '回答方式',
  'Audio & transcription': '音频与转录',
  'Audio source': '声音来源',
  'Playback device': '播放设备',
  'Transcription engine': '转录引擎',
  'Transcript language': '转录语言',
  'Answer language': '回答语言',
  'Question mode': '提问模式',
  'Long questions wait for you to select Answer.': '长问题会等待你点击回答。',
  'Session context': '会话上下文',
  'Analyze first': '先分析资料',
  'Give your answers the right background.': '添加回答需要的背景资料。',
  'Add file': '添加文件',
  'Capture window': '截取窗口',
  'Lock size': '固定大小',
  'Custom model ID…': '自定义模型 ID…',
  'Context transparency': '上下文透明度',
  'Capture screen': '截取屏幕',
  'View screenshots': '查看截图',
  'Personal notes & goals': '个人资料与目标',
  'Reference text': '参考文本',
  'Save context encrypted': '加密保存上下文',
  'Session preferences': '会话偏好',
  'Prepare context': '提前准备上下文',
  'Prediction policy': '预生成策略',
  'Keep conversation history': '保留全部对话',
  'Additional instructions': '补充要求',
  'Observed usage': '本工具记录的用量',
  'Changes are saved on this computer.': '设置保存在本机。',
  'Prepare session': '准备会话',
  'Start transcription': '开始转录',
  'Resume transcription': '继续转录',
  Pause: '暂停',
  Answer: '回答',
  Capture: '截图',
  Pin: '置顶',
  More: '更多',
  'Session history': '历史会话',
  'Live transcript': '实时转录',
  Copy: '复制',
  'AI answer': '回答',
  'Answer again': '再次回答',
  'Edit notes': '编辑资料',
  'Connection lost. Reconnecting…': '连接中断，正在重连…',
  'Connecting to the local application…': '正在连接本机程序…',
  Copied: '已复制',
  Saved: '已保存',
  'Working…': '处理中…',
  'Smaller text': '缩小文字',
  'Bold text': '文字加粗',
  'Text outline': '文字描边',
  'Text color': '文字颜色',
  'Panel color': '面板颜色',
  'Larger text': '放大文字',
  'Drag to resize · double-click to reset': '拖动调整大小 · 双击恢复默认',
  Layout: '布局',
  Presets: '预设',
  Save: '保存',
  'Text and panels': '文字与面板',
  'Reset layout': '恢复默认布局',
  Window: '窗口',
  Session: '会话',
  'Preset name': '预设名称',
  'Drag to resize': '拖动调整大小',
  Close: '关闭',
  Minimize: '最小化',
  Maximize: '最大化',
  'Drag window': '拖动窗口',
  Workspace: '工作区',
  'Workspace navigation': '工作区导航',
  'Close context': '关闭上下文',
  'Resize toolbar': '调整工具栏高度',
  'Resize width': '调整宽度',
  'Answer tasks': '回答任务',
  Prompt: '提示词',
  Default: '默认',
  Compact: '紧凑',
  'Large text': '大字',
  'Delete preset': '删除预设',
  'Interface language': '界面语言',
  'Default model': '默认模型',
  English: '英语',
  Chinese: '中文',
  Coding: '编程',
  'Shortcuts ready': '快捷键已就绪',
  'LM Studio URL': 'LM Studio 地址',
  'Generation options': '生成与上下文选项',
  'Window appearance': '窗口外观',
  'Resize transcript and answer': '调整转录与回答区域',
  'Global shortcuts': '全局快捷键',
  'Save and apply': '保存并应用',
  'Restore defaults': '恢复默认',
  'Create an answer': '生成回答',
  'Always on top': '窗口置顶',
  'Start / pause transcription': '开始／暂停转录',
  'During a meeting': '会议中',
  'Not set': '未设置',
  'Click a field and press the keys. Backspace clears it; an empty field is not used.':
    '点一下输入框，直接按下按键。按退格键清空；留空的功能不使用快捷键。',
};
Object.assign(translations, {
  'Your workspace, ready when you are': '配置好，即可开始',
  'Choose how your answers take shape.': '选择回答模型和思考方式。',
  'Separate listening from answering.': '转录与回答独立设置。',
  'Transcript finalization': '转录定稿速度',
  'Cancel answers': '取消回答',
  'Resize transcript and answer': '调整转录与回答的高度',
  Meeting: '会议',
  Panels: '面板',
  Language: '语言',
});
const optionNames = {
  'DeepL (built-in)': ['DeepL (built-in)', 'DeepL（内置免 Key）'],
  'Google Translate (built-in)': ['Google Translate (built-in)', '谷歌翻译（内置免 Key）'],
  'Microsoft Translator (built-in)': ['Microsoft Translator (built-in)', '微软翻译（内置免 Key）'],
  电脑: ['System audio', '电脑'],
  麦克风: ['Microphone', '麦克风'],
  '电脑 + 麦克风': ['System + microphone', '电脑 + 麦克风'],
  长问题: ['Long question', '长问题'],
  快速问答: ['Quick Q&A', '快速问答'],
  开启: ['On', '开启'],
  关闭: ['Off', '关闭'],
  自动: ['Auto', '自动'],
  中英双语: ['Chinese + English', '中英双语'],
  原文: ['Original', '原文'],
  快速: ['Quick', '快速'],
  推理: ['Reasoning', '推理'],
  'Antigravity（本机登录）': ['Antigravity', 'Antigravity'],
  'Claude Code（本机登录）': ['Claude Code', 'Claude Code'],
  'Kiro（本机登录）': ['Kiro', 'Kiro'],
  '通义千问（北京）': ['Qwen (Beijing)', '通义千问（北京）'],
};
Object.assign(optionNames, {
  '英文 · Zipformer': ['English · Zipformer', '英文 · Zipformer'],
  '中文 · Zipformer': ['Chinese · Zipformer', '中文 · Zipformer'],
  '中英混合 · Paraformer': ['Bilingual · Paraformer', '中英混合 · Paraformer'],
  '快速 · 0.35 秒': ['Fast · 0.35 s', '快速 · 0.35 秒'],
  '均衡 · 0.65 秒': ['Balanced · 0.65 s', '均衡 · 0.65 秒'],
  '稳妥 · 1.0 秒': ['Stable · 1.0 s', '稳妥 · 1.0 秒'],
  服务默认: ['Service default', '服务默认'],
  // Stored option codes (see app/option_values.py).
  on: ['On', '开启'],
  off: ['Off', '关闭'],
  questions: ['Questions only', '仅疑问句'],
  segments: ['Every segment', '每段定稿'],
  unlimited: ['Unlimited', '不限时'],
  service_default: ['Service default', '服务默认'],
});
const t = (text) => (language === 'zh' ? translations[text] || text : text);
const label = (text) =>
  optionNames[text]?.[language === 'zh' ? 1 : 0] || (language === 'en' ? text.replace('预算 ', 'Budget ') : text);
function setLanguage(value) {
  language = value;
  document.documentElement.lang = value;
  document.querySelectorAll('[data-i]').forEach((el) => (el.textContent = t(el.dataset.i)));
  // Toolbar buttons may collapse to icons; keep their names as tooltips.
  // A button that has since moved out of the toolbar keeps its tooltip, so that one follows the language too.
  document
    .querySelectorAll('.listen-toolbar [data-i], [data-i][data-tip]')
    .forEach((el) => (el.title = el.textContent));
  document
    .querySelectorAll('[data-title]')
    .forEach(
      (el) =>
        (el.title =
          language === 'zh' ? t(el.dataset.title) + ' · 双击恢复默认' : el.dataset.title + ' · double-click to reset'),
    );
  $('preset-name').placeholder = t('Preset name');
  presetSignature = '';
  document.querySelectorAll('[data-placeholder-i]').forEach((el) => (el.placeholder = t(el.dataset.placeholderI)));
  $('model').placeholder = t('Default model');
  $('context-resize').title = t('Drag to resize');
  // Names read by screen readers follow the language too. data-aria keeps the English
  // original; a name other code has replaced since then is read afresh.
  document.querySelectorAll('[aria-label]').forEach((el) => {
    const now = el.getAttribute('aria-label');
    let source = el.dataset.aria;
    if (!source || (now !== source && now !== translations[source])) source = now;
    if (translations[source]) {
      el.dataset.aria = source;
      el.setAttribute('aria-label', t(source));
    } else delete el.dataset.aria;
  });
  document.querySelectorAll('[data-font]').forEach((el) => {
    el.title = t(el.dataset.step < 0 ? 'Smaller text' : 'Larger text');
    el.setAttribute('aria-label', el.title);
  });
  document
    .querySelectorAll('.splitter,.side-grip')
    .forEach((el) => (el.title = t('Drag to resize · double-click to reset')));
}
// `scope` names what the list belongs to; a new one replaces even the value of a select in use.
function choose(id, values, value, scope = '') {
  const el = $(id);
  if (pending.has(id)) return;
  // A select in use keeps its value, but still takes a new list: a catalog often arrives while it is open.
  const expanded = el.getAttribute('aria-expanded') === 'true';
  const same = (el.dataset.scope || '') === scope;
  el.dataset.scope = scope;
  const held = same && (document.activeElement === el || expanded) ? el.value : null;
  const signature = JSON.stringify([values, language]);
  if (el.dataset.options !== signature) {
    el.replaceChildren(
      ...values.map((item) => {
        const option = document.createElement('option');
        option.value = typeof item === 'object' ? item.value : item;
        option.textContent = typeof item === 'object' ? item.text : label(item);
        return option;
      }),
    );
    el.dataset.options = signature;
    el.value = held ?? value;
    if (el.selectedIndex < 0) el.value = value;
    if (expanded) window.refreshSelectList?.(el);
  }
  if (held === null) el.value = value;
}
function input(id, value) {
  const el = $(id);
  if (document.activeElement !== el && !pending.has(id) && !window.contextEditor?.isDirty(id)) el.value = value ?? '';
}
function view(name) {
  // A hidden panel cannot scroll, so text that arrives while Settings is open would leave
  // the reader behind for good. Remember who was following and catch up on return.
  const panes = ['transcript', 'output'].map($);
  if (!$('listen').hidden) panes.forEach((el) => (el._follow = el.scrollHeight - el.scrollTop - el.clientHeight < 60));
  document.body.dataset.view = name;
  $(name === 'listen' ? 'listen-status' : 'settings-status').appendChild(document.querySelector('.statusbar'));
  $('settings').hidden = name !== 'settings';
  $('listen').hidden = name !== 'listen';
  if (name === 'listen')
    panes.forEach((el) => {
      if (el._follow !== false) el.scrollTop = el.scrollHeight;
    });
  document.querySelectorAll('[data-view]').forEach((el) => el.classList.toggle('active', el.dataset.view === name));
  window.listenTools?.syncView();
  if (name === 'settings') loadCatalog();
}
function textStream(id, value) {
  // Both panels show Markdown; renderMarkdown redraws only the blocks that changed.
  const el = $(id);
  if (el._mdSource === value) return;
  const follow = el.scrollHeight - el.scrollTop - el.clientHeight < 60;
  renderMarkdown(el, value || '');
  if (follow) el.scrollTop = el.scrollHeight;
}
function attachments(id, images) {
  const el = $(id),
    signature = JSON.stringify(images);
  if (el.dataset.signature === signature) return;
  el.dataset.signature = signature;
  el.replaceChildren(
    ...images.map((image) => {
      const button = document.createElement('button');
      button.textContent = '▧ ' + image.title + '  ×';
      button.title = language === 'zh' ? '移除这张截图' : 'Remove this screenshot';
      button.onclick = () => command('remove_image', { id: image.id });
      return button;
    }),
  );
}
async function command(action, data = {}) {
  try {
    const response = await fetch('/command', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Listener-Token': token },
      body: JSON.stringify({ action, ...data }),
    });
    if (!response.ok) throw new Error('Request rejected (' + response.status + ')');
  } catch (error) {
    $('status').textContent = error.message;
    throw error;
  }
}
let pendingSeq = 0;
const pendingTokens = new Map();
// Look settings paint at once, so they hold until the controller reports the same value.
// Letting go on a timer alone let a late, older state undo the choice on screen.
const LOOK_KEYS = new Set([
  'background_mode',
  'listen_transparency',
  'transcript_font_size',
  'answer_font_size',
  'listen_layout',
  'listen_text_color',
  'listen_panel_color',
  'listen_text_bold',
  'listen_text_outline',
  'listen_presets',
  'listen_frost',
  'lock_size',
  'context_transparency',
  'provider_visibility',
  'hidden_models',
]);
function release(id) {
  pending.delete(id);
  pendingTokens.delete(id);
}
function settleLook(options) {
  for (const id of LOOK_KEYS) if (pending.has(id) && String(options[id] ?? '') === String(pending.get(id))) release(id);
}
async function saveAll(values) {
  const tokenId = ++pendingSeq;
  let sent = false;
  for (const [id, value] of Object.entries(values)) {
    pending.set(id, value);
    pendingTokens.set(id, tokenId);
  }
  try {
    await command('settings', { values });
    sent = true;
  } finally {
    for (const id of Object.keys(values))
      setTimeout(
        () => {
          if (pendingTokens.get(id) !== tokenId) return;
          release(id);
          // Fields skipped while they were pending would otherwise wait for the next state change.
          if (current) render(current);
        },
        sent && LOOK_KEYS.has(id) ? 5000 : 500,
      );
  }
}
const save = (id, value) => saveAll({ [id]: value });
const fields = [
  'listen_transparency',
  'listen_text_color',
  'listen_panel_color',
  'background_mode',
  'close_action',
  'microphone',
  'asr_pause',
  'incremental_context',
  'deadline',
  'max_output',
  'provider',
  'model',
  'key',
  'effort',
  'thinking_policy',
  'answer_mode',
  'source',
  'device',
  'asr_engine',
  'caption',
  'answer',
  'question_mode',
  'warm_context',
  'speculate',
  'history',
  'profile',
  'documents',
  'instructions',
  'lm_base',
  'language',
];
fields.push('caption_model');
fields.forEach((id) =>
  $(id).addEventListener('change', async () => {
    if (['profile', 'documents', 'instructions'].includes(id)) return;
    const el = $(id),
      value = el.type === 'checkbox' ? el.checked : el.value;
    if (id === 'background_mode') applyBackground(value);
    if (id === 'provider') {
      // The old provider's models must not be picked for the new one.
      customModel = '';
      $('model-picker').disabled = $('effort').disabled = true;
      $('model').closest('label').hidden = true;
    }
    await save(id, value);
    if (id === 'provider' || id === 'key' || id === 'lm_base') loadCatalog();
    if (id === 'key') el.value = '';
  }),
);
// The ID field appears only for a model the list does not have.
const CUSTOM_MODEL = '\u0000custom';
let customModel = ''; // the provider an ID is being typed for
$('model-picker').onchange = async () => {
  if ($('model-picker').value === CUSTOM_MODEL) {
    customModel = $('provider').value;
    $('model').closest('label').hidden = false;
    $('model').focus();
    $('model').select();
    return;
  }
  customModel = '';
  $('model').value = $('model-picker').value;
  await save('model', $('model-picker').value);
};
$('caption_provider').onchange = async () => {
  const provider = $('caption_provider').value;
  $('caption_model').value = '';
  pending.set('caption_provider', provider);
  pending.set('caption_model', '');
  try {
    await command('settings', { values: { caption_provider: provider, caption_model: '' } });
    loadCatalog();
  } finally {
    setTimeout(() => {
      pending.delete('caption_provider');
      pending.delete('caption_model');
    }, 500);
  }
};
$('caption-model-picker').onchange = () => {
  $('caption_model').value = $('caption-model-picker').value;
  save('caption_model', $('caption_model').value);
};
[
  ['live-caption', 'caption'],
  ['live-answer', 'answer'],
  ['live-mode', 'question_mode'],
].forEach(([id, target]) => {
  $(id).onchange = () => save(target, $(id).value);
});
document.querySelectorAll('[data-view]').forEach((el) => (el.onclick = () => view(el.dataset.view)));
// Settings show one section at a time; Models also carries the usage summary.
const SECTIONS = {
  models: ['models', 'usage-card'],
  audio: ['audio'],
  'meeting-settings': ['meeting-settings'],
  context: ['context'],
  preferences: ['preferences'],
  shortcuts: ['shortcuts'],
  'usage-settings': ['usage-settings'],
};
let openSection = 'models';
// The full model list is read when its section first shows; the app asks each provider only once.
function loadCatalog() {
  if (document.body.dataset.view !== 'settings') return;
  const action = { models: 'load_models', audio: 'load_caption_models' }[openSection];
  if (action) command(action).catch(() => {});
}
function showSection(name) {
  openSection = name;
  for (const [key, ids] of Object.entries(SECTIONS)) ids.forEach((id) => ($(id).hidden = key !== name));
  document.querySelectorAll('[data-section]').forEach((b) => {
    const on = b.dataset.section === name;
    b.classList.toggle('active', on);
    if (on) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  });
  document.querySelector('.settings-content').scrollTop = 0;
  loadCatalog();
}
document.querySelectorAll('[data-action]').forEach(
  (el) =>
    (el.onclick = async () => {
      const action = el.dataset.action;
      if (action === 'hotkeys') {
        goToShortcuts();
        return;
      }
      el.disabled = true;
      try {
        // Persist focused text before submission, not on every keystroke.
        if (window.contextEditor) await window.contextEditor.apply();
        await command(action);
        if (action === 'prepare') view('listen');
      } catch (error) {
        $('status').textContent = error.message;
        noticeUntil = Date.now() + 8000;
      } finally {
        el.disabled = false;
      }
    }),
);
const textAnswerForm = $('text-answer-form'),
  textAnswerInput = $('text-answer-input'),
  textAnswerToggle = $('text-answer-toggle');
function showTextAnswer(show) {
  textAnswerForm.hidden = !show;
  textAnswerToggle.setAttribute('aria-expanded', String(show));
  if (show) textAnswerInput.focus();
  else textAnswerToggle.focus();
  scheduleShape();
}
textAnswerToggle.onclick = () => showTextAnswer(textAnswerForm.hidden);
$('translate-now').onclick = () => command('translate_now').catch(() => {});
$('text-answer-close').onclick = () => showTextAnswer(false);
textAnswerForm.onsubmit = async (event) => {
  event.preventDefault();
  const question = textAnswerInput.value.trim();
  if (!question) {
    textAnswerInput.focus();
    return;
  }
  const send = textAnswerForm.querySelector('[type=submit]');
  if (send.disabled) return;
  send.disabled = true;
  try {
    if (window.contextEditor) await window.contextEditor.apply();
    await command('text_answer', { text: question });
    textAnswerInput.value = '';
    showTextAnswer(false);
  } catch (error) {
    $('status').textContent = error.message;
    noticeUntil = Date.now() + 8000;
  } finally {
    send.disabled = false;
  }
};
textAnswerInput.onkeydown = (event) => {
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    textAnswerForm.requestSubmit();
  }
};
document
  .querySelectorAll('[data-window]')
  .forEach((el) => (el.onclick = () => command('window', { value: el.dataset.window })));
document.querySelectorAll('[data-native]').forEach(
  (el) =>
    (el.onclick = () => {
      const fn = el.dataset.native;
      if (fn === 'close') requestClose();
      else if (window.pywebview?.api?.[fn]) window.pywebview.api[fn]();
    }),
);
const closeDialog = $('close-dialog');
function closeTo(choice) {
  if (window.pywebview?.api?.close_to) window.pywebview.api.close_to(choice);
  else if (choice === 'quit') command('close');
}
function requestClose() {
  const choice = current?.native?.close_action || 'ask';
  if (choice === 'ask') askClose();
  else closeTo(choice);
}
// The host calls this too, for Alt+F4 and the taskbar's Close.
window.askClose = function askClose() {
  if (closeDialog.open) return;
  $('close-remember').checked = false;
  closeDialog.returnValue = '';
  closeDialog.showModal();
  closeDialog.querySelector('button[value="tray"]').focus();
  scheduleShape();
};
closeDialog.addEventListener('close', async () => {
  scheduleShape();
  const choice = closeDialog.returnValue;
  if (choice !== 'tray' && choice !== 'quit') return;
  if ($('close-remember').checked) {
    // Saved before quitting, so the choice outlives this run.
    await command('settings', { values: { close_action: choice } }).catch(() => {});
  }
  closeTo(choice);
});
document.querySelectorAll('[data-copy]').forEach(
  (el) =>
    (el.onclick = async () => {
      try {
        const source = $(el.dataset.copy);
        await navigator.clipboard.writeText(source._mdSource ?? source.textContent);
        el.textContent = t('Copied');
        el.dataset.icon = 'check';
        setTimeout(() => {
          el.textContent = t('Copy');
          el.dataset.icon = 'copy';
        }, 1000);
      } catch {
        $('status').textContent = language === 'zh' ? '请选择正文后按 Ctrl+C。' : 'Select the text and press Ctrl+C.';
      }
    }),
);
$('more').onclick = () => toggleMenu('more-menu');
$('layout-button').onclick = () => toggleMenu('layout-menu');
// One toolbar menu open at a time; a click outside closes it.
const MENUS = { 'more-menu': 'more', 'layout-menu': 'layout-button' };
function toggleMenu(id, open = id ? $(id).hidden : false) {
  for (const [menu, button] of Object.entries(MENUS)) {
    const show = menu === id && open;
    $(menu).hidden = !show;
    $(button).setAttribute('aria-expanded', String(show));
    // Use the room the window has, so a menu scrolls only when it really cannot fit.
    if (show) $(menu).style.maxHeight = Math.max(160, innerHeight - $(menu).getBoundingClientRect().top - 12) + 'px';
  }
}
document.addEventListener('pointerdown', (event) => {
  if (!event.target.closest('.menu,#more,#layout-button')) toggleMenu(null);
});

// Move the context panel independently; its content remains selectable.
const contextDrawer = $('context-drawer');
const contextHandle = contextDrawer.querySelector('.section-title');
let contextDrag = null;
// Context may sit outside the listening panels. The host then grows this
// see-through window around them: `room` is the extra space on each side, and
// the main area keeps its place on the screen.
let room = { left: 0, top: 0, right: 0, bottom: 0 },
  nextRoom = null,
  roomBusy = false,
  shapeSent = null,
  roomReserved = false;
const SIDES = ['left', 'top', 'right', 'bottom'];
const sameRoom = (a, b) => SIDES.every((side) => a[side] === b[side]);
function commitRoom() {
  if (!nextRoom) return;
  const from = room;
  room = nextRoom;
  nextRoom = null;
  for (const side of SIDES) document.documentElement.style.setProperty('--room-' + side, room[side] + 'px');
  if (contextDrawer.style.left) {
    contextDrawer.style.left = parseFloat(contextDrawer.style.left) + room.left - from.left + 'px';
    contextDrawer.style.top = parseFloat(contextDrawer.style.top) + room.top - from.top + 'px';
  }
}
async function setRoom(wanted) {
  if (roomBusy || !window.pywebview?.api?.room) return;
  roomBusy = true;
  try {
    const next = wanted || (await window.pywebview.api.room_limit(devicePixelRatio));
    if (!next || sameRoom(next, room)) return;
    nextRoom = next;
    // The resize event this causes commits the new offsets before the next paint.
    if (await window.pywebview.api.room(next.left, next.top, next.right, next.bottom, devicePixelRatio)) {
      if (nextRoom) {
        await new Promise((resolve) => setTimeout(resolve, 100));
        if (nextRoom) dispatchEvent(new Event('resize'));
      }
      // Two frames: the first paints the new layout, the second proves it was shown.
      for (let n = 0; n < 2; n++) await new Promise((resolve) => requestAnimationFrame(resolve));
      syncWindowShape();
      await shapeSent;
      // The still picture stays a little longer.
      await new Promise((resolve) => setTimeout(resolve, 80));
      await window.pywebview.api.room_ready?.();
    } else nextRoom = null;
  } catch {
    nextRoom = null;
  } finally {
    roomBusy = false;
    scheduleShape();
  }
}
const NO_ROOM = { left: 0, top: 0, right: 0, bottom: 0 };
// Make all the room as Context opens and return it as Context closes. The window
// never changes size during a drag or as it ends: each change repaints the panels
// and drops their blur for a frame, which shows as a flash.
function settleRoom() {
  if (contextDrag || contextSizing || mainDrag || roomBusy) return;
  if (!contextDrawer.getClientRects().length) {
    roomReserved = false;
    if (SIDES.some((side) => room[side])) setRoom(NO_ROOM);
  } else if (!roomReserved) {
    roomReserved = true;
    setRoom(null);
  }
}
addEventListener('resize', commitRoom);
// The page reaches the screen about three frames after a change, but the host
// moves the blur at once. Hold the blur back so both arrive together.
const BLUR_DELAY = 3;
function afterFrames(count, run) {
  if (count) requestAnimationFrame(() => afterFrames(count - 1, run));
  else run();
}
function moveBlur(rects) {
  afterFrames(BLUR_DELAY, () =>
    window.pywebview?.api?.frost?.(rects, performance.timeOrigin + performance.now()).catch(() => {}),
  );
}
function positionContext(left, top) {
  const rect = contextDrawer.getBoundingClientRect();
  const x = Math.max(8, Math.min(left, innerWidth - rect.width - 8));
  const y = Math.max(8, Math.min(top, innerHeight - rect.height - 8));
  contextDrawer.style.left = x + 'px';
  contextDrawer.style.top = y + 'px';
  contextDrawer.style.right = 'auto';
  contextDrawer.style.bottom = 'auto';
  scheduleShape();
}
contextHandle.addEventListener('pointerdown', (event) => {
  if (event.button !== 0 || event.target.closest('button,input,select,a')) return;
  const rect = contextDrawer.getBoundingClientRect();
  contextDrawer.style.height = rect.height + 'px';
  contextDrag = { id: event.pointerId, x: event.clientX - rect.left, y: event.clientY - rect.top };
  contextHandle.setPointerCapture(event.pointerId);
  contextHandle.classList.add('dragging');
  event.preventDefault();
});
contextHandle.addEventListener('pointermove', (event) => {
  if (contextDrag?.id !== event.pointerId || nextRoom) return;
  positionContext(event.clientX - contextDrag.x, event.clientY - contextDrag.y);
  if (document.body.dataset.contextClear === '1' && Number($('live-listen-frost')?.value))
    moveBlur(blurredPanels().map(([, rect]) => rect));
});
function stopContextDrag(event) {
  if (contextDrag?.id !== event.pointerId) return;
  contextDrag = null;
  contextHandle.classList.remove('dragging');
  if (contextHandle.hasPointerCapture(event.pointerId)) contextHandle.releasePointerCapture(event.pointerId);
  scheduleShape();
}
for (const name of ['pointerup', 'pointercancel', 'lostpointercapture'])
  contextHandle.addEventListener(name, stopContextDrag);
// Resize the context panel from its corner; it stays inside the viewport.
const contextResize = $('context-resize');
let contextSizing = null;
function sizeContext(width, height) {
  const rect = contextDrawer.getBoundingClientRect();
  const w = Math.max(320, Math.min(width, innerWidth - rect.left - 8));
  const h = Math.max(220, Math.min(height, innerHeight - rect.top - 8));
  contextDrawer.style.width = w + 'px';
  contextDrawer.style.height = h + 'px';
  scheduleShape();
}
contextResize.addEventListener('pointerdown', (event) => {
  if (event.button !== 0) return;
  const rect = contextDrawer.getBoundingClientRect();
  // Pin the top-left corner so only the dragged corner moves.
  positionContext(rect.left, rect.top);
  contextSizing = { id: event.pointerId, x: event.clientX, y: event.clientY, width: rect.width, height: rect.height };
  contextResize.setPointerCapture(event.pointerId);
  event.preventDefault();
  event.stopPropagation();
});
contextResize.addEventListener('pointermove', (event) => {
  if (contextSizing?.id !== event.pointerId) return;
  sizeContext(
    contextSizing.width + event.clientX - contextSizing.x,
    contextSizing.height + event.clientY - contextSizing.y,
  );
});
function stopContextResize(event) {
  if (contextSizing?.id !== event.pointerId) return;
  contextSizing = null;
  if (contextResize.hasPointerCapture(event.pointerId)) contextResize.releasePointerCapture(event.pointerId);
  scheduleShape();
}
for (const name of ['pointerup', 'pointercancel', 'lostpointercapture'])
  contextResize.addEventListener(name, stopContextResize);
addEventListener('resize', () => {
  if (!contextDrawer.getClientRects().length || !contextDrawer.style.left) return;
  const rect = contextDrawer.getBoundingClientRect();
  positionContext(rect.left, rect.top);
  if (contextDrawer.style.width) sizeContext(rect.width, rect.height);
});
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') {
    toggleMenu(null);
    $('context-drawer').hidden = true;
  }
});
function render(s) {
  if (!s.provider) return;
  current = s;
  settleLook(s.options);
  applyBackground(pending.get('background_mode') || s.options.background_mode || 'frosted');
  if (language !== s.language) setLanguage(s.language);
  if (document.activeElement !== $('listen_transparency') && !pending.has('listen_transparency'))
    applyTransparency(s.options.listen_transparency || 12);
  for (const id of ['listen_text_color', 'listen_panel_color'])
    if (document.activeElement !== $(id) && !pending.has(id)) applyColor(id, s.options[id]);
  for (const id of TOGGLES) if (!pending.has(id)) applyToggle(id, s.options[id] || '0');
  if (document.activeElement !== $('context_transparency') && !pending.has('context_transparency'))
    applyContextTransparency(s.options.context_transparency);
  if (!pending.has('lock_size')) applyLock(s.options.lock_size === '1');
  choose(
    'close_action',
    [
      { value: 'ask', text: s.language === 'zh' ? '每次询问' : 'Ask every time' },
      { value: 'tray', text: s.language === 'zh' ? '最小化到托盘' : 'Minimize to tray' },
      { value: 'quit', text: s.language === 'zh' ? '彻底退出' : 'Quit' },
    ],
    s.options.close_action || 'ask',
  );
  choose(
    'background_mode',
    [
      { value: 'translucent', text: s.language === 'zh' ? '半透明底色' : 'Translucent' },
      { value: 'frosted', text: s.language === 'zh' ? '磨砂底色' : 'Frosted surface' },
      { value: 'opaque', text: s.language === 'zh' ? '不透明' : 'Opaque' },
    ],
    s.options.background_mode || 'frosted',
  );
  choose(
    'microphone',
    [{ value: '', text: s.language === 'zh' ? '系统默认' : 'System default' }, ...(s.microphones || [])],
    s.microphone || '',
  );
  choose('asr_pause', ['快速 · 0.35 秒', '均衡 · 0.65 秒', '稳妥 · 1.0 秒'], s.options.asr_pause);
  choose('incremental_context', ['on', 'off'], s.options.incremental_context);
  choose('deadline', ['unlimited', '120', '300', '600', '1800'], s.options.deadline);
  choose('max_output', ['service_default', '4096', '8192', '16384', '32768'], s.options.max_output);
  const active = s.jobs.filter((j) => !j.done),
    jobSignature = JSON.stringify(active);
  // One running answer needs one cancel button; the numbered ones choose between several.
  document.querySelector('[data-action="cancel"]').hidden = !active.length;
  if ($('active-jobs').dataset.signature !== jobSignature) {
    $('active-jobs').dataset.signature = jobSignature;
    $('active-jobs').replaceChildren(
      ...(active.length > 1 ? active : []).map((j) => {
        const b = document.createElement('button');
        b.textContent = (s.language === 'zh' ? '取消回答 #' : 'Cancel answer #') + j.id;
        b.onclick = () => command('cancel_job', { id: j.id });
        return b;
      }),
    );
  }

  if (language !== s.language) setLanguage(s.language);
  choose(
    'language',
    ['en', 'zh'].map((x) => ({ value: x, text: x === 'en' ? 'English' : '中文' })),
    s.language,
  );
  choose('provider', s.providers, s.provider);
  input('model', s.model);
  const captionConfig = s.caption_translation || {};
  choose(
    'caption_provider',
    [{ value: '', text: t('Same provider as answers') }, ...(captionConfig.providers || s.providers)],
    s.options.caption_provider || '',
  );
  const dedicatedTranslation = !!captionConfig.dedicated;
  $('caption-llm-hint').hidden = dedicatedTranslation;
  $('caption_model').closest('label').hidden = dedicatedTranslation;
  $('caption-model-picker').closest('label').hidden = dedicatedTranslation;
  document.querySelector('[data-action="refresh_caption_models"]').hidden = dedicatedTranslation;
  input('caption_model', s.options.caption_model || '');
  $('caption_model').placeholder = t('Auto · prefer fast models');
  if (!pending.has('caption_provider') && !pending.has('caption_model')) {
    const models = [...new Set(captionConfig.models || [])].filter(Boolean),
      selected = s.options.caption_model || '';
    if (selected && !models.includes(selected))
      models.push({ value: selected, text: selected + (language === 'zh' ? '（自定义）' : ' (custom)') });
    const resolved = captionConfig.resolved_model;
    choose(
      'caption-model-picker',
      [{ value: '', text: t('Auto · prefer fast models') + (resolved ? ' · ' + resolved : '') }, ...models],
      selected,
    );
  }
  $('caption-model-status').textContent = captionConfig.status || '';
  document.querySelector('[data-action="refresh_caption_models"]').disabled = !!captionConfig.loading;
  $('model-status').textContent = s.model_status || '';
  document.querySelector('[data-action="refresh"]').disabled = s.model_refresh === false;
  // While a switch is on its way the state still describes the old provider.
  if (!pending.has('provider') || pending.get('provider') === s.provider) {
    $('model-picker').disabled = $('effort').disabled = false;
    const models = [...new Set(s.models || [])].filter(Boolean),
      listed = !s.model || models.includes(s.model),
      known = s.models_loaded !== false; // until the catalog is read, nobody can say a model is missing
    if (!listed)
      models.push({
        value: s.model,
        text: s.model + (!known ? '' : language === 'zh' ? '（已选，目录未列出）' : ' (selected, not listed)'),
      });
    const emptyLabel = s.cli
      ? language === 'zh'
        ? '平台默认模型'
        : 'Provider default'
      : language === 'zh'
        ? '选择模型'
        : 'Choose a model';
    choose(
      'model-picker',
      [{ value: '', text: emptyLabel }, ...models, { value: CUSTOM_MODEL, text: t('Custom model ID…') }],
      customModel === s.provider ? CUSTOM_MODEL : s.model || '',
      s.provider,
    );
    $('model').closest('label').hidden = (listed || !known) && customModel !== s.provider;
    choose('effort', s.efforts, s.effort, s.provider + '|' + s.model);
    // Thinking off overrides the effort, and some models offer no levels at all.
    $('effort').closest('label').hidden = s.efforts.length <= 2 || s.options.thinking_policy === '关闭';
  }
  choose('thinking_policy', ['自动', '开启', '关闭'], s.options.thinking_policy);
  choose('answer_mode', ['快速', '推理', { value: 'Coding', text: t('Coding') }], s.answer_mode);
  choose('source', ['电脑', '麦克风', '电脑 + 麦克风'], s.options.source);
  choose(
    'device',
    s.devices.map((name, index) => ({ value: String(index), text: name })),
    String(s.device),
  );
  choose('asr_engine', s.engines, s.options.asr_engine);
  const readingLanguages = ['English', '中文', '中英双语'];
  for (const id of ['caption', 'live-caption']) choose(id, ['原文', ...readingLanguages], s.caption);
  $('translate-now').hidden = s.caption !== '中英双语';
  for (const id of ['answer', 'live-answer']) choose(id, readingLanguages, s.answer);
  for (const id of ['question_mode', 'live-mode']) choose(id, ['长问题', '快速问答'], s.options.question_mode);
  for (const id of ['warm_context']) choose(id, ['on', 'off'], s.options[id]);
  choose('speculate', ['questions', 'segments', 'off'], s.options.speculate);
  $('key-field').hidden = s.cli;
  $('lm_base').closest('label').hidden = s.provider !== 'LM Studio';
  $('key').placeholder = s.has_key
    ? language === 'zh'
      ? '已保存；留空保持原密钥'
      : 'Saved key; leave blank to keep it'
    : language === 'zh'
      ? '输入 API 密钥'
      : 'Enter API key';
  for (const id of ['profile', 'documents', 'instructions']) input(id, s[id]);
  input('lm_base', s.options.lm_base);
  if (!pending.has('history')) $('history').checked = s.history;
  $('dot').classList.toggle('on', s.listening);
  $('live-label').textContent = t(s.listening ? 'Listening' : 'Ready');
  $('pause').textContent = t(s.listening ? 'Pause' : 'Start transcription');
  $('pause').dataset.icon = s.listening ? 'pause' : 'play';
  document.body.dataset.listening = s.listening ? '1' : '0';
  document.body.dataset.busy = s.jobs.some((j) => !j.done) ? '1' : '0';
  document.body.dataset.notice = Date.now() > noticeUntil ? '0' : '1';
  $('prepare').disabled = s.preparing;
  if (Date.now() > noticeUntil) $('status').textContent = s.status;
  $('model-badge').textContent = label(s.provider) + ' / ' + (s.model || 'Default');
  $('job-count').textContent =
    s.jobs.filter((j) => !j.done).length + (language === 'zh' ? ' 个回答进行中' : ' active answers');
  $('usage').textContent = language === 'en' ? s.usage.replaceAll('本次', 'session') : s.usage;
  $('usage').closest('.card').classList.toggle('no-usage', !s.usage);
  attachments('settings-attachments', s.images);
  attachments('live-attachments', s.images);
  textStream('transcript', s.transcript);
  textStream('output', window.answerText ? answerText(s) : s.output);
  $('pin').classList.toggle('selected', s.native.topmost);
  window.contextEditor?.render(s);
  window.meetingUI?.render(s);
  window.updatePanel?.render(s);
  renderContextImages(s.images);
  renderReadingLayout(s.options);
  renderPresets(s.options.listen_presets);
  renderHotkeys(s);
  $('meter').classList.toggle('on', s.listening);
  $('meter').dataset.level = s.listening ? String(s.level || 0) : '0';
  renderKeys('answer-keys', s.hotkeys?.hotkey || '');
  window.listenTools?.render(s);
  window.settingsTools?.render(s);
  window.sessionPanel?.render(s);
  window.settingsSearch?.refresh();
  if (s.navigation_request?.id && s.navigation_request.id !== lastNavigation) {
    lastNavigation = s.navigation_request.id;
    if (s.navigation_request.section === 'shortcuts') goToShortcuts();
  }
}
// Live state arrives as changes only (see app/state_feed.py). The request waits
// on the app until something changes, so an idle page sends about one request
// a second and a busy one gets each update as soon as it is published.
const feed = {
  boot: '',
  rev: -1,
  base: null,
  texts: { transcript: { v: null, text: '' }, output: { v: null, text: '' } },
};
function mergeFeed(data) {
  let baseChanged = false,
    textChanged = false;
  if (data.boot !== feed.boot) {
    feed.boot = data.boot;
    for (const key in feed.texts) feed.texts[key] = { v: null, text: '' };
    baseChanged = true;
    textChanged = true;
  }
  feed.rev = data.rev;
  if (data.state) {
    feed.base = data.state;
    baseChanged = true;
  }
  for (const key of ['transcript', 'output']) {
    const entry = data[key];
    if (!entry) continue;
    const now = feed.texts[key];
    now.text = 'text' in entry ? entry.text : now.text.slice(0, entry.keep) + entry.add;
    now.v = entry.v;
    textChanged = true;
  }
  const state = feed.base && { ...feed.base, transcript: feed.texts.transcript.text, output: feed.texts.output.text };
  return { state, baseChanged, textChanged };
}
async function poll() {
  if (inFlight) return;
  inFlight = true;
  let delay = 0;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const have = feed.texts,
      query = `rev=${feed.rev}&boot=${feed.boot}&tv=${have.transcript.v ?? ''}&ov=${have.output.v ?? ''}&wait=1`;
    const response = await fetch('/state?' + query, {
      headers: { 'X-Listener-Token': token },
      signal: controller.signal,
    });
    if (!response.ok) throw new Error();
    const { state, baseChanged, textChanged } = mergeFeed(await response.json());
    if (state) {
      if (baseChanged) render(state);
      else if (textChanged) {
        current = state;
        textStream('transcript', state.transcript);
        textStream('output', window.answerText ? answerText(state) : state.output);
      }
    }
    document.body.classList.remove('offline');
  } catch {
    document.body.classList.add('offline');
    $('status').textContent = t('Connection lost. Reconnecting…');
    delay = 1000;
  } finally {
    clearTimeout(timer);
    inFlight = false;
    setTimeout(poll, delay);
  }
}
poll();

// Tell the host where the clickable surfaces are, including menus. The window is
// not clipped (edges stay anti-aliased); everywhere else, clicks reach the desktop.
// Drag bars report their whole bar, so a thin handle is still easy to grab.
let lastShape = '',
  shapeScheduled = false;
function isKeyboardEditor(el) {
  return (
    el instanceof HTMLElement &&
    !el.disabled &&
    !el.readOnly &&
    (el.isContentEditable ||
      el.tagName === 'TEXTAREA' ||
      (el.tagName === 'INPUT' && ['text', 'password', 'search', 'email', 'url', 'tel', 'number'].includes(el.type)))
  );
}
document.addEventListener('focusin', scheduleShape);
document.addEventListener('focusout', scheduleShape);
// Panels the host blurs the desktop behind, each with its rectangle.
function blurredPanels() {
  // Solid Context hides whatever is behind it, so it needs no blur.
  const solid = document.body.dataset.contextClear !== '1';
  return [...document.querySelectorAll('.capsule,#listen>.glass')]
    .filter((el) => !(solid && el === contextDrawer) && el.getClientRects().length)
    .filter((el) => getComputedStyle(el).visibility !== 'hidden')
    .map((el) => {
      const r = el.getBoundingClientRect();
      return [el, [r.x, r.y, r.width, r.height, parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0]];
    });
}
function syncWindowShape() {
  shapeScheduled = false;
  if (mainDrag || contextDrag) return; // sent once when the drag ends
  placeWindowResizeTargets();
  settleRoom();
  if (!window.pywebview?.api?.shape) return;
  const rects = [
    ...document.querySelectorAll(
      '.capsule,.workspace-rail,#settings,#listen>.glass,#listen>.splitter,.side-grip,.window-resize-edge,.statusbar,.menu,.drawer,.image-viewer,dialog[open]',
    ),
  ]
    .filter((el) => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden')
    .map((el) => {
      const r = el.getBoundingClientRect();
      return [r.x, r.y, r.width, r.height, parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0];
    });
  // Showing a menu with an input must not activate the window; editing may.
  const editor = document.activeElement;
  const editing =
    !!document.querySelector('.image-viewer:not([hidden]),dialog[open]') ||
    (isKeyboardEditor(editor) &&
      !editor.closest('details:not([open])') &&
      editor.getClientRects().length &&
      getComputedStyle(editor).visibility !== 'hidden');
  const frost_rects = blurredPanels().map(([, rect]) => rect);
  const layout = {
      width: innerWidth,
      rects,
      view: document.body.dataset.view,
      frost: Number($('live-listen-frost')?.value || 0),
      frost_rects,
      mouse_only: document.body.dataset.view === 'listen' && !editing,
      keyboard_editing: document.body.dataset.view === 'listen' && !!editing,
    },
    signature = JSON.stringify(layout);
  if (signature === lastShape) return;
  shapeSent = window.pywebview.api
    // `sent` lets the host drop a report that a newer one has overtaken.
    .shape({ ...layout, scale: devicePixelRatio, sent: performance.timeOrigin + performance.now() })
    .then((applied) => {
      if (applied) lastShape = signature;
      else setTimeout(scheduleShape, 250);
    })
    .catch(() => {
      lastShape = '';
      setTimeout(scheduleShape, 250);
    });
}
function scheduleShape() {
  if (!shapeScheduled) {
    shapeScheduled = true;
    requestAnimationFrame(syncWindowShape);
  }
}
addEventListener('pywebviewready', scheduleShape);
addEventListener('resize', scheduleShape);
new ResizeObserver(scheduleShape).observe(document.querySelector('.shell'));
new MutationObserver(scheduleShape).observe(document.querySelector('.shell'), {
  attributes: true,
  subtree: true,
  attributeFilter: ['hidden', 'class', 'open'],
});
scheduleShape();

const questionRow = $('question_mode').closest('label');
const questionHint = $('audio').querySelector(':scope > .hint');
$('context').insertBefore(questionRow, $('context').querySelector('.inline'));
questionRow.after(questionHint);
$('context').insertBefore($('instructions').closest('label'), $('context').querySelector('.inline'));
view('settings');

// Secondary editors stay available without dominating the overview.
const notes = document.createElement('details');
notes.className = 'notes-editor';
const notesTitle = document.createElement('summary');
notesTitle.dataset.i = 'Edit notes';
notesTitle.textContent = t('Edit notes');
notes.appendChild(notesTitle);
for (const id of ['profile', 'documents']) notes.appendChild($(id).closest('label'));
notes.appendChild(document.querySelector('[data-action="save_context"]'));
$('context').appendChild(notes);
const usageCard = document.createElement('section');
usageCard.className = 'card usage-card';
usageCard.id = 'usage-card';
const usageTitle = document.createElement('h2');
usageTitle.dataset.i = 'Observed usage';
usageTitle.textContent = t('Observed usage');
usageCard.appendChild(usageTitle);
usageCard.appendChild(document.querySelector('.usage'));
$('models').after(usageCard);
const preferencesDetails = document.createElement('details');
const preferencesTitle = document.createElement('summary');
preferencesTitle.dataset.i = 'Session preferences';
preferencesTitle.textContent = t('Session preferences');
preferencesDetails.appendChild(preferencesTitle);
const preferenceHeading = $('preferences').querySelector('h2');
preferenceHeading.remove();
while ($('preferences').firstChild) preferencesDetails.appendChild($('preferences').firstChild);
preferencesDetails.appendChild($('answer_mode').closest('label'));
$('preferences').appendChild(preferencesDetails);

$('key-field').after($('lm_base').closest('label')); // shown only for LM Studio

const hotkeySection = document.createElement('section');
hotkeySection.className = 'card';
hotkeySection.id = 'shortcuts';
const hotkeyHeading = document.createElement('h2');
hotkeyHeading.dataset.i = 'Global shortcuts';
hotkeyHeading.textContent = t('Global shortcuts');
hotkeySection.append(hotkeyHeading);
const hotkeyHelp = document.createElement('p');
hotkeyHelp.dataset.i = 'Click a field and press the keys. Backspace clears it; an empty field is not used.';
hotkeyHelp.textContent = t(hotkeyHelp.dataset.i);
hotkeySection.append(hotkeyHelp);
const hotkeyLabels = {
  hotkey: 'Create an answer',
  transcription: 'Start / pause transcription',
  capture_screen: 'Capture screen',
  topmost: 'Always on top',
};
const hotkeyGroups = { hotkey: 'During a meeting', topmost: 'Window' };
let hotkeyRecording = Promise.resolve();
function recordingHotkey(value) {
  // One at a time: a late "true" overtaking the final "false" would leave the shortcuts released.
  hotkeyRecording = hotkeyRecording.then(() => command('hotkey_recording', { value }).catch(() => {}));
}
function pressedShortcut(event) {
  // The physical key, so the result does not depend on the input method or Shift.
  const code = event.code || '';
  const main = /^Key[A-Z]$/.test(code)
    ? code.slice(3)
    : /^Digit\d$/.test(code)
      ? code.slice(5)
      : /^F\d{1,2}$/.test(code) || code === 'Space'
        ? code
        : '';
  if (!main) return '';
  const modifiers = [
    event.ctrlKey && 'Ctrl',
    event.altKey && 'Alt',
    event.shiftKey && 'Shift',
    event.metaKey && 'Win',
  ].filter(Boolean);
  // Letters and digits alone stay ordinary typing; a function key may stand alone.
  if (!modifiers.length && !main.startsWith('F')) return '';
  return [...modifiers, main].join('+');
}
for (const [action, title] of Object.entries(hotkeyLabels)) {
  if (hotkeyGroups[action]) {
    const group = document.createElement('h3');
    group.className = 'hotkey-group';
    group.dataset.i = hotkeyGroups[action];
    group.textContent = t(group.dataset.i);
    hotkeySection.append(group);
  }
  const label = document.createElement('label'),
    name = document.createElement('span'),
    input = document.createElement('input'),
    note = document.createElement('small');
  note.id = 'hotkey-note-' + action;
  note.className = 'hotkey-note';
  note.setAttribute('role', 'status');
  name.dataset.i = title;
  name.textContent = t(title);
  input.id = 'hotkey-' + action;
  input.dataset.hotkey = action;
  input.autocomplete = 'off';
  input.placeholder = t('Not set');
  input.dataset.placeholderI = 'Not set';
  input.spellcheck = false;
  input.addEventListener('input', () => {
    hotkeyDraft = true;
    hotkeyNotes(current);
  });
  input.addEventListener('change', () => checkHotkey(input));
  // The app lets go of its shortcuts while one is recorded, so a shortcut already in use can be pressed.
  input.addEventListener('focus', () => recordingHotkey(true));
  input.addEventListener('blur', () => recordingHotkey(false));
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Backspace' || event.key === 'Delete') {
      event.preventDefault();
      input.value = '';
      hotkeyDraft = true;
      checkHotkey(input);
      return;
    }
    const shortcut = pressedShortcut(event);
    if (!shortcut) return;
    event.preventDefault();
    input.value = shortcut;
    hotkeyDraft = true;
    checkHotkey(input);
  });
  label.append(name, input, note);
  hotkeySection.append(label);
}
const hotkeyStatus = document.createElement('p');
hotkeyStatus.id = 'hotkey-status';
hotkeyStatus.setAttribute('role', 'status');
hotkeySection.append(hotkeyStatus);
const hotkeyButtons = document.createElement('div');
hotkeyButtons.className = 'inline';
for (const [id, title] of [
  ['hotkeys-default', 'Restore defaults'],
  ['hotkeys-save', 'Save and apply'],
]) {
  const button = document.createElement('button');
  button.id = id;
  button.dataset.i = title;
  button.textContent = t(title);
  if (id === 'hotkeys-save') button.className = 'primary';
  hotkeyButtons.append(button);
}
hotkeySection.append(hotkeyButtons);
const hotkeyEditStatus = document.createElement('p');
hotkeyEditStatus.id = 'hotkey-edit-status';
hotkeyEditStatus.setAttribute('role', 'status');
hotkeySection.append(hotkeyEditStatus);
$('preferences').after(hotkeySection);
const hotkeyNav = document.querySelector('#settings [data-action="hotkeys"]');
hotkeyNav.dataset.section = 'shortcuts';
let hotkeyDraft = false,
  hotkeyBusy = false,
  lastNavigation = '';
function goToShortcuts() {
  toggleMenu(null);
  view('settings');
  showSection('shortcuts');
}
const hotkeyChecks = {};
function checkHotkey(input) {
  // Ask whether another program holds the shortcut; the answer arrives in the state feed.
  const action = input.dataset.hotkey,
    value = input.value.trim();
  delete hotkeyChecks[action];
  if (value) {
    const id = crypto.randomUUID();
    hotkeyChecks[action] = { id, value, taken: false };
    command('check_hotkey', { id, value }).catch(() => {});
  }
  hotkeyNotes(current);
}
function hotkeyNotes(s) {
  const inputs = [...document.querySelectorAll('[data-hotkey]')],
    answer = s?.hotkey_check,
    failed = s?.hotkey_failed || [];
  for (const check of Object.values(hotkeyChecks)) if (answer && check.id === answer.id) check.taken = answer.taken;
  for (const input of inputs) {
    const action = input.dataset.hotkey,
      value = input.value.trim().toLowerCase(),
      twin = value && inputs.find((other) => other !== input && other.value.trim().toLowerCase() === value),
      check = hotkeyChecks[action],
      saved = (s?.hotkeys?.[action] || '').toLowerCase(),
      taken =
        value &&
        ((check && check.taken && check.value.toLowerCase() === value) || (value === saved && failed.includes(action)));
    let note = '';
    if (twin) {
      const name = t(hotkeyLabels[twin.dataset.hotkey]);
      note = language === 'zh' ? '与“' + name + '”相同，请换一个。' : 'Same as ' + name + '. Choose another.';
    } else if (taken) {
      note =
        language === 'zh' ? '已被其他程序占用，可能不会生效。' : 'Already used by another program; it may not work.';
    }
    $('hotkey-note-' + action).textContent = note;
    input.setAttribute('aria-invalid', note ? 'true' : 'false');
  }
}
// Shortcut keycaps, e.g. Ctrl+Alt+Space -> [Ctrl][Alt][Space].
function renderKeys(id, value) {
  const el = $(id);
  if (el.dataset.keys === value) return;
  el.dataset.keys = value;
  el.hidden = !value;
  el.replaceChildren(
    ...value.split('+').map((part) => {
      const key = document.createElement('span');
      key.textContent = part;
      return key;
    }),
  );
}
function renderHotkeys(s) {
  for (const input of document.querySelectorAll('[data-hotkey]')) {
    if (!hotkeyDraft && !hotkeyBusy) input.value = s.hotkeys?.[input.dataset.hotkey] || '';
    input.disabled = hotkeyBusy;
  }
  hotkeyNotes(s);
  $('hotkey-status').textContent = t(s.hotkey_status || '');
  $('hotkeys-save').disabled = $('hotkeys-default').disabled = hotkeyBusy;
}
$('hotkeys-default').onclick = () => {
  for (const input of document.querySelectorAll('[data-hotkey]'))
    input.value = current?.hotkey_defaults?.[input.dataset.hotkey] || '';
  hotkeyDraft = true;
  for (const input of document.querySelectorAll('[data-hotkey]')) checkHotkey(input);
  $('hotkey-edit-status').textContent =
    language === 'zh' ? '默认值已载入，保存后生效。' : 'Defaults loaded. Save to apply them.';
};
$('hotkeys-save').onclick = async () => {
  const values = Object.fromEntries(
    [...document.querySelectorAll('[data-hotkey]')].map((el) => [el.dataset.hotkey, el.value]),
  );
  const id = crypto.randomUUID();
  hotkeyBusy = true;
  renderHotkeys(current);
  $('hotkey-edit-status').textContent = t('Working…');
  try {
    await command('save_hotkeys', { id, values });
    const deadline = Date.now() + 8000;
    while (current?.hotkey_result?.id !== id) {
      if (Date.now() > deadline)
        throw Error(
          language === 'zh'
            ? '尚未确认保存成功，请检查状态后重试。'
            : 'Save not confirmed. Check the status and try again.',
        );
      await new Promise((resolve) => setTimeout(resolve, 80));
    }
    if (!current.hotkey_result.ok) throw Error(current.hotkey_result.error);
    hotkeyDraft = false;
    for (const action of Object.keys(hotkeyChecks)) delete hotkeyChecks[action];
    $('hotkey-edit-status').textContent =
      language === 'zh' ? '设置已保存，注册结果见上方。' : 'Settings saved. Registration status is shown above.';
  } catch (error) {
    $('hotkey-edit-status').textContent = error.message;
  } finally {
    hotkeyBusy = false;
    renderHotkeys(current);
  }
};

// Lucide icons are bundled locally; labels remain readable by screen readers.
const iconRules = {
  // Scope to buttons: <body data-view> must never receive an icon or inline-flex.
  'button[data-view="settings"]': 'settings',
  'button[data-view="listen"]': 'headphones',
  '[data-section="models"],#models h2': 'cpu',
  '[data-section="audio"],#audio h2': 'mic',
  '[data-section="meeting-settings"],#meeting-settings h2': 'users',
  '[data-section="context"],#context h2': 'folder-open',
  '[data-section="preferences"]': 'sliders-horizontal',
  '[data-action="hotkeys"],#shortcuts h2': 'keyboard',
  '#usage-settings h2': 'gauge',
  '#text-answer-toggle': 'message-square-text',
  '#translate-now': 'languages',
  '[data-action="capture_screen"]': 'camera',
  '[data-action="speed"]': 'gauge',
  '[data-action="check_apis"]': 'zap',
  '[data-action="prepare"]': 'play',
  '[data-action="answer"]': 'message-square-text',
  '[data-action="capture"]': 'camera',
  '[data-action="import"]': 'file-plus',
  '[data-action="analyze"]': 'search',
  '[data-action="refresh"]': 'refresh-cw',
  '[data-action="usage"],.usage-card h2': 'gauge',
  '[data-action="save_context"]': 'shield-check',
  '[data-action="screenshots"]': 'image',
  '#context-toggle': 'panel-right',
  '[data-copy]': 'copy',
  '[data-window="topmost"]': 'pin',
  '#more': 'ellipsis',
  '#layout-button': 'sliders-horizontal',
  '#layout-reset': 'rotate-ccw',
  '[data-native="close"],#context-close': 'x',
  '[data-native="minimize"]': 'minus',
  '[data-native="maximize"]': 'square',
  '[data-action="cancel"]': 'circle-stop',
  '.answer-panel [data-action="answer"]': 'refresh-cw',
  '[data-font][data-step="-1"]': 'a-arrow-down',
  '[data-font][data-step="1"]': 'a-arrow-up',
  '[data-action="sessions"]': 'history',
  '[data-action="edit_transcript"]': 'file-text',
  '[data-action="edit_terms"]': 'languages',
  '[data-action="export_session"]': 'save',
  '[data-meeting="finish_recap"]': 'list-checks',
  '[data-refine="shorten"]': 'minimize-2',
  '[data-refine="example"]': 'lightbulb',
  '[data-refine="code"]': 'code',
  '[data-refine="followup"]': 'corner-down-right',
  '.answer-panel h2': 'message-square-text',
  '.transcript-panel h2': 'audio-lines',
};
for (const [selector, icon] of Object.entries(iconRules))
  document.querySelectorAll(selector).forEach((el) => (el.dataset.icon = icon));
document.querySelectorAll('[data-native],#context-close').forEach((el) => el.classList.add('icon-only'));
setLanguage(language);

$('preferences').querySelector('details').open = true;
// Navigation is wired after every section exists, then the first one opens.
window.openSettings = () => {
  document
    .querySelectorAll('.settings-page aside [data-section]')
    .forEach((el) => (el.onclick = () => showSection(el.dataset.section)));
  showSection('models');
};

// Drag the toolbar background and labels, never its interactive controls.
function toolbarGrab(event) {
  return (
    event.button === 0 &&
    event.target.closest('.capsule,.listen-toolbar') &&
    !event.target.closest('button,input,select,textarea,a,summary,[contenteditable],.menu')
  );
}
document.addEventListener('pointerdown', (event) => {
  if (toolbarGrab(event)) startMainDrag(event);
});
document.addEventListener('mousedown', (event) => {
  if (!toolbarGrab(event) || !window.pywebview?.api?.drag) return;
  event.preventDefault();
  if (!mainDrag) dragWindow();
});
function dragWindow(grab) {
  // Resolves when the window has been put down; the space around it has then changed.
  window.pywebview.api
    .drag(...(grab || []))
    .then(() => {
      roomReserved = false;
      settleRoom();
    })
    .catch(() => {});
}
// With Context open the window already covers the screen, so the listening area
// moves inside it and Context stays where it was put.
let mainDrag = null;
function startMainDrag(event) {
  if (roomBusy || !contextDrawer.getClientRects().length || !SIDES.some((side) => room[side])) return;
  const r = contextDrawer.getBoundingClientRect();
  Object.assign(contextDrawer.style, { width: r.width + 'px', height: r.height + 'px' });
  positionContext(r.left, r.top); // its default place follows the listening area
  mainDrag = { id: event.pointerId, x: event.clientX, y: event.clientY, room, blurred: blurredPanels() };
  mainDrag.grab = [event.clientX - room.left, event.clientY - room.top, devicePixelRatio];
  event.target.setPointerCapture(event.pointerId);
}
function moveMain(dx, dy) {
  const from = mainDrag.room,
    x = Math.round(Math.max(-from.left, Math.min(from.right, dx))),
    y = Math.round(Math.max(-from.top, Math.min(from.bottom, dy)));
  room = { left: from.left + x, top: from.top + y, right: from.right - x, bottom: from.bottom - y };
  for (const side of SIDES) document.documentElement.style.setProperty('--room-' + side, room[side] + 'px');
  if (Number($('live-listen-frost')?.value)) {
    const rects = mainDrag.blurred.map(([el, [left, top, ...size]]) =>
      el === contextDrawer ? [left, top, ...size] : [left + x, top + y, ...size],
    );
    moveBlur(rects);
  }
  placeSideGrips();
}
async function stopMainDrag() {
  mainDrag = null;
  roomBusy = true;
  try {
    await window.pywebview.api.main_moved(room.left, room.top, room.right, room.bottom, devicePixelRatio);
  } catch {
    // The host keeps its last known place.
  } finally {
    roomBusy = false;
    scheduleShape();
  }
}
addEventListener('pointermove', async (event) => {
  if (mainDrag?.id !== event.pointerId) return;
  moveMain(event.clientX - mainDrag.x, event.clientY - mainDrag.y);
  const past = Math.max(-event.clientX, event.clientX - innerWidth, -event.clientY, event.clientY - innerHeight);
  if (past < 40) return;
  // Off this screen: carry the whole window, which Windows can move to another one.
  const { grab } = mainDrag;
  await stopMainDrag();
  await setRoom(NO_ROOM);
  dragWindow(grab);
});
for (const name of ['pointerup', 'pointercancel', 'lostpointercapture'])
  addEventListener(name, (event) => {
    if (mainDrag?.id === event.pointerId) stopMainDrag();
  });

function applyBackground(mode) {
  if (document.body.dataset.background === mode) return;
  document.body.dataset.background = mode;
  applyTransparency($('listen_transparency').value);
}
function applyTransparency(value) {
  const amount = Math.max(1, Math.min(99, Number(value) || 12));
  $('listen_transparency').value = amount;
  $('transparency-value').textContent = amount + '%';
  // Every listening surface reads this one alpha: frosted follows the slider,
  // translucent lets a fifth more of the desktop through, opaque ignores it.
  const alpha = (1 - amount / 100) * (document.body.dataset.background === 'translucent' ? 0.8 : 1);
  document.documentElement.style.setProperty(
    '--listen-alpha',
    document.body.dataset.background === 'opaque' ? '1' : String(Number(alpha.toFixed(4))),
  );
  updateHalo();
}
$('listen_transparency').addEventListener('input', () => {
  // Opaque panels ignore the slider, so moving it asks for see-through panels again.
  if (document.body.dataset.background === 'opaque') {
    applyBackground('frosted');
    save('background_mode', 'frosted').catch(() => {});
  } else applyTransparency($('listen_transparency').value);
});
let contextImageSignature = '';
const contextImageCache = new Map();
function mountContextImage(figure, item, url) {
  const img = document.createElement('img');
  img.src = url;
  img.alt = item.title;
  img.tabIndex = 0;
  img.setAttribute('role', 'button');
  img.ondblclick = () => window.settingsTools?.openImage(item.id);
  img.onkeydown = (e) => {
    if (e.key === 'Enter') window.settingsTools?.openImage(item.id);
  };
  figure.prepend(img);
}
async function renderContextImages(images) {
  const signature = JSON.stringify(images);
  if (signature === contextImageSignature) return;
  contextImageSignature = signature;
  const keepIds = new Set(images.map((item) => item.id));
  for (const [id, url] of contextImageCache) {
    if (!keepIds.has(id)) {
      URL.revokeObjectURL(url);
      contextImageCache.delete(id);
    }
  }
  const host = $('context-images');
  host.replaceChildren();
  if (!images.length) {
    const empty = document.createElement('p');
    empty.textContent =
      language === 'zh'
        ? '暂无截图。添加后可在这里检查并移除。'
        : 'No screenshots. Add one to preview or remove it here.';
    host.append(empty);
  }
  for (const item of images) {
    const figure = document.createElement('figure'),
      caption = document.createElement('figcaption');
    caption.textContent = item.title;
    figure.appendChild(caption);
    host.appendChild(figure);
    const remove = document.createElement('button');
    remove.textContent = language === 'zh' ? '移除截图' : 'Remove screenshot';
    remove.onclick = () => command('remove_image', { id: item.id });
    figure.append(remove);
    const cached = contextImageCache.get(item.id);
    if (cached) {
      mountContextImage(figure, item, cached);
      continue;
    }
    try {
      const response = await fetch('/image/' + encodeURIComponent(item.id), { headers: { 'X-Listener-Token': token } });
      if (!response.ok) throw Error('Image unavailable');
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      if (contextImageSignature !== signature) {
        URL.revokeObjectURL(url);
        return;
      }
      contextImageCache.set(item.id, url);
      mountContextImage(figure, item, url);
    } catch {
      caption.textContent = item.title + ' — ' + (language === 'zh' ? '预览不可用' : 'Preview unavailable');
    }
  }
}

// Frameless windows resize from invisible targets on every edge and corner.
// Screen coordinates stay stable while the window grows under the pointer.
for (const edge of ['left', 'right', 'top', 'bottom', 'top-left', 'top-right', 'bottom-left', 'bottom-right']) {
  const target = document.createElement('div');
  target.className = 'window-resize-edge';
  target.dataset.resizeEdge = edge;
  target.setAttribute('aria-hidden', 'true');
  document.body.append(target);
}
function windowFrame() {
  const rects = [...document.querySelectorAll('.capsule,#settings,.workspace-rail,#listen>.glass:not(.drawer)')]
    .filter((el) => el.getClientRects().length)
    .map((el) => el.getBoundingClientRect());
  return {
    left: Math.min(...rects.map((r) => r.left)),
    right: Math.max(...rects.map((r) => r.right)),
    top: Math.min(...rects.map((r) => r.top)),
    bottom: Math.max(...rects.map((r) => r.bottom)),
  };
}
function placeWindowResizeTargets() {
  const r = windowFrame();
  if (!Number.isFinite(r.left)) return;
  for (const target of document.querySelectorAll('.window-resize-edge')) {
    const edge = target.dataset.resizeEdge,
      corner = edge.includes('-'),
      size = corner ? 12 : 7;
    const width = corner ? size : edge === 'top' || edge === 'bottom' ? Math.max(0, r.right - r.left - 34) : size;
    const height = corner ? size : edge === 'left' || edge === 'right' ? Math.max(0, r.bottom - r.top - 24) : size;
    let x = edge.includes('right') ? r.right - width : edge === 'top' || edge === 'bottom' ? r.left + 12 : r.left;
    // Classic panels have their own width grips; keep window edges in the outer gutter.
    // On Listen the panels' own width grips sit just outside, so these stay narrow.
    const side = document.body.dataset.view === 'listen' ? 4 : width;
    if (!corner) {
      if (edge === 'left') x = Math.max(0, r.left - side);
      if (edge === 'right') x = Math.min(innerWidth - room.right - side, r.right);
    }
    const y = edge.includes('bottom') ? r.bottom - height : edge === 'left' || edge === 'right' ? r.top + 12 : r.top;
    Object.assign(target.style, {
      left: x + 'px',
      top: y + 'px',
      right: 'auto',
      bottom: 'auto',
      width: (edge === 'left' || edge === 'right' ? side : width) + 'px',
      height: height + 'px',
    });
  }
}
let sizing = null;
function startWindowResize(event, edge, target = event.currentTarget) {
  if (event.button !== 0 || !window.pywebview?.api?.resize) return;
  const state = (sizing = {
    id: event.pointerId,
    edge,
    target,
    x: event.screenX,
    y: event.screenY,
    width: outerWidth,
    height: outerHeight,
    left: screenX,
    top: screenY,
    dx: 0,
    dy: 0,
    next: null,
    busy: false,
    finished: false,
    ready: !window.pywebview.api.bounds,
  });
  target.setPointerCapture(event.pointerId);
  event.preventDefault();
  if (!state.ready)
    window.pywebview.api
      .bounds()
      .then((rect) => {
        Object.assign(state, rect);
        state.ready = true;
        queueResize(state);
      })
      .catch(() => {
        state.ready = true;
        queueResize(state);
      });
}
function queueResize(state) {
  if (!state.ready) return;
  const left = state.edge.includes('left'),
    top = state.edge.includes('top');
  const width = Math.max(
    760 + room.left + room.right,
    Math.min(10000, state.width + (left ? -state.dx : state.edge.includes('right') ? state.dx : 0)),
  );
  const height = Math.max(
    560 + room.top + room.bottom,
    Math.min(10000, state.height + (top ? -state.dy : state.edge.includes('bottom') ? state.dy : 0)),
  );
  state.next =
    left || top
      ? [width, height, state.left + (left ? state.width - width : 0), state.top + (top ? state.height - height : 0)]
      : [width, height];
  requestAnimationFrame(() => flushResize(state));
}
function flushResize(state = sizing) {
  if (!state || state.busy || !state.next) return;
  const next = state.next;
  state.next = null;
  state.busy = true;
  window.pywebview.api
    .resize(...next)
    .catch(() => {})
    .finally(() => {
      state.busy = false;
      if (state.next) requestAnimationFrame(() => flushResize(state));
      else if (state.finished && sizing === state) sizing = null;
    });
}
for (const target of document.querySelectorAll('.window-resize-edge'))
  target.addEventListener('pointerdown', (event) => startWindowResize(event, target.dataset.resizeEdge));
addEventListener('pointermove', (event) => {
  if (sizing?.id !== event.pointerId || sizing.finished) return;
  sizing.dx = event.screenX - sizing.x;
  sizing.dy = event.screenY - sizing.y;
  queueResize(sizing);
});
function stopResize(event) {
  if (sizing?.id !== event.pointerId || sizing.finished) return;
  const state = sizing;
  state.finished = true;
  flushResize(state);
  if (state.target.hasPointerCapture(event.pointerId)) state.target.releasePointerCapture(event.pointerId);
}
for (const name of ['pointerup', 'pointercancel', 'lostpointercapture']) addEventListener(name, stopResize);

// Reading text size for the live transcript and the AI answer.
const FONT_MIN = 12,
  FONT_MAX = 40;
function applyFont(key, value) {
  const size = Math.max(FONT_MIN, Math.min(FONT_MAX, Number(value) || 21));
  document.documentElement.style.setProperty(
    key === 'transcript_font_size' ? '--transcript-size' : '--answer-size',
    size + 'px',
  );
  return size;
}
document.querySelectorAll('[data-font]').forEach(
  (el) =>
    (el.onclick = () => {
      const key = el.dataset.font,
        now = Number(pending.get(key) ?? current?.options?.[key]) || 21;
      const size = applyFont(key, now + Number(el.dataset.step));
      save(key, String(size));
    }),
);

// Drag bars between the toolbar, transcript and answer panels, plus side grips
// that set each panel's width on its own (each stays centered).
// Layout is "toolbar,transcript,toolbarWidth,transcriptWidth,answerWidth" in px;
// 0 keeps that dimension at its default size.
const listenPage = $('listen'),
  toolbar = document.querySelector('.listen-toolbar'),
  transcriptPanel = document.querySelector('.transcript-panel');
const answerPanel = document.querySelector('.answer-panel'),
  panels = [toolbar, transcriptPanel, answerPanel];
const ANSWER_MIN = 150,
  TOOLBAR_RANGE = [56, 200],
  TRANSCRIPT_MIN = 100,
  WIDTH_MIN = 560;
let layout = [0, 0, 0, 0, 0],
  splitting = null;
const sideGrips = panels.flatMap((panel, index) =>
  ['left', 'right'].map((edge) => {
    const grip = document.createElement('div');
    grip.className = 'side-grip';
    grip.dataset.edge = edge;
    grip.dataset.panel = String(index);
    grip.tabIndex = 0;
    grip.setAttribute('role', 'separator');
    grip.setAttribute('aria-orientation', 'vertical');
    grip.setAttribute('aria-label', 'Resize width');
    grip.title = t('Drag to resize · double-click to reset');
    document.body.appendChild(grip);
    return grip;
  }),
);
function placeSideGrips() {
  const visible = document.body.dataset.view === 'listen' && !listenPage.hidden;
  for (const grip of sideGrips) {
    grip.hidden = !visible;
    if (!visible) continue;
    const r = panels[grip.dataset.panel].getBoundingClientRect();
    grip.style.top = r.top + 'px';
    grip.style.height = r.height + 'px';
    grip.style.left = (grip.dataset.edge === 'left' ? r.left - 16 : r.right + 4) + 'px';
  }
  scheduleShape();
}
function rowNeed(el) {
  // Width a flex row needs to show every visible child at its current size.
  const cs = getComputedStyle(el),
    kids = [...el.children].filter((k) => k.getClientRects().length);
  const inner = kids.reduce(
    (sum, k) => sum + (k.classList.contains('inline') ? rowNeed(k) : k.getBoundingClientRect().width),
    0,
  );
  return (
    inner +
    (parseFloat(cs.columnGap) || 0) * Math.max(0, kids.length - 1) +
    parseFloat(cs.paddingLeft) +
    parseFloat(cs.paddingRight) +
    parseFloat(cs.borderLeftWidth) +
    parseFloat(cs.borderRightWidth)
  );
}
function toolbarNeed() {
  return rowNeed(toolbar);
}
function applyLayout(...values) {
  const v = [...values, 0, 0, 0, 0, 0].slice(0, 5).map((x) => Math.round(Number(x) || 0));
  const maxWidth = listenPage.clientWidth;
  panels.forEach((panel, i) => {
    const w = v[2 + i];
    if (w) {
      v[2 + i] = Math.max(WIDTH_MIN, Math.min(maxWidth, w));
      panel.style.width = v[2 + i] + 'px';
      panel.style.alignSelf = 'center';
    } else {
      panel.style.width = '';
      panel.style.alignSelf = '';
    }
  });
  // The toolbar's buttons collapse to icons as it narrows, but past that point
  // they would overlap. Grow it back to what its buttons need at this width.
  if (v[2]) {
    const need = Math.ceil(toolbarNeed());
    if (need > v[2]) {
      v[2] = Math.min(maxWidth, need);
      toolbar.style.width = v[2] + 'px';
    }
  }
  if (v[0]) {
    v[0] = Math.max(TOOLBAR_RANGE[0], Math.min(TOOLBAR_RANGE[1], v[0]));
    toolbar.style.minHeight = toolbar.style.height = v[0] + 'px';
  } else toolbar.style.minHeight = toolbar.style.height = '';
  if (v[1]) {
    const splitters = [...listenPage.querySelectorAll(':scope>.splitter')].reduce(
      (sum, el) => sum + el.offsetHeight,
      0,
    );
    const room = listenPage.clientHeight - toolbar.offsetHeight - splitters - ANSWER_MIN;
    v[1] = Math.max(TRANSCRIPT_MIN, Math.min(Math.max(TRANSCRIPT_MIN, room), v[1]));
    transcriptPanel.style.flex = '0 0 ' + v[1] + 'px';
  } else transcriptPanel.style.flex = '';
  layout = v;
  placeSideGrips();
  return layout;
}
function saveLayout() {
  save('listen_layout', layout.some(Boolean) ? layout.join(',') : '');
}
function startSplit(el, event) {
  if (event.button !== 0) return;
  const panel = el.dataset.panel;
  splitting = {
    id: event.pointerId,
    x: event.clientX,
    y: event.clientY,
    heights: [toolbar.offsetHeight, transcriptPanel.offsetHeight],
    width: panel === undefined ? 0 : panels[panel].offsetWidth,
  };
  el.setPointerCapture(event.pointerId);
  el.classList.add('dragging');
  event.preventDefault();
}
function moveSplit(el, dx, dy, start) {
  const next = [...layout];
  if (el.dataset.edge) {
    // A centered panel grows on both sides, so one edge moves twice as far.
    next[2 + Number(el.dataset.panel)] = start.width + (el.dataset.edge === 'right' ? dx : -dx) * 2;
  } else if (el.dataset.split === 'toolbar') {
    next[0] = start.heights[0] + dy;
    next[1] = start.heights[1] - dy;
  } else next[1] = start.heights[1] + dy;
  applyLayout(...next);
}
function stopSplit(el, event) {
  if (splitting?.id !== event.pointerId) return;
  splitting = null;
  el.classList.remove('dragging');
  if (el.hasPointerCapture(event.pointerId)) el.releasePointerCapture(event.pointerId);
  saveLayout();
}
const now = (el) => ({
  heights: [toolbar.offsetHeight, transcriptPanel.offsetHeight],
  width: el.dataset.panel === undefined ? 0 : panels[el.dataset.panel].offsetWidth,
});
for (const el of [...document.querySelectorAll('.splitter'), ...sideGrips]) {
  el.addEventListener('pointerdown', (event) => startSplit(el, event));
  el.addEventListener('pointermove', (event) => {
    if (splitting?.id !== event.pointerId) return;
    moveSplit(el, event.clientX - splitting.x, event.clientY - splitting.y, splitting);
  });
  for (const name of ['pointerup', 'pointercancel', 'lostpointercapture'])
    el.addEventListener(name, (event) => stopSplit(el, event));
  el.addEventListener('keydown', (event) => {
    const step = (el.dataset.edge ? { ArrowLeft: -10, ArrowRight: 10 } : { ArrowUp: -10, ArrowDown: 10 })[event.key];
    if (!step) return;
    event.preventDefault();
    if (el.dataset.edge) moveSplit(el, el.dataset.edge === 'right' ? step / 2 : -step / 2, 0, now(el));
    else moveSplit(el, 0, step, now(el));
    saveLayout();
  });
  // Double-click a side grip to reset that panel's width; a bar resets the heights.
  el.addEventListener('dblclick', () => {
    const next = [...layout];
    if (el.dataset.edge) next[2 + Number(el.dataset.panel)] = 0;
    else next[0] = next[1] = 0;
    applyLayout(...next);
    saveLayout();
  });
}
addEventListener('resize', () => applyLayout(...layout));
new ResizeObserver(placeSideGrips).observe(listenPage);
// Runs before the next paint, so Listen opens at its saved sizes instead of
// jumping to them on the first state update.
new MutationObserver(() => {
  if (current?.options) renderReadingLayout(current.options);
  placeSideGrips();
}).observe(document.body, { attributes: true, attributeFilter: ['data-view'] });
function renderReadingLayout(options) {
  for (const key of ['transcript_font_size', 'answer_font_size']) if (!pending.has(key)) applyFont(key, options[key]);
  if (splitting || pending.has('listen_layout') || document.body.dataset.view !== 'listen') return;
  let saved = String(options.listen_layout || '')
    .split(',')
    .map(Number);
  // Older saves used one shared width for all three panels.
  if (saved.length === 3) saved = [saved[0], saved[1], saved[2], saved[2], saved[2]];
  while (saved.length < 5) saved.push(0);
  if (saved.join(',') !== layout.join(',')) applyLayout(...saved);
}

// Listening text and panel colors. The outline behind text uses the opposite
// brightness of the text and grows as panels become more see-through.
const COLOR_DEFAULTS = { listen_text_color: '#ffffff', listen_panel_color: '#18181b' };
const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
function applyColor(id, value) {
  const hex = /^#[0-9a-f]{6}$/i.test(value || '') ? value.toLowerCase() : COLOR_DEFAULTS[id];
  $(id).value = hex;
  const root = document.documentElement.style;
  if (id === 'listen_text_color') root.setProperty('--listen-text', hex);
  else root.setProperty('--listen-rgb', hexRgb(hex).join(','));
  updateHalo();
}
function updateHalo() {
  const [r, g, b] = hexRgb($('listen_text_color').value || '#ffffff');
  const light = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 > 0.5;
  const see = 1 - (Number(getComputedStyle(document.documentElement).getPropertyValue('--listen-alpha')) || 0.88);
  const strength = (0.25 + 0.65 * Math.min(1, see * 1.3)).toFixed(2);
  const halo = light ? `rgba(0,0,0,${strength})` : `rgba(255,255,255,${strength})`;
  document.documentElement.style.setProperty('--listen-halo', halo);
  // Control outline: contrasts with the text color, absent at the default transparency.
  const edge = Math.max(0, Math.min(0.85, (see - 0.15) * 1.5)).toFixed(2);
  const outline = `drop-shadow(0 0 1px ${light ? `rgba(24,24,27,${edge})` : `rgba(250,250,250,${edge})`})`;
  document.documentElement.style.setProperty('--listen-control-outline', edge > 0 ? `${outline} ${outline}` : 'none');
  document.body.dataset.seeThrough = see > 0.5 ? '1' : '0';
  // The outline is optional: off by default.
  document.documentElement.style.setProperty(
    '--listen-shadow',
    document.body.dataset.textOutline === '1' ? `0 0 1px ${halo},0 0 2px ${halo},0 0 7px ${halo}` : 'none',
  );
}
// Bold text and text outline switches.
const TOGGLES = ['listen_text_bold', 'listen_text_outline'];
function applyToggle(id, value) {
  const on = value === '1';
  document.body.dataset[id === 'listen_text_bold' ? 'textBold' : 'textOutline'] = on ? '1' : '0';
  const button = document.querySelector(`[data-toggle="${id}"]`);
  button.setAttribute('role', 'switch');
  button.setAttribute('aria-checked', String(on));
  button.dataset.state = t(on ? 'On' : 'Off');
  if (id === 'listen_text_outline') updateHalo();
}
// Context has its own transparency; it starts solid because it covers reading text.
function applyContextTransparency(value) {
  const amount = Math.max(0, Math.min(99, Number(value) || 0));
  $('context_transparency').value = amount;
  $('context-transparency-value').textContent = amount + '%';
  document.documentElement.style.setProperty('--context-alpha', String(1 - amount / 100));
  document.body.dataset.contextClear = amount ? '1' : '0';
}
$('context_transparency').addEventListener('input', (event) => applyContextTransparency(event.target.value));
$('context_transparency').addEventListener('change', (event) =>
  save('context_transparency', event.target.value).catch(() => {}),
);
// Lock size: the window and its panels keep their size; moving still works.
function applyLock(on) {
  document.body.dataset.lockSize = on ? '1' : '0';
  $('lock-size').setAttribute('aria-checked', String(on));
  $('lock-size').dataset.state = t(on ? 'On' : 'Off');
  scheduleShape();
}
$('lock-size').onclick = () => {
  const on = document.body.dataset.lockSize !== '1';
  applyLock(on);
  save('lock_size', on ? '1' : '0').catch(() => {});
};
document.querySelectorAll('[data-toggle]').forEach(
  (el) =>
    (el.onclick = () => {
      const id = el.dataset.toggle,
        value = document.body.dataset[id === 'listen_text_bold' ? 'textBold' : 'textOutline'] === '1' ? '0' : '1';
      applyToggle(id, value);
      save(id, value);
    }),
);
for (const id of ['listen_text_color', 'listen_panel_color'])
  $(id).addEventListener('input', () => applyColor(id, $(id).value));
// Double-click a color swatch to restore its default.
for (const id of ['listen_text_color', 'listen_panel_color'])
  $(id)
    .closest('label')
    .addEventListener('dblclick', (event) => {
      event.preventDefault();
      applyColor(id, COLOR_DEFAULTS[id]);
      save(id, COLOR_DEFAULTS[id]);
    });

// Layout presets. A preset holds every Listen-page look setting; keys it
// leaves out fall back to the defaults, so "Default" doubles as a full reset.
const LAYOUT_DEFAULTS = {
  listen_transparency: '12',
  transcript_font_size: '21',
  answer_font_size: '21',
  listen_layout: '',
  listen_text_color: '#ffffff',
  listen_panel_color: '#18181b',
  listen_text_bold: '0',
  listen_text_outline: '0',
};
const BUILTIN_PRESETS = [
  { name: 'Default', values: {} },
  {
    name: 'Compact',
    values: {
      listen_transparency: '25',
      transcript_font_size: '16',
      answer_font_size: '16',
      listen_layout: '56,140,0,0,0',
    },
  },
  {
    name: 'Large text',
    values: { listen_transparency: '8', transcript_font_size: '28', answer_font_size: '30', listen_text_bold: '1' },
  },
];
const MAX_PRESETS = 5;
var presetSignature = '';
function userPresets(raw = current?.options?.listen_presets) {
  if (pending.has('listen_presets')) raw = pending.get('listen_presets');
  try {
    const list = JSON.parse(raw || '[]');
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}
function currentLook() {
  const size = (name) => String(parseInt(getComputedStyle(document.documentElement).getPropertyValue(name)) || 21);
  return {
    listen_transparency: String($('listen_transparency').value),
    transcript_font_size: size('--transcript-size'),
    answer_font_size: size('--answer-size'),
    listen_layout: layout.some(Boolean) ? layout.join(',') : '',
    listen_text_color: $('listen_text_color').value,
    listen_panel_color: $('listen_panel_color').value,
    listen_text_bold: document.body.dataset.textBold === '1' ? '1' : '0',
    listen_text_outline: document.body.dataset.textOutline === '1' ? '1' : '0',
  };
}
async function applyLook(values) {
  const look = { ...LAYOUT_DEFAULTS, ...values };
  applyTransparency(look.listen_transparency);
  applyColor('listen_text_color', look.listen_text_color);
  applyColor('listen_panel_color', look.listen_panel_color);
  for (const id of TOGGLES) applyToggle(id, look[id]);
  for (const key of ['transcript_font_size', 'answer_font_size']) applyFont(key, look[key]);
  const sizes = String(look.listen_layout || '')
    .split(',')
    .map(Number);
  applyLayout(...(sizes.length === 3 ? [sizes[0], sizes[1], sizes[2], sizes[2], sizes[2]] : sizes));
  await saveAll(look);
}
function savePresets(list) {
  return save('listen_presets', list.length ? JSON.stringify(list) : '');
}
function renderPresets(raw) {
  const list = userPresets(raw),
    signature = JSON.stringify([list, language]);
  if (signature === presetSignature) return;
  presetSignature = signature;
  const rows = [...BUILTIN_PRESETS.map((p) => ({ ...p, builtin: true })), ...list].map((preset) => {
    const row = document.createElement('div');
    row.className = 'preset-row';
    const use = document.createElement('button');
    use.className = 'preset-apply';
    use.type = 'button';
    use.textContent = preset.builtin ? t(preset.name) : preset.name;
    use.dataset.preset = preset.name;
    use.onclick = () => {
      applyLook(preset.values);
      toggleMenu(null);
    };
    row.appendChild(use);
    if (!preset.builtin) {
      const remove = document.createElement('button');
      remove.className = 'preset-delete';
      remove.type = 'button';
      remove.textContent = '×';
      remove.title = t('Delete preset') + ' · ' + preset.name;
      remove.setAttribute('aria-label', remove.title);
      remove.onclick = () => {
        savePresets(userPresets().filter((p) => p.name !== preset.name));
        presetSignature = '';
        renderPresets();
      };
      row.appendChild(remove);
    }
    return row;
  });
  $('preset-list').replaceChildren(...rows);
}
$('preset-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const name = $('preset-name').value.trim();
  if (!name) return $('preset-name').focus();
  const zh = language === 'zh',
    key = name.toLocaleLowerCase();
  if (BUILTIN_PRESETS.some((p) => [p.name, t(p.name)].some((n) => n.toLocaleLowerCase() === key))) {
    notice(zh ? '这个名称已被内置预设使用。' : 'That name is used by a built-in preset.');
    return;
  }
  const list = userPresets(),
    others = list.filter((p) => p.name.toLocaleLowerCase() !== key);
  if (others.length >= MAX_PRESETS) {
    notice(
      zh
        ? `最多保存 ${MAX_PRESETS} 个预设，请先删除一个。`
        : `You can save up to ${MAX_PRESETS} presets. Delete one first.`,
    );
    return;
  }
  // Saving under an existing name replaces that preset.
  const next = list.some((p) => p.name.toLocaleLowerCase() === key)
    ? list.map((p) => (p.name.toLocaleLowerCase() === key ? { name, values: currentLook() } : p))
    : [...list, { name, values: currentLook() }];
  $('preset-name').value = '';
  await savePresets(next);
  presetSignature = '';
  renderPresets();
  notice(zh ? `已保存布局预设“${name}”。` : `Saved layout preset “${name}”.`);
});
$('layout-reset').onclick = () => {
  applyLook({});
  toggleMenu(null);
};
