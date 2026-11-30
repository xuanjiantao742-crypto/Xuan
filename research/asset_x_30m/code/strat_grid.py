import pandas as pd, numpy as np, sys, itertools
sys.path.insert(0, sys.argv[2])
from features import load, build
from bt import pnl, trades, stats, hold_signal, hysteresis
pd.set_option('display.width',250); pd.set_option('display.max_columns',30)
df = load(sys.argv[1]); F = build(df); C = df.close
IS = slice('2024-01-01','2024-12-31'); OOS = slice('2025-01-01','2025-12-31')

def evalpos(pos, lab):
    out=[]
    for nm, sl in [('IS',IS),('OOS',OOS)]:
        p = pos.loc[sl]; c = C.loc[sl]
        # flatten at period end so trades are clean
        res = pnl(p, c); tr = trades(p, c)
        s = stats(res, tr, lab); s['per']=nm; out.append(s)
    return out

rows=[]
# ---------- A: short-term extreme fade ----------
for f, q, H in itertools.product(['mom_6','mom_8','vwmom_8'], [0.005,0.01,0.025,0.05], [1,2,4,8]):
    x = F[f]; lo, hi = x.loc[IS].quantile(q), x.loc[IS].quantile(1-q)
    sig = pd.Series(0.0, index=x.index); sig[x>=hi] = -1; sig[x<=lo] = 1
    pos = hold_signal(sig, H)
    rows += evalpos(pos, f'A|{f}|q={q}|H={H}')
# ---------- B: slow multi-day reversal ----------
slow = ['mom_336','mom_672','ema_96_336','ema_192_672']
Z = {}
for f in slow:
    x = F[f]; Z[f] = (x - x.loc[IS].mean())/x.loc[IS].std()
Z['composite'] = sum(Z[f] for f in slow)/len(slow)
Z['composite'] = Z['composite']/Z['composite'].loc[IS].std()
for f, ein, eout in itertools.product(list(Z), [0.5,1.0,1.5,2.0], [0.0,0.5]):
    if eout>=ein: continue
    pos = hysteresis(Z[f], ein, eout, contrarian=True)
    rows += evalpos(pos, f'B|{f}|in={ein}|out={eout}')
# ---------- C: trend following baseline (opposite of B) + Donchian breakout ----------
for f, ein, eout in itertools.product(['ema_48_192','ema_96_336','ema_192_672'], [0.5,1.0], [0.0]):
    x=F[f]; z=(x-x.loc[IS].mean())/x.loc[IS].std()
    pos = hysteresis(z, ein, eout, contrarian=False)
    rows += evalpos(pos, f'C-trend|{f}|in={ein}')
for k in [48,96,336]:
    hi = df.high.rolling(k).max().shift(1); lo = df.low.rolling(k).min().shift(1)
    mid = (hi+lo)/2
    v = np.zeros(len(C)); cur=0
    cc=C.values; hv=hi.values; lv=lo.values; mv=mid.values
    for t in range(len(C)):
        if np.isnan(hv[t]): continue
        if cc[t]>hv[t]: cur=1
        elif cc[t]<lv[t]: cur=-1
        elif cur==1 and cc[t]<mv[t]: cur=0
        elif cur==-1 and cc[t]>mv[t]: cur=0
        v[t]=cur
    rows += evalpos(pd.Series(v,index=C.index), f'C-donchian|{k}')
R = pd.DataFrame(rows)
W = R.pivot_table(index='label', columns='per', values=['sharpe','ann_ret','maxdd','n_tr','win','avg_bp','fees'])
W.columns = [f'{a}_{b}' for a,b in W.columns]
W = W[['sharpe_IS','sharpe_OOS','ann_ret_IS','ann_ret_OOS','maxdd_IS','maxdd_OOS','n_tr_IS','n_tr_OOS','win_IS','win_OOS','avg_bp_IS','avg_bp_OOS','fees_IS','fees_OOS']]
W.to_csv(sys.argv[3])
for fam in ['A|','B|','C-']:
    sub = W[W.index.str.startswith(fam)].sort_values('sharpe_IS', ascending=False)
    print(f"\n===== family {fam}  ({len(sub)} configs)  sorted by IS Sharpe =====")
    print(sub.round(3).to_string())
    print(f"corr(IS sharpe, OOS sharpe) = {sub.sharpe_IS.corr(sub.sharpe_OOS):.2f};  OOS sharpe>0 fraction = {(sub.sharpe_OOS>0).mean():.2f}; median OOS sharpe {sub.sharpe_OOS.median():.2f}")
