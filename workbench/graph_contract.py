"""Pass 1b: project-neutral, edition-ready CodeView graph contract.

Schema and read/write *intent* validation only. Not a PDB reader, graph extractor,
serializer, index rebuilder, or authority to rewrite bytes. Standard library.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from functools import cached_property  # instance-scoped; no shared global cache
# Source, Location, Evidence, Hold, Node, Edge and Snapshot contain only
# immutable scalars/tuples and other frozen contract records. Cache only their
# derived scalar ID/revision strings, never dict-returning identity() or
# caller-owned EditIntent/ChangeSet payloads. dataclasses.asdict() ignores caches.
from typing import Any
import hashlib
import json
import re

VERSION = '1.0'
HASH = re.compile(r'^[0-9a-f]{64}$')
SPACES = frozenset({'tpi', 'ipi', 'global_symbol', 'module_symbol', 'public_index', 'raw_stream', 'draft'})
STATES = frozenset({'supported', 'partial', 'held'})
HOLD_KINDS = frozenset({'unknown_leaf', 'unsupported_producer', 'unsupported_geometry',
    'ambiguous_identity', 'unproven_dependency', 'malformed_reference', 'dangling_reference',
    'insufficient_evidence', 'unverified_abi', 'unsupported_mutation', 'external_dependency'})
OPS = frozenset({'add_node', 'replace_node', 'remove_node', 'retarget_edge', 'add_edge', 'remove_edge'})

class ContractError(ValueError):
    pass

def require(ok: bool, msg: str) -> None:
    if not ok: raise ContractError(msg)

def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False).encode('ascii')

def digest(obj: Any) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()

def hashed(s: str) -> bool:
    return isinstance(s, str) and bool(HASH.fullmatch(s))

def id_for(prefix: str, obj: Any) -> str:
    return prefix + ':' + digest(obj)

@dataclass(frozen=True)
class Source:
    pdb_sha256: str
    producer: str
    provenance: str
    pe_sha256: str | None = None
    def __post_init__(self):
        require(hashed(self.pdb_sha256), 'source must carry a pinned PDB SHA-256')
        require(isinstance(self.producer, str) and bool(self.producer.strip()), 'producer label required')
        require(isinstance(self.provenance, str) and bool(self.provenance.strip()), 'provenance required')
        require(self.pe_sha256 is None or hashed(self.pe_sha256), 'invalid PE SHA-256')

    @cached_property
    def id(self) -> str:
        return id_for('source', asdict(self))

@dataclass(frozen=True)
class Location:
    source_id: str
    space: str
    stream: int | None = None
    type_index: int | None = None
    record_offset: int | None = None
    module: int | None = None
    ordinal: int | None = None
    segment: int | None = None
    section_offset: int | None = None
    def __post_init__(self):
        require(isinstance(self.source_id, str) and self.source_id.startswith('source:'), 'source identity required')
        require(self.space in SPACES, 'unsupported coordinate space')
        for field in ('stream','type_index','record_offset','module','ordinal','segment','section_offset'):
            value = getattr(self,field)
            require(value is None or (type(value) is int and value >= 0), 'invalid '+field)
        if self.space in ('tpi','ipi'):
            require(self.stream is not None and self.type_index is not None and self.type_index >= 0x1000,
                'types need explicit stream and user-defined type index')
            require(self.module is None and self.ordinal is None, 'type identity cannot use module/ordinal')
        elif self.space == 'module_symbol':
            require(self.stream is not None and self.module is not None and self.record_offset is not None,
                'module symbol needs stream, module, and module-substream record offset')
            require(self.type_index is None and self.ordinal is None, 'module symbol cannot use type/ordinal identity')
        elif self.space in ('global_symbol','raw_stream'):
            require(self.stream is not None and self.record_offset is not None, 'stream record needs stream and offset')
            require(self.type_index is None and self.module is None and self.ordinal is None,
                'stream record has wrong namespace fields')
        elif self.space == 'public_index':
            require(self.stream is not None and self.ordinal is not None, 'public index entry needs stream and ordinal')
            require(self.type_index is None and self.module is None, 'public index entry has wrong namespace fields')
        elif self.space == 'draft':
            require(self.ordinal is not None and all(x is None for x in
                (self.type_index, self.stream, self.record_offset, self.module, self.segment, self.section_offset)),
                'draft identity uses ordinal only, not serialized coordinates')
        require((self.segment is None) == (self.section_offset is None), 'address label must be complete')
        require(self.space != 'draft' or self.segment is None, 'draft has no executable address')

    def identity(self) -> dict:
        # Physical type record offset is provenance; its type index identifies the
        # original record *within the immutable PDB*. Symbol identities need offsets.
        result = {'source_id':self.source_id, 'space':self.space}
        if self.space in ('tpi','ipi'):
            result.update(stream=self.stream, type_index=self.type_index)
        elif self.space=='module_symbol':
            result.update(stream=self.stream,module=self.module,record_offset=self.record_offset)
        elif self.space=='public_index':
            result.update(stream=self.stream,ordinal=self.ordinal)
        elif self.space=='draft':
            result.update(ordinal=self.ordinal)
        else:
            result.update(stream=self.stream,record_offset=self.record_offset)
        return result

    @cached_property
    def id(self) -> str:
        return id_for('node', self.identity())

@dataclass(frozen=True)
class Evidence:
    source_id: str
    claim: str
    record_sha256: str
    record_byte_start: int
    record_byte_width: int
    byte_origin: str = 'raw_record'
    record_locator: str | None = None  # source-pinned physical Location.id, never a content hash
    def __post_init__(self):
        require(self.source_id.startswith('source:'), 'evidence source required')
        require(bool(self.claim.strip()), 'claim required')
        require(hashed(self.record_sha256), 'record hash required')
        require(type(self.record_byte_start) is int and self.record_byte_start >= 0, 'invalid evidence start')
        require(type(self.record_byte_width) is int and self.record_byte_width > 0, 'invalid evidence width')
        require(self.byte_origin in ('raw_record','payload_after_kind','source_declaration','independent_oracle'),
            'unknown evidence coordinate origin')
        require(self.record_locator is None or (isinstance(self.record_locator, str) and
                self.record_locator.startswith('node:') and len(self.record_locator)==69 and
                hashed(self.record_locator[5:])), 'invalid evidence physical record locator')

    @cached_property
    def id(self) -> str:
        return id_for('evidence', asdict(self))

@dataclass(frozen=True)
class Hold:
    source_id: str
    kind: str
    subject_id: str
    reason: str
    evidence_ids: tuple[str, ...] = ()
    def __post_init__(self):
        require(self.source_id.startswith('source:'), 'hold source required')
        require(self.kind in HOLD_KINDS, 'unknown hold kind')
        require(bool(self.subject_id) and bool(self.reason.strip()), 'hold subject/reason required')
        require(len(set(self.evidence_ids))==len(self.evidence_ids), 'repeated hold evidence')

    @cached_property
    def id(self) -> str:
        return id_for('hold', asdict(self))

@dataclass(frozen=True)
class Node:
    location: Location
    record_kind: str
    state: str
    raw_sha256: str
    raw_size: int
    evidence_ids: tuple[str, ...]
    hold_id: str | None = None
    def __post_init__(self):
        require(bool(self.record_kind.strip()), 'record kind required')
        require(self.state in STATES, 'invalid record state')
        require(hashed(self.raw_sha256), 'node hash required')
        require(type(self.raw_size) is int and self.raw_size > 0, 'invalid raw size')
        require(bool(self.evidence_ids) and len(set(self.evidence_ids))==len(self.evidence_ids), 'node evidence required/unique')
        require((self.state=='supported') == (self.hold_id is None), 'partial/held nodes require hold; supported cannot carry hold')

    @cached_property
    def id(self) -> str:
        return self.location.id

    @cached_property
    def revision(self) -> str:
        return digest(asdict(self))

@dataclass(frozen=True)
class Edge:
    source_node: str
    relation: str
    target_space: str
    target_node: str | None
    state: str
    evidence_ids: tuple[str, ...]
    field_offset: int | None = None
    field_width: int | None = None
    byte_origin: str | None = None
    semantic_only: bool = False
    hold_id: str | None = None
    occurrence: int = 0
    def __post_init__(self):
        require(type(self.occurrence) is int and self.occurrence >= 0, 'invalid edge occurrence')
        require(self.source_node.startswith('node:'), 'edge source must be node ID')
        require(bool(self.relation.strip()) and self.target_space in SPACES, 'edge must explicitly name relation and target space')
        require(self.state in STATES, 'unknown edge state')
        require(bool(self.evidence_ids) and len(self.evidence_ids)==len(set(self.evidence_ids)), 'edge evidence required/unique')
        require((self.state=='supported') == (self.hold_id is None), 'partial/held edge requires hold')
        if self.state=='supported': require(self.target_node is not None, 'supported edge needs actual target')
        if self.target_node is not None:require(self.target_node.startswith('node:'), 'edge destination must be node ID')
        if self.semantic_only:
            require(self.field_offset is None and self.field_width is None and self.byte_origin is None,
                    'semantic-only edge cannot claim writable byte offset')
        else:
            require(self.field_offset is not None and self.field_width is not None and self.byte_origin is not None,
                    'encoded edge needs bounded field offset, width and coordinate origin')
            require(type(self.field_offset) is int and self.field_offset>=0 and
                    type(self.field_width) is int and self.field_width>0, 'invalid encoded field span')
            require(self.byte_origin in ('raw_record','payload_after_kind'), 'invalid encoded field origin')

    @cached_property
    def id(self) -> str:
        # Relation/field occurrence defines stable identity; destination, evidence,
        # status and hold are revisions, not identity (avoids cyclic hold IDs).
        return id_for('edge', {'source_node':self.source_node, 'relation':self.relation,
            'target_space':self.target_space, 'occurrence':self.occurrence,
            'field_offset':self.field_offset, 'field_width':self.field_width,
            'byte_origin':self.byte_origin, 'semantic_only':self.semantic_only})

    @property
    def writable_candidate(self) -> bool:
        return self.state=='supported' and not self.semantic_only and self.target_node is not None

@dataclass(frozen=True)
class Snapshot:
    sources: tuple[Source, ...]
    evidence: tuple[Evidence, ...]
    holds: tuple[Hold, ...]
    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]
    def __post_init__(self):
        for name, values in [('source',self.sources),('evidence',self.evidence),('hold',self.holds),('node',self.nodes),('edge',self.edges)]:
            keys = [x.id for x in values]
            require(len(keys)==len(set(keys)), 'duplicate '+name+' identity')
            require(keys==sorted(keys), 'noncanonical '+name+' ordering')
        src={x.id for x in self.sources}
        evidence={x.id:x for x in self.evidence}
        holds={x.id:x for x in self.holds}
        nodes={x.id:x for x in self.nodes}
        for e in self.evidence: require(e.source_id in src, 'evidence references absent source')
        for h in self.holds:
            require(h.source_id in src, 'hold references absent source')
            require(all(x in evidence and evidence[x].source_id==h.source_id for x in h.evidence_ids), 'hold evidence missing or cross-source')
        for n in self.nodes:
            require(n.location.source_id in src, 'node references absent source')
            require(all(x in evidence and evidence[x].source_id==n.location.source_id and
                (evidence[x].record_locator is None or evidence[x].record_locator==n.id)
                for x in n.evidence_ids), 'node evidence provenance mismatch')
            if n.hold_id is not None:
                require(n.hold_id in holds and holds[n.hold_id].subject_id==n.id and
                    holds[n.hold_id].source_id==n.location.source_id, 'node hold mismatch')
        for e in self.edges:
            require(e.source_node in nodes, 'edge source absent')
            require(all(x in evidence and evidence[x].source_id==nodes[e.source_node].location.source_id and
                (evidence[x].record_locator is None or evidence[x].record_locator==e.source_node)
                for x in e.evidence_ids), 'edge evidence provenance mismatch')
            if e.target_node is not None:
                require(e.target_node in nodes, 'edge target absent')
                require(nodes[e.target_node].location.space==e.target_space, 'edge target namespace mismatch')
                require(nodes[e.target_node].location.source_id==nodes[e.source_node].location.source_id, 'cross-source link requires explicit separate evidence contract')
            if e.hold_id is not None:
                require(e.hold_id in holds and holds[e.hold_id].subject_id==e.id, 'edge hold mismatch')
            if not e.semantic_only:
                n=nodes[e.source_node]
                require(e.field_offset + e.field_width <= n.raw_size, 'edge field exceeds record')
                # byte_origin remains explicit; offset and record-size must use same raw-record frame.
                require(e.byte_origin=='raw_record', 'payload offset requires future layout origin translation')
        referenced_holds={x.hold_id for x in self.nodes if x.hold_id} | {x.hold_id for x in self.edges if x.hold_id}
        require(set(holds)==referenced_holds, 'orphan or untracked hold')

    @cached_property
    def id(self) -> str:
        return id_for('snapshot', {'version':VERSION, 'contents':asdict(self)})

    def to_dict(self) -> dict:
        return {'schema_version':VERSION,'sources':[asdict(x) for x in self.sources],
                'evidence':[dict(asdict(x),id=x.id) for x in self.evidence],
                'holds':[dict(asdict(x),id=x.id) for x in self.holds],
                'nodes':[dict(asdict(x),id=x.id,revision=x.revision) for x in self.nodes],
                'edges':[dict(asdict(x),id=x.id,writable_candidate=x.writable_candidate) for x in self.edges],
                'snapshot_id':self.id}

def snapshot_of(sources, evidence, holds, nodes, edges) -> Snapshot:
    """Only this helper sorts; Snapshot constructor rejects unordered input."""
    return Snapshot(tuple(sorted(sources,key=lambda x:x.id)),
                    tuple(sorted(evidence,key=lambda x:x.id)),
                    tuple(sorted(holds,key=lambda x:x.id)),
                    tuple(sorted(nodes,key=lambda x:x.id)),
                    tuple(sorted(edges,key=lambda x:x.id)))

@dataclass(frozen=True)
class EditIntent:
    operation: str
    subject_id: str | None
    expected_revision: str | None
    evidence_ids: tuple[str, ...]
    payload: dict
    def __post_init__(self):
        require(self.operation in OPS, 'unsupported mutation operation')
        require(bool(self.evidence_ids) and len(set(self.evidence_ids))==len(self.evidence_ids), 'mutation requires distinct evidence')
        require(type(self.payload) is dict, 'mutation payload must be object')
        # Detect mutation of nested caller-owned dict/list values after construction.
        # The preflight is pure and never commits, but intent IDs must not drift silently.
        object.__setattr__(self, '_payload_fingerprint', digest(self.payload))
        if self.operation not in ('add_node','add_edge'):
            require(bool(self.subject_id) and hashed(self.expected_revision or ''), 'mutation needs subject and pinned revision')
        else:
            require(self.subject_id is None and self.expected_revision is None, 'add must not claim serialized identity')

    @property
    def id(self) -> str: return id_for('intent', asdict(self))

@dataclass(frozen=True)
class ChangeSet:
    snapshot_id: str
    intents: tuple[EditIntent, ...]
    reason: str
    def __post_init__(self):
        require(self.snapshot_id.startswith('snapshot:'), 'pinned base snapshot required')
        require(bool(self.reason.strip()) and bool(self.intents), 'change explanation/intents required')
        require(len({x.id for x in self.intents})==len(self.intents), 'duplicate intents')
        subjects=[x.subject_id for x in self.intents if x.subject_id is not None]
        require(len(subjects)==len(set(subjects)), 'conflicting changes to same subject must be combined and revalidated')

    @property
    def id(self) -> str:return id_for('changeset',asdict(self))

@dataclass(frozen=True)
class Preflight:
    changeset_id: str
    base_snapshot_id: str
    valid_for_graph_planning: bool
    emission_authorized: bool
    reasons: tuple[str,...]
    affected_streams: tuple[int,...]
    invalidation_domains: tuple[str,...]
    draft_node_ids: tuple[str,...]
    rollback_required: bool = True
    def to_dict(self) -> dict: return asdict(self)

def preflight(snapshot: Snapshot, changes: ChangeSet) -> Preflight:
    """Validates edit *intents*. Deliberately cannot apply or emit PDB changes."""
    errors=[]; affected=set();invalidations=set();drafts=[]
    if changes.snapshot_id!=snapshot.id: errors.append('STALE_BASE_SNAPSHOT')
    nodes={x.id:x for x in snapshot.nodes};edges={x.id:x for x in snapshot.edges}
    evidence={x.id:x for x in snapshot.evidence}
    known_sources={x.id for x in snapshot.sources}
    for i,intent in enumerate(changes.intents):
        if digest(intent.payload)!=intent._payload_fingerprint:
            errors.append('MUTATED_INTENT_PAYLOAD')
        if not set(intent.evidence_ids).issubset(evidence):
            errors.append('UNKNOWN_MUTATION_EVIDENCE')
        if intent.operation=='add_node':
            owner=intent.payload.get('source_id')
            if owner not in known_sources: errors.append('NEW_NODE_SOURCE_MISSING')
            if owner is not None and any(e in evidence and evidence[e].source_id!=owner for e in intent.evidence_ids):
                errors.append('MUTATION_EVIDENCE_PROVENANCE_MISMATCH')
            # New graph-only identities are isolated from assigned TPI/IPI indices.
            if intent.payload.get('target_space') not in ('tpi','ipi','global_symbol','module_symbol'):
                errors.append('UNSUPPORTED_NEW_NODE_SPACE')
            if not isinstance(intent.payload.get('record_kind'),str) or not intent.payload.get('record_kind'):
                errors.append('MISSING_NEW_NODE_KIND')
            drafts.append(id_for('draft',{'change':changes.id,'ordinal':i}))
            invalidations.add('TYPE_OR_SYMBOL_INDEX_REBUILD_PENDING')
        elif intent.operation=='add_edge':
            src=nodes.get(intent.payload.get('source_node'))
            dest=nodes.get(intent.payload.get('target_node'))
            if src is None or dest is None:
                errors.append('MISSING_EDGE_ENDPOINT')
            elif dest.location.space != intent.payload.get('target_space'):
                errors.append('TARGET_MISSING_OR_WRONG_NAMESPACE')
            elif src.location.source_id!=dest.location.source_id:
                errors.append('CROSS_SOURCE_EDIT_UNSUPPORTED')
            if src is not None:
                if any(e in evidence and evidence[e].source_id!=src.location.source_id for e in intent.evidence_ids):
                    errors.append('MUTATION_EVIDENCE_PROVENANCE_MISMATCH')
                if src.location.stream is not None: affected.add(src.location.stream)
            # New edge is a planned graph relationship, never an approved raw-byte patch.
            invalidations.add('REF_CLOSURE_AND_INDEX_REBUILD_PENDING')
        elif intent.operation in ('replace_node','remove_node'):
            subject=nodes.get(intent.subject_id)
            if subject is None:errors.append('MISSING_MUTATION_SUBJECT');continue
            if subject.revision!=intent.expected_revision:errors.append('STALE_NODE_REVISION')
            if any(e in evidence and evidence[e].source_id!=subject.location.source_id for e in intent.evidence_ids):
                errors.append('MUTATION_EVIDENCE_PROVENANCE_MISMATCH')
            if subject.state!='supported':errors.append('SUBJECT_UNSUPPORTED_OR_HELD')
            if intent.operation=='replace_node' and not hashed(intent.payload.get('new_raw_sha256','')):
                errors.append('REPLACEMENT_RAW_RECORD_MISSING')
            if intent.operation=='remove_node' and any(e.target_node==subject.id for e in snapshot.edges):
                errors.append('INBOUND_DEPENDENTS_REQUIRE_EXPLICIT_REMAP')
            if intent.operation=='remove_node' and snapshot.holds:
                errors.append('INCOMPLETE_GRAPH_CANNOT_PROVE_SAFE_DELETION')
            if subject.location.stream is not None:affected.add(subject.location.stream)
            invalidations.add('TYPE_OR_SYMBOL_INDEX_REBUILD_PENDING')
        else:
            subject=edges.get(intent.subject_id)
            if subject is None:errors.append('MISSING_MUTATION_SUBJECT');continue
            if digest(asdict(subject))!=intent.expected_revision:errors.append('STALE_EDGE_REVISION')
            if any(e in evidence and evidence[e].source_id!=nodes[subject.source_node].location.source_id for e in intent.evidence_ids):
                errors.append('MUTATION_EVIDENCE_PROVENANCE_MISMATCH')
            if not subject.writable_candidate: errors.append('EDGE_NOT_PROVEN_REWRITABLE')
            if intent.operation=='retarget_edge':
                dest=nodes.get(intent.payload.get('target_node'))
                if dest is None or dest.location.space!=subject.target_space:
                    errors.append('TARGET_MISSING_OR_WRONG_NAMESPACE')
                elif dest.location.source_id!=nodes[subject.source_node].location.source_id:
                    errors.append('CROSS_SOURCE_EDIT_UNSUPPORTED')
            if subject.source_node in nodes:
                stream=nodes[subject.source_node].location.stream
                if stream is not None:affected.add(stream)
            invalidations.add('REF_CLOSURE_AND_INDEX_REBUILD_PENDING')
    # Graph intent preflight is not a compiled record writer: serialization never authorized.
    return Preflight(changes.id,snapshot.id,not errors,False,tuple(sorted(set(errors))),
                     tuple(sorted(affected)),tuple(sorted(invalidations)),tuple(drafts))
