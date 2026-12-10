import ast,json,pathlib,re
r=pathlib.Path(__file__).resolve().parents[1]; inv=json.loads((r/'doc/schemas/inventory.json').read_text())
notes={
'combined_abi_catalog':'Side catalog from the combined ABI builder. Nested typed-address catalog retains its own source and native stream pins; ABI option/property rows are assertions, not certified source facts.',
'complete_to_forward_impact':'Read-only impact census for selected TPI complete types. Observed direct/indirect references and capped physical hits do not prove global closure. No writer profile is selected and no candidate is emitted.',
'disposable_same_size_forward':'Saved disposable format-only projection. Physical offsets are changed byte positions; logical streams are MSF stream numbers. It is not approval for original producer edits or external import.',
'fresh_metadata_preflight':'G1 validates metadata against PE identity and normalizes addresses into section/offset pairs. Function lengths and public bindings use metadata IDs; held/forward IDs differ from allocated TPI indices. No writer admission.',
'fresh_pdb_g3':'G3 assembly describes streams, counts, identity crosswalks and version-dependent native records. Counts of physical type records are not counts of complete source structures. Hash list follows logical stream order. Extension builders can add further fields; no external importer claim.',
'fresh_tpi_plan':'G2 allocates standalone TPI records. End index is exclusive. Crosswalk, signatures and callable types use logical metadata identities; edges reference assigned indices. Missing streams explicitly prevent treating this as a full PDB.',
'generic_candidate_host':'Recheck and rehearsal return distinct shapes under one label. The first is a source/record-pin check; the second is a disposable candidate/oracle check. Neither publishes a candidate.',
'generic_catalog_plan':'Normalizes the catalog into bounded intents and computes dependency order. Nested base plan and dependency plan are independently scoped, and catalog admission remains false.',
'generic_dependency_impact':'Observed reference graph and bounded producer census with provisional allocations and declared dependency order. Name-only forward aliases are ambiguous, not proven identity. Limits can truncate observed hits; no complete closure.',
'generic_edit_plan':'Canonical JSON body and plan digest. Original record pins and operation gates describe requested changes and holds, not permission to serialize. Serialized EditPlan adds plan_sha256 (digest of the body excluding itself).',
'generic_producer_profiles':'Reports physical stream observations and candidate operation profiles against a pinned source/plan. Distinguish an observed producer shape from source-specific writer admission.',
'gw_r03_indexed_ipi_forward':'Bounded indexed-IPI forward transaction: preflight and saved candidate have different status/fields. The candidate oracle verifies the admitted subset, not arbitrary producer compatibility or source ABI.',
'integrated_capabilities':'Descriptive family registry, optionally filtered to one operation ID. Common guards apply to the reported families; an entry does not prove a specific input is eligible.',
'partial_producer_v1':'Partial producer readback separates independently verified and held components. A readable component cannot grant write permission or whole-PDB closure.',
'procedure_identity_reconciliation':'Counts all observed references but caps detailed entries. Exact name/address matches are distinct from unresolved decorated-name identity; no inferred equivalence or source ABI proof.',
'producer_capabilities':'Read-only producer inspection with source digest conservation. The family list is descriptive; no writer eligibility is tested by this report.',
'public_append_preflight':'Checks requested public records and reports row rejections/holds separately. Lists required producer/index/PE checks; no physical append or source association certification.',
'public_symbol_counts':'Allocation-light physical symbol census. Counts S_PUB32 records, not unique names or source functions. Packed versus aligned framing is observed; no GSI/PSI verification.',
'readonly_producer_module_reference_compat':'Compares candidate read-only reference offset conventions; a unique observed convention can still be held for writing. Public link is address-only, not decorated-name identity.',
 'type_record_views':'Read-only bounded TPI/IPI record views. First/end are half-open indices; record index memory differs from serialized record area. Raw record views are not a full producer hash or dependency check.',
 'typed_address_catalog':'Companion storage catalog pins PE, base metadata and native streams. A typed companion record with unresolved original ownership does not imply a native typed data record was emitted.',
 'aslr_address_validation':'Checks section-relative address geometry and projected VAs at specified bases, not runtime loader state. Invalid records and missing expected rows make status invalid; empty resolved sets are held. No promotion.',
 'native_catalog':'Projects native type/namespace facts from the physical DWARF graph. Does not merge canonical identities, evaluate expressions, establish source association or project complete function/global semantics.',
 'physical_graph':'Physical DWARF units, DIEs and attribute references. Unknown codes and unread sections are explicit holds. Reference validity does not establish semantic layout.',
 'program_catalog':'Extends native catalog with bounded explicit specification/origin identity, function parameters, code intervals and variable locations. Only single DW_OP_addr is interpreted; ranges/location lists and parameter inheritance remain held.',
 'layout_audit':'Inventory of encoded CodeView UDT geometry. Alignment is not encoded; forward records and unparsed fields do not certify completeness. Member offsets, bitfields and bases are observations, not native source semantics.',
 'reference_transaction_preconditions':'Compares declared maps, rebuilds and draft assignments against observed graph impact. Local declaration coverage can pass while independent proof barriers still block serialization and publication.',
 'resource_envelope':'Source-size and component budget preflight with optional producer readback. Limits are not a portable time/memory guarantee. Successful inventory does not imply rebuild authority.',
 'seed_audit':'Candidate-only audit records source/candidate digests, changed streams, parser checks, type counts and evidence/importer observations. Counts include helper/template UDTs; external certification remains blocked and promotion is false.'}

