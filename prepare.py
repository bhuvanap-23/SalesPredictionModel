"""Rebuild the compact sample from official downloads. Run from project root."""
import hashlib
from pathlib import Path
from urllib.request import urlretrieve
import sys
import pandas as pd

folder = Path(sys.argv[1] if len(sys.argv)>1 else "raw")
folder.mkdir(exist_ok=True)
cols = 'store_id product_id dt sale_amount discount stock_hour6_22_cnt'.split()
for split, sha in [('train','6706832db892bbae4969c19d87e07975d2543d2ba7d7d4756360654785de5a3d'),
                   ('eval','1b118840664280c6b88bffc84c80ee1f54c05d911e354b7599e5da10995e960e')]:
    path = folder / (split+'.parquet')
    if not path.exists():
        urlretrieve('https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/resolve/main/data/'+path.name,path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
        raise ValueError('Source changed. Verify upstream version before continuing.')
    df = pd.read_parquet(path,columns=cols,filters=[('product_id','in',[41,122,554,127,631,6,638,4])])
    df.sort_values(['product_id','store_id','dt']).to_parquet('data/'+path.name,index=False)
