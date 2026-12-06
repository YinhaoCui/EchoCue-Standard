"""Repository rules that used to live only in prose docs, enforced here instead.

Each test names the rule it replaces. If one fails, fix the code or the doc it
points at; do not loosen the check without deciding the rule itself changed.
"""

import ast
from collections import Counter
import io
from pathlib import Path
import re
import subprocess
import sys
import tokenize
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
CJK = re.compile('[㐀-鿿豈-﫿]')
sys.path.insert(0, str(ROOT / 'app'))
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
# User-facing translations: the Chinese README, and release notes, which become the bilingual GitHub release text.
TRANSLATIONS = ('README_ZH.md', 'docs/releases/')


def tracked(*patterns):
    try:
        out = subprocess.run(
            ['git', 'ls-files', *patterns], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', check=True
        ).stdout
        files = [ROOT / line for line in out.splitlines() if line]
    except (OSError, subprocess.CalledProcessError):  # source ZIP without .git
        skip = {'vendor', 'runtime', 'dist', 'work', 'data', '.git'}
        files = [
            p for pattern in patterns for p in ROOT.glob('**/' + pattern) if not skip & set(p.relative_to(ROOT).parts)
        ]
    return [p for p in files if p.is_file()]


def prose(markdown):
    """Markdown text with fenced blocks and inline code removed."""
    markdown = re.sub(r'^```.*?^```', '', markdown, flags=re.S | re.M)
    return re.sub(r'`[^`\n]*`', '', markdown)


def english_prose(markdown):
    """Prose that must be English: link targets, images and the language-switch link are not prose."""
    return re.sub(r'\[中文\]\(README_ZH\.md\)|!\[[^\]]*\]\([^)]*\)|\]\([^)\s]+\)', '', prose(markdown))


