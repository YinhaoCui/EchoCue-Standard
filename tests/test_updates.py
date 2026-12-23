"""Release lookup, package checks, and the helper that swaps files after exit."""

import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
import urllib.error
import zipfile

import test_sessions
import updates
from updates import UpdateError, Updater


def release(version, data=b'package', kind='windows-x64.zip', digest=None):
    name = f'{updates.PACKAGE}-{version}-{kind}'
    digest = digest or 'sha256:' + hashlib.sha256(data).hexdigest()
    asset = dict(name=name, size=len(data), digest=digest, browser_download_url='https://github.com/x/' + name)
    return dict(tag_name='v' + version, assets=[asset])


def package(version, broken=False):
    top = f'{updates.PACKAGE}-{version}-windows-x64/'
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr(top + updates.EXECUTABLE, 'new exe')
        z.writestr(top + 'VERSION', version)
        z.writestr(top + '_internal/app/launch.pyw', 'new code')
        if not broken:
            z.writestr(top + '_internal/runtime/python/pythonw.exe', 'new python')
        z.writestr(top + '../../escape.txt', 'outside')
    return out.getvalue()


class TempFolder(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='更新 test ')  # spaces and non-ASCII, like a real desktop path
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def write(self, name, text):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def portable(self, version='1.0.0'):
        self.write('app/' + updates.EXECUTABLE, 'old exe')
        self.write('app/VERSION', version)
        self.write('app/_internal/app/launch.pyw', 'old code')
        self.write('app/_internal/data/settings.dpapi', 'my settings')
        return Updater(self.dir / 'app/_internal', self.dir / 'app/_internal/work/updates')

    def finish(self, updater):
        updater.worker.join(20)
        return updater.snapshot()


class ReleaseTests(TempFolder):
    def test_versions_compare_by_number(self):
        for older, newer in (
            ('1.0.9', '1.0.10'),
            ('1.0.8', 'v1.1'),
            ('2026.12.21', '2026.12.21.1'),
            ('2026.12.21.1', '2027.1.2'),
        ):
            self.assertLess(updates.version_key(older), updates.version_key(newer))
        self.assertEqual(updates.version_key('1.1'), updates.version_key('v1.1.0'))

    def test_install_kind(self):
        self.assertEqual(self.portable().kind, 'portable')
        self.write('app/_internal/installed.flag', '')
        self.assertEqual(updates.install_kind(self.dir / 'app/_internal'), 'installed')
        self.assertEqual(updates.install_kind(self.dir), 'source')
        (self.dir / '.git').mkdir()
        self.assertEqual(updates.install_kind(self.dir), 'git')

    def test_each_kind_gets_its_own_package_and_needs_a_checksum(self):
        item = release('1.0.1')
        self.assertEqual(updates.package_asset(item, 'portable'), item['assets'][0])
        with self.assertRaisesRegex(UpdateError, 'no download'):
            updates.package_asset(item, 'installed')
        item['assets'][0]['digest'] = None
        with self.assertRaisesRegex(UpdateError, 'no download'):
            updates.package_asset(item, 'portable')

    def test_private_repository_falls_back_to_the_github_cli(self):
        def missing(*_, **__):
            raise urllib.error.HTTPError('u', 404, 'Not Found', {}, io.BytesIO())

        done = Mock(returncode=0, stdout=json.dumps(release('9.0.0')))
        with (
            patch.object(updates.urllib.request, 'urlopen', missing),
            patch.object(updates.shutil, 'which', return_value='gh'),
            patch.object(updates, 'run', return_value=done),
        ):
            self.assertEqual(updates.latest_release(), (release('9.0.0'), True))
            done.returncode = 1
            with self.assertRaises(UpdateError) as error:
                updates.latest_release()
        self.assertEqual(str(error.exception), updates.NO_ACCESS)

    def test_no_network_is_reported(self):
        updater = self.portable()
        with patch.object(updates.urllib.request, 'urlopen', side_effect=urllib.error.URLError('offline')):
            updater.check()
            view = self.finish(updater)
        self.assertEqual((view['state'], view['message']), ('idle', updates.OFFLINE))

    def test_same_or_older_release_is_current(self):
        updater = self.portable('1.0.1')
        for version in ('1.0.1', '1.0.0'):
            with patch.object(updates, 'latest_release', return_value=(release(version), False)):
                updater.check(automatic=True)
                self.assertEqual(self.finish(updater)['state'], 'current')
        self.assertEqual(updater.take_notice(), '')


