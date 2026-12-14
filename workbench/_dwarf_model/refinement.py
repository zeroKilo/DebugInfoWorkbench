"""Conservative monotonic refinement of staged declarations, not ABI admission."""
from .contract import fail

HOLD = 'HOLD'
FORWARD = 'EMIT_TRUE_EMPTY_FORWARD'
COMPLETE = 'RETAIN_COMPLETE'
_STATES = frozenset((HOLD, FORWARD, COMPLETE))
_FORWARD_KINDS = frozenset(('struct', 'class', 'union', 'enum'))
_TYPE_KINDS = _FORWARD_KINDS | frozenset(('base', 'pointer', 'reference', 'array',
    'typedef', 'const', 'volatile', 'restrict', 'rvalue_reference', 'subroutine'))

def _evidence(value):
    return (type(value) is list and bool(value) and all(type(v) is str and
            bool(v.strip()) and len(v) <= 512 for v in value))

def check_refinement(family, old, new, *, encode):
    """Existing information is immutable except state and append-only evidence.

    Historical hold_reason and forward_kind_evidence remain in the canonical
    row after promotion; the later native projection must account for them.
    No arbitrary correction, deletion, or change of a physical association.
    """
    if family not in ('types', 'functions'):
        fail('REFINE_FAMILY')
    before, after = old.get('state'), new.get('state')
    allowed = _STATES if family == 'types' else frozenset((HOLD, COMPLETE))
    if type(before) is not str or type(after) is not str or before not in allowed or after not in allowed:
        fail('REFINE_STATE')
    if family == 'types':
        kind = new.get('kind')
        if type(kind) is not str or kind not in _TYPE_KINDS:
            fail('REFINE_KIND')
        if after == FORWARD and (kind not in _FORWARD_KINDS or
                type(new.get('name')) is not str or not new['name'].strip() or
                not _evidence(new.get('forward_kind_evidence')) or
                not set(new) <= {'id', 'kind', 'name', 'state', 'evidence', 'hold_reason',
                                 'forward_kind_evidence', 'template'}):
            fail('REFINE_FORWARD_SHAPE')
    if before != after and (before == COMPLETE or after == HOLD):
        fail('REFINE_TRANSITION')
    a, b = old.get('evidence'), new.get('evidence')
    if not _evidence(a) or not _evidence(b) or b[:len(a)] != a or len(b) <= len(a):
        fail('REFINE_EVIDENCE')
    added = b[len(a):]
    if len(set(added)) != len(added) or set(added).intersection(a):
        fail('REFINE_EVIDENCE')
    # Compare canonical encodings, not Python equality (True == 1).
    for k, v in old.items():
        if k not in ('state', 'evidence') and (k not in new or encode(v) != encode(new[k])):
            fail('REFINE_EXISTING_FIELD')
    if before == after and set(new) != set(old):
        fail('REFINE_SAME_STATE_FIELDS')
