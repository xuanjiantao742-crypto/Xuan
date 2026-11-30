"""Final candidate systems, parameterised so thresholds are always fitted on a given training window."""
import pandas as pd, numpy as np
from bt import hold_signal, hysteresis

SLOW = ['mom_336','mom_672','ema_96_336','ema_192_672']

def slow_z(F, train):
    Z = {f: (F[f]-F[f].loc[train].mean())/F[f].loc[train].std() for f in SLOW}
    comp = sum(Z.values())/len(SLOW)
    Z['composite'] = comp/comp.loc[train].std()
    return Z

def sys_SR(F, train, feat='composite', ein=1.5, eout=0.5, delay=0):
    z = slow_z(F, train)[feat]
    pos = hysteresis(z, ein, eout, contrarian=True)
    return pos.shift(delay).fillna(0) if delay else pos

def sys_STF(F, train, feat='vwmom_8', q=0.01, H=4, delay=0):
    x = F[feat]; lo, hi = x.loc[train].quantile(q), x.loc[train].quantile(1-q)
    sig = pd.Series(0.0, index=x.index); sig[x>=hi] = -1; sig[x<=lo] = 1
    pos = hold_signal(sig.shift(delay).fillna(0) if delay else sig, H)
    return pos
