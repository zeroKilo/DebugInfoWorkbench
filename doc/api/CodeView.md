# CodeView — API reference

[API categories](INDEX.md) · [Runnable examples](../../examples/api_reference_formats.py)

Entries are alphabetical by qualified API name. Code fragments use the imports and variables in the linked example; run the whole script for a working setup. The script uses bundled neutral fixtures or explicitly labeled synthetic byte records.

Read [PDB concepts](../concepts/PDB.md), [CodeView records](../concepts/CODEVIEW.md), [ABI](../concepts/ABI.md) and [type layout](../concepts/TYPE_LAYOUT.md). Preserve original TypeIndices and physical symbol identities; decoding is not proof of semantic completeness.

## `workbench.module_symbols.association_candidates`

workbench.module_symbols.association_candidatesReturn existing reference-backed procedure identities with a required exact public match.

**Signature:** `workbench.module_symbols.association_candidates(pdb, identity=None)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/module_symbols.py:313](../../workbench/module_symbols.py#L313)

**Inputs:** pdb: open PDB; identity: optional (name, section, offset) triple.

**Returns:** List[ProcedureReference] filtered by exact identity, or all if None. Zero or multiple rows are possible.

**Errors and limitations:** Propagates strict reference reader errors before filtering: even another unrelated reference lacking an exact public match can reject the call. The bundled fixture demonstrates this because its C++ public is decorated but its module procedure is not. A matching candidate is not a reconstructed signature or permission to write.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
try:
    ms.association_candidates(pdb)
except errors.PdbError as exc:
    print(exc)  # bundled C++ public has a decorated name
else:
    raise AssertionError("Expected exact-name guard")
```


## `workbench.codeview.count_symbols`

workbench.codeview.count_symbolsCount physical publics without allocating decoded names and objects.

**Signature:** `workbench.codeview.count_symbols(data, *, max_symbols=1000000, max_publics=1000000)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:144](../../workbench/codeview.py#L144)

**Inputs:** data: symbol stream bytes or None; max_symbols,max_publics: integer 1–10,000,000, default 1,000,000 each.

**Returns:** Dict public_symbols,total_symbol_records,by_section (section/public_symbols),unique_sections,zero_section_publics,symbol_framing (packed/aligned4/no_stream).

**Errors and limitations:** PdbError for bad budgets, malformed framing, missing public name termination or count limit. Does not validate GSI/PSI, section mapping or uniqueness.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert cv.count_symbols(symbol_bytes)["public_symbols"] == len(publics)
```


## `workbench.procedures.decode_modifier`

workbench.procedures.decode_modifierRead a strict supported LF_MODIFIER body.

**Signature:** `workbench.procedures.decode_modifier(type_index, type_map)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/procedures.py:62](../../workbench/procedures.py#L62)

**Inputs:** type_index: indexed record; type_map: mapping TypeIndex to Record.

**Returns:** (unmodified_type_index, is_const, is_volatile).

**Errors and limitations:** PdbError for missing/wrong leaf, wrong length/padding, zero or unsupported attributes or dangling indexed referent. Bounded encoding reader, not arbitrary compiler modifier support.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert pr.decode_modifier(0x1001, type_map) == (0x1000, True, False)
```


## `workbench.procedures.decode_reference`

workbench.procedures.decode_referenceInterpret an explicit near64 C++ lvalue or rvalue reference record.

**Signature:** `workbench.procedures.decode_reference(type_index, type_map)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/procedures.py:79](../../workbench/procedures.py#L79)

**Inputs:** type_index and type_map; record must be an LF_POINTER with supported reference mode and 8-byte pointer width.

**Returns:** ReferenceType, or None for absent/non-pointer or non-reference mode.

**Errors and limitations:** PdbError for malformed pointer body, unsupported representation/qualifiers, dangling referent, invalid modifier or void reference. Does not infer references from normal pointers.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert pr.decode_reference(ref_index, ref_map).is_const
```


## `workbench.codeview.decode_type`

workbench.codeview.decode_typeDecode common summary fields for a single record body, preserving raw payload.

