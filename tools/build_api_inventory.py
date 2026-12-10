"""Build/check a static inventory of the documented Python surface.

Run from the repository root: python tools/build_api_inventory.py --check
No task scripts, runtime modules, or external inputs are executed.
"""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# An explicit documentation scope, not a declaration that all importable helpers
# are stable or qualified for all producers. Class members are inventoried in full.
SERVICES = {
    'Context': ('ctx', 'Context'), 'Files': ('ctx.files', 'Files'),
    'Emitter': ('ctx.emit', 'Output'), 'Report': ('ctx.report', 'Reports'),
    'Progress': ('ctx.progress', 'Progress'), 'Cache': ('ctx.cache', 'Cache'),
    'ELFService': ('ctx.elf', 'ELF-DWARF'), 'PDBService': ('ctx.pdb', 'PDB'),
    'PEService': ('ctx.pe', 'PE'), 'DatabaseService': ('ctx.db', 'Database'),
    'JournalService': ('ctx.journal', 'Journal'),
}
# Explicit direct-import scope. Functions and classes named here are reference
# candidates based on the public guides, examples, core returned objects, and
# source entry points. Other declarations are not silently promoted to APIs.
DIRECT = {
    'archive': ('Files', 'Archive bundle safe_name write_zip'),
    'runner': ('Context', 'run'),
    'context': ('Context', 'Context'),
    'pe': ('PE', 'PE audit_allowed_changes audit_reserved_ranges'),
    'aslr': ('PE', 'validate'),
    'pe_target_profile': ('PE', 'PETargetProfile for_pe'),
    'pdb': ('PDB', 'PDB open edit edit_capabilities assess_namespace_replacement replace_type_namespace'),
    'msf': ('PDB', 'MSF StreamSource rebuild clone_with_replacements'),
    'codeview': ('CodeView', 'Record Public Member numeric_leaf decode_type parse_tpi count_symbols parse_symbols parse_fieldlist parse_methodlist'),
    'types': ('Types', 'TypeIndex'),
    'symbols': ('PDB', 'SymbolIndex'),
    'editing': ('Types', 'Field BitField Reference Base Editor edit'),
    'fresh': ('Types', 'GraphResult FreshTypeGraph'),
    'fresh_x86_types': ('Types', 'X86FreshTypeGraph'),
    'fresh_metadata': ('PDB', 'load_document preflight stamp pe_identity canonical_bytes schemas_since'),
    'fresh_type_plan': ('PDB', 'TypePlan build resolve_lookup'),
    'fresh_ipi_metadata': ('PDB', 'load_document preflight stamp'),
    'fresh_ipi_plan': ('PDB', 'IpiPlan build'),
    'fresh_parameter_names': ('PDB', 'load_document preflight stamp'),
    'fresh_pdb_g3': ('PDB', 'Candidate build'),
    'fresh_pdb_ipi': ('PDB', 'build'),
    'fresh_pdb_parameters': ('PDB', 'build'),
    'fresh_pdb_data': ('PDB', 'build build_scope_v2 verify verify_saved'),
    'fresh_data_metadata': ('PDB', 'stamp preflight preflight_scope_v2'),
    'fresh_abi_metadata': ('PDB', 'load_document stamp build'),
    'fresh_combined_abi': ('PDB', 'load_document stamp build verify_saved'),
    'fresh_typed_address': ('PDB', 'load_document stamp build verify_saved'),
    'fresh_x86_pdb': ('PDB', 'build'),
    'procedures': ('CodeView', 'Prototype DirectProcedure ReferenceType decode_modifier decode_reference decode_type direct_records'),
    'module_symbols': ('CodeView', 'ModuleInfo ProcedureReference modules references association_candidates'),
    'signatures': ('Types', 'Signature decode_member decode_extended classify review_decompiler'),
    'type_record_views': ('Types', 'TypeRecordViews'),
    'enum_diagnostics': ('Types', 'decode_enum_header audit_type_fields'),
    'layout_audit': ('Types', 'audit'),
    'dependencies': ('Types', 'Graph'),
    'layout': ('Types', 'Span align_up check_spans'),
    'graph_contract': ('Types', 'Source Location Evidence Hold Node Edge Snapshot EditIntent ChangeSet Preflight snapshot_of preflight ContractError'),
    'generic_edit_plan': ('PDB', 'EditIntent EditPlan ProducerRegistry'),
    'validation': ('Validation', 'check_pdb compare_pdb validate_type_candidate require_metrics certified_type_regression validate_procedure_candidate validate_public_procedure_candidate validate_public_procedure_batch_candidate'),
    'seed_audit': ('Validation', 'audit_seed_candidate write_audit'),
    'capability_matrix': ('Validation', 'integrated_capabilities producer_readonly_capabilities'),
    'elf': ('ELF-DWARF', 'ElfError ElfInventory inspect'),
    'elf_dwarf_reader': ('ELF-DWARF', 'DwarfReadError read decode_sections'),
    'elf_dwarf_catalog': ('ELF-DWARF', 'project read_catalog'),
    'elf_dwarf_program_catalog': ('ELF-DWARF', 'project read_catalog'),
    'elf_dwarf_metadata': ('ELF-DWARF', 'DwarfMetadataError load_document preflight'),
    'elf_dwarf_writer': ('ELF-DWARF', 'build'),
    'elf_recovered_symbols': ('ELF-DWARF', 'source_identity preflight'),
    'elf_reconstructed_dwarf': ('ELF-DWARF', 'load_document preflight build'),
    'database': ('Database', 'Database open'),
    'research': ('Database', 'Catalog Dependency DependencyIndex'),
    'journal': ('Journal', 'Journal'),
    'textscan': ('Utilities', 'LineHit iter_matches collect_index'),
    'util': ('Utilities', 'sha256 file_sha256 json_bytes load_json'),
    'errors': ('Utilities', 'WorkbenchError ArchiveError PdbError ValidationError'),
}
# Verify re-export bindings against actual imports, not guessed aliases.
ALIASES = {
    'workbench.Context': ('workbench.context.Context', 'workbench/__init__.py', 'Context'),
    'workbench.pe.compare_images': ('workbench.pe_image.compare_images', 'workbench/pe.py', 'compare_images'),
    'workbench.elf_recovered_symbols.load_document': ('workbench.elf_capacity.load', 'workbench/elf_recovered_symbols.py', 'load_document'),
    'workbench.elf_recovered_symbols.DwarfMetadataError': ('workbench.elf_dwarf_metadata.DwarfMetadataError', 'workbench/elf_recovered_symbols.py', 'DwarfMetadataError'),
}
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)

