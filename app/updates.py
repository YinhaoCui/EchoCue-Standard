"""Find a newer GitHub release, download it, and install it after the app exits.

Three kinds of copies update differently:
- installed: download the Setup program and run it silently;
- portable: download the ZIP, unpack it beside the app, swap the folders;
- git: fast-forward a clean checkout of main.

Nothing here replaces a file while the app runs. apply_update.ps1 does that once
this process has exited, then starts the app again. `_internal/data` and
`_internal/work` are never touched.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
import zipfile

from app_paths import ROOT, WORK

REPOSITORY = 'YinhaoCui/EchoCue-Standard'
EXECUTABLE = 'EchoCue.exe'
PACKAGE = REPOSITORY.split('/')[1]
FOLDER = WORK / 'updates'
NO_WINDOW = 0x08000000
# A checkout that changes one of these needs a setup step as well as new code.
SETUP_FILES = ('requirements.txt', 'tools/asr_models.json', 'tools/Launcher.cs')

# Shown by app/web/updates.js, which holds the Chinese for each of them.
OFFLINE = 'GitHub could not be reached. Check the network and try again.'
NO_ACCESS = (
    'No release is visible. If the repository is private, sign in to GitHub CLI with an account that can open it.'
)
NO_PACKAGE = 'This release has no download for this copy of the app.'
BAD_DOWNLOAD = 'The download did not match the published checksum and was deleted. Try again.'
BAD_PACKAGE = 'The downloaded package is incomplete.'
NOT_MAIN = 'This source checkout is not on the main branch. Update it with git.'
LOCAL_CHANGES = 'This source checkout has local changes. Update it with git.'
NEEDS_SETUP = 'This update changes dependencies. Update with git, then run the setup steps in the README.'
SOURCE_COPY = 'This copy cannot update itself. Download the new version from GitHub.'
BUSY = 'Pause transcription and let the current answers finish before updating.'
INCOMPLETE = 'The last update did not finish. The previous version is still in use.'
UPDATED = 'Update installed.'


class UpdateError(Exception):
    """A failure whose text is one of the messages above."""


def version_key(version):
    """Numbers of '1.0.8' or 'v2026.12.21.1' as a tuple that compares in release order."""
    match = re.match(r'v?(\d+(?:\.\d+)*)', version.strip())
    if not match:
        return ()
    key = tuple(int(part) for part in match[1].split('.'))
    while key and key[-1] == 0:  # 1.1 and 1.1.0 are the same release
        key = key[:-1]
    return key


def current_version(root=ROOT):
    # Packages keep VERSION beside the EXE, one level above _internal.
    for folder in (root, root.parent):
        if (folder / 'VERSION').is_file():
            return (folder / 'VERSION').read_text(encoding='utf-8').strip()
    return ''


def install_kind(root=ROOT):
    if (root / '.git').exists():
        return 'git'
    if (root / 'installed.flag').is_file():
        return 'installed'
    if root.name == '_internal' and (root.parent / EXECUTABLE).is_file():
        return 'portable'
    return 'source'


def run(command, timeout=60):
    """Run a command-line tool without a console window or a sign-in prompt."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never', GH_PROMPT_DISABLED='1')
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        env=env,
        stdin=subprocess.DEVNULL,
        timeout=timeout,
        creationflags=NO_WINDOW,
    )


def latest_release():
    """(release, uses_gh). A private repository is read through the user's own GitHub CLI login."""
    path = f'repos/{REPOSITORY}/releases/latest'
    request = urllib.request.Request(
        'https://api.github.com/' + path, headers={'Accept': 'application/vnd.github+json', 'User-Agent': PACKAGE}
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response), False
    except urllib.error.HTTPError as exc:
        exc.close()
        if exc.code not in (401, 403, 404, 429):
            raise UpdateError(OFFLINE) from exc
    except (OSError, ValueError) as exc:
        raise UpdateError(OFFLINE) from exc
    gh = shutil.which('gh')
    if gh:
        try:
            result = run([gh, 'api', path])
            if result.returncode == 0:
                return json.loads(result.stdout), True
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    raise UpdateError(NO_ACCESS)


def package_asset(release, kind):
    """The one release file for this kind of copy. Its published checksum is required."""
    version = release['tag_name'].removeprefix('v')
    suffix = 'Setup-x64.exe' if kind == 'installed' else 'windows-x64.zip'
    name = f'{PACKAGE}-{version}-{suffix}'
    for asset in release.get('assets', []):
        if asset.get('name') == name and str(asset.get('digest') or '').startswith('sha256:'):
            return asset
    raise UpdateError(NO_PACKAGE)


