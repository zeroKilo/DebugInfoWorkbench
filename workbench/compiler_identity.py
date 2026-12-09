"""Validated, deterministic producer metadata for ELF/DWARF and CodeView.

Compiler identification is a declared output convention, not proof about the
original binary's compiler. Target architecture always comes from the PE.
"""
import struct
from .errors import PdbError
from .elf_dwarf_metadata import DwarfMetadataError

MAX_PRODUCER_BYTES = 1024
MAX_COMPILER_BYTES = 1024
LANGUAGES = {'c': 0, 'cpp': 1}
CV_CPU_AMD64 = 0x00d0
# i386 CV_CFL_80386 (LLD x86 linker module); Clang 17's i686 compile
# module uses CV_CFL_PENTIUM / 0x0007 instead. Neither is an ABI guess.
CV_CPU_80386 = 0x0003
CV_CPU_PENTIUM = 0x0007
S_COMPILE3 = 0x113c


def checked_producer(producer):
    if producer is None:
        return None
    if type(producer) is not str or not producer or '\0' in producer:
        raise DwarfMetadataError('DWARF_PRODUCER_INVALID')
    try:
        value = producer.encode('utf-8', 'strict')
    except UnicodeEncodeError as exc:
        raise DwarfMetadataError('DWARF_PRODUCER_UTF8') from exc
    if len(value) > MAX_PRODUCER_BYTES:
        raise DwarfMetadataError('DWARF_PRODUCER_SIZE')
    return producer


def _fail(reason):
    raise PdbError('FRESH_COMPILER_' + reason)


def _version(value, field):
    if (type(value) not in (list, tuple) or len(value) != 4 or
            any(type(v) is not int or v < 0 or v > 65535 for v in value)):
        _fail(field.upper() + '_VERSION')
    return tuple(value)


def _identity(spec):
    if type(spec) is not dict or set(spec) - {'name','language','frontend_version','backend_version','flags'}:
        _fail('UNKNOWN_FIELDS')
    if not all(k in spec for k in ('name','language','frontend_version','backend_version')):
        _fail('MISSING_FIELDS')
    name = spec['name']
    if type(name) is not str or not name or '\0' in name:
        _fail('NAME')
    try:
        encoded = name.encode('utf-8', 'strict')
    except UnicodeEncodeError:
        _fail('NAME_UTF8')
    if len(encoded) > MAX_COMPILER_BYTES:
        _fail('NAME_SIZE')
    lang = spec['language']
    if type(lang) is not str or lang not in LANGUAGES:
        _fail('LANGUAGE')
    flags = spec.get('flags', 0)
    if type(flags) is not int or not 0 <= flags <= 0xffffff00:
        _fail('FLAGS')
    # Bits 0..7 of CompileSym3Flags encode language; they must not be
    # overridden by the caller's independent flags field.
    if flags & 0xff:
        _fail('LANGUAGE_FLAGS')
    frontend = _version(spec['frontend_version'], 'FRONTEND')
    backend = _version(spec['backend_version'], 'BACKEND')
    return {'name':name, 'language':lang, 'frontend_version':frontend,
            'backend_version':backend, 'flags':flags | LANGUAGES[lang]}


def prepare_pdb_compiler(compiler, module_ids):
    """Return per-module normalized metadata; absent option emits no record.

    Accepted: one shared identity spec, or {'default': spec or None,
    'modules': {module_id: spec}}. Every selected module must have a spec.
    """
    if compiler is None:
        return {}
    if type(compiler) is not dict:
        _fail('CONFIG')
    ids = tuple(module_ids)
    if 'default' in compiler or 'modules' in compiler:
        if set(compiler) - {'default', 'modules'}:
            _fail('CONFIG_FIELDS')
        overrides = compiler.get('modules', {})
        if type(overrides) is not dict or any(type(k) is not str or k not in ids for k in overrides):
            _fail('MODULE_IDS')
        default = compiler.get('default')
        if default is None and any(mid not in overrides for mid in ids):
            _fail('MISSING_MODULE_IDENTITY')
        result = {}
        for mid in ids:
            result[mid] = _identity(overrides[mid] if mid in overrides else default)
        return result
    normalized = _identity(compiler)
    return {mid:dict(normalized) for mid in ids}


def compile3_payload(identity, *, cpu_type=CV_CPU_AMD64):
    """CodeView S_COMPILE3 body with explicitly admitted target CPU type.

    The default remains byte-for-byte identical to the qualified x64 writer.
    Selecting x86 requires an explicit, evidence-backed CPU identifier.
    """
    if type(cpu_type) is not int or cpu_type not in (CV_CPU_AMD64,
                                                     CV_CPU_80386,
                                                     CV_CPU_PENTIUM):
        _fail('UNSUPPORTED_CPU_TYPE')
    return (struct.pack('<IH8H', identity['flags'], cpu_type,
                        *identity['frontend_version'], *identity['backend_version']) +
            identity['name'].encode('utf-8', 'strict') + b'\0')
