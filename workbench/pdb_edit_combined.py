"""Private combined edit draft and single native candidate lifecycle.

Canonical staged edits pinned to the original PDB.
One native save, with a separate readback of every changed stream.
"""
import hashlib
import json
import struct

from . import msf
from .candidate_lifecycle import publish_new
from .errors import PdbError
from .pdb_edit_budget import _budget, _check_stream_budget
from .metadata_primitives import encode_metadata, load_metadata
from .pdb import PDB
from .pdb_edit_metadata import _EditMetadata, _SCALARS
from .pdb_edit_resize import _declarations, _geometry, _plan_resize
from .pdb_edit_fixed import _fieldlist, _fieldlist_continued
from .pdb_edit_resize_native import _replace_field, _replace_owner, _grow_fieldlist_records
from .pdb_edit_records import append_member, rebuild_tpi_edits, check_layout_framing
from .pdb_edit_additions import _normalize_additions, _plan_additions, _encode_addition
from .pdb_edit_completion import _normalize_completions, _plan_completions, _encode_completion
from .pdb_edit_publics import _normalize_publics, _plan_publics
from .pdb_edit_data_symbols import (_normalize_data_symbols, _plan_data_symbols, _data_symbol_replacements,
                                    _data_symbol_address_observations)
from .pdb_edit_procedure import _merge_procedures, _procedure_rows, _plan_procedure, _encode_procedure, _patch_procedure
from .pdb_edit_source import check_edit_paths, read_edit_tpi
from .pdb_edit_stream_roles import _check_type_stream_roles
from .pdb_edit_combined_compare import compare_combined
from .util import file_sha256
from pathlib import Path

EDIT_SCHEMA = 'workbench.pdb.edit.v1'
_LIMIT = _budget().metadata_bytes


def _reject(reason):
    raise PdbError('PDB_EDIT_COMBINED_' + reason)

def _require(condition, reason):
    if not condition:
        _reject(reason)

def _encode(value, budget=None):
    raw = encode_metadata(value, _reject, integer_bits=64)
    _require(len(raw) <= _budget(budget).metadata_bytes, 'BYTE_BUDGET')
    return raw

def _seal(digest, edits, resize, additions=None, completions=None, publics=None, procedure=None, data_symbols=None, *, budget=None):
    for value, label in ((additions, 'ADDITIONS'), (completions, 'COMPLETIONS'), (publics, 'PUBLICS'),
                         (data_symbols, 'DATA_SYMBOLS')):
        _require(value is None or type(value) is list, label + '_SHAPE')
    payload = dict(schema=EDIT_SCHEMA, source_sha256=digest, edits=edits, resize=resize,
                   additions=[] if additions is None else additions,
                   completions=[] if completions is None else completions,
                   publics=[] if publics is None else publics, procedure=procedure,
                   data_symbols=[] if data_symbols is None else data_symbols)
    return _encode(dict(payload, manifest={'payload_sha256': hashlib.sha256(_encode(payload, budget)).hexdigest()}), budget)

def _resize_declaration(resize, budget=None):
    if resize is None:
        return None
    _require(type(resize) is dict and set(resize) == {'root_index', 'layouts'}, 'RESIZE_SHAPE')
    root = resize['root_index']
    _require(type(root) is int and 0x1000 <= root <= 0xffffffff, 'ROOT_INDEX')
    layouts = _declarations(resize['layouts'], budget)
    _require(root in layouts, 'ROOT_MISSING')
    return dict(root_index=root, layouts=[layouts[i] for i in sorted(layouts)])

def _isolated_structure(additions, resize, completions, publics, procedure):
    # Public additions do not change TPI: a public-only mix with one isolated
    # structure addition still writes the same two-record TPI tail, so the
    # block-start sparse layout keeps its single-structure write gate.
    return (len(additions)==1 and additions[0]['kind']=='structure' and len(additions[0]['members'])<=32
            and not (resize or completions or procedure))

