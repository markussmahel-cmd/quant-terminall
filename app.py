import os
import json
import base64
from datetime import datetime
import requests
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
    .sec-hdr {
        color: #93C5FD;
        font-size: 0.80rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        margin: 14px 0 8px 0;
        padding-bottom: 4px;
        border-bottom: 1px solid #1E293B;
    }
    .status-go {
        background-color: rgba(16, 185, 129, 0.14);
        border: 1.5px solid #10B981;
        color: #6EE7B7;
        padding: 13px 16px;
        border-radius: 12px;
        font-weight: 800;
        font-size: 0.98rem;
        text-align: center;
        margin: 10px 0 12px 0;
    }
    .status-aplus {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.18) 0%, rgba(59, 130, 246, 0.22) 100%);
        border: 1.5px solid #3B82F6;
        color: #93C5FD;
        padding: 13px 16px;
        border-radius: 12px;
        font-weight: 800;
        font-size: 0.98rem;
        text-align: center;
        margin: 10px 0 12px 0;
    }
    .status-stop {
        background-color: rgba(239, 68, 68, 0.14);
        border: 1.5px solid #EF4444;
        color: #FCA5A5;
        padding: 13px 16px;
        border-radius: 12px;
        font-weight: 800;
        font-size: 0.98rem;
        text-align: center;
        margin: 10px 0 12px 0;
    }
    .rule-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 10px;
        margin-bottom: 12px;
    }
    .rule-cell {
        background-color: #111827;
        border: 1px solid #1F2937;
        border-radius: 10px;
        padding: 11px 14px;
    }
    .rule-lbl {
        color: #9CA3AF;
        font-size: 0.70rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 3px;
    }
    .rule-val {
        color: #F8FAFC;
        font-size: 1.08rem;
        font-weight: 800;
    }
    .rule-sub {
        color: #60A5FA;
        font-size: 0.78rem;
        margin-top: 2px;
    }
    .mt5-ticket {
        background: linear-gradient(135deg, #0F172A 0%, #172554 100%);
        border: 2px solid #3B82F6;
        border-radius: 14px;
        padding: 16px 18px;
        margin: 10px 0 14px 0;
    }
    .mt5-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 7px 0;
        border-bottom: 1px solid rgba(148, 163, 184, 0.15);
        font-size: 0.98rem;
    }
    .mt5-row:last-child {
        border-bottom: none;
    }
    .mt5-k {
        color: #94A3B8;
        font-weight: 600;
    }
    .mt5-v {
        color: #F8FAFC;
        font-weight: 800;
        font-family: 'SF Mono', ui-monospace, monospace;
        font-size: 1.05rem;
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

MAX_FVG_TARGET_R = 2.5

SL_META = {
    "SL01": ("FVG-ljus 1",       0.10),
    "SL02": ("FVG-ljus 1",       0.20),
    "SL03": ("FVG-ljus 1",       0.30),
    "SL04": ("Swing High/Low",   0.10),
    "SL05": ("Swing High/Low",   0.20),
    "SL06": ("Swing High/Low",   0.30),
    "SL07": ("15m CISD-sving",   0.10),
    "SL08": ("15m CISD-sving",   0.20),
    "SL09": ("15m CISD-sving",   0.30),
    "SL10": ("4H FVG-zon",       0.25),
    "SL12": ("15m Turtle Soup",  0.15),
    "SL13": ("15m Turtle Soup",  0.25),
    "SL14": ("15m Turtle Soup",  0.35),
    "SL15": ("4H Swing",         0.25),
}

def get_sl_info(sl_code: str) -> tuple[str, float]:
    ref, mult = SL_META.get(sl_code, ("Swing High/Low", 0.20))
    return f"Bakom {ref} + {mult:.2f} ATR", mult

SYMBOL_DISPLAY_MAP = {
    "US2000": "US2000USD",
    "US100": "NAS100USD",
    "GER40": "DE30EUR",
    "USOIL": "WTICOUSD",
}

MT5_SYMBOL_MAP = {
    "US2000USD": "US2000.cash",
    "HK50":      "HK50.cash",
}

def get_mt5_symbol(asset: str) -> str:
    return MT5_SYMBOL_MAP.get(asset.upper(), asset.upper())

def get_mt5_order_type(entry_code: str, direction: str) -> str:
    if entry_code == "Direct_Limit":
        return "Buy Limit" if direction == "Long" else "Sell Limit"
    return "Market Execution (Buy)" if direction == "Long" else "Market Execution (Sell)"

CONTRACT_SPECS = {
    "EURUSD":    (100000.0, 1.0),
    "GBPUSD":    (100000.0, 1.0),
    "AUDUSD":    (100000.0, 1.0),
    "USDCAD":    (100000.0, 0.72),
    "GBPJPY":    (100000.0, 0.0065),
    "AUDJPY":    (100000.0, 0.0065),
    "GBPCHF":    (100000.0, 1.13),
    "AUDCHF":    (100000.0, 1.13),
    "GBPNZD":    (100000.0, 0.58),
    "AUDNZD":    (100000.0, 0.58),
    "NZDCAD":    (100000.0, 0.72),
    "XAUUSD":    (100.0,    1.0),
    "XPTUSD":    (100.0,    1.0),
    "US2000USD": (1.0,      1.0),
    "DOGEUSD":   (1.0,      1.0),
    "HK50":      (1.0,      0.128),
}

def calc_mt5_lots(asset: str, entry_px: float, sl_px: float, risk_usd: float) -> float:
    dist = abs(entry_px - sl_px)
    if dist <= 0:
        return 0.0
    c_size, quote_to_usd = CONTRACT_SPECS.get(asset.upper(), (100000.0, 1.0))
    if asset.upper() == "USDCAD" and entry_px > 0:
        quote_to_usd = 1.0 / entry_px
    elif asset.upper().endswith("JPY") and entry_px > 0:
        quote_to_usd = 1.0 / 153.0
    usd_per_lot_per_point = c_size * quote_to_usd
    return round(risk_usd / (dist * usd_per_lot_per_point), 2)

SWEEP_PRO_RULES = {
    "HK50": {
        "Label": "HK50 (HK33HKD) — 97.8% MC Pass | PF 2.15 | WR 59.1%",
        "Sessions": "LON (07–11) & NY (13–17 CET)",
        "Filter": "15m Vol >= 2.0x • SL 0.30 ATR • TP 1.5R",
        "Target_R": 1.5,
        "Fmt": "%.1f",
    },
    "US2000USD": {
        "Label": "US2000USD — 97.1% MC Pass | PF 1.89 | WR 55.8%",
        "Sessions": "Endast LON (07–11 CET)",
        "Filter": "15m Vol >= 2.3x + Wick >= 40% • SL 0.30 ATR • TP 1.5R",
        "Target_R": 1.5,
        "Fmt": "%.2f",
    },
    "XAUUSD": {
        "Label": "XAUUSD (Gold) — 98.4% MC Pass | PF 1.76 | WR 54.1%",
        "Sessions": "LON (07–11) & NY (13–17 CET)",
        "Filter": "15m Vol >= 2.0x + Wick >= 45% + Pen >= 15% • TP 1.5R",
        "Target_R": 1.5,
        "Fmt": "%.2f",
    },
}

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
    "CADCHF": "Commd_FX", "XAUUSD": "Metals", "XPTUSD": "Metals",
    "US2000USD": "US_Indices", "US2000": "US_Indices",
    "HK50": "EU_Asia_Idx", "DOGEUSD": "Crypto",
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
    "Bias", "ADX", "Grade", "Lots", "Entry_Px", "SL_Px", "TP_Px",
    "Setup", "Target_R", "Risk_Pct", "Risk_USD", "Status", "PnL_R", "PnL_USD",
    "Discipline", "Chart_Image"
]

