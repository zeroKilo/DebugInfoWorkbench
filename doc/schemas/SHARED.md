# Shared data and planning contracts

These declarations are not interchangeable with fresh PDB or ELF/DWARF envelopes. They establish requested edits, record geometry or research state; they do not prove native ABI correctness. See the [Python data structure reference](DATA_STRUCTURES.md) for all 38 inventoried dataclasses, including internal records.

## Generic edit catalog v1

`pe_pdb_workbench.generic_catalog.v1` is consumed by `PDB.plan_catalog_edits`, or by its task wrapper with an archive member name. See [catalog implementation](../../workbench/generic_catalog_import.py) and [intent validation](../../workbench/generic_edit_plan.py). No profile field is accepted. The catalog is for existing PDB planning, not fresh generation. All root keys are mandatory; extra keys are rejected.

| Root key | Contract |
| --- | --- |
| `schema` | Exact literal above. |
| `source_sha256` | Exact expected lowercase SHA-256 of the existing PDB; source is rehashed before and after planning. |
| `source_evidence` | Nonblank explanation, 24–2048 characters after stripping. A label is not independently verified evidence. |
| `types`, `enums`, `publics`, `methods` | JSON arrays, including empty arrays. Total rows 1–50 by default; configurable up to 256. |

Canonical input budget defaults to 512 KiB, configurable from 512 bytes through 8 MiB. Source budget defaults to 256 MiB (allowed 1 byte through 1 GiB). The file decoder uses strict UTF-8 and rejects repeated object keys and nonfinite numbers. Canonicalization rejects floats, nonstring object keys, nesting over 20 and lists/maps over 4096 elements; integers must fit the union of signed and unsigned 64-bit domains. The direct mapping entrypoint validates canonical size, not the original JSON file size. All IDs match `[A-Za-z][A-Za-z0-9_.-]{0,63}` and are unique across families. Names are nonempty UTF-8 without controls or NUL, normally at most 512 bytes (public names 1024).

| Row family | Required keys | Optional keys and constraints |
| --- | --- | --- |
| `types` | `id`, `name`, `udt_kind`, `size`, `fields` | `bases`; kind `structure` or `class`, positive uint32 size, 1–64 fields and at most 16 bases. |
| Field | `name`, `offset`, `type` | `access`: `public`, `protected`, `private`; uint32 offset, names unique case-insensitively within type. |
| Base | `type`, `offset` | Same access grammar; uint32 offset. |
| `enums` | `id`, `name`, `underlying`, `enumerators` | Underlying signed/unsigned int8/16/32/64; 1–256 `name`/`value` pairs, unique case-folded names; values must fit underlying width. |
| `publics` | `id`, `name`, `segment`, `offset`, `flags` | No optional keys; segment 1–65535, uint32 offset, flags 0–3. |
| `methods` | `id`, `public`, `module_index`, `receiver`, `return_type`, `arguments` | Public is nested identity without `id`; module index 0–65535; at most 64 argument references. |

Type references are either exact primitive strings (`void`, `bool`, `char`, `int8`, `uint8`, `int16`, `uint16`, `int32`, `uint32`, `int64`, `uint64`, `float`, `double`), `{"namespace":"TPI","index":4096}` (user type index 0x1000–0xffffffff), or `{"catalog_id":"type_id"}`. The last becomes `{"intent_id":"type_id"}` in a normalized intent. No IPI type reference is accepted. Type IDs cannot self-reference; new type references must resolve to type/enum intents. Dependencies are evaluated in the separate dependency plan; cycles are not solved by sorting input rows. Offsets and names alone do not prove layout or real code identity.

Normalization sorts by intent ID, maps families to `udt_add`, `enum_add`, `public_append`, `method_associate`, and hashes canonical normalized intent data plus the schema, source pin and evidence. Source-pinned planning builds an additional base plan and dependency plan. Expect `HELD_READ_ONLY_CATALOG_PLAN`, `intent_count`, `kind_counts`, `normalized_intents`, `catalog_sha256`, `base_plan`, `dependency_plan`, `execution_order`, and explicit holds. `catalog_admission`, `original_producer_admitted`, `candidate_publication_authorized`, `native_abi_certified` and `windows_importer_certified` are false. A fixture-specific transaction may separately consume a revalidated plan; that does not admit arbitrary original producer layouts.

