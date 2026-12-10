> Historical profile reference. Check the current runtime before using it.

# Fresh ARM ELF/DWARF metadata preflight (v1 profile)

**This is a read-only catalog validator, not a DWARF writer.** This guide describes the original v1 metadata profile. The canonical runner and `API_VERSION=1` are unchanged.

## Portable usage

Input ZIP contains `fixture.stripped.so` and `elf_dwarf_metadata.json`. Call `ctx.elf.preflight_dwarf_metadata('elf_dwarf_metadata.json', 'fixture.stripped.so')` from a trusted task; see the current [API reference](../../API_REFERENCE.md) and relevant fixture metadata.

Use the standard three-argument runner with a task that calls the preflight API.

The operation returns a deterministic report with validation status, source SHA-256, canonical metadata SHA-256, retained complete/forward/held IDs, exact physical ELF symbols and all detected errors (up to 500). It does not infer ABI facts or make a `.so.debug` file.

## Versioned metadata envelope

- `schema`: `workbench.elf_dwarf.fresh_metadata.v1`
- `profile`: `elf32_arm_eabi5_dwarf4_detached`
- `source`: required SHA-256, file size, ELF class 32, little-endian, ET_DYN, EM_ARM (40), actual EABI flags, raw section-table SHA-256, raw program-table SHA-256. No guessed build-id/debuglink or load base.
- `units`: stable IDs and *grouping labels only*, not invented file paths or compiler-generated compilation units.
- `types`: unique IDs, kind, admission state and exact evidence strings. At present: primitive base types, 1/2/4/8-byte enums with checked values, native structs/classes/unions with caller-attested source-verified physical field offsets, pointers/references, fixed arrays, typedefs and true incomplete forwards.
- `functions`: typed source-bound ELF definition symbols, or explicitly declaration-only signatures. Return type, parameters, optional owner, unit, original symbol table/index/raw address/name, and evidence. Raw Thumb address and derived code address remain separate. Defined functions must have nonempty valid ranges inside executable source sections.
- `publics`: independently identified physical defined function or data symbols, preserving table, index, raw name and value. A typed function may refer to the same physical source entry as one public without creating a duplicate public identity.

For a source record with status `RETAIN_COMPLETE`, the metadata assertion **does not certify** actual source-code accuracy. It certifies only the supported structural consistency of that assertion against the pinned ELF and recorded evidence; actual type/ABI/source provenance admission stays external to the generic library.

Admission states: `RETAIN_COMPLETE`, `EMIT_TRUE_EMPTY_FORWARD`, `HOLD`. By-value references to incomplete or held types are rejected, pointer/reference targets may be true forwards but not held types, and by-value cycles are rejected. Unsupported features are explicit failures, not silently ignored: base inheritance declarations, bitfields, method qualifiers and unsupported parameter attributes are not supported in this profile. Source compilation-unit path/line/local-variable values are never filled in by inference.

### Profile limitations

Later profiles extend this initial contract; see [ELF/DWARF guide](DWARF_GENERATION.md) and current source.

The bundled v1 sample is intentionally a *partial* view of the compiler fixture: a known class is represented as a true emitted forward while the virtual layout is withheld in this example. It does **not** assert that the class definition is unavailable in the source. Evidence strings explain the admission decision.

Original input files must remain unchanged. A report with a `READY_WITH_HELDS` status is a validated catalog *containing holds*, not a write-ready complete program debug file.

## Background reading

See [evidence and validation](../../concepts/EVIDENCE.md) and [type dependencies](../../concepts/TYPE_LAYOUT.md).
