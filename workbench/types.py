"""Name/type-index lookups plus conservative basic CodeView field inspection."""
from collections import defaultdict
from . import codeview

class TypeIndex:
    def __init__(self,records):
        self.by_index={r.index:r for r in records}
        self.by_name=defaultdict(list)
        for r in records:
            if r.name:self.by_name[r.name].append(r)

    @classmethod
    def from_pdb(cls,p):return cls(p.tpi()['records'])

    def find(self,name,include_forward=True):
        return [r for r in self.by_name.get(name,()) if include_forward or not r.forward]

    def get(self,index):return self.by_index.get(index)

    def _fieldlist_rows(self,first, *, allow_nested=True, follow_continuations=False):
        """Return (rows, complete) for a field-list record index.

        With follow_continuations a terminal LF_INDEX leaf (0x1404) is followed
        to the next LF_FIELDLIST fragment; the chain must end in a fragment
        without a continuation.
        """
        fields=self.get(first)
        if fields is None or fields.kind!=0x1203:return None,False
        if not follow_continuations:
            return codeview.parse_fieldlist(fields.payload, allow_nested=allow_nested)
        rows=[];seen=set();current=fields;complete=True
        for _ in range(1024):
            if current is None or current.kind!=0x1203:
                complete=False
                break
            payload=current.payload
            target=codeview.fieldlist_continuation(payload)
            part, part_complete=codeview.parse_fieldlist(payload[:-8] if target is not None else payload,
                                                         allow_nested=allow_nested)
            rows.extend(part)
            if not part_complete:
                complete=False
                break
            if target is None:
                break
            if target in seen:
                complete=False
                break
            seen.add(target)
            current=self.get(target)
        else:
            complete=False
        return rows, complete

    def members(self,record, *, allow_nested=True, follow_continuations=False):
        """Return (members, complete). Unknown field-list kinds are not silently skipped."""
        if record.field_list is None:return [],False
        if record.forward:return [],False
        rows, complete = self._fieldlist_rows(record.field_list, allow_nested=allow_nested,
                                              follow_continuations=follow_continuations)
        if rows is None:return [],False
        if complete and any(m.kind == codeview.LF_NESTTYPE and
                (not m.type_index or (m.type_index >= 0x1000 and m.type_index not in self.by_index))
                for m in rows):
            complete = False
        return rows, complete

    def _fieldlist_chain(self,first):
        """Record indices of a valid LF_INDEX chain (first..final), or None."""
        chain=[];seen=set();current=first
        for _ in range(1024):
            if current in seen:return None
            seen.add(current)
            record=self.get(current)
            if record is None or record.kind!=0x1203:return None
            chain.append(current)
            target=codeview.fieldlist_continuation(record.payload)
            if target is None:return chain
            current=target
        return None