def key(s):return s.rsplit('.',2)[-2] if s.endswith('.v1') else s.rsplit('.',1)[-1]

def expr(source,n):
 # Render the original spelling, not a Python-version-dependent AST pretty-print.
 segment=ast.get_source_segment(source,n)
 if segment is None:raise ValueError(f'missing source span for {type(n).__name__}')
 return ' '.join(line.strip() for line in segment.splitlines())

def mappings(n):
 if isinstance(n,ast.Dict):return [(k.value if isinstance(k,ast.Constant) else '**',v) for k,v in zip(n.keys,n.values)]
 if isinstance(n,ast.Call):return [(k.arg or '**',k.value) for k in n.keywords]
 return []

def generate():
 out=['# Returned records and reports','','This is a source-backed field reference for all 29 inventoried versioned output labels. Output dictionaries are not interchangeable with writer inputs. The disposable same-size format projection exceptionally reuses its label for a separately validated plan with different fields; DWARF writer reports also reuse their input labels. A successful call can return a hold, a rejected report, or a limited observation. Exceptions are separate from returned states. Fields shown as fixed `False` are explicit non-certification boundaries; absence of a field does not imply approval. The source expressions below are excerpts from the original Python source, with line breaks flattened for display; they describe construction (not JSON examples or a fixed cross-version wire grammar). Integers are numbers in JSON; hashes are SHA-256 hex strings unless stated otherwise. See the [API behavior reference](../api/behavior/INDEX.md) for executable transaction examples.','','## Versioned results','']
 index={}
 for s in inv['schemas']:
  if s['role']!='output':continue
  schema=s['schema']; short=key(schema); p=s['occurrences'][0]['source']; source=(r/p).read_text(encoding='utf-8'); t=ast.parse(source); names={n.targets[0].id for n in ast.walk(t) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and isinstance(n.value,ast.Constant) and n.value.value==schema};
  hits=[]
  for f in ast.walk(t):
   if not isinstance(f,ast.FunctionDef):continue
   for n in ast.walk(f):
    if not isinstance(n,(ast.Dict,ast.Call)):continue
    fields=mappings(n)
    if any(k=='schema' and (isinstance(v,ast.Name) and v.id in names or isinstance(v,ast.Constant) and v.value==schema) for k,v in fields):hits.append((f,n,fields))
  assert hits,schema
  out += [f'### `{schema}`','',notes[short],'']
  variants=[]
  for f,n,fields in hits:
   out += [f'Producer: [`{f.name}`](../../{p}#L{f.lineno}). Construction at line {n.lineno}.','','| Field | Source construction / value |','| --- | --- |']
   for k,v in fields:
    val=expr(source,v).replace('|','\\|').replace('`','\\`');out.append(f'| `{k}` | `{val}` |')
   out.append(''); variants.append({'producer':f.name,'line':n.lineno,'keys':[k for k,v in fields]})
  index[schema]=variants
  # Follow explicit additions to the same mapping in known producers.
  extras={'fresh_metadata_preflight':('report',),'fresh_pdb_g3':('output_report',),'physical_graph':('out',),'program_catalog':('catalog',),'fresh_tpi_plan':('report',),'generic_dependency_impact':('result',),'generic_producer_profiles':('result',)}.get(short,())
  additions=[]
  for n in ast.walk(t):
   if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id in extras and n.func.attr=='update':
    additions.extend((k.arg,expr(source,k.value)) for k in n.keywords if k.arg)
   if isinstance(n,ast.Assign):
    for tgt in n.targets:
     if isinstance(tgt,ast.Subscript) and isinstance(tgt.value,ast.Name) and tgt.value.id in extras and isinstance(tgt.slice,ast.Constant):additions.append((str(tgt.slice.value),expr(source,n.value)))
  if additions:
   out+=['Additional or conditional fields (including replacements):','','| Field | Source construction / value |','| --- | --- |']
   for k,v in additions:out.append(f'| `{k}` | `{v.replace(chr(124),chr(92)+chr(124))}` |')
   out.append('')
  if short=='program_catalog':out+=['Inherited root fields: `file`, `units`, `types`, `namespaces`, `held`, plus `schema`, `status`, and `counts` from the native catalog. The program projection updates held flags rather than silently dropping them.','']
  if short=='public_symbol_counts':out+=['The expanded `counts` mapping contains `public_symbols`, `total_symbol_records`, `by_section`, `unique_sections`, `zero_section_publics`, and `symbol_framing` (`packed`, `aligned4`, or `no_stream` in the lower-level counter). See [`count_symbols`](../../workbench/codeview.py#L144).','']
  if short in ('typed_address_catalog','combined_abi_catalog'):out+=['Returned catalog adds `manifest.payload_sha256`, the canonical digest of the body before inserting the manifest.','']
  if short=='disposable_same_size_forward':out+=['The same label is accepted for a distinct exact-plan input. Its required fields are schema, source_sha256, source_size, target_type_index, target_name, target_record_sha256, candidate_sha256, ipi_sha256, stream_count, ipi_stream, ipi_declared_hash_stream, tpi_hash_stream and expected_physical_diff_offsets. The plan requires separately supplied expected plan SHA-256 and explicit format-only opt-in; the returned report is not that plan. See [exact plan validator](../../workbench/disposable_forward_format.py#L50).','']
  if short=='type_record_views':out+=['Record rows contain index, record offset and length, kind, raw record digest, decoded name/size/forward/field-list facts; `raw_hex` appears only when requested.','']
  if short=='generic_edit_plan':out+=['`EditPlan.to_dict()` appends `plan_sha256`; editing any body field invalidates the digest.','']
 out+=['## Unversioned and reused-label reports','','These reports have no separate output-only version label. For the input schemas reused by DWARF output, distinguish the status and operation, not just `schema`.','','| Report | Fields and interpretation |','| --- | --- |',
 '| [Runner result manifest](../../workbench/runner.py#L72) | `status`, `tool_version`, `api_version`, `mode`, input/script SHA-256, progress snapshots, metrics, source hashes and `files` mapping (size/hash). The manifest does not hash itself. Failed tasks discard declared candidate output and include diagnostics. |',
 '| [Graph snapshot](../../workbench/graph_contract.py#L284) | `schema_version`, sorted sources/evidence/holds/nodes/edges and snapshot identity; see [shared contracts](SHARED.md) and [dataclasses](DATA_STRUCTURES.md). Physical edge identity and evidence provenance remain separate. |',
 '| [Fresh DWARF preflight](../../workbench/elf_dwarf_metadata.py#L858) | Reuses input `schema` and `profile`, source/metadata SHA-256, counts, complete/forward/held IDs, function/public crosswalks, issues and `writer_available`. `REJECTED`, `READY_WITH_HELDS`, `PREFLIGHT_VALID`, `VALID_EMPTY_OR_PARTIAL_CATALOG` distinguish outcomes; preflight alone does not emit a file. |',
 '| [Fresh DWARF build](../../workbench/elf_dwarf_writer.py#L521) | Reuses input schema/profile, version-specific `EXPERIMENTAL_*_WRITTEN`, source/metadata/companion hashes, companion size, counts, symbol/section counts, held and forward type lists, auto-attachment flag, notes and optional producer/generator. Native verification is separate. |',
 '| [Reconstructed DWARF](../../workbench/elf_reconstructed_dwarf.py#L534) | Preflight uses selected schema/profile; rejection carries `issues` and empty `symbols`/`typed_functions`. Build extends admitted report with companion hash/size, physical symbols, mapped sections, DWARF counts and optional producer. `EXPERIMENTAL_RECONSTRUCTED_DWARF_WRITTEN` means generation, not independent verification. |',
 '| [Existing PDB transaction reports](../api/behavior/PDB.md) | Source/candidate pins, changed logical streams and operation-specific slot/record differentials. Do not equate reported write success with full producer or source ABI certification. |',
 '', '## Verification and limits','','`python -m pytest -q tests/test_returned_contracts.py` exercises representative producer reports, exact versioned-label coverage and negative/held boundaries. Some versioned variants are historical/fixture-scoped and documented directly from the producer, rather than newly executed. The source expressions preserve nested mapping construction where inline; delegated and extension-specific mappings are linked to their producer and existing API/metadata references. This is not an exhaustive formal grammar of every dynamic nested dictionary. No native ABI, importer or seed acceptance follows from these reports.','']
 return '\n'.join(out),index
if __name__=='__main__':
 import sys
 text,index=generate(); outputs={'RETURNED_RECORDS.md':text,'returned_records.json':json.dumps(index,indent=2,sort_keys=True)+'\n'}
 for name,data in outputs.items():
  path=r/'doc/schemas'/name
  if '--check' in sys.argv:
   assert path.read_text()==data, name+' drift'
  else: path.write_text(data)
 print(len(index),sum(map(len,index.values())),len(text.split()))
