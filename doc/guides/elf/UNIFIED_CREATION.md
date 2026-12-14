# Unified DWARF creation

The supported native output is a detached ELF32 ARM EABI5 little-endian ET_DYN companion, with DWARF4 where declarations exist. The original source is never rewritten. The canonical builder does not select historical metadata profiles. The historical builders have been removed from the runtime.

## Lifecycle

```python
def main(ctx):
    dwarf = ctx.elf.create('witness.stripped.so', language='c11')
    dwarf.add_metadata('canonical_dwarf.json')
    ctx.emit.json('findings/admission.json', dwarf.validate())
    ctx.emit.json('findings/metadata.json', dwarf.snapshot())
    ctx.emit.json('findings/saved.json', dwarf.save('candidate/witness.so.debug'))
```

Run the bundled example from the repository root:

```sh
python -c "from zipfile import ZipFile; z=ZipFile('dwarf-input.zip','w'); z.write('tests/fixtures/elf_arm32_recovered/witness.stripped.so','witness.stripped.so'); z.write('tests/fixtures/elf_arm32_recovered/canonical_dwarf.json','canonical_dwarf.json'); z.close()"
python workbench.py dwarf-input.zip examples/unified_dwarf_task.py dwarf-output.zip
```

Use the source's actual language (`c11` or `c++`, default C++). Capacity is a resource setting, not a feature gate: `standard` permits 32,768 recovered symbols and 32 MiB of canonical metadata; `large` permits 262,144 and 256 MiB respectively. Other per-collection budgets still apply. The snapshot pins both settings; resume with the same source and settings. The policy contains only `language` and `capacity`. Old development envelopes are rejected.

## Author and refine declarations

`fragment(**collections)` seals locally authored rows against the pinned source. A sealed document has schema `workbench.dwarf.metadata.v1`, `source`, `policy`, named row collections, and `manifest.payload_sha256`. `add_metadata` stages a sealed dictionary or a JSON file (archive member or absolute path); exact replay is idempotent and conflicting rows reject atomically. References use `{'family': 'types', 'id': 'int'}` rather than ambiguous string IDs. Do not copy layouts or reseal metadata from an unrelated binary. The included canonical fixture is a complete example for an independently compiled C witness, not a general target metadata recipe. See the [canonical field reference](../../schemas/DWARF_METADATA.md) and [offline migration guide](../../schemas/DWARF_MIGRATION.md).

For monotonic refinement, use `snapshot()['manifest']['payload_sha256']` as the expected revision and `row_digest(family, ident)` as the row pin. Pass `refine(expected_revision=revision, changes=[{'family': 'types', 'id': ident, 'expected_sha256': row_hash, 'row': replacement}])`. Replacements are full rows and preserve existing facts and evidence, with supported state transitions only. Arbitrary replacement/deletion is not admitted.

## Validation and saving

`validate()` performs supported physical and semantic admission without native encoding or output. Inspect its held type/function/entry IDs: unreferenced held rows stay in metadata and are not emitted. A passing report is not independent native verification or seed acceptance. `save()` re-admits the current revision, generates bytes, checks the staged file hash and publishes atomically without overwriting a prior output. It requires a relative `.debug` output name and a filesystem supporting same-directory hard links. Failed publication can leave empty directories but does not register a candidate; it never replaces an intervening file. In research mode, validation and metadata staging are available, native saving is disabled. Tasks and builders are single-threaded; these guards are not a sandbox or a concurrent filesystem security boundary.

Extract the companion from the output archive and run `llvm-dwarfdump --verify candidate/witness.so.debug` and `readelf -W -h -S -s -n --debug-dump=info candidate/witness.so.debug`. Compare physical symbols and actual DIE references with source evidence. Symbol-only outputs intentionally have no artificial compilation unit. GNU Build-ID is preserved only when explicitly verified in metadata. No automatic debuglink or source modification is performed. Native correctness is distinct from consumer import behavior and target-specific acceptance.

See the [API reference](../../api/ELF-DWARF.md) for precise signatures, error conditions and examples.