def parse(root):
    return {p.stem: ast.parse(p.read_text(encoding='utf-8'), filename=p.name)
            for p in sorted((root / 'workbench').glob('*.py'))}

def decorators(node):
    return [ast.unparse(d) for d in node.decorator_list]

def signature(node, *, drop_receiver=False):
    args = copy.deepcopy(node.args)
    if drop_receiver:
        seq = args.posonlyargs or args.args
        if seq and seq[0].arg in ('self', 'cls'):
            seq.pop(0)
    result = '(' + ast.unparse(args) + ')'
    if node.returns is not None:
        result += ' -> ' + ast.unparse(node.returns)
    return result

def class_fields(node):
    fields = []
    for child in node.body:
        if isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name) and not child.target.id.startswith('_'):
            fields.append({'name': child.target.id, 'annotation': ast.unparse(child.annotation),
                           'default': ast.unparse(child.value) if child.value is not None else None})
    return fields

def observed_attributes(node):
    init = next((x for x in node.body if isinstance(x, FUNCTIONS) and x.name == '__init__'), None)
    if init is None:
        return []
    return sorted({x.attr for x in ast.walk(init) if isinstance(x, ast.Attribute)
                   and isinstance(x.ctx, ast.Store) and isinstance(x.value, ast.Name)
                   and x.value.id == 'self' and not x.attr.startswith('_')})

def status(name, node):
    if name.endswith('.inspect_cooked_blueprint_calls'):
        return 'unavailable'
    doc = ast.get_docstring(node) or ''
    if ('fixture_' in name or 'disposable_forward_format' in name or
            'synthetic_ipi_forward' in name or 'exact-fixture' in doc.lower() or
            'exact test fixture' in doc.lower()):
        return 'fixture-limited'
    if any(k in name for k in ('build_fresh_pdb_g3', 'fresh_pdb_g3.build')):
        return 'experimental'
    return 'reference-scope'

