"""WB-15 Phase 5B.1: source-pinned read-only bounded by-value owner DAG.

The four historical writers and independent candidate-byte oracles are NOT
called or authorized by this planner. Geometry is rechecked through their
existing read-only inspectors. An exact *observed TPI owner* edge set is not
whole-producer, IPI, symbol, ABI, or native-layout closure.
"""
from pathlib import Path

from .errors import PdbError
from .editing import BUILTINS
from .candidate_transaction import _HASH
from .typed_source_differential import inspect_source_udt
from .udt_member_rename_differential import _members
from .udt_byvalue_growth_differential import inspect_pair
from .udt_byvalue_fanout_differential import inspect_fanout_pairs, validate_parent_specs
from .udt_byvalue_chain_differential import inspect_chain
from .udt_byvalue_branch_chain_differential import inspect_branch_chain, _alignment
from .udt_byvalue_branch_chain import _raw_rows
from .util import file_sha256

_PROFILES = {'growth':1, 'fanout':(2,4), 'chain':1, 'branch_chain':2}


def _fail(reason):
    raise PdbError('UDT_DEPENDENCY_DAG_' + reason)


def _identity(index, name):
    if (type(index) is not int or index < 0x1000 or
            type(name) is not str or not name or '\0' in name or
            len(name.encode('utf-8')) > 128):
        _fail('INVALID_TYPE_IDENTITY')
    return index, name


def _parents(profile, parents):
    if type(parents) not in (list, tuple):
        _fail('INVALID_PARENTS')
    if profile in ('growth','chain'):
        if len(parents) != 1:
            _fail('EXACTLY_ONE_PARENT_REQUIRED')
        p=parents[0]
        if type(p) is not dict or set(p) != {'index','name'}:
            _fail('INVALID_PARENT_SPEC')
        return [_identity(p['index'],p['name'])]
    specs=validate_parent_specs(parents)
    if profile == 'branch_chain' and len(specs) != 2:
        _fail('BRANCH_CHAIN_EXACTLY_TWO_PARENTS')
    return specs


