"""30m event contract: bet on sign of bar t+1 (close vs open) using info <= close of bar t.
Win +0.85, lose -1, tie (close==open) counts as loss. Breakeven accuracy = 1/1.85 = 54.05%."""
import pandas as pd, numpy as np, sys
sys.path.insert(0, sys.argv[2])
from features import load, build
from scipy.stats import binomtest
pd.set_option('display.width',250)
df = load(sys.argv[1]); F = build(df)
nxt = df.close.shift(-1) - df.open.shift(-1)   # bar t+1 close-open (open[t+1]==close[t])
up = (nxt>0).astype(float); dn = (nxt<0).astype(float); valid = nxt.notna()
BE = 1/1.85
IS = F.index.year==2024; OOS = F.index.year==2025
def ev(p): return 0.85*p - (1-p)
print(f"breakeven accuracy = {BE:.4f}")
print(f"base rates: P(up) 2024={up[IS&valid].mean():.4f} 2025={up[OOS&valid].mean():.4f}; ties={int(((nxt==0)&valid).sum())}")
print(f"naive 'always up' EV/bet: 2024={ev(up[IS&valid].mean()):.4f}, 2025={ev(up[OOS&valid].mean()):.4f}")
print(f"naive 'repeat last bar' acc: 2024={((np.sign(df.r)==np.sign(nxt))[IS&valid]).mean():.4f} 2025={((np.sign(df.r)==np.sign(nxt))[OOS&valid]).mean():.4f}")

# ---- single-feature tail scan: each tail is a separate rule; direction learned on IS ----
rows=[]
feats = [c for c in F.columns if c not in ('hour','dow')]
for f in feats:
    x = F[f]; xi = x[IS&valid]
    if xi.nunique()<20: 
        cuts=[('eq',v) for v in sorted(xi.dropna().unique())]
    else:
        cuts=[]
        for q in [0.005,0.01,0.025,0.05,0.10,0.25,0.5]:
            cuts += [('le',xi.quantile(q),q), ('ge',xi.quantile(1-q),q)]
    for cut in cuts:
        m = (x<=cut[1]) if cut[0]=='le' else (x>=cut[1]) if cut[0]=='ge' else (x==cut[1])
        mi = m&IS&valid; mo = m&OOS&valid
        if mi.sum()<30: continue
        pu = up[mi].mean(); d = 1 if pu>=dn[mi].mean() else -1
        acc_i = (up if d==1 else dn)[mi].mean(); acc_o = (up if d==1 else dn)[mo].mean() if mo.sum()>0 else np.nan
        rows.append(dict(rule=f"{f} {cut[0]} q={cut[2] if len(cut)>2 else cut[1]}", dir='UP' if d==1 else 'DOWN',
                         n_is=int(mi.sum()), acc_is=acc_i, n_oos=int(mo.sum()), acc_oos=acc_o))
# hour-of-day slots
for h in sorted(F.hour.unique()):
    m = F.hour==h; mi=m&IS&valid; mo=m&OOS&valid
    d = 1 if up[mi].mean()>=dn[mi].mean() else -1
    rows.append(dict(rule=f"hour=={h}", dir='UP' if d==1 else 'DOWN', n_is=int(mi.sum()), acc_is=(up if d==1 else dn)[mi].mean(),
                     n_oos=int(mo.sum()), acc_oos=(up if d==1 else dn)[mo].mean()))
R = pd.DataFrame(rows)
R['p_is'] = [binomtest(int(round(a*n)), n, 0.5, alternative='greater').pvalue for a,n in zip(R.acc_is,R.n_is)]
print(f"\nrules tested: {len(R)}")
sel = R[(R.acc_is>BE)&(R.p_is<0.01)].copy()
sel['p_oos_vs_BE'] = [binomtest(int(round(a*n)), n, BE, alternative='greater').pvalue if n>0 else np.nan for a,n in zip(sel.acc_oos, sel.n_oos)]
sel['ev_oos'] = ev(sel.acc_oos)
print(f"IS-selected (acc_is>54.05% and binomial p<0.01 vs 50%): {len(sel)}")
print(sel.sort_values('acc_is',ascending=False).round(4).to_string(index=False))
print(f"\nOf these, OOS acc > breakeven: {(sel.acc_oos>BE).sum()}/{len(sel)};  OOS significantly > breakeven (p<0.05): {(sel.p_oos_vs_BE<0.05).sum()}")
print(f"mean OOS acc of selected (bet-weighted): {(sel.acc_oos*sel.n_oos).sum()/sel.n_oos.sum():.4f}")
# how many IS rules would beat breakeven by chance?  compare with OOS
print(f"\nAll rules: frac acc_is>BE = {(R.acc_is>BE).mean():.3f}; frac acc_oos>BE = {(R.acc_oos>BE).mean():.3f}")
R.to_csv(sys.argv[3], index=False)
