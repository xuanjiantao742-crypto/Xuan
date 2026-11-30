import pandas as pd, numpy as np, sys
sys.path.insert(0, sys.argv[2])
from features import load, build, targets
df = load(sys.argv[1]); F = build(df); T = targets(df)
F = F.drop(columns=['hour','dow'])
# quantile thresholds fixed on IS only (2024), applied to OOS
IS, OOS = F.loc['2024'], F.loc['2025']
rows=[]
for f in F.columns:
    x_is = IS[f].dropna()
    if x_is.nunique() < 20: continue
    for q in [0.01, 0.05, 0.10]:
        lo, hi = x_is.quantile(q), x_is.quantile(1-q)
        for hh in [1,2,4,8,16,48]:
            tg = f'f{hh}'
            res=[]
            for per, Fp in [('IS',IS),('OOS',OOS)]:
                Tp = T.loc[Fp.index, tg]
                top = Tp[Fp[f]>=hi]; bot = Tp[Fp[f]<=lo]
                # long-short spread in bp, sign = +1 means "follow" (top up)
                spread = (top.mean()-bot.mean())/2*1e4
                if len(top)<5 or len(bot)<5:
                    res += [np.nan, np.nan, len(top)+len(bot)]; continue
                se = np.sqrt(top.var()/len(top)+bot.var()/len(bot))/2*1e4*np.sqrt(hh)  # overlap adj
                res += [spread, spread/se, len(top)+len(bot)]
            rows.append((f,q,hh,*res))
R = pd.DataFrame(rows, columns=['f','q','h','IS_bp','IS_t','IS_n','OOS_bp','OOS_t','OOS_n'])
# per-trade edge after fee: |spread| - 10bp
R['IS_net'] = R.IS_bp.abs()-10
R['OOS_signed'] = R.OOS_bp*np.sign(R.IS_bp)   # OOS edge in the direction learned IS
R['OOS_net'] = R.OOS_signed - 10
pd.set_option('display.width',250)
print("Total tests:", len(R))
print("IS |t|>3:", (R.IS_t.abs()>3).sum(), "| expected under null ~", round(len(R)*0.0027,1))
sel = R[(R.IS_t.abs()>2.5)].sort_values('IS_t', key=abs, ascending=False)
print("\nIS-selected (|t|>2.5) -> OOS in learned direction:")
print(sel.round(2).to_string(index=False))
print("\nOOS-signed mean over selected:", sel.OOS_signed.mean().round(2), "bp; frac positive:", (sel.OOS_signed>0).mean().round(2))
print("\nBest IS net-of-fee candidates (IS |spread|>10bp and |t|>2):")
print(R[(R.IS_net>0)&(R.IS_t.abs()>2)].sort_values('IS_net',ascending=False).round(2).head(30).to_string(index=False))
R.to_csv(sys.argv[3], index=False)
