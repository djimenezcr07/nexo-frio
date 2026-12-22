"""Create a clean, reproducible snapshot (no runtime caches or credentials)."""
import argparse
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

p=argparse.ArgumentParser()
p.add_argument('paper',type=Path, help='Final IEEE PDF inside paper/')
args=p.parse_args()
root=Path(__file__).resolve().parents[1]
paper=args.paper.resolve()
assert paper.parent==root/'paper' and paper.suffix=='.pdf' and paper.stat().st_size>15_000
ship=['.github','README.md','README.es.md','CHANGELOG.md','.gitignore','Makefile','requirements.txt','requirements-review.txt','src','sql','data','outputs','web','docs','paper','tests','tests_web','qa']
omit={'.git','__pycache__','.venv','.build','.pytest_cache','tmps','delivery','previews'}
temporary={'.pyc','.sqlite','.sqlite3','.aux','.blg','.log','.out','.fls','.synctex.gz','.fdb_latexmk','.bbl'}
paths=[]
for entry in ship:
    pth=root/entry
    for f in ([pth] if pth.is_file() else pth.rglob('*')):
        if not f.is_file():
            continue
        rel=f.relative_to(root)
        if set(rel.parts)&omit or f.suffix in temporary or rel.name in {'ne','missfont.log'}:
            continue
        assert not f.is_symlink(),rel
        assert not str(rel).startswith(('/', '..'))
        paths.append((rel,f))
out=root/'delivery'/'Nexo_Frio_2_Proyecto_Completo.zip'
out.parent.mkdir(exist_ok=True)
for rel,f in paths:
    if f != Path(__file__).resolve() and f.suffix in {'.py','.js','.html','.json','.csv','.md','.tex','.bib','.sh','.sql'}:
        t=f.read_text(encoding='utf-8')
        assert not re.search(r'ghp_[A-Za-z0-9]{20,}|sk-proj-[A-Za-z0-9_-]{20,}|BEGIN (?:RSA )?PRIVATE KEY|@gmail\.com|/home/agent/|/workspace/scratch/',t),rel
with ZipFile(out,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
    for rel,f in sorted(paths):
        info=ZipInfo('nexo-frio-2/'+rel.as_posix(),(2026,12,14,0,0,0))
        info.compress_type=ZIP_DEFLATED
        info.external_attr=(0o100644<<16)
        z.writestr(info,f.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=9)
with ZipFile(out) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(set(z.namelist()))==len(paths)
    for required in [paper.relative_to(root).as_posix(),'web/index.html','src/run.py','data/README.md','docs/architecture.svg','outputs/audit.csv','outputs/v2_audit.csv','src/intake.py','src/v2.py','qa/verify_v2.py','.github/workflows/verify.yml']:
        assert 'nexo-frio-2/'+required in z.namelist(),required
print(f'{out.name}: {len(paths)} files, {out.stat().st_size:,} bytes')
