"""Private immutable execution budgets, separate from sealed edit identity.

Execution ceilings are not native capacity certifications. Producer geometry
and representation gates are unchanged.
"""
from dataclasses import dataclass, fields
from .errors import PdbError


@dataclass(frozen=True)
class _EditBudget:
    metadata_bytes: int = 2 << 20
    fixed_rows: int = 256
    source_bytes: int = 256 << 20
    tpi_records: int = 100000
    public_source_bytes: int = 1 << 20
    public_candidate_bytes: int = 2 << 20
    public_rows: int = 16
    existing_publics: int = 32
    existing_symbols: int = 64
    census_publics: int = 64
    census_symbols: int = 128
    source_index_bytes: int = 1 << 20
    candidate_index_bytes: int = 1 << 20
    candidate_publics: int = 128
    candidate_symbols: int = 144
    logical_bytes: int = 512 << 20
    stream_count: int = 4096
    resize_owners: int = 256
    resize_members: int = 4096
    addition_rows: int = 64
    completion_rows: int = 64
    type_members: int = 32
    enum_values: int = 32
    procedure_rows: int = 64
    procedure_parameters: int = 16
    procedure_evidence: int = 8
    data_symbol_rows: int = 16
    dependency_edges: int = 1000000
    candidate_tpi_records: int = 100000
    candidate_bytes: int = 1 << 30

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if type(value) is not int or not 1 <= value <= _CEILINGS[field.name]:
                raise PdbError('PDB_EDIT_BUDGET_INVALID:' + field.name)
        if (self.existing_publics > self.census_publics or
                self.existing_symbols > self.census_symbols or
                self.existing_publics > self.existing_symbols or
                self.census_publics > self.census_symbols or
                self.candidate_publics > self.candidate_symbols):
            raise PdbError('PDB_EDIT_BUDGET_INCONSISTENT_COUNTS')


# Implementation ceilings, not CodeView format limits. Native leaf encoding,
# producer admission and archive transport retain separate boundaries.
_CEILINGS = dict(metadata_bytes=64<<20, fixed_rows=100000,
    source_bytes=1<<30, tpi_records=1000000, public_source_bytes=1<<30,
    public_candidate_bytes=1<<30, public_rows=1024, existing_publics=1000000,
    existing_symbols=1000000, census_publics=1000000, census_symbols=1000000,
    source_index_bytes=128<<20, candidate_index_bytes=128<<20,
    candidate_publics=1001024, candidate_symbols=1001024,
    logical_bytes=2<<30, stream_count=65535, resize_owners=4096,
    resize_members=8192, addition_rows=4096, completion_rows=4096,
    # Minimum member has an eight-byte prefix, inline offset, one byte of name and NUL.
    type_members=(65536-4)//12, enum_values=4096, procedure_rows=1024, procedure_parameters=4096,
    procedure_evidence=256, data_symbol_rows=1024, dependency_edges=8000000,
    candidate_tpi_records=1000000, candidate_bytes=1<<30)
_DEFAULT_BUDGET = _EditBudget()


def _budget(options=None):
    if options is None:
        return _DEFAULT_BUDGET
    if type(options) is _EditBudget:
        return options
    if type(options) is not dict or set(options) - set(_CEILINGS):
        raise PdbError('PDB_EDIT_BUDGET_UNKNOWN_OPTION')
    return _EditBudget(**options)

def _check_stream_budget(msf, budget, reject, replacements=None):
    """Check physical stream sizes without materializing logical payloads."""
    if len(msf.streams) > budget.stream_count:
        reject('STREAM_COUNT')
    replacements = {} if replacements is None else replacements
    total = sum(len(replacements[i]) if i in replacements else (msf.stream_size(i) or 0)
                for i in range(len(msf.streams)))
    if total > budget.logical_bytes:
        reject('STREAM_BUDGET')
