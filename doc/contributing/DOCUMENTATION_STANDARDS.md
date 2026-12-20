# Documentation standards and definitions

This file is the normative vocabulary and formatting guide for the repository's documentation.
It exists so that status claims, version references and qualification wording do not drift between
the README, the guides, the API reference and the metadata. Code and tests remain the authority for
behavior; `metadata/VERSION_HISTORY.json` remains the authority for the current version and status.

## 1. Two audiences — two standards

Human and AI users share the same reference. The same words must mean the same things, but the
documentation has two layers with different standards. Do not write a contract page like a tutorial
or a tutorial like a contract page.

| Layer | Files | Reader | Standard |
| --- | --- | --- | --- |
| Human (learning path) | `README.md`, `doc/getting-started/`, `doc/tutorials/`, `doc/concepts/`, `doc/guides/`, `doc/INDEX.md` | A new user who wants to use the project from the documentation and has little or no experience. | A beginner guide. No assumed reverse-engineering or file-format knowledge. Plain language first; define every term or link the [glossary](../concepts/GLOSSARY.md). A short runnable example per page. Say what the user should see. Explain *why*, not only *what*. Never show a bare internal diagnostic code without explaining it. |
| AI (contract layer) | `AGENTS.md`, `doc/ai/INTEGRATION.md`, `doc/api/`, `doc/schemas/`, `doc/release/`, qualification records | An AI assistant or maintainer implementing or verifying an operation. | A contract. Exact names, signatures, status values, hold codes, invariants, evidence rules, source references. Concise; tables are fine; no hand-holding. Always state scope and holds. |

Shared rules: one canonical glossary; human pages **link to** the contracts instead of duplicating
them; a claim in either layer must be checkable against the code or a recorded qualification.

### Audience test (review checklist)

- Can a beginner complete the task from the page alone, with no prior format knowledge?
- Is every term used without explanation defined or linked to the glossary?
- Does the page say what success looks like (output file, status, report field)?
- Does the page explain why a step or restriction exists, not just what to type?
- For contract pages: are names, status values and citations exact, with no vague promises?
- Does anything in the text contradict `metadata/VERSION_HISTORY.json` or the implementation?

## 2. Definitions — status and qualification vocabulary

These words have one meaning in every layer.

| Term | Definition |
| --- | --- |
| STABLE | A version the maintainer accepted after qualification. Its tree is frozen and immutable, `metadata/VERSION_HISTORY.json` names it as the current version, and hosted CI is green on that revision. |
| release candidate | A fully qualified candidate that is waiting for hosted CI or maintainer acceptance. Not stable. |
| development checkpoint | A verified intermediate state recorded in `VERSION_HISTORY.development_checkpoint` (for example `V18_P06D`). It may have tests and evidence but is not a release and does not change the version number. |
| accepted | Explicitly accepted and frozen by the maintainer. Acceptance is an act by a person, not a test result. |
| qualified | Passed the qualification evidence defined for a named scope (tools, version and counts are named). Qualification is scope-limited: qualifying one operation says nothing about another. |
| verified / independent verification | *Verification* is validation by the code under test. *Independent verification* uses external tools (LLVM, GNU binutils). Native acceptance requires independent verification. |
| supported / admitted / admission | Accepted by semantic admission for output within the documented scope. A reader accepting a record does not imply that a writer supports it. |
| held / hold | An explicit refusal with a recorded reason code. A hold is not a crash and not a defect: "unknown stays unknown". |
| baseline | The previous immutable accepted STABLE archive recorded in `VERSION_HISTORY.accepted_baseline`. |
| freeze | The point after which the candidate tree must not change; further changes create a new candidate. |
| pass | A planned development unit named `P01`, `P02`, … and recorded in the development plan. |
| checkpoint | A verified snapshot of a pass with its manifest and hashes (for example a `V18_P06D` checkpoint). |
| scope | The bounded set of formats, architectures, operations and input geometry a claim covers. |
| producer | The compiler/linker that generated an input (for example MSVC/LINK or Clang/LLD). |
| evidence | Observations that support a specific assertion. A *claim* is a statement that needs evidence. |
| current release | The version named by `VERSION_HISTORY.version`. Never use it for a development checkpoint. |

## 3. Status statements — one source of truth

`metadata/VERSION_HISTORY.json` is the authority for `version`, `distribution_status`,
`development_checkpoint` and `accepted_baseline`. `distribution_status` must begin with one of
`stable:`, `release candidate:` or `development:` so that tools can read it.

The current status appears in exactly these places and they must agree:

| File | Required current wording |
| --- | --- |
| `README.md` → "Project status" | `**<version> STABLE** is the current release: <one-line capability summary>. Hosted CI green: Python 3.10 + 3.13 (<YYYY-MM-DD>).` |
| `AGENTS.md` → intro paragraph | `This is the <version> stable edition, based on the immutable <previous> STABLE archive accepted on <YYYY-MM-DD>. Hosted CI green: Python 3.10 + 3.13 (<YYYY-MM-DD>).` |
| `doc/schemas/QUALIFICATION.md` → first paragraph | opens with the same stable edition sentence |
| `doc/release/PUBLIC_TEST_RESULTS.md` → header | `**<version> — stable (<YYYY-MM-DD>).** Based on immutable <previous> STABLE.` |
| `doc/CHANGELOG.md` → top heading | `## <version> — stable (<YYYY-MM-DD>; <title>)` |
| `doc/guides/pdb/EDIT_LIMITATIONS.md` → header | `current accepted baseline <version> STABLE (immutable <previous>)` |

