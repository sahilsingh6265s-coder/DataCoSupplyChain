import pandas as pd, json, sys
from pathlib import Path

def analyze(path):
    d=pd.read_csv(path,encoding='latin1',compression='infer')
    mapping={'Order Id':'id','Customer Id':'customer','order date (DateOrders)':'date','shipping date (DateOrders)':'ship','Shipping Mode':'mode','Delivery Status':'delivery','Order Status':'status','Late_delivery_risk':'late','Days for shipping (real)':'actual','Days for shipment (scheduled)':'scheduled'}
    o=d[list(mapping)].rename(columns=mapping)
    for c in ['date','ship']: o[c]=pd.to_datetime(o[c],errors='raise')
    assert not o.groupby('id').nunique(dropna=False).gt(1).any(axis=1).any(), 'Conflicting order metadata'
    o=o.drop_duplicates('id').copy(); o['delay']=o.actual-o.scheduled
    e=o[o.delivery.isin(['Late delivery','Advance shipping','Shipping on time']) & ~o.status.isin(['CANCELED'])].copy()
    assert (e.late==(e.delivery=='Late delivery').astype(int)).all()
    modes=e.groupby('mode').agg(orders=('id','size'),late=('late','sum'),rate=('late','mean'),mean_delay=('delay','mean')).reset_index().sort_values('rate',ascending=False)
    v=o[~o.status.isin(['CANCELED']) & (o.delivery!='Shipping canceled')].sort_values(['date','id'])
    first=v.drop_duplicates('customer'); first=first[first.id.isin(e.id)&(first.ship>=first.date)].copy()
    later=v[['id','customer','date']].merge(first[['id','customer','ship']],on='customer',suffixes=('_next','_first'))
    later=later[(later.id_next!=later.id_first)&(later.date>later.ship)]
    first['next']=first.customer.map(later.groupby('customer').date.min()); end=o.date.max(); ret=[]
    for w in (30,60,90):
        cutoff=first.ship+pd.Timedelta(days=w); c=first[cutoff<=end].copy(); c['repeat']=c['next'].notna()&(c['next']<=cutoff.loc[c.index])
        for k,g in c.groupby('late'):
            ret.append(dict(days=w,cohort='Late' if k else 'Not late',customers=len(g),repeat=int(g.repeat.sum()),rate=float(g.repeat.mean())))
    return dict(lines=len(d),orders=len(o),customers=o.customer.nunique(),eligible=len(e),late=int(e.late.sum()),rate=float(e.late.mean()),start=str(o.date.min()),end=str(end),modes=modes.to_dict('records'),retention=ret)
if __name__=='__main__':
    result=analyze(sys.argv[1]); Path(__file__).with_name('results.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
