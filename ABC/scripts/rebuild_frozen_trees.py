"""Reinfer trees from the exact archived site matrices, keeping alignment history explicit."""
from pathlib import Path
import importlib
import os
import shutil

R=Path(os.environ['ABC_WORKSPACE'])
REFERENCE=Path(os.environ['ABC_FROZEN_REFERENCE'])/'trees'
m=importlib.import_module('04_analyze')
t=R/'results/trees'
for name in ['histones','RT','plant_CENH3']:
    for suffix in ['.mafft.faa','.trim.faa']:
        shutil.copy2(REFERENCE/(name+suffix),t/(name+suffix))
    m.run([m.IQ,'-s',t/(name+'.trim.faa'),'-m','MFP','-B','1000','--alrt','1000','-bnni','-T','2','--seed','20261211','--keep-ident','--prefix',t/name])
