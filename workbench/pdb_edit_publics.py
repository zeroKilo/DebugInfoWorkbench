"""Private source-pinned public append declarations for the combined editor.

The existing synthetic PSI profile is retained; no producer or PE admission
is inferred from the presence of a valid public record.
"""
from .errors import PdbError
from .public_append_transaction import _prepare_public_append, _PROFILE


def _require(condition, reason):
    if not condition:
        raise PdbError('PDB_EDIT_PUBLICS_' + reason)

def _normalize_publics(rows):
    _require(type(rows) is list and len(rows)<=16, 'COUNT')
    result=[]
    for r in rows:
        _require(type(r) is dict and set(r)=={'name','segment','offset','flags','producer_profile','evidence'}, 'SHAPE')
        name=r['name']
        _require(type(name) is str and 1<=len(name)<=128 and name.isascii() and name.isprintable(), 'NAME')
        _require(type(r['segment']) is int and 1<=r['segment']<=65535, 'SEGMENT')
        _require(type(r['offset']) is int and 0<=r['offset']<=0xffffffff, 'OFFSET')
        _require(type(r['flags']) is int and r['flags'] in (0,1,2,3), 'FLAGS')
        _require(r['producer_profile']==_PROFILE, 'PROFILE')
        _require(type(r['evidence']) is str and 12<=len(r['evidence'].strip())<=2048, 'EVIDENCE')
        result.append(dict(r))
    _require(len({r['name'] for r in result})==len(result), 'NAME_CONFLICT')
    _require(len({(r['segment'],r['offset']) for r in result})==len(result), 'ADDRESS_CONFLICT')
    return sorted(result,key=lambda r:(r['segment'],r['offset'],r['name']))

def _plan_publics(source,digest,rows,*,build=False):
    if not rows:
        return None,{}
    rows=_normalize_publics(rows)
    native=[{k:r[k] for k in ('name','segment','offset','flags')} for r in rows]
    # Each row carries evidence; the legacy admission only needs one profile
    # attestation. Validate every attestation above, retain all in the plan.
    plan,replacements=_prepare_public_append(source,expected_source_sha256=digest,
        symbols=native,producer_profile=_PROFILE,evidence=rows[0]['evidence'],build=build)
    return dict(plan,declarations=rows,producer_profile=_PROFILE),replacements
