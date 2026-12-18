"""TradingAgents dashboard.

Type a ticker or company name, watch the agents work in real time (who is working,
which data each one pulls, what each one argues and decides), then read a clear
summary of the conclusions and the final rating.
"""

import datetime as dt
import html
import json
import os
import re
import time

import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="TradingAgents · ניתוח מניות", page_icon="📈", layout="wide")

# ----------------------------------------------------------------------------- styles
st.markdown(
    """
<style>
[data-testid="stMainBlockContainer"], .block-container { direction: rtl; }
.stMarkdown, .stTextInput, .stSelectbox, .stExpander, .stAlert, .stRadio, .stMultiSelect, .stDateInput { direction: rtl; text-align: right; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
code, pre, .ltr { direction: ltr; text-align: left; }
.block-container { padding-top: 2rem; max-width: 1250px; }

.pipeline { display: grid; grid-template-columns: repeat(5, 1fr); gap: .6rem; margin: .5rem 0 1rem; }
.team { border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: .6rem; background: rgba(128,128,128,.04); }
.team h4 { margin: 0 0 .45rem; font-size: .82rem; opacity: .7; font-weight: 600; }
.agent { display: flex; align-items: center; gap: .45rem; padding: .38rem .5rem; margin-bottom: .3rem;
         border-radius: 8px; font-size: .86rem; border: 1px solid transparent; }
.agent .dot { width: 9px; height: 9px; border-radius: 50%; flex: none; }
.agent .sub { margin-inline-start: auto; font-size: .72rem; opacity: .75; }
.agent.wait { opacity: .45; }
.agent.wait .dot { background: #8c959f; }
.agent.work { background: rgba(9,105,218,.10); border-color: rgba(9,105,218,.45); font-weight: 600; }
.agent.work .dot { background: #0969da; animation: pulse 1s infinite; }
.agent.done { background: rgba(26,127,55,.08); }
.agent.done .dot { background: #1a7f37; }
.agent.skip { opacity: .3; text-decoration: line-through; }
.agent.skip .dot { background: transparent; border: 1px solid #8c959f; }
@keyframes pulse { 0%,100% { opacity: 1 } 50% { opacity: .25 } }
@media (max-width: 800px) { .pipeline { grid-template-columns: 1fr 1fr; } }

.feed-item { display: flex; gap: .6rem; padding: .35rem 0; border-bottom: 1px dashed rgba(128,128,128,.2); font-size: .88rem; }
.feed-item .t { opacity: .5; font-size: .75rem; min-width: 3.4rem; direction: ltr; }

.decision-card { border-radius: 16px; padding: 1.2rem 1.4rem; margin: .6rem 0 1rem; }
.decision-card .rating { font-size: 2.6rem; font-weight: 800; line-height: 1.1; }
.decision-card .he { font-size: 1.1rem; font-weight: 600; opacity: .85; }
.decision-card .meta { font-size: .85rem; opacity: .7; margin-top: .3rem; }

.verdict { border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: .7rem .8rem; height: 100%; }
.verdict .who { font-weight: 700; font-size: .92rem; }
.verdict .stance { display: inline-block; font-size: .75rem; font-weight: 700; border-radius: 999px; padding: .05rem .55rem; margin: .25rem 0 .35rem; }
.verdict .line { font-size: .86rem; }
.bull { background: rgba(26,127,55,.14); color: #1a7f37; }
.bear { background: rgba(207,34,46,.13); color: #cf222e; }
.neutral { background: rgba(154,103,0,.14); color: #9a6700; }

.meter { display: flex; height: 12px; border-radius: 999px; overflow: hidden; margin: .3rem 0 .2rem; }
.kv { border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: .6rem .8rem; }
.kv .k { font-size: .75rem; opacity: .65; }
.kv .v { font-size: 1.05rem; font-weight: 700; }
</style>
""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------- agents
ANALYSTS = {
    "market": ("Market Analyst", "📊", "אנליסט טכני", "market_report"),
    "social": ("Social Analyst", "💬", "אנליסט סנטימנט", "sentiment_report"),
    "news": ("News Analyst", "📰", "אנליסט חדשות", "news_report"),
    "fundamentals": ("Fundamentals Analyst", "🏦", "אנליסט פונדמנטלי", "fundamentals_report"),
}
AGENTS = {  # node name -> (icon, Hebrew name, team)
    **{v[0]: (v[1], v[2], "analysts") for v in ANALYSTS.values()},
    "Bull Researcher": ("🐂", "חוקר שורי", "research"),
    "Bear Researcher": ("🐻", "חוקר דובי", "research"),
    "Research Manager": ("🧑‍⚖️", "מנהל המחקר", "research"),
    "Trader": ("🧑‍💼", "טריידר", "trader"),
    "Aggressive Analyst": ("🔥", "סיכון אגרסיבי", "risk"),
    "Conservative Analyst": ("🛡️", "סיכון שמרני", "risk"),
    "Neutral Analyst": ("⚖️", "סיכון ניטרלי", "risk"),
    "Portfolio Manager": ("🏛️", "מנהל התיק", "pm"),
}
TEAMS = [
    ("analysts", "1 · צוות אנליסטים"),
    ("research", "2 · דיון מחקר"),
    ("trader", "3 · מסחר"),
    ("risk", "4 · ניהול סיכונים"),
    ("pm", "5 · החלטה"),
]
TOOL_HE = {
    "get_stock_data": "נתוני מחיר היסטוריים",
    "get_indicators": "אינדיקטור טכני",
    "get_news": "חדשות על החברה",
    "get_global_news": "חדשות מאקרו גלובליות",
    "get_insider_transactions": "עסקאות בעלי עניין",
    "get_fundamentals": "נתונים פונדמנטליים",
    "get_balance_sheet": "מאזן",
    "get_cashflow": "תזרים מזומנים",
    "get_income_statement": "דוח רווח והפסד",
}
RATINGS = {
    "BUY": ("קנייה", "#1a7f37"),
    "OVERWEIGHT": ("משקל יתר", "#4c9a2a"),
    "HOLD": ("החזקה", "#9a6700"),
    "UNDERWEIGHT": ("משקל חסר", "#c2410c"),
    "SELL": ("מכירה", "#cf222e"),
}
STANCE_HE = {"bullish": ("שורי", "bull"), "bearish": ("דובי", "bear"), "neutral": ("ניטרלי", "neutral")}
MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview", "gemini-3.1-pro-preview"]


def esc(s) -> str:
    return html.escape(str(s))


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content).strip()
    return str(content or "")


def strip_speaker(s: str) -> str:
    return re.sub(r"^\s*(Bull|Bear|Aggressive|Conservative|Neutral) Analyst:\s*", "", s or "")


# ----------------------------------------------------------------------------- data helpers
def get_api_key():
    for name in ("GOOGLE_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        try:
            if name in st.secrets:
                return st.secrets[name]
        except Exception:
            pass
        if os.environ.get(name):
            return os.environ[name]
    return None


@st.cache_data(ttl=3600, show_spinner=False)
def resolve_ticker(query: str):
    query = query.strip()
    out = []
    try:
        for q in yf.Search(query, max_results=8).quotes:
            if q.get("quoteType") in ("EQUITY", "ETF") and q.get("symbol"):
                name = q.get("longname") or q.get("shortname") or ""
                out.append((q["symbol"], f'{q["symbol"]} · {name} · {q.get("exchDisp", "")}'))
    except Exception:
        pass
    if not out and query:
        out.append((query.upper(), query.upper()))
    return out


@st.cache_data(ttl=900, show_spinner=False)
def snapshot(symbol: str):
    t = yf.Ticker(symbol)
    hist = t.history(period="1y")["Close"]
    info = {}
    try:
        info = t.info or {}
    except Exception:
        pass
    return hist, info


def patch_upstream():
    """Work around two problems in TradingAgents v0.2.3's yfinance indicator code."""
    import tradingagents.dataflows.y_finance as yfm

    # y_finance.py uses `pd` without importing pandas, so the fast indicator path always fails.
    if not hasattr(yfm, "pd"):
        yfm.pd = pd


def warm_price_cache(symbol: str, date: str):
    """Download the price file once up front, so parallel indicator calls don't read a half-written cache."""
    from tradingagents.dataflows.config import get_config
    from tradingagents.dataflows.stockstats_utils import load_ohlcv

    cache = get_config()["data_cache_dir"]
    if os.path.isdir(cache):
        for f in os.listdir(cache):
            p = os.path.join(cache, f)
            if f.startswith(f"{symbol}-") and os.path.getsize(p) < 200:
                os.remove(p)
    load_ohlcv(symbol, date)


# ----------------------------------------------------------------------------- rendering
def pipeline_html(status: dict, notes: dict) -> str:
    cols = []
    for team, title in TEAMS:
        rows = []
        for node, (icon, he, t) in AGENTS.items():
            if t != team:
                continue
            s = status.get(node, "wait")
            label = {"wait": "ממתין", "work": "עובד…", "done": "סיים", "skip": "לא נבחר"}[s]
            sub = notes.get(node) or label
            rows.append(
                f'<div class="agent {s}"><span class="dot"></span>{icon} {esc(he)}<span class="sub">{esc(sub)}</span></div>'
            )
        cols.append(f'<div class="team"><h4>{esc(title)}</h4>{"".join(rows)}</div>')
    return f'<div class="pipeline">{"".join(cols)}</div>'


def decision_card(rating, symbol, name, date, price):
    he, color = RATINGS.get(rating, ("", "#57606a"))
    price_txt = f" · מחיר {price:,.2f}" if price else ""
    return f"""
<div class="decision-card" style="background:{color}14;border:2px solid {color}55">
  <div class="meta">ההחלטה הסופית של מנהל התיק</div>
  <div class="rating" style="color:{color}">{esc(rating)}</div>
  <div class="he" style="color:{color}">{esc(he)}</div>
  <div class="meta">{esc(symbol)} · {esc(name)} · {esc(date)}{esc(price_txt)}</div>
</div>"""


# ----------------------------------------------------------------------------- summary (one extra LLM call)
SUMMARY_PROMPT = """You are summarizing a multi-agent stock analysis for a Hebrew-speaking retail investor.
Ticker: {symbol}. Date: {date}. Final rating: {rating}.

Return ONLY valid JSON (no markdown fences) with this exact shape, all text values in Hebrew:
{{
  "headline": "one sentence: what was decided and the main reason",
  "conclusions": ["3-5 short bullet conclusions, most important first"],
  "catalysts": ["up to 4 positive drivers"],
  "risks": ["up to 4 key risks"],
  "plan": {{"action": "...", "entry": "price/zone or empty", "target": "price or empty", "stop_loss": "price or empty", "horizon": "time frame or empty", "position_size": "sizing advice or empty"}},
  "agents": {{
    "<agent name exactly as given below>": {{"stance": "bullish|bearish|neutral", "verdict": "one sentence in Hebrew: what this agent concluded"}}
  }},
  "debate": [{{"speaker": "<agent name>", "summary": "1-2 Hebrew sentences on this turn's main argument"}}]
}}
Include in "agents" exactly these agents: {agent_names}. In "debate", one item per debate turn, in order.

=== AGENT OUTPUTS ===
{body}
"""


def build_summary(llm, symbol, date, rating, reports, research_turns, risk_turns, manager, trader, final):
    parts = []
    for node, txt in reports.items():
        parts.append(f"## {node}\n{txt[:6000]}")
    for i, (node, txt) in enumerate(research_turns + risk_turns, 1):
        parts.append(f"## DEBATE TURN {i} - {node}\n{strip_speaker(txt)[:3500]}")
    parts.append(f"## Research Manager\n{manager[:5000]}")
    parts.append(f"## Trader\n{trader[:5000]}")
    parts.append(f"## Portfolio Manager\n{final[:6000]}")
    names = list(reports) + sorted({n for n, _ in research_turns + risk_turns}) + ["Research Manager", "Trader", "Portfolio Manager"]
    prompt = SUMMARY_PROMPT.format(symbol=symbol, date=date, rating=rating, agent_names=", ".join(names), body="\n\n".join(parts))
    raw = text_of(llm.invoke(prompt).content)
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", raw, re.S)
    return json.loads(m.group(0) if m else raw)


# ----------------------------------------------------------------------------- the run
def run_analysis(symbol, date, language, model, rounds, analysts):
    from tradingagents.default_config import DEFAULT_CONFIG
    from tradingagents.graph.trading_graph import TradingAgentsGraph

    patch_upstream()
    config = DEFAULT_CONFIG.copy()
    config.update(
        llm_provider="google", deep_think_llm=model, quick_think_llm=model, backend_url=None,
        output_language=language, max_debate_rounds=rounds, max_risk_discuss_rounds=rounds,
        results_dir=os.path.join(os.getcwd(), "results"),
    )
    ta = TradingAgentsGraph(selected_analysts=analysts, config=config)

    status = {n: "wait" for n in AGENTS}
    notes = {}
    for key, (node, *_rest) in ANALYSTS.items():
        if key not in analysts:
            status[node] = "skip"
    order = [ANALYSTS[a][0] for a in ANALYSTS if a in analysts]
    status[order[0]] = "work"

    st.markdown("#### 🗺️ מפת הסוכנים")
    pipe = st.empty()
    pipe.markdown(pipeline_html(status, notes), unsafe_allow_html=True)
    progress = st.progress(0.0, text="מתחיל…")
    st.markdown("#### 📡 מה קורה עכשיו")
    feed = st.container(height=420)

    t0 = time.time()
    log = []
    reports, research_turns, risk_turns = {}, [], []
    tool_counts = {}

    def emit(icon, who, text, body=None):
        elapsed = time.time() - t0
        stamp = f"{int(elapsed // 60)}:{int(elapsed % 60):02d}"
        log.append((stamp, icon, who, text, body))
        with feed:
            st.markdown(
                f'<div class="feed-item"><span class="t">{stamp}</span><span>{icon} <b>{esc(who)}</b> · {esc(text)}</span></div>',
                unsafe_allow_html=True,
            )
            if body:
                with st.expander("הצג את מה שנכתב"):
                    st.markdown(body)

    def set_working(node):
        for n, s in status.items():
            if s == "work":
                status[n] = "done" if n in reports or notes.get(n, "").startswith("סבב") else "wait"
        if node:
            status[node] = "work"

    total_steps = len(order) + 2 * rounds + 1 + 3 * rounds + 1 + 1
    steps = 0

    def bump(label):
        nonlocal steps
        steps += 1
        progress.progress(min(steps / total_steps, 1.0), text=label)

    emit("🚀", "מערכת", f"התחלת ניתוח של {symbol} לתאריך {date} עם {model}")
    warm_price_cache(symbol, date)
    emit("💾", "מערכת", "נתוני מחיר של 5 שנים נטענו מ-Yahoo Finance")

    init_state = ta.propagator.create_initial_state(symbol, date)
    args = ta.propagator.get_graph_args()
    args["stream_mode"] = ["updates", "values"]
    final_state = None

    for mode, chunk in ta.graph.stream(init_state, **args):
        if mode == "values":
            final_state = chunk
            continue
        for node, upd in chunk.items():
            upd = upd or {}
            if node.startswith("tools_") or node.startswith("Msg Clear"):
                continue
            icon, he, _team = AGENTS.get(node, ("•", node, ""))

            if node in [v[0] for v in ANALYSTS.values()]:
                report_key = next(v[3] for v in ANALYSTS.values() if v[0] == node)
                msgs = upd.get("messages") or []
                calls = getattr(msgs[-1], "tool_calls", None) if msgs else None
                if calls:
                    for c in calls:
                        tool_counts[node] = tool_counts.get(node, 0) + 1
                        arg = ", ".join(f"{v}" for k, v in (c.get("args") or {}).items() if k not in ("curr_date", "look_back_days"))
                        emit(icon, he, f"מושך {TOOL_HE.get(c['name'], c['name'])}" + (f" ({arg})" if arg else ""))
                    notes[node] = f"{tool_counts[node]} שאילתות"
                    set_working(node)
                elif upd.get(report_key):
                    reports[node] = upd[report_key]
                    notes[node] = "סיים"
                    status[node] = "done"
                    emit(icon, he, "הגיש דוח", upd[report_key])
                    bump(f"{he} סיים")
                    nxt = order[order.index(node) + 1] if order.index(node) + 1 < len(order) else "Bull Researcher"
                    set_working(nxt)

            elif node in ("Bull Researcher", "Bear Researcher"):
                arg = upd["investment_debate_state"]["current_response"]
                research_turns.append((node, arg))
                n = sum(1 for x in research_turns if x[0] == node)
                notes[node] = f"סבב {n}"
                status[node] = "done"
                emit(icon, he, f"טיעון בסבב {n}", strip_speaker(arg))
                bump(f"{he}, סבב {n}")
                set_working("Bear Researcher" if node == "Bull Researcher" else
                            ("Bull Researcher" if n < rounds else "Research Manager"))

            elif node == "Research Manager":
                status[node], notes[node] = "done", "הכריע"
                reports[node] = upd.get("investment_plan", "")
                emit(icon, he, "הכריע בדיון וקבע תוכנית השקעה", reports[node])
                bump("מנהל המחקר הכריע")
                set_working("Trader")

            elif node == "Trader":
                status[node], notes[node] = "done", "הציע עסקה"
                reports[node] = upd.get("trader_investment_plan", "")
                emit(icon, he, "הציע תוכנית מסחר", reports[node])
                bump("הטריידר הציע עסקה")
                set_working("Aggressive Analyst")

            elif node in ("Aggressive Analyst", "Conservative Analyst", "Neutral Analyst"):
                rs = upd["risk_debate_state"]
                field = {"Aggressive Analyst": "current_aggressive_response",
                         "Conservative Analyst": "current_conservative_response",
                         "Neutral Analyst": "current_neutral_response"}[node]
                risk_turns.append((node, rs.get(field, "")))
                n = sum(1 for x in risk_turns if x[0] == node)
                notes[node] = f"סבב {n}"
                status[node] = "done"
                emit(icon, he, f"עמדה בסבב {n}", strip_speaker(rs.get(field, "")))
                bump(f"{he}, סבב {n}")
                nxt = {"Aggressive Analyst": "Conservative Analyst", "Conservative Analyst": "Neutral Analyst",
                       "Neutral Analyst": "Aggressive Analyst" if n < rounds else "Portfolio Manager"}[node]
                set_working(nxt)

            elif node == "Portfolio Manager":
                status[node], notes[node] = "done", "החליט"
                reports[node] = upd.get("final_trade_decision", "")
                emit(icon, he, "קיבל החלטה סופית", reports[node])
                bump("מנהל התיק החליט")
                set_working(None)

            pipe.markdown(pipeline_html(status, notes), unsafe_allow_html=True)

    progress.progress(1.0, text="מסכם תוצאות…")
    rating = text_of(ta.process_signal(final_state["final_trade_decision"])).strip().upper()
    rating = next((r for r in RATINGS if r in rating), rating)
    emit("🏁", "מערכת", f"דירוג סופי: {rating}")

    summary = None
    try:
        summary = build_summary(
            ta.quick_thinking_llm, symbol, date, rating,
            {n: reports[n] for n in order if n in reports},
            research_turns, risk_turns,
            reports.get("Research Manager", ""), reports.get("Trader", ""), reports.get("Portfolio Manager", ""),
        )
        emit("🧾", "מערכת", "סיכום המסקנות מוכן")
    except Exception as e:
        emit("⚠️", "מערכת", f"לא הצלחתי לבנות סיכום מובנה ({e}); הדוחות המלאים זמינים למטה")
    progress.empty()

    return {
        "symbol": symbol, "date": date, "model": model, "rating": rating,
        "seconds": int(time.time() - t0), "status": status, "notes": notes,
        "reports": reports, "order": order, "research_turns": research_turns, "risk_turns": risk_turns,
        "log": log, "summary": summary,
    }


# ----------------------------------------------------------------------------- results view
def show_results(r, name, price):
    s = r.get("summary") or {}
    st.markdown(decision_card(r["rating"], r["symbol"], name, r["date"], price), unsafe_allow_html=True)
    if s.get("headline"):
        st.markdown(f"### {s['headline']}")
    st.caption(f"הניתוח לקח {r['seconds'] // 60} דקות ו-{r['seconds'] % 60} שניות · מודל {r['model']}")

    # Stance meter across agents
    agents_s = s.get("agents") or {}
    if agents_s:
        counts = {"bullish": 0, "neutral": 0, "bearish": 0}
        for v in agents_s.values():
            counts[v.get("stance", "neutral") if v.get("stance") in counts else "neutral"] += 1
        tot = sum(counts.values()) or 1
        st.markdown(
            f"""<div style="font-size:.85rem">איך הצביעו הסוכנים: 🟢 {counts['bullish']} שוריים · 🟡 {counts['neutral']} ניטרליים · 🔴 {counts['bearish']} דוביים</div>
<div class="meter"><div style="width:{counts['bullish']/tot*100}%;background:#1a7f37"></div>
<div style="width:{counts['neutral']/tot*100}%;background:#d4a72c"></div>
<div style="width:{counts['bearish']/tot*100}%;background:#cf222e"></div></div>""",
            unsafe_allow_html=True,
        )

    tabs = st.tabs(["🧾 מסקנות", "🤖 מה כל סוכן החליט", "🐂🐻 דיון שוורים מול דובים", "🛡️ דיון סיכונים",
                    "📑 דוחות מלאים", "📡 יומן ריצה"])

    with tabs[0]:
        c1, c2 = st.columns([3, 2])
        with c1:
            st.markdown("**המסקנות העיקריות**")
            for c in s.get("conclusions", []):
                st.markdown(f"- {c}")
            a, b = st.columns(2)
            with a:
                st.markdown("**🚀 מה יכול להרים את המניה**")
                for c in s.get("catalysts", []):
                    st.markdown(f"- {c}")
            with b:
                st.markdown("**⚠️ סיכונים**")
                for c in s.get("risks", []):
                    st.markdown(f"- {c}")
        with c2:
            plan = s.get("plan") or {}
            st.markdown("**תוכנית הפעולה**")
            for key, label in [("action", "פעולה"), ("entry", "כניסה"), ("target", "יעד"),
                               ("stop_loss", "סטופ לוס"), ("horizon", "טווח זמן"), ("position_size", "גודל פוזיציה")]:
                if plan.get(key):
                    st.markdown(f'<div class="kv" style="margin-bottom:.4rem"><div class="k">{label}</div><div class="v">{esc(plan[key])}</div></div>',
                                unsafe_allow_html=True)
        if not s:
            st.markdown(r["reports"].get("Portfolio Manager", ""))

    with tabs[1]:
        nodes = [n for n in AGENTS if n in agents_s or n in r["reports"]]
        for i in range(0, len(nodes), 3):
            cols = st.columns(3)
            for col, node in zip(cols, nodes[i:i + 3]):
                icon, he, _ = AGENTS[node]
                v = agents_s.get(node, {})
                st_he, cls = STANCE_HE.get(v.get("stance", ""), ("", "neutral"))
                col.markdown(
                    f'<div class="verdict"><div class="who">{icon} {esc(he)}</div>'
                    + (f'<span class="stance {cls}">{st_he}</span>' if st_he else "")
                    + f'<div class="line">{esc(v.get("verdict", ""))}</div></div>',
                    unsafe_allow_html=True,
                )
            st.write("")

    debate_sum = s.get("debate") or []

    def show_turns(turns, offset):
        for i, (node, txt) in enumerate(turns):
            icon, he, _ = AGENTS[node]
            with st.chat_message(he, avatar=icon):
                st.markdown(f"**{he}**")
                d = debate_sum[offset + i] if offset + i < len(debate_sum) else None
                if d and (d.get("summary") or d.get("verdict")):
                    st.markdown(d.get("summary") or d.get("verdict"))
                with st.expander("הטיעון המלא (באנגלית)"):
                    st.markdown(strip_speaker(txt))

    with tabs[2]:
        st.caption("החוקר השורי והחוקר הדובי מתווכחים על בסיס דוחות האנליסטים, ומנהל המחקר מכריע.")
        show_turns(r["research_turns"], 0)
        if r["reports"].get("Research Manager"):
            with st.chat_message("מנהל המחקר", avatar="🧑‍⚖️"):
                st.markdown("**מנהל המחקר · הכרעה**")
                v = agents_s.get("Research Manager", {})
                if v.get("verdict"):
                    st.markdown(v["verdict"])
                with st.expander("ההכרעה המלאה"):
                    st.markdown(r["reports"]["Research Manager"])

    with tabs[3]:
        st.caption("שלושה אנליסטי סיכון בוחנים את הצעת הטריידר מזוויות שונות, ומנהל התיק מחליט.")
        if r["reports"].get("Trader"):
            with st.chat_message("טריידר", avatar="🧑‍💼"):
                st.markdown("**הצעת הטריידר**")
                v = agents_s.get("Trader", {})
                if v.get("verdict"):
                    st.markdown(v["verdict"])
                with st.expander("התוכנית המלאה"):
                    st.markdown(r["reports"]["Trader"])
        show_turns(r["risk_turns"], len(r["research_turns"]))

    with tabs[4]:
        for node in r["order"] + ["Research Manager", "Trader", "Portfolio Manager"]:
            if r["reports"].get(node):
                icon, he, _ = AGENTS[node]
                with st.expander(f"{icon} {he}"):
                    st.markdown(r["reports"][node])

    with tabs[5]:
        for stamp, icon, who, text, _body in r["log"]:
            st.markdown(f'<div class="feed-item"><span class="t">{stamp}</span><span>{icon} <b>{esc(who)}</b> · {esc(text)}</span></div>',
                        unsafe_allow_html=True)

    md = [f"# {r['symbol']} · {r['date']}", f"**החלטה: {r['rating']}**", ""]
    if s.get("headline"):
        md += [s["headline"], ""]
    for c in s.get("conclusions", []):
        md.append(f"- {c}")
    for node in r["order"] + ["Research Manager", "Trader", "Portfolio Manager"]:
        if r["reports"].get(node):
            md += ["", f"## {AGENTS[node][1]}", "", r["reports"][node]]
    st.download_button("⬇️ הורד את הדוח המלא", "\n".join(md), file_name=f"{r['symbol']}_{r['date']}.md")


# ----------------------------------------------------------------------------- page
st.title("📈 TradingAgents")
st.caption("צוות של סוכני AI מנתח מניה כמו בית השקעות: אנליסטים, חוקרים שמתווכחים, טריידר, צוות סיכונים ומנהל תיק. "
           "כלי מחקר בלבד, לא ייעוץ השקעות.")

api_key = get_api_key()
if not api_key:
    st.error("חסר מפתח Gemini. הוסף GOOGLE_API_KEY בהגדרות ה-Secrets של האפליקציה.")
    st.stop()
os.environ["GOOGLE_API_KEY"] = api_key

with st.expander("⚙️ הגדרות ניתוח", expanded=False):
    c1, c2 = st.columns(2)
    model = c1.selectbox("מודל", MODELS, help="Flash מהיר וזול. Pro מעמיק יותר, איטי יותר, ולא תמיד כלול במסלול החינמי.")
    language = c2.selectbox("שפת הדוחות", ["Hebrew", "English"])
    c3, c4 = st.columns(2)
    rounds = c3.radio("סבבי דיון", [1, 2, 3], horizontal=True, help="יותר סבבים: דיון מעמיק יותר, אבל ארוך ויקר יותר.")
    date = c4.date_input("תאריך הניתוח", dt.date.today(), max_value=dt.date.today())
    labels = {k: f"{v[1]} {v[2]}" for k, v in ANALYSTS.items()}
    analysts = st.multiselect("אנליסטים", list(ANALYSTS), default=list(ANALYSTS), format_func=labels.get)

if st.session_state.get("history"):
    with st.expander(f"🕘 ניתוחים קודמים ({len(st.session_state.history)})"):
        for i, h in enumerate(reversed(st.session_state.history)):
            if st.button(f"{h['symbol']} · {h['date']} · {h['rating']}", key=f"h{i}", use_container_width=True):
                st.session_state.current = h

query = st.text_input("🔎 טיקר או שם חברה", placeholder="למשל NVDA, Apple, Teva")
symbol, name, price = None, "", None
if query:
    cands = resolve_ticker(query)
    labels_ = [c[1] for c in cands]
    choice = st.selectbox("בחר מניה", labels_) if len(labels_) > 1 else labels_[0]
    symbol = dict((c[1], c[0]) for c in cands)[choice]
    try:
        hist, info = snapshot(symbol)
        name = info.get("longName") or info.get("shortName") or ""
        if len(hist):
            price = float(hist.iloc[-1])
            c = st.columns(4)
            c[0].metric(name or symbol, f"{price:,.2f}", f"{(hist.iloc[-1] / hist.iloc[-2] - 1) * 100:+.2f}% היום")
            c[1].metric("שינוי בשנה", f"{(hist.iloc[-1] / hist.iloc[0] - 1) * 100:+.1f}%")
            if info.get("marketCap"):
                c[2].metric("שווי שוק", f"${info['marketCap'] / 1e9:,.0f}B")
            if info.get("trailingPE"):
                c[3].metric("מכפיל רווח", f"{info['trailingPE']:.1f}")
            st.line_chart(hist, height=200)
    except Exception:
        st.info("לא הצלחתי למשוך גרף מחיר, אבל אפשר עדיין להריץ ניתוח.")

if st.button("🚀 הרץ ניתוח", type="primary", disabled=not symbol or not analysts):
    st.info("ניתוח מלא לוקח בדרך כלל 3 עד 10 דקות. השאר את העמוד פתוח ותראה כל סוכן בזמן שהוא עובד.")
    try:
        result = run_analysis(symbol, str(date), language, model, rounds, analysts)
        result["name"], result["price"] = name, price
        st.session_state.setdefault("history", []).append(result)
        st.session_state.current = result
    except Exception as e:
        if "RESOURCE_EXHAUSTED" in str(e) or "429" in str(e):
            st.error("נגמרה המכסה היומית החינמית של Gemini למודל הזה. בחר מודל אחר בתפריט הצד, "
                     "או הפעל חיוב ב-Google AI Studio (ניתוח עולה סנטים בודדים).")
        else:
            st.error(f"הניתוח נכשל: {e}")

cur = st.session_state.get("current")
if cur:
    st.divider()
    st.markdown("## 🏁 התוצאה")
    show_results(cur, cur.get("name", ""), cur.get("price"))
