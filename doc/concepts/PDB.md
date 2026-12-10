# PDB and MSF: a database of debug records

A native Program Database (PDB) is a companion to a Windows build, not a second executable. It is not a ZIP of source files. The native format used by Workbench is based on the Multi-Stream Format (MSF). This chapter concerns native PDBs, not managed Portable PDBs.

## Container versus content

Imagine a small filesystem embedded in one file. MSF describes blocks, free-block information and a directory that tells a reader which blocks belong to each numbered stream. A stream's bytes may be distributed across the physical file. Its logical byte offsets are not raw PDB file offsets.

```text
MSF file
  superblock / free block map / stream directory
       │
       ├── stream 1: PDB information and identity
       ├── stream 2: TPI  (type records)
       ├── stream 3: DBI  (module and debug stream references)
       ├── stream 4: IPI  (item records, when present)
       └── other streams: symbols, indexes, modules, section data, ...
```

This is a logical diagram of conventional native PDB streams, not a disk-offset diagram. Other streams are discovered by their references, not by guessing fixed stream numbers.

## What each part contributes

| Part | Purpose |
| --- | --- |
| PDB information | File identity, age and named-stream information |
| TPI (Type Information) | Record graph describing types and signatures |
| IPI (Item Information) | Records for item identities and references, including function IDs |
| DBI (Debug Information) | Module records, section contributions, mapping information and references to other streams |
| Module streams | Module-associated records, including procedure and local information where present |
| Symbol record stream | Global/public-associated symbol records |
| GSI / PSI | Index structures for finding global and public symbol records |
| TPI/IPI hash data | Index/hash information used to locate or look up records |

A type record alone is not enough to name a function at a program address. A symbol or identity record must link the function and its signature in a format-correct manner. Indexes and references must agree with the streams they describe.

## Inspect the supplied PDB

Runnable from the root:

```python
from workbench.pdb import PDB

with PDB('tests/fixtures/minimal_pe_pdb/minimal.pdb') as pdb:
    info = pdb.info()
    assert info['block_size'] == 4096
    assert info['stream_count'] == 15
    assert len(pdb.tpi()['records']) == 12
    assert len(pdb.publics()) == 2
    print(info['stream_count'], len(pdb.tpi()['records']))
```

Expected output: `15 12`. These are physical stream and record counts, not counts of source types or functions. PDB `info()` reports `guid_bytes` as raw bytes in hexadecimal, not a formatted GUID string. Identity comparisons must account for the actual encoding.

## Why writers need more than a type encoder

A standalone TPI stream can contain valid records while still being unsuitable for insertion into another PDB. Its TypeIndices may collide with the destination or leave incorrect references elsewhere. A writer must satisfy the admitted stream layout, reference and index contracts. This is why the [fresh graph guide](../guides/pdb/FRESH_TYPE_GRAPH_GUIDE.md) distinguishes standalone generation from bounded namespace replacement and why the [IPI generation guide](../guides/pdb/IPI_GENERATION.md) is a separate workflow.

The Workbench source uses [MSF](../../workbench/msf.py), [PDB](../../workbench/pdb.py) and [CodeView](../../workbench/codeview.py) readers. The [type hashing guide](../guides/pdb/TYPE_HASHING.md) explains a particular indexing requirement. Do not treat arbitrary stream replacement as an admitted edit.

Further reading: [LLVM PDB overview](https://llvm.org/docs/PDB/index.html), [MSF](https://llvm.org/docs/PDB/MsfFile.html), [TPI/IPI](https://llvm.org/docs/PDB/TpiStream.html), [DBI](https://llvm.org/docs/PDB/DbiStream.html), and [Microsoft PDB implementation reference](https://github.com/microsoft/microsoft-pdb).
