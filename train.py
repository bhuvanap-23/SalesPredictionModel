"""Fit a direct seven-day forecast and export a grid for portable inference."""
import json
import numpy as np
import pandas as pd
import lightgbm as lgb

def load(split):
    d = pd.read_parquet('data/'+split+'.parquet')
    d['dt']=pd.to_datetime(d.dt)
    assert not d.duplicated(['product_id','store_id','dt']).any()
    d['markdown']=100*(1-d.discount)
    return d
a,b=load('train'),load('eval')
key=['product_id','store_id']
assert a.dt.max()<b.dt.min()
assert a.groupby(key).size().eq(90).all()
def eligible(d):
    return d.stock_hour6_22_cnt.eq(0)&d.discount.between(.5,1)
a['valid']=a.sale_amount.where(eligible(a))
# At each close, use only days known through that close.
g=a.groupby(key)
for n in (7,28):
    a['avg'+str(n)]=g.valid.rolling(n,min_periods=3).mean().to_numpy()
a['off28']=g.markdown.rolling(28,min_periods=7).mean().to_numpy()
features=['product_id','avg7','avg28','off28','weekday','horizon','markdown']
def forward(h):
    d=a[features[:4]].copy()
    d['weekday']=(a.dt.dt.weekday+h)%7
    d['horizon']=h
    d['markdown']=g.markdown.shift(-h)
    d['target']=g.valid.shift(-h)
    return d.dropna()
tr=pd.concat([forward(h) for h in range(1,8)],ignore_index=True)
model=lgb.LGBMRegressor(n_estimators=110,learning_rate=.08,num_leaves=31,min_child_samples=100,
    monotone_constraints=[0,0,0,0,0,0,1],random_state=7,n_jobs=3,verbosity=-1)
model.fit(tr[features],tr.target,categorical_feature=['product_id'])
model.booster_.save_model('data/forecast.txt')
last=a[a.dt==a.dt.max()].dropna(subset=features[:4])
test=b[eligible(b)].merge(last[key+features[1:4]],on=key)
test['weekday']=test.dt.dt.weekday
test['horizon']=(test.dt-a.dt.max()).dt.days
test['prediction']=model.predict(test[features]).clip(0)
def scores(d):
    y=d.sale_amount
    return {name:round(float(v),5) for name,v in dict(
        mae=(d.prediction-y).abs().mean(),wape=(d.prediction-y).abs().sum()/y.sum(),
        baseline=(d.avg7-y).abs().sum()/y.sum(),rows=len(y)).items()}
stats=scores(test)
stats.update(rows=len(test),train=len(a),eligible=int(eligible(a).sum()),pairs=len(tr),
             eval_total=len(b),products={str(p):scores(d) for p,d in test.groupby('product_id')})
print(stats,flush=True)
with open('data/metrics.json','w') as f: json.dump(stats,f,indent=2)
# Select five stores per SKU by training history completeness only.
stores=a.groupby(key).valid.count().rename('count').reset_index()
profiles=last.merge(stores,on=key).sort_values(['product_id','count','store_id'],ascending=[True,False,True]).groupby('product_id').head(5)
grid=profiles[key+features[1:4]].merge(pd.MultiIndex.from_product([range(1,8),range(0,41,5)],names=['horizon','markdown']).to_frame(index=False),how='cross')
grid['weekday']=(a.dt.max().weekday()+grid.horizon)%7
grid['forecast']=model.predict(grid[features]).clip(0)
support=a[eligible(a)].copy()
support['markdown']=(support.markdown/5).round()*5
grid=grid.merge(support.groupby(['product_id','markdown']).size().rename('support').reset_index(),how='left').fillna(0)
grid.to_csv('data/grid.csv',index=False)
a.merge(profiles[key],on=key)[key+['dt','sale_amount','stock_hour6_22_cnt','markdown']].to_csv('data/history.csv',index=False)
print(grid.query('product_id==41').groupby('markdown')[['forecast','support']].mean())
