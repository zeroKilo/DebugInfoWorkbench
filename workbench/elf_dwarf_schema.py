"""Private immutable DWARF schema capability registry (OPT R004).

Ordered rows describe cumulative capabilities, not new evidence permissions.
Unknown schema values select the base diagnostic fallback, never admission.
"""
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class _Schema:
    schema: str
    profile: str
    capabilities: frozenset
    fields: frozenset

    def has(self, capability):
        return capability in self.capabilities


def _registry(rows):
    entries = {}
    capabilities = frozenset()
    fields = frozenset()
    for schema, profile, introduced, added_fields in rows:
        if schema in entries:
            raise ValueError('duplicate DWARF schema: ' + schema)
        capabilities = capabilities.union(introduced)
        fields = fields.union(added_fields)
        entries[schema] = _Schema(schema, profile, capabilities, fields)
    return MappingProxyType(entries)


def _resolve(registry, base, value):
    # Malformed JSON arrays and objects must retain the old diagnostic path.
    return registry.get(value, registry[base]) if isinstance(value, str) else registry[base]
