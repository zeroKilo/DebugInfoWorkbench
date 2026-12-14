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

Extract the companion from the output archive and run `llvm-dwarfdump --verify candidate/witness.so.debug` and `readelf -W -h -S -s -n --debug-dump=info candidate/witness.so.debug`. Compare physical symbols and actual DIE references with source evidence. Symbol-only outputs intentionally have no artificial compilation unit. A uniquely verified source `.note.gnu.build-id` is now copied automatically. An optional `gnu_build_id` metadata option is an exact assertion and must match. `validate()` and `save()` report `build_id_status`: `SOURCE_VERIFIED`, `NO_NAMED_BUILD_ID`, or `HELD: ...` with the reason an unsupported or malformed note was not copied. No ID is synthesized. No automatic debuglink or source modification is performed. Native correctness is distinct from consumer import behavior and target-specific acceptance.

For a common hash-bound independent readback report, use the [native verification utility](../NATIVE_VERIFICATION.md).

See the [API reference](../../api/ELF-DWARF.md) for precise signatures, error conditions and examples.

### Common builder reports

Both builders return `status`, `revision`, `source_sha256`, `independent_verification` and `authorizes_native_output` from `validate()`. Successful `save()` reports share `status`, `revision`, `source_sha256`, `sha256`, `size`, `independent_verification` and `seed_promotion_authorized`. The status values and native-specific diagnostics remain format-specific. The publication implementation rechecks mode, output registry, destination containment and source/revision immediately before linking the staged file. Failed saves do not register an output; rollback of a published file after a staging-cleanup failure checks its inode identity. These checks are single-threaded task guards, not guarantees against concurrent filesystem mutation. See [returned records](../../schemas/RETURNED_RECORDS.md).

### Resource accounting and held rows

`validate()` includes a `resources` mapping: `canonical_bytes` (exact UTF-8 bytes of the sealed canonical snapshot, including the manifest), `rows` (top-level declaration rows), and `collections` (per-family `used`, `staging_limit`, and `admission_limit`). Global byte and row counters use `used` and `limit`. A null limit means no separate configured limit in that category, not unlimited native capacity. Nested rows, evidence, native record sizes, ABI restrictions and reader limits remain separate. Counts include held rows and overlays; they are not counts of emitted native records. `held_rows` lists canonical identities by family, not a global allocation hold. The PDB IPI hold collection describes only the omitted item identity, not an omitted typed procedure; DWARF entry holds refer to the entry overlay identity, with physical symbol keys separately reported. Existing backend-specific diagnostics are retained. The report is available after semantic validation, not a pre-admission resource query.
