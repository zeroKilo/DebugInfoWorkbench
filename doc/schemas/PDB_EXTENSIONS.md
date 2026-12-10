# PDB extension metadata contracts

These ten input schema IDs extend [fresh PDB base contracts](PDB_BASE.md). They are opt-in envelopes, not interchangeable fields of the base schema. Exact admission is performed by the linked implementation. Examples are in the [runnable contract tests](../../tests/test_pdb_extension_contracts.py) and [generation example](../../examples/api_reference_pdb_generation.py). They demonstrate consistency on compiler fixtures or explicitly hypothetical declarations, not independently established ABI for arbitrary code.

## Exact identifiers and entrypoints

| Input schema | Profile | Admission / writer |
| --- | --- | --- |
| `pe_pdb_workbench.fresh_ipi_metadata.v1` | `msf7_codeview_pe_x64_linked_direct_tpi_ipi` | `fresh_ipi_metadata.preflight` / `fresh_pdb_ipi.build` |
| `pe_pdb_workbench.fresh_ipi_metadata.v2` | `msf7_codeview_pe_x64_linked_direct_tpi_ipi` | same, explicit holds |
| `pe_pdb_workbench.fresh_ipi_metadata.v3` | `msf7_codeview_pe_x64_linked_direct_tpi_ipi` | same, forward static owner opt-in |
| `pe_pdb_workbench.fresh_parameter_names.v1` | `msf7_codeview_pe_x64_name_only_s_local` | `fresh_parameter_names.preflight` / `fresh_pdb_parameters.build` |
| `pe_pdb_workbench.fresh_data_metadata.v1` | `x64_non_tls_objects_v1` | `fresh_data_metadata.preflight` / `fresh_pdb_data.build` |
| `pe_pdb_workbench.fresh_data_metadata.v2` | `x64_non_tls_scoped_objects_v2` | `fresh_data_metadata.preflight_scope_v2` / `fresh_pdb_data.build_scope_v2` |
| `pe_pdb_workbench.fresh_abi_metadata.v1` | `x64_indexed_ipi_bounded_abi_v1` | `fresh_abi_metadata.build` (same-call private admission) |
| `pe_pdb_workbench.fresh_typed_address.v1` | `x64_neutral_typed_companion_v1` | `fresh_typed_address.build`, `verify_saved` |
| `pe_pdb_workbench.fresh_combined_abi.v1` | `x64_indexed_abi_scoped_companion_v1` | `fresh_combined_abi.build`, `verify_saved` |
| `pe_pdb_workbench.x86_parameter_names.v1` | None (no profile field) | `fresh_x86_parameter_names.preflight` / `fresh_x86_symbols.build` / `fresh_x86_pdb.build` |

## Envelope and identity rules

All nine x64 envelopes require `schema`, `profile`, and `manifest` in addition to family-specific fields below. The exact manifest is `{"payload_sha256": "…"}`, SHA-256 of `fresh_metadata.canonical_bytes(payload)` excluding its own manifest. Each nested document retains its own manifest. Module-specific `stamp(payload)` constructs the envelope, not evidence certification. Re-stamp changed rows from inside to outside. Never update source pins merely to make unrelated bytes pass validation.

Keys are exact except listed optional fields. References use declared IDs, not guessed TypeIndices. Evidence strings establish caller assertions, not independently authenticated facts. Integers and booleans are distinct. Outer IPI, parameter and scoped data payload budgets are `MAX_CAPACITY_BYTES` (512 MiB); ABI, typed-address and combined envelopes have a 64 MiB bound. These are admission limits, not measured capacity. IPI, parameter and ABI/companion loaders bound reads and reject duplicate JSON keys and nonfinite constants. Scoped data has `stamp` and `preflight` rather than a dedicated JSON loader. x86 names have no outer manifest, profile or PE field: the x86 symbol builder checks separately supplied PE hash and native code extents.

Preflight is not a portable writer authorization token. Writers re-admit metadata in the same call. `build` returns a candidate (or candidate/catalog pair for companion envelopes); `candidate.write(path)` publishes a disposable native PDB at a new path. Use independent saved-file readback. The original source executable remains unchanged.

## Indexed IPI v1–v3

Sources: [IPI metadata](../../workbench/fresh_ipi_metadata.py), [IPI plan](../../workbench/fresh_ipi_plan.py), [writer](../../workbench/fresh_pdb_ipi.py).

The `metadata` field contains a complete stamped base document at v16 or later. `items` is a nonempty array of at most 262,144 records. Exact item keys:

