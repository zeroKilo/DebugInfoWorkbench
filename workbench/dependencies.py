"""Generic directed dependencies: A -> B means A depends upon B."""
from collections import deque
import heapq

def _dependency_order(edges, *, lexical=True):
    """Return dependency-first order and sorted blocked nodes for a closed graph.

    FIFO and lexical tie-breaking preserve each consumer's established order.
    Edge meaning is supplied by the caller (e.g. storage, not pointer references).
    """
    reverse = {node: [] for node in edges}
    pending = {node: len(deps) for node, deps in edges.items()}
    for node in sorted(edges):
        for dep in edges[node]:
            reverse[dep].append(node)
    roots = sorted(node for node, count in pending.items() if not count)
    ready = roots if lexical else deque(roots)
    order = []
    while ready:
        node = heapq.heappop(ready) if lexical else ready.popleft()
        order.append(node)
        for owner in reverse[node]:
            pending[owner] -= 1
            if not pending[owner]:
                if lexical:
                    heapq.heappush(ready, owner)
                else:
                    ready.append(owner)
    return order, sorted(node for node, count in pending.items() if count)

def _cycle_witness(edges, blocked):
    """Return a deterministic closed cycle, not merely a downstream blocked node.

    Search only the residual graph after dependency ordering. An iterative DFS
    keeps diagnostics usable even when the cycle is beyond Python's stack depth.
    """
    remaining = set(blocked)
    done = set()
    end = object()
    for root in sorted(remaining):
        if root in done:
            continue
        active = {root: 0}
        frames = [(root, iter(sorted(edges[root] & remaining)))]
        while frames:
            node, children = frames[-1]
            child = next(children, end)
            if child is end:
                frames.pop()
                active.pop(node)
                done.add(node)
            elif child in active:
                return [frame[0] for frame in frames[active[child]:]] + [child]
            elif child not in done:
                active[child] = len(frames)
                frames.append((child, iter(sorted(edges[child] & remaining))))
    return []

def _cycle_description(edges, blocked):
    cycle = _cycle_witness(edges, blocked)
    if not cycle:
        return f'{len(blocked)} blocked nodes; no closed cycle found'
    # Bounded diagnostic even for very long cycles or metadata identifiers.
    shown = [repr(node)[:160] for node in cycle[:8]]
    if len(cycle) > 8:
        shown += ['...', repr(cycle[-1])[:160]]
    return ' -> '.join(shown) + f' ({len(cycle)-1} cycle edges; {len(blocked)} blocked nodes)'

class Graph:
    def __init__(self,edges=()):
        self.edges={};self.reverse={}
        for a,b in edges:self.add(a,b)

    def add(self,a,b):
        self.edges.setdefault(a,set()).add(b)
        self.edges.setdefault(b,set())
        self.reverse.setdefault(b,set()).add(a)
        self.reverse.setdefault(a,set())

    def _walk(self,seeds,graph):
        seen=set();stack=list(seeds)
        while stack:
            node=stack.pop()
            if node in seen:continue
            seen.add(node);stack.extend(graph.get(node,set())-seen)
        return seen

    def dependencies(self,node):return self._walk(self.edges.get(node,()),self.edges)-{node}

    def dependents(self,node):return self._walk(self.reverse.get(node,()),self.reverse)-{node}

    def unresolved(self,complete):
        """Find missing *transitive* dependencies of complete nodes.

        Traverse from whichever side has fewer roots: known-complete owners or
        missing targets. Reverse walks avoid repeatedly exploring the same long
        shared chain when only a few dependencies are missing. Cycles are safe.
        """
        complete=set(complete) & set(self.edges)
        missing=set(self.edges)-complete
        if not complete or not missing:return {}
        result={}
        if len(missing)<=len(complete):
            for target in missing:
                for owner in self._walk((target,),self.reverse) & complete:
                    result.setdefault(owner,set()).add(target)
        else:
            for owner in complete:
                gaps=self._walk(self.edges.get(owner,()),self.edges)-complete
                if gaps:result[owner]=gaps
        return {node:sorted(gaps) for node,gaps in result.items()}

    def components(self):
        """Deterministic iterative Tarjan SCCs, in dependency-first order."""
        indices = {}; low = {}; stack = []; onstack = set(); result = []

        def enter(node):
            indices[node] = low[node] = len(indices)
            stack.append(node)
            onstack.add(node)
            return node, iter(sorted(self.edges[node]))

        end = object()
        for root in sorted(self.edges):
            if root in indices:
                continue
            frames = [enter(root)]
            while frames:
                node, children = frames[-1]
                child = next(children, end)
                if child is not end:
                    if child not in indices:
                        frames.append(enter(child))
                    elif child in onstack:
                        low[node] = min(low[node], indices[child])
                    continue
                frames.pop()
                if low[node] == indices[node]:
                    component = []
                    while True:
                        item = stack.pop()
                        onstack.remove(item)
                        component.append(item)
                        if item == node:
                            break
                    result.append(sorted(component))
                if frames:
                    parent = frames[-1][0]
                    low[parent] = min(low[parent], low[node])
        return result
