"""One fresh PDB assembly path for the admitted flat model (development candidate).

Shared framing helpers serialize modern streams for both target architectures.
"""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import struct
import tempfile

from workbench import compiler_identity as compiler_cv, gsi, indexed_tpi, msf, procedures
from . import wire
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pe import PE
from workbench.util import file_sha256, sha256 as sha
from .admission import prepare_admission
from .allocate_types import allocate_types
from .allocate_items import allocate_items
from .allocate_data import allocate_data, S_PUB32
from .model import _encode
from .companion import saved_companion

MAX_STREAM_BYTES = 0x7fffffff  # DBI lengths are signed on native readers.


def reject(code):
    raise PdbError('PDB_UNIFIED_ASSEMBLY_' + code)

def check_contributions(dbi, sections, report):
    """Decode the section contribution substream against admitted locations."""
    module_bytes, contribution_bytes = struct.unpack_from('<II',dbi,24)
    raw = dbi[64+module_bytes:64+module_bytes+contribution_bytes]
    if len(raw) != contribution_bytes or (raw and (len(raw)%28 != 4 or struct.unpack_from('<I',raw)[0] != 0xf12eba2d)):
        reject('CONTRIBUTION_FRAME')
    expected = []
    ordinals = {mid:r['stream']-11 for mid,r in report['modules'].items()}
    def row(loc, length, ordinal):
        flags = struct.unpack_from('<I',sections,40*(loc['segment']-1)+36)[0]
        return (loc['segment'],0,loc['offset'],length,flags,ordinal,0,0,0)
    for r in report['functions'].values():
        expected.append(row(r,r['length'],r['module_index']))
    for r in report['data']['rows'].values():
        if r['module_id'] is not None and r['alias_of'] is None and r['extent'] is not None:
            expected.append(row(r['address'],r['extent'],ordinals[r['module_id']]))
    actual = list(struct.iter_unpack('<HHIIIHHII',raw[4:])) if raw else []
    if sorted(actual) != sorted(expected) or len(actual) != report['contribution_count']:
        reject('CONTRIBUTION_READBACK')

def check_module_records(raw, functions, parameters, module_data):
    """Read exact scope-local parameters and module-local data, no locations inferred."""
    spans = {a+4:(b+4,k) for a,b,k in procedures._raw_spans(raw[4:-4],1)}
    local_positions = set()
    if {r['module_offset'] for _,r in functions} != {at for at,(_,kind) in spans.items() if kind == 0x1110}:
        reject('PROCEDURE_COVERAGE')
    for fid,r in functions:
        start = r['module_offset']
        end,kind = spans.get(start,(0,0))
        if kind != 0x1110 or spans.get(r['scope_end']) != (r['scope_end']+4,6):
            reject('PROCEDURE_SCOPE')
        last = end
        for param in parameters.get(fid,[]):
            at = end+param['record_offset']
            stop,leaf = spans.get(at,(0,0))
            if leaf != 0x113e or struct.unpack_from('<IH',raw,at+4) != (param['type_index'],1) or raw[at+10:stop].split(b'\0',1)[0].decode('utf8') != param['name']:
                reject('PARAMETER_READBACK')
            if at != last:
                reject('PARAMETER_ORDER')
            local_positions.add(at)
            last = stop
        if last != r['scope_end']:
            reject('PROCEDURE_SCOPE')
    if local_positions != {at for at,(_,kind) in spans.items() if kind == 0x113e}:
        reject('PARAMETER_COVERAGE')
    expected = sorted((r['name'],r['type_index'],r['address']['offset'],r['address']['segment']) for r in module_data)
    actual = sorted((raw[at+14:stop].split(b'\0',1)[0].decode('utf8'),*struct.unpack_from('<IIH',raw,at+4)) for at,(stop,kind) in spans.items() if kind==0x110c)
    if actual != expected:
        reject('MODULE_DATA_READBACK')

