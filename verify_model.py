"""Check the exported forecasts and recompute test errors using the saved Booster."""
import json
import pandas as pd
import numpy as np
import lightgbm as lgb
model=lgb.Booster(model_file='data/forecast.txt')
grid=pd.read_csv('data/grid.csv')
assert np.allclose(model.predict(grid[model.feature_name()]),grid.forecast)
a,b=[pd.read_parquet('data/'+name+'.parquet') for name in ('train','eval')]
key=['product_id','store_id']
def valid(d):
    return d.stock_hour6_22_cnt.eq(0)&d.discount.between(.5,1)
assert a.dt.max()<b.dt.min()
d=b[valid(b)].copy()
a['sales']=a.sale_amount.where(valid(a))
a['off']=100*(1-a.discount)
for n in (7,28):
    tail=a.groupby(key).tail(n).groupby(key)
    m=tail.sales.mean().where(tail.sales.count()>=3)
    d=d.join(m.rename('avg'+str(n)),on=key)
d=d.join(tail.off.mean().rename('off28'),on=key).dropna()
d['weekday']=pd.to_datetime(d.dt).dt.weekday
d['horizon']=(pd.to_datetime(d.dt)-pd.Timestamp(a.dt.max())).dt.days
d['markdown']=100*(1-d.discount)
pred=model.predict(d[model.feature_name()]).clip(0)
stats=json.load(open('data/metrics.json'))
assert len(d)==stats['rows']
for name,values in [('wape',pred),('baseline',d.avg7)]:
    err=abs(d.sale_amount-values).sum()/d.sale_amount.sum()
    print(name,err)
    assert abs(err-stats[name])<.00001
print('Verified all',len(grid),'forecasts and',len(d),'held-out predictions.')
