# Daily non-overlapping check of the slow reversal factor with Newey-West SE
import pandas as pd, numpy as np, sys
sys.path.insert(0, sys.argv[2])
from features import load, build
import statsmodels.api as sm
df = load(sys.argv[1]); F = build(df)
# sample at 00:00 UTC each day: factor at last bar close (23:30), next-day return
d = pd.DataFrame({'sig': F['ema_192_672'], 'mom336': F['mom_336'], 'mom672':F['mom_672'], 'ema96':F['ema_96_336']})
d['fwd24h'] = df.lc.shift(-48) - df.lc
d = d[(d.index.hour==23)&(d.index.minute==30)].dropna()
for per in ['2024','2025',None]:
    x = d if per is None else d.loc[per]
    for col in ['sig','ema96','mom336','mom672']:
        X = sm.add_constant(x[col]); m = sm.OLS(x.fwd24h, X).fit(cov_type='HAC', cov_kwds={'maxlags':14})
        print(per or 'ALL', col, "n=%d beta=%.5f t_HAC=%.2f  (naive t=%.2f)" % (len(x), m.params[col], m.tvalues[col], sm.OLS(x.fwd24h,X).fit().tvalues[col]))
# count distinct episodes where sig in IS 10% tails
s = F['ema_192_672'].dropna()
lo, hi = s.loc['2024'].quantile([.1,.9])
flag = ((s>hi)|(s<lo)).astype(int)
ep = ((flag.diff()==1)).sum()
print("number of separate tail episodes (10%):", ep, " by year:", (flag.diff()==1).groupby(flag.index.year).sum().to_dict())
