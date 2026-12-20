import numpy as np, pandas as pd, pickle, os
from scipy import stats as st

COST = 0.0006; STRESS = 0.0008
HOME = os.path.expanduser("~")


def btc1h():
    df = pd.read_csv("data/binance/BTCUSDT_1h.csv", index_col=0, parse_dates=True)
    return df[~df.index.duplicated()].asfreq("h").ffill()


def summ(x, legs=2, name=""):
    """x: gross trade returns (fractional). Returns dict with gross/net stats at base and stress cost."""
    x = pd.Series(x, dtype=float).dropna(); n = len(x)
    if n < 2: return dict(name=name, n=n)
    sd = x.std(ddof=1); m = x.mean()
    net = m - legs * COST; net8 = m - legs * STRESS
    t = net / (sd / np.sqrt(n)); tg = m / (sd / np.sqrt(n))
    return dict(name=name, n=n, gross_bp=round(1e4 * m, 1), net_bp=round(1e4 * net, 1), net8_bp=round(1e4 * net8, 1),
                sd_bp=round(1e4 * sd, 0), se_bp=round(1e4 * sd / np.sqrt(n), 1), t_net=round(t, 2), t_gross=round(tg, 2),
                p1_net=round(1 - st.t.cdf(t, n - 1), 4), hit=round((x - legs * COST > 0).mean(), 3))


def rand_ctrl(pool_ret, n_long, n_short, n_sets=2000, seed=1):
    """pool_ret: Series of gross long returns for every candidate entry time in the period.
    Returns array of mean gross returns of random sets with the same long/short mix."""
    rng = np.random.default_rng(seed); v = pool_ret.dropna().values; out = np.empty(n_sets)
    for i in range(n_sets):
        a = rng.choice(v, n_long, replace=True) if n_long else np.array([])
        b = -rng.choice(v, n_short, replace=True) if n_short else np.array([])
        out[i] = np.concatenate([a, b]).mean()
    return out


def live_daily():
    # live SFP+VOL pair daily P&L (0.5%/sleeve), 2021-01-01..2026-11-10, from the smooth-portfolio study
    d = pd.read_csv(os.path.join(HOME, "work/pi-research/smooth/final_daily.csv"), index_col=0, parse_dates=True)
    return d["btc_pair"].rename("live")


def corr_live(trades, name):
    """trades: DataFrame with entry time t0, exit t1, net return r. Spread each trade's return over its days
    (by exit date) and correlate the daily series with the live strategy daily P&L where both exist."""
    L = live_daily()
    s = trades.groupby(pd.to_datetime(trades.t1).dt.floor("D"))["r"].sum().reindex(L.index).fillna(0)
    c = np.corrcoef(s, L)[0, 1]
    active = s != 0
    c_act = np.corrcoef(s[active], L[active])[0, 1] if active.sum() > 10 else np.nan
    return dict(name=name, corr_all_days=round(c, 3), corr_trade_days=round(c_act, 3), trade_days=int(active.sum()),
                live_mean_bp_on_trade_days=round(1e4 * L[active].mean(), 1), live_mean_bp_all=round(1e4 * L.mean(), 1))


def ols_hc1(y, X):
    """OLS with HC1 robust SE. X: DataFrame (no constant). Returns (params Series, t Series)."""
    Xm = np.column_stack([np.ones(len(X)), X.values]); yv = np.asarray(y, float)
    XtXi = np.linalg.inv(Xm.T @ Xm); b = XtXi @ Xm.T @ yv; e = yv - Xm @ b
    n, k = Xm.shape; V = XtXi @ (Xm.T * e ** 2) @ Xm @ XtXi * n / (n - k)
    names = ["const"] + list(X.columns)
    return pd.Series(b, names), pd.Series(b / np.sqrt(np.diag(V)), names)
