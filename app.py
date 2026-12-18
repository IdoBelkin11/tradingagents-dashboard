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
import tempfile
import yfinance as yf

WORK_DIR = os.path.join(tempfile.gettempdir(), "tradingagents")
os.makedirs(WORK_DIR, exist_ok=True)

st.set_page_config(page_title="TradingAgents · ניתוח מניות", page_icon="📈", layout="wide")

# ----------------------------------------------------------------------------- styles
# One spacing scale (4/8/12/16/24/32 px), one radius (14px cards, 999px pills), dark palette.
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;600;700;800&display=swap');
:root {
  --bg: #0B0F17; --card: #121826; --card2: #182032; --line: rgba(148,163,184,.16);
  --text: #E6EBF2; --muted: #8B97AB; --accent: #4C8DFF;
  --bull: #34C77B; --bear: #F0525A; --neutral: #E3A93B;
  --r: 14px; --s1: 4px; --s2: 8px; --s3: 12px; --s4: 16px; --s5: 24px; --s6: 32px;
}
html, body, .stApp, .stMarkdown, .stMarkdown *, button p, input, textarea, [data-baseweb="tab"] p, label p, summary p { font-family: 'Heebo', system-ui, sans-serif !important; }
[data-testid="stMainBlockContainer"], .block-container { direction: rtl; }
.block-container { padding: var(--s5) var(--s4) 64px !important; max-width: 1120px; }
.stMarkdown, .stTextInput, .stSelectbox, .stExpander, .stAlert, .stRadio, .stMultiSelect, .stDateInput, .stTabs { direction: rtl; text-align: right; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], header [data-testid="stToolbar"] { display: none; }
[data-testid="stHeader"] { background: transparent; height: 0; }
[data-testid="stVerticalBlock"] { gap: var(--s3); }
code, pre, .ltr { direction: ltr; text-align: left; }
h1, h2, h3, h4 { letter-spacing: -.01em; }
.stMarkdown p, .stMarkdown li { line-height: 1.65; }