Rules:

- Historical sections keep their frozen wording. An old release really was a release candidate;
  do not rewrite history to "stable".
- A pending state must be dated and removed on the same day it resolves. Never leave an undated
  "pending" after hosted CI has finished.
- A stable statement always names its verification: the CI date and, for native claims, the tool
  version and counts.

## 4. CI and evidence wording

- Hosted CI is written only as `Hosted CI green: Python 3.10 + 3.13 (YYYY-MM-DD)` (list the versions
  that actually ran). Before the first hosted run of a frozen revision the only allowed pending
  form is `Hosted CI pending (since YYYY-MM-DD)`; replace it with the green sentence as soon as CI
  runs. No undated "pending", "separate" or "promotion" phrasing for finished checks.
- Evidence is written as tool + version + counts, for example:
  `LLVM 19.1.7 readback on the 62-pair corpus; 1,109 sparse entries`.
- Diagnostic identifiers are written verbatim in code formatting, for example
  `TPI_SPARSE_REQUIRES_ISOLATED_STRUCTURE`.
- Distinguish *internal validation* from *independent verification*; a passing internal check is
  not native acceptance.

## 5. Version references

- `X.Y.Z` is the version. **X** is the stable release count, **Y** is the feature count and **Z** is
  the total change count (features + bugfixes). Bumps happen only for accepted changes.
- The current version lives in `metadata/VERSION_HISTORY.json` and must be identical in
  `workbench/__init__.py`, `metadata/RUNTIME_HASHES.json`, `metadata/REPOSITORY_MANIFEST.json`,
  `doc/schemas/inventory.json` and `doc/schemas/INVENTORY.md`.
- Historical versions are written with their full number and are never retagged.
- Development checkpoint IDs are `V<major>_P<pass>` (for example `V18_P06D`). They are not versions.
- Never write "current release candidate" for a stable edition.

## 6. Dates, links, formatting, generated files

- Dates are ISO 8601: `YYYY-MM-DD`. Use UTC where a time of day matters.
- Link to repository files with relative Markdown links. Source links use the generated
  `path#L<line>` form; do not hand-edit those lines.
- Never hand-edit generated artifacts: `doc/api/inventory.json`, `doc/api/INDEX.md`,
  `doc/api/A-Z.md`, `doc/schemas/inventory.json`, `doc/schemas/INVENTORY.md`,
  `doc/schemas/RETURNED_RECORDS.md`, `doc/schemas/returned_records.json`, `metadata/*.json`,
  `doc/release/PUBLIC_TEST_RESULTS.md` generator lines. Change the source and run
  `tools/build_api_inventory.py`, `tools/build_schema_inventory.py` or
  `tools/build_returned_reference.py`, then reseal as described in `doc/release/PACKAGING.md`.
- Line endings are LF (the repository `.gitattributes` pins `* text=auto eol=lf`, so checkout stays LF
  on Windows too). After regenerating files on Windows, normalize CRLF to LF before
  `tools/build_release.py refresh`.
- Keep one blank line between adjacent function definitions (repository convention).
- Markdown tables have a header row and a separator row; escape literal pipes in cells.

## 7. Release wording checklist (at a freeze)

1. Bump the version everywhere: `workbench/__init__.py`, `metadata/VERSION_HISTORY.json`
   (`version`, `change_summary`, `development_checkpoint`, `distribution_status`),
   `metadata/RUNTIME_HASHES.json`, `metadata/REPOSITORY_MANIFEST.json` (`scope` and `version`);
   regenerate `doc/schemas/inventory.json` and `INVENTORY.md`.
2. Update the six status spots in section 3, the CHANGELOG top entry and the release section in
   `QUALIFICATION.md` / `PUBLIC_TEST_RESULTS.md`.
3. Remove every stale pending or release-candidate phrase for the current version; add the green CI
   date exactly as in section 4.
4. Run the generators, normalize line endings, then
   `python tools/build_release.py refresh .` → `build . <zip>` → `verify <zip>`.
5. Run the full test suite (Linux unprivileged and Windows), including
   `python tools/check_doc_standards.py`.
6. Push. When hosted CI turns green, replace any CI-pending sentence with the green sentence and
   reseal if a tracked file changed.

## 8. Automated enforcement

- `tools/check_doc_standards.py` checks the version across the ledgers, the presence of the current
  status wording in the files above, banned stale phrases and relative Markdown links. It runs as
  `tests/test_documentation_standards.py` and therefore in CI.
- Existing generated-document checks: `build_api_inventory.py --check`,
  `build_schema_inventory.py --check`, `build_returned_reference.py --check`.
- If a rule cannot be satisfied, amend this standard with evidence first; do not bypass the checker.