Executable example (from the repository root; the catalog declaration is hypothetical):

```python
from pathlib import Path
from hashlib import sha256
from workbench.pdb import PDB

path = Path('tests/fixtures/minimal_pe_pdb/minimal.pdb')
pin = sha256(path.read_bytes()).hexdigest()
catalog = dict(schema='pe_pdb_workbench.generic_catalog.v1', source_sha256=pin,
               source_evidence='Synthetic documentation planning example only.',
               types=[dict(id='doc_type', name='DocType', udt_kind='structure', size=4,
                           fields=[dict(name='value', offset=0, type='uint32')])],
               enums=[], publics=[], methods=[])
plan = PDB(path).plan_catalog_edits(catalog=catalog, expected_source_sha256=pin)
assert plan['intent_count'] == 1 and not plan['candidate_publication_authorized']
assert sha256(path.read_bytes()).hexdigest() == pin
```

## Two different intent models

`generic_edit_plan.EditIntent` is a validated requested transaction (`intent_id`, `kind`, `data` via `from_mapping`), storing immutable canonical JSON bytes. `udt_forward_complete` requests target, size, fields and optional bases; `udt_complete_forward` requests a target alone. Target identity requires namespace TPI, index, record SHA-256, native class/structure leaf kind and name. The optional `public_append.pe_location` specifies section index, RVA and optional VA, and requires a separately pinned PE. `EditPlan.from_dict` checks its canonical digest and held status. `ProducerRegistry` declares a source-pinned family and operation list, not producer certification. See the [PDB behavioral reference](../api/behavior/PDB.md).

`graph_contract.EditIntent` is instead a graph mutation request: operation, subject ID, expected revision, evidence IDs, payload. For add operations the subject/revision must be null; other operations need an existing subject and hash. The payload is a caller-owned dictionary; preflight checks its original fingerprint for mutations. `ChangeSet` binds intents to one snapshot and requires unique intent IDs and nonconflicting subjects. Graph preflight always denies emission. `writable_candidate` describes only an individual encoded edge and does not override this rule.

## Graph identity and evidence

See [graph contract](../../workbench/graph_contract.py). Source pins identify exact PDB bytes and optional PE bytes; `producer` and `provenance` are nonblank labels. IDs use a prefix and SHA-256 of canonical JSON. A location supplies source ID and a space; integer coordinates are nonnegative. `segment` and `section_offset` must appear together.

| Space | Identity coordinates |
| --- | --- |
| `tpi`, `ipi` | stream and user type index >= 0x1000; record offset is provenance, not identity. No module or ordinal. |
| `global_symbol`, `raw_stream` | stream and record offset; no type index, module or ordinal. |
| `module_symbol` | stream, module and record offset; no type index or ordinal. |
| `public_index` | stream and ordinal; no type index or module. |
| `draft` | ordinal only; no serialized coordinates or address. |

Evidence requires source ID, claim, record SHA-256, nonnegative start and positive width. `byte_origin` is `raw_record`, `payload_after_kind`, `source_declaration` or `independent_oracle`; optional `record_locator` is a physical node ID, not a content hash. A snapshot verifies the referenced evidence belongs to the source and, when specified, the same physical record. These checks do not independently hash the source bytes or prove the claim.

Nodes identify records by location, with separate revision digest of all fields. States: `supported`, `partial`, `held`; latter two require a matching hold. Holds carry kind, subject, reason, and optional evidence references. Allowed kinds: `unknown_leaf`, `unsupported_producer`, `unsupported_geometry`, `ambiguous_identity`, `unproven_dependency`, `malformed_reference`, `dangling_reference`, `insufficient_evidence`, `unverified_abi`, `unsupported_mutation`, `external_dependency`.

