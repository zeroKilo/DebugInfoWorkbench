"""Non-emitting canonical row checks and lossless provenance partition."""
from copy import deepcopy

from .contract import KEYS, fail, identity, original_symbol_reference
from .references import check_symbol, row_references
from .refinement import COMPLETE, FORWARD

def check_snapshot(snapshot, *, require_resolved=False):
    """Check explicit canonical contracts, not complete semantic admission.

    Return unresolved typed reference edges, in deterministic row order.
    Dangling references may be staged during incremental research. Strict
    checking is explicit so previous transport-only fragments remain readable.
    """
    registry = {(family, row[KEYS[family]]): row for family in KEYS
                for row in snapshot.get(family, [])}
    unresolved = []
    for key, row in registry.items():
        family, ident = key
        if family in ('original_symbols', 'recovered_symbols', 'aliases'):
            check_symbol(family, row)
        refs = list(row_references(family, row))
        for site, target in refs:
            if target[0] == 'original_symbols':
                parts = target[1].split(':')
                if len(parts) != 3 or parts[0] != 'original' or not all(p.isascii() and p.isdecimal() and len(p) <= 10 for p in parts[1:]):
                    fail('PHYSICAL_SYMBOL_IDENTITY')
                if original_symbol_reference(int(parts[1]), int(parts[2]))['id'] != target[1]:
                    fail('PHYSICAL_SYMBOL_IDENTITY')
            if target not in registry:
                if require_resolved:
                    fail('REFERENCE_UNRESOLVED:' + family + '.' + site +
                         ' owner=' + repr(ident) + ' target=' + repr(target))
                unresolved.append({'family': family, 'id': ident, 'site': site,
                                   'target': {'family': target[0], 'id': target[1]}})
        if family == 'aliases':
            target = registry.get(refs[0][1])
            if target is not None and (target.get('raw_value') != row['raw_value'] or target.get('size') != row['size']):
                fail('ALIAS_TARGET_GEOMETRY')
    # Aliases can refer to previously selected aliases, but never form cycles.
    done = set()
    for key in registry:
        if key[0] != 'aliases' or key in done:
            continue
        seen = set()
        while key[0] == 'aliases' and key in registry and key not in done:
            if key in seen:
                fail('ALIAS_CYCLE')
            seen.add(key)
            ref = registry[key]['target_id']
            key = ref['family'], ref['id']
        done.update(seen)
    return unresolved

def partition_row(family, row):
    """Separate superseded state evidence, preserving all other metadata.

    This is a detached *canonical* candidate, not an old-schema adapter or
    native writer input. The source row remains authoritative and unchanged.
    """
    identity(family, row[KEYS[family]])
    candidate = deepcopy(row)
    provenance = {}
    if family in ('types', 'functions') and row.get('state') in (COMPLETE, FORWARD):
        if 'hold_reason' in candidate:
            provenance['hold_reason'] = candidate.pop('hold_reason')
        if row['state'] == COMPLETE and 'forward_kind_evidence' in candidate:
            provenance['forward_kind_evidence'] = candidate.pop('forward_kind_evidence')
    return candidate, provenance
