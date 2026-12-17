"""Per-source WebRTC speech detection; no audio is sent to a service."""

from functools import lru_cache
import re

from pcm import rms


class SpeechActivity:
    def __init__(self, rate):
        self.rate = rate
        self.pending = bytearray()
        self.last = False
        self.vad = None
        if rate in (8000, 16000, 32000, 48000):
            import webrtcvad

            self.vad = webrtcvad.Vad(1)

    def reset(self):
        self.pending.clear()
        self.last = False

    def voiced(self, pcm):
        if self.vad is None:
            return rms(pcm) >= 100
        self.pending.extend(pcm)
        size = self.rate // 50 * 2
        if len(self.pending) < size:
            return self.last
        decisions = []
        offset = 0
        total = len(self.pending)
        while offset + size <= total:
            decisions.append(self.vad.is_speech(bytes(self.pending[offset : offset + size]), self.rate))
            offset += size
        del self.pending[:offset]
        if decisions:
            self.last = any(decisions)
        return self.last


@lru_cache(maxsize=64)
def _compile_terms(rules):
    mapping = {}
    for line in rules.splitlines():
        if '=>' in line:
            wrong, right = line.split('=>', 1)
            if wrong.strip() and right.strip():
                mapping[wrong.strip()] = right.strip()
    if not mapping:
        return None, mapping
    pattern = re.compile('|'.join(re.escape(key) for key in sorted(mapping, key=len, reverse=True)))
    return pattern, mapping


def apply_terms(text, rules):
    # Apply explicit user corrections once; replacements never cascade.
    if not rules or not text:
        return text
    pattern, mapping = _compile_terms(rules)
    if pattern is None:
        return text
    return pattern.sub(lambda match: mapping[match.group()], text)