def check_saved(path, streams, report):
    """Verify physical readback, indexed roles and procedure crosswalks.

    This is internal structural verification, not an external LLVM certificate.
    """
    with PDB(path) as pdb:
        if len(pdb.msf.streams) != len(streams):
            reject('STREAM_COUNT')
        for i, raw in enumerate(streams):
            if pdb.msf.read_stream(i) != raw:
                reject('STREAM_READBACK:'+str(i))
        identity = pdb.info()
        if any(identity[k] != report['pdb_identity'][k] for k in ('guid_bytes','age')):
            reject('IDENTITY_READBACK')
        dbi = pdb.dbi()
        if (dbi['age'], dbi['global_stream'], dbi['public_stream'], dbi['symbol_stream']) != (identity['age'],6,7 if report['publics'] else 0xffff,8):
            reject('DBI_ROLES')
        if struct.unpack_from('<H',streams[3],58)[0] != report['machine']:
            reject('DBI_MACHINE')
        for name, stream in (('tpi',2),('ipi',4)):
            index = report['roles'][name+'_hash']
            if index is None:
                if struct.unpack_from('<H',streams[stream],20)[0] != 0xffff or len(streams[stream]) != 56:
                    reject('EMPTY_TYPE_STREAM')
            else:
                if struct.unpack_from('<H',streams[stream],20)[0] != index:
                    reject('TYPE_HASH_ROLE')
                indexed_tpi.inspect(streams[stream], streams[index])
        if sha(streams[10]) != report['source']['section_headers_sha256']:
            reject('SECTION_HEADERS_PIN')
        check_contributions(streams[3],streams[10],report)
        modules = pdb.modules()
        expected = sorted(report['modules'].values(),key=lambda r:r['stream'])
        if len(modules) != len(expected):
            reject('MODULE_COUNT')
        grouped_functions = [[] for _ in modules]
        grouped_data = [[] for _ in modules]
        for fid, row in report['functions'].items():
            grouped_functions[row['module_index']].append((fid,row))
        for row in report['data']['rows'].values():
            if row['record_kind'] == 0x110c:
                grouped_data[report['modules'][row['module_id']]['stream']-11].append(row)
        for mod, row in zip(modules,expected):
            if (mod.name,mod.stream,mod.symbol_bytes) != (row['name'],row['stream'],row['symbol_bytes']):
                reject('MODULE_READBACK')
            raw = streams[mod.stream]
            if raw[:4] != bytes([4,0,0,0]) or raw[-4:] != bytes(4) or len(raw) != mod.symbol_bytes+4:
                reject('MODULE_FRAMING')
            check_module_records(raw,grouped_functions[mod.index],report['items']['parameters'],grouped_data[mod.index])
        refs = sorted((r.name,r.module_index,r.module_offset,r.reference_offset,r.section,r.offset,r.length,r.type_index,r.record_end) for r in pdb.procedure_references())
        expected_refs = sorted((r['name'],r['module_index'],r['module_offset'],r['global_offset'],r['segment'],r['offset'],r['length'],r['type_index'],r['scope_end']) for r in report['functions'].values())
        if refs != expected_refs:
            reject('PROCEDURE_READBACK')
        publics = sorted((p.name,p.segment,p.offset,p.flags,p.record_offset) for p in pdb.publics())
        expected_publics = sorted((r['name'],r['segment'],r['offset'],r['flags'],r['global_offset']) for r in report['publics'].values())
        if publics != expected_publics:
            reject('PUBLIC_READBACK')
        # Verify exact global data record offsets and fields, not just stream bytes.
        spans = {a:(b,k) for a,b,k in procedures._raw_spans(streams[8],1)}
        for row in report['data']['rows'].values():
            at = row['global_offset']; stop,kind = spans.get(at,(0,0))
            if kind != row['record_kind'] or struct.unpack_from('<IIH',streams[8],at+4) != (row['type_index'] or 0,row['address']['offset'],row['address']['segment']) or streams[8][at+14:stop].split(b'\0',1)[0].decode('utf8') != row['name']:
                reject('GLOBAL_DATA_READBACK')
        hashes = gsi.decode(streams[6],streams[8],allow_data=True)
        if hashes['entries'] != len(refs)+report['data']['typed_record_count'] or len(spans) != len(publics)+hashes['entries']:
            reject('GLOBAL_RECORD_COVERAGE')
        psi = pdb.inspect_producer_public_index(max_publics=max(1,len(publics)),
            max_symbols=max(1,len(publics)+len(refs)+len(report['data']['rows'])),
            max_source_bytes=max(1,Path(path).stat().st_size),
            max_psi_bytes=max(1,len(streams[7])),max_symbol_bytes=max(1,len(streams[8]))) if publics else {'public_symbols':0,'hash_entries':0}
        if not publics and streams[7]:
            reject('ABSENT_PSI_STREAM')
        if psi['public_symbols'] != len(publics):
            reject('PSI_READBACK')
        return {'stream_count':len(streams),'modules':len(modules),'procedures':len(refs),
                'publics':len(publics),'gsi_entries':hashes['entries'],'psi_entries':psi['hash_entries']}