def download(release, asset, uses_gh, folder, progress):
    """Download asset into folder and return its path once the checksum matches."""
    target = folder / asset['name']
    total = asset.get('size') or 0
    if uses_gh:
        command = [shutil.which('gh') or 'gh', 'release', 'download', release['tag_name'], '--repo', REPOSITORY]
        command += ['--pattern', asset['name'], '--dir', str(folder), '--clobber']
        child = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=NO_WINDOW,
        )
        while True:
            try:
                code = child.wait(timeout=0.5)
                break
            except subprocess.TimeoutExpired:
                if total and target.is_file():
                    progress(target.stat().st_size / total)
        if code:
            target.unlink(missing_ok=True)
            raise UpdateError(OFFLINE)
    else:
        request = urllib.request.Request(asset['browser_download_url'], headers={'User-Agent': PACKAGE})
        try:
            with urllib.request.urlopen(request, timeout=30) as response, target.open('wb') as out:
                done = 0
                while block := response.read(1 << 20):
                    out.write(block)
                    done += len(block)
                    if total:
                        progress(done / total)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            target.unlink(missing_ok=True)
            raise UpdateError(OFFLINE) from exc
    with target.open('rb') as file:
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
    if 'sha256:' + digest != asset['digest'].lower():
        target.unlink()
        raise UpdateError(BAD_DOWNLOAD)
    return target


def unpack(archive, app):
    """Unpack the portable ZIP to <app>/_update without its top folder."""
    staged = app / '_update'
    shutil.rmtree(staged, ignore_errors=True)
    top = archive.stem + '/'
    with zipfile.ZipFile(archive) as package:
        for item in package.infolist():
            if item.filename.startswith(top) and item.filename != top:
                item.filename = item.filename[len(top) :]
                package.extract(item, staged)  # extract() drops '..' and drive letters
    for name in (EXECUTABLE, 'VERSION', '_internal/app/launch.pyw', '_internal/runtime/python/pythonw.exe'):
        if not (staged / name).is_file():
            shutil.rmtree(staged, ignore_errors=True)
            raise UpdateError(BAD_PACKAGE)
    return staged


def git(*arguments, root=ROOT):
    try:
        result = run(['git', '-C', str(root), *arguments])
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise UpdateError(OFFLINE) from exc
    if result.returncode:
        raise UpdateError(OFFLINE)
    return result.stdout.strip()


def git_update(root=ROOT):
    """(version, commit, blocker) for a newer origin/main, or None when there is nothing to pull."""
    git('fetch', '--quiet', 'origin', 'main', root=root)
    commit = git('rev-parse', 'FETCH_HEAD', root=root)
    if git('rev-list', '--count', f'HEAD..{commit}', root=root) == '0':
        return None
    version = git('show', f'{commit}:VERSION', root=root)
    if version == current_version(root):  # merged work that has no release number yet
        version += f' ({commit[:7]})'
    blocker = ''
    if git('rev-parse', '--abbrev-ref', 'HEAD', root=root) != 'main':
        blocker = NOT_MAIN
    elif (
        git('status', '--porcelain', '--untracked-files=no', root=root)
        or git('rev-list', '--count', f'{commit}..HEAD', root=root) != '0'
    ):
        blocker = LOCAL_CHANGES
    elif git('diff', '--name-only', 'HEAD', commit, '--', *SETUP_FILES, root=root):
        blocker = NEEDS_SETUP
    return version, commit, blocker