**Signature:** `workbench.codeview.decode_type(index, kind, payload)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:45](../../workbench/codeview.py#L45)

**Inputs:** index: numeric type index; kind: numeric leaf; payload: body bytes.

**Returns:** Record; class/structure/interface/union/enum may expose name, forward and field_list, aggregate size if decoded. Unknown leaves retained as raw bytes.

**Errors and limitations:** Partial summary decoder, not a strict complete type validator; malformed records may yield missing fields rather than rejection.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert cv.decode_type(rec.index, rec.kind, rec.payload) == rec
```


## `workbench.procedures.decode_type`

workbench.procedures.decode_typeValidate and decode a bounded LF_PROCEDURE or LF_MFUNCTION and its argument list.

**Signature:** `workbench.procedures.decode_type(index, type_map, *, verified_unique_forward=False, allow_static_member=False, allow_forward_static_member=False, allow_function_options=False, allow_variadic=False, readonly_profile=False)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/procedures.py:188](../../workbench/procedures.py#L188)

**Inputs:** index,type_map; verified_unique_forward skips the duplicate forward-name scan only when independently justified; allow_static_member,allow_forward_static_member,allow_function_options,allow_variadic opt into respective bounded forms; readonly_profile accepts the observed producer-only x86 conventions, attribute bytes, variadic count encoding, static members and reference-pointer representations for read-only audits (no write admission).

**Returns:** Prototype preserving return/parameter indices, owner/receiver, adjustment, function option bits and variadic state.

**Errors and limitations:** PdbError for unsupported calling convention (near-C only), malformed bodies/argument counts, dangling references, invalid receiver or void parameters. Member receiver uses near64 pointer; explicit options limited to 0/1/2 with shape checks, variadic markers require nonzero fixed arity and zero options. Flags do not establish ABI evidence or arbitrary compiler support.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert pr.decode_type(0x1004, type_map).parameters == (0x1002,)
```


## `workbench.procedures.direct_records`

workbench.procedures.direct_recordsFind existing inline procedure records, not module reference targets.

**Signature:** `workbench.procedures.direct_records(data)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/procedures.py:302](../../workbench/procedures.py#L302)

**Inputs:** data: raw framed symbol stream or None.

**Returns:** List[DirectProcedure], possibly empty (None gives []).

**Errors and limitations:** PdbError for malformed packed/aligned framing, short procedure body, zero segment or missing name termination. Does not validate scope, length or signature semantics.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert pr.direct_records(direct_bytes)[0].name == "example"
```


## `workbench.procedures.DirectProcedure`

workbench.procedures.DirectProcedureRepresent an existing inline S_GPROC32/S_LPROC32 record from a supplied stream.

**Signature:** `workbench.procedures.DirectProcedure (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/procedures.py:36](../../workbench/procedures.py#L36)

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `segment: int`, `offset: int`, `type_index: int`, `record_start: int`, `type_field_offset: int`, `kind: int`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `segment: int`, `offset: int`, `type_index: int`, `record_start: int`, `type_field_offset: int`, `kind: int`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `segment: int`, `offset: int`, `type_index: int`, `record_start: int`, `type_field_offset: int`, `kind: int`.

**Inputs:** name,segment,offset,type_index,record_start,type_field_offset,kind.

**Returns:** Frozen DirectProcedure. No extent field in this projection; type_index may be zero.

**Errors and limitations:** Does not represent S_PUB32 or S_PROCREF.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(pr.direct_records(direct_bytes)[0], pr.DirectProcedure)
```


## `workbench.codeview.Member`

workbench.codeview.MemberRepresent a field-list subrecord (not always an instance field).

**Signature:** `workbench.codeview.Member (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:188](../../workbench/codeview.py#L188)

**Constructor:** dataclass fields.

**Declared fields:** `kind: int`, `name: str | None`, `type_index: int | None`, `offset: int | None`, `attributes: int`, `details: dict | None`.

**Constructor:** dataclass fields.

**Declared fields:** `kind: int`, `name: str | None`, `type_index: int | None`, `offset: int | None`, `attributes: int`, `details: dict | None`.

**Constructor:** dataclass fields.

**Declared fields:** `kind: int`, `name: str | None`, `type_index: int | None`, `offset: int | None`, `attributes: int`, `details: dict | None`.

**Inputs:** kind,name,type_index,offset,attributes,details (optional dict). offset may be an instance offset, enum value, or None for non-instance declarations.

**Returns:** Frozen Member. details can contain virtual-base/runtime offsets, overload count, virtual-method properties or nested declaration metadata.

**Errors and limitations:** Do not count every row as instance storage. The record does not establish layout completeness.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(members[0], cv.Member)
```


