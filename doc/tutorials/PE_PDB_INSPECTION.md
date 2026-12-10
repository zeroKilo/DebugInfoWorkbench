# Inspect a Windows executable and PDB

A PE executable contains program code and data. A matching PDB can describe functions and types. Here we read both files from a small compiler-generated fixture; no generation or executable changes are required.

## Run the example

From the repository root, with fresh filenames:

```sh
python -m zipfile -c pe-input.zip tests/fixtures/minimal_pe_pdb/minimal.exe tests/fixtures/minimal_pe_pdb/minimal.pdb
python workbench.py pe-input.zip examples/minimal_pe_pdb_task.py pe-output.zip
```

Open `findings/minimal_pe_pdb.json` and `results/report.md` inside `pe-output.zip`. The report has `tpi_records = 12` and `public_symbols = 2`. The complete named types include `ExampleRecord` and `ExampleState`. `entry_point_rva` is relative to the image base, not an absolute file offset.

## How the code works

Read the [actual task](../../examples/minimal_pe_pdb_task.py). The core calls are:

```python
image = ctx.pe.open('minimal.exe')
with ctx.pdb.open('minimal.pdb') as symbols:
    info = symbols.info()
    types = symbols.tpi()['records']
    publics = symbols.publics()
```

This is an excerpt from `main(ctx)`, not a standalone script. `image` is a parsed PE object. `info` is a dictionary of PDB identity and stream information; `types` is a collection of parsed type records; `publics` contains public symbol objects. The `with` block ensures the PDB reader is closed when finished. The example serializes selected primitive values instead of trying to dump arbitrary reader objects to JSON.

Look at `name` and `forward` on type records: a forward declaration has a name but is not a recovered complete layout. The list called `public_functions` in this particular fixture is derived from all public records; in general a public record need not describe a function. Do not use that label as a general procedure count.

This is an inspection example, not a full PE/PDB identity or address qualification. For direct section mapping, simulated load-base arithmetic and identity checks, see [ASLR validation](../guides/pe/ASLR_ADDRESS_VALIDATION.md).

## Background reading

See [PE](../concepts/PE.md), [PDB and MSF](../concepts/PDB.md), [CodeView](../concepts/CODEVIEW.md) and [addresses](../concepts/ADDRESSES.md) for the record and address concepts used above.
