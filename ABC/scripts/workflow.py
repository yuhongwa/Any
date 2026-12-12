"""Portable entry point; frozen evidence is never overwritten by a rerun.

python scripts/workflow.py verify
python scripts/workflow.py run --workspace work/reproduce
"""
from pathlib import Path
import argparse
import csv
import gzip
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
STEPS = {
    'search': [('04_analyze.py', 'search'), ('12_full_search.py',), ('histone_reference_search.py',)],
    'trees': [('04_analyze.py', 'trees')],
    'domains': [('13_domains_and_satellite_tree.py',)],
    'sensitivity': [('16_HFD_sensitivity.py',)],
    'summary': [('09_summarize.py',)],
    'context': [('33_hit_context.py',)],
    'figures': [('10_figures.py',), ('15_satellite_figure.py',), ('34_figure1_context.py',)],
    'report': [('35_build_polished_paper.py',), ('36_audit_polished_paper.py',)],
}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def fasta(path):
    records, key = {}, None
    for line in path.read_text(encoding='utf8').splitlines():
        if line.startswith('>'):
            key = line[1:].split()[0]
            if key in records:
                raise ValueError('Duplicate FASTA identifier: ' + key)
            records[key] = ''
        elif key:
            records[key] += line.strip().upper()
    return records


def verify():
    d, a = ROOT/'data/inputs', ROOT/'results/reference'
    h = fasta(d/'histones.faa')
    meta = json.loads((d/'histone_manifest.json').read_text(encoding='utf8'))
    assert len(h) == len(meta) == 66
    assert len({x['id'].split('_')[0] for x in meta}) == 36
    assert all(h[x['id']] == x['sequence'] for x in meta)
    assert len(fasta(d/'all_RT.faa')) == 45
    queries = fasta(d/'satellite_queries.fna')
    assert len(queries) == 14
    assert queries['Wheat_AB088402'] == queries['Aes_pBs301_clone'][782:1083]
    for name, n, cols in [('histones',66,90), ('RT',45,274), ('plant_CENH3',27,111), ('histones_unique_HFD',53,90)]:
        path = a/'trees'/(name+'.trim.faa' if name != 'histones_unique_HFD' else name+'.faa')
        seqs = fasta(path)
        assert len(seqs) == n and {len(x) for x in seqs.values()} == {cols}
        assert (a/'trees'/(name+'.ufboot')).read_text(encoding='utf8').count(';') == 1000
    for entry in json.loads((ROOT/'metadata/compressed_inputs.json').read_text(encoding='utf8')):
        path = ROOT/entry['archive']
        assert sha(path) == entry['archive_sha256'], path
        with gzip.open(path, 'rb') as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == entry['sha256'], path
    extension=json.loads((ROOT/'results/expansion_v2/expansion_summary.json').read_text(encoding='utf8'))
    assert extension['sampling']['histone_species']==44
    assert extension['sampling']['CENH3_species']==41
    for name,n in [('histones_expanded',79),('RT_expanded',56),('RT_cellular',51)]:
        rows=fasta(ROOT/'results/expansion_v2'/(name+'.trim.faa'))
        assert len(rows)==n
        assert {len(s) for s in rows.values()}=={extension['analyses'][name]['retained_sites']}
        assert (ROOT/'results/expansion_v2'/(name+'.ufboot')).read_text().count(';')==1000
    manifest = ROOT/'metadata/files.sha256.tsv'
    count = 0
    if manifest.exists():
        for row in csv.DictReader(manifest.open(encoding='utf8'), delimiter='\t'):
            assert sha(ROOT/row['path']) == row['sha256'], row['path']
            count += 1
    print(json.dumps(dict(status='PASS', histones=66, histone_species=36, RT=45,
                          queries='13 biological + 1 technical', bootstraps='4 x 1000',
                          expansion_histone_species=44,expansion_histones=79,expansion_RT=56,manifest_files=count), ensure_ascii=False))


