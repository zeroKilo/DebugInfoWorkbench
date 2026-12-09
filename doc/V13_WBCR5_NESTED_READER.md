> Historical technical contract retained for reference. Check the current runtime and profile before using it. Historical evidence archives are not distributed in this snapshot.

# WBCR5 P03 — read-only LF_NESTTYPE candidate

Parent: V13.241.430 STABLE, SHA-256 `39dcdf821ff0999fd09ec3d15029625fb281c26598dc7f19a568e08af2c6baa6`. Parent 1,978 payloads and request 3 payloads independently verified. This cumulative source overlay is experimental, not a new stable Workbench distribution.

## Contract
`codeview.parse_fieldlist(payload)` retains its `(list[Member], complete)` API. A new `Member.kind == LF_NESTTYPE (0x1510)` row has its original name, exact type index, `offset=None`, `attributes=0` (no encoded access attribute), and `details={'non_instance': True, 'declaration': 'nested_type'}`. It is not an instance field. `TypeIndex.members` checks missing indexed references; the reference graph records `field_nested_type` with the native TypeIndex slot and rejects missing indexed destinations or a zero TypeIndex. Primitive alias operands retain existing graph holds. Layout audits separate `nested_declarations`; existing field-count metrics exclude nested declarations. No ABI, forward-completion, or write authorization is inferred. Writer/transaction admission callers opt out explicitly via `allow_nested=False`, preserving their earlier rejection behavior. No writer encoding change is requested or introduced. `LF_NESTTYPEEX` and field-list continuation remain outside this qualification; the existing graph continuation parser is unchanged.

## Witness
Clang/LLD 17: `clang++ --target=x86_64-pc-windows-msvc -g -gcodeview -O0 -c nested.cpp -o nested.obj`; `lld-link /dll /noentry /debug /nodefaultlib /out:nested.dll /pdb:nested.pdb nested.obj`; LLVM 19.1.7 `llvm-pdbutil dump -types nested.pdb`. Native `Outer` has base, three instance members, static member, method, two nested declarations; `Other::Before` is distinct from `Outer::Before`. Clang emits nested declarations after ordinary members even when the C++ declaration appears earlier; interleaved raw record order is exercised with synthetic bytes, not claimed as compiler-native ordering. Exact original reference PDB included. The new tests also cover malformed names, truncation, reserved words, padding, duplicate names, unresolved references and unsupported leaf preservation.

## Acceptance so far
Original request reproduction passes after the change. Focused final-source run: 179 passed, 3 skipped, 59 subtests. Earlier broad run: 975 passed, 32 skipped, 203 subtests, one failed new test due to the fixture being expanded while that run was active (test had loaded the old expected two graph edges). Updated final fixture and expectation passed the focused replay; full broad run on final exact tree still pending. The broader run is not a clean full-release qualification. Parent/candidate x86 and x64 saved-PDB witnesses and full reports byte-identical. LLVM x86 full dump passed; x64 type/public/symbol dump passed. The x64 full module dump reports a short stream identically on both parent and candidate, a pre-existing fixture limitation. No fresh PDB format change. Full historical regression and release packaging remain pending.

## Apply and continue
Extract the parent stable ZIP into a fresh directory, verify SHA and parent manifest, then overlay the `overlay/` tree from this checkpoint. Parent hashes for modified files are in the checkpoint manifest. Run `python -m pytest tests/test_wbcr5_nested_reader.py tests/test_reference_graph_fieldlists.py tests/test_reference_validator.py -q`. Release version and frozen runtime ledgers deliberately unchanged in this source checkpoint. Next: rerun broad/final historical regression on the final fixture and source, finish compiler-order qualification if another producer is available, version and seal a stable release only after acceptance. No Windows tests required for the read-only scope.

## P04 release scope
Reader API and writer admission boundaries retained. Historical R004 group logs consolidated without changing their bytes; no archive limits increased.

## Final qualification
Version 13.242.432: all 258 distinct regression modules, 3,779 passed, 50 skipped, 1,649 subtests passed, zero failures. Versioned x86/x64 saved PDBs byte-identical to the frozen parent; x64 generator label alone changes in reports. Independent native compiler dump matches the fixture exactly. No new Windows test or writer authorization. Historical R004 evidence preserved in the grouped archive. See `evidence/wbcr5_qualification.json`.
