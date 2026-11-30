import pandas as pd, numpy as np, sys
df = pd.read_csv(sys.argv[1], parse_dates=['timestamp'])
print(df.dtypes); print(df.describe().T)
ts = df.timestamp
d = ts.diff().dropna()
print("interval counts:", d.value_counts().head())
print("dupes:", ts.duplicated().sum(), "nans:", df.isna().sum().sum())
# open == prev close?
oc = (df.open.iloc[1:].values - df.close.iloc[:-1].values)
print("open!=prevclose count:", (np.abs(oc)>1e-9).sum())
print("high<max(o,c):", (df.high < df[['open','close']].max(axis=1)-1e-9).sum(), " low>min:", (df.low > df[['open','close']].min(axis=1)+1e-9).sum())
r = np.log(df.close).diff()
print("ret stats: mean %.2e std %.4f skew %.2f kurt %.2f" % (r.mean(), r.std(), r.skew(), r.kurt()))
print("zero-return bars:", (r==0).sum())
print("top abs returns:\n", df.assign(r=r).loc[r.abs().nlargest(8).index, ['timestamp','open','high','low','close','volume','r']])
print("vol zero:", (df.volume<=0).sum())
# monthly close
m = df.set_index('timestamp').close.resample('ME').last()
print(m.round(2).to_string())
# close at bound behaviour: how often close==high or close==low
print("close==high frac", (df.close==df.high).mean(), "close==low frac", (df.close==df.low).mean(), "open==low", (df.open==df.low).mean(), "open==high",(df.open==df.high).mean())
# decimals
print("price decimals sample:", df.close.astype(str).str.split('.').str[1].str.len().value_counts().head())
