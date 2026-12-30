"""Model catalogs for the local-login CLI providers."""

import json
import threading
import tkinter as tk
import providers

CLI_PRESETS = {providers.CLAUDE: ['sonnet', 'opus', 'haiku']}


class CliModels:
    def init_cli_models(self):
        self.cli_catalogs = {}
        self.cli_loading = set()
        self.cli_model_note = tk.StringVar(value=providers.Provider('').model_note)
        for key in providers.MODEL_OPTIONS:
            self.advanced[key].trace_add('write', lambda *_: self.schedule_save())

    def cli_key(self, provider=None):
        return providers.model_option(provider or self.provider.get())

    def cli_models(self, provider=None):
        """Model IDs to offer for a CLI provider: its catalog, or the saved model."""
        provider = provider or self.provider.get()
        value = self.advanced[self.cli_key(provider)].get()
        return list(self.cli_catalogs.get(provider, CLI_PRESETS.get(provider, [value] if value else [])))

    def cli_catalog_note(self, provider):
        if provider in self.cli_catalogs:
            return '目录来源：最近一次成功获取。'
        if provider in CLI_PRESETS:
            return '目录来源：内置预设，尚未验证可用性。'
        return '尚未获取账号模型目录，请刷新或手动填写模型 ID。'

    def cli_row_note(self, provider, result=''):
        """The one hint under the Settings model picker; the custom ID field is just below it."""
        if provider in self.cli_catalogs or provider in CLI_PRESETS:
            parts = [self.cli_catalog_note(provider), result]
        else:
            parts = [result or '尚未获取账号模型目录。可刷新模型，或直接填写模型 ID。']
        return ' '.join(part for part in [*parts, providers.get(provider).model_note] if part)

    def show_cli_model(self, provider):
        self.cli_model_note.set(self.cli_row_note(provider))

    def default_cli_model(self):
        self.advanced[self.cli_key()].set('')

    def refresh_cli_models(self, provider=None):
        provider = provider or self.provider.get()
        if provider in self.cli_loading:
            return
        self.cli_loading.add(provider)
        if provider == self.provider.get():
            self.cli_model_note.set('正在读取账号模型目录…')

        def read():
            try:
                models, extra = providers.read_cli_models(provider, details=True)
                if provider == providers.CODEX:
                    self.events.put(('codex_capabilities', extra))
                    extra = None
                self.events.put(('cli_models', (provider, models, extra or '', '')))
            except Exception:
                self.events.put(
                    ('cli_models', (provider, [], '', '目录读取失败，请检查该 CLI 的登录和网络；仍可手动输入模型 ID。'))
                )

        threading.Thread(target=read, daemon=True).start()

    def adopt_model_families(self):
        """Move choices saved as Antigravity effort-level IDs (x-high) to their family (x)."""
        from antigravity_support import effort_levels, family_of

        provider = providers.ANTIGRAVITY
        options = [self.cli_key(provider)]
        if (self.advanced['caption_provider'].get() or self.provider.get()) == provider:
            options.append('caption_model')
        for option in options:
            saved = self.advanced[option].get()
            family = family_of(saved)
            if family:
                chosen = self.reasoning_settings.get(provider + '|' + saved)
                if chosen:
                    self.reasoning_settings.setdefault(provider + '|' + family, chosen)
                self.advanced[option].set(family)
        # A family is hidden when every one of its levels was.
        try:
            hidden = json.loads(self.advanced['hidden_models'].get() or '{}')
        except ValueError:
            return
        old = hidden.get(provider, [])
        families = {family_of(model) for model in old} - {''}
        if families:
            gone = [f for f in sorted(families) if all(f'{f}-{level}' in old for level in effort_levels(f))]
            hidden[provider] = [model for model in old if not family_of(model)] + gone
            from provider_scan import hidden_models_value

            self.advanced['hidden_models'].set(hidden_models_value(json.dumps(hidden, ensure_ascii=False)))

    def receive_cli_models(self, result):
        provider, models, raw, error = result
        self.cli_loading.discard(provider)
        self.cli_catalog_text = ''
        if not error:
            self.keep_catalog(provider, models)
        else:
            self.catalog_errors[provider] = error
        if not error and provider == providers.ANTIGRAVITY:
            self.adopt_model_families()
        if self.provider.get() == provider:
            self.cli_model_note.set(
                self.cli_row_note(provider, error or f'已读取 {len(models)} 个模型；可用权限以账号为准。')
            )
        if raw and not models:
            self.cli_catalog_text = raw
