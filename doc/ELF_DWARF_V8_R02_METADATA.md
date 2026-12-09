> Historical technical contract retained for reference. Check the current runtime and profile before using it. Historical evidence archives are not distributed in this snapshot.

# V8-R02 — Fresh ARM ELF/DWARF metadata preflight (experimental)

**This is a read-only catalog validator, not a DWARF writer.** Approved stable remains v7.183.336. Current experimental label: `8.184.338-dev.r02`. The canonical runner and `API_VERSION=1` are unchanged.

## Portable usage

Input ZIP contains `fixture.stripped.so` and `elf_dwarf_metadata.json`. Call `ctx.elf.preflight_dwarf_metadata('elf_dwarf_metadata.json', 'fixture.stripped.so')` from a trusted task; see `examples/elf_r02_preflight_task.py` and `tests/fixtures/elf_arm32/elf_dwarf_metadata.json`.

```bash
python workbench.py input.zip examples/elf_r02_preflight_task.py output.zip
```

The operation returns a deterministic report with validation status, source SHA-256, canonical metadata SHA-256, retained complete/forward/held IDs, exact physical ELF symbols and all detected errors (up to 500). It does not infer ABI facts or make a `.so.debug` file.

## Versioned metadata envelope

- `schema`: `workbench.elf_dwarf.fresh_metadata.v1`
- `profile`: `elf32_arm_eabi5_dwarf4_detached`
- `source`: required SHA-256, file size, ELF class 32, little-endian, ET_DYN, EM_ARM (40), actual EABI flags, raw section-table SHA-256, raw program-table SHA-256. No guessed build-id/debuglink or load base.
- `units`: stable IDs and *grouping labels only*, not invented file paths or compiler-generated compilation units.
- `types`: unique IDs, kind, admission state and exact evidence strings. At present: primitive base types, 1/2/4/8-byte enums with checked values, native structs/classes/unions with caller-attested source-verified physical field offsets, pointers/references, fixed arrays, typedefs and true incomplete forwards.
- `functions`: typed source-bound ELF definition symbols, or explicitly declaration-only signatures. Return type, parameters, optional owner, unit, original symbol table/index/raw address/name, and evidence. Raw Thumb address and derived code address remain separate. Defined functions must have nonempty valid ranges inside executable source sections.
- `publics`: independently identified physical defined function or data symbols, preserving table, index, raw name and value. A typed function may refer to the same physical source entry as one public without creating a duplicate public identity.

For a source record with status `RETAIN_COMPLETE`, the metadata assertion **does not certify** actual game-source accuracy. It certifies only the supported structural consistency of that assertion against the pinned ELF and recorded evidence; actual type/ABI/source provenance admission stays external to the generic library.

Admission states: `RETAIN_COMPLETE`, `EMIT_TRUE_EMPTY_FORWARD`, `HOLD`. By-value references to incomplete or held types are rejected, pointer/reference targets may be true forwards but not held types, and by-value cycles are rejected. Unsupported features are explicit failures, not silently ignored: base inheritance declarations, bitfields, method qualifiers and unsupported parameter attributes are reserved for R04. Source compilation-unit path/line/local-variable values are never filled in by inference.

### Current limitations / future gates

R03 still needs to build an independently readable saved ELF32/DWARF v4 companion with **all four** categories in a single candidate (function symbols, typed function prototypes, native types, enums). R04 is reserved for ABI/complex C++ forms and bitfields. R05 external GNU/LLVM semantic readback, R06 negative matrices, R07 25k/31.5k stress and full legacy suite, R08 real IDA 7.7 SP1 and stable release acceptance remain uncompleted.

The R02 sample is intentionally a *partial* view of the compiler fixture: a known class is represented as a true emitted forward while the virtual layout is withheld for R04. It does **not** assert that the class definition is unavailable in the source. Evidence strings explain the admission decision.

Original files and previous stable ZIPs must remain unchanged. A report with a `READY_WITH_HELDS` status is a validated catalog *containing holds*, not a write-ready complete program debug file.
