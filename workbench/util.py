import hashlib
import json
from pathlib import Path

def sha256(data):
    if isinstance(data, str): data = data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()

def file_sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for part in iter(lambda: f.read(chunk), b''): h.update(part)
    return h.hexdigest()

def json_bytes(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')

def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))
