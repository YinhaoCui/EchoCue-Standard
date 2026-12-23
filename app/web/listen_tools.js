/* Desktop blur, one tab per answer, and the way back to live text. */
(() => {
  Object.assign(translations, {
    'Background blur': '背景模糊',
    'All answers': '全部回答',
    'Answer tasks': '回答任务',
    'Back to live': '回到实时',
    'Cancel this task': '取消此任务',
  });
  const make = (tag, key, cls) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (key) {
      el.dataset.i = key;
      el.textContent = t(key);
    }
    return el;
  };

  // Windows blurs the desktop below the page; this is never imitated in CSS.
  const sliders = [];
  for (const [id, after] of [
    ['live-listen-frost', $('listen_transparency').closest('label')],
    ['settings-listen-frost', $('background_mode').closest('label')],
  ]) {
    const label = make('label', '', 'transparency-control'),
      slider = document.createElement('input'),
      value = document.createElement('output');
    Object.assign(slider, { type: 'range', min: '0', max: '100', step: '1', id });
    slider.setAttribute('aria-label', 'Background blur');
    label.append(make('span', 'Background blur'), slider, value);
    after.after(label);
    sliders.push({ slider, value });
    slider.addEventListener('input', () => applyFrost(slider.value));
    slider.addEventListener('change', () => save('listen_frost', slider.value));
  }
  function applyFrost(raw) {
    const amount = Math.max(0, Math.min(100, Number(raw) || 0));
    for (const { slider, value } of sliders) {
      slider.value = amount;
      value.textContent = amount + '%';
    }
    scheduleShape();
  }

  let selected = 'all',
    signature = '';
  const tabs = make('div', '', 'answer-tabs'),
    info = make('div', '', 'answer-task'),
    detail = make('span'),
    cancel = make('button', 'Cancel this task', 'quiet');
  tabs.setAttribute('role', 'tablist');
  tabs.setAttribute('aria-label', 'Answer tasks');
  tabs.hidden = info.hidden = true;
  info.append(detail, cancel);
  cancel.onclick = () => command('cancel_job', { id: Number(selected) }).catch(() => {});
  document.querySelector('.answer-panel .reading-heading').after(tabs, info);
  tabs.addEventListener('keydown', (event) => {
    const buttons = [...tabs.children],
      at = buttons.indexOf(document.activeElement);
    const next = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: buttons.length - 1 }[event.key];
    if (at < 0 || next === undefined) return;
    event.preventDefault();
    const id = buttons[(next + buttons.length) % buttons.length].id;
    $(id).click();
    $(id).focus();
  });
  function select(id) {
    selected = id;
    if ([...$('meeting-answer').options].some((option) => option.value === id)) $('meeting-answer').value = id;
    renderTabs(current);
    textStream('output', answerText(current));
    $('output').scrollTop = id === 'all' ? $('output').scrollHeight : 0;
  }
  function renderTabs(s) {
    const jobs = s.jobs || [],
      zh = language === 'zh';
    if (selected !== 'all' && !jobs.some((job) => String(job.id) === selected)) selected = 'all';
    const next = JSON.stringify([language, selected, jobs.map((job) => [job.id, job.done, job.completed])]);
    if (next !== signature) {
      signature = next;
      const state = (job) =>
        job.done ? (job.completed ? (zh ? '完成' : 'Done') : zh ? '已结束' : 'Ended') : zh ? '进行中' : 'Running';
      tabs.replaceChildren(
        ...[
          ['all', t('All answers')],
          ...jobs.map((job) => [String(job.id), (zh ? '回答 ' : 'Answer ') + job.id + ' · ' + state(job)]),
        ].map(([id, text]) => {
          const button = document.createElement('button');
          button.id = 'answer-tab-' + id;
          button.textContent = text;
          button.setAttribute('role', 'tab');
          button.setAttribute('aria-selected', String(id === selected));
          button.setAttribute('aria-controls', 'output');
          button.tabIndex = id === selected ? 0 : -1;
          button.onclick = () => select(id);
          return button;
        }),
      );
    }
    tabs.hidden = jobs.length < 2;
    const job = jobs.find((item) => String(item.id) === selected);
    info.hidden = !job;
    detail.textContent = job ? [job.provider, job.model, job.state].filter(Boolean).join(' · ') : '';
    cancel.hidden = !job || job.done;
  }
  // The text of the chosen answer, cut out of the full answer log.
  window.answerText = (s) => {
    const span = selected !== 'all' && s.jobs?.find((job) => String(job.id) === selected)?.span;
    return span ? s.output.slice(span[0], span[1]) : s.output;
  };

  const live = make('button', 'Back to live', 'back-to-live');
  live.hidden = true;
  live.onclick = () => ($('transcript').scrollTop = $('transcript').scrollHeight);
  $('transcript').after(live);
  const follow = () => {
    const el = $('transcript');
    live.hidden = el.scrollHeight - el.scrollTop - el.clientHeight < 60;
  };
  $('transcript').addEventListener('scroll', follow, { passive: true });

  window.listenTools = {
    syncView: () => requestAnimationFrame(follow),
    render(s) {
      if (!sliders.some(({ slider }) => document.activeElement === slider))
        applyFrost(pending.get('listen_frost') ?? s.options.listen_frost ?? 0);
      renderTabs(s);
    },
  };
})();