@dataclass(frozen=True)
class NativeCandidate:
    streams: tuple
    _report: bytes

    @property
    def report(self):
        return json.loads(self._report)

    def write(self, model, output):
        """Validate staged bytes before atomic no-overwrite publication.

        Caller must not concurrently mutate the model; source and revision are
        checked again immediately before publication. LLVM remains separate.
        """
        target = Path(output)
        report = self.report
        def current():
            if model.revision() != report['revision'] or model.source != report['source']:
                reject('STALE_CANDIDATE')
        current()
        if target.exists() or target.is_symlink() or not target.parent.is_dir():
            reject('OUTPUT_MUST_BE_ABSENT')
        if [sha(x) for x in self.streams] != report['stream_sha256']:
            reject('STREAM_PIN')
        with tempfile.TemporaryDirectory(prefix='.unified-pdb-',dir=target.parent) as tmp:
            staged = Path(tmp)/'candidate.pdb'
            msf.rebuild(self.streams,staged)
            observed = check_saved(staged,self.streams,report)
            digest = file_sha256(staged)
            companion = saved_companion(model, report, digest)
            current()
            try:
                os.link(staged,target)
            except FileExistsError:
                reject('OUTPUT_MUST_BE_ABSENT')
            except OSError as exc:
                raise PdbError('PDB_UNIFIED_ASSEMBLY_ATOMIC_PUBLICATION_UNAVAILABLE') from exc
        return {'status':'NATIVE_CANDIDATE_SAVED_INTERNAL_READBACK','sha256':digest,
                'independent_verification':False,'seed_promotion_authorized':False,**observed,
                **({'companion':companion} if companion is not None else {})}


