"""Private combined edit draft and single native candidate lifecycle.

Canonical staged edits pinned to the original PDB.
No intermediate PDB, no new producer or ABI admission.
"""
import hashlib
import json
import struct

from . import msf
from .candidate_lifecycle import publish_new
from .errors import PdbError
from .metadata_primitives import encode_metadata, load_metadata
from .pdb import PDB
from .pdb_edit_metadata import _EditMetadata, _SCALARS
from .pdb_edit_resize import _declarations, _geometry, _plan_resize
from .pdb_edit_fixed import _fieldlist
from .pdb_edit_resize_native import _replace_field
from .pdb_edit_records import append_inline_member, rebuild_tpi_edits
from .pdb_edit_additions import _normalize_additions, _plan_additions, _encode_addition
from .pdb_edit_completion import _normalize_completions, _plan_completions, _encode_completion
from .pdb_edit_publics import _normalize_publics, _plan_publics
from .pdb_edit_procedure import _normalize_procedure, _plan_procedure, _encode_procedure, _patch_procedure
from .pdb_edit_source import check_edit_paths, read_edit_tpi
from .pdb_edit_combined_compare import compare_combined
from .util import file_sha256
from pathlib import Path

EDIT_SCHEMA = 'workbench.pdb.edit.v1'
_LIMIT = 2 * 1024 * 1024


def _reject(reason):
    raise PdbError('PDB_EDIT_COMBINED_' + reason)

def _require(condition, reason):
    if not condition:
        _reject(reason)

def _encode(value):
    raw = encode_metadata(value, _reject, integer_bits=64)
    _require(len(raw) <= _LIMIT, 'BYTE_BUDGET')
    return raw

def _seal(digest, edits, resize, additions=None, completions=None, publics=None, procedure=None):
    for value, label in ((additions, 'ADDITIONS'), (completions, 'COMPLETIONS'), (publics, 'PUBLICS')):
        _require(value is None or type(value) is list, label + '_SHAPE')
    payload = dict(schema=EDIT_SCHEMA, source_sha256=digest, edits=edits, resize=resize,
                   additions=[] if additions is None else additions,
                   completions=[] if completions is None else completions,
                   publics=[] if publics is None else publics, procedure=procedure)
    return _encode(dict(payload, manifest={'payload_sha256': hashlib.sha256(_encode(payload)).hexdigest()}))

def _resize_declaration(resize):
    if resize is None:
        return None
    _require(type(resize) is dict and set(resize) == {'root_index', 'layouts'}, 'RESIZE_SHAPE')
    root = resize['root_index']
    _require(type(root) is int and 0x1000 <= root <= 0xffffffff, 'ROOT_INDEX')
    layouts = _declarations(resize['layouts'])
    _require(root in layouts, 'ROOT_MISSING')
    return dict(root_index=root, layouts=[layouts[i] for i in sorted(layouts)])

