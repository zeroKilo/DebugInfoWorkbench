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

    def members(self,record, *, allow_nested=True):
        """Return (members, complete). Unknown field-list kinds are not silently skipped."""
        if record.field_list is None:return [],False
        if record.forward:return [],False
        fields=self.get(record.field_list)
        if fields is None or fields.kind!=0x1203:return [],False
        rows, complete = codeview.parse_fieldlist(fields.payload, allow_nested=allow_nested)
        if complete and any(m.kind == codeview.LF_NESTTYPE and
                (not m.type_index or (m.type_index >= 0x1000 and m.type_index not in self.by_index))
                for m in rows):
            complete = False
        return rows, complete
