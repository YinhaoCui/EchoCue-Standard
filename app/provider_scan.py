"""Which answer providers this computer can use. Looks only at local files, saved
keys and a local port: no login check, no model request, nothing leaves the machine."""

import json
from pathlib import Path
import socket
import threading
from urllib.parse import urlsplit

import providers


def _installed(find):
    try:
        return bool(find())
    except Exception:  # each finder raises its own install hint
        return False


def scan_tools():
    """{name: found} for the local-login CLIs and an LM Studio installation."""
    from antigravity_support import find_antigravity
    from api_clients import find_codex
    from claude_support import find_claude
    from kiro_support import find_kiro

    home = Path.home()
    return {
        providers.CODEX: _installed(find_codex),
        providers.ANTIGRAVITY: _installed(find_antigravity),
        providers.CLAUDE: _installed(find_claude),
        providers.KIRO: _installed(find_kiro),
        providers.LM_STUDIO: any(
            path.is_file()
            for path in (home / '.lmstudio/bin/lms.exe', home / 'AppData/Local/Programs/LM Studio/LM Studio.exe')
        ),
    }


def server_running(base, timeout=0.3):
    """True when something listens at the LM Studio address. It may be another local machine."""
    try:
        url = urlsplit(base)
        with socket.create_connection((url.hostname, url.port or 80), timeout=timeout):
            return True
    except (OSError, ValueError, TypeError):
        return False


def visibility_value(value):
    """Validate the saved show/hide choices: JSON {provider: '1' or '0'}, '' for none."""
    if value in ('', None):
        return ''
    choices = json.loads(value)
    if not isinstance(choices, dict) or not all(
        name in providers.PROVIDERS and shown in ('0', '1') for name, shown in choices.items()
    ):
        raise ValueError('Invalid provider choices')
    return json.dumps(choices, ensure_ascii=False, separators=(',', ':')) if choices else ''


def hidden_models_value(value):
    """Validate the saved hidden models: JSON {provider: [model ID, ...]}, '' for none."""
    if value in ('', None):
        return ''
    hidden = json.loads(value)
    if not isinstance(hidden, dict) or not all(
        name in providers.PROVIDERS
        and isinstance(models, list)
        and len(models) <= 2000
        and all(isinstance(model, str) and 0 < len(model) <= 256 for model in models)
        for name, models in hidden.items()
    ):
        raise ValueError('Invalid model choices')
    hidden = {name: models for name, models in hidden.items() if models}
    return json.dumps(hidden, ensure_ascii=False, separators=(',', ':')) if hidden else ''