def workspace_path(value):
    value = Path(value)
    target = (value if value.is_absolute() else ROOT/value).resolve()
    # Keep reruns separate from tracked data and reference evidence.
    protected=[(ROOT/p).resolve() for p in ['data','results','reports','figures','scripts','metadata','validation','docs','archive']]
    if target == ROOT or any(target==p or target.is_relative_to(p) for p in protected):
        raise ValueError('Choose a dedicated run directory, for example work/reproduce')
    return target


def prepare(target):
    target.mkdir(parents=True, exist_ok=True)
    for folder in ['results/blast','results/trf','results/trees','results/domain_mapping',
                   'results/logs','figures','reports','validation']:
        (target/folder).mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT/'data/inputs', target/'data/inputs', dirs_exist_ok=True)
    shutil.copytree(ROOT/'scripts', target/'scripts', dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT/'docs/source_documents', target/'docs/source_documents', dirs_exist_ok=True)
    shutil.copytree(ROOT/'figures/数据库实操', target/'figures/数据库实操', dirs_exist_ok=True)
    shutil.copytree(ROOT/'results/reference/webBLAST', target/'results/webBLAST', dirs_exist_ok=True)
    for entry in json.loads((ROOT/'metadata/compressed_inputs.json').read_text(encoding='utf8')):
        output = target/entry['target']
        if not output.exists() or sha(output) != entry['sha256']:
            with gzip.open(ROOT/entry['archive'], 'rb') as inp, output.open('wb') as out:
                shutil.copyfileobj(inp, out)
        assert sha(output) == entry['sha256'], output
    payload = ROOT/'validation/reference/REXdb_DNA_payload.json'
    shutil.copy2(payload, target/'validation/REXdb_DNA_payload.json')
    (target/'run_origin.json').write_text(json.dumps(dict(frozen_input_manifest=sha(ROOT/'metadata/files.sha256.tsv') if (ROOT/'metadata/files.sha256.tsv').exists() else None,
                                                        source='ABC frozen inputs', prepared=True), indent=2), encoding='utf8')
    print('Prepared', target, flush=True)


def run(target, steps, frozen=False):
    prepare(target)
    env = os.environ.copy()
    env.update(ABC_WORKSPACE=str(target), PYTHONUTF8='1', PYTHONHASHSEED='0', MPLBACKEND='Agg')
    env['ABC_FROZEN_REFERENCE']=str(ROOT/'results/reference')
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env.get('PATH','')
    state = dict(python=sys.version, executable=sys.executable, platform=platform.platform(),
                 steps=steps, alignment_mode='archived_site_matrices' if frozen else 'fresh_MAFFT', jobs=[], status='RUNNING')
    state_path = target/'run_status.json'
    if state_path.exists():
        previous=json.loads(state_path.read_text(encoding='utf8'))
        history=target/'results/logs'/('run_status_'+str(time.time_ns())+'.json')
        history.write_text(json.dumps(previous,indent=2),encoding='utf8')
        state['previous_status_file']=str(history.relative_to(target))
    for step in steps:
        commands=[('rebuild_frozen_trees.py',)] if step=='trees' and frozen else STEPS[step]
        for args in commands:
            command = [sys.executable, str(target/'scripts'/args[0]), *args[1:]]
            start = time.time()
            log = target/'results/logs'/('workflow_'+args[0].removesuffix('.py')+('_'+args[1] if len(args)>1 else '')+'.log')
            print('RUN', step, args, flush=True)
            with log.open('w', encoding='utf8') as stream:
                proc = subprocess.run(command, cwd=target, env=env, stdout=stream, stderr=subprocess.STDOUT)
            state['jobs'].append(dict(step=step, script=args[0], arguments=list(args[1:]),
                                      returncode=proc.returncode, seconds=round(time.time()-start,3),
                                      log=str(log.relative_to(target))))
            if proc.returncode:
                state['status']='FAILED'
                state_path.write_text(json.dumps(state, indent=2), encoding='utf8')
                raise SystemExit('Failed; inspect '+str(log))
            state_path.write_text(json.dumps(state, indent=2), encoding='utf8')
    state['status']='PASS'
    state_path.write_text(json.dumps(state, indent=2), encoding='utf8')
    print('Completed', target, flush=True)


