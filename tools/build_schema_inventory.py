"""Inventory literal Workbench schema IDs and explicit profile registries (no runtime imports)."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PREFIX = re.compile(r'(?:pe_pdb_workbench|workbench)\.[\w.]+(?:v\d+|experimental_\w+)\Z')
# Roles are reviewed classifications, not inferred from a version number.
INPUTS = {
    'pe_pdb_workbench.fresh_metadata': ('PDB base', 'fresh_metadata.preflight', 'fresh_type_plan.build; fresh_pdb_g3.build'),
    'pe_pdb_workbench.fresh_ipi_metadata': ('PDB extensions', 'fresh_ipi_metadata.preflight', 'fresh_pdb_ipi.build'),
    'pe_pdb_workbench.fresh_data_metadata': ('PDB extensions', 'fresh_data_metadata.preflight / preflight_scope_v2', 'fresh_pdb_data.build / build_scope_v2'),
    'pe_pdb_workbench.fresh_parameter_names': ('PDB extensions', 'fresh_parameter_names.preflight', 'fresh_pdb_parameters.build'),
    'pe_pdb_workbench.x86_parameter_names': ('PDB extensions', 'fresh_x86_parameter_names.preflight', 'fresh_x86_symbols.build (parameter_document); fresh_x86_pdb.build'),
    'pe_pdb_workbench.fresh_abi_metadata': ('PDB extensions', 'fresh_abi_metadata._preflight (internal)', 'fresh_abi_metadata.build'),
    'pe_pdb_workbench.fresh_typed_address': ('PDB extensions', 'fresh_typed_address._preflight (internal)', 'fresh_typed_address.build'),
    'pe_pdb_workbench.fresh_combined_abi': ('PDB extensions', 'inline in build; nested validators', 'fresh_combined_abi.build'),
    'workbench.elf_dwarf.fresh_metadata': ('ELF/DWARF', 'elf_dwarf_metadata.preflight', 'elf_dwarf_writer.build'),
    'workbench.elf_dwarf.reconstructed_metadata': ('ELF/DWARF', 'elf_reconstructed_dwarf.preflight', 'elf_reconstructed_dwarf.build'),
    'workbench.elf_recovered_symbols': ('ELF/DWARF', 'elf_recovered_symbols.preflight', 'nested in elf_reconstructed_dwarf.build; no standalone writer'),
    'pe_pdb_workbench.generic_catalog': ('Planning', 'generic_catalog_import.normalize', 'read-only plan; exact fixture adapter separately bounded'),
}
# These IDs label returned records, not incoming generation schemas.
OUTPUTS = {
 'workbench.aslr_address_validation.v1', 'pe_pdb_workbench.integrated_capabilities.v1',
 'pe_pdb_workbench.producer_capabilities.v1','pe_pdb_workbench.complete_to_forward_impact.v1',
 'pe_pdb_workbench.disposable_same_size_forward.v1','workbench.elf_dwarf.native_catalog.v1',
 'workbench.elf_dwarf.program_catalog.v1','workbench.elf_dwarf.physical_graph.v1',
 'pe_pdb_workbench.combined_abi_catalog.v1','pe_pdb_workbench.fresh_metadata_preflight.v1',
 'pe_pdb_workbench.fresh_pdb_g3.v1','pe_pdb_workbench.fresh_tpi_plan.v1',
 'pe_pdb_workbench.typed_address_catalog.v1','pe_pdb_workbench.generic_candidate_host.v1',
 'pe_pdb_workbench.generic_catalog_plan.v1','pe_pdb_workbench.generic_dependency_impact.v1',
 'pe_pdb_workbench.generic_edit_plan.v1','pe_pdb_workbench.gw_r03_indexed_ipi_forward.v1',
 'pe_pdb_workbench.generic_producer_profiles.v1','workbench.layout_audit.v1',
 'pe_pdb_workbench.readonly_producer_module_reference_compat.v1','pe_pdb_workbench.public_symbol_counts.v1',
 'pe_pdb_workbench.procedure_identity_reconciliation.v1','pe_pdb_workbench.partial_producer_v1',
 'pe_pdb_workbench.public_append_preflight.v1','workbench.reference_transaction_preconditions.v1',
 'workbench.resource_envelope.v1','workbench.seed_audit.v1','pe_pdb_workbench.type_record_views.v1',
}

def constants(tree):
    return {n.targets[0].id:n.value.value for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str)}

def inventory():
    trees={p.stem:ast.parse(p.read_text(encoding='utf-8')) for p in sorted((ROOT/'workbench').glob('*.py'))}
    found={}; records=[]; pairs={}; features={}
    for mod,tree in trees.items():
        path='workbench/'+mod+'.py'
        for n in ast.walk(tree):
            if isinstance(n,ast.Constant) and isinstance(n.value,str) and PREFIX.fullmatch(n.value):
                found.setdefault(n.value,set()).add((path,n.lineno))
        for n in tree.body:
            if not isinstance(n,ast.ClassDef):continue
            if not any((isinstance(d,ast.Call) and isinstance(d.func,ast.Name) and d.func.id=='dataclass') or (isinstance(d,ast.Name) and d.id=='dataclass') for d in n.decorator_list):continue
            fields=[{'name':f.target.id,'annotation':ast.unparse(f.annotation),'default':ast.unparse(f.value) if f.value is not None else None} for f in n.body if isinstance(f,ast.AnnAssign) and isinstance(f.target,ast.Name)]
            records.append({'name':mod+'.'+n.name,'source':path,'line':n.lineno,'internal':n.name.startswith('_'),'fields':fields})
    # Exact x64 allowed set, not a Cartesian product of constants.
    c=constants(trees['fresh_metadata']);fn=next(n for n in trees['fresh_metadata'].body if isinstance(n,ast.FunctionDef) and n.name=='preflight')
    allowed=next(n.value for n in fn.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='supported')
    for row in allowed.elts:
        a,b=[c[x.id] for x in row.elts];pairs.setdefault(a,[]).append(b)
    for mod,reg in [('elf_dwarf_metadata','_FRESH_SCHEMAS'),('elf_reconstructed_dwarf','_RECONSTRUCTED_SCHEMAS')]:
        c=constants(trees[mod]);node=next(n.value for n in trees[mod].body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id==reg)
        caps=set();fields=set()
        for row in node.args[0].elts:
            a,b=[c[x.id] for x in row.elts[:2]];pairs[a]=[b];caps.update(ast.literal_eval(row.elts[2]));fields.update(ast.literal_eval(row.elts[3]));features[a]={'registry_capabilities':sorted(caps),'registry_fields':sorted(fields)}
    for mod,bindings in {'fresh_ipi_metadata':[('SCHEMA','PROFILE'),('SCHEMA_EXPLICIT_PARTIAL','PROFILE'),('SCHEMA_FORWARD_STATIC','PROFILE')], 'fresh_data_metadata':[('SCHEMA','PROFILE'),('SCHEMA_SCOPE_V2','PROFILE_SCOPE_V2')], 'fresh_parameter_names':[('SCHEMA','PROFILE')], 'fresh_abi_metadata':[('SCHEMA','PROFILE')], 'fresh_typed_address':[('SCHEMA','PROFILE')], 'fresh_combined_abi':[('SCHEMA','PROFILE')], 'elf_recovered_symbols':[('SCHEMA','PROFILE')], 'elf_capacity':[('RECOVERED_SCHEMA','RECOVERED_PROFILE')]}.items():
        c=constants(trees[mod]);
        for a,b in bindings:pairs[c[a]]=[c[b]]
    result=[]
    for ident,locs in sorted(found.items()):
        family=ident.rsplit('.',1)[0]
        if ident in OUTPUTS: role='output';group='Returned records';admission=writer=None
        elif family in INPUTS:role='input';group,admission,writer=INPUTS[family]
        else:raise ValueError('Unclassified literal schema '+ident)
        result.append({'schema':ident,'role':role,'group':group,'profiles':sorted(pairs.get(ident,[])),'profile_declared':ident in pairs,'admission':admission,'writer_or_use':writer,'experimental_identifier':'.experimental_' in ident,'occurrences':[{'source':p,'line':l} for p,l in sorted(locs)],**features.get(ident,{})})
    assert OUTPUTS <= set(found)
    assert set(pairs) <= {r['schema'] for r in result if r['role']=='input'}
    # A fixture index records observed IDs, including nested metadata, not admission.
    fixture_ids=[]
    def walk(v,path):
        if isinstance(v,dict):
            if isinstance(v.get('schema'),str):yield (path,v['schema'],v.get('profile'))
            for k,x in v.items():yield from walk(x,path+'/'+k)
        elif isinstance(v,list):
            for i,x in enumerate(v):yield from walk(x,path+'/'+str(i))
    for p in sorted((ROOT/'tests/fixtures').rglob('*.json')):
        for loc,schema,profile in walk(json.loads(p.read_text()),''):
            fixture_ids.append({'file':p.relative_to(ROOT).as_posix(),'path':loc or '/', 'schema':schema,'profile':profile})
    return {'scope':'Literal versioned Workbench schema identifiers in immediate runtime modules; explicit input profile pairs; top-level annotated dataclasses. Nonversioned mapping shapes and semantic field contracts are tracked separately.', 'runtime_version':ast.literal_eval(next(n.value for n in trees['__init__'].body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='__version__' for t in n.targets))),'schemas':result,'dataclasses':records,'fixture_schema_occurrences':fixture_ids}

def markdown(data):
    rows=data['schemas']; out=['# Schema and record inventory','',f'Source-pinned inventory for runtime {data["runtime_version"]}. This is a navigation map, not a JSON Schema implementation or an admission guarantee. The source validators remain authoritative. Profiles below are exact case-sensitive values. A dash means no top-level profile is declared in this input contract; output labels are not input profiles.','','[Machine-readable inventory](inventory.json) · [Data contract roadmap](CONTRACT_COVERAGE.md)','','## Input schemas','','| Schema | Accepted profile identifier(s) | Admission / dispatch | Source |','| --- | --- | --- | --- |']
    for r in rows:
        if r['role']!='input':continue
        loc=r['occurrences'][0];p=loc['source'];line=loc['line']
        out.append(f"| `{r['schema']}` | "+(' / '.join('`'+x+'`' for x in r['profiles']) or '—')+f" | `{r['admission']}` → `{r['writer_or_use']}` | [source](../../{p}#L{line}) |")
    out+=['','The reconstructed DWARF registry accumulates capability flags and allowed extension-field names. Its field list is not the complete required document shape. Experimental typed-entry, anonymous aggregate and template schemas are opt-in; a later numeric version or an unknown profile cannot be inferred. For data v1 use the unqualified preflight/build entrypoints; for data v2 use the scope-v2 entrypoints. The x86 parameter-name document is an optional argument of the x86 symbol builder, not a general x86 JSON PDB writer.','','## Returned schema labels','','These identify reports, plans, catalogs or transaction results. Do not feed them into fresh-generation validators. A returned report can itself have requirements for later operations; those are documented separately.','','| Label | Definition or occurrence |','| --- | --- |']
    for r in rows:
        if r['role']!='output':continue
        loc=r['occurrences'][0];out.append(f"| `{r['schema']}` | [source](../../{loc['source']}#L{loc['line']}) |")
    out+=['','## Annotated dataclass records','','These are Python record definitions, not necessarily public APIs or serializable inputs. Constructor annotations and defaults are in the JSON inventory. Validators, computed properties and nested contracts require separate review.','','| Record | Annotated fields | Source |','| --- | ---: | --- |']
    for r in data['dataclasses']:out.append(f"| `{r['name']}` | {len(r['fields'])} | [source](../../{r['source']}#L{r['line']}) |")
    return '\n'.join(out)+'\n'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args();data=inventory()
    outputs={'inventory.json':json.dumps(data,indent=2,sort_keys=True,ensure_ascii=False)+'\n','INVENTORY.md':markdown(data)}
    for name,value in outputs.items():
        p=ROOT/'doc/schemas'/name
        if args.check:
            if p.read_text(encoding='utf-8')!=value:raise SystemExit('Schema inventory drift: '+name)
        else:p.write_text(value,encoding='utf-8')
    print(len(data['schemas']), 'schema labels;',sum(r['role']=='input' for r in data['schemas']),'input IDs;',sum(len(r['profiles']) for r in data['schemas']),'profile pairs;',len(data['dataclasses']),'dataclasses')

if __name__=='__main__':main()
