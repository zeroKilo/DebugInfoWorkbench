"""Conservative byte-span diagnostics; does NOT certify semantic native layouts."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Span:
    name: str
    offset: int
    size: int

def align_up(value,alignment):
    if not isinstance(value,int) or not isinstance(alignment,int) or value<0 or alignment<=0 or alignment&(alignment-1):
        raise ValueError('Expected nonnegative size and positive power-of-two alignment')
    return (value+alignment-1)&~(alignment-1)

def check_spans(size,spans,allow_overlaps=False):
    """Report gaps, out-of-bounds records and overlapping storage.

    A gap can be real padding, a missing member, or unrepresented ABI storage.
    Do NOT interpret a gap-free result as complete structure certification.
    """
    if not isinstance(size,int) or size<0:raise ValueError('Invalid structure size')
    spans=[s if isinstance(s,Span) else Span(**s) for s in spans]
    if any(s.offset<0 or s.size<0 for s in spans):raise ValueError('Negative field extent')
    ordered=sorted(spans,key=lambda s:(s.offset,s.size,s.name))
    violations=[];gaps=[];overlaps=[];coverage=0
    for i,sp in enumerate(ordered):
        end=sp.offset+sp.size
        if end>size:violations.append({'name':sp.name,'offset':sp.offset,'end':end})
        if sp.offset>coverage:gaps.append({'offset':coverage,'size':min(sp.offset,size)-coverage})
        if sp.offset<coverage and sp.size>0:
            overlaps.append({'name':sp.name,'offset':sp.offset,'end':end})
        coverage=max(coverage,end)
    if coverage<size:gaps.append({'offset':coverage,'size':size-coverage})
    gaps=[g for g in gaps if g['size']>0]
    return {'within_bounds':not violations,'no_overlap':allow_overlaps or not overlaps,
            'gaps':gaps,'overlaps':overlaps,'out_of_bounds':violations,
            'members':len(spans),'declared_size':size}
