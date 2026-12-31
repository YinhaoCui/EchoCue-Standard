/* Session history, transcript editing, vocabulary and export, inside the main window. */
(() => {
  Object.assign(translations, {
    'Loading…': '正在加载…',
    'Export session': '导出会话',
    Restore: '恢复',
    Delete: '删除',
    'Click again to delete': '再次点击删除',
    'No saved sessions.': '暂无已保存的会话。',
    'Restoring opens a copy. The saved session stays as it is.': '恢复会打开一份副本，已保存的会话保持不变。',
    'Transcript segment': '转录片段',
    'Nothing has been transcribed yet.': '暂无转录内容。',
    'Save changes': '保存修改',
    'Save and answer': '保存并回答',
    'One term per line for answers to use. Write “misheard => correct” to fix later speech.':
      '每行一个术语，供回答参考。用“识别错误 => 正确术语”纠正后续语音。',
    'The file is saved to your Downloads folder as readable text.': '文件以可阅读的明文保存到“下载”文件夹。',
    'Export as Markdown': '导出为 Markdown',
    'Export as JSON': '导出为 JSON',
    'Close panel': '关闭面板',
    'Discard your changes? Close again to confirm.': '修改尚未保存，再次关闭将放弃修改。',
    'The app did not respond. Try again.': '程序没有响应，请重试。',
    'Model catalog': '模型目录',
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
  const panel = document.createElement('dialog');
  panel.id = 'session-panel';
  panel.setAttribute('aria-labelledby', 'session-panel-title');
  const header = make('header'),
    title = make('h2'),
    close = make('button', '', 'quiet'),
    body = make('div', '', 'session-panel-body'),
    notice = make('p', '', 'session-panel-notice');
  title.id = 'session-panel-title';
  close.id = 'session-panel-close';
  close.textContent = '×';
  close.type = 'button';
  notice.setAttribute('role', 'status');
  header.append(title, close);
  panel.append(header, body, notice);
  document.body.append(panel);

  let dirty = false,
    leaving = false,
    shown = 0;
  const say = (text) => (notice.textContent = text);
  const waiters = new Map();

  // One request to the app; its outcome is announced in the state feed and fetched once.
  function ask(op, data = {}) {
    const id = crypto.randomUUID();
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        waiters.delete(id);
        reject(new Error(t('The app did not respond. Try again.')));
      }, 15000);
      waiters.set(id, async () => {
        clearTimeout(timer);
        waiters.delete(id);
        try {
          const response = await fetch('/panel/' + id, { headers: { 'X-Listener-Token': token } });
          if (!response.ok) throw new Error(t('The app did not respond. Try again.'));
          const outcome = await response.json();
          if (outcome.ok) resolve(outcome.result);
          else reject(new Error(outcome.error));
        } catch (error) {
          reject(error);
        }
      });
      command('panel', { ...data, op, id }).catch((error) => {
        clearTimeout(timer);
        waiters.delete(id);
        reject(error);
      });
    });
  }

  // Disable a button while its request runs; show a failure in the panel.
  function press(button, work) {
    button.type = 'button';
    button.onclick = async () => {
      if (button.disabled) return;
      button.disabled = true;
      say('');
      try {
        await work();
      } catch (error) {
        say(error.message);
      } finally {
        button.disabled = false;
      }
    };
    return button;
  }

  function leave() {
    if (dirty && !leaving) {
      leaving = true;
      say(t('Discard your changes? Close again to confirm.'));
      return;
    }
    dirty = false;
    panel.close();
  }
  close.onclick = leave;
  panel.addEventListener('cancel', (event) => {
    event.preventDefault();
    leave();
  });
  panel.addEventListener('close', () => {
    shown++;
    body.replaceChildren();
    scheduleShape();
  });

  function editor(value) {
    const area = document.createElement('textarea');
    area.value = value;
    area.spellcheck = false;
    area.autocomplete = 'off';
    area.addEventListener('input', () => {
      dirty = true;
      leaving = false;
      say('');
    });
    return area;
  }
  const row = (...buttons) => {
    const el = make('div', '', 'inline');
    el.append(...buttons);
    return el;
  };

  const views = {
    sessions: {
      title: 'Session history',
      load: () => ask('sessions'),
      draw(items) {
        body.replaceChildren(make('p', 'Restoring opens a copy. The saved session stays as it is.'));
        if (!items.length) body.append(make('p', 'No saved sessions.'));
        const list = make('ul', '', 'session-list');
        for (const item of items) {
          const line = make('li'),
            text = make('div'),
            time = make('small'),
            remove = make('button', 'Delete', 'quiet');
          text.textContent = item.title;
          time.textContent = item.time;
          text.prepend(time);
          press(remove, async () => {
            if (!remove.classList.contains('armed')) {
              remove.classList.add('armed');
              remove.textContent = t('Click again to delete');
              return;
            }
            views.sessions.draw(await ask('delete_session', { item: item.id }));
          });
          remove.addEventListener('blur', () => {
            remove.classList.remove('armed');
            remove.textContent = t('Delete');
          });
          const restore = press(make('button', 'Restore'), async () => {
            await ask('restore_session', { item: item.id });
            panel.close();
            view('listen');
          });
          line.append(text, restore, remove);
          list.append(line);
        }
        if (items.length) body.append(list);
      },
    },
    edit_transcript: {
      title: 'Edit transcript',
      load: () => ask('transcript'),
      draw({ items, selected }) {
        if (!items.length) {
          body.replaceChildren(make('p', 'Nothing has been transcribed yet.'));
          return;
        }
        const label = make('label'),
          pick = document.createElement('select');
        pick.id = 'transcript-segment';
        items.forEach((item, index) => {
          const option = document.createElement('option');
          option.value = String(index);
          option.textContent = item.label + ' · ' + item.text.split('\n').at(-1).slice(0, 60);
          pick.append(option);
        });
        let at = items[selected] ? selected : items.length - 1;
        pick.value = String(at);
        const area = editor(items[at].text);
        area.setAttribute('aria-label', t('Transcript segment'));
        // Each segment keeps its own draft while the panel is open.
        area.addEventListener('input', () => (items[at].draft = area.value));
        pick.addEventListener('change', () => {
          at = Number(pick.value);
          area.value = items[at].draft ?? items[at].text;
        });
        label.append(make('span', 'Transcript segment'), pick);
        const save = async (answer) => {
          // Other segments edited in this visit are saved first.
          for (const item of items) {
            if (item === items[at] || item.draft === undefined) continue;
            await ask('save_transcript', { item: item.id, text: item.draft });
            delete item.draft;
          }
          await ask('save_transcript', { item: items[at].id, text: area.value, answer });
          dirty = false;
          panel.close();
        };
        const primary = press(make('button', 'Save changes', 'primary'), () => save(false));
        body.replaceChildren(
          label,
          area,
          row(
            primary,
            press(make('button', 'Save and answer'), () => save(true)),
          ),
        );
      },
    },
    edit_terms: {
      title: 'Vocabulary',
      load: () => ask('terms'),
      draw(text) {
        const area = editor(text);
        area.setAttribute('aria-label', t('Vocabulary'));
        const save = press(make('button', 'Save changes', 'primary'), async () => {
          await ask('save_terms', { text: area.value });
          dirty = false;
          panel.close();
        });
        body.replaceChildren(
          make('p', 'One term per line for answers to use. Write “misheard => correct” to fix later speech.'),
          area,
          row(save),
        );
      },
    },
    export_session: {
      title: 'Export session',
      load: async () => null,
      draw() {
        const button = (key, format, cls) =>
          press(make('button', key, cls), async () => say(await ask('export', { format })));
        body.replaceChildren(
          make('p', 'The file is saved to your Downloads folder as readable text.'),
          row(button('Export as Markdown', 'md', 'primary'), button('Export as JSON', 'json')),
        );
      },
    },
  };

  async function open(name) {
    const target = views[name],
      turn = ++shown;
    toggleMenu(null);
    dirty = leaving = false;
    title.dataset.i = target.title;
    title.textContent = t(target.title);
    close.setAttribute('aria-label', t('Close panel'));
    say('');
    body.replaceChildren(make('p', 'Loading…'));
    if (!panel.open) panel.showModal();
    scheduleShape();
    try {
      const data = await target.load();
      if (turn === shown) target.draw(data);
    } catch (error) {
      if (turn !== shown) return;
      body.replaceChildren();
      say(error.message);
    }
    scheduleShape();
  }

  document.addEventListener(
    'click',
    (event) => {
      const action = event.target.closest?.('[data-action]')?.dataset.action;
      if (!Object.hasOwn(views, action || '')) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      open(action);
    },
    true,
  );

  // A CLI catalog the app cannot read as a list is shown as text under the model picker.
  const catalog = document.createElement('details'),
    listing = document.createElement('pre');
  catalog.id = 'cli-catalog';
  catalog.hidden = true;
  catalog.append(make('summary', 'Model catalog'), listing);
  $('model-status').after(catalog);

  window.sessionPanel = {
    open,
    ask,
    render(s) {
      waiters.get(s.panel_result)?.();
      if (listing.textContent !== (s.cli_catalog || '')) listing.textContent = s.cli_catalog || '';
      catalog.hidden = !s.cli_catalog;
    },
  };

  // Screenshot list: every open window and monitor, not only the last window used.
  Object.assign(translations, {
    'Take a screenshot of': '选择截图内容',
    Windows: '窗口',
    Screens: '屏幕',
    Screen: '屏幕',
    'No open windows. Restore a minimized window first.': '没有可截取的窗口。请先还原最小化的窗口。',
  });
  const shots = document.createElement('div');
  shots.id = 'capture-menu';
  shots.className = 'menu';
  shots.hidden = true;
  document.body.append(shots);
  let opener = null;
  function closeShots() {
    if (shots.hidden) return;
    shots.hidden = true;
    opener?.setAttribute('aria-expanded', 'false');
    scheduleShape();
  }
  const report = (error) => {
    $('status').textContent = error.message;
    noticeUntil = Date.now() + 8000;
  };
  async function shoot(kind, target) {
    closeShots();
    try {
      if (window.contextEditor) await window.contextEditor.apply();
      await command('capture', { kind, target });
    } catch (error) {
      report(error);
    }
  }
  async function openShots(button) {
    if (!shots.hidden && opener === button) return closeShots();
    closeShots();
    toggleMenu(null);
    opener = button;
    button.disabled = true;
    try {
      const { windows, screens } = await ask('capture_targets');
      const heading = (text) => Object.assign(document.createElement('h3'), { textContent: t(text) });
      const choice = (text, kind, id) => {
        const item = Object.assign(document.createElement('button'), { type: 'button', textContent: text });
        item.onclick = () => shoot(kind, id);
        return item;
      };
      const none = document.createElement('p');
      none.className = 'hint';
      none.textContent = t('No open windows. Restore a minimized window first.');
      shots.setAttribute('aria-label', t('Take a screenshot of'));
      shots.replaceChildren(
        heading('Windows'),
        ...(windows.length ? windows.map((w) => choice(w.title, 'window', w.id)) : [none]),
        heading('Screens'),
        ...screens.map((s) =>
          choice(`${t('Screen')}${language === 'zh' ? '' : ' '}${s.id + 1} · ${s.width} × ${s.height}`, 'screen', s.id),
        ),
      );
      shots.hidden = false;
      const at = button.getBoundingClientRect(),
        below = innerHeight - at.bottom - 18,
        above = at.top - 18,
        down = below >= Math.min(260, above);
      shots.style.maxHeight = Math.max(120, Math.min(480, down ? below : above)) + 'px';
      shots.style.left = Math.max(8, Math.min(at.left, innerWidth - shots.offsetWidth - 8)) + 'px';
      shots.style.top = (down ? at.bottom + 6 : at.top - 6 - shots.offsetHeight) + 'px';
      button.setAttribute('aria-expanded', 'true');
      // The window in use is listed first and preselected, so Enter captures it.
      const first = shots.querySelector('button');
      first?.classList.add('selected');
      first?.focus();
      scheduleShape();
    } catch (error) {
      report(error);
    } finally {
      button.disabled = false;
    }
  }
  for (const button of document.querySelectorAll('[data-action="capture"]')) {
    button.setAttribute('aria-haspopup', 'true');
    button.setAttribute('aria-expanded', 'false');
    button.onclick = () => openShots(button);
  }
  document.addEventListener('pointerdown', (event) => {
    if (!event.target.closest('#capture-menu,[data-action="capture"]')) closeShots();
  });
  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape' || shots.hidden) return;
    closeShots();
    opener?.focus();
  });
  addEventListener('resize', closeShots);
})();
