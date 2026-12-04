import sys, os, pickle, numpy as np, pandas as pd
OUT=os.environ["OUT"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
T=pd.read_csv(f"{OUT}/bbopt_spot.csv")
pd.set_option("display.width",250)
print("Neighbourhood, OOS MAR (2022-26) for 240m, mid-band exit, EMA200 trend, limit entry, time stop 100; rows=len, cols=k")
for sl in [1.0,1.5,2.0,3.0]:
    s=T[(T.tf==240)&(T.exit=="mid-band")&(T.trend=="ema200")&(T.entry=="limit0.1%")&(T.tstop==100)&(T.sl==sl)]
    print(f" stop {sl} ATR:\n"+s.pivot_table(index="len",columns="k",values="mar_oos").round(2).to_string())
print("\nSame grid for 120m (does the region extend to a faster timeframe?) stop 1.5:")
s=T[(T.tf==120)&(T.exit=="mid-band")&(T.trend=="ema200")&(T.entry=="limit0.1%")&(T.tstop==100)&(T.sl==1.5)]
print(s.pivot_table(index="len",columns="k",values="mar_oos").round(2).to_string())
C={"ORIGINAL 60/20/3.0/1.5 market":(60,20,3.0,1.5,"mid-band",50,"no","market"),
   "original + limit entry":(60,20,3.0,1.5,"mid-band",50,"no","limit0.1%"),
   "A 240/30/2.5/1.0 ema200 limit":(240,30,2.5,1.0,"mid-band",100,"ema200","limit0.1%"),
   "B 240/30/2.5/1.5 ema200 limit":(240,30,2.5,1.5,"mid-band",100,"ema200","limit0.1%"),
   "C 240/40/2.25/3.0 ema200 limit":(240,40,2.25,3.0,"mid-band",50,"ema200","limit0.1%")}
yc=[c for c in T.columns if c.startswith("R20")]
print("\nR per year at 1% risk (1R = 1% of the account):")
rows=[]
for k,v in C.items():
    r=T[(T.tf==v[0])&(T.len==v[1])&(T.k==v[2])&(T.sl==v[3])&(T.exit==v[4])&(T.tstop==v[5])&(T.trend==v[6])&(T.entry==v[7])].iloc[0]
    rows.append(pd.Series({**{c[1:]:r[c] for c in yc},"trades/yr oos":r.n_oos/4.83,"maxDD oos (R)":r.dd_oos,"MAR oos":r.mar_oos},name=k))
print(pd.DataFrame(rows).round(1).to_string())
