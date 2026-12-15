import os
import json
from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Quant Terminal",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# --- CUSTOM INSTITUTIONAL DARK THEME CSS ---
st.markdown(
    """
    <style>
    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    }
    .stApp {
        background-color: #0B0F19;
        color: #E2E8F0;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 780px;
    }
    div[data-testid="metric-container"] {
        background-color: #131B2E;
        border: 1px solid #1E293B;
        padding: 14px 16px;
        border-radius: 10px;
    }
    div[data-testid="metric-container"] label {
        color: #94A3B8 !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
        color: #F8FAFC !important;
        font-size: 1.45rem !important;
        font-weight: 700 !important;
    }
    .card-box {
        background-color: #131B2E;
        border: 1px solid #1E293B;
        border-radius: 12px;
        padding: 18px 20px;
        margin-bottom: 14px;
    }
    .card-highlight {
        background: linear-gradient(135deg, #131B2E 0%, #172540 100%);
        border: 1px solid #2563EB;
        border-radius: 12px;
        padding: 18px 20px;
        margin-bottom: 14px;
    }
    .badge-green {
        background-color: rgba(16, 185, 129, 0.15);
        color: #34D399;
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 600;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INBYGGD ASIA SWEEP REGEL (HK50 V2 MONTE CARLO GODKÄND) ---
BUILTIN_ASIA_RULES = [
    {
        "Asset": "HK50",
        "Entry": "Asia_Sweep_v2_5m",
        "Fib": "EQ50 | LON 07-10 CET + PDH/PDL Sweep + 5m Engulf (EB 1-6)",
        "SL": "SL_15mSweep_0.30ATR",
        "Target_R": 1.2,
        "Min_ADX": 0.0,
        "N": 34,
        "WR_%": 61.8,
        "PF_All": 1.86,
        "PF_OOS": 1.54,
        "PF_24_26": 1.59,
        "Exp_R": 0.165,
        "SQN": 1.49,
        "Pass_%": 87.0,
        "Ruin_%": 0.51,
    }
]

BLOCKED_EXOTICS = {"EURNOK", "USDNOK", "EURSEK", "USDSEK", "USDMXN", "USDZAR"}
CLUSTER_MAP = {
    "EURUSD": "USD_Core", "GBPUSD": "USD_Core", "AUDUSD": "USD_Core",
    "NZDUSD": "USD_Core", "USDCAD": "USD_Core", "USDCHF": "USD_Core",
    "USDJPY": "JPY_Cross", "EURJPY": "JPY_Cross", "GBPJPY": "JPY_Cross",
    "AUDJPY": "JPY_Cross", "CADJPY": "JPY_Cross", "CHFJPY": "JPY_Cross",
    "NZDJPY": "JPY_Cross", "EURGBP": "EUR_Cross", "EURAUD": "EUR_Cross",
    "EURCAD": "EUR_Cross", "EURNZD": "EUR_Cross", "EURCHF": "EUR_Cross",
    "GBPAUD": "GBP_Cross", "GBPCAD": "GBP_Cross", "GBPNZD": "GBP_Cross",
    "GBPCHF": "GBP_Cross", "AUDCAD": "Commd_FX", "AUDNZD": "Commd_FX",
    "AUDCHF": "Commd_FX", "NZDCAD": "Commd_FX", "NZDCHF": "Commd_FX",
    "CADCHF": "Commd_FX", "XAUUSD": "Metals", "XAGUSD": "Metals",
    "XPTUSD": "Metals", "XPDUSD": "Metals", "US100": "US_Indices",
    "US500": "US_Indices", "SPX500": "US_Indices", "US30": "US_Indices",
    "US2000": "US_Indices", "GER40": "EU_Asia_Idx", "UK100": "EU_Asia_Idx",
    "JP225": "EU_Asia_Idx", "HK50": "EU_Asia_Idx", "BTCUSD": "Crypto",
    "ETHUSD": "Crypto", "SOLUSD": "Crypto", "XRPUSD": "Crypto",
    "ADAUSD": "Crypto", "DOGEUSD": "Crypto", "BNBUSD": "Crypto",
}

def get_cluster(asset: str) -> str:
    return CLUSTER_MAP.get(asset.upper(), "Other")

@st.cache_data
def load_rules(path: str, fallback=None):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [r for r in data if r.get("Asset", "").upper() not in BLOCKED_EXOTICS]
    return fallback if fallback is not None else []

LOG_FILE = "trades_log.csv"
LOG_COLS = [
    "ID", "Date", "Strategy", "Asset", "Cluster", "Direction",
    "Setup", "Target_R", "Risk_Pct", "Risk_USD", "Status", "PnL_R", "PnL_USD"
]

def load_journal() -> pd.DataFrame:
    if os.path.exists(LOG_FILE):
        df = pd.read_csv(LOG_FILE)
        for c in LOG_COLS:
            if c not in df.columns:
                df[c] = ""
        return df[LOG_COLS]
    return pd.DataFrame(columns=LOG_COLS)

def save_journal(df: pd.DataFrame):
    df.to_csv(LOG_FILE, index=False)

fvg_rules = load_rules("streamlit_rules_80pass.json", [])
asia_rules = load_rules("asia_sweep_rules.json", BUILTIN_ASIA_RULES)
journal = load_journal()

# --- HEADER & ACCOUNT STATUS ---
st.markdown("## 📈 Quant Terminal — FTMO Execution")
st.caption("V2 Institutional Engine • FVG (48 regler) + Asia Sweep (HK50) • BE: Off")

with st.expander("⚙️ Kontoinställningar (FTMO 100k)", expanded=False):
    c1, c2, c3 = st.columns(3)
    account_size = c1.number_input("Startkapital ($)", value=100000, step=10000)
    base_risk_pct = c2.number_input("Basrisk % (B-setup)", value=1.25, step=0.25)
    aplus_risk_pct = c3.number_input("A+ Risk %", value=1.75, step=0.25)

closed_df = journal[journal["Status"].isin(["Win", "Loss", "BE"])]
open_df = journal[journal["Status"] == "Open"]

realized_pnl = pd.to_numeric(closed_df["PnL_USD"], errors="coerce").sum() if not closed_df.empty else 0.0
current_equity = account_size + realized_pnl
open_risk_pct = pd.to_numeric(open_df["Risk_Pct"], errors="coerce").sum() if not open_df.empty else 0.0
today_str = datetime.now().strftime("%Y-%m-%d")
today_trades = journal[journal["Date"].astype(str) == today_str]
today_pnl = pd.to_numeric(today_trades[today_trades["Status"].isin(["Win", "Loss", "BE"])]["PnL_USD"], errors="coerce").sum() if not today_trades.empty else 0.0
daily_dd_used = max(0.0, (-today_pnl / account_size) * 100.0)
total_dd_used = max(0.0, (-realized_pnl / account_size) * 100.0)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Aktuellt Kapital", f"${current_equity:,.0f}", f"{(realized_pnl/account_size)*100:+.2f}%")
m2.metric("Öppen Risk", f"{open_risk_pct:.2f}%", f"{len(open_df)} aktiva")
m3.metric("Daglig DD", f"{daily_dd_used:.2f}% / 5.0%")
m4.metric("Total DD", f"{total_dd_used:.2f}% / 10.0%")

if daily_dd_used >= 3.5 or total_dd_used >= 7.5:
    st.error("🛑 RISKSTOPP: Närmar dig FTMO drawdown-gräns. Pausa nya trades idag.")

tab1, tab2, tab3, tab4 = st.tabs(["🎯 FVG Scanner", "🌏 Asia Sweep", "📂 Aktiv Portfölj", "📒 Journal"])

# --- TAB 1: FVG SCANNER ---
with tab1:
    if not fvg_rules:
        st.warning("Hittade inga FVG-regler.")
    else:
        fvg_assets = sorted(list({r["Asset"] for r in fvg_rules}))
        sel_asset = st.selectbox("Välj Tillgång (FVG)", fvg_assets)
        col_a, col_b = st.columns(2)
        cur_adx = col_a.number_input("Aktuellt ADX (1H/4H)", min_value=0.0, max_value=100.0, value=25.0, step=0.5)
        direction = col_b.radio("Riktning", ["Long", "Short"], horizontal=True)
        is_aplus = st.checkbox("⭐ A+ Setup (Full HTF-konfluens & ren struktur)")

        matching = [r for r in fvg_rules if r["Asset"] == sel_asset]
        best_rule = sorted(matching, key=lambda x: (x.get("PF_OOS", 0), x.get("PF_All", 0)), reverse=True)[0]

        min_adx = float(best_rule.get("Min_ADX", 20.0))
        adx_ok = cur_adx >= min_adx
        active_clusters = [get_cluster(a) for a in open_df["Asset"].tolist()] if not open_df.empty else []
        cluster_name = get_cluster(sel_asset)
        cluster_ok = cluster_name not in active_clusters
        risk_to_use = aplus_risk_pct if is_aplus else base_risk_pct
        risk_cap_ok = (open_risk_pct + risk_to_use) <= 3.75

        st.markdown(
            f"""
            <div class="card-highlight">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-size:1.15rem; font-weight:700; color:#F8FAFC;">{sel_asset} • {best_rule.get('Entry','FVG')}</span>
                    <span class="badge-green">PF OOS: {best_rule.get('PF_OOS','-')}</span>
                </div>
                <div style="color:#CBD5E1; font-size:0.92rem; line-height:1.6;">
                    <b>Fib / Filter:</b> {best_rule.get('Fib','-')} &nbsp;|&nbsp; <b>SL:</b> {best_rule.get('SL','-')}<br>
                    <b>Target:</b> {best_rule.get('Target_R','-')}R &nbsp;|&nbsp; <b>Min ADX:</b> {min_adx} &nbsp;|&nbsp; <b>BE:</b> Off<br>
                    <b>Kluster:</b> {cluster_name} &nbsp;|&nbsp; <b>Risk:</b> {risk_to_use:.2f}% (${current_equity*(risk_to_use/100):,.0f})
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not adx_ok:
            st.error(f"❌ SPÄRRAD: ADX ({cur_adx}) är under kravet ({min_adx}).")
        elif not cluster_ok:
            st.warning(f"⚠️ KLUSTERSPÄRR: Du har redan en öppen trade i klustret **{cluster_name}**.")
        elif not risk_cap_ok:
            st.error("❌ RISKTAK: Total öppen risk skulle överstiga 3,75 %.")
        else:
            if st.button("✅ Logga FVG-trade som Öppen", type="primary", use_container_width=True):
                new_row = pd.DataFrame([{
                    "ID": len(journal) + 1,
                    "Date": today_str,
                    "Strategy": "FVG",
                    "Asset": sel_asset,
                    "Cluster": cluster_name,
                    "Direction": direction,
                    "Setup": f"{best_rule.get('Fib','')} | SL:{best_rule.get('SL','')}",
                    "Target_R": best_rule.get("Target_R", 2.0),
                    "Risk_Pct": risk_to_use,
                    "Risk_USD": round(current_equity * (risk_to_use / 100.0), 2),
                    "Status": "Open",
                    "PnL_R": 0.0,
                    "PnL_USD": 0.0,
                }])
                save_journal(pd.concat([journal, new_row], ignore_index=True))
                st.success(f"Loggade {sel_asset} ({direction})!")
                st.rerun()

# --- TAB 2: ASIA SWEEP ---
with tab2:
    st.markdown("#### 🌏 Godkänd Asia Sweep v2-regel (5m Engulfing)")
    for r in asia_rules:
        st.markdown(
            f"""
            <div class="card-highlight">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-size:1.15rem; font-weight:700; color:#F8FAFC;">{r['Asset']} • {r['Entry']}</span>
                    <span class="badge-green">PF All: {r['PF_All']} | OOS: {r['PF_OOS']}</span>
                </div>
                <div style="color:#CBD5E1; font-size:0.92rem; line-height:1.6;">
                    <b>Regel:</b> {r['Fib']}<br>
                    <b>SL:</b> {r['SL']} &nbsp;|&nbsp; <b>Target:</b> EQ50 (~{r['Target_R']}R) &nbsp;|&nbsp; <b>Winrate:</b> {r['WR_%']}%<br>
                    <b>Monte Carlo:</b> {r['Pass_%']}% FTMO Pass &nbsp;|&nbsp; {r['Ruin_%']}% Ruin
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    a_dir = st.radio("Riktning (HK50)", ["Long", "Short"], horizontal=True, key="asia_dir")
    if st.button("✅ Logga HK50 Asia Sweep-trade", type="primary", use_container_width=True):
        r0 = asia_rules[0]
        new_row = pd.DataFrame([{
            "ID": len(journal) + 1,
            "Date": today_str,
            "Strategy": "Asia_Sweep_v2",
            "Asset": r0["Asset"],
            "Cluster": get_cluster(r0["Asset"]),
            "Direction": a_dir,
            "Setup": r0["Fib"],
            "Target_R": r0["Target_R"],
            "Risk_Pct": base_risk_pct,
            "Risk_USD": round(current_equity * (base_risk_pct / 100.0), 2),
            "Status": "Open",
            "PnL_R": 0.0,
            "PnL_USD": 0.0,
        }])
        save_journal(pd.concat([journal, new_row], ignore_index=True))
        st.success("Loggade HK50 Asia Sweep!")
        st.rerun()

# --- TAB 3: AKTIV PORTFÖLJ ---
with tab3:
    if open_df.empty:
        st.info("Inga öppna trades just nu.")
    else:
        for idx, row in open_df.iterrows():
            st.markdown(
                f"""
                <div class="card-box">
                    <b>#{int(row['ID'])} {row['Asset']} ({row['Direction']})</b> — {row['Strategy']}<br>
                    <span style="color:#94A3B8; font-size:0.85rem;">{row['Setup']} • Risk: {row['Risk_Pct']}% (${row['Risk_USD']})</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            b1, b2, b3 = st.columns(3)
            if b1.button(f"✅ Vinst (+{row['Target_R']}R)", key=f"win_{idx}"):
                r_mult = float(row["Target_R"])
                journal.loc[idx, ["Status", "PnL_R", "PnL_USD"]] = ["Win", r_mult, round(float(row["Risk_USD"]) * r_mult, 2)]
                save_journal(journal)
                st.rerun()
            if b2.button("❌ Förlust (-1R)", key=f"loss_{idx}"):
                journal.loc[idx, ["Status", "PnL_R", "PnL_USD"]] = ["Loss", -1.0, -float(row["Risk_USD"])]
                save_journal(journal)
                st.rerun()
            if b3.button("⚪ BE (0R)", key=f"be_{idx}"):
                journal.loc[idx, ["Status", "PnL_R", "PnL_USD"]] = ["BE", 0.0, 0.0]
                save_journal(journal)
                st.rerun()

# --- TAB 4: JOURNAL ---
with tab4:
    if journal.empty:
        st.info("Journalen är tom ännu.")
    else:
        st.dataframe(journal.sort_values("ID", ascending=False), use_container_width=True, hide_index=True)
        csv_bytes = journal.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Ladda ner Journal (CSV)", csv_bytes, "ftmo_journal_backup.csv", "text/csv")
