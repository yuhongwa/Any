"""Run the installed MEGA-CC; preserve commands, logs and actual exit status.

MEGA12 changed bootstrap option names. These .mao files use
Bootstrap Replicates and Standard Bootstrap (slow); do not use old v11 keys.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,time
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--exe',default=shutil.which('megacc') or 'megacc');p.add_argument('--out',type=Path,default=R/'work/megacc');args=p.parse_args()
out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
helptext=subprocess.run([args.exe,'-h'],capture_output=True,text=True).stdout
(out/'version.txt').write_text(helptext.split('Usage:')[0],encoding='utf8')
jobs=[]
for name,setting in [('histones_expanded','NJ_protein_1000.mao'),('RT_expanded','NJ_protein_1000.mao'),('wheat_family_7','NJ_DNA_1000.mao')]:
    config=R/'mega/settings'/setting;data=R/'mega/02_alignments'/(name+'.meg');prefix=out/(name+'_NJ_MEGA12')
    command=[args.exe,'-a',str(config),'-d',str(data),'-o',str(prefix),'-s']
    start=time.time();proc=subprocess.run(command,capture_output=True,text=True)
    (out/(name+'.log')).write_text(proc.stdout+'\n'+proc.stderr,encoding='utf8')
    summary=Path(str(prefix)+'_summary.txt');text=summary.read_text(encoding='utf8',errors='replace') if summary.exists() else ''
    ok=proc.returncode==0 and Path(str(prefix)+'.nwk').exists() and 'Bootstrap Replicates' in text and '1000' in text and '\tError:' not in text
    jobs.append(dict(name=name,command=command,returncode=proc.returncode,seconds=round(time.time()-start,3),input_sha256=hashlib.sha256(data.read_bytes()).hexdigest(),settings_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),status='PASS' if ok else 'FAILED',bootstrap='1000 standard replicates; not UFBoot'))
    (out/'run_manifest.json').write_text(json.dumps(jobs,indent=2),encoding='utf8')
    if not ok:raise RuntimeError('MEGA failed; inspect '+str(summary))
    print('MEGA completed',name,flush=True)
