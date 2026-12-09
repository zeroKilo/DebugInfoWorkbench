"""Private format-neutral metadata primitives.

Transport budgets, diagnostic translation, schema admission and native ABI
rules belong to the calling backend. No metadata is admitted here.
"""
import json


def canonical_utf8(value):
    """Compact sorted JSON; preserve Unicode, reject non-finite numbers."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8', 'strict')


def unique_object(pairs, reject_duplicate):
    """Build a JSON object without silently accepting repeated keys.

    The caller supplies its original diagnostic as an exception-raising
    callback. The key is passed unchanged, including Unicode and empty keys.
    """
    result = {}
    for key, value in pairs:
        if key in result:
            reject_duplicate(key)
            raise AssertionError('duplicate-key rejection callback returned')
        result[key] = value
    return result
