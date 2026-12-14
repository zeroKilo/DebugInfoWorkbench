"""Task-facing in-memory PDB generation, backed by the unified implementation."""
from pathlib import Path

from .candidate_lifecycle import TaskOutput, admission_fields
from .errors import PdbError
from .util import file_sha256
from .metadata_primitives import resolve_input, check_input_digest
from ._pdb_model.model import MetadataModel, SCHEMA, stamp_fragment, load_fragment
from ._pdb_model.admission import prepare_admission, _collection_limits
from ._pdb_model.assemble import assemble
from ._pdb_model.companion import check_companion


def _reject_input(code):
    raise PdbError('PDB_BUILDER_' + code)

class PDBBuilder:
    """Use ctx.pdb.create; no physical PDB exists until save succeeds."""
    def __init__(self, ctx, source, *, detached_identity=None):
        self._ctx = ctx
        path, expected = resolve_input(ctx, source)
        if expected is not None:
            check_input_digest(expected, file_sha256(path), _reject_input)
        self._model = MetadataModel(path, detached_identity=detached_identity)
        check_input_digest(expected, self._model.source['sha256'], _reject_input)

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
            path, expected = resolve_input(self._ctx, metadata)
            metadata = load_fragment(path, expected_sha256=expected, reject_drift=_reject_input)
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
        report = prepare_admission(self._model).report
        return {**report, **admission_fields(report['status'], report['revision'], self._model.source['sha256']),
                'resources': self._model._resource_usage(admission_limits=_collection_limits())}

    def save(self, output, *, compiler=None, compiler_cpu=None):
        """Assemble, validate and publish one new task output; never overwrite."""
        destination = TaskOutput(self._ctx, output, '.pdb', _reject_input)
        candidate = assemble(self._model, compiler=compiler, compiler_cpu=compiler_cpu)
        destination.prepare_parent()
        report = candidate.write(self._model, destination.target, before_publish=destination.check)
        destination.register()
        return report

    def verify_companion(self, source, companion, *, compiler=None, compiler_cpu=None):
        """Recheck a saved companion against current metadata and exact PDB bytes."""
        path = Path(source)
        if not path.is_absolute() and path.as_posix() in self._ctx.emit.entries:
            path = self._ctx.emit.entries[path.as_posix()]
        else:
            path, expected = resolve_input(self._ctx, source)
            if expected is not None:
                check_input_digest(expected, file_sha256(path), _reject_input)
        candidate = assemble(self._model, compiler=compiler, compiler_cpu=compiler_cpu)
        return check_companion(self._model, candidate, path, companion)
