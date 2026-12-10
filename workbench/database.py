"""Readonly SQLite research queries, schema inspection, optional deterministic caching."""
import re
import sqlite3
from pathlib import Path
from .errors import WorkbenchError
from .dependencies import Graph

_IDENT = re.compile(r'^[A-Za-z_][A-Za-z_0-9]*$')

def _identifier(value):
    if not isinstance(value,str) or not _IDENT.fullmatch(value):
        raise WorkbenchError('Invalid SQL identifier: %r' % (value,))
    return '"'+value+'"'

class Database:
    def __init__(self,path,read_only=True,cache=None,source_hash=None):
        if not read_only:
            raise WorkbenchError('Database modification is not implemented')
        self.path=Path(path).resolve()
        if not self.path.is_file():raise WorkbenchError('SQLite database not found: '+str(path))
        self.cache=cache
        self.source_hash=source_hash
        try:
            self.connection=sqlite3.connect(self.path.as_uri()+'?mode=ro', uri=True)
            self.connection.row_factory=sqlite3.Row
            self.connection.execute('PRAGMA query_only=ON')
            self.connection.execute('SELECT name FROM sqlite_master LIMIT 1').fetchall()
        except sqlite3.DatabaseError as e:
            raise WorkbenchError('Could not open read-only SQLite database: '+str(e)) from e

    def close(self):self.connection.close()

    def __enter__(self):return self

    def __exit__(self,*_):self.close()

    def iter_rows(self,sql,parameters=()):
        """Execute trusted read-only SQL with DB-API bound parameters; stream dict rows."""
        try:
            cursor=self.connection.execute(sql,parameters)
            for row in cursor:yield dict(row)
        except sqlite3.Error as e:
            raise WorkbenchError('SQLite query failed: '+str(e)) from e

    def query(self,sql,parameters=()):return list(self.iter_rows(sql,parameters))

    def scalar(self,sql,parameters=(),default=None):
        try:
            row=self.connection.execute(sql,parameters).fetchone()
        except sqlite3.Error as e:
            raise WorkbenchError('SQLite query failed: '+str(e)) from e
        return row[0] if row else default

    def tables(self,include_internal=False):
        rows=self.query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        return [r['name'] for r in rows if include_internal or not r['name'].startswith('sqlite_')]

    def columns(self,table):
        return self.query('PRAGMA table_info('+_identifier(table)+')')

    def indexes(self,table):
        return self.query('PRAGMA index_list('+_identifier(table)+')')

    def schema(self):
        return self.query("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name")

    def user_version(self):return int(self.scalar('PRAGMA user_version'))

    def quick_check(self):return self.scalar('PRAGMA quick_check')

    def assert_schema(self,*,required_tables=(),user_version=None,integrity=True):
        if integrity and self.quick_check()!='ok':
            raise WorkbenchError('SQLite quick_check failed')
        if user_version is not None and self.user_version()!=user_version:
            raise WorkbenchError('Unexpected SQLite user_version')
        missing=set(required_tables)-set(self.tables())
        if missing:raise WorkbenchError('SQLite tables missing: '+', '.join(sorted(missing)))
        return True

    def cached_query(self,sql,parameters=(),namespace='sqlite-query'):
        """Cache small deterministic query results, keyed by source SHA and SQL/parameters."""
        if self.cache is None or not self.source_hash:
            return self.query(sql,parameters)
        key={'source_sha256':self.source_hash,'sql':sql,'parameters':parameters}
        cached=self.cache.get_json(namespace,key)
        if cached is not None:return cached
        result=self.query(sql,parameters)
        self.cache.put_json(namespace,result,key)
        return result

    def catalog(self,table,key,*,status=None,provenance=None):
        """Schema-mapped accessor for any structures/enums/symbols/etc table."""
        from .research import Catalog
        return Catalog(self,table,key,status=status,provenance=provenance)

    def manifest_query(self,manifest,query_name,parameters=()):
        """Run a query from an authenticated source manifest's declared query map."""
        query=manifest.get('queries',{}).get(query_name)
        if not isinstance(query,str) or not query.strip():
            raise WorkbenchError('Source manifest query not found: '+str(query_name))
        return self.query(query,parameters)

    def dependency_graph(self,table,owner_column,dependency_column,where='',parameters=()):
        """Build owner -> dependency edges from explicitly named columns; optional WHERE."""
        cols={c['name'] for c in self.columns(table)}
        if owner_column not in cols or dependency_column not in cols:
            raise WorkbenchError('Dependency column missing from table: '+table)
        if where and not where.lstrip().upper().startswith('WHERE '):
            raise WorkbenchError('Expected explicit WHERE clause')
        q='SELECT '+_identifier(owner_column)+','+_identifier(dependency_column)+' FROM '+_identifier(table)
        if where:q+=' '+where
        g=Graph()
        for row in self.iter_rows(q,parameters):
            a=row[owner_column];b=row[dependency_column]
            if a is not None and b is not None:g.add(str(a),str(b))
        return g

def open(path,read_only=True,cache=None,source_hash=None):
    return Database(path,read_only=read_only,cache=cache,source_hash=source_hash)
