"""Import an existing course project without changing its source directory.

Maintainer operation: python scripts/import_snapshot.py --source /path/to/Cen
Normal users start with workflow.py, not this importer.
"""
from pathlib import Path
import argparse
import ast
import csv
import gzip
import hashlib
import io
import json
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MAPPING = {'00_原始文档': 'docs/source_documents', '01_数据': 'data/inputs',
           '02_代码': 'scripts', '03_分析': 'results/reference',
           '04_科研图': 'figures', '05_报告': 'reports',
           '06_核验': 'validation/reference', '07_工具': 'tools'}
DERIVED = {'REXdb_DNA_plus_curated_TE.fna', 'REXdb_LTR_RT.faa'}
BIG = {'Viridiplantae_v4.0_ALL_DNA.fasta', 'Viridiplantae_v4.0.fasta'}
EXT = {'.tsv', '.json', '.jsonl', '.txt', '.log', '.dat', '.fa', '.fna', '.faa',
       '.aln', '.treefile', '.contree', '.iqtree', '.bionj', '.mldist', '.newick',
       '.nwk', '.ufboot', '.svg', '.gz', '.nex', '.phy', '.xml'}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def port(text):
    for old, new in MAPPING.items():
        # Analysis outputs live in a fresh workspace's results/, not the reference snapshot.
        text = text.replace(old, 'results' if old == '03_分析' else
                            'validation' if old == '06_核验' else new)
    text = text.replace('Path(__file__).resolve().parents[1]',
                        'Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])))')
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    first = tree.body[0] if tree.body else None
    index = first.end_lineno if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str) else 0
    lines.insert(index, 'import os\n')
    text = ''.join(lines)
    if "TRIM=T/'trimAl_Linux_x86-64'/'trimal'" in text:
        text = text.replace("TRIM=T/'trimAl_Linux_x86-64'/'trimal'; IQ=T/'iqtree-2.4.0-Linux-intel'/'bin'/'iqtree2'",
                            "import shutil\nTRIM=Path(os.environ.get('ABC_TRIMAL') or shutil.which('trimal') or str(T/'trimAl_Linux_x86-64'/'trimal'))\nIQ=Path(os.environ.get('ABC_IQTREE') or shutil.which('iqtree2') or shutil.which('iqtree') or str(T/'iqtree-2.4.0-Linux-intel'/'bin'/'iqtree2'))")
        text = text.replace("for f in [TRIM,IQ]:f.chmod(0o755)", "# Executables are provided by the environment; do not chmod system tools.")
        text = text.replace("'/home/think/miniconda3/envs/bioenv/bin/trf'", "os.environ.get('ABC_TRF', 'trf')")
    text = text.replace("sys.path.insert(0,str(R/'tools'/'figure_QA'))\nfrom audit_panel_alignment import require_matplotlib_panel_alignment",
                        'from figure_qc import require_matplotlib_panel_alignment')
    text = text.replace('from audit_panel_alignment import require_matplotlib_panel_alignment', 'from figure_qc import require_matplotlib_panel_alignment')
    return text


def main(source):
    records = []
    archives = []
    for old, new in MAPPING.items():
        if old == '07_工具':
            continue
        for path in sorted((source / old).rglob('*')):
            if not path.is_file():
                continue
            sub = path.relative_to(source / old)
            if any(x in sub.parts for x in ['__pycache__', 'REXdb_DNA_ranges', '报告渲染', '逐页预览', '合并文档']):
                continue
            if path.name in DERIVED or path.name.startswith(('render_probe', 'probe_', 'browser_probe')):
                continue
            if old == '03_分析' and path.suffix not in EXT:
                continue
            if old == '06_核验' and path.suffix not in {'.json', '.txt', '.log', '.md', '.tsv'}:
                continue
            # Journal full text is cited by DOI; it is not required sequence input.
            if path.name.startswith('PMC') or path.name.endswith('_全文.txt') or path.name.endswith('_全文段落.txt'):
                continue
            target = ROOT / new / sub
            if old == '02_代码' and path.suffix == '.js':
                target = ROOT / 'archive/browser_scripts' / sub
            target.parent.mkdir(parents=True, exist_ok=True)
            if path.name in BIG:
                target = ROOT / 'data/external' / (path.name + '.gz')
                target.parent.mkdir(parents=True, exist_ok=True)
                with path.open('rb') as inp, target.open('wb') as raw:
                    with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0, compresslevel=9) as out:
                        shutil.copyfileobj(inp, out)
                archives.append(dict(archive=str(target.relative_to(ROOT)).replace('\\', '/'),
                                     target='data/inputs/' + path.name, bytes=path.stat().st_size,
                                     sha256=sha(path), archive_sha256=sha(target)))
            elif old == '02_代码' and path.suffix == '.py':
                target.write_text(port(path.read_text(encoding='utf8')), encoding='utf8', newline='\n')
            elif old == '02_代码' and path.suffix == '.ps1':
                text = path.read_text(encoding='utf8')
                for a, b in MAPPING.items():
                    text = text.replace(a, b.replace('/', '\\'))
                target.write_text(text, encoding='utf8', newline='\n')
            else:
                shutil.copy2(path, target)
            records.append(dict(source=str(path.relative_to(source)).replace('\\', '/'),
                                target=str(target.relative_to(ROOT)).replace('\\', '/'),
                                source_sha256=sha(path), copied_unchanged=sha(path) == sha(target)))
    # Preserve the exact pre-port implementation for scholarly provenance.
    dest = ROOT / 'archive/original_scripts.zip'
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted((source / '02_代码').glob('*')):
            if path.is_file():
                z.write(path, path.name)
    metadata = ROOT / 'metadata'
    metadata.mkdir(exist_ok=True)
    (metadata / 'snapshot_import.json').write_text(json.dumps(dict(source_label='course-project snapshot collected 2026-12-11; repository import 2026-12-12', files=records), ensure_ascii=False, indent=2), encoding='utf8')
    (metadata / 'compressed_inputs.json').write_text(json.dumps(archives, ensure_ascii=False, indent=2), encoding='utf8')
    print('Imported', len(records), 'files; compressed references', [(x['archive'], round((ROOT/x['archive']).stat().st_size/1048576, 2)) for x in archives])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', required=True, type=Path)
    main(parser.parse_args().source.resolve())