class _CombinedEdit:
    """Canonical detached staging; a conflicting fragment changes no state."""
    def __init__(self, source, *, expected_source_sha256):
        self._fixed = _EditMetadata(source, expected_source_sha256=expected_source_sha256)
        self._source, self._digest = self._fixed._source, expected_source_sha256
        self._resize = None
        self._additions = []
        self._completions = []
        self._publics = []
        self._procedure = None

    def fragment(self, edits=None, resize=None, additions=None, completions=None, publics=None, procedure=None):
        return json.loads(_seal(self._digest, [] if edits is None else edits, resize, additions, completions, publics, procedure))

    def snapshot(self):
        return _seal(self._digest, json.loads(self._fixed.snapshot()).get('edits', []), self._resize, self._additions, self._completions, self._publics, self._procedure)

    def revision(self):
        return json.loads(self.snapshot())['manifest']['payload_sha256']

    def add_metadata(self, document, *, expected_sha256=None):
        if isinstance(document, (str, Path)):
            document = load_metadata(document, _LIMIT, _reject, expected_sha256=expected_sha256)
        else:
            _require(expected_sha256 is None, 'INPUT_HASH_REQUIRES_PATH')
        doc = json.loads(_encode(document))
        _require(type(doc) is dict, 'DOCUMENT_SHAPE')
        _require(doc.get('schema') == EDIT_SCHEMA, 'SOURCE_OR_SCHEMA')
        _require(set(doc) == {'schema', 'source_sha256', 'edits', 'resize', 'additions', 'completions', 'publics', 'procedure', 'manifest'}, 'DOCUMENT_SHAPE')
        manifest = doc.pop('manifest')
        _require(manifest == {'payload_sha256': hashlib.sha256(_encode(doc)).hexdigest()}, 'MANIFEST_MISMATCH')
        _require(doc['source_sha256'] == self._digest, 'SOURCE_OR_SCHEMA')
        new_adds = _normalize_additions(doc['additions'])
        new_completions = _normalize_completions(doc['completions'])
        completion_map = {r['index']:r for r in self._completions}
        for r in new_completions:
            _require(r['index'] not in completion_map or completion_map[r['index']]==r,'COMPLETION_CONFLICT')
            completion_map[r['index']]=r
        next_completions = _normalize_completions(list(completion_map.values()))
        merged = {r['name']:r for r in self._additions}
        for r in new_adds:
            _require(r['name'] not in merged or merged[r['name']] == r, 'ADDITION_CONFLICT')
            merged[r['name']] = r
        next_adds = _normalize_additions(list(merged.values()))
        new_publics = _normalize_publics(doc['publics'])
        public_map={r['name']:r for r in self._publics}
        for r in new_publics:
            _require(r['name'] not in public_map or public_map[r['name']]==r,'PUBLIC_CONFLICT')
            public_map[r['name']]=r
        next_publics=_normalize_publics(list(public_map.values()))
        procedure = _normalize_procedure(doc['procedure'])
        _require(self._procedure is None or procedure is None or procedure==self._procedure,'PROCEDURE_CONFLICT')
        next_procedure=self._procedure if procedure is None else procedure
        _require(not (next_publics and next_procedure),'PUBLIC_PROCEDURE_COMPOSITION_HELD')
        resize = _resize_declaration(doc['resize'])
        _require(self._resize is None or resize is None or resize == self._resize, 'RESIZE_CONFLICT')
        next_resize = self._resize if resize is None else resize
        next_fixed = _EditMetadata(self._source, expected_source_sha256=self._digest)
        next_fixed.add_metadata(json.loads(self._fixed.snapshot()))
        added = next_fixed.add_metadata(next_fixed.fragment(doc['edits']))
        _seal(self._digest, json.loads(next_fixed.snapshot()).get('edits', []), next_resize, next_adds, next_completions, next_publics, next_procedure)
        self._fixed._check_source()
        count = added + int(self._resize is None and next_resize is not None) + len(next_adds) - len(self._additions) + len(next_completions) - len(self._completions) + len(next_publics) - len(self._publics) + int(self._procedure is None and next_procedure is not None)
        self._fixed, self._resize, self._additions, self._completions, self._publics, self._procedure = next_fixed, next_resize, next_adds, next_completions, next_publics, next_procedure
        return count

    def validate(self):
        revision = self.revision()
        fixed = self._fixed.validate()
        growth = None if self._resize is None else _plan_resize(
            self._source, expected_source_sha256=self._digest, **self._resize)
        layouts = {} if growth is None else {r['index']:r for r in growth['layouts']}
        owners = {r['target']['type_index']:r for r in fixed['owners']}
        combined = []
        for ix in sorted(set(layouts) | set(owners)):
            f, g = owners.get(ix), layouts.get(ix)
            if f is not None:
                _require(all(m['type_index'] in _SCALARS for m in f['original_members']), 'NONSCALAR_SOURCE_MEMBER')
            if f is not None and g is not None:
                _require(ix == growth['root_index'], 'DEPENDENT_FIXED_OVERLAP_HELD')
                _require(f['original_members'] == g['original_members'] and f['size'] == g['old_size'], 'ORIGINAL_LAYOUT_CONFLICT')
                final = f['desired_members'] + [g['members'][-1]]
                _require(len({m['name'] for m in final}) == len(final), 'FINAL_NAME_COLLISION')
                _geometry(final, g['size'], _SCALARS, _SCALARS, g['alignment'])
            else:
                final = f['desired_members'] if g is None else g['members']
            t = f['target'] if f is not None else g
            combined.append(dict(index=ix, name=t['name'], field_list_index=t['field_list_index'],
                record_sha256=t['record_sha256'], field_list_sha256=t['field_list_sha256'],
                old_size=f['size'] if g is None else g['old_size'], size=f['size'] if g is None else g['size'],
                members=final, fixed=f, growth=g))
        ids = [r['field_list_index'] for r in combined]
        _require(len(set(ids)) == len(ids), 'SHARED_FIELDLIST')
        with PDB(self._source) as pdb:
            additions = _plan_additions(pdb,self._additions)
            completions = _plan_completions(pdb,self._completions,2*len(additions))
            procedure=_plan_procedure(pdb,self._digest,self._procedure,2*len(additions)+len(completions))
            _require(not ({r['index'] for r in completions} & (set(owners) | set(layouts))),
                     'COMPLETION_OWNER_CONFLICT')
        publics,_ = _plan_publics(self._source,self._digest,self._publics)
        self._fixed._check_source()
        _require(revision == self.revision(), 'REVISION_DRIFT')
        result = dict(status='COMBINED_EDIT_PLAN_CHECKED', source_sha256=self._digest, revision=revision,
            edit_count=fixed['edit_count'], resize_root=None if growth is None else growth['root_index'],
            owners=combined, explicit_holds=[] if growth is None else growth['explicit_holds'],
            authorizes_native_output=False, native_abi_certified=False, independent_verification=False)
        if additions:
            result['additions'] = additions
        if completions:
            result['completions'] = completions
            result['explicit_holds'] = sorted(set(result['explicit_holds']) | {'IPI_SYMBOL_PRODUCER_AND_ABI_CLOSURE_NOT_CERTIFIED'})
        if publics:
            result['publics']=publics
            result['explicit_holds']=sorted(set(result['explicit_holds']) | {'SYNTHETIC_CANONICAL_SOURCE_ONLY','NO_NATIVE_PE_SECTION_BINDING_OR_ABI_CERTIFICATION'})
        if procedure:
            result['procedure']=procedure
            result['explicit_holds']=sorted(set(result['explicit_holds']) | {'DIRECT_UNTYPED_SLOT_ONLY','NO_MODULE_ASSOCIATION_OR_ABI_CERTIFICATION','PUBLIC_PROCEDURE_COMPOSITION_HELD'})
        return result

