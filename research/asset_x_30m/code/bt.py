"""Bar-level backtester. pos[t] is decided at close of bar t (using info <= t) and earns bar t+1's return.
Cost = |pos[t]-pos[t-1]| * (fee+slip), charged at t. 1x notional, non-compounded (sum of simple returns)."""
import pandas as pd, numpy as np

FEE = 0.0005

def pnl(pos, close, fee=FEE, slip=0.0):
    pos = pos.reindex(close.index).fillna(0.0)
    fwd = close.pct_change().shift(-1).fillna(0.0)
    turn = pos.diff().abs(); turn.iloc[0] = abs(pos.iloc[0])
    cost = turn*(fee+slip)
    return pd.DataFrame({'pos':pos, 'gross':pos*fwd, 'cost':cost, 'net':pos*fwd-cost})

def trades(pos, close, fee=FEE, slip=0.0):
    """Split into trades: a trade starts when pos leaves 0 or flips sign; ends when it returns to 0 / flips."""
    p = pos.reindex(close.index).fillna(0.0).values; c = close.values
    out=[]; i=0; n=len(p); cur=None
    for t in range(n):
        prev = p[t-1] if t>0 else 0.0
        if cur is not None and (p[t]==0 or np.sign(p[t])!=np.sign(prev)):
            e = cur; ret = np.sign(prev)*(c[t]/c[e]-1) - 2*(fee+slip)
            out.append((close.index[e], close.index[t], np.sign(prev), t-e, ret)); cur=None
        if cur is None and p[t]!=0: cur=t
    return pd.DataFrame(out, columns=['entry','exit','side','bars','ret'])

def stats(res, tr=None, label=''):
    net = res['net']; daily = net.resample('D').sum()
    yrs = len(net)/ (48*365)
    tot = net.sum(); ann = tot/yrs
    sd = daily.std()*np.sqrt(365)
    sh = ann/sd if sd>0 else np.nan
    cum = net.cumsum(); dd = (cum - cum.cummax()).min()
    d = dict(label=label, ann_ret=ann, ann_vol=sd, sharpe=sh, maxdd=dd, tot=tot,
             gross=res.gross.sum(), fees=res.cost.sum(), expo=(res.pos!=0).mean(),
             turnover_yr=res.pos.diff().abs().sum()/yrs)
    if tr is not None and len(tr):
        d.update(n_tr=len(tr), win=(tr.ret>0).mean(), avg_bp=tr.ret.mean()*1e4, avg_bars=tr.bars.mean())
    return d

def hold_signal(sig, H):
    """sig in {-1,0,+1} at bar t -> position held for H bars, no pyramiding; new signal while flat only."""
    s = sig.values; n=len(s); pos=np.zeros(n); left=0; cur=0
    for t in range(n):
        if left>0:
            pos[t]=cur; left-=1
            if left==0: cur=0
            continue
        if s[t]!=0:
            cur=s[t]; pos[t]=cur; left=H-1
            if left==0: cur=0
    return pd.Series(pos, index=sig.index)

def hysteresis(z, e_in, e_out, contrarian=True):
    """enter when |z|>e_in, exit when z crosses back inside e_out. Position = -sign(z) if contrarian."""
    v = z.values; n=len(v); pos=np.zeros(n); cur=0
    for t in range(n):
        x=v[t]
        if np.isnan(x): pos[t]=0; cur=0; continue
        if cur==0:
            if x>e_in: cur=-1 if contrarian else 1
            elif x<-e_in: cur=1 if contrarian else -1
        else:
            side_sig = -cur if contrarian else cur   # sign of z that opened the trade
            if side_sig*x < e_out: cur=0
            if cur==0:
                if x>e_in: cur=-1 if contrarian else 1
                elif x<-e_in: cur=1 if contrarian else -1
        pos[t]=cur
    return pd.Series(pos, index=z.index)

def apply_stop(pos, close, stop=None, max_bars=None):
    """Overlay a hard % stop and/or time stop on a position series. After a stop, stay flat until the raw
    signal goes flat or flips (no immediate re-entry into the same trade)."""
    p = pos.values.copy(); c = close.reindex(pos.index).values; out = np.zeros_like(p)
    entry_px=None; side=0; age=0; blocked=0
    for t in range(len(p)):
        raw = p[t]
        if blocked!=0:
            if np.sign(raw)!=blocked: blocked=0
            else: out[t]=0; continue
        if raw==0: side=0; entry_px=None; out[t]=0; continue
        if side!=np.sign(raw): side=np.sign(raw); entry_px=c[t]; age=0
        else: age+=1
        hit = (stop is not None and side*(c[t]/entry_px-1) <= -stop) or (max_bars is not None and age>=max_bars)
        if hit: blocked=side; side=0; entry_px=None; out[t]=0; continue
        out[t]=raw
    return pd.Series(out, index=pos.index)

def funding_cost(pos, rate_8h):
    """worst-case: always pay rate_8h per 8h on |pos| (16 bars of 30m)"""
    return pos.abs()*rate_8h/16