| Field | Type and contract |
| --- | --- |
| `function_id` | Existing base function ID, unique within items. |
| `kind` | `free`, `static`, or `instance`, matching admitted function method facts. |
| `name` | Nonempty short spelling, trimmed, no `::`, at most 512 UTF-8 bytes. |
| `scope` | For free functions, null or qualified identifier namespace of at most 512 characters; otherwise null. |
| `owner_identity` | Null for free functions; exact admitted UDT ID for methods. |
| `public_ids` | Array of every associated base public ID; no omitted or extra links. |
| `evidence` | Nonempty source/evidence references. |

Free items use `LF_FUNC_ID` referencing `LF_PROCEDURE`; members use `LF_MFUNC_ID` referencing `LF_MFUNCTION`. Plain function names must match short or qualified spelling. Decorated names are retained as independent evidence, not automatically decoded into authoritative identities. Duplicate identity/signature combinations are rejected; overload keys use parameter expression encodings and variadic status, member owner and receiver constness.

v1 requires complete coverage: every base function represented exactly once. v2 adds `coverage_policy: "explicit_partial"` and `holds` (array, max 262,144). Each hold requires `function_id`, `reason_code` (uppercase letter then uppercase alphanumerics/underscore, total 4–64 characters), `reason` (trimmed 12–1024 characters), `public_ids` (complete associated set) and `evidence`. Items and holds are disjoint and their union equals the base catalog. At least one item remains required. Holds preserve base functions and public identities, not fake IPI IDs.

v3 adds `forward_static_policy: "evidenced_empty_forward"` and requires at least one qualified static item with a truly empty forward owner. Its nested method identifies an admitted `EMIT_TRUE_EMPTY_FORWARD` class/struct, `is_static: true`, `this_const: false`, `this_adjust: 0`, `calling_convention: "near_c"`, and `forward_static_evidence`. No complete owner size, field list, method declaration or receiver-only evidence is inferred. Nonstatic forward receivers use separate `receiver_only_evidence`. Only v3 invokes the private base-admission extension; standalone base and earlier envelopes deliberately reject this geometry.

`preflight` reports metadata/PE hashes, normalized items, holds, policy, counts and required record leaves. Allocation of TPI/IPI indices and serialized crosswalks belongs to the writer. See `ipi_v1`, `ipi_v2`, `ipi_v3` test cases. The public v3 example uses a hypothetical static signature, not evidence that the bundled `main` procedure was originally a method.

## x64 source-qualified parameter names

Sources: [parameter metadata](../../workbench/fresh_parameter_names.py), [writer](../../workbench/fresh_pdb_parameters.py).

Root fields: `metadata` (stamped base v16+ or one of the three IPI envelopes), `sources`, `functions`. The 1–1,024 sources have exact keys `id`, `text`, `sha256`; unique IDs, nonempty source text up to 256 KiB UTF-8 each, exact hash over UTF-8 bytes. The 1–262,144 function rows each require:

| Field | Contract |
| --- | --- |
| `function_id`, `rva` | Exact unique base function ID and integer RVA. |
| `source_id`, `declaration` | Existing source ID and exact substring of source text (bounded parser, up to 8,192 characters). |
| `source_argument_count` | Exact declared argument count and base parameter count. |
| `names` | Nonempty subset of source arguments, at most argument count. |
| `evidence` | Required function evidence. |

Each name has `index` (unique zero-based integer, explicit parameters only), `name` (exact declaration spelling, C++ identifier, not keyword, max 256 UTF-8 bytes), `parameter_type` (canonical expression equal to base parameter at index), `location` (null), `evidence`. Names within a function must be unique. For a qualified variadic declaration the final `...` is recognized but is not a named parameter. The parser is narrow; complex nested expressions/function pointers, quoted strings, and ambiguous declarations are held/rejected, not guessed. Implicit `this` is not a source argument. No register, stack slot, or lifetime is established. Report contains `qualified_names`, metadata/PE pins, counts, `location_status: NOT_PROVEN_NAME_ONLY` per name, no claim of external importer acceptance. Writer emits name-only `S_LOCAL`. See `parameters` test.

## Scoped global/static data v1 and v2

Sources: [data metadata](../../workbench/fresh_data_metadata.py), [data writer](../../workbench/fresh_pdb_data.py).

Root fields: `metadata` (stamped v16+ base, IPI v1–v3, or x64 parameter envelope); arrays `sections`, `data_symbols`, `static_members`, `callable_types`. Lists may be empty. Every ID shares the base identity namespace except `storage_id`, identifying storage roots. Validator checks actual PE section geometry and excludes executable/discardable/code sections, PE directory structures and TLS templates. Data lies entirely within allowed virtual section, not raw padding. File-backed, zero-fill and mixed storage are distinguished.

