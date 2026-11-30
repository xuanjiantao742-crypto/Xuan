import pandas as pd, numpy as np, sys, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, sys.argv[2])
from features import load, build
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
df = load(sys.argv[1]); F = build(df)
nxt = df.close.shift(-1)-df.open.shift(-1); up=(nxt>0).astype(int); valid=nxt.notna()
BE=1/1.85; ev=lambda p: 0.85*p-(1-p)
yr = F.index.year
print("### A) pre-registered rule from the trading research: fade extreme vwmom_8 / mom_8 (1% tails, thresholds from fit year)")
for feat in ['vwmom_8','mom_8','mom_2','mom_4']:
    for fit, te in [(2024,2025),(2025,2024)]:
        x=F[feat]; lo,hi = x[yr==fit].quantile([0.01,0.99])
        for nm, m, d in [('dump->UP', x<=lo, 1), ('pump->DOWN', x>=hi, 0)]:
            mm = m&(yr==te)&valid; n=int(mm.sum()); acc = (up[mm]==d).mean()
            p = binomtest(int(round(acc*n)), n, BE, alternative='greater').pvalue
            lo95 = binomtest(int(round(acc*n)), n).proportion_ci(0.95).low
            print(f"  {feat:8s} fit{fit}->test{te} {nm:10s} n={n:4d} acc={acc:.4f} 95%CI_low={lo95:.3f} EV/bet={ev(acc):+.4f}  p(acc>BE)={p:.3f}")
print("\n### B) ML: train on 2024, bet on 2025 only when model confidence is in the top-k% (k chosen a priori)")
cols=[c for c in F.columns]
X=F[cols].copy(); X['hour_s']=np.sin(2*np.pi*X.hour/24); X['hour_c']=np.cos(2*np.pi*X.hour/24)
ok = X.notna().all(axis=1)&valid
tr = ok&(yr==2024); te = ok&(yr==2025)
models = {'logit': (LogisticRegression(C=0.05, max_iter=2000), True),
          'hgb': (HistGradientBoostingClassifier(max_depth=3, learning_rate=0.03, max_iter=300, min_samples_leaf=200, l2_regularization=1.0), False)}
for nm,(mdl,scale) in models.items():
    sc = StandardScaler().fit(X[tr]) if scale else None
    Xtr = sc.transform(X[tr]) if scale else X[tr]; Xte = sc.transform(X[te]) if scale else X[te]
    mdl.fit(Xtr, up[tr]); ptr = mdl.predict_proba(Xtr)[:,1]; pte = mdl.predict_proba(Xte)[:,1]
    print(f"  {nm}: train acc={((ptr>0.5)==up[tr]).mean():.4f}  test acc (all bars)={((pte>0.5)==up[te]).mean():.4f}")
    conf_tr = np.abs(ptr-0.5); conf_te = np.abs(pte-0.5)
    for k in [0.5,0.2,0.1,0.05,0.02,0.01]:
        thr = np.quantile(conf_tr, 1-k)   # threshold fixed on train
        m = conf_te>=thr; n=int(m.sum())
        if n==0: continue
        acc = ((pte[m]>0.5)==up[te].values[m]).mean()
        acc_tr = ((ptr[conf_tr>=thr]>0.5)==up[tr].values[conf_tr>=thr]).mean()
        print(f"     top {k*100:4.1f}% conf: train acc={acc_tr:.4f} | test n={n:5d} acc={acc:.4f} EV/bet={ev(acc):+.4f}")
print("\n### C) What a real edge would need: P(losing money over a year) for given accuracy and #bets (Monte Carlo)")
rng=np.random.default_rng(1)
for p in [0.55,0.56,0.58,0.60]:
    for n in [80,160,400]:
        w = rng.binomial(n, p, 200000); pnl = 0.85*w-(n-w)
        print(f"  acc={p:.2f} bets={n:4d}: EV={n*ev(p):+6.1f}u  P(loss)={(pnl<0).mean():.3f}  5%-quantile={np.percentile(pnl,5):+.1f}u")
