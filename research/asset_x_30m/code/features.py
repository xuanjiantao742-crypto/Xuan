"""Factor library. Every feature at row t uses only data up to and including bar t's close."""
import pandas as pd, numpy as np

def load(path):
    df = pd.read_csv(path, parse_dates=['timestamp']).set_index('timestamp')
    df['lc'] = np.log(df.close)
    df['r'] = df.lc.diff()
    return df

def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1+up/dn)

def build(df):
    F = pd.DataFrame(index=df.index)
    c, h, l, o, v, lc, r = df.close, df.high, df.low, df.open, df.volume, df.lc, df.r
    vol48 = r.rolling(48).std()
    vol336 = r.rolling(336).std()
    rng = np.log(h/l)
    # momentum / reversal, vol-normalized
    for k in [1,2,3,4,6,8,12,16,24,48,96,192,336,672]:
        F[f'mom_{k}'] = (lc - lc.shift(k)) / (vol336*np.sqrt(k))
    # distance to moving average
    for k in [8,16,48,96,336]:
        ma = c.rolling(k).mean(); sd = c.rolling(k).std()
        F[f'z_{k}'] = (c-ma)/sd
    # EMA trend cross
    for f_, s_ in [(12,48),(48,192),(96,336),(192,672)]:
        F[f'ema_{f_}_{s_}'] = (c.ewm(span=f_).mean()/c.ewm(span=s_).mean()-1)/vol336
    # donchian position
    for k in [16,48,96,336]:
        hi = h.rolling(k).max(); lo = l.rolling(k).min()
        F[f'don_{k}'] = (c-lo)/(hi-lo) - 0.5
    for k in [6,14,28]:
        F[f'rsi_{k}'] = rsi(c, k) - 50
    # candle shape
    hl = (h-l).replace(0, np.nan)
    F['clv'] = ((c-l)-(h-c))/hl
    for k in [4,8,16]:
        F[f'clv_{k}'] = F['clv'].rolling(k).mean()
    F['upwick'] = (h - np.maximum(o,c))/hl
    F['dnwick'] = (np.minimum(o,c) - l)/hl
    F['body'] = (c-o)/hl
    F['c_eq_h'] = (c>=h).astype(float) - (c<=l).astype(float)   # +1 closes at high, -1 at low
    F['o_eq_l'] = (o<=l).astype(float) - (o>=h).astype(float)
    # volume: de-seasonalized by hour of day (rolling 20-day same-slot median uses only past)
    lv = np.log(v)
    slot = df.index.hour*2 + df.index.minute//30
    seas = lv.groupby(slot).transform(lambda x: x.shift(1).rolling(20, min_periods=5).mean())
    F['volz'] = lv - seas
    F['volz_ma4'] = F.volz.rolling(4).mean()
    F['volz_ma48'] = F.volz.rolling(48).mean()
    rz = r/vol336
    for k in [1,4,8,16,48]:
        F[f'sflow_{k}'] = (np.sign(r)*np.exp(F.volz)).rolling(k).sum()/k   # signed volume
        F[f'vwmom_{k}'] = (rz*np.exp(F.volz)).rolling(k).sum()/np.sqrt(k)
    F['ret_x_volz'] = rz*F.volz
    # volatility regime
    F['vr_8_336'] = np.log(r.rolling(8).std()/vol336)
    F['vr_48_336'] = np.log(vol48/vol336)
    F['rng_z'] = np.log(rng/rng.rolling(336).mean())
    F['vol336'] = np.log(vol336)
    # higher moments
    F['skew_48'] = r.rolling(48).skew()
    F['skew_336'] = r.rolling(336).skew()
    # up-bar ratio
    for k in [8,24,96]:
        F[f'upfrac_{k}'] = (r>0).rolling(k).mean()-0.5
    # streaks
    s = np.sign(r)
    grp = (s != s.shift()).cumsum()
    F['streak'] = s * s.groupby(grp).cumcount().add(1)
    # max drawdown / runup within window
    for k in [48, 336]:
        F[f'dd_{k}'] = lc - lc.rolling(k).max()
        F[f'ru_{k}'] = lc - lc.rolling(k).min()
    # time
    F['hour'] = df.index.hour + df.index.minute/60
    F['dow'] = df.index.dayofweek
    return F

def targets(df, hs=(1,2,4,8,16,48)):
    T = pd.DataFrame(index=df.index)
    for hh in hs:
        T[f'f{hh}'] = df.lc.shift(-hh) - df.lc
    return T
