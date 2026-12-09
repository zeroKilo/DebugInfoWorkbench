"""Portable trusted-script runner. Inputs are immutable ZIP sources; outputs declared."""
import argparse
import runpy
import sys
import tempfile
import traceback
from pathlib import Path
from .archive import Archive,bundle,write_zip
from .context import Context
from .errors import WorkbenchError
from .util import file_sha256,json_bytes,sha256
from . import __version__,API_VERSION


def run(input_zip,script,output_zip,workspace=None,cache=None,mode='standard'):
    input_zip=Path(input_zip).resolve();script=Path(script).resolve();output_zip=Path(output_zip).resolve()
    if not script.is_file():raise WorkbenchError('Task script not found: '+str(script))
    if output_zip in (input_zip,script):raise WorkbenchError('Output cannot overwrite input or script')
    script_hash=file_sha256(script)
    input_hash=file_sha256(input_zip)
    temp=None
    if workspace is None:
        temp=tempfile.TemporaryDirectory(prefix='pdb-workbench-')
        work=Path(temp.name)
    else:
        work=Path(workspace).resolve()
        if work==input_zip.parent or work==script.parent:raise WorkbenchError('Workspace must be a separate directory')
        if work.exists() and any(work.iterdir()):raise WorkbenchError('Workspace must be empty: '+str(work))
        work.mkdir(parents=True,exist_ok=True)
    cache_dir=Path(cache).resolve() if cache else input_zip.parent/'.workbench_cache'
    result_status='success';task_error=None
    try:
        with Archive(input_zip) as archive:
            ctx=Context(archive,work/'inputs',work/'outputs',cache_dir,mode=mode)
            old_path=list(sys.path)
            sys.path.insert(0,str(script.parent))
            try:
                scope=runpy.run_path(str(script),run_name='workbench_task')
                main=scope.get('main')
                if not callable(main):raise WorkbenchError('Task script must define main(ctx)')
                main(ctx)
            except Exception:
                task_error=traceback.format_exc()
                result_status='failed'
            finally:
                sys.path[:]=old_path
            # Ensure task has not modified staged source bytes or input ZIP.
            if input_hash!=file_sha256(input_zip):
                task_error=(task_error or '')+'\nInput ZIP changed during execution'
                result_status='failed'
            for name in ctx.files.list():
                path=work.joinpath('inputs',*name.split('/'))
                if path.exists() and file_sha256(path)!=archive.hashes[name]:
                    task_error=(task_error or '')+'\nStaged source modified: '+name
                    result_status='failed'
            out={}
            if result_status=='success':
                for name,path in ctx.emit.entries.items():
                    if ctx.mode=='research' and name.lower().endswith('.pdb'):
                        raise WorkbenchError('Research mode cannot emit candidate PDBs')
                    if name in ('results/manifest.json','results/report.md'):
                        raise WorkbenchError('Reserved output name: '+name)
                    if not path.is_file():raise WorkbenchError('Declared output was not created: '+name)
                    out[name]=path
            else:
                ctx.report.note('Task failed; candidate output files were discarded.')
                out['diagnostics/traceback.txt']=(task_error or 'Task failed').encode('utf-8')
            inputs={'input_zip_sha256':input_hash,'script_sha256':script_hash}
            if archive.manifest:
                inputs['archive_format']=str(archive.manifest.get('format','external'))
                inputs['source_manifest_path']=archive.manifest_path
            results={'status':result_status,'tool_version':__version__,'api_version':API_VERSION,'mode':ctx.mode,
                     'input_sha256':input_hash,'script_sha256':script_hash,'progress':ctx.progress.snapshots(),
                     'metrics':dict(sorted(ctx.report.metrics.items())), 'source_sha256':dict(sorted(archive.hashes.items()))}
            out['results/report.md']=ctx.report.markdown(result_status,inputs).encode('utf-8')
            from .util import file_sha256 as _hash_file
            content_manifest={}
            for name,value in sorted(out.items()):
                if name in ('results/manifest.json',):raise WorkbenchError('Reserved output path: '+name)
                if isinstance(value,bytes):digest=sha256(value);size=len(value)
                else:digest=_hash_file(value);size=value.stat().st_size
                content_manifest[name]={'size':size,'sha256':digest}
            results['files']=content_manifest
            out['results/manifest.json']=json_bytes(results)
            write_zip(output_zip,out)
            return result_status=='success'
    finally:
        if temp is not None:temp.cleanup()


def main(argv=None):
    """Exactly input.zip task.py output.zip. Task parameters live in Python."""
    parser=argparse.ArgumentParser(
        prog='workbench.py',
        description='PE/PDB Workbench: exactly input.zip task.py output.zip. '
                    'All operations and settings belong in the trusted task script.',
        allow_abbrev=False)
    parser.add_argument('input',help='Verified input ZIP containing PE/PDB/research files')
    parser.add_argument('script',help='Trusted Python task defining main(ctx)')
    parser.add_argument('output',help='Disposable result ZIP')
    args=parser.parse_args(argv)
    try:
        ok=run(args.input,args.script,args.output)
        print(('PASS' if ok else 'TASK FAILED')+': '+args.output)
        return 0 if ok else 2
    except (WorkbenchError,OSError,ValueError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr)
        return 1

if __name__=='__main__':sys.exit(main())
