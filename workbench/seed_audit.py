"""Evidence-neutral, deterministic pre-promotion PDB seed candidate audit.

This module never certifies declarations or treats internal parsing as an
independent third-party reader. Importer text compares only observable fields.
"""
import hashlib
import json
import re
from pathlib import Path
from . import pdb,codeview,validation
from .errors import PdbError

UDT_KINDS=(codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_UNION,codeview.LF_INTERFACE)


def _digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for piece in iter(lambda:f.read(1024*1024),b''):h.update(piece)
    return h.hexdigest()


_IDENTIFIER = r'[\w:$?@.<>-]+'


def _ida_tsv_size(value):
    """IDA Local Types Size is displayed in hex, including digit-only cells.

    Do not convert malformed/blank sizes into zero and never use the GUI size
    as external compiler or source evidence.
    """
    value=value.strip().replace(' ', '')
    if not value or value in ('-', '?', 'N/A'):return None
    if value.lower().startswith('0x'):value=value[2:]
    elif value.lower().endswith('h'):value=value[:-1]
    if not value or not re.fullmatch(r'[0-9a-fA-F]+',value):return None
    return int(value,16)


def _import_export(path):
    if path is None:return None,[],{'format':'not_supplied','named_rows':0,'aliases':0,'size_unknown':0}
    content=Path(path).read_text(encoding='utf-8-sig')
    rows={};aliases=set();unknown=0
    lines=content.splitlines()
    header=None
    for i,line in enumerate(lines):
        columns=[part.strip().casefold() for part in line.split('\t')]
        if {'ordinal','name','size','sync','description'}.issubset(set(columns)):
            header={name:columns.index(name) for name in ('ordinal','name','size','sync','description')}
            lines=lines[i+1:];break
    if header is not None:
        for line in lines:
            if not line.strip():continue
            cells=line.split('\t')
            if len(cells)<=max(header.values()):
                unknown+=1;continue
            name=cells[header['name']].strip()
            if not name or name.casefold()=='name':continue
            # Names belong to the Name column. Description is NOT a type name.
            size=_ida_tsv_size(cells[header['size']])
            if size is None:unknown+=1
            else:rows.setdefault(name,set()).add(size)
            desc=cells[header['description']].strip()
            m=re.fullmatch(r'\s*typedef\s+('+_IDENTIFIER+r')\s*;?\s*',desc)
            if m and m.group(1)!=name:aliases.add((m.group(1),name))
        fmt='ida77_local_types_tsv'
    else:
        fmt='type_declaration_text'
        for line in lines:
            match=re.match(r'^\s*(?:struct|class|union|enum)\s+('+_IDENTIFIER+r')\s+(?:size\s*[:=]\s*|\(size\s*=\s*)(0x[\da-fA-F]+|\d+)',line)
            if match:
                name,size=match.group(1),int(match.group(2),0)
                rows.setdefault(name,set()).add(size)
        for a,b in re.findall(r'\btypedef\s+('+_IDENTIFIER+r')\s+('+_IDENTIFIER+r')\s*;',content):
            if a!=b:aliases.add((a,b))
    return ({k:sorted(v) for k,v in sorted(rows.items())},sorted(aliases),
            {'format':fmt,'named_rows':len(rows),'aliases':len(aliases),'size_unknown':unknown})


def _import_rows(path):
    """Backwards-compatible name-to-size inventory helper."""
    return _import_export(path)[0]