## `workbench.module_symbols.ModuleInfo`

workbench.module_symbols.ModuleInfoRepresent one DBI module record.

**Signature:** `workbench.module_symbols.ModuleInfo (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/module_symbols.py:23](../../workbench/module_symbols.py#L23)

**Constructor:** dataclass fields.

**Declared fields:** `index: int`, `stream: int`, `symbol_bytes: int`, `name: str`, `object_name: str`.

**Constructor:** dataclass fields.

**Declared fields:** `index: int`, `stream: int`, `symbol_bytes: int`, `name: str`, `object_name: str`.

**Constructor:** dataclass fields.

**Declared fields:** `index: int`, `stream: int`, `symbol_bytes: int`, `name: str`, `object_name: str`.

**Inputs:** index: zero-based module ordinal; stream: module stream index (0xffff absent); symbol_bytes: declared symbol bytes; name,object_name.

**Returns:** Frozen ModuleInfo. Raw S_PROCREF.imod is one-based, not this ordinal.

**Errors and limitations:** A constructed record is not a verified stream binding.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(module_rows[0], ms.ModuleInfo)
```


## `workbench.module_symbols.modules`

workbench.module_symbols.modulesRead DBI module records and validate stream bounds.

**Signature:** `workbench.module_symbols.modules(pdb)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/module_symbols.py:71](../../workbench/module_symbols.py#L71)

**Inputs:** pdb: open PDB instance with DBI stream.

**Returns:** List[ModuleInfo] in physical DBI order.

**Errors and limitations:** PdbError for unsupported/truncated DBI, invalid string/padding, missing stream with declared payload or invalid stream geometry. Does not certify producer layout or source association.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
assert len(ms.modules(pdb)) == 2
```


## `workbench.codeview.numeric_leaf`

workbench.codeview.numeric_leafDecode an immediate or supported integer CodeView numeric leaf.

**Signature:** `workbench.codeview.numeric_leaf(data, offset)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:34](../../workbench/codeview.py#L34)

**Inputs:** data: bytes-like record body; offset: nonnegative byte position.

**Returns:** (value, next_offset). Immediate 16-bit values below 0x8000 or supported signed/unsigned 8/16/32/64-bit numeric encodings; unknown or truncated values return None with the consumed prefix position.

**Errors and limitations:** Not a general floating-point/string numeric leaf decoder. Negative positions or incorrect input types are not a validated contract.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert cv.numeric_leaf(b"\x34\x12", 0) == (0x1234, 2)
```


## `workbench.codeview.parse_fieldlist`

workbench.codeview.parse_fieldlistDecode common member, base, static, enumerator, method and nested-type subrecords.

**Signature:** `workbench.codeview.parse_fieldlist(payload, *, allow_nested=True)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:228](../../workbench/codeview.py#L228)

**Inputs:** payload: LF_FIELDLIST body; allow_nested: default True enables checked LF_NESTTYPE; False keeps older gate behavior.

**Returns:** (list[Member], complete). Nested declarations have offset=None and details non_instance=True. Virtual-base rows retain vbptr and displacement evidence without fixed base offset.

**Errors and limitations:** Unknown/truncated/unsupported subrecords generally stop decoding with complete=False; not all malformed payloads are normalized into that flag. Even complete=True only establishes the supported decoding, not storage layout completeness or reference validity. Field-list continuation not generally resolved here.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert cv.parse_fieldlist(field_payload)[1] is True
```


## `workbench.codeview.parse_methodlist`

workbench.codeview.parse_methodlistStrictly decode an LF_METHODLIST body into overload signatures and encoded virtual slots.

**Signature:** `workbench.codeview.parse_methodlist(payload)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:343](../../workbench/codeview.py#L343)

**Inputs:** payload: record body bytes.

**Returns:** List of dicts attributes,signature_index,vftable_offset_bytes (None for non-introducing methods).

**Errors and limitations:** PdbError for empty/truncated list, unsupported attributes, nonzero reserved or bad final pad. No owner, vtable layout or signature reference verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert cv.parse_methodlist(method_payload)[0]["signature_index"] == 0x1004
```