class _CombinedEdit:
    """Canonical detached staging; a conflicting fragment changes no state."""
    def __init__(self, source, *, expected_source_sha256, budget=None, binding=None):
        self._budget = _budget(budget)
        self._binding = binding
        self._fixed = _EditMetadata(source, expected_source_sha256=expected_source_sha256, budget=self._budget)
        self._source, self._digest = self._fixed._source, expected_source_sha256
        self._resize = None
        self._additions = []
        self._completions = []
        self._publics = []
        self._procedure = None
        self._data_symbols = []

    def fragment(self, edits=None, resize=None, additions=None, completions=None, publics=None, procedure=None, data_symbols=None):
        return json.loads(_seal(self._digest, [] if edits is None else edits, resize, additions, completions, publics, procedure, data_symbols, budget=self._budget))

    def snapshot(self):
        return _seal(self._digest, json.loads(self._fixed.snapshot()).get('edits', []), self._resize, self._additions, self._completions, self._publics, self._procedure, self._data_symbols, budget=self._budget)

    def revision(self):
        return json.loads(self.snapshot())['manifest']['payload_sha256']

    def add_metadata(self, document, *, expected_sha256=None):
        if isinstance(document, (str, Path)):
            document = load_metadata(document, self._budget.metadata_bytes, _reject, expected_sha256=expected_sha256)
        else:
            _require(expected_sha256 is None, 'INPUT_HASH_REQUIRES_PATH')
        doc = json.loads(_encode(document, self._budget))
        _require(type(doc) is dict, 'DOCUMENT_SHAPE')
        _require(doc.get('schema') == EDIT_SCHEMA, 'SOURCE_OR_SCHEMA')
        _require(set(doc) == {'schema', 'source_sha256', 'edits', 'resize', 'additions', 'completions', 'publics', 'procedure', 'data_symbols', 'manifest'}, 'DOCUMENT_SHAPE')
        manifest = doc.pop('manifest')
        _require(manifest == {'payload_sha256': hashlib.sha256(_encode(doc, self._budget)).hexdigest()}, 'MANIFEST_MISMATCH')
        _require(doc['source_sha256'] == self._digest, 'SOURCE_OR_SCHEMA')
        new_adds = _normalize_additions(doc['additions'], self._budget)
        new_completions = _normalize_completions(doc['completions'], self._budget)
        completion_map = {r['index']:r for r in self._completions}
        for r in new_completions:
            _require(r['index'] not in completion_map or completion_map[r['index']]==r,'COMPLETION_CONFLICT')
            completion_map[r['index']]=r
        next_completions = _normalize_completions(list(completion_map.values()), self._budget)
        merged = {r['name']:r for r in self._additions}
        for r in new_adds:
            _require(r['name'] not in merged or merged[r['name']] == r, 'ADDITION_CONFLICT')
            merged[r['name']] = r
        next_adds = _normalize_additions(list(merged.values()), self._budget)
        new_publics = _normalize_publics(doc['publics'], self._budget)
        public_map={r['name']:r for r in self._publics}
        for r in new_publics:
            _require(r['name'] not in public_map or public_map[r['name']]==r,'PUBLIC_CONFLICT')
            public_map[r['name']]=r
        next_publics=_normalize_publics(list(public_map.values()), self._budget)
        next_procedure=_merge_procedures(self._procedure,doc['procedure'],self._budget)
        new_data=_normalize_data_symbols(doc['data_symbols'],self._budget)
        data_map={r['name']:r for r in self._data_symbols}
        for r in new_data:
            _require(r['name'] not in data_map or data_map[r['name']]==r,'DATA_SYMBOL_CONFLICT')
            data_map[r['name']]=r
        next_data=_normalize_data_symbols(list(data_map.values()),self._budget)
        _require(not next_procedure or all('producer_profile' not in r for r in next_publics),
                 'PUBLIC_PROCEDURE_COMPOSITION_HELD')
        resize = _resize_declaration(doc['resize'], self._budget)
        _require(self._resize is None or resize is None or resize == self._resize, 'RESIZE_CONFLICT')
        next_resize = self._resize if resize is None else resize
        next_fixed = _EditMetadata(self._source, expected_source_sha256=self._digest, budget=self._budget)
        next_fixed.add_metadata(json.loads(self._fixed.snapshot()))
        added = next_fixed.add_metadata(next_fixed.fragment(doc['edits']))
        _seal(self._digest, json.loads(next_fixed.snapshot()).get('edits', []), next_resize, next_adds, next_completions, next_publics, next_procedure, next_data, budget=self._budget)
        self._fixed._check_source()
        count = added + int(self._resize is None and next_resize is not None) + len(next_adds) - len(self._additions) + len(next_completions) - len(self._completions) + len(next_publics) - len(self._publics) + len(_procedure_rows(next_procedure)) - len(_procedure_rows(self._procedure)) + len(next_data) - len(self._data_symbols)
        self._fixed, self._resize, self._additions, self._completions, self._publics, self._procedure, self._data_symbols = next_fixed, next_resize, next_adds, next_completions, next_publics, next_procedure, next_data
        return count

    def validate(self):
        return self._validate()[0]

    def _validate(self, *, build_publics=False):
        # A save lowers the public records within this fresh validation pass.
        # Never retain prepared bytes between calls or expose them in the plan.
        revision = self.revision()
        single = _isolated_structure(self._additions, self._resize, self._completions, self._publics, self._procedure)
        # A public-only edit does not write TPI. The first-start sparse layout is
        # then read-only input, so allow its decode without widening any TPI write.
        tpi_write = bool(self._fixed._store.count or self._resize is not None or self._additions
                         or self._completions or self._procedure)
        fixed = self._fixed.validate(single_structure=single or not tpi_write)
        growth = None if self._resize is None else _plan_resize(
            self._source, expected_source_sha256=self._digest, budget=self._budget, **self._resize)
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
                _require(len(final) <= self._budget.resize_members, 'FINAL_RESIZE_MEMBER_BUDGET')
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
            if combined or self._additions or self._completions or self._procedure:
                _check_type_stream_roles(pdb, _reject)
            growth_fragments = 0
            if combined:
                rows = read_edit_tpi(pdb, pdb.tpi()['records']).rows
                for item in combined:
                    fp = item['fixed']
                    if fp is not None and fp.get('field_list_chain'):
                        _require(item['growth'] is None, 'CONTINUED_GROWTH_HELD')
                        _fieldlist_continued([rows[ix - 0x1000] for ix in fp['field_list_chain']],
                                             fp, fp['field_list_chain'])
                    else:
                        try:
                            check_layout_framing(rows, item)
                        except PdbError as exc:
                            if ('FIELDLIST_LENGTH_UNSUPPORTED' not in str(exc) or item['growth'] is None
                                    or fp is not None):
                                raise
                            recs = _grow_fieldlist_records(rows[item['field_list_index'] - 0x1000], item['growth'],
                                                           0x1000 + len(rows) + growth_fragments)
                            growth_fragments += len(recs) - 1
                            item['growth']['growth_fragments'] = len(recs)
            additions = _plan_additions(pdb,self._additions,self._budget,offset=growth_fragments)
            added_records=growth_fragments+sum(r.get('fragment_count',1)+1 for r in additions)
            completions = _plan_completions(pdb,self._completions,added_records,self._budget)
            procedure=_plan_procedure(pdb,self._digest,self._procedure,added_records+len(completions),self._budget)
            _require(len(pdb.tpi()['records']) + added_records + len(completions) + 2*len(_procedure_rows(procedure)) <= self._budget.candidate_tpi_records, 'CANDIDATE_TPI_RECORD_BUDGET')
            _require(not ({r['index'] for r in completions} & (set(owners) | set(layouts))),
                     'COMPLETION_OWNER_CONFLICT')
            data_symbols = _plan_data_symbols(pdb, self._data_symbols, self._budget) if self._data_symbols else []
            _require(not (data_symbols and (procedure or self._publics)),
                     'DATA_SYMBOL_COMPOSITION_HELD')
            data_symbol_obs = (_data_symbol_address_observations(pdb, data_symbols, self._budget)
                               if data_symbols else None)
        publics,symbol_replacements = _plan_publics(self._source,self._digest,self._publics,
            build=build_publics,budget=self._budget,procedure_plans=_procedure_rows(procedure))
        binding = None if self._binding is None else self._binding.verify(self._source, self._digest, self._publics)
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
            geometry_hold = ('OBSERVED_PACKED_PSI_GEOMETRY_ONLY' if 'admission' in publics else 'SYNTHETIC_CANONICAL_SOURCE_ONLY')
            result['explicit_holds']=sorted(set(result['explicit_holds']) | {geometry_hold,'NO_NATIVE_PE_SECTION_BINDING_OR_ABI_CERTIFICATION'})
        if binding is not None:
            result['pe_binding'] = binding
            if publics:
                result['explicit_holds'] = sorted((set(result['explicit_holds']) - {'NO_NATIVE_PE_SECTION_BINDING_OR_ABI_CERTIFICATION'}) | {'NO_NATIVE_ABI_OR_SYMBOL_SEMANTICS_CERTIFICATION'})
        if procedure:
            result['procedure']=procedure
            slot_hold = ('DIRECT_PINNED_PRIMITIVE_SLOT_ONLY' if type(procedure) is list or 'expected_type_index' in procedure['declaration'] else 'DIRECT_UNTYPED_SLOT_ONLY')
            composition_hold=('PACKED_UNINDEXED_DIRECT_PROCEDURES_ONLY' if publics
                              else 'PUBLIC_PROCEDURE_COMPOSITION_HELD')
            result['explicit_holds']=sorted(set(result['explicit_holds']) | {slot_hold,
                'NO_MODULE_ASSOCIATION_OR_ABI_CERTIFICATION',composition_hold})
        if data_symbols:
            result['data_symbols']=data_symbols
            result['data_symbol_address_observations']=data_symbol_obs
            result['explicit_holds']=sorted(set(result['explicit_holds']) | {'NO_NATIVE_ABI_OR_TYPED_DATA_SEMANTICS_CERTIFICATION'})
        return result, symbol_replacements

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
        chain = None if f is None else f.get('field_list_chain')
        gfrag = g is not None and bool(g.get('growth_fragments'))
        if gfrag:
            new_field = None
        else:
            new_field = None if chain else (_fieldlist(field, f) if f is not None else field)
            if g is not None:
                if f is None:
                    new_field = _replace_field(field, g)
                else:
                    m = g['members'][-1]
                    new_field = append_member(new_field, m['type_index'], m['offset'], m['name'])
        new_owner = (_replace_owner(owner, r) if g is not None else
                     owner[:4] + struct.pack('<H', len(r['members'])) + owner[6:])
        if gfrag:
            _require(chain is None and f is None, 'GROWTH_FRAGMENT_STATE')
            recs = _grow_fieldlist_records(field, g, 0x1000 + len(rows))
            _require(len(recs) == g['growth_fragments'], 'GROWTH_FRAGMENT_COUNT')
            if recs[0] != rows[fi-0x1000]:
                rows[fi-0x1000] = recs[0]
                changed.append(fi)
            for rec in recs[1:]:
                rows.append(rec)
                changed.append(0x1000 + len(rows) - 1)
            if new_owner != rows[oi-0x1000]:
                rows[oi-0x1000] = new_owner
                changed.append(oi)
        elif chain:
            _require(g is None, 'CONTINUED_GROWTH_HELD')
            raws = [rows[ix-0x1000] for ix in chain]
            _require(all(hashlib.sha256(raw).hexdigest() == pin
                         for raw, pin in zip(raws, f['field_list_chain_pins'])), 'FRAGMENT_PIN_DRIFT')
            for ix, raw in zip(chain, _fieldlist_continued(raws, f, chain)):
                if raw != rows[ix-0x1000]:
                    rows[ix-0x1000] = raw
                    changed.append(ix)
            if new_owner != rows[oi-0x1000]:
                rows[oi-0x1000] = new_owner
                changed.append(oi)
        else:
            for ix, raw in ((oi, new_owner), (fi, new_field)):
                if raw != rows[ix-0x1000]:
                    rows[ix-0x1000] = raw
                    changed.append(ix)
    additions = plan.get('additions',[])
    for r in additions:
        _require(r['field_list_index'] == 0x1000+len(rows) and
                 r['index'] == r['field_list_index'] + r.get('fragment_count',1), 'APPEND_INDEX')
        fragments, owner = _encode_addition(r)
        _require(len(fragments) == r.get('fragment_count',1), 'APPEND_INDEX')
        rows.extend(fragments)
        rows.append(owner)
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
    for proc in _procedure_rows(procedure):
        _require(proc['argument_index']==0x1000+len(rows) and proc['index']==0x1001+len(rows),'PROCEDURE_APPEND_INDEX')
        rows.extend(_encode_procedure(proc))
    growth_appended = sum((r['growth'].get('growth_fragments') or 0) - 1 for r in plan['owners']
                          if r.get('growth') and r['growth'].get('growth_fragments'))
    return rebuild_tpi_edits(native, rows, [i for i in changed if i < 0x1000 + len(native.rows)],
                             appended_count=sum(r.get('fragment_count',1)+1 for r in additions)+len(completions)+2*len(_procedure_rows(procedure))+growth_appended)

