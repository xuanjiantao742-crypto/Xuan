import pandas as pd, numpy as np, sys
sys.path.insert(0, sys.argv[2])
from features import load, build
from scipy.stats import binomtest
df = load(sys.argv[1]); F = build(df)
nxt = df.close.shift(-1)-df.open.shift(-1); up=(nxt>0); valid=nxt.notna(); yr=F.index.year
BE=1/1.85
print("Union rule: bet UP on next bar if ANY of mom_2/mom_4/mom_8/vwmom_8 <= its 1% quantile of the fit year")
for fit, te in [(2024,2025),(2025,2024)]:
    m = pd.Series(False, index=F.index)
    for f in ['mom_2','mom_4','mom_8','vwmom_8']:
        m |= F[f] <= F[f][yr==fit].quantile(0.01)
    mm = m&(yr==te)&valid; n=int(mm.sum()); k=int(up[mm].sum()); acc=k/n
    ci = binomtest(k,n).proportion_ci(0.95)
    print(f"  fit{fit}->test{te}: n={n} acc={acc:.4f} 95%CI=[{ci.low:.3f},{ci.high:.3f}] EV/bet={0.85*acc-(1-acc):+.4f} p(acc>BE)={binomtest(k,n,BE,alternative='greater').pvalue:.3f}")
    # flat-stake equity & max losing streak
    w = up[mm].values; pnl = np.where(w,0.85,-1.0); cum=np.cumsum(pnl)
    streak=0; mx=0
    for x in w:
        streak = 0 if x else streak+1; mx=max(mx,streak)
    print(f"     total={cum[-1]:+.1f}u  maxDD={np.min(cum-np.maximum.accumulate(cum)):+.1f}u  max losing streak={mx}")
