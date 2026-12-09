"""R02C opt-in exact aliases and independently supplied code extents.
Physical ELF records are kept separate from the private DWARF size override.
No address or extent is inferred from adjacent symbol names.
"""
from collections import defaultdict
from bisect import bisect_left, bisect_right
from .elf_recovered_symbols import _int, _string, MAX_NAME_BYTES
from .elf_dwarf_metadata import DwarfMetadataError

MAX_EXTENSIONS = 4096


def fail(code):
    raise DwarfMetadataError('ELF_R02C_'+code)


def evidence_ok(e):
    return isinstance(e,list) and 1<=len(e)<=32 and all(_string(x,512) for x in e)


class SpanIndex:
    def __init__(self, rows):
        by=defaultdict(list)
        for r in rows:
            if r['kind'] in (1,2) and r.get('defined'):
                a=r['code_address']; by[r['section_index']].append((a,a+max(1,r['size']),r['id'],r))
        self.by={}
        for key,items in by.items():
            items.sort(key=lambda s:s[:3]); maximum=[]; high=0
            for a,b,_,r in items:
                high=max(high,b);maximum.append(high)
            self.by[key]=([x[0] for x in items],maximum,items)

    def overlaps(self, sec, a, b):
        starts,ends,items=self.by.get(sec,([],[],[]))
        lo=bisect_right(ends,a);hi=bisect_left(starts,b)
        return (r for x,y,_,r in items[lo:hi] if y>a)


def extend(document, inv, originals, selected):
    supplements=document['extent_supplements']; aliases=document['aliases']
    if any(not isinstance(x,list) or len(x)>MAX_EXTENSIONS for x in (supplements,aliases)):
        fail('EXTENSION_COLLECTION_LIMIT')
    if not supplements and not aliases:
        return {}
    by_id={s['id']:s for s in selected}
    source_rows=list(originals)+[s for s in selected if s['origin']=='recovered']
    index=SpanIndex(source_rows)
    ext={}
    for row in supplements:
        if not isinstance(row,dict) or set(row)!={'symbol_id','raw_value','size','evidence'}:
            fail('SUPPLEMENT_FIELDS_INVALID')
        rid=row['symbol_id']; n=row['size']
        if not isinstance(rid,str) or rid in ext:fail('SUPPLEMENT_ID_INVALID_OR_DUPLICATE')
        s=by_id.get(rid)
        if not s or s['origin']!='original' or s['kind']!=2 or s['size']!=0:
            fail('SUPPLEMENT_REQUIRES_SELECTED_ZERO_SIZE_ORIGINAL_FUNCTION')
        if not evidence_ok(row['evidence']):fail('SUPPLEMENT_EVIDENCE_REQUIRED')
        a=s['address'];align=2 if s['thumb'] else 4;sec=inv.sections[s['section_index']]
        if not _int(row['raw_value']) or row['raw_value']!=s['raw_value'] or not _int(n,1) or n%align or a+n>min(1<<32,sec['address']+sec['size']):
            fail('SUPPLEMENT_RANGE_OR_IDENTITY_INVALID')
        if any(r['id']!=rid for r in index.overlaps(s['section_index'],a,a+n)):
            fail('SUPPLEMENT_OVERLAP_HELD')
        ext[rid]=dict(row)
    # Distinct supplement ranges cannot overlap (including a backwards extension).
    ranges=sorted((by_id[k]['address'],by_id[k]['address']+v['size'],k) for k,v in ext.items())
    if any(a[1]>b[0] for a,b in zip(ranges,ranges[1:])):fail('SUPPLEMENT_OVERLAP_HELD')
    seen=set(by_id)|{s['id'] for s in originals}; names={(s['section_index'],s['raw_value'],s['name']) for s in source_rows}
    for row in aliases:
        if not isinstance(row,dict) or set(row)!={'id','target_id','name','raw_value','size','binding','visibility','evidence'}:
            fail('ALIAS_FIELDS_INVALID')
        rid=row['id']; target=row['target_id'];name=row['name']
        if not _string(rid,160) or not rid.startswith('alias:') or len(rid)<=6 or any(c.isspace() for c in rid) or rid in seen:
            fail('ALIAS_ID_INVALID_OR_DUPLICATE')
        if not isinstance(target,str) or target not in by_id:fail('ALIAS_TARGET_NOT_SELECTED')
        s=by_id[target]
        if s['size']==0:fail('ALIAS_REQUIRES_KNOWN_PHYSICAL_EXTENT')
        if not evidence_ok(row['evidence']):fail('ALIAS_EVIDENCE_REQUIRED')
        if not _string(name,MAX_NAME_BYTES) or not _int(row['binding'],0,2) or not _int(row['visibility'],0,3):
            fail('ALIAS_NAME_BINDING_VISIBILITY_INVALID')
        if not _int(row['raw_value']) or not _int(row['size'],1) or row['raw_value']!=s['raw_value'] or row['size']!=s['size']:
            fail('ALIAS_NOT_EXACTLY_COEXTENSIVE')
        key=(s['section_index'],s['raw_value'],name)
        if key in names:fail('ALIAS_NAME_ALREADY_PRESENT_AT_ADDRESS')
        # Physical originals may already contain other names for this exact
        # range. Reject other geometries/kinds, including partial overlaps.
        a=s['address'];b=a+s['size']
        if any((r['raw_value'],r['size'],r['kind'])!=(s['raw_value'],s['size'],s['kind']) for r in index.overlaps(s['section_index'],a,b)):
            fail('ALIAS_TARGET_OVERLAP_HELD')
        seen.add(rid);names.add(key)
        selected.append(dict(s,id=rid,origin='alias',name=name,name_utf8_hex=name.encode('utf8').hex(),binding=row['binding'],visibility=row['visibility'],raw_other=row['visibility'],evidence=row['evidence'],alias_target_id=target))
    return ext
