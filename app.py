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

st.markdown(
    """
    <style>
    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    }
    .stApp {
        background-color: #090D16;
        color: #F1F5F9;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 3rem;
        max-width: 720px;
    }
    div[data-testid="metric-container"] {
        background-color: #111827;
        border: 1px solid #1F2937;
        padding: 12px 14px;
        border-radius: 12px;
    }
    div[data-testid="metric-container"] label {
        color: #9CA3AF !important;
        font-size: 0.72rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
        color: #F9FAFB !important;
        font-size: 1.35rem !important;
        font-weight: 800 !important;
    }
    .status-go {
        background-color: rgba(16, 185, 129, 0.14);
        border: 1.5px solid #10B981;
        color: #6EE7B7;
        padding: 14px 16px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 1.0rem;
        text-align: center;
        margin: 10px 0 14px 0;
    }
    .status-aplus {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.18) 0%, rgba(59, 130, 246, 0.22) 100%);
        border: 1.5px solid #3B82F6;
        color: #93C5FD;
        padding: 14px 16px;
        border-radius: 12px;
        font-weight: 800;
        font-size: 1.0rem;
        text-align: center;
        margin: 10px 0 14px 0;
    }
    .status-stop {
        background-color: rgba(239, 68, 68, 0.14);
        border: 1.5px solid #EF4444;
        color: #FCA5A5;
        padding: 14px 16px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 1.0rem;
        text-align: center;
        margin: 10px 0 14px 0;
    }
    .rule-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 10px;
        margin-bottom: 14px;
    }
    .rule-cell {
        background-color: #111827;
        border: 1px solid #1F2937;
        border-radius: 10px;
        padding: 12px 14px;
    }
    .rule-lbl {
        color: #9CA3AF;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 4px;
    }
    .rule-val {
        color: #F8FAFC;
        font-size: 1.15rem;
        font-weight: 800;
    }
    .rule-sub {
        color: #60A5FA;
        font-size: 0.80rem;
        margin-top: 2px;
    }
    .card-box {
        background-color: #111827;
        border: 1px solid #1F2937;
        border-radius: 12px;
        padding: 16px 18px;
        margin-bottom: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SL_DESC = {
    "SL01": "Bakom FVG-ljus 1 + 0.10 ATR",
    "SL02": "Bakom FVG-ljus 1 + 0.20 ATR",
    "SL03": "Bakom FVG-ljus 1 + 0.30 ATR",
    "SL04": "Bakom Swing High/Low + 0.10 ATR",
    "SL05": "Bakom Swing High/Low + 0.20 ATR",
    "SL06": "Bakom Swing High/Low + 0.30 ATR",
    "SL07": "Bakom 15m CISD-sving + 0.10 ATR",
    "SL08": "Bakom 15m CISD-sving + 0.20 ATR",
    "SL09": "Bakom 15m CISD-sving + 0.30 ATR",
    "SL10": "Bakom 4H FVG-zon + 0.25 ATR",
    "SL12": "Bakom 15m Turtle Soup-veke + 0.15 ATR",
    "SL13": "Bakom 15m Turtle Soup-veke + 0.25 ATR",
    "SL14": "Bakom 15m Turtle Soup-veke + 0.35 ATR",
    "SL15": "Bakom 4H Swing + 0.25 ATR",
}

ENTRY_DESC = {
    "Direct_Limit": "Limitorder direkt på Fib-nivån",
    "CISD": "Invänta 15m CISD (Close igenom motljus)",
    "Turtle_Soup": "Invänta 15m likviditetssvep (Turtle Soup)",
}

# Mappa JSON-namn till exakta OANDA/TradingView-namn i din Screener
SYMBOL_DISPLAY_MAP = {
    "US2000": "US2000USD",
    "US100": "NAS100USD",
    "GER40": "DE30EUR",
    "USOIL": "WTICOUSD",
}

EXTRA_FVG_RULES = [
    {"Asset": "XAGUSD",    "Fib": "0.50", "SL": "SL08", "Entry": "CISD",         "Target_R": 3.0, "Min_ADX": 20.0, "PF_All": 1.65, "PF_OOS": 1.80},
    {"Asset": "NAS100USD", "Fib": "0.50", "SL": "SL08", "Entry": "CISD",         "Target_R": 3.0, "Min_ADX": 20.0, "PF_All": 1.72, "PF_OOS": 1.85},
    {"Asset": "DE30EUR",   "Fib": "0.50", "SL": "SL08", "Entry": "CISD",         "Target_R": 2.5, "Min_ADX": 20.0, "PF_All": 1.68, "PF_OOS": 1.75},
    {"Asset": "WTICOUSD",  "Fib": "0.50", "SL": "SL03", "Entry": "Direct_Limit", "Target_R": 3.0, "Min_ADX": 20.0, "PF_All": 1.64, "PF_OOS": 1.70},
]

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

BLOCKED_EXOTICS = {"EURNOK", "USDNOK", "EURSEK", "USDSEK", "USDMXN", "USDZAR", "BTCUSD"}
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
    "XPTUSD": "Metals", "XPDUSD": "Metals", "NAS100USD": "US_Indices",
    "US100": "US_Indices", "US500": "US_Indices", "SPX500": "US_Indices",
    "US30": "US_Indices", "US2000USD": "US_Indices", "US2000": "US_Indices",
    "DE30EUR": "EU_Asia_Idx", "GER40": "EU_Asia_Idx", "UK100": "EU_Asia_Idx",
    "JP225": "EU_Asia_Idx", "HK50": "EU_Asia_Idx", "WTICOUSD": "Energies",
    "USOIL": "Energies", "UKOIL": "Energies", "DOGEUSD": "Crypto",
}

def get_cluster(asset: str) -> str:
    return CLUSTER_MAP.get(asset.upper(), "Other")

@st.cache_data
def load_rules(path: str, fallback=None):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        cleaned = []
        for r in data:
            raw_a = r.get("Asset", "").upper()
            if raw_a in BLOCKED_EXOTICS:
                continue
            r_copy = dict(r)
            r_copy["Asset"] = SYMBOL_DISPLAY_MAP.get(raw_a, raw_a)
            cleaned.append(r_copy)
        return cleaned
    return fallback if fallback is not None else []

LOG_FILE = "trades_log.csv"
LOG_COLS = [
    "ID", "Date", "Strategy", "Asset", "Cluster", "Direction",
    "Bias", "ADX", "Grade", "Setup", "Target_R", "Risk_Pct",
    "Risk_USD", "Status", "PnL_R", "PnL_USD"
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

base_fvg = load_rules("streamlit_rules_80pass.json", [])
existing_assets = {r["Asset"].upper() for r in base_fvg}
fvg_rules = base_fvg + [r for r in EXTRA_FVG_RULES if r["Asset"].upper() not in existing_assets]
asia_rules = load_rules("asia_sweep_rules.json", BUILTIN_ASIA_RULES)
journal = load_journal()

st.markdown("### 📈 Quant Terminal")

with st.expander("⚙️ Kontoinställningar (200k FTMO)", expanded=False):
    c1, c2, c3 = st.columns(3)
    account_size = c1.number_input("Startkapital ($)", value=200000, step=10000)
    base_risk_pct = c2.number_input("Basrisk % (L2/L3)", value=1.25, step=0.25)
    aplus_risk_pct = c3.number_input("A+ Risk % (L1 + ADX≥25)", value=1.75, step=0.25)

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
m1.metric("Kapital", f"${current_equity:,.0f}", f"{(realized_pnl/account_size)*100:+.2f}%")
m2.metric("Öppen Risk", f"{open_risk_pct:.2f}%", f"{len(open_df)} / 3 max")
m3.metric("Daglig DD", f"{daily_dd_used:.1f}% / 5%")
m4.metric("Total DD", f"{total_dd_used:.1f}% / 10%")

if daily_dd_used >= 3.5 or total_dd_used >= 7.5:
    st.error("🛑 RISKSTOPP: Närmar dig FTMO drawdown-gräns. Inga nya trades idag.")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🎯 4H FVG", "🌏 Asia HK50", "📂 Öppna", "📋 Regelbok", "📒 Journal"
])

with tab1:
    fvg_assets = sorted(list({r["Asset"] for r in fvg_rules}))
    c_sel1, c_sel2 = st.columns([2, 1])
    sel_asset = c_sel1.selectbox("1. Välj Tillgång (19 st 4H FVG)", fvg_assets)
    direction = c_sel2.radio("2. Riktning", ["Long", "Short"], horizontal=True)

    c_adx1, c_adx2 = st.columns([1, 1])
    cur_adx = c_adx1.number_input("3. Aktuellt 4H ADX", min_value=0.0, max_value=100.0, value=24.0, step=0.5)
    bias_choice = c_adx2.selectbox("4. HTF Bias (från Screener)", ["L1", "L2", "L3"], index=1)

    matching = [r for r in fvg_rules if r["Asset"] == sel_asset]
    best_rule = sorted(matching, key=lambda x: (x.get("PF_OOS", 0), x.get("PF_All", 0)), reverse=True)[0]

    min_adx = float(best_rule.get("Min_ADX", 20.0))
    adx_ok = cur_adx >= min_adx
    active_clusters = [get_cluster(a) for a in open_df["Asset"].tolist()] if not open_df.empty else []
    cluster_name = get_cluster(sel_asset)
    cluster_ok = cluster_name not in active_clusters

    is_aplus = (bias_choice == "L1") and (cur_adx >= 25.0)
    grade_str = "A+" if is_aplus else "Standard"
    risk_to_use = aplus_risk_pct if is_aplus else base_risk_pct
    risk_usd = current_equity * (risk_to_use / 100.0)
    risk_cap_ok = (open_risk_pct + risk_to_use) <= 3.75

    sl_code = str(best_rule.get("SL", "SL05"))
    sl_text = SL_DESC.get(sl_code, sl_code)
    ent_code = str(best_rule.get("Entry", "Direct_Limit"))
    ent_text = ENTRY_DESC.get(ent_code, ent_code)

    if not adx_ok:
        st.markdown(f'<div class="status-stop">🔴 SPÄRRAD: 4H ADX ({cur_adx}) är under kravet ({min_adx})</div>', unsafe_allow_html=True)
    elif not cluster_ok:
        st.markdown(f'<div class="status-stop">🔴 KLUSTERSPÄRR: Du har redan en trade i [{cluster_name}]</div>', unsafe_allow_html=True)
    elif not risk_cap_ok:
        st.markdown('<div class="status-stop">🔴 RISKTAK: Max 3.75% total öppen risk uppnådd</div>', unsafe_allow_html=True)
    elif is_aplus:
        st.markdown(f'<div class="status-aplus">⭐ A+ SETUP ({bias_choice} + ADX {cur_adx}) — 1.75% RISK • [{cluster_name}] LEDIGT</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="status-go">🟢 STANDARD SETUP ({bias_choice} + ADX {cur_adx}) — 1.25% RISK • [{cluster_name}] LEDIGT</div>', unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="rule-grid">
            <div class="rule-cell">
                <div class="rule-lbl">Fibonacci Entry</div>
                <div class="rule-val">{best_rule.get('Fib','-')}</div>
                <div class="rule-sub">Larm vid {'0.45' if str(best_rule.get('Fib'))=='0.50' else '0.56'}</div>
            </div>
            <div class="rule-cell">
                <div class="rule-lbl">Entry-metod</div>
                <div class="rule-val">{ent_code}</div>
                <div class="rule-sub">{ent_text}</div>
            </div>
            <div class="rule-cell">
                <div class="rule-lbl">Stop Loss ({sl_code})</div>
                <div class="rule-val" style="font-size:0.98rem;">{sl_text}</div>
                <div class="rule-sub">Break-Even: OFF</div>
            </div>
            <div class="rule-cell">
                <div class="rule-lbl">Target & Risk ({grade_str})</div>
                <div class="rule-val">{best_rule.get('Target_R','-')}R &nbsp;•&nbsp; ${risk_usd:,.0f}</div>
                <div class="rule-sub">Risk: {risk_to_use:.2f}% | Bias: {bias_choice}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if adx_ok and cluster_ok and risk_cap_ok:
        if st.button(f"✅ Logga {sel_asset} ({direction} • {bias_choice} • {grade_str})", type="primary", use_container_width=True):
            new_row = pd.DataFrame([{
                "ID": len(journal) + 1,
                "Date": today_str,
                "Strategy": "FVG",
                "Asset": sel_asset,
                "Cluster": cluster_name,
                "Direction": direction,
                "Bias": bias_choice,
                "ADX": cur_adx,
                "Grade": grade_str,
                "Setup": f"Fib {best_rule.get('Fib','')} | {ent_code} | {sl_code}",
                "Target_R": best_rule.get("Target_R", 2.0),
                "Risk_Pct": risk_to_use,
                "Risk_USD": round(risk_usd, 2),
                "Status": "Open",
                "PnL_R": 0.0,
                "PnL_USD": 0.0,
            }])
            save_journal(pd.concat([journal, new_row], ignore_index=True))
            st.success(f"Loggade {sel_asset} ({direction} • {bias_choice} • {grade_str})!")
            st.rerun()

with tab2:
    r0 = asia_rules[0]
    risk_asia = current_equity * (base_risk_pct / 100.0)
    st.markdown('<div class="status-go">🌏 HK50 • ENDA GODKÄNDA ASIA SWEEP-REGELN</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="rule-grid">
            <div class="rule-cell">
                <div class="rule-lbl">Tidsfönster & Trigger</div>
                <div class="rule-val" style="font-size:1.0rem;">07:00 – 10:00 CET</div>
                <div class="rule-sub">15m svep av Asian H/L + PDH/PDL</div>
            </div>
            <div class="rule-cell">
                <div class="rule-lbl">Entry (5m-graf)</div>
                <div class="rule-val" style="font-size:1.0rem;">5m Body Engulfing</div>
                <div class="rule-sub">Inom ljus 1–6 (EB 1–6)</div>
            </div>
            <div class="rule-cell">
                <div class="rule-lbl">Stop Loss</div>
                <div class="rule-val" style="font-size:1.0rem;">15m Svep ± 0.30 ATR</div>
                <div class="rule-sub">Break-Even: OFF</div>
            </div>
            <div class="rule-cell">
                <div class="rule-lbl">Target & Risk</div>
                <div class="rule-val">EQ50 (~1.2R) • ${risk_asia:,.0f}</div>
                <div class="rule-sub">Winrate: {r0['WR_%']}% | Pass: {r0['Pass_%']}%</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    a_dir = st.radio("Riktning (HK50)", ["Long", "Short"], horizontal=True, key="asia_dir")
    if st.button("✅ Logga HK50 Asia Sweep", type="primary", use_container_width=True):
        new_row = pd.DataFrame([{
            "ID": len(journal) + 1,
            "Date": today_str,
            "Strategy": "Asia_Sweep_v2",
            "Asset": "HK50",
            "Cluster": get_cluster("HK50"),
            "Direction": a_dir,
            "Bias": "PDH/PDL",
            "ADX": 0.0,
            "Grade": "Standard",
            "Setup": "LON 07-10 + PDH/PDL + 5m Engulf | SL 0.30 ATR",
            "Target_R": r0["Target_R"],
            "Risk_Pct": base_risk_pct,
            "Risk_USD": round(risk_asia, 2),
            "Status": "Open",
            "PnL_R": 0.0,
            "PnL_USD": 0.0,
        }])
        save_journal(pd.concat([journal, new_row], ignore_index=True))
        st.success("Loggade HK50!")
        st.rerun()

with tab3:
    if open_df.empty:
        st.info("Inga öppna trades just nu.")
    else:
        for idx, row in open_df.iterrows():
            st.markdown(
                f"""
                <div class="card-box">
                    <div style="font-size:1.1rem; font-weight:800; color:#F8FAFC;">#{int(row['ID'])} {row['Asset']} — {row['Direction']} ({row['Bias']} • {row['Grade']})</div>
                    <div style="color:#9CA3AF; font-size:0.88rem; margin-top:4px;">{row['Setup']} • Kluster: [{row['Cluster']}] • Risk: ${row['Risk_USD']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            b1, b2, b3 = st.columns(3)
            if b1.button(f"✅ Vinst (+{row['Target_R']}R)", key=f"win_{idx}", use_container_width=True):
                r_mult = float(row["Target_R"])
                journal.loc[idx, ["Status", "PnL_R", "PnL_USD"]] = ["Win", r_mult, round(float(row["Risk_USD"]) * r_mult, 2)]
                save_journal(journal)
                st.rerun()
            if b2.button("❌ Förlust (-1R)", key=f"loss_{idx}", use_container_width=True):
                journal.loc[idx, ["Status", "PnL_R", "PnL_USD"]] = ["Loss", -1.0, -float(row["Risk_USD"])]
                save_journal(journal)
                st.rerun()
            if b3.button("⚪ BE (0R)", key=f"be_{idx}", use_container_width=True):
                journal.loc[idx, ["Status", "PnL_R", "PnL_USD"]] = ["BE", 0.0, 0.0]
                save_journal(journal)
                st.rerun()

with tab4:
    st.markdown("#### 📋 Alla 19 FVG-tillgångar i klartext")
    book_rows = []
    for asset in sorted(list({r["Asset"] for r in fvg_rules})):
        r = sorted([x for x in fvg_rules if x["Asset"] == asset], key=lambda x: x.get("PF_OOS", 0), reverse=True)[0]
        book_rows.append({
            "Tillgång": asset,
            "Kluster": get_cluster(asset),
            "Fib": r.get("Fib", "-"),
            "Entry": r.get("Entry", "-"),
            "Stop Loss": SL_DESC.get(str(r.get("SL", "")), r.get("SL", "-")),
            "Target": f"{r.get('Target_R', '-')}R",
        })
    st.dataframe(pd.DataFrame(book_rows), use_container_width=True, hide_index=True)

with tab5:
    if journal.empty:
        st.info("Journalen är tom ännu.")
    else:
        st.dataframe(journal.sort_values("ID", ascending=False), use_container_width=True, hide_index=True)
        csv_bytes = journal.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Ladda ner Journal (CSV)", csv_bytes, "ftmo_journal_backup.csv", "text/csv")