class DownloadTests(TempFolder):
    def ready(self, data, **changes):
        updater = self.portable()
        with patch.object(updates, 'latest_release', return_value=(release('1.0.1', data, **changes), False)):
            updater.check(automatic=True)
            self.assertEqual(self.finish(updater)['state'], 'available')
        self.assertEqual((updater.take_notice(), updater.take_notice()), ('1.0.1', ''))
        with patch.object(updates.urllib.request, 'urlopen', return_value=io.BytesIO(data)):
            updater.fetch()
            return updater, self.finish(updater)

    def test_portable_package_is_unpacked_beside_the_app(self):
        updater, view = self.ready(package('1.0.1'))
        self.assertEqual((view['state'], view['message']), ('ready', ''))
        staged = self.dir / 'app/_update'
        self.assertEqual(updater.plan, ('swap', str(staged)))
        self.assertEqual((staged / 'VERSION').read_text(), '1.0.1')
        self.assertEqual((self.dir / 'app/VERSION').read_text(), '1.0.0')
        self.assertEqual([p for p in self.dir.rglob('escape.txt') if staged not in p.parents], [])

    def test_wrong_checksum_is_deleted_and_never_installable(self):
        updater, view = self.ready(package('1.0.1'), digest='sha256:' + '0' * 64)
        self.assertEqual((view['state'], view['message']), ('available', updates.BAD_DOWNLOAD))
        self.assertEqual(list(updater.folder.iterdir()), [])
        with patch.object(updates.subprocess, 'Popen') as popen:
            self.assertFalse(updater.install())
        popen.assert_not_called()

    def test_incomplete_package_is_refused(self):
        _, view = self.ready(package('1.0.1', broken=True))
        self.assertEqual((view['state'], view['message']), ('available', updates.BAD_PACKAGE))
        self.assertFalse((self.dir / 'app/_update').exists())

    def test_last_update_result_is_reported_once(self):
        for target, message in (('1.0.0', updates.UPDATED), ('1.0.1', updates.INCOMPLETE)):
            updater = self.portable()
            self.write('app/_backup/VERSION', 'old')
            updater.folder.mkdir(parents=True, exist_ok=True)
            (updater.folder / 'pending.json').write_text(json.dumps(dict(mode='swap', target=target)))
            updater.finish_last()
            self.assertEqual(updater.snapshot()['last'], message)
            self.assertEqual((self.dir / 'app/_backup').exists(), message == updates.INCOMPLETE)
            self.assertFalse((updater.folder / 'pending.json').exists())


