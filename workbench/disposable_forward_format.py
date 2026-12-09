"""Source-pinned, one-record, size-preserving disposable forward *format* projection.

This is intentionally NOT original-producer writer admission.  An explicit
caller-supplied exact candidate digest and changed-byte allowlist are required;
no arbitrary PDB, noncanonical IPI, or original-game type is auto-admitted.
The operation retains every unrelated physical byte and every stream map.
"""
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import zlib

from .errors import PdbError
from .msf import MSF
from .util import file_sha256

SCHEMA = 'pe_pdb_workbench.disposable_same_size_forward.v1'
HEX = set('0123456789abcdef')


def _reject(reason):
    raise PdbError('FORMAT_ONLY_' + reason)


def _sha(value):
    return hashlib.sha256(value).hexdigest()


def _pinned_hash(v, label):
    if not isinstance(v, str) or len(v) != 64 or set(v) - HEX:
        _reject(label + '_SHA_INVALID')
    return v


def plan_sha256(plan):
    if type(plan) is not dict:
        _reject('PLAN_NOT_OBJECT')
    try:
        data = json.dumps(plan, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                          allow_nan=False).encode('utf8')
    except (TypeError, ValueError, UnicodeError):
        _reject('PLAN_NOT_CANONICAL_JSON')
    return _sha(data)


def _positive(n, label, maximum):
    if type(n) is not int or not 0 < n <= maximum:
        _reject(label + '_INVALID')
    return n


def _exact_plan(plan, expected_plan_sha256):
    _pinned_hash(expected_plan_sha256, 'PLAN')
    if plan_sha256(plan) != expected_plan_sha256:
        _reject('PLAN_SHA_MISMATCH')
    keys = {'schema', 'source_sha256', 'source_size', 'target_type_index',
            'target_name', 'target_record_sha256', 'candidate_sha256',
            'ipi_sha256', 'stream_count', 'ipi_stream', 'ipi_declared_hash_stream',
            'tpi_hash_stream', 'expected_physical_diff_offsets'}
    if set(plan) != keys or plan['schema'] != SCHEMA:
        _reject('PLAN_SCHEMA_OR_KEYS')
    for k in ('source_sha256', 'target_record_sha256', 'candidate_sha256', 'ipi_sha256'):
        _pinned_hash(plan[k], k.upper())
    _positive(plan['source_size'], 'SOURCE_SIZE', 256*1024*1024)
    _positive(plan['target_type_index'], 'TYPE_INDEX', 0xFFFFFFFF)
    _positive(plan['stream_count'], 'STREAM_COUNT', 4096)
    if plan['stream_count'] < 10:
        _reject('NOT_INDEXED_PRODUCER')
    for k in ('ipi_stream', 'ipi_declared_hash_stream', 'tpi_hash_stream'):
        if type(plan[k]) is not int or plan[k] < 0 or plan[k] > 65535:
            _reject('STREAM_INDEX_INVALID')
    if (plan['ipi_stream'] >= plan['stream_count'] or
            plan['tpi_hash_stream'] >= plan['stream_count'] or
            plan['ipi_declared_hash_stream'] < plan['stream_count'] or
            plan['ipi_stream'] in (2,plan['tpi_hash_stream']) or
            plan['tpi_hash_stream'] == 2):
        _reject('NONCANONICAL_IPI_PROFILE_REQUIRED')
    if (type(plan['target_name']) is not str or not plan['target_name'] or
            len(plan['target_name']) > 255 or '\x00' in plan['target_name']):
        _reject('TARGET_NAME_INVALID')
    offsets = plan['expected_physical_diff_offsets']
    if (type(offsets) is not list or len(offsets) < 1 or len(offsets) > 16 or
            any(type(x) is not int or x < 0 or x >= plan['source_size'] for x in offsets) or
            offsets != sorted(set(offsets))):
        _reject('PHYSICAL_ALLOWLIST_INVALID')
    return plan_sha256(plan)


def _hash_name(raw):
    acc = 0
    n = len(raw) & ~3
    for p in range(0, n, 4):
        acc ^= int.from_bytes(raw[p:p+4], 'little')
    acc ^= int.from_bytes(raw[n:], 'little')
    acc |= 0x20202020
    acc ^= acc >> 11
    return (acc ^ (acc >> 16)) & 0xffffffff


def _decode_rows(tpi):
    if len(tpi) < 56:
        _reject('TPI_HEADER_SHORT')
    version, hsize, start, end, total = struct.unpack_from('<5I', tpi)
    if (version != 20040203 or hsize != 56 or start < 0x1000 or
            end < start or end - start > 200000 or total != len(tpi) - hsize):
        _reject('TPI_GEOMETRY_UNSUPPORTED')
    rows = []
    cur = hsize
    for ti in range(start, end):
        if cur + 4 > len(tpi):
            _reject('TPI_RECORD_TRUNCATED')
        n, leaf = struct.unpack_from('<HH', tpi, cur)
        finish = cur + 2 + n
        if n < 2 or (n+2) % 4 or finish > len(tpi):
            _reject('TPI_RECORD_FRAME_BAD')
        rows.append((ti, cur, finish, leaf))
        cur = finish
    if cur != len(tpi):
        _reject('TPI_TRAILING_BYTES')
    return rows


