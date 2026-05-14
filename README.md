# Multi-Model Financial Research Agent

A financial research agent that uses two specialized open-source LLMs via [Featherless AI](https://featherless.ai) to analyze live crypto market data and execute paper trades through the [Kraken CLI](https://github.com/krakenfx/kraken-cli).

Each model handles a different job:

| Role | Model | Task |
|------|-------|------|
| Research | `Qwen/Qwen2.5-72B-Instruct` | Analyzes live OHLC data — trend, volatility, support/resistance |
| Trading | `deepseek-ai/DeepSeek-V3.2` | Reads the analysis and outputs a structured BUY/SELL/HOLD decision |

No GPU required. Featherless provides instant access to both models via an OpenAI-compatible API.

---

## How it works

```
Kraken CLI → Live ticker + OHLC data
        ↓
Qwen2.5-72B → Market analysis (trend, volatility, support/resistance levels)
        ↓
DeepSeek-V3.2 → Trade decision (action, confidence, risk level, reasoning)
        ↓
Kraken CLI → Paper trade execution (simulated, no real money)
```

The agent runs as a web dashboard — hit **Run Agent** and watch each step complete in real time.

---

## Prerequisites

- Python 3.10+
- [Featherless AI account](https://featherless.ai) with an API key (free tier works for Qwen; Premium needed for DeepSeek)
- [Kraken CLI](https://github.com/krakenfx/kraken-cli) installed (`cargo install kraken-cli` or download from releases)
- A Kraken account with API key and secret (sandbox mode works fine)

---

## Setup

**1. Clone the repo**

```bash
git clone https://github.com/Stephen-Kimoi/featherless-kraken-agent.git
cd featherless-kraken-agent
```

**2. Install Python dependencies**

```bash
pip install -r requirements.txt
```

**3. Configure environment variables**

Copy the example env file and fill in your credentials:

```bash
cp .env.example .env
```

```env
FEATHERLESS_API_KEY=your_featherless_api_key

KRAKEN_API_KEY=your_kraken_api_key
KRAKEN_API_SECRET=your_kraken_api_secret
KRAKEN_CLI_PATH=/path/to/kraken   # e.g. ~/.cargo/bin/kraken

RESEARCH_MODEL=Qwen/Qwen2.5-72B-Instruct
TRADING_MODEL=deepseek-ai/DeepSeek-V3.2

TRADING_PAIR=BTC/USD
TRADE_SIZE_USD=500
```

**4. Initialize the paper trading account**

```bash
kraken paper init --balance 10000 --currency USD
```

**5. Run the dashboard**

```bash
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

---

## Running from the CLI

You can also run the agent headlessly without the web UI:

```bash
python agent.py
```

Output:

```
============================================================
  Financial Research Agent — BTC/USD
  Research model : Qwen/Qwen2.5-72B-Instruct
  Trading model  : deepseek-ai/DeepSeek-V3.2
============================================================

[1/4] Fetching market data from Kraken...
      BTC/USD last price : $79,856.80
      Paper balance      : $10000.0

[2/4] Analyzing market data with Qwen/Qwen2.5-72B-Instruct...
  --- Market Analysis ---
  ...

[3/4] Making trade decision with deepseek-ai/DeepSeek-V3.2...
  --- Trade Decision ---
  Action     : HOLD
  Confidence : 0.7
  Risk level : medium
  Reasoning  : ...

[4/4] Executing trade...
  No trade executed (action: HOLD)
```

---

## Project structure

```
featherless-kraken-agent/
├── agent.py          # Core agent logic and model router
├── app.py            # Flask web server with SSE streaming
├── market_data.py    # Kraken CLI wrapper (ticker, OHLC, paper trading)
├── templates/
│   └── index.html    # Dashboard UI
├── requirements.txt
└── .env.example
```

---

## Swapping models

Because Featherless exposes an OpenAI-compatible API, you can swap either model for any of the 36,000+ models in their catalogue by changing two lines in `.env`:

```env
RESEARCH_MODEL=mistralai/Mistral-7B-Instruct-v0.3
TRADING_MODEL=deepseek-ai/DeepSeek-R1
```

No code changes needed.

---

## Resetting the paper account

```bash
kraken paper reset --balance 10000 --currency USD --yes
```

---

## License

MIT
