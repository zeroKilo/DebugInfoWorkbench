"""GW r0.3 Pass06: source-pinned, non-publishing rehearsal host.

The plan is always HELD. No user-supplied profile or plan can authorize a
candidate. A future admitted producer adapter may reuse these exact pin and
independent-differential checks, but this module exposes no publish operation.
"""
from pathlib import Path
import hashlib

from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .generic_edit_plan import EditPlan, _sha
from .util import file_sha256
from .pdb import PDB
from .reference_graph import _raw_rows

SCHEMA = 'pe_pdb_workbench.generic_candidate_host.v1'


def _fail(reason):
    raise PdbError('GENERIC_HOST_' + reason)


class GenericCandidateHost:
    """Immutable plan pin preflight plus internal-only disposable PDB rehearsal."""
    def __init__(self, source, plan, *, pe_path=None, max_source_bytes=256*1024*1024,
                 max_candidate_bytes=256*1024*1024, max_streams=4096):
        self.source = Path(source).resolve(strict=True)
        self.plan = EditPlan.from_dict(plan)
        self.pe_path = Path(pe_path).resolve(strict=True) if pe_path is not None else None
        for name,val,maximum in (('SOURCE',max_source_bytes,1024*1024*1024),
                                  ('CANDIDATE',max_candidate_bytes,1024*1024*1024),
                                  ('STREAMS',max_streams,65536)):
            if type(val) is not int or not 1<=val<=maximum:_fail(name+'_BUDGET_INVALID')
        self.max_source_bytes=max_source_bytes
        self.max_candidate_bytes=max_candidate_bytes
        self.max_streams=max_streams
        self.recheck()

    def recheck(self):
        body = self.plan.to_dict()
        pin = body['source']
        _sha(pin['sha256'],'SOURCE')
        if (self.source.stat().st_size != pin['bytes'] or
                self.source.stat().st_size > self.max_source_bytes or
                file_sha256(self.source) != pin['sha256']):
            _fail('SOURCE_PIN_CHANGED')
        pepin=body.get('pe')
        if (pepin is None)!=(self.pe_path is None):_fail('PE_PIN_PRESENCE_MISMATCH')
        if pepin is not None:
            if (self.pe_path.stat().st_size!=pepin['bytes'] or
                file_sha256(self.pe_path)!=pepin['sha256']):
                _fail('PE_PIN_CHANGED')
        if (body.get('candidate_publication_authorized') is not False or
                body.get('writer_admission') is not False or
                any(x.get('write_admitted') is not False for x in body['operation_gates'])):
            _fail('UNADMITTED_PLAN')
        pins=body['original_record_pins']
        if pins:
            with PDB(self.source) as p:
                all_rows={idx:(kind,hashlib.sha256(raw).hexdigest(),rec.name)
                          for idx,_,kind,raw,rec in _raw_rows(p.msf.read_stream(2),p.tpi())}
            for row in pins:
                found=all_rows.get(row['type_index'])
                if found!=(row['leaf_kind'],row['raw_record_sha256'],row['name']):
                    _fail('TARGET_RECORD_PIN_CHANGED')
        return {'schema':SCHEMA,'status':'HELD_VERIFIED_PREFLIGHT',
                'source_sha256':pin['sha256'],'pe_sha256':pepin['sha256'] if pepin else None,
                'plan_sha256':self.plan.plan_sha256,'original_target_records_verified':len(pins),
                'candidate_publication_authorized':False,'writer_admission':False,
                'explicit_holds':['PHYSICAL_PRODUCER_WRITER_AND_ORACLE_NOT_ADMITTED',
                                  'REHEARSAL_ONLY_NO_PUBLISHED_CANDIDATE']}

    def _stream_diff(self,candidate,allow_streams):
        """Raw MSF stream comparison independent of the caller's serialized leaves."""
        with PDB(self.source) as old, PDB(candidate) as new:
            count=max(len(old.msf.streams),len(new.msf.streams))
            if count>self.max_streams:_fail('STREAM_COUNT_BUDGET')
            changed=[]
            for sid in range(count):
                left=old.msf.read_stream(sid) if sid<len(old.msf.streams) else None
                right=new.msf.read_stream(sid) if sid<len(new.msf.streams) else None
                if left!=right:changed.append(sid)
        if not set(changed).issubset(allow_streams):_fail('STREAM_ALLOWLIST_EXCEEDED')
        return changed

    def rehearse(self, build_candidate, independent_oracle, *, allowed_streams):
        """Internal fixture/adapter rehearsal. No final output; no writer admission.

        Callbacks are trusted in-repository tests/adapters, NOT untrusted task.py
        values or a public PDB/context service. Their semantic oracle is separate
        from the raw stream-difference check. Any failure cleans up the staging file.
        """
        if not callable(build_candidate) or not callable(independent_oracle):
            _fail('CALLBACK_REQUIRED')
        if (type(allowed_streams) not in (tuple,list) or not 1<=len(allowed_streams)<=16 or
                any(type(x) is not int or x<0 or x>=self.max_streams for x in allowed_streams) or
                len(set(allowed_streams))!=len(allowed_streams)):
            _fail('STREAM_ALLOWLIST_INVALID')
        self.recheck()
        import tempfile
        with tempfile.TemporaryDirectory(prefix='.gw06-rehearsal-') as folder:
            # CandidateTransaction uses the same temporary sibling mechanics as
            # existing writers, but publish() is NEVER called in this path.
            placeholder=Path(folder)/'NOT_PUBLISHED.pdb'
            with CandidateTransaction(self.source,placeholder,
                    self.plan.to_dict()['source']['sha256'],prefix='.gw06-') as tx:
                build_candidate(tx.candidate)
                if not tx.candidate.is_file() or tx.candidate.stat().st_size>self.max_candidate_bytes:
                    _fail('CANDIDATE_SIZE_OR_ABSENCE')
                result=independent_oracle(self.source,tx.candidate)
                if type(result) is not dict:
                    _fail('ORACLE_REPORT_INVALID')
                changed=self._stream_diff(tx.candidate,set(allowed_streams))
                actual=file_sha256(tx.candidate)
                if result.get('candidate_sha256')!=actual or result.get('source_sha256')!=self.plan.to_dict()['source']['sha256']:
                    _fail('ORACLE_PIN_MISMATCH')
                if 'changed_logical_streams' in result:
                    oracle_streams=result['changed_logical_streams']
                    if type(oracle_streams) is not list:_fail('ORACLE_STREAM_DIFFERENCE_MISMATCH')
                    oracle_streams=[v['stream'] if type(v) is dict and set(v)>={'stream'} else v
                                    for v in oracle_streams]
                    if oracle_streams!=changed:_fail('ORACLE_STREAM_DIFFERENCE_MISMATCH')
                self.recheck()
                return {'schema':SCHEMA,'status':'VERIFIED_DISPOSABLE_REHEARSAL',
                        'candidate_sha256':actual,'plan_sha256':self.plan.plan_sha256,
                        'changed_logical_streams':changed,'source_unchanged':True,
                        'independent_oracle_called':True,
                        'candidate_publication_authorized':False,
                        'candidate_published':False,'writer_admission':False}
