import pandas as pd, numpy as np, sys
sys.path.insert(0, sys.argv[2])
from features import load, build, targets
df = load(sys.argv[1]); F = build(df); T = targets(df)
F = F.drop(columns=['hour','dow'])
hs = [1,2,4,8,16,48]
rows=[]
for per in ['2024','2025']:
    Fp = F.loc[per]; Tp = T.loc[per]
    Fr = Fp.rank(); 
    for hh in hs:
        tr = Tp[f'f{hh}'].rank()
        ic = Fr.corrwith(tr)
        n = Tp[f'f{hh}'].notna().sum()
        for f in F.columns:
            rows.append((f, per, hh, ic[f], ic[f]*np.sqrt(n/hh)))
R = pd.DataFrame(rows, columns=['f','per','h','ic','t'])
P = R.pivot_table(index='f', columns=['h','per'], values='t')
pd.set_option('display.width',250)
print("approx t-stats of rank IC (t = IC*sqrt(N/h)); 2024=IS, 2025=OOS")
print(P.round(1).to_string())
# consistency: same sign and |t|>2 in IS
I = R.pivot_table(index=['f','h'], columns='per', values='t')
good = I[(I['2024'].abs()>2.5)]
good = good.assign(same=np.sign(good['2024'])==np.sign(good['2025']))
print("\nIS |t|>2.5: count", len(good), " same sign OOS:", good.same.sum())
print(good.sort_values('2024', key=abs, ascending=False).round(2).head(40).to_string())
I.to_csv(sys.argv[3])
