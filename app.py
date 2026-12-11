import json
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from websocket import create_connection

st.set_page_config(page_title="DERIV AI PRO", layout="wide")
st.title("DERIV AI PRO")
st.caption("Deriv public market analysis • USD")

WS = "wss://api.derivws.com/trading/v1/options/ws/public"

def send(payload):
    ws = create_connection(WS, timeout=20)
    try:
        ws.send(json.dumps(payload))
        while True:
            r = json.loads(ws.recv())
            if r.get("error"):
                raise RuntimeError(r["error"].get("message", "Deriv API error"))
            if r.get("msg_type") or "active_symbols" in r or "history" in r:
                return r
    finally:
        ws.close()

@st.cache_data(ttl=180)
def markets():
    return send({"active_symbols":"brief","product_type":"basic"}).get("active_symbols", [])

def history(symbol, count):
    r = send({"ticks_history":symbol,"count":int(count),"end":"latest","style":"ticks"})
    h = r.get("history", {})
    rows = []
    for t,p in zip(h.get("times", []), h.get("prices", [])):
        digits = "".join(c for c in str(p) if c.isdigit())
        rows.append({"UTC time":datetime.fromtimestamp(int(t),timezone.utc),
                     "Price":float(p),"Last digit":int(digits[-1]) if digits else 0})
    return pd.DataFrame(rows)

def test(digits, strategy, barrier):
    wins = []
    for x in digits[1:]:
        wins.append({"Over":x>barrier,"Under":x<barrier,"Matches":x==barrier,
                     "Differs":x!=barrier,"Even":x%2==0,"Odd":x%2==1}[strategy])
    n=len(wins); w=sum(wins)
    return n,w,n-w,round(100*w/n,2) if n else 0

a,b,c = st.tabs(["Market analysis","Backtesting","About"])
with a:
    try:
        ms=markets()
        if not ms:
            st.warning("No active markets returned.")
        else:
            names=[f'{m.get("display_name",m.get("symbol","Market"))} ({m.get("symbol","")})' for m in ms]
            # Index selection fixes the prior labels.index(label) crash.
            ix=st.selectbox("Deriv market",range(len(ms)),format_func=lambda i:names[i])
            sym=ms[ix].get("symbol")
            n=st.select_slider("Ticks to load",[20,50,100,250,500],value=100)
            if st.button("Load market data",type="primary"):
                st.session_state["df"]=history(sym,n)
                st.session_state["sym"]=sym
            df=st.session_state.get("df")
            if df is not None and st.session_state.get("sym")==sym:
                if len(df):
                    x,y,z=st.columns(3)
                    x.metric("Ticks",len(df)); y.metric("Latest price",f'{df.Price.iloc[-1]:.5f}')
                    z.metric("Latest digit",int(df["Last digit"].iloc[-1]))
                    counts=df["Last digit"].value_counts().reindex(range(10),fill_value=0)
                    stats=pd.DataFrame({"Digit":range(10),"Count":counts.values,
                                        "Frequency %":(counts.values/len(df)*100).round(2)})
                    st.dataframe(stats,use_container_width=True,hide_index=True)
                    st.bar_chart(stats.set_index("Digit")["Count"])
                    st.dataframe(df.tail(20).iloc[::-1],use_container_width=True,hide_index=True)
                else:
                    st.info("No tick history returned.")
    except Exception as e:
        st.error(f"Deriv connection error: {e}")
with b:
    df=st.session_state.get("df")
    if df is None or df.empty:
        st.info("Load ticks in Market analysis first.")
    else:
        strategy=st.selectbox("Strategy",["Over","Under","Matches","Differs","Even","Odd"])
        barrier=st.slider("Digit barrier",0,9,2)
        n,w,l,rate=test(df["Last digit"].astype(int).tolist(),strategy,barrier)
        q,r,s,t=st.columns(4)
        q.metric("Tests",n); r.metric("Hits",w); s.metric("Misses",l); t.metric("Hit rate",f"{rate}%")
        st.caption("Historical hit rate is not a prediction or guarantee of profit.")
with c:
    st.write("This repair build uses Deriv's current public Options WebSocket endpoint.")
    st.write("It fixes market selection using an integer index and restores read-only market data.")
    st.warning("Trading is disabled in this repair build. Current authenticated trading requires a REST Bearer token and a short-lived account-specific OTP WebSocket URL. Do not use the old legacy authorize flow for live trading.")
    st.write("Never place API tokens in GitHub files.")
st.sidebar.caption("Read-only repair build. No token required.")
