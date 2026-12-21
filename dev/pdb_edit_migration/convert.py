"""Explicit offline migration from sealed V17 private combined-edit drafts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from workbench.pdb_edit_combined import _CombinedEdit, _encode, _require, _reject, _LIMIT, EDIT_SCHEMA
from workbench.metadata_primitives import load_metadata
from workbench.util import file_sha256

LEGACY_SCHEMAS = tuple(f"workbench.pdb.combined_edit.v{i}" for i in range(1, 6))
FAMILIES = ("additions", "completions", "publics", "procedure")

def convert(source, document):
    """Verify historical framing and seal, then stage in the canonical model."""
    digest = file_sha256(source)
    if isinstance(document, (str, Path)):
        document = load_metadata(document, _LIMIT, _reject)
    doc = json.loads(_encode(document))
    _require(type(doc) is dict, 'DOCUMENT_SHAPE')
    schema = doc.get('schema')
    _require(schema in LEGACY_SCHEMAS, 'SOURCE_OR_SCHEMA')
    version = LEGACY_SCHEMAS.index(schema) + 1
    _require(set(doc) == {'schema', 'source_sha256', 'edits', 'resize', 'manifest'} | set(FAMILIES[:version-1]), 'DOCUMENT_SHAPE')
    manifest = doc.pop('manifest')
    _require(manifest == {'payload_sha256': hashlib.sha256(_encode(doc)).hexdigest()}, 'MANIFEST_MISMATCH')
    _require(doc['source_sha256'] == digest, 'SOURCE_OR_SCHEMA')
    # Historical versions required a nonempty terminal family. Canonical staging
    # below independently checks the full declaration shapes and conflicts.
    if version > 1:
        last = FAMILIES[version-2]
        _require(bool(doc[last]), 'EMPTY_LEGACY_DOCUMENT')
    # Do not silently normalize explicit nulls into absent historical collections.
    for key in ('edits', 'additions', 'completions', 'publics'):
        _require(key not in doc or type(doc[key]) is list, 'DOCUMENT_SHAPE')
    new = _CombinedEdit(source, expected_source_sha256=digest)
    payload = dict(schema=EDIT_SCHEMA, source_sha256=digest, edits=doc['edits'], resize=doc['resize'],
                   additions=doc.get('additions', []), completions=doc.get('completions', []),
                   publics=doc.get('publics', []), procedure=doc.get('procedure'),
                   data_symbols=doc.get('data_symbols', []))
    new.add_metadata(dict(payload, manifest={'payload_sha256': hashlib.sha256(_encode(payload)).hexdigest()}))
    return new.snapshot()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('metadata', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    data = convert(args.source, args.metadata)
    with args.output.open('xb') as stream:
        stream.write(data)

if __name__ == '__main__':
    main()
