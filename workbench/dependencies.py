"""Generic directed dependencies: A -> B means A depends upon B."""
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
            seen.add(node);stack.extend(graph.get(node,())-seen)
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
        index=0;indices={};low={};stack=[];onstack=set();result=[]
        def walk(v):
            nonlocal index
            indices[v]=low[v]=index;index+=1;stack.append(v);onstack.add(v)
            for w in sorted(self.edges[v]):
                if w not in indices:walk(w);low[v]=min(low[v],low[w])
                elif w in onstack:low[v]=min(low[v],indices[w])
            if low[v]==indices[v]:
                component=[]
                while True:
                    w=stack.pop();onstack.remove(w);component.append(w)
                    if w==v:break
                result.append(sorted(component))
        for v in sorted(self.edges):
            if v not in indices:walk(v)
        return result
