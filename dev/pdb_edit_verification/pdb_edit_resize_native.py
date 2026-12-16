"""Private same-index native growth candidate executor over explicit layouts.

This produces disposable debug-info candidates, not ABI or cross-stream proof.
Only the P06A physical-layout subset is admitted. No public lifecycle yet.
"""
import hashlib
import struct

from workbench import codeview, msf
from workbench.candidate_lifecycle import publish_new
from workbench.pdb import PDB
from workbench.pdb_edit_records import append_inline_member, rebuild_same_index_tpi
from workbench.pdb_edit_resize import _plan_resize
from .pdb_edit_resize_compare import compare_resize
from workbench.pdb_edit_source import check_edit_paths, read_edit_tpi
from workbench.util import file_sha256


from workbench.pdb_edit_resize_native import _replace_field, _reject

def _replacements(native, plan):
    if struct.unpack_from('<I', native.raw)[0] != 20040203:
        _reject('TPI_VERSION')
    if native.hash_index == 0xffff and any(struct.unpack_from('<6i', native.raw, 32)):
        _reject('HASHLESS_INDEX_GEOMETRY')
    rows = list(native.rows)
    changed = []
    for layout in plan['layouts']:
        oi, fi = layout['index'], layout['field_list_index']
        original, field = rows[oi - 0x1000], rows[fi - 0x1000]
        if (hashlib.sha256(original).hexdigest() != layout['record_sha256'] or
                hashlib.sha256(field).hexdigest() != layout['field_list_sha256']):
            _reject('RECORD_PIN_DRIFT')
        count = len(layout['members'])
        owner = bytearray(original)
        struct.pack_into('<H', owner, 4, count)
        struct.pack_into('<H', owner, 20, layout['size'])
        rows[oi - 0x1000] = bytes(owner)
        changed.append(oi)
        updated = _replace_field(field, layout)
        if updated != field:
            rows[fi - 0x1000] = updated
            changed.append(fi)
    return rebuild_same_index_tpi(native, rows, changed)

def _save_resize(source, output, *, expected_source_sha256, root_index, layouts):
    """Re-admit declarations, stage, compare and publish one new candidate."""
    source, output = check_edit_paths(source, output, expected_source_sha256)
    plan = _plan_resize(source, expected_source_sha256=expected_source_sha256,
                        root_index=root_index, layouts=layouts)
    with PDB(source) as pdb:
        native = read_edit_tpi(pdb, pdb.tpi()['records'])
        replacements = _replacements(native, plan)
    destination = output.resolve()
    staged_pin = None

    def current():
        if file_sha256(source) != expected_source_sha256:
            _reject('SOURCE_DRIFT')
        if output.resolve() != destination:
            _reject('OUTPUT_PATH_DRIFT')
        if staged_pin is not None and file_sha256(staged_pin[0]) != staged_pin[1]:
            _reject('CANDIDATE_DRIFT')

    def stage(staged):
        nonlocal staged_pin
        msf.clone_with_replacements(source, staged, replacements)
        proof = compare_resize(source, staged, plan)
        with PDB(staged) as candidate:
            graph, _ = candidate.reference_graph_tpi()
            if candidate.validate_reference_graph(graph)['source_sha256'] != proof['candidate_sha256']:
                _reject('CANDIDATE_GRAPH_INVALID')
        staged_pin = (staged, proof['candidate_sha256'])
        return dict(proof, status='validated_resize_candidate_published',
                    metadata_sha256=plan['metadata_sha256'], owner_count=len(plan['layouts']),
                    independent_binary_proof=True, independent_verification=False,
                    complete_dependency_closure_certified=False, native_abi_certified=False,
                    seed_promotion_authorized=False, explicit_holds=plan['explicit_holds'])

    return publish_new(output, prefix='.wb-edit-resize-', filename='candidate.pdb',
                       stage=stage, current=current, reject=_reject)
