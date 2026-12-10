> Historical profile reference. Check the current runtime before using it.

# PDB function signatures and ABI options (v17 profile)

API_VERSION=1. The source-pinned ABI v1 envelope supports option 0x01 with independently complete return UDT for empty forward instance owners and complete/forward static owners. Option 0x02 forward constructors unchanged. Opt-in `pe_pdb_workbench.fresh_metadata.v17` / `msf7_codeview_pe_x64_bounded_signature_parameters` or detached counterpart enables cv-void pointer and direct fixed-arity callable pointer parameters. Explicit `variadic: true`, `variadic_evidence: [...]` admits 1–4096 fixed parameters with trailing T_NOTYPE and zero options. Parameter names refer only to fixed arguments. `opaque_underlying_evidence: {underlying, width, references}` permits direct opaque enum parameters and free returns; forward flag, integral type, zero count and no field list retained. Member enum returns, variadic callable pointers, multi-range and unsupported ABI combinations remain held. No fabricated layouts, enumerators or storage identities.

## Compatibility notes

The v17 profile emits explicit empty field lists for complete empty enums. Since 13.245.440, corrected name hashing applies to all fresh profiles and indexed append. Evidence references validate consistency, not authenticity. The historical qualification included native Clang witnesses, detached v17 and the portable runner.

## Background reading

See [ABI and calling conventions](../../concepts/ABI.md) and [CodeView](../../concepts/CODEVIEW.md).
