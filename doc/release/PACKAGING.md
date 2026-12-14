# Repository release maintenance

The release files live under `metadata/`; qualification and provenance documents live here. The runtime has no release-packaging dependency. The V15 original root manifest location can be verified for source-delta comparison, but the retired `RELEASE_MANIFEST.json` schema is not supported.

Use a clean reviewed export (no `.git`, private research files, or virtual environments), not a live working directory. Update the version ledger, runtime source hashes, and the repository manifest's version, scope and development-base declaration before sealing. Review the exact inventory before publication. Only Python/pytest cache directories are ignored by the tree reader.

From the maintenance checkout:

```sh
python tools/build_release.py refresh /path/to/clean-source
python tools/build_release.py build /path/to/clean-source /path/to/new-release.zip
python tools/build_release.py verify /path/to/new-release.zip
```

`refresh` explicitly rehashes the reviewed tree and rewrites the repository manifest; `build` refuses stale, missing or additional files, and writes to a new external path via atomic hard-link publication. Repeat builds with the same Python/zlib implementation should produce identical bytes. Do not refresh an immutable accepted release. Content hashes establish consistency, not authenticity; compare the archive SHA-256 with a separately trusted pin. Native LLVM/GNU validation and maintainer acceptance remain separate. The hosted test matrix builds and verifies a ZIP from `git archive HEAD` after its Python tests; this checks the committed manifest rather than resealing it in CI.
