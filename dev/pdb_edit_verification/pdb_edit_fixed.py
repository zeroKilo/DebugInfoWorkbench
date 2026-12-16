"""Private bounded fixed-size edit executor; no public lifecycle yet.

The draft is revalidated at save time. Physical type identity and unrelated
logical streams are preserved; the independent oracle never calls this writer.
"""
import hashlib
import struct

from workbench import codeview, msf
from workbench.candidate_lifecycle import publish_new
from workbench.pdb import PDB
from workbench.pdb_edit_metadata import _EditMetadata, _SCALARS
from workbench.pdb_edit_records import rebuild_same_index_tpi
from workbench.pdb_edit_source import check_edit_paths, read_edit_tpi
from .pdb_edit_fixed_compare import compare_fixed_edits
from workbench.util import file_sha256


from workbench.pdb_edit_fixed import _fieldlist, _reject

def _replacements(native, plan):
    rows = list(native.rows)
    changed = []
    for owner in plan['owners']:
        target = owner['target']
        oi, fi = target['type_index'], target['field_list_index']
        original, field = rows[oi - 0x1000], rows[fi - 0x1000]
        if (hashlib.sha256(original).hexdigest() != target['record_sha256'] or
                hashlib.sha256(field).hexdigest() != target['field_list_sha256']):
            _reject('RECORD_PIN_DRIFT')
        if any(m['type_index'] not in _SCALARS for m in owner['original_members']):
            _reject('NONSCALAR_SOURCE_MEMBER')
        rows[fi - 0x1000] = _fieldlist(field, owner)
        changed.append(fi)
        before, after = len(owner['original_members']), len(owner['desired_members'])
        if struct.unpack_from('<H', original, 4)[0] != before:
            _reject('SOURCE_OWNER_COUNT')
        if before != after:
            updated = bytearray(original)
            struct.pack_into('<H', updated, 4, after)
            rows[oi - 0x1000] = bytes(updated)
            changed.append(oi)
    return rebuild_same_index_tpi(native, rows, changed)

def _save_fixed_edits(model, output):
    """Publish one consolidated fixed-size candidate, never overwrite a file."""
    if type(model) is not _EditMetadata:
        _reject('EXPECTED_EDIT_METADATA')
    source, output = check_edit_paths(model._source, output, model._digest)
    plan = model.validate()
    if not plan['edit_count']:
        _reject('EMPTY_EDIT_PLAN')
    revision = plan['revision']
    with PDB(source) as pdb:
        native = read_edit_tpi(pdb, pdb.tpi()['records'])
        # Do not silently extend the hashless writer to arbitrary headers.
        if struct.unpack_from('<I', native.raw)[0] != 20040203:
            _reject('TPI_VERSION_UNSUPPORTED')
        if native.hash_index == 0xffff and any(struct.unpack_from('<6i', native.raw, 32)):
            _reject('HASHLESS_INDEX_GEOMETRY')
        replacements = _replacements(native, plan)
    destination = output.resolve()
    staged_pin = None

    def current():
        model._check_source()
        if model.revision() != revision:
            _reject('REVISION_DRIFT')
        if output.resolve() != destination:
            _reject('OUTPUT_PATH_DRIFT')
        if staged_pin is not None and file_sha256(staged_pin[0]) != staged_pin[1]:
            _reject('CANDIDATE_DRIFT')

    def stage(staged):
        nonlocal staged_pin
        msf.clone_with_replacements(source, staged, replacements)
        proof = compare_fixed_edits(source, staged, plan)
        if proof['source_sha256'] != model._digest:
            _reject('SOURCE_PROOF_DRIFT')
        with PDB(staged) as candidate:
            graph, _ = candidate.reference_graph_tpi()
            if candidate.validate_reference_graph(graph)['source_sha256'] != proof['candidate_sha256']:
                _reject('CANDIDATE_GRAPH_INVALID')
        staged_pin = (staged, proof['candidate_sha256'])
        return {'status': 'validated_candidate_published', 'source_sha256': model._digest,
                'revision': revision, 'candidate_sha256': proof['candidate_sha256'],
                'edit_count': plan['edit_count'], 'owner_count': len(plan['owners']),
                'changed_type_indices': proof['changed_type_indices'],
                'changed_logical_streams': proof['changed_logical_streams'],
                'size': staged.stat().st_size, 'independent_binary_proof': True,
                'independent_verification': False, 'native_abi_certified': False,
                'seed_promotion_authorized': False}

    return publish_new(output, prefix='.wb-edit-fixed-', filename='candidate.pdb',
                       stage=stage, current=current, reject=_reject)
