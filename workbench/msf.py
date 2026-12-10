"""Read-only Microsoft MSF 7.00 PDB stream directory and stream data."""
import math
import struct
from pathlib import Path
from .errors import PdbError
MAGIC = b'Microsoft C/C++ MSF 7.00\r\n\x1aDS\x00\x00\x00'
# Bounded physical read coalescing: never buffer more than 1 MiB per seek.
MAX_READ_RUN_BYTES = 1 << 20

class MSF:
    def __init__(self, path):
        self.path=Path(path)
        self._file=open(self.path,'rb')
        try: self._parse()
        except Exception:
            self._file.close(); raise

    def _read(self, offset, length):
        if offset < 0 or length < 0 or offset+length > self.file_size:
            raise PdbError('MSF read exceeds file boundary')
        self._file.seek(offset)
        data=self._file.read(length)
        if len(data)!=length: raise PdbError('Truncated MSF read')
        return data

    def _parse(self):
        self.file_size=self.path.stat().st_size
        h=self._read(0,56)
        if h[:32]!=MAGIC: raise PdbError('Not an MSF 7.00 PDB')
        self.block_size,self.free_map,self.block_count,self.dir_size,self.reserved,self.block_map=struct.unpack_from('<6I',h,32)
        if self.block_size < 512 or self.block_size > 65536 or self.block_size & (self.block_size-1):
            raise PdbError('Invalid MSF block size')
        if self.block_count*self.block_size > self.file_size or self.dir_size > self.file_size:
            raise PdbError('Invalid MSF superblock')
        nblocks=(self.dir_size+self.block_size-1)//self.block_size
        nmapblocks=(nblocks*4+self.block_size-1)//self.block_size
        if self.block_map+nmapblocks > self.block_count: raise PdbError('MSF block map exceeds file')
        map_bytes=self._read(self.block_map*self.block_size,nblocks*4)
        directory_pages=struct.unpack('<%dI'%nblocks,map_bytes) if nblocks else ()
        directory=self._read_pages(directory_pages,self.dir_size)
        if len(directory)<4: raise PdbError('Missing stream directory')
        stream_count=struct.unpack_from('<I',directory,0)[0]
        if stream_count > 1000000 or 4+stream_count*4>len(directory): raise PdbError('Invalid stream count')
        sizes=struct.unpack_from('<%dI'%stream_count,directory,4)
        cursor=4+stream_count*4
        self.streams=[]
        for size in sizes:
            if size==0xffffffff:
                self.streams.append(None);continue
            count=(size+self.block_size-1)//self.block_size
            if cursor+count*4>len(directory): raise PdbError('Truncated stream directory')
            pages=struct.unpack_from('<%dI'%count,directory,cursor) if count else ()
            cursor+=count*4
            if any(x>=self.block_count for x in pages): raise PdbError('Invalid MSF stream block')
            self.streams.append((size,pages))
        if cursor != len(directory):
            # PDBs may pad directory bytes; nonzero unexpected extra data is suspicious.
            if any(directory[cursor:]): raise PdbError('Unexpected MSF stream directory data')

    def _contiguous_end(self, pages, start, max_pages):
        """Return end of an ascending physical-page run, capped by caller budget.

        Strictly check each visited page; never infer page ownership or re-order
        a stream. A discontinuity simply begins a new read operation.
        """
        stop = min(len(pages), start + max_pages)
        first = pages[start]
        if first >= self.block_count:
            raise PdbError('MSF block out of range')
        end = start + 1
        while end < stop and pages[end] == pages[end - 1] + 1:
            if pages[end] >= self.block_count:
                raise PdbError('MSF block out of range')
            end += 1
        return end

    def _read_pages(self, pages, size):
        out = bytearray()
        index = 0
        max_pages = max(1, MAX_READ_RUN_BYTES // self.block_size)
        while index < len(pages):
            end = self._contiguous_end(pages, index, max_pages)
            out.extend(self._read(pages[index] * self.block_size,
                                  (end - index) * self.block_size))
            index = end
        return bytes(out[:size])

    def read_stream(self, index):
        if index<0 or index>=len(self.streams): raise PdbError('Stream index out of range')
        entry=self.streams[index]
        if entry is None: return None
        return self._read_pages(entry[1],entry[0])

    def read_stream_range(self, index, offset, length):
        """Read one bounded logical-stream interval, without copying the whole stream.

        Physical MSF block mappings are honored exactly; this is a read-only
        primitive and does not alter the existing read_stream implementation.
        """
        if (type(index) is not int or type(offset) is not int or
                type(length) is not int or index < 0 or
                index >= len(self.streams) or offset < 0 or length < 0):
            raise PdbError('MSF_RANGE_INVALID_ARGUMENT')
        entry = self.streams[index]
        if entry is None:
            raise PdbError('MSF_RANGE_MISSING_STREAM')
        size, pages = entry
        if offset > size or length > size - offset:
            raise PdbError('MSF_RANGE_OUT_OF_BOUNDS')
        if not length:
            return b''
        pieces = []
        cursor = offset
        end = offset + length
        while cursor < end:
            page_idx, intra = divmod(cursor, self.block_size)
            if page_idx >= len(pages):
                raise PdbError('MSF_RANGE_INVALID_PAGE_MAP')
            # Isolated page: retain the direct per-page fast path. Avoid the
            # run-length arithmetic on strongly fragmented producer layouts.
            if (page_idx + 1 >= len(pages) or
                    pages[page_idx + 1] != pages[page_idx] + 1 or
                    end - cursor <= self.block_size - intra):
                run_end = page_idx + 1
            else:
                # Group only physically adjacent blocks within the read budget.
                available = min(len(pages) - page_idx,
                                (end - cursor + intra + self.block_size - 1) // self.block_size)
                max_pages = max(1, (MAX_READ_RUN_BYTES + intra) // self.block_size)
                run_end = self._contiguous_end(pages, page_idx,
                                               min(available, max_pages))
            take = min(end - cursor, (run_end - page_idx) * self.block_size - intra)
            pieces.append(self._read(pages[page_idx] * self.block_size + intra, take))
            cursor += take
        return b''.join(pieces)

    def stream_size(self,index):
        if index<0 or index>=len(self.streams): raise PdbError('Stream index out of range')
        return None if self.streams[index] is None else self.streams[index][0]

    def overview(self):
        return {'block_size':self.block_size,'block_count':self.block_count,
                'stream_count':len(self.streams),'stream_sizes':[self.stream_size(i) for i in range(len(self.streams))]}

    def close(self): self._file.close()

    def __enter__(self):return self

    def __exit__(self,*_):self.close()

    def iter_stream_chunks(self,index,chunk_size=1<<20):
        """Stream one logical MSF stream without materializing the entire stream."""
        if index<0 or index>=len(self.streams):raise PdbError('Stream index out of range')
        item=self.streams[index]
        if item is None:return
        size,pages=item
        if chunk_size<self.block_size:chunk_size=self.block_size
        buf=bytearray();remaining=size;page_idx=0
        while remaining and page_idx < len(pages):
            # Maintain the previous page-aligned yield boundaries while making
            # at most one bounded file read for contiguous physical pages.
            if (page_idx + 1 >= len(pages) or
                    pages[page_idx + 1] != pages[page_idx] + 1):
                run_end = page_idx + 1
            else:
                to_threshold = max(self.block_size, chunk_size - len(buf))
                threshold_pages = (to_threshold + self.block_size - 1) // self.block_size
                budget_pages = max(1, MAX_READ_RUN_BYTES // self.block_size)
                run_end = self._contiguous_end(pages, page_idx,
                                               min(threshold_pages, budget_pages))
            take = min(remaining, (run_end - page_idx) * self.block_size)
            buf.extend(self._read(pages[page_idx] * self.block_size, take))
            remaining -= take
            page_idx = run_end
            if len(buf)>=chunk_size:
                yield bytes(buf);buf.clear()
        if remaining:raise PdbError('Truncated logical MSF stream')
        if buf:yield bytes(buf)


class StreamSource:
    """Reusable stream payload: byte length and callable returning fresh byte chunks."""
    def __init__(self,size,chunks):
        if type(size) is not int or size<0 or not callable(chunks):
            raise PdbError('Invalid streamed MSF source')
        self.size=size
        self.chunks=chunks


def rebuild(streams, output, block_size=4096):
    """Stream an MSF7 candidate to a temporary file, then atomically replace output.

    Accepts bytes-like streams and StreamSource objects. Does not rewrite
    CodeView type refs/hash streams; the caller must validate semantic edits.
    """
    import os,tempfile
    if block_size<512 or block_size>65536 or block_size&(block_size-1):
        raise PdbError('Invalid block size')
    if len(streams)>1000000:raise PdbError('Too many streams')
    sizes=[]
    for item in streams:
        if item is None:sizes.append(0xffffffff)
        elif isinstance(item,StreamSource):sizes.append(item.size)
        elif isinstance(item,(bytes,bytearray,memoryview)):sizes.append(len(item))
        else:raise PdbError('Stream must be bytes or StreamSource')
    if any(size>0xfffffffe for size in sizes if size!=0xffffffff):
        raise PdbError('MSF stream length exceeds supported 32-bit size')
    pages_per=[0 if s==0xffffffff else (s+block_size-1)//block_size for s in sizes]
    directory_len=4+4*len(sizes)+4*sum(pages_per)
    dir_pages=(directory_len+block_size-1)//block_size
    map_pages=(dir_pages*4+block_size-1)//block_size
    if map_pages+3>=block_size:
        raise PdbError('Large MSF directory map requires multilevel handling')
    def reserved(i):return i==0 or i%block_size in (1,2)
    blockmap_indices=list(range(3,3+map_pages))
    if any(reserved(i) for i in blockmap_indices):raise PdbError('MSF directory map overlaps reserved blocks')
    next_block=3+map_pages
    def take(count):
        nonlocal next_block
        result=[]
        while len(result)<count:
            if not reserved(next_block):result.append(next_block)
            next_block+=1
        return result
    directory_indices=take(dir_pages)
    stream_pages=[take(n) for n in pages_per]
    block_count=next_block
    if block_count>=2**32:raise PdbError('MSF exceeds supported block count')
    directory=bytearray(struct.pack('<I',len(streams)))
    if sizes:directory.extend(struct.pack('<%dI'%len(sizes),*sizes))
    for pages in stream_pages:
        if pages:directory.extend(struct.pack('<%dI'%len(pages),*pages))
    if len(directory)!=directory_len:raise PdbError('MSF directory mismatch')
    map_payload=struct.pack('<%dI'%dir_pages,*directory_indices) if dir_pages else b''
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.msf-candidate-',suffix='.tmp',dir=output.parent)
    try:
        with os.fdopen(fd,'w+b') as f:
            f.truncate(block_count*block_size)
            f.seek(0);f.write(MAGIC)
            f.seek(32);f.write(struct.pack('<6I',block_size,1,block_count,directory_len,0,blockmap_indices[0]))
            for fpm_page in range(1,block_count,block_size):
                bitmap=bytearray(block_size)
                for bit in range(max(0,block_count-(fpm_page-1)),block_size*8):
                    bitmap[bit//8]|=1<<(bit%8)
                for page in (fpm_page,fpm_page+1):
                    if page<block_count:
                        f.seek(page*block_size);f.write(bitmap)
            def write_pages(pages,source):
                index=0;current=bytearray();written=0
                def parts():
                    if isinstance(source,StreamSource):yield from source.chunks()
                    else:yield source
                for piece in parts():
                    if not isinstance(piece,(bytes,bytearray,memoryview)):
                        raise PdbError('Stream chunk must be bytes')
                    written+=len(piece)
                    if written>len(pages)*block_size:raise PdbError('MSF source exceeds allocated stream blocks')
                    view=memoryview(piece)
                    at=0
                    while at<len(view):
                        portion=min(block_size-len(current),len(view)-at)
                        current.extend(view[at:at+portion]);at+=portion
                        if len(current)==block_size:
                            f.seek(pages[index]*block_size);f.write(current)
                            current.clear();index+=1
                if current:
                    if index>=len(pages):raise PdbError('MSF payload overrun')
                    f.seek(pages[index]*block_size);f.write(current)
                return written
            if write_pages(directory_indices,directory)!=len(directory):raise PdbError('Directory copy failed')
            if write_pages(blockmap_indices,map_payload)!=len(map_payload):raise PdbError('Block map copy failed')
            for size,item,pages in zip(sizes,streams,stream_pages):
                if item is not None and write_pages(pages,item)!=size:
                    raise PdbError('MSF stream source size mismatch')
            f.flush();os.fsync(f.fileno())
        os.replace(tmp,output)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return output

def clone_with_replacements(source, output, replacements=None):
    """Stream untouched logical streams from source without copying them into RAM.

    Replacement streams are raw byte payloads/StreamSource values; all CodeView
    linkages must still be consistent and independently validated by caller.
    """
    replacements=dict(replacements or {})
    if Path(source).resolve()==Path(output).resolve():
        raise PdbError('Refusing to overwrite source PDB; choose a candidate output path')
    with MSF(source) as db:
        if any(type(i) is not int or i<0 or i>=len(db.streams) for i in replacements):
            raise PdbError('Invalid replacement stream index')
        streams=[]
        for i in range(len(db.streams)):
            if i in replacements:streams.append(replacements[i])
            elif db.stream_size(i) is None:streams.append(None)
            else:streams.append(StreamSource(db.stream_size(i),lambda i=i:db.iter_stream_chunks(i)))
        return rebuild(streams,output,db.block_size)
