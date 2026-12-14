"""Task-facing in-memory PDB generation, backed by the unified implementation."""
from pathlib import Path

from .archive import safe_name
from .errors import PdbError
from .util import file_sha256
from ._pdb_model.model import MetadataModel, SCHEMA, stamp_fragment
from ._pdb_model.admission import prepare_admission
from ._pdb_model.assemble import assemble
from ._pdb_model.companion import check_companion


class PDBBuilder:
    """Use ctx.pdb.create; no physical PDB exists until save succeeds."""
    def __init__(self, ctx, source, *, detached_identity=None):
        self._ctx = ctx
        self._model = MetadataModel(self._input(source), detached_identity=detached_identity)

    def _input(self, name):
        path = Path(name)
        if path.is_absolute():
            return path
        key = path.as_posix() if isinstance(name, Path) else name
        extracted = self._ctx.input(key)
        if file_sha256(extracted) != self._ctx._archive.hashes[key]:
            raise PdbError('PDB_BUILDER_ARCHIVE_INPUT_DRIFT')
        return extracted

    def fragment(self, **collections):
        """Seal local collection declarations against this model's source identity."""
        from ._pdb_model.model import KEYS
        if not set(collections) <= set(KEYS):
            raise PdbError('PDB_MODEL_FRAGMENT_KEYS')
        return stamp_fragment(dict(schema=SCHEMA, source_sha256=self._model.source['sha256'],
                                   pdb_identity=self._model.pdb_identity, **collections))

    def add_metadata(self, metadata):
        """Stage a sealed dictionary or a named/absolute JSON input atomically."""
        if isinstance(metadata, (str, Path)):
            metadata = self._input(metadata)
        return self._model.add_metadata(metadata)

    def snapshot(self):
        """Return a detached, sealed current metadata document."""
        return self._model.snapshot()

    def row_digest(self, family, ident):
        """Return the content hash of a staged declaration for refinement."""
        return self._model.row_digest(family, ident)

    def refine(self, *, expected_revision, changes):
        """Refine forward/held declarations atomically using exact revision pins."""
        return self._model.refine(expected_revision=expected_revision, changes=changes)

    def export_refinement_audit(self):
        """Export sealed refinement provenance separately from the snapshot."""
        return self._model.export_refinement_audit()

    def validate(self):
        """Check semantic admission without allocating native records or writing files."""
        return prepare_admission(self._model).report

    def save(self, output, *, compiler=None, compiler_cpu=None):
        """Assemble, validate and publish one new task output; never overwrite."""
        name = safe_name(output)
        if not name.lower().endswith('.pdb'):
            raise PdbError('PDB_BUILDER_OUTPUT_EXTENSION')
        if self._ctx.mode == 'research':
            raise PdbError('PDB_BUILDER_RESEARCH_MODE')
        emitter = self._ctx.emit
        if name.casefold() in {key.casefold() for key in emitter.entries}:
            raise PdbError('PDB_BUILDER_OUTPUT_ALREADY_DECLARED')
        target = emitter.root.joinpath(*name.split('/'))
        if not target.resolve().is_relative_to(emitter.root.resolve()):
            raise PdbError('PDB_BUILDER_OUTPUT_OUTSIDE_ROOT')
        # Do not register an output or create directories until admission/assembly passes.
        candidate = assemble(self._model, compiler=compiler, compiler_cpu=compiler_cpu)
        target.parent.mkdir(parents=True, exist_ok=True)
        report = candidate.write(self._model, target)
        emitter.entries[name] = target
        return report

    def verify_companion(self, source, companion, *, compiler=None, compiler_cpu=None):
        """Recheck a saved companion against current metadata and exact PDB bytes."""
        path = Path(source)
        if not path.is_absolute() and path.as_posix() in self._ctx.emit.entries:
            path = self._ctx.emit.entries[path.as_posix()]
        else:
            path = self._input(source)
        candidate = assemble(self._model, compiler=compiler, compiler_cpu=compiler_cpu)
        return check_companion(self._model, candidate, path, companion)