def get_webhook_url() -> str:
    try:
        return st.secrets.get("GSHEET_WEBHOOK", "")
    except Exception:
        return ""

def upload_image_to_drive(uploaded_file, trade_id: int, asset: str) -> str:
    if uploaded_file is None:
        return ""
    url = get_webhook_url()
    if not url:
        return uploaded_file.name
    try:
        raw_bytes = uploaded_file.getvalue()
        b64_str = base64.b64encode(raw_bytes).decode("utf-8")
        ext = uploaded_file.name.split(".")[-1] if "." in uploaded_file.name else "png"
        fname = f"Trade_{trade_id}_{asset}_{datetime.now().strftime('%Y%m%d_%H%M')}.{ext}"
        payload = {
            "action": "upload_image",
            "fileName": fname,
            "mimeType": uploaded_file.type or "image/png",
            "base64": b64_str,
        }
        resp = requests.post(url, json=payload, timeout=20)
        if resp.status_code == 200:
            res_json = resp.json()
            return res_json.get("url", "")
    except Exception as e:
        st.warning(f"Kunde inte ladda upp bilden till Google Drive: {e}")
    return ""

@st.cache_data(ttl=15)
def fetch_cloud_journal() -> pd.DataFrame:
    url = get_webhook_url()
    if url:
        try:
            resp = requests.get(url, timeout=8)
            if resp.status_code == 200:
                rows = resp.json()
                if isinstance(rows, list) and len(rows) > 0:
                    df = pd.DataFrame(rows)
                    for c in LOG_COLS:
                        if c not in df.columns:
                            df[c] = ""
                    return df[LOG_COLS]
                return pd.DataFrame(columns=LOG_COLS)
        except Exception:
            pass
    if os.path.exists(LOG_FILE):
        df = pd.read_csv(LOG_FILE)
        for c in LOG_COLS:
            if c not in df.columns:
                df[c] = ""
        return df[LOG_COLS]
    return pd.DataFrame(columns=LOG_COLS)