def _replacements(native, plan):
    _require(struct.unpack_from('<I', native.raw)[0] == 20040203, 'TPI_VERSION')
    _require(native.hash_index != 0xffff or not any(struct.unpack_from('<6i', native.raw, 32)), 'HASHLESS_INDEX_GEOMETRY')
    rows = list(native.rows)
    changed = []
    for r in plan['owners']:
        oi, fi = r['index'], r['field_list_index']
        owner, field = rows[oi-0x1000], rows[fi-0x1000]
        _require(hashlib.sha256(owner).hexdigest() == r['record_sha256'] and
                 hashlib.sha256(field).hexdigest() == r['field_list_sha256'], 'RECORD_PIN_DRIFT')
        f, g = r['fixed'], r['growth']
        new_field = _fieldlist(field, f) if f is not None else field
        if g is not None:
            if f is None:
                new_field = _replace_field(field, g)
            else:
                m = g['members'][-1]
                new_field = append_inline_member(new_field, m['type_index'], m['offset'], m['name'])
        new_owner = bytearray(owner)
        struct.pack_into('<H', new_owner, 4, len(r['members']))
        if g is not None:
            struct.pack_into('<H', new_owner, 20, r['size'])
        for ix, raw in ((oi, bytes(new_owner)), (fi, new_field)):
            if raw != rows[ix-0x1000]:
                rows[ix-0x1000] = raw
                changed.append(ix)
    additions = plan.get('additions',[])
    for r in additions:
        _require(r['field_list_index'] == 0x1000+len(rows) and r['index'] == 0x1001+len(rows), 'APPEND_INDEX')
        rows.extend(_encode_addition(r))
    completions = plan.get('completions',[])
    for r in completions:
        i = r['index']
        _require(r['field_list_index']==0x1000+len(rows),'COMPLETION_FIELD_INDEX')
        _require(hashlib.sha256(rows[i-0x1000]).hexdigest()==r['record_sha256'],'COMPLETION_RECORD_PIN')
        field,owner = _encode_completion(r)
        rows[i-0x1000]=owner
        rows.append(field)
        changed.append(i)
    procedure=plan.get('procedure')
    if procedure:
        _require(procedure['argument_index']==0x1000+len(rows) and procedure['index']==0x1001+len(rows),'PROCEDURE_APPEND_INDEX')
        rows.extend(_encode_procedure(procedure))
    return rebuild_tpi_edits(native, rows, changed, appended_count=2*len(additions)+len(completions)+2*int(bool(procedure)))

