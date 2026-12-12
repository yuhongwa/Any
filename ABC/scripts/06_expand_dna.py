"""Fetch the real Git-LFS payload, validate against its published SHA256 and size."""
import os
from pathlib import Path
import urllib.request as U,hashlib,json,time,sys
R=Path(os.environ.get("ABC_WORKSPACE", str(Path(__file__).resolve().parents[1])));D=R/'data/inputs';sys.stdout.reconfigure(encoding='utf8')
url='https://media.githubusercontent.com/media/repeatexplorer/rexdb/main/Viridiplantae_v4.0_ALL_DNA.fasta'
p=D/'Viridiplantae_v4.0_ALL_DNA.fasta';expected='5e605b14df5a7e6de27a4139b7c5604b6f0a2cfa6f17e16584bfeb0042ae62d4'
t=time.time()
if not p.exists() or p.stat().st_size!=134166009:
 with U.urlopen(url,timeout=90) as f,p.open('wb') as out:
  while b:=f.read(1024*1024):out.write(b)
h=hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert h==expected and p.stat().st_size==134166009
(R/'validation'/'REXdb_DNA_payload.json').write_text(json.dumps(dict(url=url,bytes=p.stat().st_size,sha256=h,published_lfs_sha256=expected,verified=True,elapsed_seconds=time.time()-t),indent=2))
print('REXdb DNA payload verified',p.stat().st_size,round(time.time()-t,1),flush=True)
