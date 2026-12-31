"""Model lists read earlier, kept on disk so pickers fill at once.

A cached list is shown first and then checked once in the background; it only
changes on screen when the provider's list has changed. The file holds model
IDs. API keys are never written: a list belongs to a hash of its key.
"""

import hashlib
import json
from pathlib import Path

from account_support import atomic_write


def identity_name(identity):
    """A file-safe name for a catalog identity: a CLI provider, or (provider, key, base URL)."""
    if isinstance(identity, str):
        return identity
    provider, *secret = identity
    return provider + ':' + hashlib.sha256('\0'.join(secret).encode('utf-8')).hexdigest()[:24]


class CatalogCache:
    def __init__(self, path):
        self.path = Path(path)
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            data = {}
        self.data = data if isinstance(data, dict) else {}

    def get(self, identity):
        """{'models': [...], ...} as last stored, or {} when there is none."""
        entry = self.data.get(identity_name(identity))
        models = entry.get('models') if isinstance(entry, dict) else None
        if not isinstance(models, list) or not models or not all(isinstance(m, str) for m in models):
            return {}
        return entry

    def update(self, identity, **values):
        name = identity_name(identity)
        entry = {**self.data.get(name, {}), **values}
        if entry == self.data.get(name):
            return
        self.data[name] = entry
        try:
            atomic_write(self.path, json.dumps(self.data, ensure_ascii=False).encode('utf-8'))
        except OSError:
            pass  # only the next start is slower
