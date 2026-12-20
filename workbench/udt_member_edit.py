"""Shared same-index scalar-member edit mechanics (no new edit permissions).

The caller still defines the permitted member transformation and supplies an
independent binary oracle. This module owns source admission, TPI stream
rebuilding and publication only. The original owner size and index survive.
"""
from pathlib import Path
from typing import NamedTuple

from . import codeview, msf
from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .typed_source_differential import inspect_source_udt
from .pdb_edit_source import EditTpi, check_edit_paths, read_edit_tpi
from .pdb_edit_records import rebuild_same_index_tpi


class _MemberSource(NamedTuple):
    source: Path
    output: Path
    digest: str
    owner_index: int
    owner_size: int
    member_count: int
    field_index: int
    raw: bytes
    hash_index: int
    hashes: bytes | None
    rows: tuple


def _reject(reason):
    raise PdbError('UDT_MEMBER_EDIT_' + reason)

def load_member_source(source, output, digest, type_index, name):
    """Admit exactly the previously supported complete scalar UDT source."""
    source, output = check_edit_paths(source, output, digest)
    from .pdb import PDB
    with PDB(source) as prior:
        graph, _ = prior.reference_graph_tpi()
        if prior.validate_reference_graph(graph)['source_sha256'] != digest:
            _reject('SOURCE_GRAPH_INVALID')
        records = prior.tpi()['records']
        owner = inspect_source_udt(records, type_index)
        if owner['name'] != name:
            _reject('OWNER_NAME_MISMATCH')
        field = owner['field_list_index']
        owners = [r.index for r in records
                  if r.kind in (codeview.LF_STRUCTURE, codeview.LF_CLASS, codeview.LF_UNION)
                  and not r.forward and r.field_list == field]
        if owners != [type_index]:
            _reject('SHARED_FIELDLIST')
        native = read_edit_tpi(prior, records)
    return _MemberSource(source, output, digest, type_index, owner['size'],
                         owner['source_member_count'], field, native.raw, native.hash_index,
                         native.hashes, native.rows)

def rebuild_member_streams(plan, new_field, *, new_owner=None):
    """Replace only the admitted fieldlist and optional member-count record."""
    rows = list(plan.rows)
    rows[plan.field_index - 0x1000] = new_field
    changed = (plan.field_index,)
    if new_owner is not None:
        rows[plan.owner_index - 0x1000] = new_owner
        changed = (plan.owner_index, plan.field_index)
    source = EditTpi(plan.raw, plan.hash_index, plan.hashes, plan.rows)
    return rebuild_same_index_tpi(source, rows, changed)

def publish_member_edit(plan, replacements, *, compare, proof_check, expected_count,
                        prefix, changed_error):
    """Require the operation's independent proof and validate actual candidate."""
    from .pdb import PDB
    with CandidateTransaction(plan.source, plan.output, plan.digest, prefix=prefix) as tx:
        msf.clone_with_replacements(plan.source, tx.candidate, replacements)
        proof = compare(plan.source, tx.candidate)
        if proof['source_sha256'] != plan.digest or not proof_check(proof):
            _reject('INDEPENDENT_BINARY_PROOF_FAILED')
        with PDB(tx.candidate) as candidate:
            graph, _ = candidate.reference_graph_tpi()
            if candidate.validate_reference_graph(graph)['source_sha256'] != proof['candidate_sha256']:
                _reject('CANDIDATE_GRAPH_INVALID')
            owner = inspect_source_udt(candidate.tpi()['records'], plan.owner_index)
            if (owner['size'], owner['field_list_index'], owner['source_member_count']) != (
                    plan.owner_size, plan.field_index, expected_count):
                _reject('CANDIDATE_OWNER_GEOMETRY_OR_COUNT_CHANGED')
        tx.publish(proof['candidate_sha256'], changed_error=changed_error)
    return proof