def inventory(root=ROOT):
    trees = parse(root)
    declarations = {}
    for mod, tree in trees.items():
        for node in tree.body:
            if isinstance(node, (*FUNCTIONS, ast.ClassDef)) and not node.name.startswith('_'):
                ident = f'workbench.{mod}.{node.name}'
                declarations[ident] = (mod, node)
                if isinstance(node, ast.ClassDef):
                    for child in node.body:
                        if isinstance(child, FUNCTIONS) and not child.name.startswith('_'):
                            declarations[f'{ident}.{child.name}'] = (mod, child)
    entries = {}
    selected = set()
    def add(api, ident, category, surface, *, alias_of=None):
        mod, node = declarations[ident]
        selected.add(ident)
        ds = decorators(node)
        kind = 'class' if isinstance(node, ast.ClassDef) else ('property' if any(d in ('property', 'cached_property') for d in ds) else 'method' if ident.count('.') > 2 else 'function')
        item = {'api': api, 'category': category, 'surface': surface, 'kind': kind,
                'status': status(ident, node), 'source': f'workbench/{mod}.py', 'line': node.lineno,
                'implementation': ident, 'signature': None}
        if kind == 'class':
            init = next((x for x in node.body if isinstance(x, FUNCTIONS) and x.name == '__init__'), None)
            item['signature'] = signature(init, drop_receiver=True) if init else None
            item['bases'] = [ast.unparse(x) for x in node.bases]
            item['declared_fields'] = class_fields(node)
            item['observed_init_attributes'] = observed_attributes(node)
            item['context_manager'] = any(isinstance(x, FUNCTIONS) and x.name == '__enter__' for x in node.body)
            item['constructor_note'] = ('explicit' if init else 'dataclass fields' if any(d.startswith('dataclass') for d in ds) else 'inherited or implicit; inspect source')
        elif kind != 'property':
            item['signature'] = signature(node, drop_receiver=kind == 'method' and 'staticmethod' not in ds)
        else:
            item['annotation'] = ast.unparse(node.returns) if node.returns else None
        if alias_of:
            item['alias_of'] = alias_of
        if api in entries:
            raise ValueError(f'duplicate API: {api}')
        entries[api] = item
    for cls, (prefix, category) in SERVICES.items():
        base = f'workbench.context.{cls}'
        for ident in sorted(declarations):
            if ident.startswith(base + '.'):
                add(prefix + '.' + ident.rsplit('.', 1)[1], ident, category, 'task')
    for mod, (category, names) in DIRECT.items():
        for name in names.split():
            ident = f'workbench.{mod}.{name}'
            add(ident, ident, category, 'direct')
            # Context's methods are already listed under the task spelling.
            if name != 'Context':
                for child in sorted(declarations):
                    if child.startswith(ident + '.'):
                        add(child, child, category, 'direct')
    for alias, (ident, path, bound_name) in ALIASES.items():
        tree = ast.parse((root / path).read_text(encoding='utf-8'))
        mod, name = ident.split('.')[-2:]
        assert any(isinstance(x, ast.ImportFrom) and (x.module or '').split('.')[-1] == mod
                   and any(a.name == name and (a.asname or a.name) == bound_name for a in x.names)
                   for x in tree.body), f're-export changed: {alias}'
        category = 'Context' if alias == 'workbench.Context' else 'PE' if '.pe.' in alias else 'ELF-DWARF'
        add(alias, ident, category, 'direct', alias_of=ident)
    # Verify the historical service alias without duplicating every method.
    context_node = declarations['workbench.context.Context'][1]
    assert any(isinstance(x, ast.Assign) and [ast.unparse(y) for y in x.targets] == ['self.data']
               and ast.unparse(x.value) == 'self.files' for x in ast.walk(context_node)), 'ctx.data alias changed'
    # Explicitly document inherited methods on the actual returned classes.
    for target, base, category in [('workbench.pe.PE', 'workbench.pe_image.PEImageMixin', 'PE'),
                                  ('workbench.fresh_x86_types.X86FreshTypeGraph', 'workbench.fresh.FreshTypeGraph', 'Types')]:
        for ident in sorted(declarations):
            if ident.startswith(base + '.'):
                api = target + '.' + ident.rsplit('.', 1)[1]
                if api not in entries:
                    add(api, ident, category, 'direct', alias_of=ident)
    result = {'schema': 'debuginfo_workbench.api_inventory.v1',
              'scope': 'Static reference inventory; not a new support or stability guarantee.',
              'entries': sorted(entries.values(), key=lambda e: (e['category'].casefold(), e['api'].casefold())),
              'discovery': {'modules': len(trees), 'named_declarations': len(declarations),
                            'selected_declarations': len(selected),
                            'unclassified_declarations': len(set(declarations) - selected),
                            'excluded_names_sha256': hashlib.sha256('\n'.join(sorted(set(declarations) - selected)).encode('utf-8')).hexdigest()},
              'service_aliases': {'ctx.data': 'ctx.files'}}
    return result, sorted(set(declarations) - selected)

