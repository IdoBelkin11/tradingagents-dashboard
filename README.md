# TradingAgents dashboard

A Streamlit page for [TradingAgents v0.2.3](https://github.com/TauricResearch/TradingAgents/tree/v0.2.3): type a ticker or company name, watch each agent's report arrive (technical, sentiment, news, fundamentals, bull/bear debate, trader, risk team) and get the final rating.

![screenshot](docs/screenshot.png)

Runs on Google Gemini. Set `GOOGLE_API_KEY` in the app's Secrets (Streamlit Cloud) or the environment.

Run locally:

```bash
pip install -r requirements.txt
GOOGLE_API_KEY=... streamlit run app.py
```

Research tool only, not investment advice.