Edges identify relation and field occurrence, not destination. Supported edges require actual target; semantic-only edges cannot claim offset, width or origin. Encoded edges require bounded spans; although the edge constructor accepts payload-relative origins, the snapshot requires `raw_record` until translation is supported. Snapshot collections must be unique and sorted by ID (use `snapshot_of`); missing endpoints, cross-source links, wrong namespaces and orphan holds reject. `Snapshot.to_dict` returns `schema_version` 1.0, the five collections and `snapshot_id`. Derived IDs, node revisions and edge candidate flags accompany record rows. `Preflight` carries reasons, streams, invalidations and draft IDs, not written bytes.

## Native and research declarations

* [Editing](../../workbench/editing.py): `Field`, `Base`, `BitField`, `Reference` are direct Python declarations, not the fresh JSON type-expression grammar. Offsets and sizes are in bytes; bit position is inside the underlying storage unit. Access is one of public/protected/private. `Reference.const` qualifies the referent; `rvalue=True` requests an rvalue reference. The downstream encoder resolves supported types, checks sizes and layouts; instantiating the dataclass alone does not validate it.
* [Layout](../../workbench/layout.py): `Span(name, offset, size)` denotes byte geometry, and `check_spans` checks bounds, gaps and overlaps. A gap requires independent interpretation as padding or unknown bytes.
* [Research dependencies](../../workbench/research.py): `Dependency(owner, target, relationship='by_value', verified=True, source='')` is directional owner → dependency. By default `by_value`, `base`, `array_element` require complete targets. A pointer need not block completion. The default `verified=True` is a caller assertion, not an evidence oracle. `DependencyIndex` computes reverse impact and blockers; independent holds still matter.
* [Journal](../../workbench/journal.py): records use `(entity_kind, entity_id, source_sha256)` identity; evidence adds kind/ref, dependencies add dependency kind/id. JSON details/signatures are supplied by the caller. Sparse mode records selected statuses and their tracked evidence/dependencies, with explicit force support for entities. `CERTIFIED` is rejected by `record`; `VERIFIED_STATIC` is a separately checked claim. Context exit commits on success and rolls back on exception; recording is not promotion.
* [Direct x86 functions](../../workbench/fresh_x86_symbols.py): exact row keys `id`, `name`, `public_name`, `rva`, `length`, `code_sha256`, `signature_index`, `evidence`. 1–256 rows, unique IDs and public names, positive length <= 0x100000, uint32 range, nonoverlapping exact code bytes in a unique executable section, nonempty string evidence, signature from `X86FreshTypeGraph`. PE pin and real RSDS required. This creates symbol streams, not a saved PDB.
* [Direct x86 IPI](../../workbench/fresh_x86_ipi.py): exact item keys `function_id`, `name`, `kind`, `owner`, `evidence`; evidence must intersect the source function's evidence. Free function owner null; instance/static owners must agree with the signature and source-qualified name. Instance receiver and calling convention are checked. At least one item and at most 256 items and 256 holds are accepted; every source function must be covered exactly once by an item or a hold. Hold keys are `function_id`, `reason`, `evidence`; the reason is nonblank and the evidence must intersect source evidence. Hash stream index must be 13. The graph TPI digest must equal the symbol plan pin. Optional parameter naming uses the separately [documented x86 envelope](PDB_EXTENSIONS.md).
* [Architecture](../../workbench/pe_target_profile.py): machine 0x8664/PE32+ is x64; 0x14c/PE32 is x86 and requires opt-in. The profile describes pointer size, CodeView kind/CPU/conventions, not producer admission. [ASLR](../../workbench/aslr.py) keeps preferred image base and supplied load bases distinct from RVA; see the [address guide](../guides/pe/ASLR_ADDRESS_VALIDATION.md).
* [Archive](../../workbench/archive.py) and [runner](../../workbench/runner.py): canonical portable ZIP names and limits (50,000 members, 8 GiB total, 4 GiB/member by default); source hash and output manifest are separate. Output `results/manifest.json` tracks status, tool/API version, mode, input/script/source hashes, progress, metrics and emitted payload hashes. It is not a debug-metadata generation schema. A failed task discards its candidate outputs. More returned mapping details belong to the report reference.

Run `python -m pytest -q tests/test_shared_contracts.py` for the shared catalog, graph, declaration and admission controls. See the [coverage queue](CONTRACT_COVERAGE.md) for remaining returned-record details.
