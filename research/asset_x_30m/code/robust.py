import pandas as pd, numpy as np, sys, itertools
sys.path.insert(0, sys.argv[2])
from features import load, build
from bt import pnl, trades, stats
from systems import sys_SR, sys_STF
pd.set_option('display.width',250)
df = load(sys.argv[1]); F = build(df); C = df.close
IS = slice('2024-01-01','2024-12-31'); OOS = slice('2025-01-01','2025-12-31')
def S(pos, sl, lab, slip=0.0):
    p=pos.loc[sl]; c=C.loc[sl]; r=pnl(p,c,slip=slip); t=trades(p,c,slip=slip); s=stats(r,t,lab); return s, r, t

cands = {
 'SR(composite,1.5/0.5)': lambda tr, d=0: sys_SR(F, tr, 'composite', 1.5, 0.5, d),
 'SR(IS-best ema_96_336,1.5/0.5)': lambda tr, d=0: sys_SR(F, tr, 'ema_96_336', 1.5, 0.5, d),
 'STF(vwmom_8,1%,H4)': lambda tr, d=0: sys_STF(F, tr, 'vwmom_8', 0.01, 4, d),
}
print("### 1) base, 1-bar delay, extra slippage (OOS 2025, thresholds fit on 2024)")
rows=[]
for nm, fn in cands.items():
    for d in [0,1,2]:
        for slip in [0.0, 0.0002, 0.0005]:
            s,_,_ = S(fn(IS, d), OOS, f'{nm}|delay={d}|slip={slip*1e4:.0f}bp', slip); rows.append(s)
print(pd.DataFrame(rows)[['label','ann_ret','sharpe','maxdd','n_tr','win','avg_bp','fees']].round(3).to_string(index=False))

print("\n### 2) long/short decomposition (OOS)")
for nm, fn in cands.items():
    pos = fn(IS)
    for side in [1,-1]:
        p = pos.where(np.sign(pos)==side, 0.0)
        s,_,_ = S(p, OOS, f'{nm}|{"long" if side==1 else "short"}'); 
        print(f"{s['label']:45s} ann_ret={s['ann_ret']:.3f} n_tr={s.get('n_tr',0)} win={s.get('win',np.nan):.2f} avg_bp={s.get('avg_bp',np.nan):.1f}")

print("\n### 3) reverse split: fit on 2025, test on 2024")
for nm, fn in cands.items():
    s,_,_ = S(fn(OOS), IS, nm); print(f"{nm:35s} sharpe={s['sharpe']:.2f} ann={s['ann_ret']:.3f} maxdd={s['maxdd']:.3f} n_tr={s['n_tr']}")

print("\n### 4) OOS trade list concentration (SR composite)")
s, r, t = S(cands['SR(composite,1.5/0.5)'](IS), OOS, 'x')
print(t.assign(ret_pct=(t.ret*100).round(2)).drop(columns='ret').to_string(index=False))
print("sum of top-3 trades / total:", round(t.ret.nlargest(3).sum()/t.ret.sum(),2), " worst trade %:", round(t.ret.min()*100,2))
# max adverse excursion within SR trades
pos = cands['SR(composite,1.5/0.5)'](IS)
print("\n### 5) monthly net PnL % (OOS) SR / STF / combined(1x each)")
_, rA, _ = S(cands['SR(composite,1.5/0.5)'](IS), OOS, 'a'); _, rB, _ = S(cands['STF(vwmom_8,1%,H4)'](IS), OOS, 'b')
m = pd.DataFrame({'SR':rA.net.resample('ME').sum()*100, 'STF':rB.net.resample('ME').sum()*100})
m['comb']=m.SR+m.STF; print(m.round(2).to_string())
print("daily corr SR vs STF:", round(rA.net.resample('D').sum().corr(rB.net.resample('D').sum()),3))

print("\n### 6) stationary block bootstrap of OOS daily PnL -> Sharpe CI & P(Sharpe<=0)")
rng = np.random.default_rng(0)
def boot(daily, B=5000, L=10):
    x = daily.values; n=len(x); out=np.empty(B)
    for b in range(B):
        idx=[]; 
        while len(idx)<n:
            s0=rng.integers(n); l=rng.geometric(1/L); idx.extend([(s0+k)%n for k in range(l)])
        y=x[idx[:n]]; out[b]=y.mean()/y.std()*np.sqrt(365) if y.std()>0 else 0
    return np.percentile(out,[2.5,50,97.5]), (out<=0).mean()
for nm, rr in [('SR', rA), ('STF', rB), ('comb', None)]:
    d = (rA.net+rB.net).resample('D').sum() if rr is None else rr.net.resample('D').sum()
    ci, p0 = boot(d); print(f"{nm:5s} OOS Sharpe 95%CI={np.round(ci,2)}  P(Sharpe<=0)={p0:.3f}")
