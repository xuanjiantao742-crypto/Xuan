"""Expanding-window walk-forward: re-select params each quarter using only data before the quarter."""
import pandas as pd, numpy as np, sys, itertools
sys.path.insert(0, sys.argv[2])
from features import load, build
from bt import pnl, trades, stats
from systems import sys_SR, sys_STF, SLOW
pd.set_option('display.width',250)
df = load(sys.argv[1]); F = build(df); C = df.close
qs = pd.date_range('2024-07-01','2026-01-01',freq='QS')
SR_GRID  = list(itertools.product(SLOW+['composite'], [1.0,1.5,2.0], [0.0,0.5]))
STF_GRID = list(itertools.product(['mom_6','mom_8','vwmom_8'], [0.005,0.01,0.025], [1,2,4,8]))
def sharpe(pos, sl):
    r = pnl(pos.loc[sl], C.loc[sl]).net.resample('D').sum(); return r.mean()/r.std()*np.sqrt(365) if r.std()>0 else -9
def wf(make, grid, nm, fixed=None):
    parts=[]; log=[]
    for a,b in zip(qs[:-1], qs[1:]):
        tr = slice('2024-01-01', a - pd.Timedelta('30min')); te = slice(a, b - pd.Timedelta('30min'))
        if fixed is not None: best = fixed
        else:
            sc = [(sharpe(make(tr,*g), tr), g) for g in grid]; best = max(sc)[1]
        parts.append(make(tr,*best).loc[te]); log.append((a.date(), best))
    pos = pd.concat(parts); sl = slice(qs[0], qs[-1]-pd.Timedelta('30min'))
    res = pnl(pos, C.loc[sl]); tr_ = trades(pos, C.loc[sl])
    return pos, res, tr_, log
out={}
for nm, make, grid, fixed in [
    ('SR  auto-select (25 cfg)', lambda tr,f,a,b: sys_SR(F,tr,f,a,b), SR_GRID, None),
    ('SR  fixed composite 1.5/0.5', lambda tr,f,a,b: sys_SR(F,tr,f,a,b), None, ('composite',1.5,0.5)),
    ('STF auto-select (36 cfg)', lambda tr,f,q,H: sys_STF(F,tr,f,q,H), STF_GRID, None),
    ('STF fixed vwmom_8 1% H4', lambda tr,f,q,H: sys_STF(F,tr,f,q,H), None, ('vwmom_8',0.01,4)),
]:
    pos,res,tr_,log = wf(make, grid, nm, fixed); out[nm]=res
    s = stats(res,tr_,nm)
    print(f"{nm:30s} WF-OOS 2024Q3-2025Q4: ann={s['ann_ret']:.3f} sharpe={s['sharpe']:.2f} maxdd={s['maxdd']:.3f} n_tr={s['n_tr']} win={s['win']:.2f} avg={s['avg_bp']:.1f}bp fees={s['fees']:.3f}")
    if fixed is None: print("   chosen per quarter:", [(str(d), g) for d,g in log])
    q = res.net.groupby(pd.PeriodIndex(res.index, freq='Q')).sum()*100
    print("   quarterly net %:", q.round(1).to_dict())
comb = out['SR  auto-select (25 cfg)'].net + out['STF auto-select (36 cfg)'].net
d = comb.resample('D').sum(); cum=comb.cumsum()
print(f"\nCOMBINED auto WF-OOS: ann={comb.sum()/1.5:.3f} sharpe={d.mean()/d.std()*np.sqrt(365):.2f} maxdd={(cum-cum.cummax()).min():.3f}")