def save_journal(df: pd.DataFrame):
    df.to_csv(LOG_FILE, index=False)
    url = get_webhook_url()
    if url:
        try:
            clean_df = df.fillna("")
            payload = {
                "headers": LOG_COLS,
                "rows": clean_df[LOG_COLS].values.tolist(),
            }
            resp = requests.get(url, params={"data": json.dumps(payload)}, timeout=12)
            if resp.status_code == 200:
                fetch_cloud_journal.clear()
        except Exception as e:
            st.warning(f"Kunde inte synka till Google Sheets just nu: {e}")

fvg_rules = load_rules("streamlit_rules_80pass.json", [])
journal = fetch_cloud_journal()

st.markdown("### 📈 Quant Terminal")
if get_webhook_url():
    st.markdown("<div style='color:#34D399; font-size:0.82rem; font-weight:700; margin-top:-10px; margin-bottom:10px;'>☁️ Google Drive & Sheets Synkad (Max 2.5R Psykologiskt Tak + 3 Vol-Sweep)</div>", unsafe_allow_html=True)
else:
    st.markdown("<div style='color:#FBBF24; font-size:0.82rem; font-weight:700; margin-top:-10px; margin-bottom:10px;'>⚠️ Lokal lagring (GSHEET_WEBHOOK saknas i Secrets)</div>", unsafe_allow_html=True)

with st.expander("⚙️ Kontoinställningar & Trappstegs-risk (200k FTMO)", expanded=False):
    c1, c2 = st.columns(2)
    account_mode = c1.radio("Kontoläge", ["Challenge ($200k bas)", "Funded ($204k med 2% buffert)"], horizontal=False)
    base_cap = 204000.0 if "Funded" in account_mode else 200000.0
    step_trigger_cap = 206000.0
    c2.markdown(
        """
        <div style="background:#0F172A; border:1px solid #1E293B; border-radius:8px; padding:10px; font-size:0.82rem; color:#CBD5E1;">
        <b>Trappstegsmodell (Maraton):</b><br>
        • Under <b>$206,000 (+3%)</b>: <code>0.50%</code> Std / <code>0.75%</code> A+<br>
        • Över <b>$206,000 (+3%)</b>: <code>1.00%</code> Std / <code>1.25%</code> A+
        </div>
        """,
        unsafe_allow_html=True,
    )

closed_df = journal[journal["Status"].isin(["Win", "Loss", "BE"])]
open_df = journal[journal["Status"] == "Open"]

realized_pnl = pd.to_numeric(closed_df["PnL_USD"], errors="coerce").sum() if not closed_df.empty else 0.0
current_equity = base_cap + realized_pnl

step_unlocked = current_equity >= step_trigger_cap
active_std_risk = 1.00 if step_unlocked else 0.50
active_aplus_risk = 1.25 if step_unlocked else 0.75