def _save_combined(model, output, *, before_publish=None):
    _require(type(model) is _CombinedEdit, 'EXPECTED_COMBINED_MODEL')
    source, output = check_edit_paths(model._source, output, model._digest)
    plan = model.validate()
    type_edits=bool(plan['owners'] or plan.get('additions') or plan.get('completions') or plan.get('procedure'))
    _require(type_edits or plan.get('publics'), 'EMPTY_PLAN')
    replacements={}
    if type_edits:
        with PDB(source) as pdb:
            replacements = _replacements(read_edit_tpi(pdb, pdb.tpi()['records']), plan)
    if plan.get('procedure'):
        with PDB(source) as pdb:
            sid=plan['procedure']['symbol_stream']
            _require(sid not in replacements,'PROCEDURE_STREAM_CONFLICT')
            replacements[sid]=_patch_procedure(pdb,plan['procedure'])
    if plan.get('publics'):
        checked,symbol_replacements=_plan_publics(source,model._digest,model._publics,build=True)
        _require(checked==plan['publics'] and not set(replacements)&set(symbol_replacements),'PUBLIC_PLAN_OR_STREAM_CONFLICT')
        replacements.update(symbol_replacements)
    destination, staged_pin = output.resolve(), None

    def current():
        if before_publish is not None:
            before_publish()
        model._fixed._check_source()
        _require(model.revision() == plan['revision'], 'REVISION_DRIFT')
        _require(output.resolve() == destination, 'OUTPUT_PATH_DRIFT')
        if staged_pin is not None:
            _require(file_sha256(staged_pin[0]) == staged_pin[1], 'CANDIDATE_DRIFT')

    def stage(staged):
        nonlocal staged_pin
        msf.clone_with_replacements(source, staged, replacements)
        proof = compare_combined(source, staged, plan)
        with PDB(staged) as candidate:
            graph, _ = candidate.reference_graph_tpi()
            _require(candidate.validate_reference_graph(graph)['source_sha256'] == proof['candidate_sha256'], 'CANDIDATE_GRAPH_INVALID')
        staged_pin = (staged, proof['candidate_sha256'])
        return dict(proof, status='validated_combined_candidate_published', revision=plan['revision'],
                    edit_count=plan['edit_count'], resize_root=plan['resize_root'], owner_count=len(plan['owners']),
                    independent_binary_proof=True, independent_verification=False, native_abi_certified=False,
                    complete_dependency_closure_certified=False, seed_promotion_authorized=False,
                    explicit_holds=plan['explicit_holds'])

    return publish_new(output, prefix='.wb-edit-combined-', filename='candidate.pdb',
                       stage=stage, current=current, reject=_reject)
