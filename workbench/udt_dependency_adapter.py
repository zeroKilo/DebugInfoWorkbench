"""WB-15 5B.2: guarded, profile-preserving delegate for disposable PDBs.

A source-pinned DAG observation is a *necessary*, never sufficient, preflight.
Each of the four original writers retains its own external evidence and
physical-reference/producer constraints and independent raw-stream oracle.
No new generalized graph writer or ABI admission is implemented here.
"""
import os
import tempfile
from pathlib import Path

from .errors import PdbError
from .util import file_sha256


def _fail(reason):
    raise PdbError('UDT_DEPENDENCY_ADAPTER_' + reason)


def _profile_dispatch(profile):
    # Late imports avoid changing the legacy writer imports or permissions.
    if profile == 'growth':
        from .udt_byvalue_growth import publish_udt_byvalue_growth as publish
        from .udt_byvalue_growth_differential import compare_candidate_udt_byvalue_growth as compare
    elif profile == 'fanout':
        from .udt_byvalue_fanout import publish_udt_byvalue_fanout as publish
        from .udt_byvalue_fanout_differential import compare_candidate_udt_byvalue_fanout as compare
    elif profile == 'chain':
        from .udt_byvalue_chain import publish_udt_byvalue_chain as publish
        from .udt_byvalue_chain_differential import compare_candidate_udt_byvalue_chain as compare
    elif profile == 'branch_chain':
        from .udt_byvalue_branch_chain import publish_udt_byvalue_branch_chain as publish
        from .udt_byvalue_branch_chain_differential import compare_candidate_udt_byvalue_branch_chain as compare
    else:
        _fail('UNSUPPORTED_PROFILE')
    return publish, compare


def _writer_fields(profile, child_index, child_name, parents, new_field,
                   chain_parent_index, grandparent_index, grandparent_name):
    # Every historical integration call receives exactly its old documented keys.
    fields = dict(child_index=child_index, child_name=child_name,
                  new_field=dict(new_field))
    if profile in ('growth', 'chain'):
        fields.update(parent_index=parents[0]['index'],parent_name=parents[0]['name'])
    else:
        fields['parents'] = [dict(parent) for parent in parents]
    if profile in ('chain','branch_chain'):
        fields.update(grandparent_index=grandparent_index,
                      grandparent_name=grandparent_name)
    if profile == 'branch_chain':
        fields['chain_parent_index'] = chain_parent_index
    return fields


def _same_inode(a, b):
    try:
        left, right = a.stat(follow_symlinks=False), b.stat(follow_symlinks=False)
    except FileNotFoundError:
        return False
    return left.st_dev == right.st_dev and left.st_ino == right.st_ino


