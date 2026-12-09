"""Composable, streaming source/decompiler text scanners (no full-file loading)."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class LineHit:
    line: int
    byte_offset: int
    text: str
    captures: tuple

def iter_matches(path, pattern, flags=0, encoding='utf-8', errors='replace', limit=None):
    """Yield regex matches with stable byte offsets and 1-based line numbers.

    Byte offsets refer to the original source. Each matching line is returned
    once per regex match (multiple matches per line are supported).
    """
    regex=re.compile(pattern,flags) if isinstance(pattern,str) else pattern
    offset=0;found=0
    with open(path,'rb') as src:
        for line_no,raw in enumerate(src,1):
            text=raw.decode(encoding,errors)
            for match in regex.finditer(text):
                yield LineHit(line_no,offset,text.rstrip('\r\n'),match.groups())
                found+=1
                if limit is not None and found>=limit:return
            offset+=len(raw)

def collect_index(path,pattern,key_group=1,cache=None):
    """Create a JSON-serializable key-to-offset index, optionally cached.

    For memory-sensitive tasks, consume iter_matches() directly instead.
    """
    from .util import file_sha256
    parameters={'pattern':pattern,'key_group':key_group,'source_sha256':file_sha256(path)}
    if cache is not None:
        cached=cache.get_json('textscan/index',parameters)
        if cached is not None:return cached
    result={}
    for hit in iter_matches(path,pattern):
        if key_group<1 or key_group>len(hit.captures):raise ValueError('Invalid regex capture group')
        key=hit.captures[key_group-1]
        result.setdefault(key,[]).append({'line':hit.line,'byte_offset':hit.byte_offset})
    if cache is not None:cache.put_json('textscan/index',result,parameters)
    return result
