"""Deterministic graph semantics and large iterative traversal regression."""
import random

import pytest
from workbench.dependencies import Graph, _dependency_order

@pytest.mark.parametrize('count',[10000,100000])
def test_large_chain_and_cycle(count):
    graph = Graph((i,i-1) for i in range(1,count))
    assert graph.components() == [[i] for i in range(count)]
    assert graph.dependencies(count-1) == set(range(count-1))
    assert graph.dependents(0) == set(range(1,count))
    assert graph.unresolved(range(1,count)) == {i:[0] for i in range(1,count)}
    for lexical in (True,False):
        assert _dependency_order(graph.edges,lexical=lexical) == (list(range(count)),[])
    reverse = Graph((i,i+1) for i in range(count-1))
    assert reverse.components() == [[i] for i in reversed(range(count))]
    graph.add(0,count-1)
    assert graph.components() == [list(range(count))]
    assert _dependency_order(graph.edges) == ([],list(range(count)))

@pytest.mark.parametrize('seed',range(12))
def test_small_scc_against_mutual_reachability(seed):
    rng = random.Random(seed)
    edges = [(i,j) for i in range(18) for j in range(18) if rng.random()<0.12]
    graph = Graph(edges)
    expected = {frozenset({i}|(graph.dependencies(i)&graph.dependents(i))) for i in graph.edges}
    actual = graph.components()
    assert set(map(frozenset,actual)) == expected
    assert actual == Graph(reversed(edges)).components()
    positions = {v:i for i,group in enumerate(actual) for v in group}
    assert all(positions[b]<=positions[a] for a,b in edges)
    complete = {i for i in graph.edges if i%2}
    assert graph.unresolved(complete) == {i:sorted(graph.dependencies(i)-complete) for i in complete if graph.dependencies(i)-complete}

def test_order_tie_breaks_and_blocked_descendants():
    edges = {'a':{'b'},'b':set(),'z':set(),'d':{'e'},'e':{'d'},'f':{'e'}}
    assert _dependency_order(edges) == (['b','a','z'],['d','e','f'])
    assert _dependency_order(edges,lexical=False) == (['b','z','a'],['d','e','f'])
    graph = Graph([('a','b'),('a','c'),('b','d'),('c','d'),('x','x')])
    assert graph.components() == [['d'],['b'],['c'],['a'],['x']]
    assert graph.dependencies('missing') == set()
    assert graph.dependents('missing') == set()
    assert Graph().components() == []