def audit_seed_candidate(source_pdb,candidate_pdb,evidence_manifest=None,ida_types_export=None):
    """Generic report, not a release authorization.

    Evidence-manifest statuses are caller claims and remain caller_claimed;
    structural parsing is not independent reader or importer verification.
    """
    if isinstance(evidence_manifest,(str,Path)):
        evidence=json.loads(Path(evidence_manifest).read_text('utf-8'))
    else:evidence=evidence_manifest or {}
    if not isinstance(evidence,dict):raise PdbError('Evidence manifest must be an object')
    claimed=evidence.get('types',{})
    if not isinstance(claimed,dict):raise PdbError('Invalid external type evidence table')
    checks=validation.compare_pdb(source_pdb,candidate_pdb)
    report=validation.check_pdb(candidate_pdb)
    imported,alias_pairs,import_stats=_import_export(ida_types_export)
    aliases=dict((alias_name,source_name) for source_name,alias_name in alias_pairs)
    with pdb.open(source_pdb) as old,pdb.open(candidate_pdb) as new:
        before={r.index:r for r in old.tpi()['records']}
        records=new.tpi()['records'];mapping={r.index:r for r in records}
        types=[];holds=[];complete_udts=0;complete_enums=0
        for rec in records:
            if rec.kind not in UDT_KINDS+(codeview.LF_ENUM,) or rec.forward:continue
            if rec.kind==codeview.LF_ENUM:complete_enums+=1
            else:complete_udts+=1
            existing=before.get(rec.index)
            source_claim=claimed.get(rec.name,{})
            if not isinstance(source_claim,dict):source_claim={}
            fields=[];ok=True
            if rec.field_list:
                fl=mapping.get(rec.field_list)
                if fl is None or fl.kind!=0x1203:ok=False
                else:fields,ok=codeview.parse_fieldlist(fl.payload)
            elif rec.kind!=codeview.LF_ENUM:ok=False
            row={'name':rec.name,'type_index':rec.index,'kind':hex(rec.kind),'size':rec.size,
                 'original_record_identical':existing==rec,'fieldlist_decodable':ok,
                 'field_count':sum(m.kind != codeview.LF_NESTTYPE for m in fields),'statuses':{
                     'structurally_valid':bool(ok),
                     'compiler_geometry_reviewed':False,
                     'source_semantics_reviewed':False,
                     'independent_reader_passed':False,
                     'external_importer_verified':False},
                 'external_claims':{k:source_claim.get(k) for k in ('compiler_geometry_reviewed','source_semantics_reviewed','independent_reader_passed','external_importer_verified') if k in source_claim}}
            if not ok:holds.append({'reason':'unresolved_or_unsupported_fieldlist','index':rec.index,'name':rec.name})
            if imported is not None:
                observed=imported.get(rec.name)
                row['importer']={'observed_sizes':observed,'matched_size':(rec.size in observed if observed is not None and rec.size is not None else None),
                                 'alias_target':aliases.get(rec.name),
                                 'proof_scope':'visible_name_size_only'}
                if observed is not None and rec.size is not None and rec.size not in observed:
                    holds.append({'reason':'imported_size_disagreement','index':rec.index,'name':rec.name})
                if observed is None:holds.append({'reason':'importer_identity_not_tested','index':rec.index,'name':rec.name})
                # A size-only text export cannot prove offsets or enum identity.
                if rec.kind==codeview.LF_ENUM:
                    holds.append({'reason':'enum_importer_identity_unverified','index':rec.index,'name':rec.name})
            types.append(row)
        # Count candidate-only typed procedures separately from public aliases.
        proc_indices=[r.index for r in records if r.kind in (0x1008,0x1009)]
        if old.publics()!=new.publics():holds.append({'reason':'original_public_records_changed'})
        if old.info()['guid_bytes']!=new.info()['guid_bytes'] or old.info()['age']!=new.info()['age']:
            holds.append({'reason':'pdb_identity_changed'})
        distinct_enums={r.name:r for r in records if r.kind==codeview.LF_ENUM and not r.forward and r.name}
        for source_name,alias_name in alias_pairs:
            if source_name in distinct_enums and alias_name in distinct_enums and source_name!=alias_name:
                holds.append({'reason':'distinct_codeview_enums_collapsed_to_importer_typedef',
                              'name':alias_name,'source_name':source_name,
                              'source_index':distinct_enums[source_name].index,
                              'target_index':distinct_enums[alias_name].index})
        if not report['passed']:holds.append({'reason':'structural_parser_checks_failed','errors':report['errors']})
    if not evidence.get('external_importer_verification_evidence'):
        holds.append({'reason':'external_importer_verification_not_supplied'})
    if not evidence.get('independent_reader_evidence'):
        holds.append({'reason':'independent_reader_validation_not_supplied'})
    return {'schema':'workbench.seed_audit.v1','candidate_only':True,'promotion_authorized':False,
            'source_sha256':_digest(source_pdb),'candidate_sha256':_digest(candidate_pdb),
            'changed_streams':checks['changed_streams'],'inventory':{
                'complete_udts_including_helpers_and_templates':complete_udts,
                'complete_enums':complete_enums,'typed_procedure_type_records':len(proc_indices),
                'all_complete_types':len(types)},
            'parser_checks':report,'importer_export':import_stats,'types':types,'holds':sorted(holds,key=lambda x:(x['reason'],x.get('index',-1))),
            'gate':'BLOCKED_EXTERNAL_CERTIFICATION',
            'limitations':['CodeView stream validity is not source ABI proof',
              'GUI text export does not verify all member offsets or enum values',
              'No IDA database, raw MSF external reader, or evidence claims are modified']}


def write_audit(report, json_path, markdown_path=None):
    for target in (json_path,markdown_path):
        if target is not None and Path(target).is_file():
            if _digest(target) in (report.get('source_sha256'),report.get('candidate_sha256')):
                raise PdbError('Audit output must not overwrite source or candidate PDB')
    data=json.dumps(report,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
    Path(json_path).write_text(data,encoding='utf-8')
    if markdown_path:
        counts=report['inventory'];lines=['# Candidate seed audit','',
            '**Status:** %s (not promoted)'%report['gate'],'',
            '- UDTs (all, including helpers): %d'%counts['complete_udts_including_helpers_and_templates'],
            '- Enums: %d'%counts['complete_enums'],
            '- Typed procedure records: %d'%counts['typed_procedure_type_records'],
            '- Holds: %d'%len(report['holds']),'', '## Holds','']
        lines.extend('- '+str(h['reason'])+((' / '+str(h['name'])) if 'name' in h else '') for h in report['holds'])
        Path(markdown_path).write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return json_path