class Updater:
    """State for the settings page. Slow work runs on one worker thread at a time."""

    def __init__(self, root=ROOT, folder=FOLDER):
        self.root, self.folder = root, folder
        self.kind = install_kind(root)
        self.version = current_version(root)
        self.lock = threading.Lock()
        self.worker = None
        self.plan = None  # (helper mode, package path or commit)
        self.release = None  # (release, asset, uses_gh)
        self.notice = ''  # a version found by the start-up check, reported once
        self.view = dict(state='idle', latest='', progress=0, message='', last='')

    def snapshot(self):
        with self.lock:
            return dict(self.view, version=self.version)

    def set(self, **values):
        with self.lock:
            self.view.update(values)

    def start(self, work, state, fallback):
        """Run work in the background. A failure shows its reason and returns to fallback."""
        with self.lock:
            if self.worker and self.worker.is_alive():
                return
            self.view.update(state=state, progress=0, message='', last='')

            def body():
                try:
                    work()
                except UpdateError as exc:
                    self.set(state=fallback, message=str(exc))
                except Exception as exc:
                    self.set(state=fallback, message=f'{type(exc).__name__}: {exc}')

            self.worker = threading.Thread(target=body, daemon=True)
            self.worker.start()

    def check(self, automatic=False):
        def work():
            self.plan = self.release = None
            if self.kind == 'git':
                found = git_update(self.root)
                if not found:
                    return self.set(state='current', latest='')
                latest, commit, blocker = found
                self.plan = None if blocker else ('git', commit)
                self.set(state='blocked' if blocker else 'ready', latest=latest, message=blocker)
            else:
                release, uses_gh = latest_release()
                latest = release['tag_name'].removeprefix('v')
                if version_key(latest) <= version_key(self.version):
                    return self.set(state='current', latest='')
                if self.kind == 'source':
                    self.set(state='blocked', latest=latest, message=SOURCE_COPY)
                else:
                    self.release = release, package_asset(release, self.kind), uses_gh
                    self.set(state='available', latest=latest)
            if automatic:
                self.notice = latest

        self.start(work, 'checking', 'idle')

    def fetch(self):
        if self.view['state'] != 'available':
            return

        def work():
            release, asset, uses_gh = self.release
            shutil.rmtree(self.folder, ignore_errors=True)
            self.folder.mkdir(parents=True)
            package = download(release, asset, uses_gh, self.folder, lambda part: self.set(progress=int(part * 100)))
            if self.kind == 'portable':
                staged = unpack(package, self.root.parent)
                package.unlink()
                self.plan = 'swap', str(staged)
            else:
                self.plan = 'setup', str(package)
            self.set(state='ready', progress=100)

        self.start(work, 'downloading', 'available')

    def install(self):
        """Start the helper that waits for this process to exit. The caller then closes the app."""
        if self.view['state'] != 'ready' or not self.plan:
            return False
        mode, package = self.plan
        app = self.root if mode == 'git' else self.root.parent
        self.folder.mkdir(parents=True, exist_ok=True)
        # Run a copy: the original sits in a folder that is about to be replaced.
        helper = self.folder / 'apply_update.ps1'
        shutil.copyfile(Path(__file__).with_name('apply_update.ps1'), helper)
        pending = dict(mode=mode, target=package if mode == 'git' else self.view['latest'])
        (self.folder / 'pending.json').write_text(json.dumps(pending), encoding='utf-8')
        command = [
            str(Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'),
            *('-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden'),
            *('-File', str(helper), '-Mode', mode, '-ProcessId', str(os.getpid()), '-App', str(app)),
            *('-Package', package, '-Log', str(self.folder / 'update.log')),
        ]
        if (app / EXECUTABLE).is_file():
            command += ['-Exe', str(app / EXECUTABLE)]
        else:  # a checkout whose launcher was never built
            command += ['-Exe', sys.executable, '-Script', str(self.root / 'app/launch.pyw')]
        # The helper must not hold the app folder open as its working directory.
        subprocess.Popen(command, cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
        self.set(state='restarting')
        return True

    def finish_last(self):
        """Report how the previous update ended, and clean up after one that worked."""
        marker = self.folder / 'pending.json'
        if not marker.is_file():
            return
        try:
            pending = json.loads(marker.read_text(encoding='utf-8'))
            if pending['mode'] == 'git':
                done = git('rev-parse', 'HEAD', root=self.root) == pending['target']
            else:
                done = version_key(self.version) == version_key(pending['target'])
        except (OSError, ValueError, KeyError, TypeError, UpdateError):
            done = False
        marker.unlink(missing_ok=True)
        self.set(last=UPDATED if done else INCOMPLETE)
        packaged = self.root.name == '_internal'
        if packaged:
            shutil.rmtree(self.root.parent / '_update', ignore_errors=True)
        if done:
            shutil.rmtree(self.folder, ignore_errors=True)
            if packaged:
                shutil.rmtree(self.root.parent / '_backup', ignore_errors=True)

    def begin(self, check):
        """Start-up work, off the UI thread: the last result, then a check if the user turned it on."""

        def work():
            self.finish_last()
            last = self.view['last']
            if check:
                self.check(automatic=True)
                self.set(last=last)

        threading.Thread(target=work, daemon=True).start()

    def take_notice(self):
        notice, self.notice = self.notice, ''
        return notice