def _verify_and_project(source, plan):
    source = Path(source)
    if source.stat().st_size != plan['source_size'] or file_sha256(source) != plan['source_sha256']:
        _reject('SOURCE_PIN_MISMATCH')
    original = source.read_bytes()
    with MSF(source) as msf:
        if len(msf.streams) != plan['stream_count'] or msf.file_size != len(original):
            _reject('MSF_GEOMETRY_CHANGED')
        if msf.block_count * msf.block_size != len(original):
            _reject('MSF_SIZE_NOT_BLOCK_ALIGNED')
        entries = msf.streams
        if any(item is None for item in entries):
            _reject('MISSING_STREAM_NOT_SUPPORTED')
        tpi = msf.read_stream(2)
        ipi = msf.read_stream(plan['ipi_stream'])
        hb = msf.read_stream(plan['tpi_hash_stream'])
        if _sha(ipi) != plan['ipi_sha256']:
            _reject('IPI_PIN_MISMATCH')
        if (len(ipi) < 56 or struct.unpack_from('<H', ipi, 20)[0] !=
                plan['ipi_declared_hash_stream']):
            _reject('IPI_DECLARATION_CHANGED')
        if (struct.unpack_from('<H', tpi, 20)[0] != plan['tpi_hash_stream']):
            _reject('TPI_HASH_STREAM_CHANGED')
        rows = _decode_rows(tpi)
        lookup = {ti:(a,b,leaf) for ti,a,b,leaf in rows}
        if plan['target_type_index'] not in lookup:
            _reject('TARGET_INDEX_MISSING')
        a,b,leaf = lookup[plan['target_type_index']]
        old = tpi[a:b]
        if (leaf not in (0x1504, 0x1505) or len(old) != 44 or
                _sha(old) != plan['target_record_sha256']):
            _reject('TARGET_RECORD_PIN_MISMATCH')
        if (struct.unpack_from('<H',old,4)[0] == 0 or
                struct.unpack_from('<H',old,6)[0] & 0x80 or
                struct.unpack_from('<H',old,20)[0] >= 0x8000):
            _reject('TARGET_NOT_SUPPORTED_COMPLETE_UDT')
        end_name = old.find(b'\x00', 22)
        if end_name < 22 or old[22:end_name].decode('utf8',errors='replace') != plan['target_name']:
            _reject('TARGET_NAME_PIN_MISMATCH')
        # Byte-occurrence filter is only a *necessary* condition; no producer
        # reference closure or semantic type approval is inferred from it.
        token = struct.pack('<I',plan['target_type_index'])
        if any(token in msf.read_stream(i) for i in range(len(entries))):
            _reject('LITERAL_INBOUND_REFERENCE_PRESENT')
        ordinal = plan['target_type_index'] - rows[0][0]
        bucket_count = struct.unpack_from('<I',tpi,28)[0]
        if not 1 <= bucket_count <= 0x40000:
            _reject('HASH_BUCKET_LAYOUT_UNSUPPORTED')
        offsets = struct.unpack_from('<6i', tpi, 32)
        if (offsets[0] != 0 or offsets[1] != len(rows)*4 or
                offsets[2] != len(rows)*4 or offsets[4] != len(rows)*4 or offsets[5] != 0 or
                len(hb) < offsets[4] + offsets[3]):
            _reject('HASH_SUBSTREAM_GEOMETRY')
        original_hash = struct.unpack_from('<I',hb,4*ordinal)[0]
        if original_hash != _hash_name(old[22:end_name]) % bucket_count:
            _reject('ORIGINAL_UDT_HASH_MISMATCH')
        new_record = bytearray(old)
        struct.pack_into('<HHI',new_record,4,0,0x80,0)
        struct.pack_into('<H',new_record,20,0)
        new_record = bytes(new_record)
        if len(new_record) != len(old):
            _reject('RECORD_SIZE_CHANGED')
        changed_hash = (zlib.crc32(new_record,0xffffffff)^0xffffffff)%bucket_count
        patch = {2: [(a+i,new_record[i]) for i,(x,y) in enumerate(zip(old,new_record)) if x != y]}
        patch[plan['tpi_hash_stream']] = [(ordinal*4+i, (changed_hash>>(i*8))&255)
               for i in range(4) if hb[ordinal*4+i] != ((changed_hash>>(i*8))&255)]
        # Ensure neither stream has duplicated physical pages or hidden aliases.
        visited = set()
        for idx,entry in enumerate(entries):
            size,pages = entry
            if len(pages) != (size+msf.block_size-1)//msf.block_size:
                _reject('STREAM_PAGE_COUNT_INCONSISTENT')
            for page in pages:
                if page in visited or page >= msf.block_count:
                    _reject('MSF_PAGE_ALIAS_OR_OVERLAP')
                visited.add(page)
        image = bytearray(original)
        differences = []
        for idx, edits in patch.items():
            size,pages = entries[idx]
            for stream_offset,value in edits:
                if stream_offset >= size:
                    _reject('EDIT_EXCEEDS_STREAM')
                physical = pages[stream_offset//msf.block_size] * msf.block_size + stream_offset%msf.block_size
                if image[physical] == value:
                    _reject('NOOP_EDIT_IN_PATCH_SET')
                image[physical] = value
                differences.append(physical)
    differences.sort()
    if differences != plan['expected_physical_diff_offsets']:
        _reject('PHYSICAL_DIFF_ALLOWLIST_MISMATCH')
    candidate = bytes(image)
    if _sha(candidate) != plan['candidate_sha256']:
        _reject('CANDIDATE_PIN_MISMATCH')
    return candidate, differences


def publish_format_only(source, output, *, plan, expected_plan_sha256, explicit_format_only_opt_in):
    """Create one disposable format-only PDB, never certify original producer.

    The candidate hash and physical-difference allowlist must be provided by a
    separately established reference, not calculated as authority by this API.
    """
    if explicit_format_only_opt_in is not True:
        _reject('EXPLICIT_FORMAT_ONLY_OPT_IN_REQUIRED')
    plan_hash = _exact_plan(plan, expected_plan_sha256)
    source, output = Path(source).resolve(strict=True), Path(output).absolute()
    if output.suffix.lower() != '.pdb' or output.resolve() == source or output.is_symlink():
        _reject('OUTPUT_PATH_INVALID')
    if output.exists():
        _reject('NO_OVERWRITE_OUTPUT_PRESENT')
    if not output.parent.is_dir():
        _reject('OUTPUT_DIRECTORY_MISSING')
    candidate, differences = _verify_and_project(source, plan)
    fd, scratch = tempfile.mkstemp(dir=output.parent,prefix='.format-forward-',suffix='.tmp')
    scratch = Path(scratch)
    published = False
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(candidate);f.flush();os.fsync(f.fileno())
        if file_sha256(source) != plan['source_sha256']:
            _reject('SOURCE_CHANGED_DURING_CANDIDATE')
        if file_sha256(scratch) != plan['candidate_sha256']:
            _reject('TEMP_CANDIDATE_PIN_MISMATCH')
        # Re-read the saved bytes through a separately instantiated MSF reader.
        with MSF(scratch) as check:
            if len(check.streams) != plan['stream_count'] or len(check.read_stream(plan['ipi_stream'])) == 0:
                _reject('SAVED_MSF_GEOMETRY')
            if hashlib.sha256(check.read_stream(plan['ipi_stream'])).hexdigest() != plan['ipi_sha256']:
                _reject('SAVED_IPI_CHANGED')
            loc = _decode_rows(check.read_stream(2))
            if not any(ti==plan['target_type_index'] and leaf in (0x1504,0x1505)
                       and struct.unpack_from('<H',check.read_stream(2),a+6)[0]==0x80
                       and struct.unpack_from('<H',check.read_stream(2),a+4)[0]==0
                       for ti,a,b,leaf in loc):
                _reject('SAVED_FORWARD_RECORD_NOT_VERIFIED')
        if output.exists() or output.is_symlink():
            _reject('OUTPUT_PUBLICATION_RACE')
        try:
            os.link(scratch,output)
        except FileExistsError:
            _reject('OUTPUT_PUBLICATION_RACE')
        published = True
        if file_sha256(output) != plan['candidate_sha256'] or file_sha256(source) != plan['source_sha256']:
            _reject('SAVED_FINAL_RECHECK')
        return {'schema':SCHEMA,'status':'SAVED_FORMAT_ONLY_DISPOSABLE_VERIFIED',
                'plan_sha256':plan_hash,'source_sha256':plan['source_sha256'],
                'candidate_sha256':plan['candidate_sha256'],
                'type_index':plan['target_type_index'],
                'changed_physical_offsets':differences,'changed_streams':[2,plan['tpi_hash_stream']],
                'ipi_preserved':True,'noncanonical_ipi_declaration_preserved':True,
                'original_producer_writer_admitted':False,
                'external_consumer_verified':False,'v6_p0_c_accepted':False,
                'hold':'EXTERNAL_CONSUMER_AND_PRODUCER_COMPATIBILITY_NOT_CERTIFIED'}
    except BaseException:
        if published:
            try:output.unlink()
            except OSError:pass
        raise
    finally:
        scratch.unlink(missing_ok=True)
