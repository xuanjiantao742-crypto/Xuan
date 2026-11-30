import pandas as pd, numpy as np, sys
df = pd.read_csv(sys.argv[1], parse_dates=['timestamp']).set_index('timestamp')
r = np.log(df.close).diff()
df['r']=r
for name, sub in [('ALL',df),('2024',df.loc['2024']),('2025',df.loc['2025'])]:
    rr = sub.r.dropna()
    ac = [rr.autocorr(l) for l in range(1,11)]
    n=len(rr)
    print(name, "n=",n," AC lags1-10:", np.round(ac,4), " 2se=%.4f"%(2/np.sqrt(n)))
    # variance ratio
    lr = np.log(sub.close)
    for q in [2,4,8,16,48,96,336]:
        vq = lr.diff(q).var()/(q*rr.var())
        print(f"  VR({q})={vq:.3f}", end='')
    print()
    # abs return autocorr (vol clustering)
    print("  |r| AC1,AC48:", round(rr.abs().autocorr(1),3), round(rr.abs().autocorr(48),3))
    # sign autocorr
    s=np.sign(rr)
    print("  sign AC1:", round(s.autocorr(1),4), " P(up)=%.4f"%(rr>0).mean())
# hour of day
df['hh']=df.index.hour+df.index.minute/60
g = df.groupby([df.index.year,'hh']).r.agg(['mean','std','count'])
g['t']=g['mean']/(g['std']/np.sqrt(g['count']))
tab = g['t'].unstack(0)
tab['mean24_bp']=df.loc['2024'].groupby('hh').r.mean()*1e4
tab['mean25_bp']=df.loc['2025'].groupby('hh').r.mean()*1e4
tab['std_bp']=df.groupby('hh').r.std()*1e4
tab['up24']=df.loc['2024'].groupby('hh').r.apply(lambda x:(x>0).mean())
tab['up25']=df.loc['2025'].groupby('hh').r.apply(lambda x:(x>0).mean())
print(tab.round(3).to_string())
print("corr of hour mean ret 2024 vs 2025:", np.corrcoef(tab.mean24_bp, tab.mean25_bp)[0,1])
print("corr of hour up% 2024 vs 2025:", np.corrcoef(tab.up24, tab.up25)[0,1])
# DOW
dw = df.groupby([df.index.year, df.index.dayofweek]).r.agg(lambda x: x.mean()*1e4).unstack(0)
print("DOW mean bp:\n", dw.round(3))
# volume by hour
print("vol by hour corr w/ std:", np.corrcoef(df.groupby('hh').volume.mean(), tab.std_bp)[0,1])