class ReleaseContract(unittest.TestCase):
    """Replaces README 'To publish, update VERSION ...' and the stale version lines in README/docs."""

    def test_version_has_release_notes_and_changelog_entry(self):
        self.assertRegex(VERSION, r'^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9]+)*$')  # same as the publish job
        notes = ROOT / 'docs/releases' / f'{VERSION}.md'
        self.assertTrue(notes.is_file(), f'publish job needs {notes.relative_to(ROOT)}')
        self.assertIn(f'## {VERSION}', (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8'))

    def test_landing_docs_do_not_hard_code_a_release_version(self):
        # VERSION is the single source; a copied version number in an index goes stale.
        for name in ('README.md', 'README_ZH.md', 'docs/README.md', 'docs/BUILDING.md'):
            path = ROOT / name
            if path.is_file():
                # Commands in code (pinned tool versions) are not release versions.
                text = prose(path.read_text(encoding='utf-8'))
                self.assertNotRegex(text, r'(?<![\w.@])\d+\.\d+\.\d+(?![\w.])', name)


class DocsContract(unittest.TestCase):
    """Replaces 'Documentation, code comments, and docstrings use English' and keeps doc cross-links alive."""

    def test_markdown_relative_links_resolve(self):
        broken = []
        for path in tracked('*.md'):
            for target in re.findall(r'\]\(([^)\s]+)\)', prose(path.read_text(encoding='utf-8'))):
                if re.match(r'[a-z]+:', target) or target.startswith('#'):
                    continue
                if not (path.parent / target.split('#')[0]).exists():
                    broken.append(f'{path.relative_to(ROOT)} -> {target}')
        self.assertEqual(broken, [])

    def test_docs_prose_is_english(self):
        # Chinese UI labels and runtime values belong in `code spans`.
        offenders = [
            str(p.relative_to(ROOT))
            for p in tracked('*.md')
            if not p.relative_to(ROOT).as_posix().startswith(TRANSLATIONS)
            and CJK.search(english_prose(p.read_text(encoding='utf-8')))
        ]
        self.assertEqual(offenders, [])

    def test_python_comments_and_docstrings_are_english(self):
        # Chinese string literals are runtime data (UI text, saved setting keys) and stay.
        offenders = []
        for path in tracked('*.py'):
            source = path.read_text(encoding='utf-8')
            for token in tokenize.generate_tokens(io.StringIO(source).readline):
                if token.type == tokenize.COMMENT and CJK.search(token.string):
                    offenders.append(f'{path.relative_to(ROOT)}:{token.start[0]}')
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    doc = ast.get_docstring(node, clean=False)
                    if doc and CJK.search(doc):
                        offenders.append(f'{path.relative_to(ROOT)}:{getattr(node, "lineno", 1)} docstring')
        self.assertEqual(offenders, [])


class ShortcutContract(unittest.TestCase):
    """Replaces the hand-maintained README shortcut tables drifting from hotkey_settings.DEFAULTS."""

    def test_readme_tables_list_every_default_shortcut(self):
        from hotkey_settings import DEFAULTS

        for name in ('README.md', 'README_ZH.md'):
            readme = (ROOT / name).read_text(encoding='utf-8')
            cells = re.findall(r'^\|\s*`?(Ctrl[^|`]+?)`?\s*\|', readme, re.M)
            self.assertEqual({re.sub(r'\s+', '', c) for c in cells}, set(DEFAULTS.values()), name)


class WebUiContract(unittest.TestCase):
    """Replaces GLASS_UI.md claims: no runtime network requests, model text never rendered as HTML."""

    WEB = ROOT / 'app/web'

    def sources(self):
        return [p for p in self.WEB.iterdir() if p.suffix in ('.js', '.html', '.css')]

    def test_no_remote_urls(self):
        for path in self.sources():
            urls = [
                u
                for u in re.findall(r'https?://[^\s"\')]+', path.read_text(encoding='utf-8'))
                if not u.startswith('http://www.w3.org/')
            ]
            self.assertEqual(urls, [], path.name)

    def test_html_sinks_only_take_static_literals(self):
        sink = re.compile(r'\.(innerHTML|outerHTML)\s*[+]?=|insertAdjacentHTML\(|document\.write\(')
        # One string literal, possibly on the next line after the formatter wrapped it.
        static = re.compile(r"\.innerHTML\s*=\s*('[^'`\n]*'|\"[^\"`\n]*\")\s*;")
        for path in self.WEB.glob('*.js'):
            lines = [
                line.split('//')[0] if not line.lstrip().startswith('//') else ''
                for line in path.read_text(encoding='utf-8').splitlines()
            ]
            for number, code in enumerate(lines, 1):
                statement = code + (lines[number].strip() if number < len(lines) else '')
                for match in sink.finditer(code):
                    self.assertTrue(
                        static.match(statement, match.start()), f'{path.name}:{number} builds HTML from data'
                    )

    def test_referenced_icons_are_bundled(self):
        names = set()
        for path in self.sources():
            names |= set(re.findall(r'icons/([a-z0-9-]+)\.svg', path.read_text(encoding='utf-8')))
        self.assertTrue((self.WEB / 'icons/LICENSE.txt').is_file())
        self.assertEqual(sorted(n for n in names if not (self.WEB / 'icons' / f'{n}.svg').is_file()), [])


class CliIsolationContract(unittest.TestCase):
    """Replaces TOKEN_OPTIMIZATIONS.md 'CLI context isolation' bullets."""

    def test_codex_child_reads_no_project_docs_skills_or_tools(self):
        from codex_service import CodexService

        command = ' '.join(CodexService('codex', ROOT).command)
        for flag in (
            'project_doc_max_bytes=0',
            'features.skip_host_skill_discovery=true',
            'features.memories=false',
            'features.shell_tool=false',
            'mcp_servers={}',
            'cli_instructions.md',
        ):
            self.assertIn(flag, command)

    def test_claude_child_has_no_tools_settings_or_slash_commands(self):
        import claude_support

        with (
            patch.object(claude_support, 'find_claude', return_value='claude'),
            patch.object(claude_support.subprocess, 'Popen', side_effect=RuntimeError('captured')) as popen,
        ):
            with self.assertRaises(RuntimeError):
                claude_support._start(ROOT / 'work/test-contracts', '', '自动', '自动')
        args = popen.call_args.args[0]
        instructions = (ROOT / 'app/cli_instructions.md').read_text(encoding='utf-8')
        for flag, value in (('--tools', ''), ('--setting-sources', ''), ('--system-prompt', instructions)):
            self.assertEqual(args[args.index(flag) + 1], value)
        self.assertIn('--disable-slash-commands', args)
        self.assertIn('--strict-mcp-config', args)


class EnglishCatalogContract(unittest.TestCase):
    """Chinese UI text from the data tables needs an English entry, or the English interface shows Chinese."""

    def test_table_text_has_english_entries(self):
        import hotkey_settings
        import model_catalog
        import providers
        from locale_catalog import EN

        texts = [*hotkey_settings.LABELS.values(), *model_catalog.CATEGORIES]
        for p in providers.PROVIDERS.values():
            texts += [p.note, p.model_note, p.default_model]
        for models in model_catalog.CATALOG.values():
            for tags, note in models.values():
                texts += [note, *tags.split(',')]
        missing = sorted({t for t in texts if t and CJK.search(t) and t not in EN})
        self.assertEqual(missing, [], 'add English entries to app/locale_catalog.py')


class ProviderTableRatchet(unittest.TestCase):
    """Replaces 'other modules ask providers.py instead of repeating provider names'.

    Names are still repeated in the files below. The ratchet stops new
    repetitions; lower a count when you remove some.
    """

    BASELINE = {
        'account_support.py': 1,
        'answer_jobs.py': 3,
        'answer_runner.py': 1,
        'api_clients.py': 12,
        'audio_answer.py': 13,
        'claude_support.py': 1,
        'glass_bridge.py': 3,
        'kiro_support.py': 1,
        'model_catalog.py': 12,
        'reasoning_support.py': 15,
        'speed_test.py': 2,
        'usage_ui.py': 10,
    }

    def test_provider_name_literals_do_not_spread(self):
        import providers

        names = '|'.join(re.escape(n) for n in providers.NAMES)
        literal = re.compile(rf"""['"]({names})['"]""")
        counts = Counter()
        for path in (ROOT / 'app').glob('*.py'):
            if path.name != 'providers.py':
                text = path.read_text(encoding='utf-8')
                counts[path.name] = sum(len(literal.findall(line)) for line in text.splitlines())
        grown = {f: (n, self.BASELINE.get(f, 0)) for f, n in counts.items() if n > self.BASELINE.get(f, 0)}
        self.assertEqual(grown, {}, 'use the constants/helpers in providers.py instead of provider name strings')


if __name__ == '__main__':
    unittest.main()
