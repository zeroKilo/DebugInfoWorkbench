"""Staged fresh TPI-only authoring; no PDB hash-stream modifications."""
import unittest
from workbench import fresh,editing,codeview,types,procedures
from workbench.errors import PdbError

class FreshTypeGraphTests(unittest.TestCase):
    def test_deterministic_standalone_graph_with_cycle_forward_and_method(self):
        def build():
            g=fresh.FreshTypeGraph()
            n=g.reserve('Node')
            pointer=g.pointer('Node')
            g.define('Node',8,[editing.Field('Next',pointer,0)])
            g.define('Other',8,[editing.Field('Value','uint64',0)])
            g.enum('Flags',[('A',1),('B',2)],underlying='uint16')
            m=g.procedure('uint32',['uint8',pointer],owner='Node',this_const=True,evidence=['verified:fixture'])
            return g,g.build(),n,m
        graph,result,n,m=build()
        self.assertEqual(result.tpi_bytes,build()[1].tpi_bytes)
        self.assertEqual(result.indices['Node'],n)
        self.assertEqual(result.forward_only,())
        self.assertTrue(result.candidate_only)
        parsed=codeview.parse_tpi(result.tpi_bytes)
        idx=types.TypeIndex(parsed['records'])
        node=idx.find('Node')[0]
        self.assertFalse(node.forward)
        self.assertEqual(node.size,8)
        members,ok=idx.members(node)
        self.assertTrue(ok)
        self.assertEqual(len(members),1)
        proto=procedures.decode_type(m,{r.index:r for r in parsed['records']})
        self.assertTrue(proto.member)
        self.assertEqual(len(proto.parameters),2)

    def test_pointer_forward_remains_incomplete_and_by_value_rejected(self):
        g=fresh.FreshTypeGraph()
        g.reserve('Unfinished')
        pointer=g.pointer('Unfinished')
        g.define('Owner',8,[editing.Field('Pointer',pointer,0)])
        with self.assertRaisesRegex(PdbError,'incomplete|complete'):
            g.define('Illegal',8,[editing.Field('Inline','Unfinished',0)])
        result=g.build()
        self.assertEqual(result.forward_only,('Unfinished',))
        self.assertEqual(result.indices['Unfinished'],0x1000)

    def test_reject_unsupported_union_and_kind_mismatch(self):
        g=fresh.FreshTypeGraph()
        g.reserve('Pending',kind='class')
        with self.assertRaisesRegex(PdbError,'kind'):
            g.define('Pending',8,kind='struct',allow_gaps=True)
        with self.assertRaisesRegex(PdbError,'Union'):
            g.define('UnionThing',8,kind='union',allow_gaps=True)

if __name__=='__main__':unittest.main()