open_risk_pct = pd.to_numeric(open_df["Risk_Pct"], errors="coerce").sum() if not open_df.empty else 0.0
today_str = datetime.now().strftime("%Y-%m-%d")
today_trades = journal[journal["Date"].astype(str) == today_str]
today_pnl = pd.to_numeric(today_trades[today_trades["Status"].isin(["Win", "Loss", "BE"])]["PnL_USD"], errors="coerce").sum() if not today_trades.empty else 0.0
daily_dd_used = max(0.0, (-today_pnl / 200000.0) * 100.0)
max_loss_floor = 180000.0
buffer_usd = current_equity - max_loss_floor
buffer_pct = (buffer_usd / 200000.0) * 100.0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Kapital", f"${current_equity:,.0f}", f"{((current_equity - 200000.0)/200000.0)*100:+.2f}%")
m2.metric("Aktiv Risknivå", f"{active_std_risk:.2f}% / {active_aplus_risk:.2f}%", "Trappsteg 2 ✓" if step_unlocked else "Uppbyggnad (<$206k)")
m3.metric("Öppen Risk", f"{open_risk_pct:.2f}%", f"{len(open_df)} / 3 max")
m4.metric("Buffert till $180k", f"{buffer_pct:.1f}%", f"${buffer_usd:,.0f}")

if daily_dd_used >= 3.5 or buffer_pct <= 2.5:
    st.error("🛑 RISKSTOPP: Närmar dig FTMO drawdown-gräns. Inga nya trades idag.")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🎯 4H FVG", "⚡ Vol-Sweep Pro", "📂 Öppna", "📋 Regelbok", "📒 Journal"
])