def assemble(model, *, compiler=None, compiler_cpu=None):
    """Build all native streams from one admitted model; no filesystem output."""
    admission = prepare_admission(model)
    admission.require_current(model)
    doc, admitted = admission.snapshot, admission.report
    source = model.source
    pe = PE(model._source)
    sections = pe.sections
    types = allocate_types(model,admission)
    modules = sorted(admitted['modules'])
    names_index = 11+len(modules)
    items = allocate_items(model,admission,types,hash_stream_index=names_index+1)
    data = allocate_data(model,admission,types)
    identities = compiler_cv.prepare_pdb_compiler(compiler,modules)
    if compiler_cpu is None:
        compiler_cpu = compiler_cv.CV_CPU_AMD64 if source['pointer_size']==8 else compiler_cv.CV_CPU_80386
    if type(compiler_cpu) is not int or compiler_cpu not in ((compiler_cv.CV_CPU_AMD64,) if source['pointer_size']==8 else (compiler_cv.CV_CPU_80386,compiler_cv.CV_CPU_PENTIUM)):
        reject('COMPILER_CPU')
    functions_by_module = {mid:[] for mid in modules}
    for row in sorted(doc.get('functions',[]),key=lambda r:r['id']):
        functions_by_module[row['module_id']].append(row)
    data_report, type_report = data.report, types.report
    data_by_module = {mid:[] for mid in modules}
    for row in data_report['rows'].values():
        if row['module_id'] is not None and row['alias_of'] is None and row['extent'] is not None:
            data_by_module[row['module_id']].append(row)
    parameter_bytes, local_data = dict(items.parameter_records), dict(data.module_records)
    signatures = type_report['signatures']
    function_rows, module_rows, module_streams, mi, contribs = {}, {}, [], [], []
    def contribution(loc, length, ordinal):
        return wire._seccontrib({**loc,'length':length,'characteristics':sections[loc['segment']-1]['characteristics']},ordinal)
    for i,mid in enumerate(modules):
        name = admitted['modules'][mid]
        blob = bytearray(struct.pack('<I',4)+wire._symbol(0x1101,struct.pack('<I',0)+wire._cname(name)))
        if mid in identities:
            blob.extend(wire._symbol(compiler_cv.S_COMPILE3,compiler_cv.compile3_payload(identities[mid],cpu_type=compiler_cpu)))
        own = []
        for row in functions_by_module[mid]:
            fid = row['id']; loc = admitted['functions'][fid]; start = len(blob)
            typ = signatures[fid]['type_index']
            raw = bytearray(wire._symbol(0x1110,struct.pack('<IIIIIIIIHB',0,0,0,row['length'],0,0,typ,loc['offset'],loc['segment'],0)+wire._cname(row['name'])))
            params = parameter_bytes.get(fid,b''); end = start+len(raw)+len(params)
            if end+8 > MAX_STREAM_BYTES:
                reject('MODULE_CAPACITY')
            struct.pack_into('<I',raw,8,end)
            blob.extend(raw+params+wire._symbol(6,b''))
            function_rows[fid] = {'name':row['name'],'module_index':i,'module_offset':start,'scope_end':end,
                                  'segment':loc['segment'],'offset':loc['offset'],'length':row['length'],'type_index':typ}
            own.append(contribution(loc,row['length'],i))
        for _,raw in local_data.get(mid,()):
            blob.extend(raw)
        for row in data_by_module[mid]:
            own.append(contribution(row['address'],row['extent'],i))
        if len(blob)+4 > MAX_STREAM_BYTES:
            reject('MODULE_CAPACITY')
        contribs.extend(own)
        mi.append(wire._module_info(name,11+i,len(blob),own[0] if own else None))
        module_rows[mid] = {'name':name,'stream':11+i,'symbol_bytes':len(blob),'contribution_count':len(own)}
        module_streams.append(bytes(blob)+bytes(4))
    globals_blob, public_rows, public_report = bytearray(), [], {}
    def public(ident,name,segment,offset,flags):
        public_rows.append((len(globals_blob),name,segment,offset))
        public_report[ident] = {'name':name,'segment':segment,'offset':offset,'flags':flags,'global_offset':len(globals_blob)}
    for row in sorted(doc.get('publics',[]),key=lambda r:r['id']):
        loc = admitted['publics'][row['id']]
        public(row['id'],row['name'],loc['segment'],loc['offset'],loc['flags'])
        globals_blob.extend(wire._symbol(0x110e,struct.pack('<IIH',loc['flags'],loc['offset'],loc['segment'])+wire._cname(row['name'],public_long_name=True)))
    for fid,row in sorted(function_rows.items()):
        row['global_offset'] = len(globals_blob)
        globals_blob.extend(wire._symbol(0x1125,struct.pack('<IIH',0,row['module_offset'],row['module_index']+1)+wire._cname(row['name'])))
    for ident,raw in data.global_records:
        row = data_report['rows'][ident]
        row['global_offset'] = len(globals_blob)
        if row['record_kind'] == S_PUB32:
            public(ident,row['name'],row['address']['segment'],row['address']['offset'],0)
        globals_blob.extend(raw)
    if type_report['record_count']:
        tpi,hashblob = wire._tpi_indexed(types.tpi_bytes,allow_abi_properties=True)
    else:
        tpi,hashblob = wire._empty_type_stream(),b''
    identity = model.pdb_identity
    dbi = wire._dbi(identity['age'],b''.join(mi),contribs,sections,len(modules),target_machine=source['machine'])
    if not public_rows:
        # LLVM rejects a present PSI with no public entries. Keep slot 7
        # reserved but mark the DBI role absent.
        header = bytearray(dbi)
        struct.pack_into('<H',header,16,0xffff)
        dbi = bytes(header)
    streams = (b'',wire._info(identity,names_index),tpi,dbi,items.ipi_bytes,b'',
               gsi.rebuild(bytes(globals_blob),allow_data=True),wire._public_psi(public_rows) if public_rows else b'',bytes(globals_blob),hashblob,
               wire._section_headers(sections,pe),*module_streams,wire._names_stream())
    if items.hash_bytes:
        streams += (items.hash_bytes,)
    if any(len(x)>MAX_STREAM_BYTES for x in streams):
        reject('STREAM_CAPACITY')
    admission.require_current(model)
    result = {'status':'NATIVE_STREAMS_ASSEMBLED_DEVELOPMENT','seed_promotion_authorized':False,
              'independent_verification':False,'source':source,'revision':admitted['revision'],'pdb_identity':identity,
              'machine':source['machine'],'roles':{'info':1,'tpi':2,'dbi':3,'ipi':4,'gsi':6,'psi':7 if public_rows else None,'symbols':8,
                  'tpi_hash':9 if hashblob else None,'sections':10,'names':names_index,'ipi_hash':names_index+1 if items.hash_bytes else None},
              'modules':module_rows,'functions':function_rows,'publics':public_report,'types':type_report,'items':items.report,
              'data':data_report,'compiler':json.loads(json.dumps(identities)),'compiler_cpu':compiler_cpu if identities else None,
              'contribution_count':len(contribs),'stream_sha256':[sha(x) for x in streams]}
    return NativeCandidate(streams,_encode(result))
