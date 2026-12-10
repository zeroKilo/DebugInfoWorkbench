"""Output-only SQLite evidence journal with buffered, deterministic bulk writes.

Status is evidence, not automatic PDB certification. Full mode remains the
backwards-compatible default. Sparse mode keeps selected statuses/evidence,
referencing source records instead of duplicating full source inventories.
"""
import sqlite3
from pathlib import Path
from .errors import WorkbenchError
from .util import json_bytes

STATUSES={'PROPOSED','REVIEW_READY','HELD','VERIFIED_STATIC','CERTIFIED','REJECTED'}
_ENTITY_SQL='''INSERT INTO entities VALUES (?,?,?,?,?,?)
 ON CONFLICT(entity_kind,entity_id,source_sha256) DO UPDATE SET
 status=excluded.status, reason_json=excluded.reason_json, signature_json=excluded.signature_json'''
_EVIDENCE_SQL='''INSERT INTO evidence VALUES (?,?,?,?,?,?)
 ON CONFLICT(entity_kind,entity_id,source_sha256,evidence_kind,evidence_ref) DO UPDATE SET
 details_json=excluded.details_json'''
_DEPENDENCY_SQL='''INSERT OR REPLACE INTO dependencies VALUES (?,?,?,?,?,?)'''

class Journal:
    def __init__(self,path,*,source_sha256,read_only=False,mode='full',
                 include_statuses=('REVIEW_READY','VERIFIED_STATIC'),batch_size=2000,vacuum=True):
        if read_only:raise WorkbenchError('Output journal does not support read-only mode')
        if mode not in ('full','sparse'):raise WorkbenchError('Unknown journal mode: '+str(mode))
        if type(batch_size) is not int or batch_size<1:raise WorkbenchError('Invalid journal batch_size')
        statuses=set(include_statuses)
        if not statuses<=STATUSES:raise WorkbenchError('Unknown sparse status: '+repr(statuses-STATUSES))
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self.connection=sqlite3.connect(self.path)
        self.connection.execute('PRAGMA foreign_keys=ON')
        self.connection.executescript('''CREATE TABLE IF NOT EXISTS entities (
            entity_kind TEXT NOT NULL,entity_id TEXT NOT NULL,source_sha256 TEXT NOT NULL,
            status TEXT NOT NULL,reason_json TEXT NOT NULL,signature_json TEXT NOT NULL,
            PRIMARY KEY(entity_kind,entity_id,source_sha256));
          CREATE TABLE IF NOT EXISTS evidence (
            entity_kind TEXT NOT NULL,entity_id TEXT NOT NULL,source_sha256 TEXT NOT NULL,
            evidence_kind TEXT NOT NULL,evidence_ref TEXT NOT NULL,details_json TEXT NOT NULL,
            PRIMARY KEY(entity_kind,entity_id,source_sha256,evidence_kind,evidence_ref));
          CREATE TABLE IF NOT EXISTS dependencies (
            entity_kind TEXT NOT NULL,entity_id TEXT NOT NULL,source_sha256 TEXT NOT NULL,
            dependency_kind TEXT NOT NULL,dependency_id TEXT NOT NULL,requirement TEXT NOT NULL,
            PRIMARY KEY(entity_kind,entity_id,source_sha256,dependency_kind,dependency_id));''')
        self.source_sha256=source_sha256;self.mode=mode;self.include_statuses=statuses
        self.batch_size=batch_size;self.vacuum=vacuum
        self._pending={'entities':[],'evidence':[],'dependencies':[]}
        self._tracked=set();self._closed=False
        self.examined=0;self.saved=0

    def _add(self,table,row):
        batch=self._pending[table];batch.append(row)
        if len(batch)>=self.batch_size:self.flush()

    def flush(self):
        if self._closed:raise WorkbenchError('Journal closed')
        for table,sql in (('entities',_ENTITY_SQL),('evidence',_EVIDENCE_SQL),('dependencies',_DEPENDENCY_SQL)):
            batch=self._pending[table]
            if batch:
                self.connection.executemany(sql,batch)
                batch.clear()

    def record(self,kind,identifier,status,*,reasons=(),signature=None,force=False):
        if self._closed:raise WorkbenchError('Journal closed')
        if status not in STATUSES:raise WorkbenchError('Unknown certification status: '+str(status))
        if status=='CERTIFIED':
            raise WorkbenchError('CERTIFIED requires separately implemented independent admission gate; use VERIFIED_STATIC for checked evidence')
        self.examined+=1
        key=(str(kind),str(identifier))
        if self.mode=='sparse' and status not in self.include_statuses and not force:return False
        self._tracked.add(key);self.saved+=1
        self._add('entities',(*key,self.source_sha256,status,json_bytes(sorted(set(reasons))).decode(),json_bytes(signature or {}).decode()))
        return True

    def evidence(self,kind,identifier,evidence_kind,evidence_ref,details=None):
        key=(str(kind),str(identifier))
        if self.mode=='sparse' and key not in self._tracked:return False
        self._add('evidence',(*key,self.source_sha256,str(evidence_kind),str(evidence_ref),json_bytes(details or {}).decode()))
        return True

    def dependency(self,kind,identifier,dependency_kind,dependency_id,requirement='complete'):
        key=(str(kind),str(identifier))
        if self.mode=='sparse' and key not in self._tracked:return False
        self._add('dependencies',(*key,self.source_sha256,str(dependency_kind),str(dependency_id),str(requirement)))
        return True

    def counts(self):
        self.flush()
        return {row[0]:row[1] for row in self.connection.execute('SELECT status,COUNT(*) FROM entities GROUP BY status ORDER BY status')}

    def close(self,commit=True):
        if self._closed:return
        try:
            if commit:
                self.flush();self.connection.commit()
                if self.vacuum:self.connection.execute('VACUUM')
            else:
                for batch in self._pending.values():batch.clear()
                self.connection.rollback()
        finally:
            self.connection.close();self._closed=True

    def __enter__(self):return self

    def __exit__(self,exc_type, *_):self.close(commit=exc_type is None)
