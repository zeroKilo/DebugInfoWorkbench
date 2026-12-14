"""End-to-end canonical detached ELF/DWARF generation, without profile adapters."""
from dataclasses import dataclass
from hashlib import sha256

from workbench.elf import inspect, ElfError
from workbench.elf_companion_packer import pack_elf
from workbench.errors import DwarfMetadataError
from .contract import DwarfModelError, fail
from .native_lowering import lower_dwarf

@dataclass(frozen=True)
class EmittedSymbol:
    key: tuple
    index: int
    section_index: int
    name: str
    raw_value: int
    size: int
    effective_size: int | None
    kind: int
    binding: int
    raw_other: int

@dataclass(frozen=True)
class GeneratedCompanion:
    data: bytes
    source_sha256: str
    revision: str
    symbols: tuple
    section_map: tuple
    offsets: tuple
    build_id_notes: tuple
    build_id_status: str

    @property
    def sha256(self):
        return sha256(self.data).hexdigest()

def generate_companion(model, *, producer=None):
    """Generate immutable bytes from current admitted metadata; write no files.

    All admitted symbol identities are selected, not only typed definitions.
    Raw physical sizes stay distinct from effective, evidence-backed extents.
    """
    lowered = lower_dwarf(model, producer=producer)
    plan = lowered.plan.admission.semantics.declarations.symbols
    if model.revision() != plan.revision:
        fail('GENERATION_REVISION_DRIFT')
    try:
        inv = inspect(model._source_path, expected_sha256=plan.source_sha256)
        mapping = {s['index']: i for i, s in enumerate(
            (s for s in inv.sections if s['index'] and s['flags'] & 2), 1)}
        chosen, records = [], []
        rows = plan.symbol_rows()
        for i, key in enumerate(sorted(rows, key=lambda k: (rows[k]['binding'] != 0, k)), 1):
            row = rows[key]
            kind = {'function': 2, 'object': 1}[row['kind']]
            size = row['size'] or 0
            other = row.get('raw_other', row['visibility'])
            chosen.append(dict(name=row['name'], kind=kind, size=size,
                               binding=row['binding'], raw_other=other,
                               raw_value=row['raw_value'], code_address=row['address'],
                               section_index=row['section_index']))
            records.append(EmittedSymbol(key, i, mapping[row['section_index']], row['name'],
                                         row['raw_value'], size, row['effective_size'],
                                         kind, row['binding'], other))
        data, count, mapped = pack_elf(inv, lowered.sections, selected_symbols=chosen,
                                      note_payloads=dict(plan.build_id_notes))
        if count != len(records) or mapped != len(mapping):
            fail('GENERATION_PACK_COVERAGE')
    except (ElfError, DwarfMetadataError, OSError) as exc:
        raise DwarfModelError('DWARF_MODEL_GENERATION_PACK: ' + str(exc)) from exc
    model._check_source()
    if model.revision() != plan.revision:
        fail('GENERATION_REVISION_DRIFT')
    return GeneratedCompanion(data, plan.source_sha256, plan.revision, tuple(records),
                              tuple(mapping.items()), lowered.offsets, plan.build_id_notes, plan.build_id_status)