## `workbench.codeview.parse_symbols`

workbench.codeview.parse_symbolsDecode physical public symbols while counting all framed symbol records.

**Signature:** `workbench.codeview.parse_symbols(data)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:169](../../workbench/codeview.py#L169)

**Inputs:** data: global symbol-record stream bytes or None.

**Returns:** Tuple (list[Public], total_record_count); None returns ([],0).

**Errors and limitations:** PdbError for malformed framing, padding or public body/name. Tries packed then zero-padded 4-byte framing. Unknown kinds counted, not decoded into functions or data.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert cv.parse_symbols(symbol_bytes)[0] == publics
```


## `workbench.codeview.parse_tpi`

workbench.codeview.parse_tpiFrame a TPI or IPI stream and preserve record order and indices.

**Signature:** `workbench.codeview.parse_tpi(data)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:64](../../workbench/codeview.py#L64)

**Inputs:** data: stream bytes with at least the 56-byte header.

**Returns:** Dict with version,first_index,end_index (exclusive),records (list of Record).

**Errors and limitations:** PdbError for missing/truncated header, invalid framing or declared count/length disagreement. Does not verify hash buckets, all leaf semantics or dependency graph.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert len(cv.parse_tpi(tpi_bytes)["records"]) == 12
```


## `workbench.module_symbols.ProcedureReference`

workbench.module_symbols.ProcedureReferenceRepresent an existing global procedure reference and its resolved module procedure.

**Signature:** `workbench.module_symbols.ProcedureReference (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/module_symbols.py:31](../../workbench/module_symbols.py#L31)

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `module_index: int`, `module_stream: int`, `module_offset: int`, `reference_offset: int`, `section: int`, `offset: int`, `length: int`, `type_index: int`, `type_field_offset: int`, `record_kind: int`, `record_end: int`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `module_index: int`, `module_stream: int`, `module_offset: int`, `reference_offset: int`, `section: int`, `offset: int`, `length: int`, `type_index: int`, `type_field_offset: int`, `record_kind: int`, `record_end: int`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `module_index: int`, `module_stream: int`, `module_offset: int`, `reference_offset: int`, `section: int`, `offset: int`, `length: int`, `type_index: int`, `type_field_offset: int`, `record_kind: int`, `record_end: int`.

**Inputs:** Fields: name,module_index,module_stream,module_offset,reference_offset,section,offset,length,type_index,type_field_offset,record_kind,record_end. Module index zero-based; offset section-relative; record_end is the recorded scope-end position.

**Returns:** Frozen ProcedureReference. Type field offset is a physical stream coordinate, not a VA.

**Errors and limitations:** Does not establish a correct signature or function semantics.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(refs[0], ms.ProcedureReference)
```


## `workbench.procedures.Prototype`

workbench.procedures.PrototypeRepresent the strict decoded signature of an existing procedure or member function.

**Signature:** `workbench.procedures.Prototype (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/procedures.py:21](../../workbench/procedures.py#L21)

**Constructor:** dataclass fields.

**Declared fields:** `type_index: int`, `member: bool`, `return_type: int`, `parameters: tuple`, `call: int`, `owner_type: int | None`, `this_type: int | None`, `this_adjust: int`, `receiver_const: bool`, `owner_forward: bool`, `function_options: int`, `variadic: bool`.

**Constructor:** dataclass fields.

**Declared fields:** `type_index: int`, `member: bool`, `return_type: int`, `parameters: tuple`, `call: int`, `owner_type: int | None`, `this_type: int | None`, `this_adjust: int`, `receiver_const: bool`, `owner_forward: bool`, `function_options: int`, `variadic: bool`.

**Constructor:** dataclass fields.

**Declared fields:** `type_index: int`, `member: bool`, `return_type: int`, `parameters: tuple`, `call: int`, `owner_type: int | None`, `this_type: int | None`, `this_adjust: int`, `receiver_const: bool`, `owner_forward: bool`, `function_options: int`, `variadic: bool`.

**Inputs:** type_index,member,return_type,parameters (tuple of fixed TypeIndices),call,owner_type,this_type,this_adjust,receiver_const,owner_forward,function_options,variadic. The last four have defaults.

**Returns:** Frozen Prototype. this_type None for free or static signatures; variadic marks a trailing encoded T_NOTYPE separate from fixed parameters.

**Errors and limitations:** Does not contain parameter names or certify target ABI.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(proto, pr.Prototype)
```


