"""Bounded, read-only PE virtual-image inventory and RVA-based reconciliation.

Nothing in this module executes an image, constructs a patch, or guesses missing
relocation metadata. PE32+ AMD64 disk PE is the intentionally bounded scope.
"""
import hashlib
import struct
from pathlib import Path
from .errors import WorkbenchError

_DIRECTORY_NAMES = ('export','import','resource','exception','certificate','base_relocation',
                    'debug','architecture','global_ptr','tls','load_config','bound_import',
                    'iat','delay_import','clr','reserved')
_MAX_ADDRESS = (1 << 32)


def _u32(value, name):
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value < _MAX_ADDRESS:
        raise WorkbenchError('%s must be an unsigned 32-bit integer' % name)
    return value


def _size(value, name, max_value):
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= max_value:
        raise WorkbenchError('%s out of supported bounds' % name)
    return value


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as f:
        for buf in iter(lambda:f.read(1 << 20),b''):
            digest.update(buf)
    return digest.hexdigest()


class PEImageMixin:
    """Additional PE methods; the original PE.rva_to_offset remains untouched."""

    def _require_amd64(self):
        if self.machine != 0x8664 or self.optional_magic != 0x20b:
            raise WorkbenchError('PE image reconciliation currently supports PE32+ AMD64 only')

    def _rva_state(self, rva, view):
        """Return (classification, available span, file_offset, section_name).

        Uses a section's virtual coverage for mapped reads and its raw coverage
        for raw reads. Ambiguous virtual ranges never silently pick a section.
        """
        if rva >= self.size_of_image:
            return ('unmapped', _MAX_ADDRESS-rva, None, None)
        ends = [self.size_of_image]
        candidates = []
        for s in self.sections:
            begin=s['rva']; virt=max(s['virtual_size'],s['raw_size'])
            end=min(_MAX_ADDRESS,begin+virt)
            if begin<=rva<end:
                candidates.append(s)
                ends.append(end)
                if rva-begin<s['raw_size']:
                    ends.append(begin+s['raw_size'])
            elif begin>rva:
                ends.append(begin)
        if rva<self.size_of_headers:
            candidates.append({'name':'<headers>','rva':0,'offset':0,'raw_size':self.size_of_headers,'virtual_size':self.size_of_headers})
            ends.append(self.size_of_headers)
        stop=min(n for n in ends if n>rva)
        span=stop-rva
        if len(candidates)>1:
            return ('overlap_ambiguous',span,None,None)
        if not candidates:
            return ('unmapped',span,None,None)
        s=candidates[0]
        delta=rva-s['rva']; offset=s['offset']+delta
        # Raw-file alias boundaries also apply to reads that BEGIN before an
        # overlap. Never attribute the upcoming aliased bytes to one section.
        if s['name']!='<headers>' and delta<s['raw_size']:
            for other in self.sections:
                if other is s:continue
                overlap_from=max(s['offset'],other['offset'])
                overlap_end=min(s['offset']+s['raw_size'],other['offset']+other['raw_size'])
                if overlap_from>=overlap_end:continue
                if overlap_from<=offset<overlap_end:
                    return ('overlap_ambiguous',min(span,overlap_end-offset),None,None)
                if offset<overlap_from:
                    span=min(span,overlap_from-offset)
        if delta>=s['raw_size']:
            return ('virtual_zero_fill' if view=='mapped' else 'unmapped',span,None,s['name'])
        if offset>=self.file_size:
            return ('truncated',span,None,s['name'])
        if offset+span>self.file_size:
            return ('file_backed',self.file_size-offset,offset,s['name'])
        return ('file_backed',span,offset,s['name'])

    def iter_rva_runs(self, rva, size, *, view='mapped'):
        """Stream provenance-only RVA ranges; no image data allocated."""
        self._require_amd64()
        _u32(rva,'RVA'); _size(size,'read size',_MAX_ADDRESS)
        if rva+size>_MAX_ADDRESS:
            raise WorkbenchError('RVA interval wraps 32-bit address space')
        if view not in ('raw','mapped'):
            raise WorkbenchError('view must be raw or mapped')
        pos=rva; stop=rva+size
        while pos<stop:
            status,n,offset,section=self._rva_state(pos,view)
            n=min(n,stop-pos)
            if n<=0:raise WorkbenchError('Invalid zero-length RVA mapping')
            yield {'rva':pos,'size':n,'status':status,'file_offset':offset,'section':section}
            pos+=n

    def read_rva(self, rva, size, *, view='mapped', max_read=16 << 20):
        """Checked bounded RVA read, with provenance for every region.

        `data` is None if any requested byte is unavailable or ambiguous.
        Mapped virtual tails are explicitly marked and synthesized as zeros;
        raw mode *never* synthesizes bytes. For large reads use iter_rva_runs.
        """
        _size(size,'read size',max_read)
        runs=list(self.iter_rva_runs(rva,size,view=view))
        out=bytearray(); readable=True
        with self.path.open('rb') as f:
            for run in runs:
                status=run['status']; length=run['size']
                if status=='virtual_zero_fill':out.extend(bytes(length))
                elif status=='file_backed':
                    f.seek(run['file_offset']); buf=f.read(length)
                    if len(buf)!=length:raise WorkbenchError('File changed during RVA read')
                    out.extend(buf)
                else:readable=False
        return {'rva':rva,'size':size,'view':view,'runs':runs,
                'data':bytes(out) if readable else None,
                'status':('file_backed' if all(x['status']=='file_backed' for x in runs)
                          else 'mixed' if readable else 'held_unreadable')}

    def _read_backed(self,rva,size):
        """Strict and complete file-backed RVA read, including headers."""
        res=self.read_rva(rva,size,view='raw')
        if res['data'] is None or any(r['status']!='file_backed' for r in res['runs']):
            raise WorkbenchError('RVA 0x%x+0x%x is not unambiguously file-backed' % (rva,size))
        return res['data']

    def _read_cstr(self,rva,max_len=512):
        _u32(rva,'string RVA'); data=bytearray()
        for i in range(max_len):
            b=self._read_backed(rva+i,1)
            if b==b'\0':
                try:return data.decode('ascii')
                except UnicodeDecodeError:raise WorkbenchError('Non-ASCII PE name string')
            data.extend(b)
        raise WorkbenchError('Unterminated or oversized PE string')

    def directory_inventory(self):
        """All declared PE data directories, with read-only mapping assessment."""
        out=[]
        for d in self.data_directories:
            rva,size=d['rva'],d['size']
            item=dict(d)
            if not (rva or size):item['status']='absent'
            elif not (rva and size):item['status']='malformed_pair'
            elif d['index']==4:
                # Certificate table uses a *file offset*, not an RVA.
                item['status']='file_backed' if rva+size<=self.file_size else 'truncated'
                item['coordinate_system']='file_offset'
            elif rva+size>_MAX_ADDRESS:item['status']='overflow'
            else:
                statuses={x['status'] for x in self.iter_rva_runs(rva,size,view='raw')}
                item['status']='file_backed' if statuses=={'file_backed'} else (
                    sorted(statuses)[0] if len(statuses)==1 else 'mixed:'+','.join(sorted(statuses)))
            out.append(item)
        return out

    def _directory(self,index):
        if index>=len(self.data_directories):return None
        d=self.data_directories[index]
        if d['rva']==d['size']==0:return None
        if not d['rva'] or not d['size'] or d['rva']+d['size']>_MAX_ADDRESS:
            raise WorkbenchError('Malformed %s directory' % _DIRECTORY_NAMES[index])
        return d

    def iter_base_relocations(self, *, max_blocks=100000, max_entries=250000):
        """Strict DIR64 inventory; ABSOLUTE entries are labelled padding.

        Invalid/truncated block geometry and unsupported kinds fail closed.
        No relocation is inferred when the directory is missing.
        """
        self._require_amd64()
        d=self._directory(5)
        if d is None:return
        _size(max_blocks,'max_blocks',10000000)
        _size(max_entries,'max_entries',20000000)
        if not max_blocks or not max_entries:
            raise WorkbenchError('Relocation limits must be positive')
        pos=d['rva']; end=pos+d['size']; seen=set(); blocks=0; entries=0
        with self.path.open('rb') as site_file:
            while pos<end:
                blocks+=1
                if blocks>max_blocks:raise WorkbenchError('Relocation block limit exceeded')
                if end-pos<8:raise WorkbenchError('Truncated relocation block header')
                page,length=struct.unpack('<II',self._read_backed(pos,8))
                if page&0xfff or length<8 or length&1 or length>end-pos:
                    raise WorkbenchError('Invalid relocation block geometry')
                if length==8:raise WorkbenchError('Empty relocation block')
                blob=self._read_backed(pos+8,length-8)
                for i in range(0,len(blob),2):
                    entries+=1
                    if entries>max_entries:raise WorkbenchError('Relocation entry limit exceeded')
                    raw=struct.unpack_from('<H',blob,i)[0]
                    kind=raw>>12; site=page+(raw&0xfff)
                    if kind==0:
                        yield {'site_rva':site,'type':0,'type_name':'ABSOLUTE','width':0,
                               'record_rva':pos+8+i,'status':'padding'}
                        continue
                    if kind!=10:raise WorkbenchError('Unsupported AMD64 relocation kind %d'%kind)
                    if site+8>self.size_of_image:raise WorkbenchError('Out-of-image DIR64 relocation site')
                    state,n,offset,_=self._rva_state(site,'raw')
                    if state!='file_backed' or n<8:
                        raise WorkbenchError('DIR64 site is not unambiguously file-backed')
                    site_file.seek(offset)
                    if len(site_file.read(8))!=8:
                        raise WorkbenchError('Truncated DIR64 relocation site')
                    # Any two 8-byte fields overlapping even by one byte are held.
                    # The bounded neighbourhood check is O(entries), even for huge
                    # relocation directories, and allows legitimate unaligned sites.
                    if any(s in seen for s in range(max(0,site-7),site+8)):
                        raise WorkbenchError('Overlapping relocation sites')
                    seen.add(site)
                    yield {'site_rva':site,'type':10,'type_name':'DIR64','width':8,
                           'aligned':not bool(site&7),
                           'record_rva':pos+8+i,'status':'validated_metadata'}
                pos+=length

    def iter_imports(self, *, max_descriptors=4096, max_thunks=200000):
        """Ordinary PE32+ AMD64 import inventory; bounded and strict.

        Delay imports and bound import directories are not decoded here.
        """
        self._require_amd64()
        d=self._directory(1)
        if d is None:return
        begin=d['rva']; end=begin+d['size']; stopped=False
        for di in range(max_descriptors):
            desc=begin+di*20
            if desc+20>end:break
            oft,timestamp,forwarder,name_rva,iat=struct.unpack('<IIIII',self._read_backed(desc,20))
            if not any((oft,timestamp,forwarder,name_rva,iat)):
                stopped=True;break
            if not name_rva or not iat:raise WorkbenchError('Invalid import descriptor identity')
            dll=self._read_cstr(name_rva)
            thunk=oft or iat
            for index in range(max_thunks):
                thunk_rva=thunk+8*index; target_rva=iat+8*index
                if target_rva+8>_MAX_ADDRESS:raise WorkbenchError('Import IAT overflow')
                value=struct.unpack('<Q',self._read_backed(thunk_rva,8))[0]
                self._read_backed(target_rva,8)
                if not value:break
                entry={'dll':dll,'descriptor_rva':desc,'thunk_rva':thunk_rva,
                       'iat_rva':target_rva,'width':8,'status':'validated_metadata'}
                if value>>63:
                    if value & 0x7fffffffffff0000:
                        raise WorkbenchError('Invalid import ordinal encoding')
                    entry['kind']='ordinal';entry['ordinal']=value&0xffff
                else:
                    if value>=_MAX_ADDRESS:raise WorkbenchError('Unsupported bound import thunk')
                    entry['kind']='name';entry['hint']=struct.unpack('<H',self._read_backed(value,2))[0]
                    entry['name']=self._read_cstr(value+2)
                yield entry
            else:raise WorkbenchError('Import thunk limit exceeded')
        if not stopped:raise WorkbenchError('Missing or truncated import descriptor terminator')


