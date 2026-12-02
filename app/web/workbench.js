/* Dual-track presentation. Reparent live controls; keep their handlers and drafts. */
(() => {
  const enabled = () => document.body.dataset.theme === 'workbench';
  Object.assign(translations, {
    'Listening frost': '背景模糊',
    'This session': '本次会话',
    'When to answer': '回答时机',
    'Text size': '字号',
    Transcript: '转录',
    'Capture full screen': '截取整个屏幕',
    Stop: '停止',
    'Follow theme colors': '监听配色跟随主题',
    'Models & connections': '模型与连接',
    'Interface settings': '界面设置',
    'Usage & diagnostics': '用量与检测',
    'Style & language': '风格与语言',
    'Desktop effects': '桌面效果',
    'Text & colors': '文字与配色',
    'Start with a template, then edit the prompt for this session.': '选择模板后可继续编辑提示词，应用后用于本次会话。',
    'Context & scenes': '上下文与场景',
    'Notes & reference': '资料与参考',
    'Prompt templates': '提示词模板',
    Scenes: '场景',
    'Template library': '模板库',
    'All answers': '全部回答',
    'Back to live': '回到实时',
    'Return to listening': '返回监听',
    'Settings apply as you change them. Context drafts and shortcuts have their own Apply button.':
      '普通设置修改后即时保存；上下文草稿和快捷键需单独应用。',
    'No answer yet. Request an answer when you are ready.': '暂无回答，准备好后点击“回答”。',
    'No transcript yet. Start transcription to listen.': '暂无转录，点击“开始转录”进行监听。',
  });
  const make = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls || '';
    if (text) {
      el.dataset.i = text;
      el.textContent = t(text);
    }
    return el;
  };
  const appearanceControls = [];
  for (const [container, prefix] of [
    [document.querySelector('.appearance-controls'), 'settings'],
    [$('layout-menu'), 'live'],
  ]) {
    const group = make('div', 'frost-controls'),
      label = make('label'),
      title = make('span', '', 'Listening frost');
    const slider = document.createElement('input');
    slider.type = 'range';
    slider.min = '0';
    slider.max = '100';
    slider.step = '1';
    slider.id = prefix + '-listen-frost';
    title.id = slider.id + '-label';
    slider.setAttribute('aria-labelledby', title.id);
    const value = make('output');
    value.htmlFor = slider.id;
    label.append(title, slider, value);
    const colors = make('label', 'theme-colors'),
      check = document.createElement('input');
    check.type = 'checkbox';
    check.id = prefix + '-theme-colors';
    colors.append(check, make('span', '', 'Follow theme colors'));
    group.append(label, colors);
    container.append(group);
    appearanceControls.push({ slider, value, check });
    slider.oninput = () => {
      applyFrost(slider.value);
      pending.set('listen_frost', slider.value);
    };
    slider.onchange = () => save('listen_frost', slider.value);
    check.onchange = () => {
      pending.set('listen_theme_colors', check.checked ? '1' : '0');
      save('listen_theme_colors', check.checked ? '1' : '0');
      for (const id of ['listen_text_color', 'listen_panel_color']) applyColor(id, current?.options?.[id]);
      syncAppearance(current);
    };
  }
  function applyFrost(raw) {
    const amount = Math.max(0, Math.min(100, Number(raw) || 0));
    // Desktop blur is composed below the WebView by Windows, never simulated in CSS.
    for (const { slider, value } of appearanceControls) {
      slider.value = amount;
      value.value = amount + '%';
    }
    scheduleShape();
  }
  function syncAppearance(s) {
    applyFrost(pending.get('listen_frost') ?? s?.options?.listen_frost ?? 35);
    for (const { check } of appearanceControls)
      check.checked = (pending.get('listen_theme_colors') ?? s?.options?.listen_theme_colors ?? '1') === '1';
  }
  const appearance = make('section', 'card');
  appearance.id = 'interface-settings';
  appearance.append(make('h2', '', 'Interface settings'), document.querySelector('.appearance-controls'));
  $('usage-settings').before(appearance);
  const languageLabel = make('label');
  $('language').before(languageLabel);
  languageLabel.append(make('span', '', 'Interface language'), $('language'));
  const appearanceNav = make('button', 'side', 'Interface settings');
  appearanceNav.dataset.section = appearance.id;
  appearanceNav.dataset.icon = 'palette';
  document.querySelector('[data-section="usage-settings"]').before(appearanceNav);
  appearanceNav.onclick = () => {
    if (!enabled()) appearance.scrollIntoView({ behavior: 'smooth' });
  };
  const sections = {
    models: 'Models & connections',
    audio: 'Audio & transcription',
    'meeting-settings': 'Meeting assistance',
    context: 'Context & scenes',
    preferences: 'Session preferences',
    shortcuts: 'Global shortcuts',
    'interface-settings': 'Interface settings',
    'usage-settings': 'Usage & diagnostics',
  };
  let section = 'models',
    selected = 'all',
    tabsSignature = '',
    presetSignature = '',
    contextDocked = false;
  const homes = new Map();
  function move(el, parent) {
    if (!homes.has(el)) {
      const marker = document.createComment('control home');
      el.before(marker);
      homes.set(el, marker);
    }
    parent.append(el);
  }
  function restore(el) {
    const marker = homes.get(el);
    if (marker) marker.after(el);
  }
  const listeningControls = make('div', 'interface-listening-controls');
  appearance.append(listeningControls);
  const appearanceItems = [
    document.querySelector('.transparency-control'),
    document.querySelector('#layout-menu .color-row'),
    ...document.querySelectorAll('#layout-menu [data-toggle]'),
  ];
  const appearanceGroup = (title) => {
    const group = make('section', 'interface-group'),
      heading = make('div', 'interface-group-heading');
    heading.append(make('h3', '', title));
    group.append(heading);
    appearance.append(group);
    return group;
  };
  const styleGroup = appearanceGroup('Style & language');
  styleGroup.append(document.querySelector('.appearance-controls'));
  const effectsGroup = appearanceGroup('Desktop effects');
  const effectsFields = make('div', 'interface-effects');
  effectsGroup.append(effectsFields);
  const frostSettings = $('settings-listen-frost').closest('.frost-controls');
  effectsFields.append($('settings-listen-frost').closest('label'));
  const colorGroup = appearanceGroup('Text & colors');
  colorGroup.classList.add('interface-colors');
  colorGroup.append($('settings-theme-colors').closest('label'), listeningControls);
  frostSettings.remove();
  const contextMain = make('div', 'workbench-context-main'),
    shelf = make('div', 'workbench-context-shelf');
  const templateBar = make('div', 'workbench-template-bar');
  templateBar.append(
    make('h3', '', 'Template library'),
    make('p', '', 'Start with a template, then edit the prompt for this session.'),
  );
  $('context').append(templateBar, contextMain, shelf);
  const presets = make('div', 'workbench-presets');
  templateBar.append(presets);
  const library = $('prompt-template').closest('.prompt-library');
  const scenes = $('scene-picker').closest('.context-section');
  const memory = $('context-history').closest('.context-memory');
  const shelfTitles = new Map([
    [library.querySelector('summary'), 'Prompt templates'],
    [scenes.querySelector('summary'), 'Scenes'],
  ]);
  function titleShelf(docked) {
    for (const [summary, short] of shelfTitles) {
      summary.dataset.dockedOriginal ??= summary.dataset.i;
      summary.dataset.i = docked ? short : summary.dataset.dockedOriginal;
      summary.textContent = t(summary.dataset.i);
    }
  }
  // Settings shows the template chips, so the chips drive the hidden scenario picker.
  const settingsSourceTools = $('context').querySelector(':scope > .inline');
  const settingsSaveContext = $('context').querySelector('[data-action="save_context"]');
  const disclosureStates = new Map();
  const returnButton = make('button', 'quiet workbench-return', 'Return to listening');
  returnButton.onclick = () => view('listen');
  $('prepare').before(returnButton);
  const hint = make(
    'p',
    'workbench-save-note',
    'Settings apply as you change them. Context drafts and shortcuts have their own Apply button.',
  );
  $('settings-footer').before(hint);
  const contextApplyBar = document.querySelector('.context-settings-save');
  const captionHome = document.createComment('caption settings home');
  $('caption-model-settings').before(captionHome);
  const workbenchTabs = make('div', 'workbench-tabs');
  workbenchTabs.setAttribute('role', 'tablist');
  workbenchTabs.setAttribute('aria-label', 'Answer tasks');
  const output = make('div', 'reading answer');
  output.id = 'workbench-output';
  output.tabIndex = 0;
  output.setAttribute('role', 'tabpanel');
  const taskInfo = make('div', 'workbench-task-info');
  const cancel = make('button', 'quiet', 'Stop');
  cancel.onclick = () => command('cancel_job', { id: Number(selected) }).catch(() => {});
  const taskLabel = make('span');
  taskInfo.append(taskLabel, cancel);
  document.querySelector('.answer-panel .reading-heading').after(workbenchTabs, taskInfo);
  $('output').after(output);
  // Listen screen: the bar keeps what is used mid-meeting; set-once controls live in the two menus.
  const sessionGroup = make('div', 'menu-group menu-session');
  const modeLabel = make('label', 'language-control');
  modeLabel.append(make('span', '', 'When to answer'));
  sessionGroup.append(make('h3', '', 'This session'));
  $('more-menu').prepend(sessionGroup);
  const sizeGroup = make('div', 'menu-group menu-sizes');
  sizeGroup.append(make('h3', '', 'Text size'));
  const sizeRows = {};
  for (const [key, text] of [
    ['transcript_font_size', 'Transcript'],
    ['answer_font_size', 'Answer'],
  ]) {
    sizeRows[key] = make('div', 'size-row');
    sizeRows[key].append(make('span', '', text));
    sizeGroup.append(sizeRows[key]);
  }
  $('layout-menu').prepend(sizeGroup);
  const captureAll = document.querySelector('.listen-toolbar [data-action="capture_screen"]');
  const languageControls = [...document.querySelectorAll('.transcript-panel .language-control')];
  const fontSteps = [...document.querySelectorAll('.reading-heading .font-step')];
  function arrangeListen() {
    const on = enabled();
    const place = (el, parent, before) => {
      if (!on) return restore(el);
      move(el, parent);
      if (before) before.before(el);
    };
    for (const el of languageControls) place(el, sessionGroup);
    place($('live-mode'), modeLabel);
    place(modeLabel, sessionGroup);
    place(captureAll, sessionGroup);
    for (const button of fontSteps) place(button, sizeRows[button.dataset.font]);
    place($('text-answer-toggle'), $('context-toggle').parentElement, $('context-toggle'));
    place($('model-badge'), document.querySelector('.answer-panel .reading-heading'));
    if (on) {
      captureAll.dataset.originalLabel ??= captureAll.dataset.i;
      captureAll.dataset.i = 'Capture full screen';
      captureAll.textContent = t(captureAll.dataset.i);
    }
    sessionGroup.hidden = sizeGroup.hidden = !on;
  }
  const liveButton = make('button', 'workbench-back-live', 'Back to live');
  liveButton.onclick = () => {
    $('transcript').scrollTop = $('transcript').scrollHeight;
    liveButton.hidden = true;
  };
  $('transcript').after(liveButton);
  const updateFollow = () => {
    liveButton.hidden = $('transcript').scrollHeight - $('transcript').scrollTop - $('transcript').clientHeight < 60;
  };
  $('transcript').addEventListener('scroll', updateFollow, { passive: true });

  function selectSection(id) {
    if (!sections[id]) return;
    section = id;
    document.querySelectorAll('[data-section]').forEach((button) => {
      const active = button.dataset.section === id;
      button.classList.toggle('active', active);
      if (active) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    });
    for (const key of Object.keys(sections)) $(key).classList.toggle('workbench-section-active', key === id);
    if (enabled()) {
      const heading = document.querySelector('.intro h1');
      heading.dataset.i = sections[id];
      heading.textContent = t(sections[id]);
      // A section whose own heading repeats the page title shows the title once.
      const own = $(id).querySelector(':scope > h2');
      if (own) own.classList.toggle('repeats-title', own.textContent.trim() === heading.textContent.trim());
      document.querySelector('.settings-content').scrollTop = 0;
      if (id === 'preferences') document.querySelector('#preferences details').open = true;
      if (id === 'context') move(contextApplyBar, $('settings-footer'));
      else contextMain.append(contextApplyBar);
    }
    scheduleShape();
  }
  // Capture only the new theme's navigation, leaving legacy themes untouched.
  document.addEventListener(
    'click',
    (event) => {
      if (!enabled()) return;
      const nav = event.target.closest('[data-section],button[data-action="hotkeys"]');
      if (!nav) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if (nav.dataset.action === 'hotkeys') {
        toggleMenu(null);
        view('settings');
      }
      selectSection(nav.dataset.section || 'shortcuts');
    },
    true,
  );
  function syncContext() {
    for (const el of appearanceItems) {
      if (document.body.dataset.view === 'settings')
        move(el, el.classList.contains('transparency-control') ? effectsFields : listeningControls);
      else if (enabled() && el.classList.contains('transparency-control')) {
        move(el, sizeGroup);
      } else restore(el);
    }
    const dock = enabled() && document.body.dataset.view === 'settings';
    if (dock !== contextDocked) {
      contextDocked = dock;
      if (dock) {
        for (const el of [library, scenes]) disclosureStates.set(el, el.open);
        move(library, shelf);
        move(scenes, shelf);
        move(memory, contextMain);
        library.open = true;
        scenes.open = true;
        titleShelf(true);
      } else {
        restore(library);
        restore(scenes);
        restore(memory);
        titleShelf(false);
        for (const [el, open] of disclosureStates) el.open = open;
        disclosureStates.clear();
      }
    }
    scheduleShape();
  }
  function themeChanged() {
    arrangeListen();
    if (enabled()) {
      for (const child of [...$('context').children])
        if (child !== contextMain && child !== shelf && child !== templateBar) move(child, contextMain);
      const notesEditor = document.querySelector('#context .notes-editor');
      notesEditor.open = true;
      // Prompt, then the material it draws on, then the tools that add more material.
      const notesTitle = notesEditor.querySelector('summary');
      notesTitle.dataset.originalLabel ??= notesTitle.dataset.i;
      notesTitle.dataset.i = 'Notes & reference';
      notesTitle.textContent = t(notesTitle.dataset.i);
      notesEditor.after(settingsSourceTools);
      move(settingsSaveContext, contextApplyBar);
      contextApplyBar.querySelector('button').after(settingsSaveContext);
      $('models').append($('caption-model-settings'));
      for (const [key, text] of Object.entries(sections)) {
        const nav = document.querySelector(`[data-section="${key}"]`);
        if (nav) {
          nav.dataset.originalLabel ??= nav.dataset.i;
          nav.dataset.i = text;
          nav.textContent = t(text);
        }
      }
    } else {
      restore(settingsSaveContext);
      restore(contextApplyBar);
      for (const child of [...contextMain.children]) restore(child);
      captionHome.after($('caption-model-settings'));
      document.querySelectorAll('[data-original-label]').forEach((el) => {
        el.dataset.i = el.dataset.originalLabel;
        el.textContent = t(el.dataset.i);
      });
      const heading = document.querySelector('.intro h1');
      heading.dataset.i = 'Set up your session';
      heading.textContent = t(heading.dataset.i);
    }
    syncContext();
    selectSection(section);
    tabsSignature = '';
    if (current) render(current);
  }
  function selectTask(id) {
    selected = id;
    tabsSignature = '';
    output._mdSource = null;
    output.scrollTop = 0;
    if (id !== 'all' && [...$('meeting-answer').options].some((o) => o.value === id)) $('meeting-answer').value = id;
    render(current);
  }
  workbenchTabs.addEventListener('keydown', (event) => {
    const steps = { ArrowLeft: -1, ArrowRight: 1, Home: 0, End: 0 };
    if (!(event.key in steps)) return;
    const buttons = [...workbenchTabs.children],
      index = buttons.indexOf(document.activeElement);
    if (index < 0) return;
    event.preventDefault();
    const next =
      event.key === 'Home'
        ? 0
        : event.key === 'End'
          ? buttons.length - 1
          : (index + steps[event.key] + buttons.length) % buttons.length;
    buttons[next].click();
    buttons[next].focus();
  });
  function render(s) {
    syncAppearance(s);
    if (!enabled() || !s) return;
    const jobs = s.jobs || [];
    if (selected !== 'all' && !jobs.some((j) => String(j.id) === selected)) {
      selected = 'all';
      tabsSignature = '';
    }
    const signature = JSON.stringify([language, selected, jobs.map((j) => [j.id, j.done, j.completed, j.state])]);
    if (signature !== tabsSignature) {
      tabsSignature = signature;
      const items = [
        ['all', t('All answers')],
        ...jobs.map((j) => [
          String(j.id),
          (language === 'zh' ? '回答 ' : 'Answer ') +
            j.id +
            ' · ' +
            (j.done
              ? j.completed
                ? language === 'zh'
                  ? '完成'
                  : 'Done'
                : language === 'zh'
                  ? '已结束'
                  : 'Ended'
              : language === 'zh'
                ? '进行中'
                : 'Running'),
        ]),
      ];
      workbenchTabs.dataset.single = items.length < 3 ? '1' : '0';
      workbenchTabs.replaceChildren(
        ...items.map(([id, text]) => {
          const button = make('button');
          button.textContent = text;
          button.id = 'answer-tab-' + id;
          button.setAttribute('role', 'tab');
          button.setAttribute('aria-selected', String(id === selected));
          button.setAttribute('aria-controls', output.id);
          button.tabIndex = id === selected ? 0 : -1;
          button.onclick = () => selectTask(id);
          return button;
        }),
      );
      output.setAttribute('aria-labelledby', 'answer-tab-' + selected);
    }
    const job = jobs.find((j) => String(j.id) === selected);
    taskLabel.textContent = job ? [job.provider, job.model, job.state].filter(Boolean).join(' · ') : '';
    taskInfo.hidden = !job;
    cancel.hidden = !job || job.done;
    cancel.textContent = language === 'zh' ? '取消此任务' : 'Cancel this task';
    const text = job?.span ? s.output.slice(job.span[0], job.span[1]) : s.output;
    textStream(output.id, text || '');
    output.dataset.empty = t('No answer yet. Request an answer when you are ready.');
    $('transcript').dataset.empty = t('No transcript yet. Start transcription to listen.');
    const signaturePresets = JSON.stringify([s.prompt_presets, language]);
    if (signaturePresets !== presetSignature) {
      presetSignature = signaturePresets;
      presets.replaceChildren(
        ...(s.prompt_presets || []).map((p) => {
          const button = make('button');
          button.dataset.name = button.textContent = language === 'zh' ? p.name_zh : p.name;
          button.onclick = () => {
            const select = $('settings-builtin-prompt'),
              load = $('settings-builtin-load');
            // Changing the picker disarms the replace confirmation, so a second click must not change it.
            if (select.value !== p.id) {
              select.value = p.id;
              select.dispatchEvent(new Event('change', { bubbles: true }));
            }
            load.click();
            resetPresetChips();
            if (load.textContent !== t('Use preset')) {
              button.textContent = load.textContent;
              button.classList.add('armed');
            } else $('instructions').focus();
          };
          return button;
        }),
      );
    }
    if ($('settings-builtin-load').textContent === t('Use preset')) resetPresetChips();
    if (
      s.navigation_request?.section === 'shortcuts' &&
      document.body.dataset.view === 'settings' &&
      section !== 'shortcuts' &&
      s.navigation_request.id !== render.navigation
    ) {
      render.navigation = s.navigation_request.id;
      selectSection('shortcuts');
    }
    updateFollow();
  }
  function resetPresetChips() {
    for (const chip of presets.querySelectorAll('.armed')) {
      chip.classList.remove('armed');
      chip.textContent = chip.dataset.name;
    }
  }
  window.workbench = { render, themeChanged, syncContext, selectSection };
  themeChanged();
  setLanguage(language);
})();
