> Historical profile reference. Check the current runtime before using it.

# Read-only PE/PDB simulated load-base validation (V13.246.442)

This opt-in API is preventive address regression coverage, not a PDB writer,
PE relocation verifier, loader simulation, debugger integration or promotion gate.
The existing CLI, static readers and writer admission remain unchanged.

```python
from workbench.aslr import validate
report = validate('target.exe', 'target.pdb', load_bases=[0x180000000, 0x7ff6a8fc0000])
```

In trusted `main(ctx)` tasks, use `ctx.pe.validate_aslr_addresses(pe_name,
pdb_name, **options)` with archive member names. See
`examples/aslr_address_validation_task.py`. Use 32-bit alternate bases for PE32.
The preferred base is included first; duplicates are removed in caller order.
Bases are unsigned arithmetic inputs; the API does not assert loader alignment,
user-mode canonicality, actual relocation availability, or that a base can be used.
The full image must fit within the selected architecture's address width.

## Mapping and identity

The existing PE reader, target profiles, PE identity reader, MSF reader, DBI
module inventory and symbol framing helpers are reused. The validator requires
AMD64 PE32+ or i386 PE32, matching DBI machine and exact PE/PDB 40-byte section
headers, nonoverlapping virtual and raw section geometry, a direct flat DBI
section map, and no DBI OMAP or original-section-header remapping or PE OMAP
entries. Both direct map forms (physical entries only, or an additional native
absolute sentinel) are accepted; records cannot target the absolute sentinel.
The 24-byte, 12-slot optional debug header layout is validated identically in
inventory and strict modes: fixed machine-specific slot roles (x86 slots 0, 5, 9;
x64 slot 5), an unused final slot, distinct non-aliased referenced streams,
an absent remap and the frame-zero absolute descriptor. Zero-segment and
absolute-segment records are reported as held and stay outside ordinary address
conversion; no RVA or VA is projected for them.
Per-section map lengths must equal the virtual size or max(virtual,raw) size.
The record must fit both the declared map length and mapped section extent.

If RSDS is present, GUID and age must match, even with caller-provided pins.
A PE without RSDS can be used only with `expected_pe_sha256` and
`expected_pdb_sha256` (lowercase hexadecimal). These pins identify the supplied
files, not their original producer association. The report distinguishes
`matching_rsds_guid_and_age` from `detached_explicit_source_pins_only`.
Unrecognized CodeView identities, missing section map/header streams, unusual
segment descriptors, ambiguous geometry and OMAP are held via explicit errors.
No fallback silently equates logical segments with PE sections.

## Report contract

`workbench.aslr_address_validation.v1` includes source hashes, identity,
architecture, width, preferred base and ordered `load_bases`, counts of physical
records (not unique addresses), each record's stream and byte offset, optional
module index, family, name, original segment/offset, type index where encoded,
known procedure length, canonical RVA, corresponding ordered `vas`, backing
classification, round-trip check and issues. Public and S_[GL]DATA32 records
have no inferred extent (`null`); only their point address is validated.
S_[GL]PROC32 and their ID variants use the encoded nonzero length; no extent is
inferred for separate function fragments. Global and module streams are scanned
physically; reference records do not count as another procedure. Aliases remain
separate. `other_record_kinds` inventories unexamined symbol kinds, including
non-address records; this is not exhaustive address-bearing coverage. TLS,
legacy symbol families, thunks, separated code and other address-bearing kinds
are outside scope. Type correctness, scope validity and GSI/PSI membership are
not asserted. A `resolved` status applies only to the supported physical records.
Extended layouts may carry zero-segment (`held_zero_segment`) and
absolute-segment (`held_absolute_descriptor`) records; those are reported per
row with no projected RVA/VA, counted in `held_records`, and the overall status
becomes `resolved_with_held` when nothing else fails.

Optional `expected_rvas={(stream,record_offset): rva}` checks independently
supplied RVAs, with missing locators and unequal values explicitly invalid.
Pair-level malformed/unsupported inputs raise `WorkbenchError`/`PdbError`;
row-level invalid locations or mismatches yield `status='invalid'`, no
records yields `held_no_records`, and held exceptional coordinates yield
`resolved_with_held`. Budgets: 1,000,000 scanned symbol records,
128 MiB symbol bytes by default, configurable up to 2,000,000 and 512 MiB;
1–32 supplied bases. Files are rehashed after successful inspection; no files
are written by the validator. It does not provide synchronization against a
concurrent external writer. `loader_verified` and `promotion_authorized` are
always false.

Task-side debugger companions must derive addresses using the **current** image
base + canonical RVA, not hardcoded preferred VAs. The round-trip calculation is
arithmetic, not proof of actual Windows loader or IDA behavior. Live debugger
checks are a separate project task. No application-specific names, counts,
addresses or acceptance criteria belong in this module.

## Background reading

See [addresses and ASLR](../../concepts/ADDRESSES.md) and [PE headers](../../concepts/PE.md).
