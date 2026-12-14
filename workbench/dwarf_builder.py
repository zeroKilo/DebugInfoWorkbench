"""Task-facing in-memory DWARF creation using the canonical generator."""
from pathlib import Path

from .candidate_lifecycle import TaskOutput, publish_new, admission_fields, saved_fields
from .util import file_sha256
from .metadata_primitives import resolve_input, check_input_digest
from ._dwarf_model.contract import DwarfModelError
from ._dwarf_model.model import MetadataModel
from ._dwarf_model.virtual_admission import _admit_model
from ._dwarf_model.refinement import HOLD
from ._dwarf_model.native_generation import generate_companion

def _reject_input(code):
    raise DwarfModelError('DWARF_BUILDER_' + code)

class DWARFBuilder:
    """Use ctx.elf.create; publish a detached companion only through save()."""
    def __init__(self, ctx, source, *, language='c++', capacity='standard'):
        self._ctx = ctx
        path, expected = resolve_input(ctx, source)
        self._model = MetadataModel(path, language=language, capacity=capacity)
        check_input_digest(expected, self._model.source['sha256'], _reject_input)

    def fragment(self, **collections):
        """Seal local declarations against the pinned source and resource settings."""
        return self._model.fragment(**collections)

    def add_metadata(self, metadata):
        """Atomically stage a sealed dictionary or a named/absolute JSON input."""
        if isinstance(metadata, (str, Path)):
            from ._dwarf_model.model import load_fragment
            path, expected = resolve_input(self._ctx, metadata)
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
        held_entry_keys = set(symbols.held_entries)
        held_entry_ids = [r['symbol_id'] for r in snapshot.get('entry_identities', ())
                          if (r['symbol_ref']['family'], r['symbol_ref']['id']) in held_entry_keys]
        return {**admission_fields('SEMANTIC_ADMISSION_CHECKED', plan.revision, symbols.source_sha256),
                'build_id_status': symbols.build_id_status,
                'resources': self._model._store._resource_usage(
                    self._model._header, byte_limit=self._model._limit, staging_limits=self._model._limits),
                'held_rows': {'types': list(types.held), 'functions': held_functions,
                              'entry_identities': held_entry_ids},
                'counts': {'symbols': len(symbols.symbols), 'complete_types': len(types.order),
                           'forward_types': len(types.forwards), 'held_types': len(types.held),
                           'functions': len(semantic.functions), 'held_functions': len(held_functions),
                           'objects': len(semantic.objects),
                           'scopes': len(semantic.scopes), 'entries': len(symbols.entries),
                           'held_entries': len(symbols.held_entries),
                           'virtual_tables': len(plan.virtual_tables), 'full_tables': len(plan.full_tables)},
                'held_type_ids': list(types.held), 'held_function_ids': held_functions, 'held_entry_keys': [list(k) for k in symbols.held_entries]}

    def save(self, output, *, producer=None):
        """Generate and atomically publish a new .debug task output; never overwrite."""
        destination = TaskOutput(self._ctx, output, '.debug', _reject_input)
        candidate = generate_companion(self._model, producer=producer)
        digest = candidate.sha256
        def current():
            if self._model.revision() != candidate.revision or self._model.source['sha256'] != candidate.source_sha256:
                _reject_input('STALE_CANDIDATE')
            destination.check()

        def stage(staged):
            staged.write_bytes(candidate.data)
            if file_sha256(staged) != digest:
                _reject_input('STAGED_BYTES_DRIFT')
            return {**saved_fields('NATIVE_COMPANION_SAVED', candidate.revision,
                                   candidate.source_sha256, digest, len(candidate.data)),
                    'physical_symbols': len(candidate.symbols), 'mapped_sections': len(candidate.section_map),
                    'identity_bearing_dies': len(candidate.offsets),
                    'build_id_preserved': bool(candidate.build_id_notes),
                    'build_id_status': candidate.build_id_status}

        destination.prepare_parent()
        report = publish_new(destination.target, prefix='.unified-dwarf-', filename='candidate.debug',
                             stage=stage, current=current, reject=_reject_input)
        destination.register()
        return report
