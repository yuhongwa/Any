"""Resume a slow official Git-LFS transfer using validated byte ranges, four workers."""
import os
from pathlib import Path
import urllib.request as U,hashlib,json,time,sys,shutil
from concurrent.futures import ThreadPoolExecutor
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));D=R/'data/inputs';sys.stdout.reconfigure(encoding='utf8')
url='https://media.githubusercontent.com/media/repeatexplorer/rexdb/main/Viridiplantae_v4.0_ALL_DNA.fasta';total=134166009
p=D/'Viridiplantae_v4.0_ALL_DNA.fasta';expected='5e605b14df5a7e6de27a4139b7c5604b6f0a2cfa6f17e16584bfeb0042ae62d4'
parts=D/'raw'/'REXdb_DNA_ranges';parts.mkdir(exist_ok=True);size=p.stat().st_size;step=4*1024*1024;t=time.time()
def part(a):
 b=min(total-1,a+step-1);dst=parts/f'{a:012d}_{b:012d}.bin'
 if not dst.exists() or dst.stat().st_size!=b-a+1:
  for attempt in range(4):
   try:
    with U.urlopen(U.Request(url,headers={'Range':f'bytes={a}-{b}'}),timeout=90) as f:
     assert f.status==206 and f.headers['Content-Range']==f'bytes {a}-{b}/{total}'
     data=f.read();assert len(data)==b-a+1;dst.write_bytes(data)
    break
   except Exception:
    if attempt==3:raise
    time.sleep(2+attempt)
 print('range complete',a,b,flush=True);return dst
with ThreadPoolExecutor(max_workers=4) as pool:files=list(pool.map(part,range(size,total,step)))
tmp=D/'REXdb_DNA_assembled.tmp'
with tmp.open('wb') as out:
 with p.open('rb') as f:shutil.copyfileobj(f,out)
 for s in files:
  with s.open('rb') as f:shutil.copyfileobj(f,out)
with tmp.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
assert h==expected and tmp.stat().st_size==total,(h,tmp.stat().st_size)
tmp.replace(p)
(R/'validation'/'REXdb_DNA_payload.json').write_text(json.dumps(dict(url=url,bytes=total,sha256=h,published_lfs_sha256=expected,verified=True,resumed_prefix_bytes=size,elapsed_seconds=time.time()-t),indent=2))
print('Verified complete',total,round(time.time()-t,1),flush=True)