/* inputs and buttons */
.stTextInput input { height: 52px; font-size: 1.05rem; border-radius: 12px !important; }
.stButton > button, .stDownloadButton > button { border-radius: 12px; min-height: 48px; font-weight: 600; padding: 0 var(--s5); }
.stButton > button[kind="primary"] { width: 100%; font-size: 1.05rem; background: linear-gradient(135deg,#4C8DFF,#6A5CFF); border: 0; }
.stButton > button[kind="primary"]:disabled { background: var(--card2); color: var(--muted); }
[data-testid="stExpander"] details { border-radius: var(--r); border-color: var(--line); background: var(--card); }
.stTabs [data-baseweb="tab-list"] { gap: var(--s1); overflow-x: auto; scrollbar-width: none; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { padding: var(--s2) var(--s3); white-space: nowrap; font-weight: 500; }
.stTabs [data-baseweb="tab-panel"] { padding-top: var(--s4); }

/* hero */
.hero { padding: var(--s2) 0 var(--s4); }
.hero .brand { display: flex; align-items: center; gap: var(--s3); }
.hero .logo { width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; font-size: 22px;
              background: linear-gradient(135deg,#4C8DFF,#6A5CFF); }
.hero h1 { font-size: 1.75rem; font-weight: 800; margin: 0; padding: 0; }
.hero p { color: var(--muted); margin: var(--s2) 0 0; font-size: .95rem; line-height: 1.6; }

.section-title { font-size: 1.05rem; font-weight: 700; margin: var(--s5) 0 var(--s2); display: flex; align-items: center; gap: var(--s2); }
.section-title .hint { font-weight: 400; color: var(--muted); font-size: .85rem; }

/* generic card */
.card { background: var(--card); border: 1px solid var(--line); border-radius: var(--r); padding: var(--s4); }

/* stock header */
.stock { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: var(--s4); }
.stock .name { font-size: .9rem; color: var(--muted); }
.stock .sym { font-size: 1.5rem; font-weight: 800; }
.stock .px { font-size: 2rem; font-weight: 800; direction: ltr; }
.pill { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: .8rem; font-weight: 700; }
.up { background: rgba(52,199,123,.14); color: var(--bull); }
.down { background: rgba(240,82,90,.14); color: var(--bear); }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: var(--s2); margin-top: var(--s4); }
.stat { background: var(--card2); border-radius: 10px; padding: var(--s2) var(--s3); }
.stat .k { font-size: .75rem; color: var(--muted); }
.stat .v { font-size: 1.05rem; font-weight: 700; direction: ltr; text-align: right; }

/* pipeline */
.pipeline { display: grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap: var(--s2); align-items: start; }
.team { background: var(--card); border: 1px solid var(--line); border-radius: var(--r); padding: var(--s3); }
.team h4 { margin: 0 0 var(--s2); font-size: .78rem; color: var(--muted); font-weight: 600; padding: 0; }
.agent { display: flex; align-items: center; gap: var(--s2); padding: 6px var(--s2); margin-bottom: var(--s1);
         border-radius: 10px; font-size: .86rem; border: 1px solid transparent; }
.agent:last-child { margin-bottom: 0; }
.agent .dot { width: 8px; height: 8px; border-radius: 50%; flex: none; }
.agent .sub { margin-inline-start: auto; font-size: .7rem; color: var(--muted); white-space: nowrap; }
.agent.wait { opacity: .5; } .agent.wait .dot { background: #5B6578; }
.agent.work { background: rgba(76,141,255,.12); border-color: rgba(76,141,255,.5); font-weight: 600; }
.agent.work .dot { background: var(--accent); box-shadow: 0 0 0 4px rgba(76,141,255,.2); animation: pulse 1.1s infinite; }
.agent.work .sub { color: var(--accent); }
.agent.done .dot { background: var(--bull); }
.agent.skip { opacity: .25; text-decoration: line-through; } .agent.skip .dot { border: 1px solid #5B6578; }
@keyframes pulse { 0%,100% { opacity: 1 } 50% { opacity: .3 } }

/* live feed */
.feed-item { display: flex; gap: var(--s3); padding: var(--s2) 0; border-bottom: 1px solid var(--line); font-size: .88rem; line-height: 1.5; }
.feed-item .t { color: var(--muted); font-size: .75rem; min-width: 2.8rem; direction: ltr; padding-top: 2px; font-variant-numeric: tabular-nums; }

/* decision */
.decision { border-radius: 18px; padding: var(--s5); display: grid; grid-template-columns: auto 1fr; gap: var(--s5); align-items: center; }
.decision .badge { border-radius: 16px; padding: var(--s4) var(--s5); text-align: center; min-width: 150px; }
.decision .rating { font-size: 2.2rem; font-weight: 800; line-height: 1; direction: ltr; }
.decision .he { font-size: 1rem; font-weight: 700; margin-top: var(--s1); }
.decision .label { font-size: .78rem; color: var(--muted); }
.decision .headline { font-size: 1.15rem; font-weight: 600; line-height: 1.55; margin: var(--s1) 0 var(--s3); }
.decision .meta { font-size: .8rem; color: var(--muted); }
.meter { display: flex; height: 8px; border-radius: 999px; overflow: hidden; margin: var(--s2) 0 var(--s1); background: var(--card2); }
.legend { font-size: .8rem; color: var(--muted); display: flex; flex-wrap: wrap; gap: var(--s3); }
.legend b { color: var(--text); }

/* lists & plan */
.grid2 { display: grid; grid-template-columns: 1.4fr 1fr; gap: var(--s3); }
.grid2b { display: grid; grid-template-columns: 1fr 1fr; gap: var(--s3); }
.card h5 { margin: 0 0 var(--s3); font-size: .95rem; font-weight: 700; padding: 0; }
.blist { list-style: none; margin: 0; padding: 0; }
.blist li { position: relative; padding: var(--s2) var(--s5) var(--s2) 0; border-bottom: 1px solid var(--line); font-size: .92rem; line-height: 1.6; }
.blist li:last-child { border-bottom: 0; }
.blist li::before { content: ""; position: absolute; right: 4px; top: 17px; width: 8px; height: 8px; border-radius: 50%; background: var(--c, var(--accent)); }
.plan { display: grid; grid-template-columns: 1fr 1fr; gap: var(--s2); }
.plan .stat .v { direction: rtl; font-size: .95rem; line-height: 1.45; }

/* agent verdicts */
.verdicts { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: var(--s3); }
.verdict { background: var(--card); border: 1px solid var(--line); border-radius: var(--r); padding: var(--s4);
           border-inline-start: 4px solid var(--c, var(--line)); }
.verdict .top { display: flex; align-items: center; justify-content: space-between; gap: var(--s2); margin-bottom: var(--s2); }
.verdict .who { font-weight: 700; font-size: .95rem; }
.verdict .tm { font-size: .72rem; color: var(--muted); display: block; margin-bottom: var(--s2); }
.verdict .line { font-size: .88rem; line-height: 1.6; color: #C9D2DF; }
.stance { font-size: .72rem; font-weight: 700; border-radius: 999px; padding: 2px 10px; white-space: nowrap; }
.bull { background: rgba(52,199,123,.14); color: var(--bull); }
.bear { background: rgba(240,82,90,.14); color: var(--bear); }
.neutral { background: rgba(227,169,59,.15); color: var(--neutral); }

[data-testid="stChatMessage"] { background: var(--card); border: 1px solid var(--line); border-radius: var(--r); padding: var(--s3) var(--s4); direction: rtl; }


/* agent reports */
.report.ltr, .report.ltr th, .report.ltr td { direction: ltr; text-align: left; }
.report.ltr ul, .report.ltr ol { padding-left: var(--s5); padding-right: 0; }
.report { direction: rtl; text-align: right; font-size: .93rem; line-height: 1.75; color: #D5DCE6; overflow-wrap: anywhere; }
.report p, .report li { margin: 0 0 var(--s2); unicode-bidi: isolate; }
.report h1, .report h2, .report h3, .report h4 { font-size: 1rem; font-weight: 700; color: var(--text); margin: var(--s4) 0 var(--s2); padding: 0; }
.report h1:first-child, .report h2:first-child, .report h3:first-child { margin-top: 0; }
.report ul, .report ol { padding-right: var(--s5); padding-left: 0; margin: 0 0 var(--s3); }
.report strong { color: var(--text); }
.report hr { border: 0; border-top: 1px solid var(--line); margin: var(--s4) 0; }
.report blockquote { border-right: 3px solid var(--accent); border-left: 0; margin: var(--s3) 0; padding: var(--s1) var(--s3); color: var(--muted); }
.report .tbl { overflow-x: auto; margin: var(--s3) 0; border: 1px solid var(--line); border-radius: 10px; }
.report table { border-collapse: collapse; width: 100%; font-size: .82rem; }
.report th, .report td { padding: 6px 10px; border-bottom: 1px solid var(--line); text-align: right; vertical-align: top; }
.report th { background: var(--card2); color: var(--text); font-weight: 700; white-space: nowrap; }
.report code { direction: ltr; unicode-bidi: isolate; background: var(--card2); padding: 0 4px; border-radius: 4px; }

/* running view */
.run .run-top { display: flex; justify-content: space-between; align-items: flex-start; }
.run .sym { font-size: 1.6rem; font-weight: 800; line-height: 1.1; }
.run .k, .k { font-size: .78rem; color: var(--muted); }
.run .timer { text-align: left; }
.run .timer .big { font-size: 1.6rem; font-weight: 800; direction: ltr; font-variant-numeric: tabular-nums; line-height: 1.1; }
.steps { display: grid; grid-template-columns: repeat(5, 1fr); margin: var(--s5) 0 var(--s4); position: relative; }
.steps::before { content: ""; position: absolute; top: 17px; right: 10%; left: 10%; height: 2px; background: var(--line); }
.step { text-align: center; position: relative; }
.step .c { width: 36px; height: 36px; border-radius: 50%; margin: 0 auto var(--s1); display: grid; place-items: center;
           background: var(--card2); border: 2px solid var(--line); font-size: 15px; position: relative; }
.step .l { font-size: .72rem; color: var(--muted); }
.step.done .c { background: rgba(52,199,123,.18); border-color: var(--bull); color: var(--bull); font-weight: 800; }
.step.active .c { border-color: var(--accent); box-shadow: 0 0 0 5px rgba(76,141,255,.18); animation: pulse 1.4s infinite; }
.step.active .l { color: var(--text); font-weight: 700; }
.now { display: flex; align-items: center; gap: var(--s2); background: var(--card2); border-radius: 12px; padding: var(--s3); font-size: .92rem; }
.now span:last-child { color: var(--muted); margin-inline-start: auto; font-size: .82rem; }
.pdot { width: 9px; height: 9px; border-radius: 50%; background: var(--accent); flex: none; animation: pulse 1.1s infinite; }
.bar { height: 6px; background: var(--card2); border-radius: 999px; overflow: hidden; margin-top: var(--s3); }
.bar div { height: 100%; background: linear-gradient(90deg,#4C8DFF,#6A5CFF); border-radius: 999px; transition: width .6s; }
.out-head { display: flex; justify-content: space-between; align-items: baseline; gap: var(--s2); flex-wrap: wrap; }
.out-head .who { font-weight: 700; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: var(--s2) 0; }
.chip { font-size: .7rem; padding: 2px 8px; border-radius: 999px; background: var(--card2); color: #AFC0D8; direction: ltr; }
.ex { font-size: .9rem; color: #C9D2DF; line-height: 1.65; margin: var(--s2) 0 var(--s3); }
.stRadio [role="radiogroup"] { gap: var(--s2); flex-wrap: nowrap; }
.stRadio [role="radiogroup"] label { flex: 1; background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px; margin: 0; }
.stRadio [role="radiogroup"] label:has(input:checked) { border-color: var(--accent); background: rgba(76,141,255,.10); }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: var(--r) !important; border-color: var(--line) !important; background: var(--card); }
.stock .sub2 { font-size: .8rem; color: var(--muted); }

@media (max-width: 900px) {
  .pipeline { grid-template-columns: repeat(2, minmax(0,1fr)); }
  .pipeline .team:last-child { grid-column: 1 / -1; }
}
@media (max-width: 640px) {
  .block-container { padding: var(--s4) var(--s3) 48px !important; }
  .hero h1 { font-size: 1.45rem; }
  .hero .logo { width: 38px; height: 38px; font-size: 19px; }
  .stock .px { font-size: 1.5rem; }
  .stats { grid-template-columns: repeat(2, 1fr); gap: 6px; margin-top: var(--s3); }
  .stat { padding: 6px var(--s2); }
  .stat .v { font-size: .92rem; }
  .card { padding: var(--s3); }
  .step .c { width: 30px; height: 30px; font-size: 13px; }
  .steps::before { top: 14px; }
  .decision { grid-template-columns: 1fr; padding: var(--s4); gap: var(--s3); }
  .decision .badge { min-width: 0; }
  .grid2, .grid2b { grid-template-columns: 1fr; }
  .pipeline { grid-template-columns: 1fr; }
  .verdicts { grid-template-columns: 1fr; }
}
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
IND_LABEL = {"close_50_sma": "SMA 50", "close_200_sma": "SMA 200", "close_10_ema": "EMA 10", "macd": "MACD",
             "macds": "MACD Signal", "macdh": "MACD Hist", "rsi": "RSI", "boll": "Bollinger", "boll_ub": "Bollinger ↑",
             "boll_lb": "Bollinger ↓", "atr": "ATR", "vwma": "VWMA", "mfi": "MFI"}
RATINGS = {
    "BUY": ("קנייה", "#1a7f37"),
    "OVERWEIGHT": ("משקל יתר", "#4c9a2a"),
    "HOLD": ("החזקה", "#9a6700"),
    "UNDERWEIGHT": ("משקל חסר", "#c2410c"),
    "SELL": ("מכירה", "#cf222e"),
}
STANCE_HE = {"bullish": ("שורי", "bull"), "bearish": ("דובי", "bear"), "neutral": ("ניטרלי", "neutral")}
FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-3-flash-preview", "gemini-3.5-flash"]
MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview", "gemini-3.1-pro-preview"]


# The model occasionally slips a look-alike Arabic letter (or a stray CJK/Cyrillic one) into Hebrew words.
_AR2HE = str.maketrans({
    "ا": "א", "أ": "א", "إ": "א", "آ": "א", "ب": "ב", "ت": "ת", "ث": "ת", "ج": "ג", "ح": "ח", "خ": "כ",
    "د": "ד", "ذ": "ז", "ر": "ר", "ز": "ז", "س": "ס", "ش": "ש", "ص": "צ", "ض": "צ", "ط": "ט", "ظ": "ט",
    "ع": "ע", "غ": "ג", "ف": "פ", "ق": "ק", "ك": "כ", "ل": "ל", "م": "מ", "ن": "נ", "ه": "ה", "ة": "ה",
    "و": "ו", "ي": "י", "ى": "י", "ء": "", "ئ": "י", "ؤ": "ו", "،": ",", "؛": ";", "؟": "?", "ـ": "",
})
_FOREIGN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF"
                      r"\u0400-\u04FF\u3040-\u30FF\u3400-\u9FFF\uAC00-\uD7AF]")


def clean_text(t):
    """Keep Hebrew output purely Hebrew: map Arabic look-alikes to Hebrew, drop other stray scripts."""
    if not isinstance(t, str) or not _FOREIGN.search(t):
        return t
    return _FOREIGN.sub("", t.translate(_AR2HE))


def clean_deep(x):
    if isinstance(x, str):
        return clean_text(x)
    if isinstance(x, list):
        return [clean_deep(i) for i in x]
    if isinstance(x, tuple):
        return tuple(clean_deep(i) for i in x)
    if isinstance(x, dict):
        return {k: clean_deep(v) for k, v in x.items()}
    return x


def show_html(h: str):
    """Render raw HTML. Lines are joined so Markdown can't mistake indented lines for code."""
    # st.html, not st.markdown: Markdown would turn "$430 … $435" into math and re-parse symbols.
    st.html(clean_text(" ".join(line.strip() for line in h.splitlines())))


def report_html(md: str) -> str:
    """Agent reports are Markdown with tables and lists; render them as clean right-to-left HTML."""
    import markdown as mdlib

    md = re.sub(r"^.*FINAL TRANSACTION PROPOSAL.*$", "", md or "", flags=re.M)  # internal marker for the agents
    body = mdlib.markdown(md, extensions=["tables", "sane_lists"])
    body = body.replace("<table>", '<div class="tbl"><table>').replace("</table>", "</table></div>")
    if is_english(md):  # an English-only text (older runs): show it left-to-right so punctuation sits right
        return f'<div class="report ltr" dir="ltr">{body}</div>'
    return f'<div class="report" dir="rtl">{body}</div>'


def show_report(md: str):
    show_html(report_html(md))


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

    # Gemini sometimes answers "503 high demand" or per-minute 429s. Retry with backoff, then
    # fall back to another Gemini model, so one busy moment doesn't kill a 5-minute analysis.
    from tradingagents.llm_clients.google_client import NormalizedChatGoogleGenerativeAI as G

    if getattr(G, "_dashboard_patched", False):
        return
    original = G.invoke

    def invoke(self, input, config=None, **kwargs):
        models = [self.model] + [m for m in FALLBACK_MODELS if m != self.model]
        last = None
        for i, model in enumerate(models):
            llm = self if i == 0 else self.model_copy(update={"model": model})
            for delay in (0, 3, 8, 20):
                if delay:
                    time.sleep(delay)
                try:
                    lang = getattr(_ctx, "language", "English")
                    if (lang != "English" and isinstance(input, str) and "Return ONLY valid JSON" not in input
                            and "Write your entire response in" not in input):
                        # TradingAgents keeps its debate agents in English; ask them for the chosen language too.
                        input = input + f"\n\nWrite your entire response in {lang}." + (
                            " Use only Hebrew letters (never Arabic letters) for Hebrew words." if lang == "Hebrew" else "")
                    elif (lang != "English" and isinstance(input, list) and input and isinstance(input[0], dict)
                            and input[0].get("role") == "system" and "Write your entire response in" not in str(input[0])):
                        input = [dict(input[0], content=input[0]["content"] + f" Write your entire response in {lang}, "
                                 "but keep the line 'FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL**' in English.")] + input[1:]
                    resp = original(llm, input, config, **kwargs)
                    if isinstance(resp.content, str):
                        resp.content = clean_text(resp.content)
                    return resp
                except Exception as e:  # noqa: BLE001
                    last, msg = e, str(e)
                    busy = any(x in msg for x in ("UNAVAILABLE", "503", "500", "INTERNAL", "overloaded", "high demand"))
                    per_minute = ("RESOURCE_EXHAUSTED" in msg or "429" in msg) and "PerDay" not in msg
                    out_of_quota = ("RESOURCE_EXHAUSTED" in msg or "429" in msg or "NOT_FOUND" in msg) and not per_minute
                    if busy or per_minute:
                        notify(f"המודל {model} עמוס, מנסה שוב…")
                        continue
                    if out_of_quota:
                        break
                    raise
            if i + 1 < len(models):
                notify(f"עובר למודל {models[i + 1]}")
        raise last

    G.invoke = invoke
    G._dashboard_patched = True


_ctx = __import__("threading").local()


def notify(text):
    """Send a note from deep inside an LLM call to the running job's feed, if there is one."""
    fn = getattr(_ctx, "emit", None)
    if fn:
        fn("🔁", "מערכת", text)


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
STANCE_COLOR = {"bullish": "var(--bull)", "bearish": "var(--bear)", "neutral": "var(--neutral)"}
TEAM_HE = dict(TEAMS)


def section(title, hint=""):
    st.markdown(f'<div class="section-title">{title}' + (f'<span class="hint">{esc(hint)}</span>' if hint else "") + "</div>",
                unsafe_allow_html=True)


def pipeline_html(status: dict, notes: dict) -> str:
    cols = []
    for team, title in TEAMS:
        rows = []
        for node, (icon, he, t) in AGENTS.items():
            if t != team:
                continue
            s = status.get(node, "wait")
            label = {"wait": "ממתין", "work": "עובד…", "done": "סיים", "skip": "לא נבחר"}[s]
            sub = notes.get(node) if s != "work" else (notes.get(node) or label)
            rows.append(f'<div class="agent {s}"><span class="dot"></span>{icon} {esc(he)}<span class="sub">{esc(sub or label)}</span></div>')
        cols.append(f'<div class="team"><h4>{esc(title)}</h4>{"".join(rows)}</div>')
    return f'<div class="pipeline">{"".join(cols)}</div>'


def feed_html(stamp, icon, who, text):
    return f'<div class="feed-item"><span class="t">{stamp}</span><span>{icon} <b>{esc(who)}</b> · {esc(text)}</span></div>'


def stock_card(symbol, name, hist, info):
    price = float(hist.iloc[-1])
    day = (hist.iloc[-1] / hist.iloc[-2] - 1) * 100 if len(hist) > 1 else 0
    year = (hist.iloc[-1] / hist.iloc[0] - 1) * 100
    cur = info.get("currency", "USD")
    stats = [("שינוי בשנה", f"{year:+.1f}%")]
    if info.get("marketCap"):
        stats.append(("שווי שוק", f"${info['marketCap'] / 1e9:,.0f}B"))
    if info.get("trailingPE"):
        stats.append(("מכפיל רווח", f"{info['trailingPE']:.1f}"))
    if info.get("fiftyTwoWeekLow") and info.get("fiftyTwoWeekHigh"):
        stats.append(("טווח 52 שבועות", f"{info['fiftyTwoWeekLow']:,.0f} – {info['fiftyTwoWeekHigh']:,.0f}"))
    cls = "up" if day >= 0 else "down"
    return f"""
<div class="card">
  <div class="stock">
    <div><div class="name">{esc(name)}</div><div class="sym">{esc(symbol)}</div><div class="sub2">{esc(info.get("sector", ""))}</div></div>
    <div style="text-align:left"><div class="px">{price:,.2f} <span style="font-size:.9rem;color:var(--muted)">{esc(cur)}</span></div>
      <span class="pill {cls}"><span style="direction:ltr;unicode-bidi:isolate">{day:+.2f}%</span> היום</span></div>
  </div>
  <div class="stats">{"".join(f'<div class="stat"><div class="k">{esc(k)}</div><div class="v">{esc(v)}</div></div>' for k, v in stats)}</div>
</div>"""


def price_chart(hist):
    import altair as alt

    df = hist.reset_index()
    df.columns = ["Date", "Close"]
    up = df["Close"].iloc[-1] >= df["Close"].iloc[0]
    color = "#34C77B" if up else "#F0525A"
    lo, hi = df["Close"].min(), df["Close"].max()
    pad = (hi - lo) * 0.08
    base = alt.Chart(df).encode(
        x=alt.X("Date:T", axis=alt.Axis(title=None, format="%b", grid=False, labelColor="#8B97AB", domain=False, tickCount=6)),
        y=alt.Y("Close:Q", scale=alt.Scale(domain=[lo - pad, hi + pad]),
                axis=alt.Axis(title=None, labelColor="#8B97AB", gridColor="rgba(148,163,184,.12)", domain=False, tickCount=4)),
        tooltip=[alt.Tooltip("Date:T", title="תאריך"), alt.Tooltip("Close:Q", title="סגירה", format=",.2f")],
    )
    area = base.mark_area(line={"color": color, "strokeWidth": 2},
                          color=alt.Gradient(gradient="linear", x1=1, x2=1, y1=1, y2=0,
                                             stops=[alt.GradientStop(color="rgba(0,0,0,0)", offset=0),
                                                    alt.GradientStop(color=color + "55", offset=1)]))
    return (area).properties(height=170).configure_view(strokeWidth=0).configure(background="transparent")


def decision_html(r, s, name, price):
    he, color = RATINGS.get(r["rating"], ("", "#8B97AB"))
    agents_s = s.get("agents") or {}
    counts = {"bullish": 0, "neutral": 0, "bearish": 0}
    for v in agents_s.values():
        counts[v.get("stance") if v.get("stance") in counts else "neutral"] += 1
    tot = sum(counts.values())
    meter = ""
    if tot:
        meter = f"""
<div class="meter"><div style="width:{counts['bullish']/tot*100}%;background:var(--bull)"></div>
<div style="width:{counts['neutral']/tot*100}%;background:var(--neutral)"></div>
<div style="width:{counts['bearish']/tot*100}%;background:var(--bear)"></div></div>
<div class="legend"><span>🟢 <b>{counts['bullish']}</b> שוריים</span><span>🟡 <b>{counts['neutral']}</b> ניטרליים</span><span>🔴 <b>{counts['bearish']}</b> דוביים</span></div>"""
    price_txt = f" · {price:,.2f}" if price else ""
    mins, secs = divmod(r["seconds"], 60)
    return f"""
<div class="decision card" style="border-color:{color}55;background:linear-gradient(135deg,{color}14,transparent 60%),var(--card)">
  <div class="badge" style="background:{color}1f">
    <div class="label">החלטה סופית</div>
    <div class="rating" style="color:{color}">{esc(r['rating'])}</div>
    <div class="he" style="color:{color}">{esc(he)}</div>
  </div>
  <div>
    <div class="meta">{esc(r['symbol'])} · {esc(name)}{esc(price_txt)} · {esc(r['date'])}</div>
    <div class="headline">{esc(s.get('headline', ''))}</div>
    {meter}
    <div class="meta" style="margin-top:8px">ניתוח של {mins} דק׳ {secs} שנ׳ · {esc(r['model'])}</div>
  </div>
</div>"""


def blist(items, color=None):
    style = f' style="--c:{color}"' if color else ""
    return f'<ul class="blist"{style}>' + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def conclusions_html(s):
    plan = s.get("plan") or {}
    fields = [("action", "פעולה"), ("entry", "כניסה"), ("target", "יעד"), ("stop_loss", "סטופ לוס"),
              ("horizon", "טווח זמן"), ("position_size", "גודל פוזיציה")]
    plan_html = "".join(f'<div class="stat"><div class="k">{lab}</div><div class="v">{esc(plan[k])}</div></div>'
                        for k, lab in fields if plan.get(k))
    return f"""
<div class="grid2">
  <div class="card"><h5>💡 המסקנות העיקריות</h5>{blist(s.get('conclusions', []))}</div>
  <div class="card"><h5>🎯 תוכנית הפעולה</h5><div class="plan">{plan_html}</div></div>
</div>
<div class="grid2b" style="margin-top:12px">
  <div class="card"><h5>🚀 מה יכול להרים את המניה</h5>{blist(s.get('catalysts', []), 'var(--bull)')}</div>
  <div class="card"><h5>⚠️ סיכונים</h5>{blist(s.get('risks', []), 'var(--bear)')}</div>
</div>"""


def verdicts_html(nodes, agents_s):
    cards = []
    for node in nodes:
        icon, he, team = AGENTS[node]
        v = agents_s.get(node, {})
        stance = v.get("stance", "")
        st_he, cls = STANCE_HE.get(stance, ("", "neutral"))
        color = STANCE_COLOR.get(stance, "var(--line)")
        cards.append(
            f'<div class="verdict" style="--c:{color}"><div class="top"><span class="who">{icon} {esc(he)}</span>'
            + (f'<span class="stance {cls}">{st_he}</span>' if st_he else "")
            + f'</div><span class="tm">{esc(TEAM_HE[team])}</span><div class="line">{esc(v.get("verdict", ""))}</div></div>'
        )
    return f'<div class="verdicts">{"".join(cards)}</div>'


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
    last_err = None
    for _ in range(2):  # the model occasionally returns slightly broken JSON; one retry is enough
        raw = text_of(llm.invoke(prompt).content)
        raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
        m = re.search(r"\{.*\}", raw, re.S)
        try:
            return json.loads(m.group(0) if m else raw, strict=False)
        except ValueError as e:
            last_err = e
    raise last_err


# ----------------------------------------------------------------------------- the run
def run_analysis(job, symbol, date, language, model, rounds, analysts):
    """Runs in a background thread. Touches no Streamlit API; reports progress through `job`."""
    from tradingagents.default_config import DEFAULT_CONFIG
    from tradingagents.graph.trading_graph import TradingAgentsGraph

    patch_upstream()
    config = DEFAULT_CONFIG.copy()
    config.update(
        llm_provider="google", deep_think_llm=model, quick_think_llm=model, backend_url=None,
        output_language=language, max_debate_rounds=rounds, max_risk_discuss_rounds=rounds,
        # The installed package folder is read-only on Streamlit Cloud, so keep caches in a temp folder.
        project_dir=WORK_DIR,
        data_cache_dir=os.path.join(WORK_DIR, "dataflows", "data_cache"),
        results_dir=os.path.join(WORK_DIR, "results"),
    )
    ta = TradingAgentsGraph(selected_analysts=analysts, config=config)

    status = {n: "wait" for n in AGENTS}
    notes = {}
    for key, (node, *_rest) in ANALYSTS.items():
        if key not in analysts:
            status[node] = "skip"
    order = [ANALYSTS[a][0] for a in ANALYSTS if a in analysts]
    status[order[0]] = "work"

    job["status"], job["notes"] = status, notes
    job["now"] = order[0]
    t0 = job["started"]
    log = job["log"]
    reports, research_turns, risk_turns = {}, [], []
    tool_counts = {}

    def emit(icon, who, text, body=None):
        elapsed = time.time() - t0
        stamp = f"{int(elapsed // 60)}:{int(elapsed % 60):02d}"
        log.append((stamp, icon, who, text, body))
        if body:
            job["outputs"].append({"t": stamp, "icon": icon, "who": who, "text": text, "body": body})

    _ctx.emit = emit
    _ctx.language = language

    def set_working(node):
        for n, s in status.items():
            if s == "work":
                status[n] = "done" if n in reports or notes.get(n, "").startswith("סבב") else "wait"
        if node:
            status[node] = "work"
        job["now"] = node

    total_steps = len(order) + 2 * rounds + 1 + 3 * rounds + 1 + 1
    steps = 0

    def bump(label):
        nonlocal steps
        steps += 1
        job["progress"], job["progress_text"] = min(steps / total_steps, 1.0), label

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
                        ind = (c.get("args") or {}).get("indicator")
                        job["fetches"].setdefault(node, []).append(IND_LABEL.get(ind, ind.upper()) if ind else TOOL_HE.get(c["name"], c["name"]))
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


    job["progress"], job["progress_text"] = 1.0, "מסכם תוצאות…"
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

    return {
        "symbol": symbol, "date": date, "model": model, "rating": rating,
        "seconds": int(time.time() - t0), "status": status, "notes": notes,
        "reports": reports, "order": order, "research_turns": research_turns, "risk_turns": risk_turns,
        "log": log, "summary": summary,
    }



# ----------------------------------------------------------------------------- background jobs
# An analysis runs in a server thread, not in the browser session, so leaving the page
# (switching apps, locking the phone) doesn't stop it. The job id lives in the URL (?job=...),
# so coming back to the same address reconnects to it. Finished results are saved to disk.
RESULTS_DIR = os.path.join(WORK_DIR, "saved")
os.makedirs(RESULTS_DIR, exist_ok=True)


@st.cache_resource
def job_store() -> dict:
    return {}


def start_job(params: dict, name, price) -> str:
    import threading
    import uuid

    job_id = uuid.uuid4().hex[:10]
    job = {"id": job_id, "params": params, "name": name, "price": price, "state": "running",
           "started": time.time(), "log": [], "status": {}, "notes": {}, "progress": 0.0,
           "progress_text": "מתחיל…", "result": None, "error": None, "outputs": [], "fetches": {}, "now": None}
    job_store()[job_id] = job

    def work():
        try:
            result = run_analysis(job, **params)
            result = clean_deep(result)
            result.update(name=name, price=price, id=job_id, finished=time.time())
            with open(os.path.join(RESULTS_DIR, f"{job_id}.json"), "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False)
            job["result"], job["state"] = result, "done"
        except Exception as e:
            job["error"], job["state"] = str(e), "error"

    threading.Thread(target=work, daemon=True, name=f"analysis-{job_id}").start()
    return job_id


def get_job(job_id):
    job = job_store().get(job_id)
    if job:
        return job
    path = os.path.join(RESULTS_DIR, f"{job_id}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            result = json.load(f)
        return {"id": job_id, "state": "done", "result": result}
    return None


def saved_results(limit=15):
    files = sorted((os.path.join(RESULTS_DIR, f) for f in os.listdir(RESULTS_DIR) if f.endswith(".json")),
                   key=os.path.getmtime, reverse=True)[:limit]
    out = []
    for p in files:
        try:
            with open(p, encoding="utf-8") as f:
                r = json.load(f)
            out.append(r)
        except Exception:
            pass
    return out


def quota_message(err: str) -> str:
    if "RESOURCE_EXHAUSTED" in err or "429" in err:
        return ("נגמרה המכסה החינמית של Gemini לכל המודלים להיום. אפשר לנסות שוב מחר, "
                "או להפעיל חיוב ב-Google AI Studio (ניתוח עולה סנטים בודדים).")
    if any(x in err for x in ("UNAVAILABLE", "503", "high demand", "overloaded")):
        return "השרתים של Gemini עמוסים כרגע גם אחרי כמה ניסיונות. נסה שוב בעוד כמה דקות."
    return f"הניתוח נכשל: {err[:300]}"


STEPS = [("analysts", "אנליסטים", "📊"), ("research", "מחקר", "⚖️"), ("trader", "מסחר", "🧑‍💼"),
         ("risk", "סיכונים", "🛡️"), ("pm", "החלטה", "🏛️")]


def excerpt(md: str, n=230) -> str:
    t = re.sub(r"^.*FINAL TRANSACTION PROPOSAL.*$", "", md or "", flags=re.M)
    t = re.sub(r"[#*_>`|]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:n].rsplit(" ", 1)[0] + "…" if len(t) > n else t


def run_card_html(job) -> str:
    p = job["params"]
    elapsed = int(time.time() - job["started"])
    prog = job.get("progress") or 0
    eta_total = elapsed / prog if prog > 0.15 else 60 * (2 if len(p["analysts"]) <= 2 else 5)
    left = max(int(eta_total - elapsed), 0)
    now = job.get("now")
    now_team = AGENTS[now][2] if now in AGENTS else None
    team_idx = next((i for i, t in enumerate(STEPS) if t[0] == now_team), len(STEPS) if prog >= 1 else 0)
    steps = []
    for i, (key, label, icon) in enumerate(STEPS):
        cls = "done" if i < team_idx else ("active" if i == team_idx else "")
        mark = "✓" if cls == "done" else icon
        steps.append(f'<div class="step {cls}"><div class="c">{mark}</div><div class="l">{label}</div></div>')
    if now in AGENTS:
        icon, he, _ = AGENTS[now]
        fetched = len(job["fetches"].get(now, []))
        doing = f"אוסף נתונים ({fetched})" if fetched and now in job["fetches"] and job["status"].get(now) == "work" and AGENTS[now][2] == "analysts" else "חושב וכותב…"
        now_html = f'<div class="now"><span class="pdot"></span><b>{icon} {esc(he)}</b><span>{doing}</span></div>'
    else:
        now_html = '<div class="now"><span class="pdot"></span><b>מסכם את המסקנות…</b></div>'
    return f"""
<div class="card run">
  <div class="run-top">
    <div><div class="k">מנתח את</div><div class="sym">{esc(p['symbol'])}</div></div>
    <div class="timer"><div class="big">{elapsed // 60}:{elapsed % 60:02d}</div><div class="k">נותרו כ-{max(left // 60, 1) if left else 0} דק׳</div></div>
  </div>
  <div class="steps">{"".join(steps)}</div>
  {now_html}
  <div class="bar"><div style="width:{max(prog, .03) * 100:.0f}%"></div></div>
  <div class="k" style="margin-top:8px">💡 אפשר לצאת מהדף ולחזור. הניתוח ממשיך לרוץ בשרת.</div>
</div>"""


@st.fragment(run_every=3)
def live_view(job_id):
    job = get_job(job_id)
    if not job:
        st.warning("הניתוח הזה כבר לא זמין (ייתכן שהשרת הופעל מחדש). אפשר להריץ אותו שוב.")
        return
    if job["state"] == "done":
        st.rerun()  # redraw the full page with the results
    if job["state"] == "error":
        st.error(quota_message(job["error"] or ""))
        return

    show_html(run_card_html(job))

    outs = job["outputs"]
    if outs or job["fetches"]:
        section("🗂️ מה הסוכנים אמרו", "כרטיסים חדשים נוספים למטה")
    for idx, o in enumerate(outs):
        with st.container(border=True):
            fetched = job["fetches"].get(next((n for n, v in AGENTS.items() if v[1] == o["who"]), ""), [])
            chips = "".join(f'<span class="chip">{esc(f)}</span>' for f in fetched[:12])
            show_html(f"""
<div class="out-head"><span class="who">{o['icon']} {esc(o['who'])}</span><span class="k">{esc(o['text'])} · {o['t']}</span></div>
{f'<div class="chips">{chips}</div>' if chips else ''}
<div class="ex">{esc(excerpt(o['body']))}</div>""")
            with st.expander("קרא הכל", key=f"out-{job_id}-{idx}"):
                show_report(o["body"])


# ----------------------------------------------------------------------------- results view
def is_english(md: str) -> bool:
    hebrew = len(re.findall(r"[\u0590-\u05FF]", md or ""))
    latin = len(re.findall(r"[A-Za-z]", md or ""))
    return latin > 4 * max(hebrew, 1)


TRANSLATE_PROMPT = ("Translate the following Markdown text into fluent, natural Hebrew, using only Hebrew letters (never Arabic letters). Keep the Markdown structure "
                    "(headings, lists, tables, bold), all numbers, prices, dates, tickers and technical indicator "
                    "names (RSI, MACD, SMA...). Output only the translation.\n\n---\n\n")


def translate_result(r: dict):
    """Translate the English parts of a saved analysis to Hebrew, in parallel, and save it back."""
    from concurrent.futures import ThreadPoolExecutor

    from tradingagents.llm_clients.google_client import NormalizedChatGoogleGenerativeAI as G

    patch_upstream()
    llm = G(model=FALLBACK_MODELS[0])
    jobs = [("reports", k) for k, v in r["reports"].items() if is_english(v)]
    jobs += [("research_turns", i) for i, t in enumerate(r["research_turns"]) if is_english(t[1])]
    jobs += [("risk_turns", i) for i, t in enumerate(r["risk_turns"]) if is_english(t[1])]

    def text_for(kind, key):
        return r[kind][key] if kind == "reports" else strip_speaker(r[kind][key][1])

    def work(item):
        kind, key = item
        return item, text_of(llm.invoke(TRANSLATE_PROMPT + text_for(kind, key)).content)

    bar = st.progress(0.0, text="מתרגם…")
    with ThreadPoolExecutor(max_workers=4) as pool:
        for n, ((kind, key), he) in enumerate(pool.map(work, jobs), 1):
            if kind == "reports":
                r["reports"][key] = he
            else:
                r[kind][key] = [r[kind][key][0], he]
            bar.progress(n / len(jobs), text=f"מתרגם… {n}/{len(jobs)}")
    if r.get("id"):
        with open(os.path.join(RESULTS_DIR, f"{r['id']}.json"), "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False)
    bar.empty()


def show_results(r, name, price):
    s = r.get("summary") or {}
    agents_s = s.get("agents") or {}
    show_html(decision_html(r, s, name, price))

    english = [v for v in r["reports"].values()] + [t[1] for t in r["research_turns"] + r["risk_turns"]]
    if any(is_english(t) for t in english):
        st.info("חלק מהדוחות בניתוח הזה נכתבו באנגלית (לפני שהאתר עבר לעברית).")
        if st.button("🌐  תרגם לעברית", width="stretch", key=f"tr-{r.get('id')}"):
            try:
                translate_result(r)
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(quota_message(str(e)))

    tabs = st.tabs(["🧾 מסקנות", "🤖 הסוכנים", "🐂 שור מול דוב 🐻", "🛡️ סיכונים", "📑 דוחות", "📡 יומן"])

    with tabs[0]:
        if s:
            show_html(conclusions_html(s))
        else:
            show_report(r["reports"].get("Portfolio Manager", ""))

    with tabs[1]:
        nodes = [n for n in AGENTS if n in agents_s or n in r["reports"]]
        show_html(verdicts_html(nodes, agents_s))

    debate_sum = s.get("debate") or []

    def show_turns(turns, offset):
        for i, (node, txt) in enumerate(turns):
            icon, he, _ = AGENTS[node]
            with st.chat_message(he, avatar=icon):
                st.markdown(f"**{he}**")
                d = debate_sum[offset + i] if offset + i < len(debate_sum) else None
                if d and (d.get("summary") or d.get("verdict")):
                    show_html(f'<div class="report">{esc(d.get("summary") or d.get("verdict"))}</div>')
                with st.expander("הטיעון המלא"):
                    show_report(strip_speaker(txt))

    def show_judge(node, title, expander_title):
        if r["reports"].get(node):
            icon, he, _ = AGENTS[node]
            with st.chat_message(he, avatar=icon):
                st.markdown(f"**{title}**")
                v = agents_s.get(node, {})
                if v.get("verdict"):
                    show_html(f'<div class="report">{esc(v["verdict"])}</div>')
                with st.expander(expander_title):
                    show_report(r["reports"][node])

    with tabs[2]:
        st.caption("החוקר השורי והחוקר הדובי מתווכחים על בסיס דוחות האנליסטים, ומנהל המחקר מכריע.")
        show_turns(r["research_turns"], 0)
        show_judge("Research Manager", "מנהל המחקר · הכרעה", "ההכרעה המלאה")

    with tabs[3]:
        st.caption("שלושה אנליסטי סיכון בוחנים את הצעת הטריידר מזוויות שונות, ומנהל התיק מחליט.")
        show_judge("Trader", "הצעת הטריידר", "התוכנית המלאה")
        show_turns(r["risk_turns"], len(r["research_turns"]))
        show_judge("Portfolio Manager", "מנהל התיק · החלטה סופית", "ההחלטה המלאה")

    with tabs[4]:
        for node in r["order"] + ["Research Manager", "Trader", "Portfolio Manager"]:
            if r["reports"].get(node):
                icon, he, _ = AGENTS[node]
                with st.expander(f"{icon} {he}"):
                    show_report(r["reports"][node])

    with tabs[5]:
        show_html('<div class="card">' + "".join(feed_html(*row[:4]) for row in r["log"]) + "</div>")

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
st.markdown(
    """
<div class="hero">
  <div class="brand"><div class="logo">📈</div><h1>TradingAgents</h1></div>
  <p>צוות של סוכני AI מנתח מניה כמו בית השקעות: אנליסטים, חוקרים שמתווכחים, טריידר, צוות סיכונים ומנהל תיק.
  כלי מחקר בלבד, לא ייעוץ השקעות.</p>
</div>""",
    unsafe_allow_html=True,
)

api_key = get_api_key()
if not api_key:
    st.error("חסר מפתח Gemini. הוסף GOOGLE_API_KEY בהגדרות ה-Secrets של האפליקציה.")
    st.stop()
os.environ["GOOGLE_API_KEY"] = api_key

query = st.text_input("טיקר או שם חברה", placeholder="🔎  למשל NVDA, Apple, Teva", label_visibility="collapsed")

with st.expander("⚙️ הגדרות ניתוח", expanded=False):
    c1, c2 = st.columns(2)
    model = c1.selectbox("מודל", MODELS, help="Flash מהיר וזול. Pro מעמיק יותר, איטי יותר, ולא תמיד כלול במסלול החינמי.")
    language = c2.selectbox("שפת הדוחות", ["Hebrew", "English"])
    c3, c4 = st.columns(2)
    rounds = c3.radio("סבבי דיון", [1, 2, 3], horizontal=True, help="יותר סבבים: דיון מעמיק יותר, אבל ארוך ויקר יותר.")
    date = c4.date_input("תאריך הניתוח", dt.date.today(), max_value=dt.date.today())
    labels = {k: f"{v[1]} {v[2]}" for k, v in ANALYSTS.items()}
    analysts = st.multiselect("אנליסטים", list(ANALYSTS), default=list(ANALYSTS), format_func=labels.get)

symbol = None
if query:
    cands = resolve_ticker(query)
    labels_ = [c[1] for c in cands]
    choice = st.selectbox("בחר מניה", labels_) if len(labels_) > 1 else labels_[0]
    symbol = dict((c[1], c[0]) for c in cands)[choice]

# A job in the URL takes the screen (running or finished) unless the user picked a different stock.
job_id = st.query_params.get("job")
job = get_job(job_id) if job_id else None
job_symbol = (job.get("params") or job.get("result") or {}).get("symbol") if job else None

if job and (not symbol or symbol == job_symbol):
    if st.button("➕  ניתוח חדש", width="stretch"):
        del st.query_params["job"]
        st.rerun()
    if job["state"] == "done":
        cur = job["result"]
        section("🏁 התוצאה")
        show_results(cur, cur.get("name", ""), cur.get("price"))
    else:
        live_view(job_id)
elif symbol:
    name, price = "", None
    try:
        hist, info = snapshot(symbol)
        name = info.get("longName") or info.get("shortName") or ""
        if len(hist):
            price = float(hist.iloc[-1])
            show_html(stock_card(symbol, name or symbol, hist, info))
            st.altair_chart(price_chart(hist), width="stretch")
    except Exception:
        st.info("לא הצלחתי למשוך גרף מחיר, אבל אפשר עדיין להריץ ניתוח.")

    mode = st.radio("סוג ניתוח", ["⚡ מהיר · כ-2 דק׳", "🔬 מלא · כ-5 דק׳"], index=1, horizontal=True,
                    label_visibility="collapsed",
                    help="מהיר: אנליסט טכני ופונדמנטלי בלבד. מלא: כל ארבעת האנליסטים (כולל חדשות וסנטימנט).")
    run_analysts = ["market", "fundamentals"] if mode.startswith("⚡") else analysts
    if st.button("🚀  הרץ ניתוח", type="primary", disabled=not run_analysts, width="stretch"):
        params = dict(symbol=symbol, date=str(date), language=language, model=model, rounds=rounds, analysts=run_analysts)
        st.query_params["job"] = start_job(params, name, price)
        st.rerun()

past = saved_results()
if past:
    with st.expander(f"🕘 ניתוחים קודמים ({len(past)})"):
        for r in past:
            label = f"{r['symbol']} · {r['date']} · {r['rating']}"
            if st.button(label, key=f"h{r['id']}", width="stretch"):
                st.query_params["job"] = r["id"]
                st.rerun()
