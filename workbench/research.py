"""Schema-configurable, read-only catalogs and evidence-preserving dependency closure.

No project-specific table names, field names or admission rules are assumed.
Owner -> dependency means the owner needs the dependency for completion.
"""
from dataclasses import dataclass
from .database import _identifier
from .errors import WorkbenchError

class Catalog:
    """Indexed access to arbitrary research tables; caller declares schema explicitly."""
    def __init__(self, db, table, key, *, status=None, provenance=None):
        self.db=db
        self.table=table
        self.key=key
        self.status=status
        self.provenance=provenance
        self.fields={row['name'] for row in db.columns(table)}
        for field in (key,status,provenance):
            if field is not None and field not in self.fields:
                raise WorkbenchError('Column %s missing from %s' % (field,table))
        if table not in db.tables():raise WorkbenchError('Unknown catalog table: '+table)

    def _column(self,field):
        if field not in self.fields:raise WorkbenchError('Unknown catalog column: '+str(field))
        return _identifier(field)

    def get(self,key):
        sql='SELECT * FROM '+_identifier(self.table)+' WHERE '+self._column(self.key)+'=? LIMIT 2'
        rows=self.db.query(sql,(key,))
        if len(rows)>1:raise WorkbenchError('Catalog key is not unique: '+str(key))
        return rows[0] if rows else None

    def iter(self, *, status=None, limit=None):
        sql='SELECT * FROM '+_identifier(self.table)
        args=[]
        if status is not None:
            if self.status is None:raise WorkbenchError('Catalog has no configured status column')
            sql+=' WHERE '+self._column(self.status)+'=?';args.append(status)
        sql+=' ORDER BY '+self._column(self.key)
        if limit is not None:
            if isinstance(limit,bool) or not isinstance(limit,int) or limit<0:raise WorkbenchError('Invalid limit')
            sql+=' LIMIT ?';args.append(limit)
        yield from self.db.iter_rows(sql,tuple(args))

    def counts(self):
        if self.status is None:return {'total':self.db.scalar('SELECT COUNT(*) FROM '+_identifier(self.table))}
        rows=self.db.query('SELECT '+self._column(self.status)+' AS state,COUNT(*) AS n FROM '+_identifier(self.table)+' GROUP BY '+self._column(self.status)+' ORDER BY state')
        return {str(r['state']):r['n'] for r in rows}

    def related(self,table,foreign_key,key,*,order_by=None):
        cols={c['name'] for c in self.db.columns(table)}
        if foreign_key not in cols:raise WorkbenchError('Relationship field missing: '+foreign_key)
        sql='SELECT * FROM '+_identifier(table)+' WHERE '+_identifier(foreign_key)+'=?'
        if order_by:
            if order_by not in cols:raise WorkbenchError('Invalid order column')
            sql+=' ORDER BY '+_identifier(order_by)
        return self.db.query(sql,(key,))

@dataclass(frozen=True)
class Dependency:
    owner: str
    target: str
    relationship: str = 'by_value'
    verified: bool = True
    source: str = ''
    
class DependencyIndex:
    """Incremental impact: only re-evaluate owners reachable from changed targets.

    `require_complete` determines whether a relationship blocks promotion; pointer
    relations normally do not, if a forward declaration is allowed by policy.
    """
    def __init__(self, dependencies=(), *, require_complete=('by_value','base','array_element')):
        self.forward={};self.reverse={};self.require_complete=set(require_complete)
        for dep in dependencies:self.add(dep)

    def add(self,dep):
        if not isinstance(dep,Dependency):raise WorkbenchError('Expected Dependency')
        self.forward.setdefault(dep.owner,[]).append(dep)
        self.forward.setdefault(dep.target,[])
        self.reverse.setdefault(dep.target,set()).add(dep.owner)
        self.reverse.setdefault(dep.owner,set())

    @classmethod
    def from_database(cls,db,table,owner,target,*,relationship=None,verified=None,source=None,require_complete=('by_value','base','array_element')):
        cols={x['name'] for x in db.columns(table)}
        requested=[x for x in (owner,target,relationship,verified,source) if x]
        if not set(requested)<=cols:raise WorkbenchError('Missing dependency columns: '+', '.join(sorted(set(requested)-cols)))
        sel=', '.join(_identifier(x) for x in requested)
        rows=db.iter_rows('SELECT '+sel+' FROM '+_identifier(table)+' ORDER BY '+', '.join(_identifier(x) for x in (owner,target)))
        index=cls(require_complete=require_complete)
        for r in rows:
            if r[owner] is None or r[target] is None:continue
            index.add(Dependency(str(r[owner]),str(r[target]),str(r[relationship]) if relationship else 'by_value',bool(r[verified]) if verified else True,str(r[source] or '') if source else ''))
        return index

    def affected(self,changed):
        seen=set();stack=list(changed)
        while stack:
            item=stack.pop()
            if item in seen:continue
            seen.add(item);stack.extend(self.reverse.get(item,set())-seen)
        return seen

    def blockers(self,owner,complete):
        complete=complete if isinstance(complete,(set,frozenset)) else set(complete)
        blocked=[]
        for d in self.forward.get(owner,()):
            if d.relationship in self.require_complete:
                if not d.verified:blocked.append({'target':d.target,'reason':'UNVERIFIED_DEPENDENCY','relationship':d.relationship,'source':d.source})
                elif d.target not in complete:blocked.append({'target':d.target,'reason':'INCOMPLETE_DEPENDENCY','relationship':d.relationship,'source':d.source})
        return sorted(blocked,key=lambda x:(x['target'],x['reason'],x['relationship']))

    def eligible_by_dependencies(self,complete,*,owners=None,holds=None,include_held=False):
        """Identify dependency-ready owners; NOT semantic or PDB certification.

        Optional holds maps owner IDs to independent semantic/ABI hold reasons.
        Held results are omitted unless include_held=True; then they remain held.
        """
        complete=set(complete)
        owner_set=set(owners) if owners is not None else set(self.forward)
        holds=holds or {}
        out=[]
        for owner in sorted(owner_set & self.forward.keys()):
            if owner in complete:continue
            required=[d for d in self.forward[owner] if d.relationship in self.require_complete]
            if required and not self.blockers(owner,complete):
                reasons=sorted(set(holds.get(owner,())))
                if reasons and not include_held:continue
                out.append({'id':owner,'status':'HELD_OTHER_GATES' if reasons else 'DEPENDENCIES_SATISFIED_ONLY',
                            'required_dependencies':sorted({d.target for d in required}),
                            **({'hold_reasons':reasons} if reasons else {})})
        return out

    def reevaluate(self,changed,previous_complete,proposed_complete=(),*,holds=None):
        """Compute affected candidates; do not certify/promote automatically."""
        prior=set(previous_complete)
        complete=prior|set(proposed_complete)
        holds=holds or {}
        affected=self.affected(changed)
        rows=[]
        for owner in sorted(affected):
            blockers=self.blockers(owner,complete)
            semantic=sorted(set(holds.get(owner,())))
            rows.append({'id':owner,'was_complete':owner in prior,
                         'proposed_complete':owner in complete,
                         'status':'HELD_DEPENDENCY' if blockers else 'HELD_OTHER_GATES' if semantic else 'ELIGIBLE_REVIEW',
                         'blockers':blockers,'hold_reasons':semantic})
        return rows
