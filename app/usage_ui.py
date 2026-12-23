"""Token usage summaries, provider balances and account quotas."""

import app_log
import json
import threading
import time
import urllib.error
import urllib.request
import providers


def deepseek_balance(key, provider=providers.DEEPSEEK):
    url = (
        'https://api.deepseek.com/user/balance'
        if provider == providers.DEEPSEEK
        else 'https://api.moonshot.cn/v1/users/me/balance'
    )
    request = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + key})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'余额查询 HTTP {exc.code}，请检查 Key 和账号权限。') from None
    except Exception:
        raise RuntimeError('余额查询连接失败，请稍后重试。') from None
    if provider == providers.KIMI:
        if data.get('code') != 0 or not isinstance(data.get('data'), dict):
            raise RuntimeError('Kimi 官方未返回有效余额。')
        balance = data['data']
        return (
            'Kimi 中国站官方余额（'
            + time.strftime('%H:%M:%S')
            + ' 查询）：CNY 可用 '
            + str(balance.get('available_balance', '未知'))
            + '，现金 '
            + str(balance.get('cash_balance', '未知'))
            + '，代金券 '
            + str(balance.get('voucher_balance', '未知'))
        )
    rows = data.get('balance_infos', [])
    if not rows:
        return 'DeepSeek：官方未返回余额明细。'
    return (
        'DeepSeek 官方余额（'
        + time.strftime('%H:%M:%S')
        + ' 查询）：\n'
        + '\n'.join(
            f"{r.get('currency', '未知币种')} 可用 {r.get('total_balance', '未知')}（充值 {r.get('topped_up_balance', '未知')}，赠金 {r.get('granted_balance', '未知')}）"
            for r in rows
        )
    )


def usage_lines(rows, session_id):
    def empty():
        return {'count': 0, 'session': 0, 'tokens': 0, 'unknown': 0, 'input': 0, 'output': 0, 'reports': 0}

    groups = {name: empty() for name in (providers.DEEPSEEK, providers.KIMI, providers.QWEN, providers.GEMINI)}
    for row in rows:
        group = groups.setdefault(row['provider'], empty())
        group['count'] += 1
        group['session'] += row['request'].startswith(session_id + ':')
        usage = row.get('usage', {})
        if usage:
            group['reports'] += 1
        for field in ('input', 'output'):
            group[field] += usage.get(field, 0)
        if 'total' in usage:
            group['tokens'] += usage['total']
        else:
            group['unknown'] += 1
    return '\n'.join(
        f"{name}：本次 {g['session']} / 累计 {g['count']} 次调用 · 已报告输入 {g['input']} / 输出 {g['output']} / 总 Token {g['tokens']}"
        + (f" · {g['unknown']} 次总量未知" if g['unknown'] else '')
        for name, g in groups.items()
    )


class UsageUI:
    def init_usage(self):
        self.codex_quota_text = 'Codex 官方额度尚未查询。'
        self.quota_busy = False
        self.deepseek_balance_text = 'DeepSeek 官方余额：尚未查询。'
        self.kimi_balance_text = 'Kimi 官方余额：尚未查询。'
        self.balance_busy = set()

    def refresh_codex_quota(self):
        import audio_answer as a
        from account_support import read_codex_account, format_codex_account

        if self.quota_busy:
            return
        self.quota_busy = True
        self.codex_quota_text = '正在查询 Codex 官方账号额度…'

        def read():
            try:
                limits, usage = read_codex_account(a.find_codex(), a.WORK)
                text = format_codex_account(limits, usage)
            except Exception:
                text = (
                    'Codex 官方额度查询失败，剩余未知。请确认 Codex 已通过 ChatGPT 登录，并从正常桌面启动本工具后重试。'
                )
            self.events.put(('codex_quota', text))

        threading.Thread(target=read, daemon=True).start()

    def refresh_deepseek_balance(self, provider=providers.DEEPSEEK):
        if provider in self.balance_busy:
            return
        key = (
            self.key.get().strip()
            if self.provider.get() == provider
            else self.api_settings.get(provider, {}).get('key', '')
        )
        attribute = 'deepseek_balance_text' if provider == providers.DEEPSEEK else 'kimi_balance_text'
        if not key:
            setattr(self, attribute, provider + '：请先在展开设置中填写 API Key。')
            return
        self.balance_busy.add(provider)
        setattr(self, attribute, provider + '：正在查询官方余额…')

        def read():
            try:
                result = deepseek_balance(key, provider)
            except Exception as exc:
                result = provider + '：' + app_log.redact(exc, key)
            self.events.put(('provider_balance', (provider, result)))

        threading.Thread(target=read, daemon=True).start()
