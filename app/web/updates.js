/* The Updates group in Settings: check GitHub, download, then restart to install. */
(() => {
  Object.assign(translations, {
    Updates: '软件更新',
    'Check for updates': '检查更新',
    'Download update': '下载更新',
    'Restart and install': '重启并安装',
    'Open release page': '打开发布页',
    'Check when the app starts': '启动时检查更新',
    'GitHub could not be reached. Check the network and try again.': '无法连接 GitHub，请检查网络后重试。',
    'No release is visible. If the repository is private, sign in to GitHub CLI with an account that can open it.':
      '看不到发布版本。如果仓库是私有的，请用有权限的账号登录 GitHub CLI。',
    'This release has no download for this copy of the app.': '此版本没有适合当前安装方式的下载文件。',
    'The download did not match the published checksum and was deleted. Try again.':
      '下载文件与发布的校验值不符，已删除。请重试。',
    'The downloaded package is incomplete.': '下载的安装包不完整。',
    'This source checkout is not on the main branch. Update it with git.':
      '当前源码目录不在 main 分支，请用 git 手动更新。',
    'This source checkout has local changes. Update it with git.': '当前源码目录有本地改动，请用 git 手动更新。',
    'This update changes dependencies. Update with git, then run the setup steps in the README.':
      '此更新改动了依赖。请用 git 更新，再按 README 重新运行安装步骤。',
    'This copy cannot update itself. Download the new version from GitHub.':
      '当前安装方式不能自动更新，请从 GitHub 下载新版本。',
    'Pause transcription and let the current answers finish before updating.':
      '请先暂停转录，并等待当前回答完成，再安装更新。',
    'The last update did not finish. The previous version is still in use.': '上次更新未完成，仍在使用原来的版本。',
    'Update installed.': '更新已安装。',
  });
  const text = {
    idle: ['Current version {v}', '当前版本 {v}'],
    checking: ['Checking for updates…', '正在检查更新…'],
    current: ['Version {v} is up to date.', '当前版本 {v} 已是最新。'],
    available: ['Version {n} is available. You have {v}.', '发现新版本 {n}，当前版本 {v}。'],
    downloading: ['Downloading version {n}… {p}%', '正在下载 {n}… {p}%'],
    ready: ['Version {n} is ready to install. You have {v}.', '新版本 {n} 可以安装，当前版本 {v}。'],
    blocked: ['Version {n} is available. You have {v}.', '发现新版本 {n}，当前版本 {v}。'],
    restarting: ['Restarting to install version {n}…', '正在重启并安装 {n}…'],
  };
  const steps = {
    available: ['update_download', 'Download update'],
    ready: ['update_install', 'Restart and install'],
  };

  const panel = document.createElement('details');
  panel.id = 'updates';
  panel.open = true;
  const node = (tag, key, id) => {
    const el = document.createElement(tag);
    if (id) el.id = id;
    if (key) {
      el.dataset.i = key;
      el.textContent = t(key);
    }
    return el;
  };
  const status = node('p', '', 'update-status');
  const detail = node('p', '', 'update-detail');
  status.setAttribute('role', 'status');
  detail.setAttribute('role', 'status');
  const next = node('button', 'Check for updates', 'update-next');
  const page = node('button', 'Open release page', 'update-page');
  page.className = 'quiet';
  const buttons = node('div');
  buttons.className = 'inline';
  buttons.append(next, page);
  const row = node('label');
  const automatic = node('select', '', 'check_updates');
  row.append(node('span', 'Check when the app starts'), automatic);
  panel.append(node('summary', 'Updates'), status, detail, buttons, row);
  $('preferences').append(panel);

  next.onclick = () => command(next.dataset.command).catch(() => {});
  page.onclick = () => command('update_page').catch(() => {});
  automatic.addEventListener('change', () => save('check_updates', automatic.value).catch(() => {}));

  function put(el, value) {
    if (el.textContent !== value) el.textContent = value; // role=status announces every write
  }
  function render(s) {
    const u = s.update;
    if (!u) return;
    const line = (text[u.state] || text.idle)[language === 'zh' ? 1 : 0];
    put(status, line.replace('{v}', u.version).replace('{n}', u.latest).replace('{p}', u.progress));
    put(detail, t(u.message || u.last || ''));
    const [action, name] = steps[u.state] || ['update_check', 'Check for updates'];
    next.dataset.command = action;
    next.dataset.i = name;
    put(next, t(name));
    next.disabled = ['checking', 'downloading', 'restarting'].includes(u.state);
    choose(
      'check_updates',
      [
        { value: '0', text: language === 'zh' ? '关闭' : 'Off' },
        { value: '1', text: language === 'zh' ? '开启' : 'On' },
      ],
      s.options.check_updates || '0',
    );
  }
  window.updatePanel = { render };
})();
