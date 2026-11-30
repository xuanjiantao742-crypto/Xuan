import pandas as pd, numpy as np, sys
sys.path.insert(0, sys.argv[2])
from features import load, build
from bt import trades
from systems import sys_SR
df = load(sys.argv[1]); F = build(df); C = df.close
IS = slice('2024-01-01','2024-12-31'); OOS = slice('2025-01-01','2025-12-31')
for fit, te, nm in [(IS,OOS,'fit24->test25'),(OOS,IS,'fit25->test24')]:
    p = sys_SR(F, fit).loc[te]; t = trades(p, C.loc[te])
    maes=[]
    for _,r in t.iterrows():
        seg = df.loc[r.entry:r.exit]; e = C.loc[r.entry]
        adverse = (seg.low.min()/e-1) if r.side>0 else -(seg.high.max()/e-1)
        maes.append(adverse)
    t['MAE_%']=np.round(np.array(maes)*100,2); t['ret_%']=(t.ret*100).round(2)
    print(nm); print(t[['entry','side','bars','MAE_%','ret_%']].to_string(index=False))
    print("MAE quantiles %:", np.round(np.percentile(t['MAE_%'],[50,25,10,0]),2))
