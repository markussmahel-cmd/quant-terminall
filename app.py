import os
import json
from datetime import datetime, timedelta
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
    @import url('https://googleapis.com');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    .stApp {
        background: radial-gradient(circle at top right, #111827 0%, #070B14 65%);
        color: #F8FAFC;
    }

    /* Dölj Streamlit-meny & footer för ren app-känsla */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {background: transparent !important;}

    /* Kort & containrar */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(15, 23, 42, 0.78);
        border: 1px solid rgba(56, 189, 248, 0.22) !important;
        border-radius: 16px !important;
        padding: 16px !important;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
        backdrop-filter: blur(12px);
    }

    /* Metric-värden i monospace */
    div[data-testid="stMetricValue"] {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 1.45rem !important;
        font-weight: 700 !important;
        color: #F8FAFC !important;
    }
    div[data-testid="stMetricLabel"] {
        color: #94A3B8 !important;
        font-size: 0.78rem !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    div[data-testid="stMetricDelta"] {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.85rem !important;
    }

    /* Custom Status Banners */
    .status-go {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.18), rgba(6, 95, 70, 0.28));
        border: 1px solid #10B981;
        border-left: 5px solid #10B981;
        border-radius: 12px;
        padding: 14px 16px;
        margin: 10px 0 14px 0;
        color: #ECFDF5;
    }
    .status-nogo {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.18), rgba(127, 29, 29, 0.28));
        border: 1px solid #EF4444;
        border-left: 5px solid #EF4444;
        border-radius: 12px;
        padding: 14px 16px;
        margin: 10px 0 14px 0;
        color: #FEF2F2;
    }
    .exec-box {
        background: rgba(30, 41, 59, 0.75);
        border: 1px solid rgba(99, 102, 241, 0.35);
        border-left: 4px solid #6366F1;
        border-radius: 10px;
        padding: 12px 14px;
        margin: 8px 0 12px 0;
        font-size: 0.92rem;
        line-height: 1.45;
    }
    .top-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid #1E293B;
        border-radius: 12px;
        padding: 10px 14px;
        margin-bottom: 14px;
        font-size: 0.82rem;
    }
    .mono {
        font-family: 'JetBrains Mono', monospace;
        font-weight: 600;
    }
    .pill-green {
        background: rgba(16, 185, 129, 0.18);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.4);
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
    }
    .pill-amber {
        background: rgba(245, 158, 11, 0.18);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.4);
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
    }

    /* Flikar & Knappar */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: rgba(15, 23, 42, 0.7);
        padding: 4px;
        border-radius: 12px;
        border: 1px solid #1E293B;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        color: #94A3B8;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1E293B !important;
        color: #F8FAFC !important;
    }
    button[kind="primary"] {
        background: linear-gradient(135deg, #10B981, #059669) !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        color: #FFFFFF !important;
        padding: 0.55rem 1rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

APP_PIN = os.environ.get("FVG_APP_PIN", "2026")
STRATEGY_FILES = {
    "FVG": "streamlit_rules_80pass.json",
    "Asia Sweep": "asia_sweep_rules.json",
}
JOURNAL_PATH = "live_journal.csv"

BLOCKED_EXOTICS = {"EURNOK", "USDNOK", "EURSEK", "USDSEK", "USDMXN", "USDZAR"}

BIAS_OPTIONS = [
    "L3 Long (Maximal trend)",
    "L2 Long (Stark bias)",
    "L1 Long (Grund-bias)",
    "L3 Short (Maximal trend)",
    "L2 Short (Stark bias)",
    "L1 Short (Grund-bias)",
    "L0 Neutral (Ingen riktning)",
]

SL_DESCRIPTIONS = {
    "SL01": "Option A: Bakom 4H-sving (Fib 1.00 / strukturgräns)",
    "SL02": "Option A: Bakom 4H-sving + liten buffert",
    "SL03": "Option A: Bakom 4H-sving + utökad buffert",
    "SL04": "Option C: Bakom FVG-ytterkant (Boundary)",
    "SL05": "Option C: Bakom FVG-ytterkant + tight ATR/tick-buffert",
    "SL06": "Option C: Bakom FVG-ytterkant + bredare ATR-buffert",
    "SL07": "Option D: Bakom 15m CISD-botten/topp + minimal buffert",
    "SL08": "Option D: Bakom 15m CISD-botten/topp + standard ATR-buffert",
    "SL09": "Option D: Bakom 15m CISD-botten/topp + utökad ATR-buffert",
    "SL10": "Option D: Bakom 15m CISD-struktur + Minimum SL Floor",
    "SL11": "Option D: Bakom 15m svep-wick (Turtle Soup) + minimal buffert",
    "SL12": "Option D: Bakom 15m svep-wick (Turtle Soup) + tight ATR-buffert",
    "SL13": "Option D: Bakom 15m svep-wick (Turtle Soup) + standard ATR-buffert",
    "SL14": "Option D: Bakom 15m svep-wick (Turtle Soup) + utökad ATR-buffert",
    "SL15": "Option D: Bakom 15m svep-wick + Minimum SL Floor",
    "SL16": "Option D: Maximal skyddsbuffert bakom svep + SL Floor",
}

def describe_sl(sl_code: str) -> str:
    code = str(sl_code).upper().strip()
    if code in SL_DESCRIPTIONS:
        return SL_DESCRIPTIONS[code]
    if code in {"SL01", "SL02", "SL03"}:
        return "Option A (4H Fib-struktur)"
    if code in {"SL04", "SL05", "SL06"}:
        return "Option C (FVG-ytterkant + buffert)"
    return "Option D (15m svep-botten/topp + ATR-buffert)"

def currency_clusters(sym: str) -> set:
    if sym in {"US100", "NAS100", "USTEC", "US500", "SPX500", "US30", "US2000"}:
        return {"US_INDEX"}
    if sym in {"BTCUSD", "ETHUSD", "SOLUSD", "BNBUSD", "XRPUSD", "ADAUSD", "DOGEUSD"}:
        return {"CRYPTO"}
    if sym == "XAUUSD":
        return {"USD", "XAU"}
    if sym == "XPTUSD":
        return {"USD", "XPT"}
    if len(sym) == 6 and sym.isalpha():
        return {sym[:3], sym[3:]}
    return {sym}

def select_best_rules_per_fib(sym_rules: list[dict]) -> list[dict]:
    """Väljer 1 styrd regel per godkänd Fib-nivå med prioritet på Direct_Limit."""
    by_fib = {}
    for r in sym_rules:
        fib = str(r.get("Fib", "-"))
        by_fib.setdefault(fib, []).append(r)

    chosen = []
    for fib in sorted(by_fib.keys()):
        candidates = sorted(
            by_fib[fib],
            key=lambda x: (
                1 if x.get("Entry") == "Direct_Limit" else 0,
                x.get("PF_OOS", 0.0),
                x.get("PF_All", 0.0),
                x.get("Exp_R", 0.0),
            ),
            reverse=True,
        )
        chosen.append(candidates[0])
    return chosen

@st.cache_data
def load_rules(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return list(data.values())
    return []

def load_journal() -> pd.DataFrame:
    cols = [
        "Timestamp", "Strategy", "Asset", "Direction", "Status", "Fib", "Entry_Type",
        "SL_Code", "Target_R", "Bias", "ADX", "Entry_Price", "SL_Price", "TP_Price",
        "Risk_Pct", "Risk_USD", "Net_PnL_USD"
    ]
    if os.path.exists(JOURNAL_PATH):
        return pd.read_csv(JOURNAL_PATH)
    return pd.DataFrame(columns=cols)

def calc_risk_pct(phase: str, start_bal: float, cur_bal: float, hwm: float, high_pf: bool) -> tuple:
    gain_pct = (cur_bal - start_bal) / start_bal * 100.0
    dd_hwm = (hwm - cur_bal) / hwm * 100.0 if hwm > 0 else 0.0
    if phase == "Challenge":
        if dd_hwm >= 3.0:
            return (0.75 if high_pf else 0.625), "Drawdown-broms (-3,0 % från HWM)"
        return (1.50 if high_pf else 1.25), "Standard Challenge-risk"
    if dd_hwm >= 2.5:
        return 0.40, "Funded nödbroms (-2,5 % från HWM)"
    if gain_pct < 2.0:
        return (0.75 if high_pf else 0.50), "Funded skyddsläge (< +2,0 % buffert)"
    return (1.00 if high_pf else 0.75), "Funded skördeläge (>= +2,0 % buffert)"

# --- PIN-INLOGGNING ---
if "auth" not in st.session_state:
    st.session_state.auth = False
if not st.session_state.auth:
    st.markdown("<br>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("### ⚡ QUANT TERMINAL")
        st.caption("FTMO • cTrader Risk & Execution Engine (v4_P4)")
        pin = st.text_input("PIN-kod", type="password", placeholder="••••")
        if st.button("Lås upp terminal", type="primary", use_container_width=True):
            if pin == APP_PIN:
                st.session_state.auth = True
                st.rerun()
            else:
                st.error("Fel PIN-kod.")
    st.stop()

fvg_rules = load_rules(STRATEGY_FILES["FVG"])
asia_rules = load_rules(STRATEGY_FILES["Asia Sweep"])
journal = load_journal()

# --- SIDOMENY ---
with st.sidebar:
    st.header("⚙️ FTMO Konto (cTrader)")
    acct_size = st.selectbox("Kontostorlek (USD)", [200000, 400000, 100000, 50000], index=0)
    phase = st.selectbox("Fas", ["Challenge", "Funded"], index=0)
    cur_bal = st.number_input("Aktuellt saldo (USD)", value=float(acct_size), step=500.0)
    hwm_bal = st.number_input("High Water Mark (USD)", value=float(max(acct_size, cur_bal)), step=500.0)
    st.divider()
    st.caption(f"FVG-regler: {len(fvg_rules)} st (~0,90 trades/v)")
    st.caption(f"Asia Sweep-regler: {len(asia_rules)} st" if asia_rules else "Asia Sweep: Väntar på asia_sweep_rules.json")

# --- HEADER & KONTOSTATUS-REMSA ---
dd_pct = ((hwm_bal - cur_bal) / hwm_bal * 100.0) if hwm_bal > 0 else 0.0
dd_pill = f'<span class="pill-amber">DD -{dd_pct:.2f}%</span>' if dd_pct >= 2.0 else f'<span class="pill-green">DD -{dd_pct:.2f}%</span>'

st.markdown(
    f"""
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <div>
            <span style="font-size:1.35rem; font-weight:700; letter-spacing:-0.02em;">⚡ QUANT TERMINAL</span>
            <span style="color:#64748B; font-size:0.82rem; margin-left:6px;">cTrader v4_P4</span>
        </div>
        <span class="pill-green">{phase.upper()}</span>
    </div>
    <div class="top-bar">
        <div>Saldo: <span class="mono">${cur_bal:,.0f}</span></div>
        <div>HWM: <span class="mono">${hwm_bal:,.0f}</span></div>
        <div>{dd_pill}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab1, tab2, tab3 = st.tabs(["🎯 Orderkort", "📒 Journal", "📚 Regelbok"])

with tab1:
    strategy = st.radio("Strategi", ["FVG", "Asia Sweep"], horizontal=True)
    active_rules = fvg_rules if strategy == "FVG" else asia_rules

    if not active_rules:
        if strategy == "Asia Sweep":
            st.info(
                "**Asia Sweep är redo att kopplas in.** "
                "När testerna i Colab är godkända sparar du filen som `asia_sweep_rules.json` "
                "i samma mapp som `app.py` så aktiveras den automatiskt här."
            )
        else:
            st.error(f"Saknar `{STRATEGY_FILES['FVG']}` i app-mappen.")
        st.stop()

    approved_syms = sorted({r["Asset"] for r in active_rules if "Asset" in r})
    c1, c2 = st.columns(2)
    sym = c1.selectbox(f"Tillgång ({len(approved_syms)} st)", approved_syms)
    bias_choice = c2.selectbox("HTF Bias (Scanner)", BIAS_OPTIONS)

    bias_code = bias_choice.split()[0]
    if "Long" in bias_choice:
        direction = "Long"
        bias_ok = True
    elif "Short" in bias_choice:
        direction = "Short"
        bias_ok = True
    else:
        direction = "Neutral"
        bias_ok = False

    raw_sym_rules = [r for r in active_rules if r.get("Asset") == sym]
    fib_winners = select_best_rules_per_fib(raw_sym_rules)

    if len(fib_winners) == 1:
        rule = fib_winners[0]
    else:
        fib_choice = st.radio(
            f"{sym} har {len(fib_winners)} godkända Fib-zoner — vilken zon testar priset?",
            range(len(fib_winners)),
            format_func=lambda i: f"Fib {fib_winners[i]['Fib']} ({fib_winners[i]['Entry']} → {fib_winners[i]['Target_R']:g}R)",
            horizontal=True,
        )
        rule = fib_winners[fib_choice]

    sl_code = str(rule.get("SL", "-"))

    st.markdown(
        f"""
        <div class="exec-box">
            <strong>🎯 ORDERINSTRUKTION ({sym} {direction}):</strong><br>
            Lägg <strong>{rule.get('Entry')}</strong> på <strong>Fib {rule.get('Fib')}</strong> •
            SL: <strong>{sl_code}</strong> ({describe_sl(sl_code)}) •
            Target: <strong>{rule.get('Target_R'):g}R</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c3, c4 = st.columns(2)
    entry_px = c3.number_input("Entry-pris (Fib-nivå)", value=1.00000, format="%.5f")
    sl_px = c4.number_input(f"Stop Loss ({sl_code})", value=0.99700, format="%.5f")

    if strategy == "FVG":
        c5, c6 = st.columns(2)
        adx_val = c5.number_input("4H ADX(14)", value=25.0, step=1.0)
        news_block = c6.checkbox("Röd nyhet ±30 min", value=False)
    else:
        adx_val = 25.0
        news_block = st.checkbox("Röd nyhet ±30 min", value=False)

    # Beräkningar
    high_pf = bool(rule.get("PF_All", 0.0) >= 1.75)
    risk_pct, risk_reason = calc_risk_pct(phase, float(acct_size), float(cur_bal), float(hwm_bal), high_pf)
    risk_usd = cur_bal * (risk_pct / 100.0)
    sl_dist = abs(entry_px - sl_px)
    target_r = float(rule.get("Target_R", 2.0))
    tp_px = entry_px + sl_dist * target_r if direction == "Long" else entry_px - sl_dist * target_r

    # Gemensamma portfölj- & klusterspärrar
    open_trades = journal[journal["Status"] == "ÖPPEN"] if not journal.empty else journal
    week_ago = datetime.now() - timedelta(days=7)
    j_dates = pd.to_datetime(journal["Timestamp"], errors="coerce") if not journal.empty else pd.Series(dtype="datetime64[ns]")
    week_count = int((j_dates >= week_ago).sum()) if not journal.empty else 0
    max_conc = 2 if phase == "Funded" else 3

    active_clusters = set()
    for s_open in open_trades["Asset"].dropna().astype(str):
        active_clusters |= currency_clusters(s_open)
    cluster_conflict = bool(currency_clusters(sym) & active_clusters)

    blocks = []
    if sym in BLOCKED_EXOTICS:
        blocks.append("Exotic-spärr")
    if not bias_ok:
        blocks.append("L0 Neutral — ingen tydlig HTF Bias (rita inte Fib)")
    min_adx = float(rule.get("Min_ADX", 20.0))
    if strategy == "FVG" and adx_val < min_adx:
        blocks.append(f"4H ADX < {min_adx:.0f} (Dvala)")
    if news_block:
        blocks.append("Röd nyhet inom ±30 min")
    if sl_dist == 0:
        blocks.append("Entry och SL kan inte vara lika")
    if week_count >= 6:
        blocks.append(f"Veckotak ({week_count}/6)")
    if len(open_trades) >= max_conc:
        blocks.append(f"Max samtidiga trades ({len(open_trades)}/{max_conc})")
    if cluster_conflict:
        blocks.append(f"Kluster låst ({', '.join(sorted(currency_clusters(sym) & active_clusters))})")

    if blocks:
        st.markdown(
            f'<div class="status-nogo">🛑 <strong>NO-GO:</strong> {" • ".join(blocks)}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="status-go">✅ <strong>GO [{strategy} • {bias_code} {direction}]</strong> — '
            f'Knappa in <span class="mono">{risk_pct:.3g} %</span> risk i cTrader (<span class="mono">${risk_usd:,.0f}</span>)</div>',
            unsafe_allow_html=True,
        )

    with st.container(border=True):
        dir_badge = "🟢 LONG" if direction == "Long" else ("🔴 SHORT" if direction == "Short" else "⚪ NEUTRAL")
        st.markdown(f"**cTrader Orderkort • {sym} • {dir_badge} ({bias_code})**")
        m1, m2 = st.columns(2)
        m1.metric("Risk i cTrader", f"{risk_pct:.3g} %", f"${risk_usd:,.0f}")
        m2.metric("Target", f"{target_r:g}R", f"TP: {tp_px:.5f}")
        m3, m4 = st.columns(2)
        m3.metric("Entry", f"{entry_px:.5f}", f"{rule.get('Entry', '-')} @ Fib {rule.get('Fib', '-')}")
        m4.metric("Stop Loss", f"{sl_px:.5f}", f"Regel: {sl_code}")
        st.caption(f"📍 **SL-placering ({sl_code}):** {describe_sl(sl_code)}")
        st.caption("🔒 **Management:** Låt löpa till TP • BE: Off • Partials: Nej")
        st.caption(
            f"📊 {risk_reason} • PF: {rule.get('PF_All', 0.0):.2f} "
            f"(OOS: {rule.get('PF_OOS', 0.0):.2f}, N={rule.get('N', 0)})"
        )

    if st.button(f"Logga {strategy}-trade som ÖPPEN", type="primary", use_container_width=True, disabled=bool(blocks)):
        new_row = {
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Strategy": strategy, "Asset": sym, "Direction": direction, "Status": "ÖPPEN",
            "Fib": rule.get("Fib", "-"), "Entry_Type": rule.get("Entry", "-"),
            "SL_Code": sl_code, "Target_R": target_r, "Bias": bias_code,
            "ADX": adx_val, "Entry_Price": entry_px, "SL_Price": sl_px, "TP_Price": tp_px,
            "Risk_Pct": risk_pct, "Risk_USD": round(risk_usd, 2), "Net_PnL_USD": 0.0,
        }
        journal = pd.concat([journal, pd.DataFrame([new_row])], ignore_index=True)
        journal.to_csv(JOURNAL_PATH, index=False)
        st.toast(f"{strategy}-trade sparad i journalen!")

with tab2:
    st.subheader("Live-Journal (FVG + Asia Sweep)")
    if journal.empty:
        st.info("Inga trades loggade ännu.")
    else:
        filt = st.radio("Visa", ["Alla", "FVG", "Asia Sweep"], horizontal=True)
        j_view = journal if filt == "Alla" else journal[journal["Strategy"] == filt]
        st.dataframe(j_view, use_container_width=True, hide_index=True)

with tab3:
    book_choice = st.radio("Visa regelbok", ["FVG (48 regler)", "Asia Sweep"], horizontal=True)
    chosen_rules = fvg_rules if book_choice.startswith("FVG") else asia_rules
    if not chosen_rules:
        st.info("Inga regler laddade för denna strategi ännu.")
    else:
        df_rules = pd.DataFrame(chosen_rules)
        df_rules["SL_Placering"] = df_rules["SL"].apply(describe_sl)
        syms_in_book = sorted({r["Asset"] for r in chosen_rules if "Asset" in r})
        filter_asset = st.selectbox("Filtrera tillgång", [f"Alla ({len(syms_in_book)} st)"] + syms_in_book)
        if not filter_asset.startswith("Alla"):
            df_rules = df_rules[df_rules["Asset"] == filter_asset]
        st.dataframe(df_rules, use_container_width=True, hide_index=True)