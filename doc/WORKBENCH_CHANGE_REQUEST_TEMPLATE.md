> Historical technical contract retained for reference. Check the current runtime and profile before using it. Historical evidence archives are not distributed in this snapshot.

# PE/PDB Workbench change request — [short neutral title]

**Format:** WBCR-1  
**Request type:** Bug | Feature | Performance | Documentation | Compatibility  
**Priority:** P0 blocker | P1 important | P2 nice-to-have  
**Workbench version tested:** [e.g. `1.29.41`, actual ZIP SHA-256 if known]  
**Test environment:** [Python version, OS, additional constraints or `N/A`]  
**Status of evidence:** Observed and reproduced | Observed once | Inferred / proposed

## 1. Problem / motivation

[What generic PE executable/PDB/CodeView/research operation is missing, incorrect, or unnecessarily slow? Explain the reusable need, not just the research-project symptom.]

## 2. Current behavior and reproduction

```text
[Minimum real CLI command or Python API snippet, source path names may be anonymized]
[Observed result or exact error; include file/record-offset facts when useful]
```

**Reproduction inputs:** [small fixture path, hashes, or how to synthesize a sample; `Not available` if missing]  
**Known scope:** [which formats or record kinds were actually tested; what remains unknown]

## 3. Expected generic behavior / proposed API

[Describe the intended generic contract and its return values/error states. Optional suggested API calls can be listed, but the maintainer may choose a better composable interface.]

## 4. Evidence and uncertainty

**Verified:** [facts that were independently checked]  
**Inferred / provisional:** [hypotheses or heuristic matches]  
**Unresolved / held:** [limitations, cross-source discrepancies, unknown layouts or ABI cases]

## 5. Acceptance criteria

- [ ] Expose the reusable operation to a trusted `main(ctx)` task via Python API or `ctx` service, without introducing new CLI subcommands or switches.
- [ ] Existing public APIs and the three-argument CLI remain compatible, or a documented migration is supplied.
- [ ] Add synthetic positive and negative regression tests for the generic behavior.
- [ ] Original executable/PDB sources and certified records remain unchanged; no automatic certification/promotion.
- [ ] [Add feature-specific correct outputs, error conditions and identity checks here.]
- [ ] [If applicable: repeatable real-data test and before/after performance measurements.]

## 6. Core-versus-project boundary

**Reusable workbench core:** [exact generic PE/PDB capability requested]  
**External task script / fixture only:** [project-specific tables, code, addresses, counts, evidence policies, admission ledgers]  
**Explicitly out of scope:** [e.g. no automatic signature certification, no app-specific types]

## 7. References and deliverables (optional)

[Links to existing docs, test logs, samples, prior PR notes, or source hashes; avoid project-specific assumptions in workbench code.]  
**Requested deliverable:** Verified portable `PDB_Workbench_v1.X.Y.zip`, updated documentation, tests and version ledger.