## `workbench.codeview.Public`

workbench.codeview.PublicRepresent one S_PUB32 symbol at its original physical location.

**Signature:** `workbench.codeview.Public (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:20](../../workbench/codeview.py#L20)

**Constructor:** dataclass fields.

**Declared fields:** `kind: int`, `name: str`, `segment: int`, `offset: int`, `flags: int`, `record_offset: int`.

**Constructor:** dataclass fields.

**Declared fields:** `kind: int`, `name: str`, `segment: int`, `offset: int`, `flags: int`, `record_offset: int`.

**Constructor:** dataclass fields.

**Declared fields:** `kind: int`, `name: str`, `segment: int`, `offset: int`, `flags: int`, `record_offset: int`.

**Inputs:** kind,name,segment,offset,flags,record_offset. Segment is the one-based CodeView section, offset relative to that section; record_offset is the byte position in the symbol stream.

**Returns:** Frozen Public, no type index or function size.

**Errors and limitations:** Does not itself establish PE section mapping, uniqueness or ABI.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(publics[0], cv.Public)
```


## `workbench.codeview.Record`

workbench.codeview.RecordRepresent a physical TPI/IPI record with selectively decoded common fields.

**Signature:** `workbench.codeview.Record (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/codeview.py:10](../../workbench/codeview.py#L10)

**Constructor:** dataclass fields.

**Declared fields:** `index: int`, `kind: int`, `payload: bytes`, `name: str | None`, `size: int | None`, `forward: bool`, `field_list: int | None`.

**Constructor:** dataclass fields.

**Declared fields:** `index: int`, `kind: int`, `payload: bytes`, `name: str | None`, `size: int | None`, `forward: bool`, `field_list: int | None`.

**Constructor:** dataclass fields.

**Declared fields:** `index: int`, `kind: int`, `payload: bytes`, `name: str | None`, `size: int | None`, `forward: bool`, `field_list: int | None`.

**Inputs:** index: TypeIndex; kind: numeric leaf; payload: record body excluding framing; optional name,size,forward,field_list.

**Returns:** Frozen Record. Unknown/unprojected fields may be None; forward is a decoded bit, not proof of an empty layout.

**Errors and limitations:** A manual instance does not validate record bytes or references.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(type_map[0x1009], cv.Record)
```


## `workbench.module_symbols.references`

workbench.module_symbols.referencesResolve existing S_PROCREF records to existing S_GPROC32/S_LPROC32 module records.

**Signature:** `workbench.module_symbols.references(pdb, *, require_public=False)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/module_symbols.py:264](../../workbench/module_symbols.py#L264)

**Inputs:** pdb: open PDB; require_public: if True require matching physical public name, section and offset.

**Returns:** List[ProcedureReference] with original module locations, function length and type slot.

**Errors and limitations:** PdbError for malformed streams, invalid imod, missing module record, mismatched name or required public, invalid extent/scope end. Local-only S_LPROCREF not decoded. No inferred associations.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
assert len(ms.references(pdb, require_public=False)) == 2
```


## `workbench.procedures.ReferenceType`

workbench.procedures.ReferenceTypeRepresent a conservatively decoded explicit C++ reference type.

**Signature:** `workbench.procedures.ReferenceType (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/procedures.py:54](../../workbench/procedures.py#L54)

**Constructor:** dataclass fields.

**Declared fields:** `type_index: int`, `referent_type: int`, `is_const: bool`, `rvalue: bool`, `is_volatile: bool`.

**Constructor:** dataclass fields.

**Declared fields:** `type_index: int`, `referent_type: int`, `is_const: bool`, `rvalue: bool`, `is_volatile: bool`.

**Constructor:** dataclass fields.

**Declared fields:** `type_index: int`, `referent_type: int`, `is_const: bool`, `rvalue: bool`, `is_volatile: bool`.

**Inputs:** type_index,referent_type,is_const,rvalue,is_volatile (default False).

**Returns:** Frozen ReferenceType. Qualifiers refer to referent, not pointer-level flags.

**Errors and limitations:** Constructing the record does not validate pointer representation or ABI.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(pr.decode_reference(ref_index, ref_map), pr.ReferenceType)
```