class ProviderScan:
    """Mixed into App. Tools are scanned at start and on request; keys are read live."""

    def init_provider_scan(self):
        self.provider_tools = scan_tools()
        self.catalog_loading = set()  # API providers whose list the Model list panel is reading
        self.catalog_errors = {}  # {provider: why its model list could not be read}
        # A first run starts on a provider this computer has, not on a missing default.
        if not self.saved.get('provider') and not self.provider_found(self.provider.get()):
            usable = next((name for name in providers.NAMES if self.provider_found(name)), None)
            if usable:
                self.provider.set(usable)
        self.restore_catalogs()
        self.probe_lm_studio()

    def restore_catalogs(self):
        """Show the lists read last time. Each is checked once when it is first looked at."""
        import audio_answer as a
        from catalog_cache import CatalogCache

        self.catalog_cache = CatalogCache(Path(a.SETTINGS_FILE).with_name('model_catalogs.json'))
        self.catalog_stale = set()  # shown from the cache, not checked yet
        self.catalog_revision = {}  # {provider: how often its list has changed on screen}
        for name in providers.NAMES:
            if not self.provider_found(name):
                continue
            identity = name if providers.is_cli(name) else self.model_catalog_key(name)
            entry = self.catalog_cache.get(identity)
            if not entry:
                continue
            models = entry['models']
            if name == providers.ANTIGRAVITY:
                from antigravity_support import set_model_catalog

                models = set_model_catalog(models)
            if name == providers.CODEX and isinstance(entry.get('levels'), dict):
                self.codex_capabilities = entry['levels']
            (self.cli_catalogs if providers.is_cli(name) else self.discovered_models)[identity] = models
            self.catalog_stale.add(identity)

    def keep_catalog(self, identity, models):
        """Adopt a list that has just been read, and remember it for the next start."""
        cli = isinstance(identity, str)
        provider = identity if cli else identity[0]
        store = self.cli_catalogs if cli else self.discovered_models
        if store.get(identity) != models:
            self.catalog_revision[provider] = self.catalog_revision.get(provider, 0) + 1
        store[identity] = models
        self.catalog_stale.discard(identity)
        self.catalog_errors.pop(provider, None)
        if provider == providers.ANTIGRAVITY:
            from antigravity_support import full_catalog

            models = full_catalog()  # with its effort levels
        if models:
            self.catalog_cache.update(identity, models=list(models))

    def catalog_unchecked(self, provider):
        identity = provider if providers.is_cli(provider) else self.model_catalog_key(provider)
        return self.catalog_size(provider) is None or identity in self.catalog_stale

    def scan_providers(self):
        self.provider_tools = scan_tools()
        self.probe_lm_studio()

    def probe_lm_studio(self):
        if self.provider_tools[providers.LM_STUDIO]:
            return
        tools, base = self.provider_tools, providers.api_base(providers.LM_STUDIO, self.advanced['lm_base'].get())

        def probe():
            if server_running(base):
                tools[providers.LM_STUDIO] = True

        threading.Thread(target=probe, daemon=True).start()

    def provider_found(self, name):
        if name in self.provider_tools:
            return self.provider_tools[name]
        key = self.key.get() if name == self.api_editing else self.api_settings.get(name, {}).get('key', '')
        return bool(key.strip())

    def provider_list(self):
        """Every provider in list order: found here, shown in pickers, and chosen by hand or not."""
        try:
            chosen = json.loads(self.advanced['provider_visibility'].get() or '{}')
        except ValueError:
            chosen = {}
        current = self.provider.get()
        rows = []
        for name in providers.NAMES:
            found = self.provider_found(name)
            shown = chosen[name] == '1' if name in chosen else found
            rows.append(
                dict(
                    name=name,
                    found=found,
                    key=providers.requires_key(name),
                    shown=shown or name == current,
                    current=name == current,
                    chosen=name in chosen,
                    models=self.catalog_size(name),
                    revision=self.catalog_revision.get(name, 0),
                    note=self.catalog_note(name),
                    failed=name in self.catalog_errors,
                )
            )
        return rows

    def shown_providers(self):
        return [row['name'] for row in self.provider_list() if row['shown']]

    def hidden_models(self, provider):
        try:
            return set(json.loads(self.advanced['hidden_models'].get() or '{}').get(provider, ()))
        except (ValueError, AttributeError):
            return set()

    def visible_models(self, provider, models, current=''):
        """What a picker offers: the catalog without hidden models, but never without the one in use."""
        hidden = self.hidden_models(provider)
        return [model for model in models if model not in hidden or model == current]

    def managed_models(self, provider, retry=False):
        """One provider's catalog for the Model list panel; an unread one starts loading."""
        if provider not in providers.PROVIDERS:
            raise ValueError('Unknown provider')
        if self.catalog_unchecked(provider) and (retry or provider not in self.catalog_errors):
            self.load_catalog(provider)
        models = [model for model in self.known_models(provider) if model]
        hidden = self.hidden_models(provider)
        return dict(
            models=[dict(id=model, shown=model not in hidden) for model in models],
        )

    def load_catalog(self, provider):
        """Read any provider's model list in the background. Lists models only; no model request."""
        if not self.provider_found(provider) or self.catalog_busy(provider):
            return
        self.catalog_errors.pop(provider, None)
        if providers.is_cli(provider):
            self.refresh_cli_models(provider)
            return
        import app_log
        import audio_answer as a

        catalog_key = self.model_catalog_key(provider)
        key, base = catalog_key[1], self.advanced['lm_base'].get()
        self.catalog_loading.add(provider)

        def work():
            try:
                result = a.list_provider_models(provider, key, base=base), None
            except Exception as exc:
                result = None, app_log.redact(exc, key)
            self.events.put(('catalog_loaded', (provider, catalog_key, *result)))

        threading.Thread(target=work, daemon=True).start()

    def catalog_busy(self, provider):
        return (
            provider in self.cli_loading
            or provider in self.catalog_loading
            or (self.refresh_busy and provider == self.api_editing)
        )

    def catalog_note(self, provider):
        """Why the Model list panel may not show everything; '' once the full list is there."""
        zh = self.locale.language == 'zh'
        if self.catalog_size(provider) is not None:
            return ''
        if self.catalog_busy(provider):
            return '正在读取全部模型…' if zh else 'Reading all models…'
        if not self.provider_found(provider):
            if providers.requires_key(provider):
                return (
                    '填写该平台的 API Key 后才能读取全部模型。'
                    if zh
                    else 'All models can be read once an API key is saved.'
                )
            return (
                '本机没有安装该平台，无法读取全部模型。' if zh else 'Not installed here, so its models cannot be read.'
            )
        if provider == providers.LM_STUDIO and provider in self.catalog_errors:
            return self.lm_studio_down()
        return self.locale.t(self.catalog_errors.get(provider, ''))

    def lm_studio_down(self):
        return (
            'LM Studio 没有响应。请先打开它的本地服务，再重试。'
            if self.locale.language == 'zh'
            else 'LM Studio is not responding. Start its local server, then try again.'
        )

    def known_models(self, provider):
        if providers.is_cli(provider):
            return self.cli_models(provider)
        from model_catalog import select_models

        return select_models(provider, self.discovered_models.get(self.model_catalog_key(provider)))

    def catalog_size(self, provider):
        """How many models the provider listed, or None while only presets are known."""
        if providers.is_cli(provider):
            return len(self.cli_catalogs[provider]) if provider in self.cli_catalogs else None
        key = self.model_catalog_key(provider)
        return len(self.known_models(provider)) if key in self.discovered_models else None

    def answer_model_status(self):
        """(one plain line about the answer provider's models, whether a refresh can work)."""
        zh, provider = self.locale.language == 'zh', self.provider.get()
        from reasoning_support import choices

        # The provider's note is about effort levels; some models have none.
        levels = choices(provider, self.reasoning_identity()[1], self.codex_capabilities)[2:]
        note = self.locale.t(providers.get(provider).model_note) if levels else ''
        size = self.catalog_size(provider)
        if providers.is_cli(provider) and not self.provider_found(provider):
            return (
                '本机没有安装这个平台的命令行工具，安装并登录后点“重新检测”。'
                if zh
                else "This provider's command-line tool is not installed. Install it, sign in, then scan again."
            ), False
        if providers.requires_key(provider) and not self.provider_found(provider):
            return '先填写 API Key，才能使用这个平台。' if zh else 'Enter an API key to use this provider.', False
        if self.catalog_busy(provider):
            if size is None:
                return '正在读取模型列表…' if zh else 'Reading the model list…', False
            return (f'共 {size} 个模型，正在核对是否有更新…' if zh else f'{size} models. Checking for changes…'), False
        if provider == providers.LM_STUDIO and provider in self.catalog_errors:
            text = self.lm_studio_down()
        elif provider in self.catalog_errors:
            text = self.locale.t(self.catalog_errors[provider])
            if size:
                text += ' 现在显示的是上次的列表。' if zh else ' Showing the list from last time.'
        elif size is not None:
            text = f'已读取 {size} 个模型。' if zh else f'{size} models read from the provider.'
        else:
            text = (
                '这是内置列表，点“刷新模型”读取最新的。'
                if zh
                else 'This is a built-in list. Select Refresh models for the latest.'
            )
        return ' '.join(part for part in (text, note) if part), True
