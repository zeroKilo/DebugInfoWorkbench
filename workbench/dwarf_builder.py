"""Task-facing in-memory DWARF creation using the canonical generator."""
import os
from pathlib import Path
import tempfile

from .archive import safe_name
from .util import file_sha256
from ._dwarf_model.contract import DwarfModelError
from ._dwarf_model.model import MetadataModel
from ._dwarf_model.virtual_admission import _admit_model
from ._dwarf_model.refinement import HOLD
from ._dwarf_model.native_generation import generate_companion

class DWARFBuilder:
    """Use ctx.elf.create; publish a detached companion only through save()."""
    def __init__(self, ctx, source, *, language='c++', capacity='standard'):
        self._ctx = ctx
        path, expected = self._input(source)
        self._model = MetadataModel(path, language=language, capacity=capacity)
        if expected is not None and self._model.source['sha256'] != expected:
            raise DwarfModelError('DWARF_BUILDER_ARCHIVE_INPUT_DRIFT')

    def _input(self, name):
        path = Path(name)
        if path.is_absolute():
            return path, None
        key = path.as_posix() if isinstance(name, Path) else name
        return self._ctx.input(key), self._ctx._archive.hashes[key]

    def fragment(self, **collections):
        """Seal local declarations against the pinned source and resource settings."""
        return self._model.fragment(**collections)

    def add_metadata(self, metadata):
        """Atomically stage a sealed dictionary or a named/absolute JSON input."""
        if isinstance(metadata, (str, Path)):
            from ._dwarf_model.model import load_fragment
            path, expected = self._input(metadata)
            # Pin the exact bytes parsed, not merely an earlier extraction hash.
            metadata = load_fragment(path, self._model._limit, expected_sha256=expected)
        return self._model.add_metadata(metadata)

    def snapshot(self):
        """Return a detached sealed metadata document, including held declarations."""
        return self._model.snapshot()

    def row_digest(self, family, ident):
        """Return the content hash of a staged declaration for refinement."""
        return self._model.row_digest(family, ident)

    def refine(self, *, expected_revision, changes):
        """Refine held/forward declarations atomically; return replacement count."""
        return self._model.refine(changes, expected_revision=expected_revision)

    def validate(self):
        """Check semantic admission without native allocation, encoding or output."""
        snapshot = self._model.snapshot()
        plan = _admit_model(self._model, snapshot)
        held_functions = [r['id'] for r in snapshot.get('functions', ()) if r['state'] == HOLD]
        semantic = plan.semantics
        types = semantic.declarations.types
        symbols = semantic.declarations.symbols
        return {'status': 'SEMANTIC_ADMISSION_CHECKED', 'revision': plan.revision,
                'source_sha256': symbols.source_sha256,
                'counts': {'symbols': len(symbols.symbols), 'complete_types': len(types.order),
                           'forward_types': len(types.forwards), 'held_types': len(types.held),
                           'functions': len(semantic.functions), 'held_functions': len(held_functions),
                           'objects': len(semantic.objects),
                           'scopes': len(semantic.scopes), 'entries': len(symbols.entries),
                           'held_entries': len(symbols.held_entries),
                           'virtual_tables': len(plan.virtual_tables), 'full_tables': len(plan.full_tables)},
                'held_type_ids': list(types.held), 'held_function_ids': held_functions, 'held_entry_keys': [list(k) for k in symbols.held_entries],
                'independent_verification': False, 'authorizes_native_output': False}

    def save(self, output, *, producer=None):
        """Generate and atomically publish a new .debug task output; never overwrite."""
        name = safe_name(output)
        if not name.lower().endswith('.debug'):
            raise DwarfModelError('DWARF_BUILDER_OUTPUT_EXTENSION')
        if self._ctx.mode == 'research':
            raise DwarfModelError('DWARF_BUILDER_RESEARCH_MODE')
        emitter = self._ctx.emit
        target = emitter.root.joinpath(*name.split('/'))

        def absent():
            if name.casefold() in {key.casefold() for key in emitter.entries}:
                raise DwarfModelError('DWARF_BUILDER_OUTPUT_ALREADY_DECLARED')
            if not target.resolve().is_relative_to(emitter.root.resolve()):
                raise DwarfModelError('DWARF_BUILDER_OUTPUT_OUTSIDE_ROOT')
            if target.exists() or target.is_symlink():
                raise DwarfModelError('DWARF_BUILDER_OUTPUT_MUST_BE_ABSENT')

        absent()
        candidate = generate_companion(self._model, producer=producer)
        digest = candidate.sha256
        report = {'status': 'NATIVE_COMPANION_SAVED', 'sha256': digest,
                  'size': len(candidate.data), 'revision': candidate.revision,
                  'source_sha256': candidate.source_sha256,
                  'physical_symbols': len(candidate.symbols), 'mapped_sections': len(candidate.section_map),
                  'identity_bearing_dies': len(candidate.offsets),
                  'build_id_preserved': bool(candidate.build_id_notes),
                  'independent_verification': False, 'seed_promotion_authorized': False}
        absent()
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.unified-dwarf-', dir=target.parent) as tmp:
            staged = Path(tmp) / 'candidate.debug'
            staged.write_bytes(candidate.data)
            if file_sha256(staged) != digest:
                raise DwarfModelError('DWARF_BUILDER_STAGED_BYTES_DRIFT')
            if self._model.revision() != candidate.revision or self._model.source['sha256'] != candidate.source_sha256:
                raise DwarfModelError('DWARF_BUILDER_STALE_CANDIDATE')
            absent()
            try:
                os.link(staged, target)
            except FileExistsError as exc:
                raise DwarfModelError('DWARF_BUILDER_OUTPUT_MUST_BE_ABSENT') from exc
            except OSError as exc:
                raise DwarfModelError('DWARF_BUILDER_ATOMIC_PUBLICATION_UNAVAILABLE') from exc
        emitter.entries[name] = target
        return report
