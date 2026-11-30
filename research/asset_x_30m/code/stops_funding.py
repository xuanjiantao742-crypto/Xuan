import pandas as pd, numpy as np, sys
sys.path.insert(0, sys.argv[2])
from features import load, build
from bt import pnl, trades, stats, apply_stop, funding_cost
from systems import sys_SR, sys_STF
df = load(sys.argv[1]); F = build(df); C = df.close
IS = slice('2024-01-01','2024-12-31'); OOS = slice('2025-01-01','2025-12-31')
print("### SR composite 1.5/0.5 with stops (fit 2024 -> test 2025 | fit 2025 -> test 2024)")
for stop, mb in [(None,None),(0.05,None),(0.08,None),(0.10,None),(0.15,None),(None,48*7),(0.10,48*7)]:
    line=f"stop={stop} maxbars={mb}: "
    for fit, te in [(IS,OOS),(OOS,IS)]:
        p = apply_stop(sys_SR(F, fit).loc[te], C.loc[te], stop, mb)
        s = stats(pnl(p, C.loc[te]), trades(p, C.loc[te]))
        line += f"| sharpe={s['sharpe']:.2f} ann={s['ann_ret']:.3f} dd={s['maxdd']:.3f} n={s['n_tr']} "
    print(line)
print("\n### funding stress (always pay), OOS 2025")
for nm, p in [('SR', sys_SR(F, IS).loc[OOS]), ('STF', sys_STF(F, IS).loc[OOS])]:
    r = pnl(p, C.loc[OOS])
    for f in [0.0, 0.0001, 0.0003]:
        net = r.net - funding_cost(p, f); d=net.resample('D').sum()
        print(f"{nm} funding {f*1e4:.0f}bp/8h: ann={net.sum():.3f} sharpe={d.mean()/d.std()*np.sqrt(365):.2f} exposure={(p!=0).mean():.2f}")
