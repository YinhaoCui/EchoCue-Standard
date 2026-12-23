"""Synthetic model latency test, isolated from transcript and personal context."""

import app_log


import threading
import time
import uuid
import tkinter as tk
from session_support import Cancelled
from token_usage import normalize_usage
from reasoning_support import choices
from model_catalog import select_models
import providers

PROMPT = (
    '编程测速题：使用 Python 实现 unique_in_order(items)，对整数列表去重并保持首次出现的顺序。'
    '要求时间复杂度 O(n)，不修改输入列表，不使用第三方库。'
    '给出完整函数，以及空列表、重复元素、负数三种情况的 assert 测试。'
    '只输出一个 Python 代码块，不附加解释，不调用工具或执行代码。'
)
EN_PROMPT = (
    'Implement Python unique_in_order(items): deduplicate an integer list while preserving first occurrence order. '
    'Use O(n) time, do not mutate the input and use no third-party libraries. '
    'Provide the complete function and assert tests for empty lists, duplicates and negative numbers. '
    'Output one Python code block only, without explanation, tools or code execution.'
)


def benchmark_prompt(provider, model):
    from prompt_language import language, choose

    return choose(language(provider, model), PROMPT, EN_PROMPT)


BENCHMARK_ID = 'python-unique-in-order-v1'


def measure(generate, streaming=True):
    started = time.perf_counter()
    first = None
    pieces = []
    usage = {}
    status = '完成'
    error = ''

    def emit(text):
        nonlocal first
        if text:
            if first is None:
                first = time.perf_counter() - started
            pieces.append(text)

    def report(value):
        if isinstance(value, dict):
            usage.clear()
            usage.update(value)

    try:
        generate(emit, report)
        if not pieces:
            raise RuntimeError('未收到答案文字')
        if any('达到模型输出上限' in piece for piece in pieces):
            status = '输出截断'
    except Cancelled:
        status = '已取消'
    except Exception as exc:
        status = '失败'
        error = str(exc)
    elapsed = time.perf_counter() - started
    text = ''.join(pieces)
    normalized = normalize_usage(usage)
    return {
        'first': first if streaming else None,
        'elapsed': elapsed,
        'characters': len(text),
        'chars_per_second': len(text) / elapsed if elapsed else 0,
        'output_tokens': normalized.get('output'),
        'usage': usage,
        'status': status,
        'error': error,
        'text': text,
    }