with tab1:
    st.markdown('<div class="sec-hdr">📥 STEG 1: MATA IN FRÅN TRADINGVIEW SCREENER</div>', unsafe_allow_html=True)
    fvg_assets = sorted(list({r["Asset"] for r in fvg_rules}))
    c_sel1, c_sel2 = st.columns([2, 1])
    sel_asset = c_sel1.selectbox("Tillgång (från Screener)", fvg_assets)
    direction = c_sel2.radio("Riktning", ["Long", "Short"], horizontal=True)

    c_adx1, c_adx2 = st.columns([1, 1])
    cur_adx = c_adx1.number_input("4H ADX (från Screener)", min_value=0.0, max_value=100.0, value=24.0, step=0.5)
    bias_choice = c_adx2.selectbox("HTF Bias (från Screener)", ["L1", "L2", "L3"], index=1)

    matching = [r for r in fvg_rules if r["Asset"] == sel_asset]
    best_rule = sorted(matching, key=lambda x: (x.get("PF_OOS", 0), x.get("PF_All", 0)), reverse=True)[0]

    min_adx = float(best_rule.get("Min_ADX", 20.0))
    adx_ok = cur_adx >= min_adx
    active_clusters = [get_cluster(a) for a in open_df["Asset"].tolist()] if not open_df.empty else []
    cluster_name = get_cluster(sel_asset)
    cluster_ok = cluster_name not in active_clusters

    is_aplus = (bias_choice == "L1") and (cur_adx >= 25.0)
    grade_str = "A+" if is_aplus else "Standard"
    risk_to_use = active_aplus_risk if is_aplus else active_std_risk
    risk_usd = 200000.0 * (risk_to_use / 100.0)
    risk_cap_ok = (open_risk_pct + risk_to_use) <= 3.75

    sl_code = str(best_rule.get("SL", "SL05"))
    sl_text, atr_mult = get_sl_info(sl_code)
    ent_code = str(best_rule.get("Entry", "Direct_Limit"))
    raw_target_r = float(best_rule.get("Target_R", 2.0))
    target_r = min(raw_target_r, MAX_FVG_TARGET_R)

    if not adx_ok:
        st.markdown(f'<div class="status-stop">🔴 SPÄRRAD: 4H ADX ({cur_adx}) är under kravet ({min_adx})</div>', unsafe_allow_html=True)
    elif not cluster_ok:
        st.markdown(f'<div class="status-stop">🔴 KLUSTERSPÄRR: Du har redan en trade i [{cluster_name}]</div>', unsafe_allow_html=True)
    elif not risk_cap_ok:
        st.markdown('<div class="status-stop">🔴 RISKTAK: Max 3.75% total öppen risk uppnådd</div>', unsafe_allow_html=True)
    elif is_aplus:
        st.markdown(f'<div class="status-aplus">⭐ GODKÄND A+ ({bias_choice} + ADX {cur_adx}) • {risk_to_use:.2f}% RISK (${risk_usd:,.0f}) • [{cluster_name}] LEDIGT</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="status-go">🟢 GODKÄND STANDARD ({bias_choice} + ADX {cur_adx}) • {risk_to_use:.2f}% RISK (${risk_usd:,.0f}) • [{cluster_name}] LEDIGT</div>', unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="rule-grid">
            <div class="rule-cell">
                <div class="rule-lbl">Var du sätter Entry</div>
                <div class="rule-val">Fib {best_rule.get('Fib','-')}</div>
                <div class="rule-sub">Larm vid {'0.45' if str(best_rule.get('Fib'))=='0.50' else '0.56'}</div>
            </div>
            <div class="rule-cell">
                <div class="rule-lbl">SL-referens & Target</div>
                <div class="rule-val" style="font-size:0.95rem;">{sl_text}</div>
                <div class="rule-sub">{sl_code} • Target: {target_r:.1f}R • BE: OFF</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sec-hdr">🧮 STEG 2: RÄKNA UT EXAKT SL, TP & MT5 LOTS</div>', unsafe_allow_html=True)
    kp1, kp2, kp3 = st.columns(3)
    entry_px = kp1.number_input("Entry-pris (TV)", min_value=0.0, value=0.0, format="%.5f", key="fvg_ent")
    ref_px = kp2.number_input(f"Referens-pris ({SL_META.get(sl_code, ('Swing', 0))[0]})", min_value=0.0, value=0.0, format="%.5f", key="fvg_ref")
    atr_val = kp3.number_input("4H ATR(14) från TV", min_value=0.0, value=0.0, format="%.5f", key="fvg_atr")

    lots = 0.0
    sl_px = 0.0
    tp_px = 0.0
    sl_dir_ok = True

    if ref_px > 0 and atr_val > 0:
        buf = atr_mult * atr_val
        sl_px = (ref_px - buf) if direction == "Long" else (ref_px + buf)

    if entry_px > 0 and sl_px > 0:
        if direction == "Long" and sl_px >= entry_px:
            sl_dir_ok = False
            st.error(f"⚠️ FEL RIKTNING: Uträknat SL ({sl_px:.5g}) ligger inte under Entry ({entry_px:.5g}).")
        elif direction == "Short" and sl_px <= entry_px:
            sl_dir_ok = False
            st.error(f"⚠️ FEL RIKTNING: Uträknat SL ({sl_px:.5g}) ligger inte över Entry ({entry_px:.5g}).")
        else:
            sl_dist = abs(entry_px - sl_px)
            tp_px = entry_px + (target_r * sl_dist) if direction == "Long" else entry_px - (target_r * sl_dist)
            lots = calc_mt5_lots(sel_asset, entry_px, sl_px, risk_usd)
            mt5_sym = get_mt5_symbol(sel_asset)
            mt5_ord = get_mt5_order_type(ent_code, direction)

            st.markdown('<div class="sec-hdr">📲 MT5 ORDER-BILJETT (KNAPPA IN PÅ IPHONE / MAC)</div>', unsafe_allow_html=True)
            st.markdown(
                f"""
                <div class="mt5-ticket">
                    <div class="mt5-row"><span class="mt5-k">1. Symbol i MT5</span><span class="mt5-v">{mt5_sym}</span></div>
                    <div class="mt5-row"><span class="mt5-k">2. Ordertyp</span><span class="mt5-v" style="color:#93C5FD;">{mt5_ord}</span></div>
                    <div class="mt5-row"><span class="mt5-k">3. Lots (Volym)</span><span class="mt5-v" style="color:#34D399; font-size:1.2rem;">{lots:.2f}</span></div>
                    <div class="mt5-row"><span class="mt5-k">4. Price (Entry)</span><span class="mt5-v">{entry_px:.5g}</span></div>
                    <div class="mt5-row"><span class="mt5-k">5. Stop Loss (±{atr_mult:.2f} ATR)</span><span class="mt5-v" style="color:#FCA5A5;">{sl_px:.5g}</span></div>
                    <div class="mt5-row"><span class="mt5-k">6. Take Profit ({target_r:.1f}R)</span><span class="mt5-v" style="color:#6EE7B7;">{tp_px:.5g}</span></div>
                    <div class="mt5-row"><span class="mt5-k">7. Trailing Stop</span><span class="mt5-v" style="color:#94A3B8;">AV (BE: Off)</span></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if adx_ok and cluster_ok and risk_cap_ok and sl_dir_ok:
        if st.button(f"✅ STEG 3: Logga {sel_asset} ({lots:.2f} lots) i Journalen", type="primary", use_container_width=True):
            next_id = int(pd.to_numeric(journal["ID"], errors="coerce").max() + 1) if not journal.empty else 1
            new_row = pd.DataFrame([{
                "ID": next_id,
                "Date": today_str,
                "Strategy": "FVG",
                "Asset": sel_asset,
                "Cluster": cluster_name,
                "Direction": direction,
                "Bias": bias_choice,
                "ADX": cur_adx,
                "Grade": grade_str,
                "Lots": lots,
                "Entry_Px": round(entry_px, 5) if entry_px > 0 else "",
                "SL_Px": round(sl_px, 5) if sl_px > 0 else "",
                "TP_Px": round(tp_px, 5) if tp_px > 0 else "",
                "Setup": f"Fib {best_rule.get('Fib','')} | {ent_code} | {sl_code}",
                "Target_R": target_r,
                "Risk_Pct": risk_to_use,
                "Risk_USD": round(risk_usd, 2),
                "Status": "Open",
                "PnL_R": 0.0,
                "PnL_USD": 0.0,
                "Discipline": "",
                "Chart_Image": "",
            }])
            save_journal(pd.concat([journal, new_row], ignore_index=True))
            st.success(f"Loggade och molnsynkade {sel_asset} ({lots:.2f} lots)!")
            st.rerun()

with tab2:
    st.markdown('<div class="sec-hdr">📥 STEG 1: VÄLJ TILLGÅNG FRÅN ASIASWEEP_PRO LARM</div>', unsafe_allow_html=True)
    sw_c1, sw_c2 = st.columns([2, 1])
    sw_asset = sw_c1.selectbox("Sweep-tillgång (97%+ MC Pass)", list(SWEEP_PRO_RULES.keys()), key="sw_asset")
    a_dir = sw_c2.radio("Riktning", ["Long", "Short"], horizontal=True, key="asia_dir")

    sw_meta = SWEEP_PRO_RULES[sw_asset]
    sw_cluster = get_cluster(sw_asset)
    active_clusters = [get_cluster(a) for a in open_df["Asset"].tolist()] if not open_df.empty else []
    sw_cluster_ok = sw_cluster not in active_clusters
    risk_sweep = 200000.0 * (active_std_risk / 100.0)
    sw_risk_ok = (open_risk_pct + active_std_risk) <= 3.75

    if not sw_cluster_ok:
        st.markdown(f'<div class="status-stop">🔴 KLUSTERSPÄRR: Du har redan en öppen trade i [{sw_cluster}]</div>', unsafe_allow_html=True)
    elif not sw_risk_ok:
        st.markdown('<div class="status-stop">🔴 RISKTAK: Max 3.75% total öppen risk uppnådd</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="status-go">⚡ GODKÄND {sw_asset} ({active_std_risk:.2f}% RISK = ${risk_sweep:,.0f} • [{sw_cluster}] LEDIGT)</div>', unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="rule-grid">
            <div class="rule-cell">
                <div class="rule-lbl">Aktiva Sessioner</div>
                <div class="rule-val" style="font-size:0.95rem;">{sw_meta['Sessions']}</div>
                <div class="rule-sub">MT5: {get_mt5_symbol(sw_asset)} • Market Order</div>
            </div>
            <div class="rule-cell">
                <div class="rule-lbl">Validerat Filter & Mål</div>
                <div class="rule-val" style="font-size:0.92rem;">{sw_meta['Filter']}</div>
                <div class="rule-sub">{sw_meta['Label']}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sec-hdr">📲 STEG 2: MATA IN VÄRDEN FRÅN MOBILNOTISEN</div>', unsafe_allow_html=True)
    ak1, ak2, ak3 = st.columns(3)
    a_ent = ak1.number_input("Entry (från larm)", min_value=0.0, value=0.0, format=sw_meta["Fmt"], key="asia_ent")
    a_sl = ak2.number_input("SL (från larm)", min_value=0.0, value=0.0, format=sw_meta["Fmt"], key="asia_sl")
    a_tp_in = ak3.number_input("TP 1.5R (valfritt)", min_value=0.0, value=0.0, format=sw_meta["Fmt"], key="asia_tp")

    a_lots = 0.0
    a_tp_calc = 0.0
    a_dir_ok = True
    if a_ent > 0 and a_sl > 0:
        if a_dir == "Long" and a_sl >= a_ent:
            a_dir_ok = False
            st.error(f"⚠️ FEL RIKTNING: På {sw_asset} **Long** måste SL ligga **under** Entry.")
        elif a_dir == "Short" and a_sl <= a_ent:
            a_dir_ok = False
            st.error(f"⚠️ FEL RIKTNING: På {sw_asset} **Short** måste SL ligga **över** Entry.")
        else:
            r_dist = abs(a_ent - a_sl)
            a_tp_calc = a_tp_in if a_tp_in > 0 else (a_ent + 1.5 * r_dist if a_dir == "Long" else a_ent - 1.5 * r_dist)
            a_lots = calc_mt5_lots(sw_asset, a_ent, a_sl, risk_sweep)
            a_ord = "Market Execution (Buy)" if a_dir == "Long" else "Market Execution (Sell)"
            st.markdown('<div class="sec-hdr">📲 MT5 ORDER-BILJETT (KNAPPA IN INOM 5 MIN)</div>', unsafe_allow_html=True)
            st.markdown(
                f"""
                <div class="mt5-ticket">
                    <div class="mt5-row"><span class="mt5-k">1. Symbol i MT5</span><span class="mt5-v">{get_mt5_symbol(sw_asset)}</span></div>
                    <div class="mt5-row"><span class="mt5-k">2. Ordertyp</span><span class="mt5-v" style="color:#93C5FD;">{a_ord}</span></div>
                    <div class="mt5-row"><span class="mt5-k">3. Lots (Volym)</span><span class="mt5-v" style="color:#34D399; font-size:1.2rem;">{a_lots:.2f}</span></div>
                    <div class="mt5-row"><span class="mt5-k">4. Stop Loss (SL)</span><span class="mt5-v" style="color:#FCA5A5;">{a_sl:.5g}</span></div>
                    <div class="mt5-row"><span class="mt5-k">5. Take Profit (1.5R)</span><span class="mt5-v" style="color:#6EE7B7;">{a_tp_calc:.5g}</span></div>
                    <div class="mt5-row"><span class="mt5-k">6. Trailing Stop</span><span class="mt5-v" style="color:#94A3B8;">AV (BE: Off)</span></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if a_dir_ok and sw_cluster_ok and sw_risk_ok:
        if st.button(f"✅ STEG 3: Logga {sw_asset} ({a_lots:.2f} lots) i Journalen", type="primary", use_container_width=True):
            next_id = int(pd.to_numeric(journal["ID"], errors="coerce").max() + 1) if not journal.empty else 1
            new_row = pd.DataFrame([{
                "ID": next_id,
                "Date": today_str,
                "Strategy": "Vol_Sweep_Pro",
                "Asset": sw_asset,
                "Cluster": sw_cluster,
                "Direction": a_dir,
                "Bias": "Asia/PDH-PDL",
                "ADX": 0.0,
                "Grade": "Standard",
                "Lots": a_lots,
                "Entry_Px": a_ent if a_ent > 0 else "",
                "SL_Px": a_sl if a_sl > 0 else "",
                "TP_Px": round(a_tp_calc, 5) if a_tp_calc > 0 else "",
                "Setup": sw_meta["Filter"],
                "Target_R": 1.5,
                "Risk_Pct": active_std_risk,
                "Risk_USD": round(risk_sweep, 2),
                "Status": "Open",
                "PnL_R": 0.0,
                "PnL_USD": 0.0,
                "Discipline": "",
                "Chart_Image": "",
            }])
            save_journal(pd.concat([journal, new_row], ignore_index=True))
            st.success(f"Loggade och molnsynkade {sw_asset} ({a_lots:.2f} lots)!")
            st.rerun()

with tab3:
    if not journal.empty and get_webhook_url():
        if st.button("☁️ Synka befintliga trades till Google Sheets nu", use_container_width=True):
            save_journal(journal)
            st.success("Allt är nu uppsynkat till FTMO Journal!")
    if open_df.empty:
        st.info("Inga öppna trades just nu.")
    else:
        for idx, row in open_df.iterrows():
            t_id = int(float(row["ID"]))
            lot_txt = f" • {row['Lots']} lots" if str(row.get("Lots", "")) not in ("", "0", "0.0", "nan") else ""
            px_txt = f" | Entry: {row['Entry_Px']} • SL: {row['SL_Px']} • TP: {row['TP_Px']}" if str(row.get("Entry_Px", "")) not in ("", "nan") else ""
            st.markdown(
                f"""
                <div class="card-box">
                    <div style="font-size:1.1rem; font-weight:800; color:#F8FAFC;">#{t_id} {row['Asset']} — {row['Direction']}{lot_txt} ({row['Bias']} • {row['Grade']})</div>
                    <div style="color:#9CA3AF; font-size:0.86rem; margin-top:4px;">{row['Setup']} • [{row['Cluster']}] • Risk: ${row['Risk_USD']}{px_txt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            dc1, dc2 = st.columns([1, 2])
            disc_val = dc1.selectbox("Regelföljd", ["100% Regelföljd", "Avvikelse"], key=f"disc_{idx}")
            up_img = dc2.file_uploader("Ladda upp avslutad skärmdump (PNG/JPG)", type=["png", "jpg", "jpeg", "webp"], key=f"img_{idx}")

            b1, b2, b3 = st.columns(3)
            if b1.button(f"✅ Vinst (+{row['Target_R']}R)", key=f"win_{idx}", use_container_width=True):
                with st.spinner("Sparar bild & resultat på Google Drive..."):
                    img_url = upload_image_to_drive(up_img, t_id, str(row["Asset"]))
                    r_mult = float(row["Target_R"])
                    journal.loc[idx, ["Status", "PnL_R", "PnL_USD", "Discipline", "Chart_Image"]] = [
                        "Win", r_mult, round(float(row["Risk_USD"]) * r_mult, 2), disc_val, img_url
                    ]
                    save_journal(journal)
                st.rerun()
            if b2.button("❌ Förlust (-1R)", key=f"loss_{idx}", use_container_width=True):
                with st.spinner("Sparar bild & resultat på Google Drive..."):
                    img_url = upload_image_to_drive(up_img, t_id, str(row["Asset"]))
                    journal.loc[idx, ["Status", "PnL_R", "PnL_USD", "Discipline", "Chart_Image"]] = [
                        "Loss", -1.0, -float(row["Risk_USD"]), disc_val, img_url
                    ]
                    save_journal(journal)
                st.rerun()
            if b3.button("⚪ BE (0R)", key=f"be_{idx}", use_container_width=True):
                with st.spinner("Sparar bild & resultat på Google Drive..."):
                    img_url = upload_image_to_drive(up_img, t_id, str(row["Asset"]))
                    journal.loc[idx, ["Status", "PnL_R", "PnL_USD", "Discipline", "Chart_Image"]] = [
                        "BE", 0.0, 0.0, disc_val, img_url
                    ]
                    save_journal(journal)
                st.rerun()

with tab4:
    st.markdown("#### 📋 Alla 15 Monte Carlo-validerade FVG-tillgångar (Max 2.5R Psykologiskt Tak)")
    book_rows = []
    for asset in sorted(list({r["Asset"] for r in fvg_rules})):
        r = sorted([x for x in fvg_rules if x["Asset"] == asset], key=lambda x: x.get("PF_OOS", 0), reverse=True)[0]
        sl_txt_row, _ = get_sl_info(str(r.get("SL", "")))
        capped_r = min(float(r.get("Target_R", 2.0)), MAX_FVG_TARGET_R)
        book_rows.append({
            "Tillgång": asset,
            "MT5 Symbol": get_mt5_symbol(asset),
            "Kluster": get_cluster(asset),
            "Fib": r.get("Fib", "-"),
            "Ordertyp": r.get("Entry", "-"),
            "Stop Loss": sl_txt_row,
            "Target": f"{capped_r:.1f}R",
        })
    st.dataframe(pd.DataFrame(book_rows), use_container_width=True, hide_index=True)

with tab5:
    if journal.empty:
        st.info("Journalen är tom ännu.")
    else:
        st.dataframe(
            journal.sort_values("ID", ascending=False),
            use_container_width=True,
            hide_index=True,
            column_config={"Chart_Image": st.column_config.LinkColumn("Trade Skärmdump")},
        )
        csv_bytes = journal.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Ladda ner Journal (CSV)", csv_bytes, "ftmo_journal_backup.csv", "text/csv")