def compare(target):
    ref = json.loads((ROOT/'results/reference/analysis_summary.json').read_text(encoding='utf8'))
    got = json.loads((target/'results/analysis_summary.json').read_text(encoding='utf8'))
    differences=[]
    def diff(a,b,path=''):
        if isinstance(a,dict) and isinstance(b,dict):
            for key in sorted(set(a)|set(b)):diff(a.get(key),b.get(key),path+'/'+key)
        elif a!=b:differences.append(dict(field=path,reference=a,rerun=b))
    diff(ref,got,'main_summary')
    blast=[]
    for file in ['FINAL_blastn_dust_yes.tsv','FINAL_blastn_dust_no.tsv','FINAL_blastx_seg_yes.tsv','FINAL_blastx_seg_no.tsv']:
        expected=(ROOT/'results/reference/blast'/file).read_bytes()
        actual=(target/'results/blast'/file).read_bytes()
        blast.append(dict(file=file,identical=expected==actual))
    for file in ['satellite_family_summary.json','histones_unique_HFD_summary.json']:
        diff(json.loads((ROOT/'results/reference/trees'/file).read_text()),json.loads((target/'results/trees'/file).read_text()),file)
    if (target/'results/hit_context/hit_context.json').exists():
        diff(json.loads((ROOT/'results/reference/hit_context/hit_context.json').read_text(encoding='utf8')),json.loads((target/'results/hit_context/hit_context.json').read_text(encoding='utf8')),'hit_context')
    matrices={name:sha(ROOT/'results/reference/trees'/(name+'.trim.faa'))==sha(target/'results/trees'/(name+'.trim.faa')) for name in ['histones','RT','plant_CENH3']}
    primary=[]
    for module,split in [('histones','all_CENH3_split'),('RT','CRM_split')]:
        a,b=ref[module][split],got[module][split]
        stable=a['split_present'] and b['split_present'] and all(abs(x-y)<=2 for x,y in zip(a['support'],b['support']))
        primary.append(dict(module=module,split=split,stable_within_2_percentage_points=stable))
    ok=all(x['identical'] for x in blast) and all(matrices.values()) and all(x['stable_within_2_percentage_points'] for x in primary)
    record=dict(status=('EXACT_SCIENTIFIC_SUMMARY_MATCH' if not differences and ok else 'CORE_REPRODUCED_WITH_RECORDED_VARIATION' if ok else 'REVIEW_REQUIRED'),
                strict_summary_match=not differences,blast_tables=blast,archived_matrices_identical=matrices,primary_splits=primary,differences=differences,
                note='Full differences retained. MAFFT iterative threads and IQ-TREE bootstrap parallelism may vary; weak deep branches are not stable evidence. This is not a claim of byte-identical phylogenetic results.')
    (target/'comparison.json').write_text(json.dumps(record, indent=2), encoding='utf8')
    print(json.dumps(record))
    if not ok:raise SystemExit(1)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command', required=True)
    sub.add_parser('verify')
    for name in ['prepare','run','compare']:
        p=sub.add_parser(name);p.add_argument('--workspace', default='work/reproduce')
        if name=='run':
            p.add_argument('--steps', default=','.join(STEPS))
            p.add_argument('--use-frozen-alignments', action='store_true', help='Reinfer trees from archived homology matrices instead of redoing MAFFT')
    args=parser.parse_args()
    if args.command=='verify': verify()
    elif args.command=='prepare': prepare(workspace_path(args.workspace))
    elif args.command=='compare': compare(workspace_path(args.workspace))
    else:
        requested=args.steps.split(',')
        if not all(s in STEPS for s in requested):parser.error('Unknown step')
        run(workspace_path(args.workspace),requested,args.use_frozen_alignments)