def _merge_public_procedure(pdb, plan, replacements, public):
    """Combine the patched prefix and the append, each pinned to the same original."""
    meta=plan['publics']
    sid,pid=meta['symbol_stream'],meta['public_stream']
    _require(sid!=pid and set(public)=={sid,pid} and set(replacements)&set(public)=={sid},
             'PUBLIC_PLAN_OR_STREAM_CONFLICT')
    raw=pdb.msf.read_stream(sid)
    prefix=replacements[sid]
    appended=public[sid]
    _require(len(prefix)==len(raw) and len(appended)>len(raw) and appended.startswith(raw)
             and hashlib.sha256(raw).hexdigest()==meta['symbol_sha256'],'SHARED_SYMBOL_SOURCE')
    # Check every unchanged gap before staging. The saved-file reader also
    # reconstructs all permitted slot values from the original declarations.
    cursor=0
    for proc in sorted(_procedure_rows(plan['procedure']),key=lambda r:r['type_slot']):
        pos=proc['type_slot']
        _require(cursor<=pos and raw[cursor:pos]==prefix[cursor:pos] and
                 prefix[pos:pos+4]==struct.pack('<I',proc['index']),'SHARED_SYMBOL_SLOT')
        cursor=pos+4
    _require(prefix[cursor:]==raw[cursor:],'SHARED_SYMBOL_TAIL')
    replacements[sid]=prefix+appended[len(raw):]
    replacements[pid]=public[pid]