class SpeedTestUI:
    def inline_speed_command(self, action, data):
        """Use the existing benchmark without creating a Tk window."""
        if not hasattr(self, 'speed_provider'):
            self.speed_provider = tk.StringVar(master=self.root, value=self.provider.get())
            self.speed_model = tk.StringVar(master=self.root)
            self.speed_status = tk.StringVar(master=self.root)
            self.speed_effort = tk.StringVar(master=self.root, value=self.reasoning_selection.get())
            self.speed_mode = tk.StringVar(master=self.root, value=self.answer_mode.get())
            self.speed_fast = tk.BooleanVar(master=self.root, value=self.fast_mode.get())
            self.speed_models, self.speed_catalogs, self.speed_results = {}, {}, []
            self.speed_editing = None
            self.change_speed_provider()
        if action == 'speed_cancel':
            self.cancel_speed_test()
            return
        if getattr(self, 'speed_busy', False):
            return
        provider = data.get('provider', self.speed_provider.get())
        if provider not in providers.NAMES:
            raise ValueError('Unknown benchmark provider')
        model = data.get('model', self.speed_model.get())
        if not isinstance(model, str) or len(model) > 256 or any(ord(c) < 32 for c in model):
            raise ValueError('Invalid benchmark model')
        mode = data.get('mode', self.speed_mode.get())
        if mode not in ('快速', '推理', 'Coding'):
            raise ValueError('Invalid benchmark mode')
        if provider != self.speed_provider.get():
            self.speed_provider.set(provider)
            self.change_speed_provider()
        if 'model' in data:
            self.speed_model.set(model.strip())
        self.update_speed_effort()
        if 'effort' in data:
            if data['effort'] not in choices(provider, self.speed_model.get(), self.codex_capabilities):
                raise ValueError('Invalid benchmark reasoning effort')
            self.speed_effort.set(data['effort'])
        self.speed_mode.set(mode)
        if 'fast' in data:
            self.speed_fast.set(data['fast'] is True)
        if action == 'speed_start':
            self.start_speed_test()
        elif action == 'speed_refresh':
            self.refresh_speed_models()

    def inline_speed_state(self):
        if not hasattr(self, 'speed_provider'):
            return None
        return dict(
            provider=self.speed_provider.get(),
            model=self.speed_model.get(),
            models=self.speed_catalog(self.speed_provider.get()),
            effort=self.speed_effort.get(),
            efforts=choices(self.speed_provider.get(), self.speed_model.get(), self.codex_capabilities),
            mode=self.speed_mode.get(),
            fast=self.speed_fast.get(),
            busy=getattr(self, 'speed_busy', False),
            status=self.locale.t(self.speed_status.get()),
            results=getattr(self, 'speed_results', []),
        )

    def speed_key(self, provider):
        return (
            self.key.get().strip()
            if self.api_editing == provider
            else self.api_settings.get(provider, {}).get('key', '')
        )

    def change_speed_provider(self):
        if self.speed_editing is not None:
            self.speed_models[self.speed_editing] = self.speed_model.get()
        provider = self.speed_provider.get()
        self.speed_editing = provider
        if providers.is_cli(provider):
            initial = self.advanced[self.cli_key(provider)].get()
        else:
            initial = (
                self.model.get()
                if provider == self.api_editing
                else self.api_settings.get(provider, {}).get('model', '')
            )
        self.speed_status.set(self.speed_catalog_note(provider))
        self.speed_model.set(self.speed_models.get(provider, initial))
        self.speed_effort.set(self.reasoning_settings.get(provider + '|' + self.speed_model.get(), '自动'))
        self.update_speed_effort()

    def update_speed_effort(self):
        values = choices(self.speed_provider.get(), self.speed_model.get(), self.codex_capabilities)
        if self.speed_effort.get() not in values:
            self.speed_effort.set('自动')

    def speed_catalog_key(self, provider):
        return provider if providers.is_cli(provider) else self.model_catalog_key(provider)

    def speed_catalog(self, provider):
        key = self.speed_catalog_key(provider)
        if key in self.speed_catalogs:
            return self.speed_catalogs[key]
        return (
            self.cli_models(provider)
            if providers.is_cli(provider)
            else select_models(provider, self.discovered_models.get(key))
        )

    def speed_catalog_note(self, provider):
        if self.speed_catalog_key(provider) in self.speed_catalogs:
            return '目录来源：最近一次成功获取。'
        return self.cli_catalog_note(provider) if providers.is_cli(provider) else self.model_catalog_note(provider)

    def refresh_speed_models(self):
        import audio_answer as a

        provider = self.speed_provider.get()
        key = self.speed_key(provider)
        catalog_key = self.speed_catalog_key(provider)
        base = self.advanced['lm_base'].get()
        if providers.requires_key(provider) and not key:
            self.speed_status.set('请先在主窗口设置该平台的 API Key。')
            return
        self.speed_status.set('正在读取 ' + provider + ' 模型目录…')

        def read():
            try:
                if providers.is_cli(provider):
                    models = providers.read_cli_models(provider)[0]
                else:
                    models = select_models(provider, a.list_provider_models(provider, key, base=base))
                self.events.put(('speed_models', (provider, catalog_key, models, '')))
            except Exception:
                self.events.put(
                    (
                        'speed_models',
                        (
                            provider,
                            catalog_key,
                            [],
                            '目录读取失败；保留原列表，请检查登录、Key 和网络，也可手动填写模型 ID。',
                        ),
                    )
                )

        threading.Thread(target=read, daemon=True).start()

    def receive_speed_models(self, value):
        provider, catalog_key, models, error = value
        if not error:
            self.speed_catalogs[catalog_key] = models
        if not error and models and provider == providers.ANTIGRAVITY:
            from antigravity_support import set_model_catalog

            set_model_catalog(models)
        if self.speed_provider.get() != provider or catalog_key != self.speed_catalog_key(provider):
            return
        self.speed_status.set(
            self.speed_catalog_note(provider) + ' ' + (error or f'已读取 {len(models)} 个模型；请选择或输入模型 ID。')
        )

    def cancel_speed_test(self):
        if getattr(self, 'speed_cancel', None):
            self.speed_cancel.set()

    def start_speed_test(self):
        import audio_answer as a

        if getattr(self, 'speed_busy', False):
            return
        provider = self.speed_provider.get()
        key = self.speed_key(provider)
        options = {k: v.get() for k, v in self.advanced.items()}
        model = self.speed_model.get().strip()
        effort = self.speed_effort.get()
        if provider == providers.ANTIGRAVITY:
            from antigravity_support import resolve_model

            try:
                model = resolve_model(model, effort)
            except ValueError as exc:
                self.speed_status.set(str(exc))
                return
        if providers.requires_key(provider) and not key:
            self.speed_status.set('请先在主窗口填写 API Key。')
            return
        if provider in a.API_PROVIDERS and (not model or model == '选择或刷新本地模型'):
            self.speed_status.set('请先选择回答模型。')
            return
        reasoning = self.speed_mode.get() in ('推理', 'Coding')
        fast = self.speed_fast.get() and not reasoning
        self.speed_cancel = cancel = threading.Event()
        self.speed_busy = True
        self.speed_started = time.monotonic()
        self.speed_target = provider + ' / ' + (model or '默认')
        prompt = benchmark_prompt(provider, model)

        def generate(emit, usage):
            # Codex builds its own answer-only prompt around the benchmark question.
            providers.answer(
                providers.AnswerRequest(
                    provider=provider,
                    model=model,
                    cancel=cancel,
                    emit=emit,
                    transcript=prompt,
                    prompt=None if provider == providers.CODEX else prompt,
                    key=key,
                    base=options['lm_base'],
                    on_usage=usage,
                    timeout=120,
                    effort=effort,
                    reasoning=reasoning,
                    fast=fast,
                )
            )

        def work():
            result = measure(generate, streaming=True)
            if cancel.is_set():
                result['status'] = '已取消'
            if key:
                result['error'] = app_log.redact(result['error'], key)
            result.update(
                provider=provider,
                model=model or '默认',
                effort=effort,
                time=time.strftime('%H:%M:%S'),
                benchmark=BENCHMARK_ID,
            )
            try:
                self.token_ledger.record(
                    self.session_id + ':speed-' + uuid.uuid4().hex,
                    provider,
                    model or '默认',
                    result['usage'],
                    '测速' + result['status'],
                )
            except Exception:
                self.events.put(('usage_save_error', '测速用量保存失败。'))
            self.events.put(('usage_updated', ''))
            self.events.put(('speed_result', result))

        self.speed_worker = threading.Thread(target=work, daemon=True)
        self.speed_worker.start()

    def receive_speed_result(self, result):
        self.speed_busy = False
        self.speed_results.append(result)
        self.speed_status.set(
            result['status']
            + ' · '
            + (result['error'] or '已记录用量。测试只代表本次编程题；结果不自动执行或判定代码正确性。')
        )
