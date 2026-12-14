"""Native scoped data records over the same TPI crosswalk; no stream publication."""
from dataclasses import dataclass
import json
import struct

from .wire import _symbol
from workbench.errors import PdbError
from .admission import Admission
from .allocate_types import TpiAllocation, checked_crosswalk
from .model import _encode

S_PUB32, S_LDATA32, S_GDATA32 = 0x110e, 0x110c, 0x110d


def reject(reason, path):
    raise PdbError(f'PDB_DATA_ALLOCATION_{reason}: {path}')

@dataclass(frozen=True)
class DataAllocation:
    global_records: tuple
    module_records: tuple
    _report: bytes

    @property
    def report(self):
        return json.loads(self._report)


def allocate_data(model, admission, types):
    """Typed records use qualified linkage; neutral names remain S_PUB32 only.

    Return relative record bytes, not global offsets or inferred module ownership.
    """
    if not isinstance(admission, Admission) or not isinstance(types,TpiAllocation):
        reject('INPUTS_REQUIRED','model')
    admission.require_current(model)
    doc, report = admission.snapshot, admission.report
    tr = checked_crosswalk(types, report, doc['source_sha256'], reject)
    data = report['data']
    records, locals_by_module, crosswalk = [], {}, {}
    for ident, row in sorted(data['rows'].items()):
        idx = tr['data_type_indices'].get(ident)
        loc = row['address']
        kind = S_PUB32 if idx is None else S_GDATA32 if row['linkage'] == 'external' else S_LDATA32
        raw = _symbol(kind,struct.pack('<IIH',idx or 0,loc['offset'],loc['segment'])+row['name'].encode('utf8')+b'\0')
        records.append((ident,raw))
        if kind == S_LDATA32:
            locals_by_module.setdefault(row['module_id'], []).append((ident,raw))
        crosswalk[ident] = {**row,'record_kind':kind,'type_index':idx,
                            'native_typed_hold':report['typed_addresses'].get(ident,{}).get('native_typed_hold')}
    admission.require_current(model)
    result = {'status':'DATA_ALLOCATION_RESEARCH_ONLY','authorizes_native_output':False,
              'source_sha256':doc['source_sha256'],'revision':report['revision'],'tpi_sha256':tr['tpi_sha256'],
              'rows':crosswalk,'statics':tr['static_declarations'],'typed_address_companions':report['typed_addresses'],
              'global_record_count':len(records),'module_record_count':sum(map(len,locals_by_module.values())),
              'typed_record_count':len(tr['data_type_indices']),'native_neutral_companion_count':0}
    return DataAllocation(tuple(records),tuple((k,tuple(v)) for k,v in sorted(locals_by_module.items())),_encode(result))
