/* Settings search: filter every section at once, by English or Chinese text. */
(() => {
  Object.assign(translations, {
    'Search settings': '搜索设置',
    'No matching settings': '没有匹配的设置',
  });
  const box = $('settings-search');
  // Apply and save buttons stay with whatever fields of their section are shown.
  const ACTIONS = '.context-settings-save,#shortcuts > .inline';
  const GROUPS = 'details,section';
  const opened = new Set(); // groups the search opened, closed again afterwards
  let section = '';

  const empty = document.createElement('p');
  empty.id = 'search-empty';
  empty.dataset.i = 'No matching settings';
  empty.textContent = t(empty.dataset.i);
  empty.setAttribute('role', 'status');
  empty.hidden = true;
  const languageCard = document.createElement('section'),
    languageButton = document.createElement('button');
  languageCard.className = 'card';
  languageCard.id = 'search-language';
  languageCard.hidden = true;
  languageButton.dataset.i = 'Interface language';
  languageButton.dataset.icon = 'languages';
  languageButton.textContent = t('Interface language');
  languageButton.onclick = () => $('language').focus();
  languageCard.append(languageButton);
  document.querySelector('.settings-grid').append(languageCard, empty);

  // What an element says, in both languages whichever one is on screen.
  function words(el) {
    if (!el) return '';
    const keys = [el, ...el.querySelectorAll('[data-i],[data-title]')].flatMap((x) => [x.dataset.i, x.dataset.title]);
    return [el.textContent, ...keys.filter(Boolean).flatMap((key) => [key, translations[key] || ''])].join(' ');
  }

  // Titles of the groups around an element, up to its section.
  function around(el, card) {
    let text = '';
    for (let at = el.parentElement; at && at !== card; at = at.parentElement)
      text += ' ' + words(at.querySelector(':scope > summary, :scope > h3, :scope > .interface-group-heading'));
    return text;
  }

  function filterCard(card, name, terms) {
    const matches = (...texts) => {
      const text = [name, ...texts].join(' ').toLowerCase();
      return terms.every((term) => text.includes(term));
    };
    const shown = '.search-row:not(.search-miss)';
    let any = false;
    for (const row of card.querySelectorAll('label,button,.color-row,.usage')) {
      if (row.parentElement.closest('label,.color-row') || row.closest(ACTIONS)) continue;
      const hint = row.nextElementSibling?.matches('.hint') ? row.nextElementSibling : null;
      const hit = !row.closest('[hidden]:not(.card)') && matches(words(row), words(hint), around(row, card));
      row.classList.add('search-row');
      row.classList.toggle('search-miss', !hit);
      hint?.classList.toggle('search-miss', !hit);
      any ||= hit;
    }
    for (const group of card.querySelectorAll(GROUPS)) {
      const hit = group.querySelector('.search-row')
        ? !!group.querySelector(shown)
        : matches(words(group.querySelector('summary,h3')), around(group, card));
      group.classList.toggle('search-miss', !hit);
      any ||= hit;
      if (hit && group.tagName === 'DETAILS' && !group.open) {
        group.open = true;
        opened.add(group);
      }
    }
    return any;
  }

  function reset() {
    document.querySelectorAll('.search-miss').forEach((el) => el.classList.remove('search-miss'));
    opened.forEach((group) => (group.open = false));
    opened.clear();
    languageCard.hidden = empty.hidden = true;
    section = '';
  }

  function refresh() {
    box.placeholder = t('Search settings');
    box.setAttribute('aria-label', box.placeholder);
    const terms = box.value.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) {
      if (!section) return;
      const previous = section;
      reset();
      showSection(previous);
      return;
    }
    if (!section) {
      section = openSection;
      document.querySelectorAll('[data-section]').forEach((el) => {
        el.classList.remove('active');
        el.removeAttribute('aria-current');
      });
    }
    let any = false;
    for (const [name, ids] of Object.entries(SECTIONS)) {
      const nav = words(document.querySelector('[data-section="' + name + '"]'));
      for (const id of ids) {
        const heading = $(id).querySelector(':scope > h2, :scope > .section-title h2');
        const hit = filterCard($(id), nav + ' ' + words(heading), terms);
        $(id).hidden = !hit;
        any ||= hit;
      }
    }
    // The interface language sits above the sections, so point to it instead.
    const language = terms.every((term) => words(languageButton).toLowerCase().includes(term));
    languageCard.hidden = !language;
    any ||= language;
    empty.hidden = any;
    scheduleShape();
  }

  box.addEventListener('input', () => {
    refresh();
    document.querySelector('.settings-content').scrollTop = 0;
  });
  box.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape' || !box.value) return;
    event.stopPropagation();
    box.value = '';
    refresh();
  });
  // Leave the results before the page's own navigation handler runs.
  addEventListener(
    'click',
    (event) => {
      if (!box.value || !event.target.closest?.('[data-section],button[data-action="hotkeys"]')) return;
      box.value = '';
      reset();
    },
    true,
  );
  window.settingsSearch = { refresh };
  openSettings();
  refresh();
})();