def compare_images(left,right,*,start_rva=0,size=None,view='mapped',
                   normalize_relocations=False,max_regions=1000,chunk_size=65536,
                   max_relocation_blocks=100000,max_relocation_entries=250000):
    """Bounded-memory, deterministic PE32+ AMD64 comparison at equal RVAs.

    Returns exact per-category byte totals and bounded change runs. Relocation
    normalization requires validated DIR64 metadata on *both* input images.
    Missing metadata never justifies an equal classification.
    """
    from .pe import PE
    a=left if isinstance(left,PE) else PE(left)
    b=right if isinstance(right,PE) else PE(right)
    a._require_amd64(); b._require_amd64()
    _u32(start_rva,'start_rva')
    if size is None:size=max(a.size_of_image,b.size_of_image)-start_rva
    _size(size,'size',_MAX_ADDRESS)
    if start_rva+size>_MAX_ADDRESS:raise WorkbenchError('Comparison RVA interval wraps address space')
    _size(chunk_size,'chunk_size',1<<20)
    if chunk_size<8:raise WorkbenchError('chunk_size must be at least eight')
    _size(max_regions,'max_regions',100000)
    _size(max_relocation_blocks,'max_relocation_blocks',10000000)
    _size(max_relocation_entries,'max_relocation_entries',20000000)
    if not max_relocation_blocks or not max_relocation_entries:
        raise WorkbenchError('Relocation limits must be positive')
    reloc_a={};reloc_b={};reloc_holds=[]
    if normalize_relocations:
        for obj,lookup,label in ((a,reloc_a,'left'),(b,reloc_b,'right')):
            try:
                if obj._directory(5) is None:
                    reloc_holds.append({'side':label,'reason':'base_relocation_directory_absent'})
                for item in obj.iter_base_relocations(max_blocks=max_relocation_blocks,
                                                       max_entries=max_relocation_entries):
                    if item['type']==10:lookup[item['site_rva']]=item
            except WorkbenchError as exc:
                lookup.clear();reloc_holds.append({'side':label,'reason':str(exc)})
    delta=(b.image_base-a.image_base) & ((1<<64)-1)
    totals={k:0 for k in ('raw_equal','raw_different','relocation_adjusted_equal',
                            'held_ambiguous','missing_file_backing','virtual_zero_fill',
                            'unmapped','unsupported')}
    runs=[];omitted=0;last=None;section_totals={}
    def emit(status,rva,length,reason=None):
        nonlocal last,omitted
        totals[status]+=length
        sl=a._rva_state(rva,view)[3] or '<unmapped>'
        sr=b._rva_state(rva,view)[3] or '<unmapped>'
        sk=sl+' | '+sr
        group=section_totals.setdefault(sk,{k:0 for k in totals})
        group[status]+=length
        if status=='raw_equal':return
        if last is not None and last['status']==status and last['rva']+last['size']==rva and last.get('reason')==reason:
            last['size']+=length;return
        item={'rva':rva,'size':length,'status':status}
        if reason:item['reason']=reason
        if len(runs)<max_regions:runs.append(item);last=item
        else:omitted+=1;last=None
    def emit_bytes(base,x,y):
        """Classify backed bytes, including uncertain base-delta-looking qwords."""
        length=len(x)
        suspects=set()
        if normalize_relocations and delta and length>=8:
            for i in range((-base)&7,length-7,8):
                site=base+i
                if site in reloc_a or site in reloc_b:continue
                lhs=int.from_bytes(x[i:i+8],'little')
                rhs=int.from_bytes(y[i:i+8],'little')
                if (lhs!=rhs and ((lhs+delta)&((1<<64)-1))==rhs
                        and a.image_base<=lhs<a.image_base+a.size_of_image
                        and b.image_base<=rhs<b.image_base+b.size_of_image):
                    suspects.add(i)
        i=0
        while i<length:
            if i in suspects:
                emit('held_ambiguous',base+i,8,'base_delta_without_DIR64_evidence')
                i+=8;continue
            nxt=min((v for v in suspects if v>i),default=length)
            eq=x[i]==y[i];j=i+1
            while j<nxt and (x[j]==y[j])==eq:j+=1
            emit('raw_equal' if eq else 'raw_different',base+i,j-i)
            i=j

    end=start_rva+size; pos=start_rva
    # Chunk boundaries also stop at relocation sites to classify complete fields.
    sites=sorted(set(reloc_a)|set(reloc_b)) if normalize_relocations else []
    import bisect
    with a.path.open('rb') as left_f, b.path.open('rb') as right_f:
        while pos<end:
            boundary=min(end,pos+chunk_size)
            ix=bisect.bisect_left(sites,pos)
            if ix<len(sites):
                site=sites[ix]
                if pos<site<boundary:boundary=site
                if site==pos:boundary=min(end,pos+8)
            # A relocation field is atomic, including when the site is not
            # eight-byte aligned. Do not truncate its eight-byte interval to
            # an alignment boundary (other chunks may still align as before).
            if not (ix<len(sites) and sites[ix]==pos):
                if boundary<end and boundary&7 and (boundary&~7)>pos:
                    boundary &= ~7
            length=boundary-pos
            aa=list(a.iter_rva_runs(pos,length,view=view))
            bb=list(b.iter_rva_runs(pos,length,view=view))
            i=j=0;cursor=pos
            while cursor<boundary:
                la=aa[i];rb=bb[j]
                lim=min(la['rva']+la['size'],rb['rva']+rb['size'],boundary)
                n=lim-cursor
                sa=la['status'];sb=rb['status']
                if sa=='overlap_ambiguous' or sb=='overlap_ambiguous':
                    emit('held_ambiguous',cursor,n,'overlapping_section_mapping')
                elif sa=='truncated' or sb=='truncated':
                    emit('missing_file_backing',cursor,n,'truncated_file_mapping')
                elif sa=='unmapped' or sb=='unmapped':
                    emit('unmapped',cursor,n,'left:%s right:%s'%(sa,sb))
                elif sa=='virtual_zero_fill' or sb=='virtual_zero_fill':
                    emit('virtual_zero_fill',cursor,n,'left:%s right:%s'%(sa,sb))
                elif sa!='file_backed' or sb!='file_backed':
                    emit('unsupported',cursor,n,'left:%s right:%s'%(sa,sb))
                else:
                    left_f.seek(la['file_offset']+cursor-la['rva'])
                    right_f.seek(rb['file_offset']+cursor-rb['rva'])
                    x=left_f.read(n);y=right_f.read(n)
                    if len(x)!=n or len(y)!=n:
                        raise WorkbenchError('Input PE file changed during comparison')
                    if n==8 and normalize_relocations and cursor in reloc_a and cursor in reloc_b:
                        vx=int.from_bytes(x,'little');vy=int.from_bytes(y,'little')
                        if x==y:emit('raw_equal',cursor,n)
                        elif ((vx+delta)&((1<<64)-1))==vy:
                            emit('relocation_adjusted_equal',cursor,n,'DIR64_both_images')
                        else:emit('raw_different',cursor,n,'DIR64_value_mismatch')
                    elif n==8 and normalize_relocations and (cursor in reloc_a or cursor in reloc_b):
                        emit('held_ambiguous',cursor,n,'relocation_metadata_one_sided')
                    else:emit_bytes(cursor,x,y)
                cursor=lim
                if cursor==la['rva']+la['size']:i+=1
                if cursor==rb['rva']+rb['size']:j+=1
            pos=boundary
    if sum(totals.values())!=size:raise WorkbenchError('Comparison byte-accounting mismatch')
    return {'left_sha256':_sha256(a.path),'right_sha256':_sha256(b.path),
            'left_image_base':a.image_base,'right_image_base':b.image_base,
            'rva':start_rva,'size':size,'view':view,'normalize_relocations':bool(normalize_relocations),
            'counts':totals,'section_counts':dict(sorted(section_totals.items())),
            'regions':runs,'omitted_regions':omitted,
            'relocation_evidence':{'left_sites':len(reloc_a),'right_sites':len(reloc_b),
                                   'max_blocks':max_relocation_blocks,
                                   'max_entries':max_relocation_entries,'holds':reloc_holds},
            'read_only':True,'no_equivalence_or_safety_claim':True}
