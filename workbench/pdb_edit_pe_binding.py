"""Optional direct PE/PDB identity and new-public point correspondence.

This does not establish a function extent, native ABI, or loader behavior.
Reuse the qualified direct-map reader; no producer or metadata attestation.
"""
from pathlib import Path
import struct

from .aslr import _geometry, _pe_debug, _direct_map
from ._pdb_model.source_geometry import pe_identity
from .errors import PdbError, WorkbenchError
from .pdb_edit_budget import _check_stream_budget
from .pdb import PDB
from .pe import PE
from .pe_target_profile import for_pe
from .util import file_sha256


def _require(ok, reason):
    if not ok:
        raise PdbError('PDB_EDIT_PE_BINDING_' + reason)

class _PEBinding:
    def __init__(self, path, digest, budget):
        self.path = Path(path).resolve()
        self.digest = digest
        self.budget = budget
        self.check_current()

    def check_current(self):
        _require(self.path.is_file() and self.path.stat().st_size <= self.budget.source_bytes, 'PE_SOURCE_BUDGET')
        _require(file_sha256(self.path) == self.digest, 'PE_SOURCE_DRIFT')

    def verify(self, source, digest, rows, *, candidate=False):
        self.check_current()
        _require(file_sha256(source) == digest, 'PDB_SOURCE_DRIFT')
        try:
            pe = PE(self.path)
            profile = for_pe(pe, allow_x86=True)
            _geometry(pe)
            _pe_debug(pe)
            identity = pe_identity(self.path, allow_x86=True)
            _require(identity['sha256'] == self.digest, 'PE_SOURCE_DRIFT')
            width = 8 * profile.pointer_size
            _require(0 <= pe.image_base and pe.image_base + pe.size_of_image <= 1 << width, 'ADDRESS_WIDTH')
            with PDB(source) as pdb:
                _check_stream_budget(pdb.msf, self.budget, lambda reason: _require(False, reason))
                dbi, limits, _extended = _direct_map(pe, pdb)
                info = pdb.info()
                rsds = identity['rsds']
                _require(info['guid_bytes'] == rsds['guid_bytes'] and info['age'] == dbi['age'] == rsds['age'] > 0, 'IDENTITY_MISMATCH')
                if candidate and rows:
                    wanted = {(r['name'], r['segment'], r['offset'], r['flags']) for r in rows}
                    found = [(p.name, p.segment, p.offset, p.flags) for p in pdb.publics() if (p.name, p.segment, p.offset, p.flags) in wanted]
                    _require(len(found) == len(wanted) and set(found) == wanted, 'CANDIDATE_PUBLIC_MISMATCH')
            mapped = []
            for row in rows:
                seg, off = row['segment'], row['offset']
                _require(1 <= seg <= len(pe.sections), 'SECTION_INDEX')
                s = pe.sections[seg-1]
                # Virtual extent, not the raw file alignment tail, is authoritative.
                _require(0 <= off < min(s['virtual_size'], limits[seg-1]), 'SECTION_OFFSET')
                backed = off < s['raw_size']
                if row['flags'] & 3:
                    _require(backed and s['characteristics'] & 0x20000000, 'CODE_NOT_FILE_BACKED_EXECUTABLE')
                rva = s['rva'] + off
                mapped.append(dict(name=row['name'], segment=seg, offset=off, flags=row['flags'], rva=rva,
                    preferred_va=pe.image_base+rva, file_offset=s['offset']+off if backed else None,
                    backing='file_backed' if backed else 'zero_fill'))
        except (struct.error, IndexError, OSError) as exc:
            raise PdbError('PDB_EDIT_PE_BINDING_MALFORMED_INPUT') from exc
        except WorkbenchError as exc:
            if isinstance(exc, PdbError):
                raise
            raise PdbError('PDB_EDIT_PE_BINDING_INVALID_PE') from exc
        self.check_current()
        _require(file_sha256(source) == digest, 'PDB_SOURCE_DRIFT')
        return dict(pe_sha256=self.digest, guid_bytes=info['guid_bytes'], age=info['age'],
            architecture=profile.name, section_count=len(pe.sections), association='matching_rsds_guid_and_age',
            section_mapping='exact_section_headers_and_direct_dbi_map', publics=mapped,
            new_public_coordinates_verified=True, whole_source_public_coordinates_verified=False,
            native_abi_certified=False, symbol_semantics_certified=False)
