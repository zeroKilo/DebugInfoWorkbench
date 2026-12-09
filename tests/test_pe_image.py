"""Synthetic, project-neutral, read-only AMD64 PE image reconciliation tests."""
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from workbench.pe import PE, compare_images
from workbench.errors import WorkbenchError


def make_pe(path, *, image_base=0x140000000, raw_shift=0, code_change=False,
            reloc=True, imports=True, raw_text=0x1000, text_virtual=0x2000):
    """Create a reproducible disk PE; never execute it."""
    headers=0x400
    shift=raw_shift
    section_data=[('.text',0x1000,text_virtual,raw_text,0x400+shift,0x60000020),
                  ('.idata',0x4000,0x400,0x400,0x1400+shift,0xC0000040),
                  ('.reloc',0x5000,0x200,0x200,0x1800+shift,0x42000040)]
    b=bytearray(0x1a00+shift)
    b[:2]=b'MZ';struct.pack_into('<I',b,0x3c,0x80);b[0x80:0x84]=b'PE\0\0'
    struct.pack_into('<HHIIIHH',b,0x84,0x8664,3,0,0,0,0xf0,0x22)
    opt=0x98
    struct.pack_into('<H',b,opt,0x20b)
    struct.pack_into('<I',b,opt+16,0x1000)
    struct.pack_into('<Q',b,opt+24,image_base)
    struct.pack_into('<II',b,opt+32,0x1000,0x200)
    struct.pack_into('<II',b,opt+56,0x6000,headers)
    struct.pack_into('<H',b,opt+68,3)
    struct.pack_into('<I',b,opt+108,16)
    def directory(index,rva,size):struct.pack_into('<II',b,opt+112+8*index,rva,size)
    if imports:directory(1,0x4000,40)
    if reloc:directory(5,0x5000,12)
    for n,(name,rva,vsize,rsize,off,flags) in enumerate(section_data):
        p=opt+0xf0+n*40
        b[p:p+8]=name.encode().ljust(8,b'\0')
        struct.pack_into('<IIII',b,p+8,vsize,rva,rsize,off)
        struct.pack_into('<I',b,p+36,flags)
    text=0x400+shift
    b[text:text+raw_text]=b'\x90'*raw_text
    struct.pack_into('<Q',b,text+0x10,image_base+0x1234)
    struct.pack_into('<Q',b,text+0x40,image_base+0x1300)
    b[text+0x50]=0xCC if code_change else 0x90
    ip=0x1400+shift
    if imports:
        struct.pack_into('<IIIII',b,ip,0x40c0,0,0,0x4080,0x40e0)
        b[ip+0x80:ip+0x8d]=b'EXAMPLE.dll\0\0'
        struct.pack_into('<H',b,ip+0xa0,7)
        b[ip+0xa2:ip+0xa8]=b'Hello\0'
        for loc in (0xc0,0xe0):
            struct.pack_into('<QQQ',b,ip+loc,0x40a0,0x8000000000000003,0)
    rp=0x1800+shift
    if reloc:struct.pack_into('<IIHH',b,rp,0x1000,12,0xa010,0)
    Path(path).write_bytes(b)
    return b


class PEImageTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name)
        self.a=self.root/'left.exe';self.b=self.root/'right.exe'
        make_pe(self.a)
        make_pe(self.b,image_base=0x150000000,raw_shift=0x400,code_change=True)
        self.left=PE(self.a);self.right=PE(self.b)

    def test_metadata_and_rva_mapping(self):
        a,b=self.left,self.right
        self.assertEqual(a.pe_kind,'PE32+')
        self.assertEqual(a.entry_point_rva,0x1000)
        self.assertEqual(a.subsystem,3)
        self.assertEqual(a.size_of_headers,0x400)
        self.assertEqual(a.sections[0]['characteristics'],0x60000020)
        self.assertEqual(a.rva_to_offset(0x1000),0x400)
        self.assertEqual(b.rva_to_offset(0x1000),0x800)
        self.assertEqual(a.va_to_rva(a.image_base+0x1500),0x1500)
        self.assertEqual(a.read_rva(0x1000,8)['data'],b.read_rva(0x1000,8)['data'])
        dirs=a.directory_inventory()
        self.assertEqual(dirs[1]['status'],'file_backed')
        self.assertEqual(dirs[5]['name'],'base_relocation')

    def test_mapped_raw_tails_and_headers(self):
        a=self.left
        run=a.read_rva(0x1ff0,0x30)
        self.assertEqual([x['status'] for x in run['runs']],['file_backed','virtual_zero_fill'])
        self.assertEqual(run['data'][:16],b'\x90'*16)
        self.assertEqual(run['data'][16:],bytes(32))
        raw=a.read_rva(0x1ff0,0x30,view='raw')
        self.assertIsNone(raw['data'])
        self.assertEqual(raw['runs'][1]['status'],'unmapped')
        self.assertEqual(a.read_rva(0x80,4)['data'],b'PE\0\0')
        self.assertEqual(a.read_rva(0x900,8)['runs'][0]['status'],'unmapped')

    def test_relocations_and_imports(self):
        sites=list(self.left.iter_base_relocations())
        self.assertEqual([(x['type_name'],x['site_rva']) for x in sites],
                         [('DIR64',0x1010),('ABSOLUTE',0x1000)])
        imports=list(self.left.iter_imports())
        self.assertEqual(len(imports),2)
        self.assertEqual((imports[0]['dll'],imports[0]['name'],imports[0]['hint']),('EXAMPLE.dll','Hello',7))
        self.assertEqual((imports[1]['kind'],imports[1]['ordinal']),('ordinal',3))
        self.assertEqual(imports[0]['iat_rva'],0x40e0)

    def test_relocation_comparison_counts_and_provenance(self):
        before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.a,self.b)}
        report=compare_images(self.left,self.right,start_rva=0x1000,size=0x1000,
                              normalize_relocations=True,max_regions=50,chunk_size=67)
        self.assertEqual(report['counts']['relocation_adjusted_equal'],8)
        self.assertEqual(report['counts']['held_ambiguous'],8)
        self.assertEqual(report['counts']['raw_different'],1)
        self.assertEqual(sum(report['counts'].values()),0x1000)
        self.assertEqual(report,compare_images(self.a,self.b,start_rva=0x1000,size=0x1000,
                                               normalize_relocations=True,max_regions=50,chunk_size=67))
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.a,self.b)})

    def test_comparison_without_relocation_evidence(self):
        report=compare_images(self.a,self.b,start_rva=0x1000,size=0x100,
                              normalize_relocations=False)
        self.assertEqual(report['counts']['relocation_adjusted_equal'],0)
        self.assertGreater(report['counts']['raw_different'],0)
        same=compare_images(self.a,self.a,start_rva=0x1000,size=0x50)
        self.assertEqual(same['counts']['raw_equal'],0x50)

    def test_directory_and_relocation_malformed(self):
        b=bytearray(self.a.read_bytes())
        struct.pack_into('<H',b,0x1800+8,0x3010) # unsupported kind
        p=self.root/'bad-reloc.exe';p.write_bytes(b)
        with self.assertRaisesRegex(WorkbenchError,'Unsupported AMD64 relocation'):
            list(PE(p).iter_base_relocations())
        report=compare_images(self.a,p,start_rva=0x1000,size=0x80,normalize_relocations=True)
        self.assertEqual(len(report['relocation_evidence']['holds']),1)
        b=bytearray(self.a.read_bytes());struct.pack_into('<I',b,0x1800+4,1024)
        p.write_bytes(b)
        with self.assertRaisesRegex(WorkbenchError,'Invalid relocation block'):
            list(PE(p).iter_base_relocations())

    def test_malformed_import(self):
        b=bytearray(self.a.read_bytes());struct.pack_into('<I',b,0x1400+12,0)
        p=self.root/'bad-import.exe';p.write_bytes(b)
        with self.assertRaisesRegex(WorkbenchError,'Invalid import descriptor'):
            list(PE(p).iter_imports())
        b=bytearray(self.a.read_bytes());struct.pack_into('<Q',b,0x1400+0xc0,0x7000000000)
        p.write_bytes(b)
        with self.assertRaisesRegex(WorkbenchError,'Unsupported bound import'):
            list(PE(p).iter_imports())

    def test_overlap_truncation_and_unmapped(self):
        b=bytearray(self.a.read_bytes());second_section=0x98+0xf0+40
        struct.pack_into('<I',b,second_section+12,0x1800)
        p=self.root/'overlap.exe';p.write_bytes(b)
        result=PE(p).read_rva(0x1800,16)
        self.assertIsNone(result['data'])
        self.assertEqual(result['runs'][0]['status'],'overlap_ambiguous')
        short=self.root/'short.exe';short.write_bytes(self.a.read_bytes()[:0x1420])
        self.assertEqual(PE(short).read_rva(0x4050,16)['runs'][0]['status'],'truncated')

    def test_overflow_and_bounded_read(self):
        with self.assertRaises(WorkbenchError):self.left.read_rva(0xfffffff0,64)
        with self.assertRaises(WorkbenchError):self.left.read_rva(0x1000,17<<20)
        with self.assertRaises(WorkbenchError):compare_images(self.a,self.b,chunk_size=2)

    def test_chunk_independent_evidence_and_section_totals(self):
        reports=[compare_images(self.a,self.b,start_rva=0x1000,size=0x100,
                                normalize_relocations=True,chunk_size=x)
                 for x in (8,16,19,67,256)]
        for report in reports:
            self.assertEqual(report['counts'],reports[0]['counts'])
            self.assertEqual(sum(report['counts'].values()),report['size'])
            self.assertEqual(sum(sum(c.values()) for c in report['section_counts'].values()),report['size'])

    def test_missing_relocation_is_hold_not_certified_match(self):
        p=self.root/'no-relocs.exe'
        make_pe(p,image_base=0x150000000,raw_shift=0x400,reloc=False)
        r=compare_images(self.a,p,start_rva=0x1000,size=0x100,normalize_relocations=True)
        self.assertEqual(r['counts']['relocation_adjusted_equal'],0)
        self.assertGreaterEqual(r['counts']['held_ambiguous'],8)
        self.assertTrue(any(h['reason']=='base_relocation_directory_absent'
                            for h in r['relocation_evidence']['holds']))

    def test_overlapping_raw_sections_and_invalid_directory(self):
        b=bytearray(self.a.read_bytes())
        struct.pack_into('<I',b,0x98+0xf0+40+20,0x500)
        p=self.root/'overlapping-raw.exe';p.write_bytes(b)
        self.assertEqual(PE(p).read_rva(0x1100,8)['runs'][0]['status'],'overlap_ambiguous')
        b=bytearray(self.a.read_bytes())
        struct.pack_into('<II',b,0x98+112+5*8,0x5000,0xfffffff0)
        p.write_bytes(b)
        statuses=PE(p).directory_inventory()
        self.assertEqual(statuses[5]['status'],'overflow')
        with self.assertRaises(WorkbenchError):list(PE(p).iter_base_relocations())

    def test_python_pe_inventory_and_comparison(self):
        # CLI has only three positional args; PE operations are Python APIs.
        inventory=self.left.directory_inventory()
        self.assertEqual(inventory[5]['name'],'base_relocation')
        report=compare_images(self.a,self.b,start_rva=0x1000,size=0x100,
                              normalize_relocations=True)
        self.assertEqual(report['counts']['relocation_adjusted_equal'],8)
        self.assertEqual(report['counts']['held_ambiguous'],8)

    def test_stream_large_synthetic_region(self):
        # A 4 MiB file-backed section with independently placed later sections.
        left=self.root/'large-left.exe';right=self.root/'large-right.exe'
        for p in (left,right):
            make_pe(p,imports=False,reloc=False)
            src=p.read_bytes();data=bytearray(0x403000)
            data[:0x400]=src[:0x400]
            data[0x400:0x400+0x400000]=b'\x90'*0x400000
            data[0x400:0x1400]=src[0x400:0x1400]
            struct.pack_into('<I',data,0x98+56,0x403000)
            struct.pack_into('<II',data,0x98+0xf0+8,0x400000,0x1000)
            struct.pack_into('<II',data,0x98+0xf0+16,0x400000,0x400)
            struct.pack_into('<I',data,0x98+0xf0+40+12,0x401000)
            struct.pack_into('<I',data,0x98+0xf0+40+20,0x400400)
            struct.pack_into('<I',data,0x98+0xf0+80+12,0x402000)
            struct.pack_into('<I',data,0x98+0xf0+80+20,0x400800)
            p.write_bytes(data)
        result=compare_images(left,right,start_rva=0x1000,size=0x400000,
                              max_regions=4,chunk_size=8192)
        self.assertEqual(result['counts']['raw_equal'],0x400000)
        self.assertEqual(result['omitted_regions'],0)



if __name__=='__main__':unittest.main()
