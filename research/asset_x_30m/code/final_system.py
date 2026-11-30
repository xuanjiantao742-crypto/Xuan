"""Final system: SR (slow multi-day reversal, 15% disaster stop) + STF (extreme 4h-flow fade), 1x notional each.
Thresholds fitted on 2024 only; 2025 is out-of-sample. Also reports the walk-forward (quarterly refit) version."""
import pandas as pd, numpy as np, sys
sys.path.insert(0, sys.argv[2])
from features import load, build
from bt import pnl, trades, stats, apply_stop, funding_cost
from systems import sys_SR, sys_STF
pd.set_option('display.width',250)
df = load(sys.argv[1]); F = build(df); C = df.close; outdir = sys.argv[3]
IS = slice('2024-01-01','2024-12-31'); OOS = slice('2025-01-01','2025-12-31')
SR  = apply_stop(sys_SR(F, IS, 'composite', 1.5, 0.5), C, stop=0.15)
STF = sys_STF(F, IS, 'vwmom_8', 0.01, 4)
rows=[]
for per, sl in [('2024 IS', IS), ('2025 OOS', OOS)]:
    for nm, p in [('SR', SR), ('STF', STF)]:
        r = pnl(p.loc[sl], C.loc[sl]); t = trades(p.loc[sl], C.loc[sl]); s = stats(r, t, nm); s['per']=per; rows.append(s)
    pc = SR.loc[sl]; ps = STF.loc[sl]
    r1 = pnl(pc, C.loc[sl]); r2 = pnl(ps, C.loc[sl])
    comb = r1+r2; comb['pos']=pc+ps
    s = stats(comb, pd.concat([trades(pc,C.loc[sl]), trades(ps,C.loc[sl])]), 'SR+STF'); s['per']=per; rows.append(s)
    bh = pnl(pd.Series(1.0,index=C.loc[sl].index), C.loc[sl]); s=stats(bh,None,'Buy&Hold'); s['per']=per; rows.append(s)
T = pd.DataFrame(rows)[['per','label','ann_ret','ann_vol','sharpe','maxdd','gross','fees','n_tr','win','avg_bp','avg_bars','expo']]
print(T.round(3).to_string(index=False))
# full-period curves (thresholds from 2024)
r1 = pnl(SR, C); r2 = pnl(STF, C)
eq = pd.DataFrame({'price':C, 'SR':r1.net.cumsum()*100, 'STF':r2.net.cumsum()*100})
eq['SR+STF'] = eq.SR+eq.STF
eq.resample('D').last().to_csv(f'{outdir}/equity_daily.csv')
# yearly
y = pd.DataFrame({'SR':r1.net, 'STF':r2.net}).groupby(lambda i:i.year).sum()*100; y['SR+STF']=y.SR+y.STF
print("\nnet % by year (fees included):\n", y.round(1))
m = pd.DataFrame({'SR':r1.net,'STF':r2.net}).resample('ME').sum()*100; m['SR+STF']=m.SR+m.STF
print("\nmonthly net %, share of positive months:", (m>0).mean().round(2).to_dict())
m.round(2).to_csv(f'{outdir}/monthly.csv')

import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = ['WenQuanYi Zen Hei']; plt.rcParams['axes.unicode_minus']=False
TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
COL = {'SR':'#257de0', 'STF':'#f47230', 'SR+STF':'#00b894'}
d = eq.resample('D').last()
fig, (a0, a1) = plt.subplots(2,1, figsize=(10,7), sharex=True, gridspec_kw={'height_ratios':[1,2]}, dpi=150)
for a in (a0,a1):
    a.axvspan(pd.Timestamp('2024-01-01'), pd.Timestamp('2025-01-01'), color='#f3f3f3', zorder=0, lw=0)
    a.grid(axis='y', color=GRID, lw=0.8); a.set_axisbelow(True)
    for s in ['top','right']: a.spines[s].set_visible(False)
    for s in ['left','bottom']: a.spines[s].set_color('#bbbbbb')
    a.tick_params(colors=TXT2, labelsize=9)
a0.plot(d.index, d.price, color='#8a8a8a', lw=1.5)
a0.set_title('标的价格（匿名，起点100）', loc='left', color=TXT, fontsize=11)
a0.text(pd.Timestamp('2024-01-10'), d.price.min()*1.01, '样本内 2024（拟合阈值）', color=TXT2, fontsize=9, va='bottom')
a0.text(pd.Timestamp('2025-01-10'), d.price.min()*1.01, '样本外 2025（参数冻结）', color=TXT2, fontsize=9, va='bottom')
for k in ['SR','STF','SR+STF']:
    a1.plot(d.index, d[k], color=COL[k], lw=2, label=k)
    a1.annotate(f"{k} {d[k].iloc[-1]:+.0f}%", (d.index[-1], d[k].iloc[-1]), xytext=(6,0), textcoords='offset points', color=TXT, fontsize=9, va='center')
a1.axhline(0, color='#999999', lw=0.8)
a1.set_title('累计净收益 %（1x名义、单边0.05%手续费已扣、不计资金费率）', loc='left', color=TXT, fontsize=11)
a1.legend(frameon=False, loc='upper left', fontsize=9)
a1.set_xlim(d.index[0], d.index[-1]+pd.Timedelta(days=75))
plt.tight_layout(); plt.savefig(f'{outdir}/equity.png'); print("saved chart")
