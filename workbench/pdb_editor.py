"""Task-facing canonical existing-PDB edit lifecycle; no new native admission."""
import json
from pathlib import Path

from .candidate_lifecycle import TaskOutput
from .errors import PdbError
from .metadata_primitives import resolve_input, check_input_digest
from .pdb_edit_combined import _CombinedEdit, _save_combined
from .pdb_edit_metadata import _MAX_SOURCE_BYTES
from .util import file_sha256

def _reject(code):
    raise PdbError('PDB_EDITOR_' + code)

class PDBEditor:
    """Create with ctx.pdb.edit; publish only to a new task output."""
    def __init__(self, ctx, source, *, expected_source_sha256=None):
        self._ctx = ctx
        path, expected = resolve_input(ctx, source)
        if not path.is_file() or path.stat().st_size > _MAX_SOURCE_BYTES:
            _reject('SOURCE_BUDGET')
        digest = file_sha256(path)
        check_input_digest(expected, digest, _reject)
        if expected_source_sha256 is not None and digest != expected_source_sha256:
            _reject('SOURCE_DRIFT')
        self._model = _CombinedEdit(path, expected_source_sha256=digest)

    def fragment(self, *, edits=None, resize=None, additions=None, completions=None, publics=None, procedure=None):
        """Seal local declarations against the pinned source; not a validity proof."""
        return self._model.fragment(edits, resize, additions, completions, publics, procedure)

    def add_metadata(self, metadata):
        """Stage a sealed canonical dictionary or named/absolute JSON file atomically."""
        if isinstance(metadata, (str, Path)):
            path, expected = resolve_input(self._ctx, metadata)
            return self._model.add_metadata(path, expected_sha256=expected)
        return self._model.add_metadata(metadata)

    def snapshot(self):
        """Return a detached sealed canonical dictionary."""
        return json.loads(self._model.snapshot())

    def revision(self):
        """Return the canonical payload digest of the staged declarations."""
        return self._model.revision()

    def validate(self):
        """Check the requested layout and source without emitting a candidate."""
        return self._model.validate()

    def save(self, output):
        """Revalidate, independently compare and publish one new task PDB output."""
        destination = TaskOutput(self._ctx, output, '.pdb', _reject)
        destination.prepare_parent()
        report = _save_combined(self._model, destination.target, before_publish=destination.check)
        destination.register()
        return report