def inspect_udt_dependency_dag(pdb, *, expected_source_sha256, profile,
                               child_index, child_name, parents, new_field,
                               chain_parent_index=None, grandparent_index=None,
                               grandparent_name=None):
    """Plan original owner-size deltas for an *existing* supported topology.

    Reports only verifiable original TPI record geometry and inbound owner
    references; no candidate creation and never grants writer admission.
    Extra observed owner inbound edges result in an explicit HELD plan.
    """
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('SOURCE_HASH_PIN_REQUIRED')
    if type(profile) is not str or profile not in _PROFILES:
        _fail('UNSUPPORTED_PROFILE')
    _identity(child_index, child_name)
    specs=_parents(profile,parents)
    if child_index in {idx for idx,_ in specs} or child_name in {name for _,name in specs}:
        _fail('CHILD_PARENT_COLLISION')
    with_chain = profile in ('chain','branch_chain')
    if with_chain:
        _identity(grandparent_index,grandparent_name)
        if (type(chain_parent_index) is not int or
                chain_parent_index not in {idx for idx,_ in specs} or
                grandparent_index in {child_index,*[i for i,_ in specs]} or
                grandparent_name in {child_name,*[n for _,n in specs]}):
            _fail('INVALID_CHAIN_IDENTITIES')
    elif any(value is not None for value in (chain_parent_index,grandparent_index,grandparent_name)):
        _fail('UNEXPECTED_CHAIN_ARGUMENTS')
    if (type(new_field) is not dict or set(new_field) != {'name','type'} or
            type(new_field['name']) is not str or not new_field['name'] or
            '\0' in new_field['name'] or len(new_field['name'].encode('utf-8'))>128 or
            type(new_field['type']) is not str or new_field['type'] not in
            ('int8','uint8','int16','uint16','int32','uint32','float32','int64','uint64')):
        _fail('UNSUPPORTED_NEW_SCALAR')
    source=Path(pdb.path).resolve(strict=True)
    if source.stat().st_size > 256*1024*1024:
        _fail('SOURCE_SIZE_BUDGET_EXCEEDED')
    if file_sha256(source) != expected_source_sha256:
        _fail('STALE_SOURCE_PIN')
    parsed=pdb.tpi()['records']
    raw, hash_stream, _, rows=_raw_rows(pdb)
    if len(raw)>128*1024*1024 or len(rows)>200000:
        _fail('TPI_RESOURCE_BUDGET_EXCEEDED')
    if len(parsed) != len(rows):
        _fail('SOURCE_TPI_RECORD_COUNT_MISMATCH')
    child=inspect_source_udt(parsed,child_index)
    if child['name'] != child_name:
        _fail('CHILD_NAME_MISMATCH')
    if profile == 'growth':
        pair=inspect_pair(parsed,rows,child_index=child_index,child_name=child_name,
                          parent_index=specs[0][0],parent_name=specs[0][1])
        pairs=[dict(pair,parent_index=specs[0][0],parent_name=specs[0][1])]
        chain=None
    elif profile == 'fanout':
        pairs=inspect_fanout_pairs(parsed,rows,child_index=child_index,
                                    child_name=child_name,parents=parents)
        chain=None
    elif profile == 'chain':
        chain=inspect_chain(parsed,rows,child_index=child_index,child_name=child_name,
                            parent_index=specs[0][0],parent_name=specs[0][1],
                            grandparent_index=grandparent_index,grandparent_name=grandparent_name)
        pairs=[dict(chain,parent_index=specs[0][0],parent_name=specs[0][1])]
    else:
        shape=inspect_branch_chain(parsed,rows,child_index=child_index,
             child_name=child_name,parents=parents,chain_parent_index=chain_parent_index,
             grandparent_index=grandparent_index,grandparent_name=grandparent_name)
        pairs=shape['pairs'];chain=shape['chain']
    owner_names={child_index:child_name,**dict(specs)}
    if with_chain: owner_names[grandparent_index]=grandparent_name
    owner_count=len(owner_names)
    if owner_count > 5:
        _fail('OWNER_BUDGET_EXCEEDED')
    if any(r.forward and r.name in owner_names.values() for r in parsed):
        _fail('FORWARD_ALIAS_UNSUPPORTED')
    owner_sizes={child_index:pairs[0]['child_size']}
    for p in pairs:owner_sizes[p['parent_index']]=p['parent_size']
    if with_chain:owner_sizes[grandparent_index]=chain['grandparent_size']
    child_field_index=pairs[0]['child_field_index']
    if new_field['name'] in {m['name'] for m in _members(rows[child_field_index-0x1000])}:
        _fail('NEW_FIELD_NAME_COLLISION')
    _,width=BUILTINS[new_field['type']]
    if any(size+width>=32768 for size in owner_sizes.values()):
        _fail('INLINE_OWNER_SIZE_LIMIT')
    # Each parent must have precisely one complete, terminal by-value member.
    # Existing profile-specific inspectors establish the owner field offsets,
    # absence of gaps and supported structure/fieldlist geometry.
    links=[(child_index,p['parent_index'],p['parent_field_index']) for p in pairs]
    if with_chain:
        links.append((chain_parent_index,grandparent_index,chain['grandparent_field_index']))
    if len({(src,dst) for src,dst,_ in links})!=len(links):
        _fail('DUPLICATE_DEPENDENCY_LINK')
    if profile == 'branch_chain':
        _alignment(shape,rows,new_field)
    else:
        # Conservative read-only alignment check; the historical writers still
        # independently enforce their own complete, profile-specific constraints.
        primitive={idx:n for idx,n in BUILTINS.values()}
        child_members=_members(rows[child_field_index-0x1000])
        child_alignment=max([width]+[primitive[m['type']] for m in child_members])
        if (owner_sizes[child_index]%child_alignment or
                (owner_sizes[child_index]+width)%child_alignment):
            _fail('CHILD_ALIGNMENT_HOLD')
        alignment={child_index:child_alignment}
        for src,dst,field_idx in links:
            members=_members(rows[field_idx-0x1000])
            if any(m['type'] not in primitive and m['type']!=src for m in members):
                _fail('COMPLEX_PARENT_MEMBER_HOLD')
            aligned=max([alignment[src]]+[primitive[m['type']] for m in members if m['type']!=src])
            if (owner_sizes[dst]%aligned or (owner_sizes[dst]+width)%aligned or
                    any(m['offset']%(alignment[src] if m['type']==src else primitive[m['type']])
                        for m in members)):
                _fail('PARENT_ALIGNMENT_HOLD')
            alignment[dst]=aligned
    graph,_=pdb.reference_graph_tpi()
    checked=pdb.validate_reference_graph(graph)
    if checked['source_sha256']!=expected_source_sha256:
        _fail('GRAPH_SOURCE_PIN_MISMATCH')
    nodes={}
    for n in graph.nodes:
        if n.location.space=='tpi':
            nodes.setdefault(n.location.type_index,[]).append(n)
    needed=set(owner_names)|{child_field_index}|{fi for _,_,fi in links}
    if any(len(nodes.get(ix,()))!=1 for ix in needed):
        _fail('GRAPH_NODES_AMBIGUOUS_OR_MISSING')
    expected={idx:set() for idx in owner_names}
    for src,dst,field_index in links:
        expected[src].add(nodes[field_index][0].id)
    observed=[];holds=[]
    for ix in sorted(owner_names):
        owner_id=nodes[ix][0].id
        edges=[e for e in graph.edges if e.target_node==owner_id and not e.semantic_only]
        signature=sorted((e.source_node,e.relation,e.state) for e in edges)
        accepted=sorted((src,'field_member','supported') for src in expected[ix])
        exact=signature==accepted
        observed.append({'type_index':ix,'expected_fieldlist_indices':sorted(
            src for src in (fi for child,dst,fi in links if child==ix)),
            'observed_physical_inbound_count':len(edges),'exact':exact})
        if not exact:holds.append({'type_index':ix,'reason':'OBSERVED_TPI_OWNER_INBOUND_NOT_EXACT'})
    # Canonical topological sequence, deterministic for reordered parent specs.
    order=[child_index]+[i for i,_ in specs]
    if with_chain:order.append(grandparent_index)
    report={
       'status':'observed_tpi_owner_geometry' if not holds else 'held_observed_tpi_dependency',
       'profile':profile,'source_sha256':expected_source_sha256,
       'owner_count':owner_count,'dependency_edge_count':len(links),
       'topological_owner_indices':order,
       'original_owner_sizes':{str(ix):owner_sizes[ix] for ix in order},
       'proposed_owner_sizes':{str(ix):owner_sizes[ix]+width for ix in order},
       'delta_bytes_per_owner':width,
       'dependency_edges':[{'from':src,'to':dst,'owner_fieldlist_index':fi}
                           for src,dst,fi in links],
       'new_field':dict(new_field),'observed_tpi_owner_edges_exact':not holds,
       'observed_physical_inbound':observed,'holds':holds,
       'hashed_tpi_stream_index':None if hash_stream==0xffff else hash_stream,
       'write_authorized':False,'producer_stream_dependency_closure_certified':False,
       'ipi_and_symbol_reference_closure_certified':False,'native_abi_certified':False,
       'candidate_bytes_generated':False,
       'independent_writer_differential_required':True,
       'scope':'read-only original physical TPI owner geometry; no PDB writing authority',
    }
    if file_sha256(source)!=expected_source_sha256:
        _fail('SOURCE_CHANGED_DURING_INSPECTION')
    return report
