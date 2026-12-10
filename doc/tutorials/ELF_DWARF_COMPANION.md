# Generate a separate DWARF debug companion

This example starts with an ARM32 shared library stripped of its internal names and a prepared catalog based on its reference build. It shows how metadata becomes debug information without modifying the program. It is not an automatic recovery algorithm.

## Prepare the input

Use unused input and output filenames. Run from the repository root:

```sh
python -c "from zipfile import ZipFile; z=ZipFile('companion-input.zip','w'); z.write('tests/fixtures/elf_arm32_recovered/witness.stripped.so','witness.stripped.so'); z.write('tests/fixtures/elf_arm32_recovered/reconstructed_typed.json','reconstructed.json'); z.close()"
python workbench.py companion-input.zip examples/elf_reconstructed_dwarf_task.py companion-output.zip
```

The first command puts the binary and metadata in the archive under the names the task expects. The [metadata](../../tests/fixtures/elf_arm32_recovered/reconstructed_typed.json) contains source identities and evidence-backed declarations. Its addresses and hashes apply only to this fixture; do not reuse them with another build.

The [task](../../examples/elf_reconstructed_dwarf_task.py) calls `ctx.elf.build_reconstructed_dwarf('reconstructed.json', 'witness.stripped.so')`, which returns companion bytes and a report. `ctx.emit.bytes` writes the bytes, and `ctx.emit.json` writes the structured report. The result archive contains `candidates/witness.so.debug` and `findings/reconstructed_dwarf.json`.

## Examine and verify the result

Extract the output into a fresh directory:

```sh
python -m zipfile -e companion-output.zip companion-result
```

The fixture's stripped input has one named defined symbol; the generated companion has five, including the recovered `hidden_arm`, `hidden_thumb`, `private_data` and `private_bss`. It contains three function signatures. The original source library remains unchanged.

With GNU binutils installed, run:

```sh
readelf -Ws companion-result/candidates/witness.so.debug
readelf --debug-dump=info companion-result/candidates/witness.so.debug
```

The first command shows the symbol table; the second shows DWARF debug entries, including named subprograms and parameters. Check that the actual records match the prepared metadata. A zero exit status alone is not evidence that every record is correct.

A compatible analysis tool must associate the companion with the original library separately. The example does not execute the binary, fabricate a debuglink or build ID, or establish that a specific debugger imports all records. Consult [DWARF generation](../guides/elf/DWARF_GENERATION.md) for the separate fresh-metadata workflow and its profile constraints.

## Background reading

See [DWARF](../concepts/DWARF.md), [type layout](../concepts/TYPE_LAYOUT.md) and [validation](../concepts/EVIDENCE.md) before adapting this metadata to other inputs.
