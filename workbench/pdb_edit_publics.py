"""Private source-pinned public append declarations for the combined editor.

The canonical editor can select the bounded packed PSI geometry by observing
the source. The historical explicit profile is preserved for old drafts.
Neither path certifies PE association or arbitrary producer layouts.
"""
from .errors import PdbError
from .pdb_edit_budget import _budget
from .public_append_transaction import _prepare_public_append, _PROFILE


def _require(condition, reason):
    if not condition:
        raise PdbError('PDB_EDIT_PUBLICS_' + reason)

def _normalize_publics(rows, budget=None):
    _require(type(rows) is list and len(rows)<=_budget(budget).public_rows, 'COUNT')
    result=[]
    for r in rows:
        required={'name','segment','offset','flags','evidence'}
        _require(type(r) is dict and set(r) in (required,required|{'producer_profile'}), 'SHAPE')
        name=r['name']
        _require(type(name) is str and 1<=len(name)<=128 and name.isascii() and name.isprintable(), 'NAME')
        _require(type(r['segment']) is int and 1<=r['segment']<=65535, 'SEGMENT')
        _require(type(r['offset']) is int and 0<=r['offset']<=0xffffffff, 'OFFSET')
        _require(type(r['flags']) is int and r['flags'] in (0,1,2,3), 'FLAGS')
        _require('producer_profile' not in r or r['producer_profile']==_PROFILE, 'PROFILE')
        _require(type(r['evidence']) is str and 12<=len(r['evidence'].strip())<=2048, 'EVIDENCE')
        result.append(dict(r))
    _require(len({r['name'] for r in result})==len(result), 'NAME_CONFLICT')
    _require(len({(r['segment'],r['offset']) for r in result})==len(result), 'ADDRESS_CONFLICT')
    return sorted(result,key=lambda r:(r['segment'],r['offset'],r['name']))

def _plan_publics(source,digest,rows,*,build=False,budget=None,procedure_plans=()):
    if not rows:
        return None,{}
    rows=_normalize_publics(rows,budget)
    native=[{k:r[k] for k in ('name','segment','offset','flags')} for r in rows]
    # Old explicit drafts retain their exact plans. Any omitted selector uses
    # observed geometry for the whole transaction; no label bypasses checks.
    selected=_PROFILE if all('producer_profile' in r for r in rows) else None
    _require(not procedure_plans or all('producer_profile' not in r for r in rows),'COMPOSITION_PROFILE')
    plan,replacements=_prepare_public_append(source,expected_source_sha256=digest,
        symbols=native,producer_profile=selected,evidence=rows[0]['evidence'],build=build,
        budget=budget,procedure_plans=procedure_plans)
    return dict(plan,declarations=rows,producer_profile=_PROFILE if selected else plan['admission']['geometry']),replacements