@unittest.skipUnless(os.name == 'nt', 'Windows PowerShell only')
class HelperTests(TempFolder):
    """Runs the real helper. A .cmd file stands in for the app and records that it was started."""

    def helper(self, mode, target, attempts=1):
        started = self.dir / 'started.txt'
        # Started inside the app folder; step out first, or its working directory blocks the clean-up.
        exe = self.write('start.cmd', '@echo off\r\ncd /d "%~dp0.."\r\necho started> "%~dp0started.txt"\r\n')
        done = subprocess.Popen(['cmd', '/c', 'exit'], creationflags=updates.NO_WINDOW)
        done.wait()
        script = Path(updates.__file__).with_name('apply_update.ps1')
        command = ['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(script)]
        command += ['-Mode', mode, '-ProcessId', str(done.pid), '-App', str(self.dir / 'app'), '-Package', str(target)]
        command += ['-Exe', str(exe), '-Log', str(self.dir / 'update.log'), '-Attempts', str(attempts)]
        result = updates.run(command, timeout=60)
        for _ in range(100):
            if started.exists():
                break
            time.sleep(0.05)
        self.assertTrue(started.exists(), result.stderr)
        return (self.dir / 'update.log').read_text(encoding='utf-8-sig')

    def stage(self):
        self.portable()
        archive = self.dir / f'{updates.PACKAGE}-1.0.1-windows-x64.zip'
        archive.write_bytes(package('1.0.1'))
        return updates.unpack(archive, self.dir / 'app')

    def read(self, name):
        return (self.dir / 'app' / name).read_text(encoding='utf-8')

    def test_swap_replaces_the_app_and_keeps_saved_data(self):
        staged = self.stage()
        self.write('app/_update/_internal/data/settings.dpapi', 'from the package')
        self.assertIn('Update installed', self.helper('swap', staged))
        self.assertEqual(self.read('VERSION'), '1.0.1')
        self.assertEqual(self.read('_internal/app/launch.pyw'), 'new code')
        self.assertEqual(self.read('_internal/runtime/python/pythonw.exe'), 'new python')
        self.assertEqual(self.read('_internal/data/settings.dpapi'), 'my settings')

    def test_locked_file_rolls_everything_back(self):
        staged = self.stage()
        with (self.dir / 'app/_internal/app/launch.pyw').open():
            self.assertIn('Update failed', self.helper('swap', staged, attempts=2))
        self.assertEqual(self.read('VERSION'), '1.0.0')
        self.assertEqual(self.read(updates.EXECUTABLE), 'old exe')
        self.assertEqual(self.read('_internal/app/launch.pyw'), 'old code')
        self.assertEqual(self.read('_internal/data/settings.dpapi'), 'my settings')

    def test_checkout_fast_forwards_only_when_it_is_safe(self):
        def git(folder, *arguments):
            identity = ['-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false']
            result = updates.run(['git', '-C', str(folder), *identity, *arguments])
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()

        def publish(name, text):
            self.write('origin/' + name, text)
            git(origin, 'add', '-A')
            git(origin, 'commit', '-qm', name)

        origin, app = self.dir / 'origin', self.dir / 'app'
        origin.mkdir()
        git(origin, 'init', '-q', '-b', 'main')
        publish('VERSION', '1.0.0')
        git(self.dir, 'clone', '-q', str(origin), str(app))
        self.assertIsNone(updates.git_update(app))
        publish('VERSION', '1.0.1')
        version, commit, blocker = updates.git_update(app)
        self.assertEqual((version, blocker), ('1.0.1', ''))
        (app / 'VERSION').write_text('edited')
        self.assertEqual(updates.git_update(app)[2], updates.LOCAL_CHANGES)
        git(app, 'checkout', '-q', '--', 'VERSION')
        git(app, 'switch', '-qc', 'work')
        self.assertEqual(updates.git_update(app)[2], updates.NOT_MAIN)
        git(app, 'switch', '-q', 'main')
        self.assertEqual((app / 'VERSION').read_text(), '1.0.0')  # checking never changes files
        self.assertIn('Update installed', self.helper('git', commit))
        self.assertEqual(git(app, 'rev-parse', 'HEAD'), commit)
        publish('requirements.txt', 'new==1')
        self.assertEqual(updates.git_update(app)[2], updates.NEEDS_SETUP)


class BridgeTests(unittest.TestCase):
    setUp = test_sessions.UITests.setUp
    tearDown = test_sessions.UITests.tearDown

    def test_start_up_check_is_off_by_default(self):
        self.assertEqual(self.ui.advanced['check_updates'].get(), '0')
        updater = Updater()
        with patch.object(updater, 'check') as check, patch.object(updater, 'finish_last') as finish:
            updater.begin(check=False)
            for _ in range(100):
                if finish.called:
                    break
                time.sleep(0.01)
        finish.assert_called_once()
        check.assert_not_called()

    def test_install_waits_for_answers_then_closes_the_app(self):
        from glass_bridge import GlassBridge

        bridge = GlassBridge(self.ui)
        try:
            bridge.updates.install = Mock(return_value=True)
            self.ui.close = Mock()
            self.ui.jobs = {1: dict(done=False)}
            bridge.command({'action': 'update_install'})
            bridge.updates.install.assert_not_called()
            self.assertEqual(bridge.updates.snapshot()['message'], updates.BUSY)
            self.ui.jobs = {1: dict(done=True)}
            bridge.command({'action': 'update_install'})
            self.ui.close.assert_called_once()
            with patch.object(self.ui, 'save_preferences'):
                bridge.settings({'check_updates': '1'})
                self.assertEqual(self.ui.advanced['check_updates'].get(), '1')
                with self.assertRaises(ValueError):
                    bridge.settings({'check_updates': 'yes'})
        finally:
            bridge.close()


if __name__ == '__main__':
    unittest.main()
