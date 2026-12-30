"""Deterministic single-batch scenario accounting, independent of the UI."""
import numpy as np
import pandas as pd

def evaluate(grid, stock, days, price, cost, scale, penalty, cap):
    if (stock<0 or days not in range(1,8) or price<=0 or cost<0 or scale<=0
        or penalty<0 or cap not in range(0,41,5)):
        raise ValueError('Invalid batch or price')
    if len(grid[['product_id','store_id']].drop_duplicates())!=1:
        raise ValueError('Select one product and store')
    frame=grid.loc[(grid.horizon<=days)&(grid.markdown<=cap)]
    daily=frame.pivot(index='horizon',columns='markdown',values='forecast')*scale
    if daily.isna().any().any() or daily.shape!=(days,cap//5+1):
        raise ValueError('Incomplete forecast grid')
    t=pd.DataFrame(index=daily.columns)
    t['support']=frame.groupby('markdown').support.first().astype(int)
    t['price']=(price*(1-t.index/100)).round(2)
    t['demand']=np.rint(daily.sum()).astype(int)
    t['sold']=t.demand.clip(upper=stock)
    t['waste']=stock-t.sold
    t['revenue']=(t.sold*t.price).round(2)
    t['profit']=(t.revenue-cost*stock).round(2)
    t['score']=(t.profit-penalty*t.waste).round(2)
    t['eligible']=t.support>=50
    if not t.eligible.any():
        raise ValueError('Insufficient historical support')
    winner=int(t.loc[t.eligible,'score'].idxmax())
    return t,daily,winner