def rendered(data):
    """Generated navigation is separate from the authored semantic reference."""
    files = {'doc/api/inventory.json': json.dumps(data, indent=2, ensure_ascii=False) + '\n'}
    categories = sorted({e['category'] for e in data['entries']}, key=str.casefold)
    index = ['# Python API signature inventory', '', 'Generated from source. This inventory lists exact declared signatures (without `self`/`cls`), source locations, and reference scope. It is not a complete behavioral API reference. An unannotated return is not assumed to be `None`. Class fields are declared annotations; see the [data structure reference](../schemas/DATA_STRUCTURES.md) for field meanings. See [detailed behavior reference](behavior/INDEX.md), [API overview](../API_REFERENCE.md) and [documentation standards](../contributing/DOCUMENTATION.md).', '', '## Classification', '', '- `reference-scope`: included in the documentation scope, subject to the actual profile, evidence and producer limits. Not a new compatibility guarantee.', '- `fixture-limited`: restricted synthetic/compiler-fixture paths; not a generic writer.', '- `experimental`: opt-in experimental path; check the current source and guide.', '- `unavailable`: retained compatibility name that cannot be used in the public edition.', '', 'Other importable declarations are implementation details or not yet classified for documentation; importability alone is not a support claim. `ctx.data` is an existing alias for `ctx.files`, not a separate service. Old CLI verbs are described in the [task interface](../guides/TASK_INTERFACE.md).', '', '## Categories', '', '| Category | Entries |', '| --- | ---: |']
    for cat in categories:
        entries = [e for e in data['entries'] if e['category'] == cat]
        index.append(f'| [{cat}](inventory/{cat}.md) | {len(entries)} |')
        rows = [f'# {cat} — signature inventory', '', '[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)', '', 'Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.', '']
        for e in sorted(entries, key=lambda x: (x['api'].rsplit('.', 1)[-1].casefold(), x['api'].casefold())):
            rows += [f"## `{e['api']}`", '', '```python', e['api'] + (e['signature'] or ''), '```', '', f"**Kind:** {e['kind']} · **Scope:** {e['status']} · **Source:** [{e['source']}:{e['line']}](../../../{e['source']}#L{e['line']})", '']
            if e['kind'] == 'class':
                rows += [f"Constructor: {e['constructor_note']}.", '']
                if e['declared_fields']:
                    rows += ['Declared fields: ' + ', '.join('`' + f['name'] + ': ' + f['annotation'] + '`' for f in e['declared_fields']) + '.', '']
            if e.get('alias_of'):
                rows += [f"Implementation: `{e['alias_of']}`.", '']
        files[f'doc/api/inventory/{cat}.md'] = '\n'.join(rows).rstrip() + '\n'
    index += ['', '[Machine-readable inventory](inventory.json) · [Global A–Z index](A-Z.md)', '']
    files['doc/api/INDEX.md'] = '\n'.join(index)
    az = ['# All Python API names (A–Z)', '', '[Categories](INDEX.md)', '', '| API | Category | Scope |', '| --- | --- | --- |']
    for e in sorted(data['entries'], key=lambda x: (x['api'].rsplit('.', 1)[-1].casefold(), x['api'].casefold())):
        anchor = ''.join(c for c in e['api'].lower() if c.isalnum() or c in '_-')
        az.append(f"| [`{e['api']}`](inventory/{e['category']}.md#{anchor}) | {e['category']} | {e['status']} |")
    files['doc/api/A-Z.md'] = '\n'.join(az) + '\n'
    return files

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true', help='fail if generated inventory or navigation differs from source')
    args = p.parse_args()
    data, _ = inventory()
    files = rendered(data)
    if args.check:
        bad = [name for name, value in files.items() if not (ROOT / name).is_file() or (ROOT / name).read_text(encoding='utf-8') != value]
        if bad:
            p.exit(1, 'API inventory out of date: ' + ', '.join(bad) + '\nRun python tools/build_api_inventory.py and review the semantic documentation.\n')
    else:
        for name, value in files.items():
            path = ROOT / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value, encoding='utf-8', newline='\n')
    print(f"API inventory: {len(data['entries'])} entries; {len(files)} generated files")

if __name__ == '__main__':
    main()
