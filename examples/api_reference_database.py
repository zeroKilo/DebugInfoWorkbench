"""Read-only research catalog and evidence-aware dependency examples."""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import sqlite3
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context
from workbench.archive import Archive, bundle
from workbench.database import Database, open as database_open
from workbench.errors import WorkbenchError
from workbench.research import Catalog, Dependency, DependencyIndex
from workbench.util import file_sha256


def reject(operation):
    try:
        operation()
    except WorkbenchError:
        return
    raise AssertionError('Expected WorkbenchError')

def fragments():
    text = (REPO / 'doc/api/behavior/Database.md').read_text(encoding='utf-8')
    parts = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        yield name, re.findall(r'```python\n(.*?)\n```', body, re.S)[0]

def create_catalog(source):
    # sqlite3 is used only to create our own synthetic fixture.
    connection = sqlite3.connect(source)
    try:
        connection.executescript('''
            PRAGMA user_version=3;
            CREATE TABLE types(id TEXT PRIMARY KEY, status TEXT, source TEXT);
            CREATE INDEX types_status ON types(status);
            CREATE TABLE deps(owner TEXT, target TEXT, kind TEXT, verified INTEGER, source TEXT);
            CREATE TABLE duplicate_keys(id TEXT);
            INSERT INTO duplicate_keys VALUES ('dup'), ('dup');
        ''')
        connection.executemany('INSERT INTO types VALUES (?,?,?)', [(n,'complete' if n=='Leaf' else 'pending','synthetic') for n in ('Leaf','Mid','Root','Ptr','Held')])
        connection.executemany('INSERT INTO deps VALUES (?,?,?,?,?)', [(a,b,k,v,'synthetic') for a,b,k,v in [('Mid','Leaf','by_value',1),('Root','Mid','by_value',1),('Root','Ptr','pointer',1),('Held','Leaf','by_value',0)]])
        connection.commit()
    finally:
        connection.close()

def main(check_snippets=None, witness_dir=None):
    with TemporaryDirectory() as temp:
        root = Path(temp)
        source = root / 'research.sqlite'
        create_catalog(source)
        pin = file_sha256(source)
        manifest = {'queries': {'by_status': 'SELECT id FROM types WHERE status=? ORDER BY id'}}
        with Database(source) as db, Archive(bundle(root / 'input.zip', [source])) as archive:
            ctx = Context(archive, root / 'stage', root / 'output', root / 'cache')
            with ctx.db.open('research.sqlite') as cached:
                catalog = db.catalog('types', 'id', status='status', provenance='source')
                index = DependencyIndex.from_database(db, 'deps', 'owner', 'target', relationship='kind', verified='verified', source='source')
                reject(lambda: db.query("DELETE FROM types"))
                reject(lambda: db.dependency_graph('deps','owner','target','ORDER BY owner'))
                reject(lambda: DependencyIndex.from_database(db,'deps','owner','missing'))
                cycle = DependencyIndex([Dependency('A','B'),Dependency('B','A')])
                assert cycle.affected({'A'}) == {'A','B'}
                assert cycle.eligible_by_dependencies(set()) == []
                assert index.affected({'unknown'}) == {'unknown'}
                values = dict(globals(), **locals())
                if check_snippets is None:
                    count = 0
                    for name, snippet in fragments():
                        exec(compile(snippet, name, 'exec'), dict(values))
                        count += 1
                    assert count == 31
                else:
                    check_snippets(values)
                cache_key = {'source_sha256':pin,'sql':'SELECT id FROM types WHERE status=? ORDER BY id','parameters':('complete',)}
                assert ctx.cache.get_json('sqlite-query',cache_key) == [{'id':'Leaf'}]
                # Verify a warm cache read independently of executing the SQL again.
                def no_query(*args, **kwargs):
                    raise AssertionError('Warm cache unexpectedly executed SQL')
                cached.query = no_query
                assert cached.cached_query(cache_key['sql'], cache_key['parameters']) == [{'id':'Leaf'}]
                assert file_sha256(cached.path) == pin
        assert file_sha256(source) == pin
        if witness_dir is not None:
            witness_dir = Path(witness_dir)
            witness_dir.mkdir(parents=True, exist_ok=True)
            (witness_dir / source.name).write_bytes(source.read_bytes())
            for path in (root/'cache').glob('*.json'):
                (witness_dir/path.name).write_bytes(path.read_bytes())
        print('31 Database API fragments passed; source unchanged; warm cache verified')


if __name__ == '__main__':
    main(witness_dir=sys.argv[1] if len(sys.argv)>1 else None)
