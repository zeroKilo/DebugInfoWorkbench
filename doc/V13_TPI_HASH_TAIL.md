> Historical technical contract retained for reference. Check the current runtime and profile before using it. Historical evidence archives are not distributed in this snapshot.

# V13.245.440 — CodeView V1 name hash correction (STABLE)

API_VERSION=1. The previous stable archive remains immutable. Correct the three-byte tail by XORing the little-endian 16-bit word and remaining byte independently. This is the default for all newly written named complete class/structure/union/enum records, including legacy metadata profiles and PE32. The former exact_tail/exact_name_hash keywords are accepted for compatibility; neither True nor False selects a defective writer. Existing supported properties and CRC paths are unchanged. Historical in-range hash entries survive read-only inspection and append unchanged; only new or explicitly replaced entries are recomputed. No automatic producer audit/repair mode is added.

Independent LLVM 19.1.7 compiler fixture: A123456 0x2809B -> 0x7DE0. 18 differential saved x64 PDB cases: 12 identical, 6 changed only TPI hash stream 9 (7 entries), no remaining LLVM TPI/IPI disagreements. The PE32 compiler-backed witness passes external hash readback. The negative control corrupts an in-range stored bucket and requires LLVM's our hash diagnostic. Historical golden fixtures retain their old bytes; new exact expectations identify the intended hash-only changes, including report stream digest updates. The previous v17 complete-empty enum field-list correction is not expanded to other profiles in this request.

Original focused run: 827 passed, 18 skipped, 214 passing subtests, 6 failures from obsolete historical byte-exact assertions. Corrected targeted replay: 39 passed, 5 skipped. New standalone hash tests: 10 passed. Full historical regression and final stable promotion pending. Evidence: evidence/tpi_hash_tail_qualification.zip.

## Integrated transaction verifier follow-up

The first complete regression exposed 31 failures: five old golden assertions and independently implemented transaction hash validators using the obsolete tail algorithm. Corrected five runtime verifier implementations and one developer semantic oracle without changing the new writer or its admission checks. Historical frozen hash constants are retained, and new exact regenerated artifact hashes are pinned. The two additional golden witnesses differ only in stream 9 (two and three corrected entries, respectively); independent LLVM 19 reports zero disagreements. The separately source-pinned disposable forward-format guard checks an existing historical source record, not a newly authored name hash, and is intentionally unchanged. The first 276-test affected replay passed (168 passing subtests, five skips). The revised full regression remains required before STABLE promotion.

Evidence: evidence/tpi_hash_tail_integrated_followup.zip.

## Stable promotion

Revision 2 full historical regression: 3861 passed, 50 skipped, 1804 subtests passed; zero failures across 270 modules. Revision 1 had 31 failures (five historical golden expectations, 26 transaction-verifier cases). All were resolved in revision 2. No runtime or developer verifier source changes on promotion. Two historical release-label assertions updated. Independent LLVM checks on 20 regenerated fresh witnesses found no hash disagreements. Original producer bytes and prior immutable archives remain unchanged. The reported project-specific 569 discrepancies were supplied evidence, not replayed on the target here.

Evidence: evidence/tpi_hash_tail_final_regression.zip.