`sections`: at most 128 entries, each `segment` (1-based PE section index, unique), `evidence`. No implicit allowlist.

`data_symbols`: at most 16,384 entries. Each requires `id`, `storage_id`, `name` (UTF-8 at most 512 bytes), `rva` (positive integer), `extent` (positive bytes or null), `type` (storable metadata type expression or null), `linkage`, `scope`, `module_id`, `evidence`, `alias_of` (root ID or null). Optional `static_member_id` links an exact static declaration. Typed extent equals admitted type width. Null extent maps one address without claiming object size. Reference-object types and naked CodeView indices are held; type-width helper uses bounded v16-era field expressions, including arrays, with recursive reference depth at most 16. Scope is an exact object with `kind`, `name`:

| Scope | Constraints |
| --- | --- |
| `global` | Name null; unqualified spelling. |
| `file` | Name equals owning module ID; internal linkage; unqualified spelling. |
| `namespace` | Qualified spelling `scope::short_name`; v1 external only; v2 permits qualified internal data and validates namespace components. |
| `class` | Qualified spelling `scope::short_name`; declared static definitions must link their declaration. |

v1 requires linkage external/internal and a known module even for named-only objects. v2 admits unknown linkage only with `type: null`, `module_id: null`, no static definition; permits namespace-internal data with separately evidenced module ownership. Anonymous namespace spelling is exactly the compiler display form `` `anonymous namespace' `` and cannot carry external linkage in v2. Internal same-name data in different modules may have distinct storage identities. A public spelling cannot ambiguously identify multiple storage roots. Root ranges cannot overlap; aliases are named-only, point directly to a root and agree on storage ID, RVA and extent. Known ownership must match; v2 checks known linkage. Base public names or addresses inside these storage ranges cannot silently be reused.

`static_members`: max 16,384, required `id`, `owner_id`, `name`, `type`, `extent`, `access`, `evidence`. Owner complete class/struct; name unqualified and unique per owner; native public/protected/private access. Extent equals width. A definition, if supplied, uses exact class-qualified spelling, same type and extent, external linkage and declaration ID. Declarations do not add instance bytes.

`callable_types`: max 4,096, required `id`, `return_type`, `parameters` (max 64), `calling_convention: "near_c"`, `pointer_width: 8`, `evidence`. Each extra declaration must be used by a data/static expression; it cannot refer recursively to other callables through this path. A callable pointer uses `{"pointer":{"callable":"id"}}`. TLS, local static storage and addressless constants remain held.

Public admission contains `rows` with normalized address mappings, `statics`, `callables`, nested base/IPI/parameter documents, pins and digest. Writer crosswalk distinguishes external typed `S_GDATA32`, internal typed `S_LDATA32`, name-only `S_PUB32`. Counts separate unique storage, typed roots, named-only roots, aliases, unknown extents and static declarations. v2 has a separate writer entrypoint and handles absent PSI when no publics exist. The v1 example uses a hypothetical module owner for an initialization byte range; v2 demonstrates a reconstructed label with unknown original owner and linkage. Neither changes source bytes.

## Bounded ABI overlay

Source: [ABI metadata](../../workbench/fresh_abi_metadata.py).

Root fields: `ipi` (stamped indexed IPI envelope), `functions` and `types` (assertion arrays, at most corresponding catalog row count, unique IDs). Function assertions: `id`, `row_sha256`, `function_options`, `observations`. Type assertions: `id`, `row_sha256`, `udt_properties`, `observations`. Row hash is SHA-256 of canonical bytes of exact corresponding base row. Observations each have `reference`, `observed_value`, `row_sha256`; 1–32 unique nonempty references, exact repeated value and row pin. No evidence synthesis.

`udt_properties` accepts only 0 or 2 on complete struct/class rows. `function_options` accepts only 0, 1 or 2 (not arbitrary flag combinations): 0 ordinary, 1 aggregate return (return is exact complete struct/class identity), 2 constructor (member, nonconst receiver, void return, matching owner short name). Function must have an admitted IPI item, not a hold. Nonzero options with direct opaque enum identities are held; method owners must be complete except bounded forward constructor/aggregate cases with appropriate receiver/static evidence and without template owner spellings. Nonvanilla methods are excluded from nonzero options; static methods may only use aggregate option 1 among nonzero values. A constructor assertion contradicts explicit owner property zero. The same-call private validator re-admits full nested IPI and exact row evidence. Candidate report includes `abi_function_options`, `abi_udt_properties` and metadata hash. This is a restricted record overlay, not a generic C++ ABI classifier. The `abi` example uses option zero only; nonzero cases are not newly qualified by this example.

## Typed-address companion

Source: [typed address](../../workbench/fresh_typed_address.py).

Root fields: `data` (stamped scope-v2 envelope), `assertions` (up to data row count, unique IDs). Each assertion requires `id`, `row_sha256` (hash of original data row), `identity_kind: "reconstructed"`, `type`, `evidence` (nonempty, no duplicates). Target must be neutral root with unknown linkage, null module and native type, no alias parent or static definition. Known extent exactly matches asserted storable type width. No companion-only callable dependency namespace is accepted. Native `S_PUB32` remains name/address-only; side catalog carries the type expression and admitted type/enum declarations, not fabricated TypeIndex or module.

`build` returns `(candidate, catalog)`; `verify_saved(document, pe_path, pdb_path, catalog)` re-admits and checks saved native representation, stream hashes and catalog. Catalog is stamped `pe_pdb_workbench.typed_address_catalog.v1` (output, not another input schema). `companion_typed_storage` is separate from `native_typed_storage_for_companion` (zero). The `typed` example describes eight verified initialization bytes as a byte array and checks native carrier remains neutral. It does not claim that the original source contained a global array.

## Combined ABI and typed-address envelope

Source: [combined ABI](../../workbench/fresh_combined_abi.py).

Root fields: `abi` (stamped ABI overlay) and `typed_address` (stamped typed-address envelope). Both are fully re-admitted; IPI document reached through the data branch (possibly through parameter-name envelope) must be canonically identical to ABI branch's IPI document. Base metadata and PE pins must match. Matching names or addresses alone are insufficient. Writer reuses admitted data and IPI plans in same call; does not accept caller-supplied admission object. Returns `(candidate, catalog)` with outer `pe_pdb_workbench.combined_abi_catalog.v1` stamped output containing ABI options/properties and nested typed-address catalog. `verify_saved` checks saved native bytes and catalog. Parameter names, ABI annotations and neutral data may coexist without asserting original module ownership. See `combined` example; tampered inner manifests rejected even if outer envelope re-stamped.

## x86 parameter names

Sources: [x86 parameter metadata](../../workbench/fresh_x86_parameter_names.py), [x86 symbols](../../workbench/fresh_x86_symbols.py), [x86 writer](../../workbench/fresh_x86_pdb.py).

Exact root keys: `schema`, `sources`, `functions`. No `profile`, `manifest`, `metadata`, or `rva` field here. `preflight(document, functions, graph)` consumes already source-qualified function rows and an `X86FreshTypeGraph`. Symbol builder validates exact source PE32 hash, RSDS identity, function ranges and raw code hashes; it accepts 1–256 functions.

Sources: list/tuple of 1–256 rows, each `id`, `text`, `sha256`; unique nonblank source ID, exact UTF-8 hash, nonempty text up to 256 KiB. Function rows: `function_id`, `source_id`, `declaration`, `names`, `evidence`; count 1 to catalog size, unique known ID, declaration exact substring up to 8,192 characters. `names` entries: `index`, `name`, `location`, `evidence` (no separate `parameter_type`). Explicit parameter count must match graph decoded signature; zero-based unique indices, exact declaration spelling, unique names, no implicit receiver, null location. Evidence is nonempty list/tuple of nonblank strings. This shares the bounded declaration parser, not x64 envelope or its variadic admission rules.

Report includes source hashes, `qualified_names`, `parameter_name_count`, `function_count`, `location_status: NOT_PROVEN_NAME_ONLY`, and `automatic_IDA_name_import_accepted: false`. Pass document through `fresh_x86_symbols.build(..., parameter_document=doc)` and assemble with `fresh_x86_pdb.build`; no guessed register, stack, scope range or Hex-Rays behavior. The `test_x86_parameter_document` case compiles a one-argument i386 function with clang-cl/lld-link, validates actual declaration and code extent, emits a name-only parameter, and rejects a fabricated location. Positive compiler case skips if optional toolchain missing.

## Reproduce the examples

From repository root:

```bash
python -m pytest -q tests/test_pdb_extension_contracts.py
```

Nine x64 tests build and save native candidates in temporary directories, check exact source preservation and reject wrong profiles/outer hashes; separate semantic controls re-stamp invalid inputs to reach the intended validator. The x86 compiler test uses the same public compiler fixture helper as the PDB API reference. For independent readback retain temporary directory using pytest `--basetemp` and inspect each `.pdb` using LLVM `llvm-pdbutil dump --all`. Do not run any fixture executables. Historical fixture/framing limitations remain as documented in [base contracts](PDB_BASE.md). These examples do not test every admissible combination or perform new capacity stress qualification.