def _save_combined(model, output, *, before_publish=None):
    _require(type(model) is _CombinedEdit, 'EXPECTED_COMBINED_MODEL')
    source, output = check_edit_paths(model._source, output, model._digest)
    plan, symbol_replacements = model._validate(build_publics=True)
    type_edits=bool(plan['owners'] or plan.get('additions') or plan.get('completions') or plan.get('procedure'))
    _require(type_edits or plan.get('publics') or plan.get('data_symbols'), 'EMPTY_PLAN')
    replacements={}
    if type_edits:
        with PDB(source) as pdb:
            single = _isolated_structure(plan.get('additions',[]), plan['owners'], plan.get('completions'),
                                         plan.get('publics'), plan.get('procedure'))
            native = read_edit_tpi(pdb, pdb.tpi()['records'], single_structure=single)
            replacements = _replacements(native, plan)
    if plan.get('procedure'):
        with PDB(source) as pdb:
            sid=_procedure_rows(plan['procedure'])[0]['symbol_stream']
            _require(sid not in replacements,'PROCEDURE_STREAM_CONFLICT')
            replacements[sid]=_patch_procedure(pdb,plan['procedure'])
            if plan.get('publics'):
                _merge_public_procedure(pdb,plan,replacements,symbol_replacements)
    elif plan.get('publics'):
        _require(not set(replacements)&set(symbol_replacements),'PUBLIC_PLAN_OR_STREAM_CONFLICT')
        replacements.update(symbol_replacements)
    if plan.get('data_symbols'):
        with PDB(source) as pdb:
            _data_dbi = pdb.dbi()
        _data_streams = {_data_dbi['symbol_stream'], _data_dbi['global_stream']}
        _require(not (_data_streams & set(replacements)), 'DATA_SYMBOL_STREAM_CONFLICT')
        with PDB(source) as pdb:
            replacements.update(_data_symbol_replacements(pdb, plan['data_symbols'], model._budget))
    with PDB(source) as pdb:
        _check_stream_budget(pdb.msf,model._budget,_reject,replacements)
    destination, staged_pin = output.resolve(), None

    def current():
        if before_publish is not None:
            before_publish()
        model._fixed._check_source()
        if model._binding is not None:
            model._binding.check_current()
        _require(model.revision() == plan['revision'], 'REVISION_DRIFT')
        _require(output.resolve() == destination, 'OUTPUT_PATH_DRIFT')
        if staged_pin is not None:
            _require(file_sha256(staged_pin[0]) == staged_pin[1], 'CANDIDATE_DRIFT')

    def stage(staged):
        nonlocal staged_pin
        msf.clone_with_replacements(source, staged, replacements)
        proof = compare_combined(source, staged, plan, **({} if model._budget == _budget() else {"budget": model._budget}))
        with PDB(staged) as candidate:
            graph, _ = candidate.reference_graph_tpi()
            _require(len(graph.edges) <= model._budget.dependency_edges, 'CANDIDATE_EDGE_BUDGET')
            _require(candidate.validate_reference_graph(graph)['source_sha256'] == proof['candidate_sha256'], 'CANDIDATE_GRAPH_INVALID')
        if model._binding is not None:
            binding = model._binding.verify(staged, proof['candidate_sha256'], model._publics, candidate=True)
            _require(binding == plan['pe_binding'], 'PE_BINDING_READBACK')
            proof['pe_binding'] = binding
        staged_pin = (staged, proof['candidate_sha256'])
        return dict(proof, status='validated_combined_candidate_published', revision=plan['revision'],
                    edit_count=plan['edit_count'], resize_root=plan['resize_root'], owner_count=len(plan['owners']),
                    independent_binary_proof=True, independent_verification=False, native_abi_certified=False,
                    complete_dependency_closure_certified=False, seed_promotion_authorized=False,
                    explicit_holds=plan['explicit_holds'])

    return publish_new(output, prefix='.wb-edit-combined-', filename='candidate.pdb',
                       stage=stage, current=current, reject=_reject)