def coordinate_udt_dependency_dag_candidate(source, output, *, expected_source_sha256,
        profile, child_index, child_name, parents, new_field, evidence,
        chain_parent_index=None, grandparent_index=None, grandparent_name=None):
    """Delegate exact supported topology to its *unchanged* historical writer.

    The final output must not exist. Nothing is published until the delegated
    original oracle and an additional independently invoked oracle agree with
    the original plan on exact owner sizes and changed-stream inventory.
    """
    source = Path(source).resolve(strict=True)
    output = Path(output).absolute()
    if (source == output or output.exists() or output.is_symlink() or
            not output.parent.is_dir()):
        _fail('OUTPUT_MUST_BE_ABSENT_DISTINCT')
    from .pdb import PDB
    with PDB(source) as original:
        plan = original.inspect_udt_dependency_dag(
            expected_source_sha256=expected_source_sha256,profile=profile,
            child_index=child_index,child_name=child_name,parents=parents,
            new_field=new_field,chain_parent_index=chain_parent_index,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name)
    if plan['status'] != 'observed_tpi_owner_geometry' or plan['holds'] or not plan['observed_tpi_owner_edges_exact']:
        _fail('OBSERVED_TPI_DEPENDENCY_HELD')
    if (plan['write_authorized'] is not False or
            plan['producer_stream_dependency_closure_certified'] is not False):
        _fail('PLANNER_PERMISSION_INVARIANT')
    # Normalize fanout input *after* inspection; original delegate still checks
    # its own profiles and exact source bytes. Do not mutate caller structures.
    parents = sorted((dict(v) for v in parents), key=lambda v:(v['index'],v['name']))
    args = _writer_fields(profile,child_index,child_name,parents,new_field,
                          chain_parent_index,grandparent_index,grandparent_name)
    publish, compare = _profile_dispatch(profile)
    if file_sha256(source) != expected_source_sha256:
        _fail('SOURCE_CHANGED_BEFORE_DELEGATE')
    fd, temporary = tempfile.mkstemp(prefix='.wb-dag-delegate-',suffix='.pdb',dir=output.parent)
    os.close(fd)
    staged = Path(temporary)
    staged.unlink()  # Original writer insists on absent no-overwrite destination.
    try:
        writer = publish(source, staged, expected_source_sha256=expected_source_sha256,
                         evidence=evidence, **args)
        if (type(writer) is not dict or writer.get('candidate_sha256') != file_sha256(staged)
                or writer.get('source_sha256') != expected_source_sha256):
            _fail('DELEGATE_CANDIDATE_PIN_MISMATCH')
        independent = compare(source, staged, **args)
        if (independent.get('source_sha256') != expected_source_sha256 or
                independent.get('candidate_sha256') != writer['candidate_sha256'] or
                independent.get('changed_logical_streams') != writer.get('changed_logical_streams')):
            _fail('INDEPENDENT_DELEGATED_ORACLE_MISMATCH')
        expected_streams=[2] + ([] if plan['hashed_tpi_stream_index'] is None else
                                 [plan['hashed_tpi_stream_index']])
        if sorted(independent['changed_logical_streams']) != sorted(expected_streams):
            _fail('UNEXPECTED_CHANGED_STREAMS')
        with PDB(staged) as candidate:
            records={r.index:r for r in candidate.tpi()['records']}
            if (any(ix not in records or records[ix].size != expected
                    for ix,expected in ((int(k),v) for k,v in plan['proposed_owner_sizes'].items()))):
                _fail('CANDIDATE_OWNER_SIZES_DISAGREE_WITH_PLAN')
        if file_sha256(source) != expected_source_sha256 or file_sha256(staged) != writer['candidate_sha256']:
            _fail('PREPUBLICATION_SOURCE_OR_CANDIDATE_CHANGED')
        os.link(staged, output)  # never overwrite; retain intervening third-party files
        if (not _same_inode(staged,output) or file_sha256(output) != writer['candidate_sha256']
                or not _same_inode(staged,output)):
            _fail('PUBLISHED_BYTES_CHANGED')
        return {
            'status':'experimental_dag_delegated_disposable_candidate',
            'profile':profile,'source_sha256':expected_source_sha256,
            'candidate_sha256':writer['candidate_sha256'],
            'changed_logical_streams':independent['changed_logical_streams'],
            'topological_owner_indices':plan['topological_owner_indices'],
            'original_owner_sizes':plan['original_owner_sizes'],
            'candidate_owner_sizes':plan['proposed_owner_sizes'],
            'delegated_original_operation':writer['operation'],
            'legacy_writer_candidate_byte_identity_preserved':True,
            'independent_raw_stream_oracle':True,
            'source_pinned':True,
            'producer_stream_dependency_closure_certified':False,
            'native_abi_certified':False,
            'stable_release_approved':False,
            'seed_promotion_authorized':False,
        }
    except BaseException:
        # If somebody replaces the output between link and validation, never
        # unlink their file. A failed publication only rolls back our own inode.
        if _same_inode(staged,output):
            output.unlink(missing_ok=True)
        raise
    finally:
        staged.unlink(missing_ok=True)
