# PE — API reference

[API categories](INDEX.md) · [Runnable examples](../../examples/api_reference_basics.py)

Entries are alphabetical by callable name, then qualified name. These examples use the bundled fixture and shared variables in the linked runnable script. They are short fragments, not standalone programs. The unavailable compatibility interface is an intentional failure.

Before starting, read [PE headers](../concepts/PE.md), [address spaces](../concepts/ADDRESSES.md), and the [ASLR validation guide](../guides/pe/ASLR_ADDRESS_VALIDATION.md). Basic PE parsing is distinct from AMD64-only detailed mapping and diagnostics. All inspection examples operate on the bundled neutral fixture.

## `ctx.pe.audit_allowed_changes`

ctx.pe.audit_allowed_changesAudit two archive PE members for exact declared file differences.

**Signature:** `ctx.pe.audit_allowed_changes(original_name, candidate_name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1063](../../workbench/context.py#L1063)

**Inputs:** original_name,candidate_name: archive members. Required keyword allowed: list/tuple of exact coordinate,start,size,before_hex,after_hex dictionaries (coordinate=file_offset, rva or preferred va; byte lengths exact); expected_source_sha256: lowercase 64-digit hash; optional expected_candidate_sha256. Budgets: chunk_size=65536, max_regions=1024, max_allowed_bytes=16 MiB, max_file_bytes=2 GiB, max_report_runs=256.

**Returns:** dict with status pass/rejected, source/candidate hashes, file_size, counts (equal,allowed_changed,outside_changed), allowed_intervals, issues, first_failure_offset, change_runs, omitted_change_runs, scope and false write_authorized.

**Errors and limitations:** WorkbenchError on unsupported target, wrong hash, unequal file sizes, malformed/overlapping intervals, ambiguous mappings or budget errors. A content discrepancy returns rejected. Pass only means the declared byte comparison passed, not behavioral correctness.

**Side effects:** Stages inputs; read-only audit.

**Example:**

```python
ctx.pe.audit_allowed_changes("minimal.exe", "minimal.exe", allowed=[], expected_source_sha256=pin)
```

## `workbench.pe.audit_allowed_changes`

workbench.pe.audit_allowed_changesAudit an existing candidate against an exact, source-pinned list of expected differences over the entire physical PE file.

**Signature:** `workbench.pe.audit_allowed_changes(original, candidate, **options)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:258](../../workbench/pe.py#L258)

**Inputs:** original,candidate: local paths or PE objects. Required keyword allowed: list/tuple of exact coordinate,start,size,before_hex,after_hex dictionaries (coordinate=file_offset, rva or preferred va; byte lengths exact); expected_source_sha256: lowercase 64-digit hash; optional expected_candidate_sha256. Budgets: chunk_size=65536, max_regions=1024, max_allowed_bytes=16 MiB, max_file_bytes=2 GiB, max_report_runs=256.

**Returns:** dict with status pass/rejected, source/candidate hashes, file_size, counts (equal,allowed_changed,outside_changed), allowed_intervals, issues, first_failure_offset, change_runs, omitted_change_runs, scope and false write_authorized.

**Errors and limitations:** WorkbenchError on unsupported target, wrong hash, unequal file sizes, malformed/overlapping intervals, ambiguous mappings or budget errors. A content discrepancy returns rejected. Pass only means the declared byte comparison passed, not behavioral correctness.

**Side effects:** Read-only; does not change either image.

**Example:**

```python
audit_allowed_changes(exe, exe, allowed=[], expected_source_sha256=pin)
```

## `workbench.pe.PE.audit_exception_directory`

workbench.pe.PE.audit_exception_directorySummarize every AMD64 exception row while retaining only bounded detail.

**Signature:** `workbench.pe.PE.audit_exception_directory(*, limit=1000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:189](../../workbench/pe.py#L189)

**Inputs:** limit: nonnegative integer (not bool); 0 for counts only.

**Returns:** dict {location,total_records,status_counts,issue_counts,records,omitted_records,diagnostic_only}. All rows counted even when omitted.

**Errors and limitations:** WorkbenchError for invalid limit or mapping/architecture problems.

**Side effects:** Read-only; diagnostic only.

**Example:**

```python
image.audit_exception_directory(limit=1)
```

## `ctx.pe.audit_reserved_ranges`

ctx.pe.audit_reserved_rangesAudit named caller-declared ranges against an archive PE.

**Signature:** `ctx.pe.audit_reserved_ranges(source_name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1069](../../workbench/context.py#L1069)

**Inputs:** source_name: archive member. Required expected_source_sha256 lowercase hash; reservations, occupied, candidates: named interval lists with name,namespace,coordinate,start,size,provenance (pe_file coordinates file_offset/rva/va; ram_stub requires VA). Limits max_intervals=1024, max_interval_bytes=16 MiB, max_report_collisions=256.

**Returns:** dict with pass/collision status, source hash/size, counts, normalized reservations/occupied/candidates, collisions, omitted_collisions; read_only=True; write_authorized, free_space_inferred, live_ram_map_verified, complete_occupancy_certified are false.

**Errors and limitations:** WorkbenchError for unsupported non-AMD64 PE32+, mismatched source pin, invalid range, duplicate name, malformed input, unsupported coordinates or bounds. Collision is a report status, not an exception. Empty/unknown coverage is not free space.

**Side effects:** Stages source; read-only audit.

**Example:**

```python
ctx.pe.audit_reserved_ranges("minimal.exe", expected_source_sha256=pin, reservations=[], occupied=[], candidates=[])
```

## `workbench.pe.audit_reserved_ranges`

workbench.pe.audit_reserved_rangesReport collisions between caller-declared ranges; separate file coordinates from caller-provided memory coordinates.

**Signature:** `workbench.pe.audit_reserved_ranges(source, **options)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:263](../../workbench/pe.py#L263)

**Inputs:** source: local PE path or PE object. Required expected_source_sha256 lowercase hash; reservations, occupied, candidates: named interval lists with name,namespace,coordinate,start,size,provenance (pe_file coordinates file_offset/rva/va; ram_stub requires VA). Limits max_intervals=1024, max_interval_bytes=16 MiB, max_report_collisions=256.

**Returns:** dict with pass/collision status, source hash/size, counts, normalized reservations/occupied/candidates, collisions, omitted_collisions; read_only=True; write_authorized, free_space_inferred, live_ram_map_verified, complete_occupancy_certified are false.

**Errors and limitations:** WorkbenchError for unsupported non-AMD64 PE32+, mismatched source pin, invalid range, duplicate name, malformed input, unsupported coordinates or bounds. Collision is a report status, not an exception. Empty/unknown coverage is not free space.

**Side effects:** Read-only; no mapping of live memory and no write permission.

**Example:**

```python
audit_reserved_ranges(exe, expected_source_sha256=pin, reservations=[], occupied=[], candidates=[])
```

## `ctx.pe.compare_images`

ctx.pe.compare_imagesCompare two archive PE members at equal RVAs.

**Signature:** `ctx.pe.compare_images(left_name, right_name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1058](../../workbench/context.py#L1058)

**Inputs:** left_name,right_name: archive members. start_rva and size: byte interval (default to largest image end); view: raw or mapped; normalize_relocations: optional validated DIR64 comparison; max_regions: retained changed runs; chunk_size: 8 bytes to 1 MiB; max_relocation_blocks/max_relocation_entries: scan budgets.

**Returns:** dict with source hashes/bases, rva,size,view,normalize_relocations, counts and section_counts, regions, omitted_regions, relocation_evidence, read_only and no_equivalence_or_safety_claim. Counts partition requested bytes; raw_equal, raw_different, relocation_adjusted_equal, held_ambiguous, missing_file_backing, virtual_zero_fill, unmapped, unsupported.

**Errors and limitations:** WorkbenchError for unsupported non-AMD64 PE32+, invalid limits/range or changed file. Invalid/missing relocation evidence is reported as holds, not equality. This is not semantic equivalence.

**Side effects:** Stages files; read-only comparison.

**Example:**

```python
ctx.pe.compare_images("minimal.exe", "minimal.exe", start_rva=0x1000, size=8)
```

## `workbench.pe.compare_images`

workbench.pe.compare_imagesCompare two PE images at equal RVAs, irrespective of differing file offsets.

**Signature:** `workbench.pe.compare_images(left, right, *, start_rva=0, size=None, view='mapped', normalize_relocations=False, max_regions=1000, chunk_size=65536, max_relocation_blocks=100000, max_relocation_entries=250000)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pe_image.py:269](../../workbench/pe_image.py#L269)

**Alias of:** `workbench.pe_image.compare_images`.

**Alias of:** `workbench.pe_image.compare_images`.

**Alias of:** `workbench.pe_image.compare_images`.

**Inputs:** left,right: local paths or PE objects. start_rva and size: byte interval (default to largest image end); view: raw or mapped; normalize_relocations: optional validated DIR64 comparison; max_regions: retained changed runs; chunk_size: 8 bytes to 1 MiB; max_relocation_blocks/max_relocation_entries: scan budgets.

**Returns:** dict with source hashes/bases, rva,size,view,normalize_relocations, counts and section_counts, regions, omitted_regions, relocation_evidence, read_only and no_equivalence_or_safety_claim. Counts partition requested bytes; raw_equal, raw_different, relocation_adjusted_equal, held_ambiguous, missing_file_backing, virtual_zero_fill, unmapped, unsupported.

**Errors and limitations:** WorkbenchError for unsupported non-AMD64 PE32+, invalid limits/range or changed file. Invalid/missing relocation evidence is reported as holds, not equality. This is not semantic equivalence.

**Side effects:** Read-only bounded comparison.

**Example:**

```python
compare_images(image, image, start_rva=image.entry_point_rva, size=8)
```

## `workbench.pe.PE.directory_inventory`

workbench.pe.PE.directory_inventoryDescribe data directories and their on-disk mapping status.

**Signature:** `workbench.pe.PE.directory_inventory()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe_image.py:150](../../workbench/pe_image.py#L150)

**Alias of:** `workbench.pe_image.PEImageMixin.directory_inventory`.

**Alias of:** `workbench.pe_image.PEImageMixin.directory_inventory`.

**Alias of:** `workbench.pe_image.PEImageMixin.directory_inventory`.

**Inputs:** No arguments. Mapping of nonempty ordinary directories uses AMD64-only checked RVA runs.

**Returns:** List of dicts containing index,name,rva,size,status; certificate directory also coordinate_system=file_offset. Status absent, malformed_pair, overflow, file_backed, truncated, or mapping statuses/mixed statuses.

**Errors and limitations:** Malformed/unsupported mappings can raise WorkbenchError; directory presence is not semantic validation.

**Side effects:** Read-only.

**Example:**

```python
image.directory_inventory()
```

## `workbench.pe.PE.exception_table_location`

workbench.pe.PE.exception_table_locationFind the raw AMD64 RUNTIME_FUNCTION table without certifying entries.

**Signature:** `workbench.pe.PE.exception_table_location()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:122](../../workbench/pe.py#L122)

**Inputs:** No arguments; optional-header exception directory preferred, .pdata name fallback only if absent.

**Returns:** None if absent or dict {source,rva,size,file_offset,section,complete_rows,trailing_bytes}.

**Errors and limitations:** WorkbenchError for non-AMD64, unbacked/truncated table. Malformed declared mapping does not use fallback.

**Side effects:** Read-only.

**Example:**

```python
image.exception_table_location()
```

## `workbench.pe_target_profile.for_pe`

workbench.pe_target_profile.for_peSelect the validated target geometry used by profile-aware PE/CodeView operations.

**Signature:** `workbench.pe_target_profile.for_pe(pe, *, allow_x86=False)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pe_target_profile.py:43](../../workbench/pe_target_profile.py#L43)

**Inputs:** pe: parsed PE object; allow_x86: explicit opt-in for i386 PE32.

**Returns:** PETargetProfile, windows_x64 or windows_x86.

**Errors and limitations:** PdbError for mismatching machine/magic, disabled x86 or unknown machine. This is not authorization to use an x64-only writer on x86.

**Side effects:** Pure profile selection.

**Example:**

```python
for_pe(image, allow_x86=True)
```

## `workbench.pe.PE.iter_base_relocations`

workbench.pe.PE.iter_base_relocationsInspect ordinary AMD64 PE32+ base relocation metadata, not apply relocations.

**Signature:** `workbench.pe.PE.iter_base_relocations(*, max_blocks=100000, max_entries=250000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe_image.py:178](../../workbench/pe_image.py#L178)

**Alias of:** `workbench.pe_image.PEImageMixin.iter_base_relocations`.

**Alias of:** `workbench.pe_image.PEImageMixin.iter_base_relocations`.

**Alias of:** `workbench.pe_image.PEImageMixin.iter_base_relocations`.

**Inputs:** max_blocks/max_entries: positive scan budgets, default 100000/250000.

**Returns:** Iterator of dicts: site_rva,type,type_name,width,record_rva,status; DIR64 also aligned. ABSOLUTE type 0 is padding; DIR64 type 10 width 8. Missing directory yields no rows.

**Errors and limitations:** WorkbenchError for unsupported target/kind, invalid block geometry, ambiguous/truncated or overlapping sites, exceeded budget.

**Side effects:** Read-only metadata scan.

**Example:**

```python
list(image.iter_base_relocations())
```

## `workbench.pe.PE.iter_exception_records`

workbench.pe.PE.iter_exception_recordsInspect physical AMD64 exception table rows, retaining invalid rows for diagnostics.

**Signature:** `workbench.pe.PE.iter_exception_records()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:154](../../workbench/pe.py#L154)

**Inputs:** No arguments; rows are 12-byte triples.

**Returns:** Iterator of dicts with index,begin_rva,end_rva,unwind_rva,status,reasons; malformed tail instead raw_hex. Status structurally_valid or held_invalid. No table yields empty iterator.

**Errors and limitations:** Mapping/truncation errors may raise WorkbenchError. Structurally valid does not prove function semantics or unwind correctness.

**Side effects:** Read-only streamed diagnostic.

**Example:**

```python
list(image.iter_exception_records())
```

## `workbench.pe.PE.iter_imports`

workbench.pe.PE.iter_importsInspect ordinary AMD64 PE32+ import table entries.

**Signature:** `workbench.pe.PE.iter_imports(*, max_descriptors=4096, max_thunks=200000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe_image.py:230](../../workbench/pe_image.py#L230)

**Alias of:** `workbench.pe_image.PEImageMixin.iter_imports`.

**Alias of:** `workbench.pe_image.PEImageMixin.iter_imports`.

**Alias of:** `workbench.pe_image.PEImageMixin.iter_imports`.

**Inputs:** max_descriptors and max_thunks: bounds for descriptor loop and per-descriptor thunk loop.

**Returns:** Iterator of dicts with dll,descriptor_rva,thunk_rva,iat_rva,width,status,kind; name/hint or ordinal. Missing directory yields no rows.

**Errors and limitations:** WorkbenchError for malformed entries, unsupported bound thunks, truncated names, missing terminators or unsupported architecture. Delay/bound directories not decoded.

**Side effects:** Read-only; does not resolve or load DLLs.

**Example:**

```python
list(image.iter_imports())
```

## `workbench.pe.PE.iter_rva_runs`

workbench.pe.PE.iter_rva_runsDescribe mapping provenance across an RVA interval without reading its contents. AMD64 PE32+ only.

**Signature:** `workbench.pe.PE.iter_rva_runs(rva, size, *, view='mapped')`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe_image.py:93](../../workbench/pe_image.py#L93)

**Alias of:** `workbench.pe_image.PEImageMixin.iter_rva_runs`.

**Alias of:** `workbench.pe_image.PEImageMixin.iter_rva_runs`.

**Alias of:** `workbench.pe_image.PEImageMixin.iter_rva_runs`.

**Inputs:** rva and size: byte interval in unsigned 32-bit RVA space, no wrap; view: mapped or raw.

**Returns:** Iterator of {rva,size,status,file_offset,section}; statuses file_backed, virtual_zero_fill, unmapped, truncated, overlap_ambiguous; unavailable offset/section can be None.

**Errors and limitations:** WorkbenchError for unsupported PE, overflow, invalid view or impossible mapping. Raised during iteration.

**Side effects:** Read-only; mapped mode recognizes virtual zero fill, raw mode does not.

**Example:**

```python
list(image.iter_rva_runs(image.entry_point_rva, 8))
```

## `ctx.pe.open`

ctx.pe.openParse a PE member of the verified task archive.

**Signature:** `ctx.pe.open(name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1049](../../workbench/context.py#L1049)

**Inputs:** name: exact archive member; not a host path.

**Returns:** PE object; see workbench.pe.PE for fields.

**Errors and limitations:** Archive extraction and PE parser errors.

**Side effects:** Stages input on first use; no PE modification.

**Example:**

```python
ctx.pe.open("minimal.exe")
```

## `workbench.pe.PE`

workbench.pe.PEParse the on-disk PE header and section table, without executing the program.

**Signature:** `workbench.pe.PE(path)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:7](../../workbench/pe.py#L7)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** path: local PE file; accepts PE32 or PE32+ optional header.

**Returns:** PE object: path, file_size, machine, optional_magic, pe_kind, entry_point_rva, subsystem, size_of_headers, image_base, size_of_image, file_alignment, section_alignment, exception_directory, data_directories, section_table_offset, raw_section_headers, sections. Section dict keys: name, rva, virtual_size, raw_size, offset, characteristics.

**Errors and limitations:** WorkbenchError on invalid signatures/unsupported header and some malformed tables; truncated data can also raise struct.error or OSError. Parsing alone is not full geometry validation.

**Side effects:** Reads file; no persistent open handle. Later methods reopen file.

**Example:**

```python
PE(exe)
```

## `workbench.pe_target_profile.PETargetProfile`

workbench.pe_target_profile.PETargetProfileImmutable record describing a target profile. Prefer selecting it with for_pe.

**Signature:** `workbench.pe_target_profile.PETargetProfile (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/pe_target_profile.py:13](../../workbench/pe_target_profile.py#L13)

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `machine: int`, `pe_kind: str`, `pointer_size: int`, `cv_near_pointer_kind: int`, `cv_compiler_cpu: int`, `cv_calling_conventions: tuple[int, ...]`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `machine: int`, `pe_kind: str`, `pointer_size: int`, `cv_near_pointer_kind: int`, `cv_compiler_cpu: int`, `cv_calling_conventions: tuple[int, ...]`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `machine: int`, `pe_kind: str`, `pointer_size: int`, `cv_near_pointer_kind: int`, `cv_compiler_cpu: int`, `cv_calling_conventions: tuple[int, ...]`.

**Inputs:** Fields: name (str), machine (int COFF ID), pe_kind (str), pointer_size (bytes), cv_near_pointer_kind (int), cv_compiler_cpu (int), cv_calling_conventions (tuple[int,...]).

**Returns:** Frozen dataclass. x64 has pointer_size=8, x86=4.

**Errors and limitations:** Constructing an arbitrary dataclass does not validate a PE or extend supported encodings.

**Side effects:** In-memory record only.

**Example:**

```python
assert isinstance(for_pe(image), PETargetProfile)
```

## `workbench.pe.PE.read_rva`

workbench.pe.PE.read_rvaRead an RVA interval with provenance instead of guessing unavailable bytes. AMD64 PE32+ only.

**Signature:** `workbench.pe.PE.read_rva(rva, size, *, view='mapped', max_read=16 << 20)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe_image.py:109](../../workbench/pe_image.py#L109)

**Alias of:** `workbench.pe_image.PEImageMixin.read_rva`.

**Alias of:** `workbench.pe_image.PEImageMixin.read_rva`.

**Alias of:** `workbench.pe_image.PEImageMixin.read_rva`.

**Inputs:** rva, size: bytes; view: mapped or raw; max_read: byte cap (16 MiB default).

**Returns:** dict {rva,size,view,runs,data,status}. data is bytes if fully readable, otherwise None. status file_backed, mixed, or held_unreadable. Mapped zero fill synthesized explicitly; raw never synthesizes.

**Errors and limitations:** WorkbenchError for invalid interval/view/budget/unsupported target or changed/truncated read. Nonreadable mapped regions can return held status rather than raise.

**Side effects:** Reads file and allocates bounded data; do not pass bytes directly to JSON encoder.

**Example:**

```python
image.read_rva(image.entry_point_rva, 8)
```

## `workbench.pe.PE.runtime_function_at`

workbench.pe.PE.runtime_function_atFind a runtime-function range at an RVA using a cached sorted table.

**Signature:** `workbench.pe.PE.runtime_function_at(rva, *, exact_start=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:211](../../workbench/pe.py#L211)

**Inputs:** rva: address relative to image; exact_start: require beginning equality when True, otherwise containment.

**Returns:** (begin,end,unwind_rva) tuple or None.

**Errors and limitations:** Errors from initial runtime_functions scan propagate. Assumes unchanged input and does not resolve overlapping ranges semantically.

**Side effects:** Caches table on PE object; no file write.

**Example:**

```python
image.runtime_function_at(image.entry_point_rva, exact_start=True)
```

## `workbench.pe.PE.runtime_functions`

workbench.pe.PE.runtime_functionsRead strict AMD64 runtime-function intervals from exception metadata.

**Signature:** `workbench.pe.PE.runtime_functions()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:77](../../workbench/pe.py#L77)

**Inputs:** No arguments. Declared directory preferred; named .pdata only as fallback.

**Returns:** list of (begin_rva,end_rva,unwind_rva) integer tuples, end exclusive. Zero entries skipped.

**Errors and limitations:** WorkbenchError for non-AMD64, truncated/malformed table, invalid intervals or zero unwind RVA. Does not validate all unwind data or prove semantic function boundaries.

**Side effects:** Read-only.

**Example:**

```python
image.runtime_functions()
```

## `workbench.pe.PE.rva_to_offset`

workbench.pe.PE.rva_to_offsetConvert a section-backed RVA to its raw file offset.

**Signature:** `workbench.pe.PE.rva_to_offset(rva)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:67](../../workbench/pe.py#L67)

**Inputs:** rva: relative virtual address in bytes.

**Returns:** int file offset using first section whose raw-size range covers RVA.

**Errors and limitations:** WorkbenchError if not covered; does not validate overlaps or actual EOF, and does not handle header RVAs. Use read_rva for checked AMD64 reads.

**Side effects:** Read-only arithmetic.

**Example:**

```python
image.rva_to_offset(image.entry_point_rva)
```

## `workbench.pe.PE.sections_by_name`

workbench.pe.PE.sections_by_nameFind all section headers matching a display name.

**Signature:** `workbench.pe.PE.sections_by_name(name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:75](../../workbench/pe.py#L75)

**Inputs:** name: exact case-sensitive decoded section name.

**Returns:** list of section dictionaries, possibly empty; duplicate names possible; returns references to existing dicts.

**Errors and limitations:** No uniqueness or mapping guarantee. Treat returned metadata as read-only.

**Side effects:** Read-only selection.

**Example:**

```python
image.sections_by_name(".text")
```

## `workbench.pe.PE.unwind_chain`

workbench.pe.PE.unwind_chainInspect chained Windows x64 UNWIND_INFO for an exact function start.

**Signature:** `workbench.pe.PE.unwind_chain(begin_rva, *, max_depth=16)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:222](../../workbench/pe.py#L222)

**Inputs:** begin_rva: exact runtime-function start; max_depth: bounded number of chained entries, default 16.

**Returns:** List of dicts {begin_rva,end_rva,unwind_rva,version,flags,code_slots}.

**Errors and limitations:** WorkbenchError for missing exact start, wrong architecture, cycles/depth, unsupported version, bad alignment, truncated metadata or incompatible flags. Does not infer split function extents.

**Side effects:** Read-only; uses cached runtime table.

**Example:**

```python
image.unwind_chain(image.entry_point_rva)
```

## `workbench.pe.PE.va_to_rva`

workbench.pe.PE.va_to_rvaSubtract the preferred image base from a virtual address.

**Signature:** `workbench.pe.PE.va_to_rva(va)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pe.py:73](../../workbench/pe.py#L73)

**Inputs:** va: address at the preferred base, not an arbitrary runtime base.

**Returns:** int (may be negative/out of range).

**Errors and limitations:** No bounds or mapping check; caller must check address validity.

**Side effects:** Pure arithmetic.

**Example:**

```python
image.va_to_rva(image.image_base + image.entry_point_rva)
```

## `workbench.aslr.validate`

workbench.aslr.validateValidate section-relative debug-record address arithmetic at simulated load bases.

**Signature:** `workbench.aslr.validate(pe_path, pdb_path, *, load_bases, expected_rvas=None, max_records=1000000, max_symbol_bytes=128 * 1024 * 1024, expected_pe_sha256=None, expected_pdb_sha256=None)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/aslr.py:211](../../workbench/aslr.py#L211)

**Inputs:** pe_path,pdb_path: local file paths. Required load_bases: list/tuple of 1–32 unsigned integer bases; preferred base prepended and duplicates removed. expected_rvas: optional dict keyed by (stream,record_offset) tuple. max_records=1,000,000 (up to 2,000,000); max_symbol_bytes=128 MiB (up to 512 MiB). Optional lowercase SHA-256 pins; both required for detached PE without RSDS.

**Returns:** Deterministic workbench.aslr_address_validation.v1 report with status resolved/resolved_with_held/invalid/held_no_records, source_sha256, identity, architecture,address_width,preferred_base,load_bases,section_count,records,counts,invalid_records,held_records,missing_expected_records,scanned_records,other_record_kinds,loader_verified=False,promotion_authorized=False. Each supported physical record has segment/offset, stream/record_offset, canonical rva, vas in base order, backing, extent (known procedures only), round_trip and issues; extended-layout zero-segment and absolute-segment records carry held_zero_segment or held_absolute_descriptor with no projected RVA/VA.

**Errors and limitations:** WorkbenchError/PdbError on unsupported direct section mapping, OMAP, invalid geometry, identity mismatch, missing required pins, width overflow or budgets; row errors yield invalid status. Supports matching AMD64 PE32+ and i386 PE32. Does not validate actual loader behavior, live debugger, all symbol kinds or ABI.

**Side effects:** Read-only; rehashes inputs after successful inspection.

**Example:**

```python
validate(exe, pdb, load_bases=[0x180000000, 0x7ff6a8fc0000])
```

## `ctx.pe.validate_aslr_addresses`

ctx.pe.validate_aslr_addressesValidate a matching PE/PDB pair in the input archive at simulated load bases.

**Signature:** `ctx.pe.validate_aslr_addresses(pe_name, pdb_name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1053](../../workbench/context.py#L1053)

**Inputs:** pe_name,pdb_name: exact archive members. Required load_bases: list/tuple of 1–32 unsigned integer bases; preferred base prepended and duplicates removed. expected_rvas: optional dict keyed by (stream,record_offset) tuple. max_records=1,000,000 (up to 2,000,000); max_symbol_bytes=128 MiB (up to 512 MiB). Optional lowercase SHA-256 pins; both required for detached PE without RSDS.

**Returns:** Deterministic workbench.aslr_address_validation.v1 report with status resolved/resolved_with_held/invalid/held_no_records, source_sha256, identity, architecture,address_width,preferred_base,load_bases,section_count,records,counts,invalid_records,held_records,missing_expected_records,scanned_records,other_record_kinds,loader_verified=False,promotion_authorized=False. Each supported physical record has segment/offset, stream/record_offset, canonical rva, vas in base order, backing, extent (known procedures only), round_trip and issues; extended-layout zero-segment and absolute-segment records carry held_zero_segment or held_absolute_descriptor with no projected RVA/VA.

**Errors and limitations:** WorkbenchError/PdbError on unsupported direct section mapping, OMAP, invalid geometry, identity mismatch, missing required pins, width overflow or budgets; row errors yield invalid status. Supports matching AMD64 PE32+ and i386 PE32. Does not validate actual loader behavior, live debugger, all symbol kinds or ABI.

**Side effects:** Stages inputs; read-only validator.

**Example:**

```python
ctx.pe.validate_aslr_addresses("minimal.exe", "minimal.pdb", load_bases=[0x180000000, 0x7ff6a8fc0000])
```
