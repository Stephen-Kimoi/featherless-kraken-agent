import os
import json
from openai import OpenAI
from dotenv import load_dotenv
from market_data import get_ticker, get_ohlc, get_paper_status, paper_buy, paper_sell

load_dotenv()

FEATHERLESS_API_KEY = os.getenv("FEATHERLESS_API_KEY")
RESEARCH_MODEL = os.getenv("RESEARCH_MODEL", "Qwen/Qwen2.5-72B-Instruct")
TRADING_MODEL = os.getenv("TRADING_MODEL", "deepseek-ai/DeepSeek-V3.2")
TRADING_PAIR = os.getenv("TRADING_PAIR", "BTC/USD")
TRADE_SIZE_USD = float(os.getenv("TRADE_SIZE_USD", "500"))

client = OpenAI(
    api_key=FEATHERLESS_API_KEY,
    base_url="https://api.featherless.ai/v1",
)


def call_model(model: str, system: str, user: str) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.3,
        max_tokens=1024,
    )
    return response.choices[0].message.content.strip()


def analyze_market(ticker: dict, ohlc: list[dict]) -> str:
    recent_candles = ohlc[-12:] if len(ohlc) >= 12 else ohlc

    ohlc_summary = "\n".join(
        f"  O: {c.get('open')} H: {c.get('high')} L: {c.get('low')} "
        f"C: {c.get('close')} Vol: {c.get('volume')}"
        for c in recent_candles
    )

    prompt = f"""You are a financial market analyst. Analyze the following market data for {TRADING_PAIR} and extract key signals.

Current ticker:
- Ask: {ticker.get('ask')}
- Bid: {ticker.get('bid')}
- Last price: {ticker.get('last')}
- 24h High: {ticker.get('high_24h')}
- 24h Low: {ticker.get('low_24h')}
- 24h Volume: {ticker.get('volume_24h')}

Recent hourly OHLC candles (last 12):
{ohlc_summary}

Provide a concise structured analysis covering:
1. Price trend (bullish/bearish/sideways) with evidence from candles
2. Volatility assessment
3. Volume analysis
4. Support and resistance levels
5. Key risk factors

Keep your analysis factual and data-driven. Do not make a trade recommendation."""

    return call_model(
        RESEARCH_MODEL,
        "You are a quantitative financial analyst. Be precise, data-driven, and concise.",
        prompt,
    )


def make_trade_decision(analysis: str, paper_status: dict) -> dict:
    usd_balance = paper_status.get("current_value", 0)
    holdings = paper_status.get("holdings", {})

    prompt = f"""You are an algorithmic trading agent making paper trading decisions. You must respond with valid JSON only.

Market analysis for {TRADING_PAIR}:
{analysis}

Current paper account status:
- USD balance: {usd_balance}
- Holdings: {json.dumps(holdings, indent=2)}

Trade budget: ${TRADE_SIZE_USD} USD per trade.

Based on the market analysis, decide whether to BUY, SELL, or HOLD.

Rules:
- BUY only if there is a clear bullish signal AND USD balance >= ${TRADE_SIZE_USD}
- SELL only if you hold the asset AND there is a clear bearish signal or take-profit opportunity
- HOLD if signals are mixed or insufficient

Respond with this exact JSON structure:
{{
  "action": "BUY" | "SELL" | "HOLD",
  "reasoning": "two to three sentence explanation referencing specific signals from the analysis",
  "confidence": 0.0 to 1.0,
  "risk_level": "low" | "medium" | "high"
}}"""

    raw = call_model(
        TRADING_MODEL,
        "You are a disciplined algorithmic trading agent. Respond only with valid JSON.",
        prompt,
    )

    # Strip markdown fences if present
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)


def execute_trade(decision: dict, ticker: dict) -> dict | None:
    action = decision.get("action", "HOLD")
    last_price = float(ticker.get("last", 0))

    if action == "HOLD" or last_price == 0:
        return None

    volume = round(TRADE_SIZE_USD / last_price, 6)

    if action == "BUY":
        print(f"\n  Placing paper BUY: {volume} {TRADING_PAIR.split('/')[0]} @ ~${last_price:,.2f}")
        return paper_buy(TRADING_PAIR, volume)
    elif action == "SELL":
        print(f"\n  Placing paper SELL: {volume} {TRADING_PAIR.split('/')[0]} @ ~${last_price:,.2f}")
        return paper_sell(TRADING_PAIR, volume)

    return None


def run():
    print("=" * 60)
    print(f"  Financial Research Agent — {TRADING_PAIR}")
    print(f"  Research model : {RESEARCH_MODEL}")
    print(f"  Trading model  : {TRADING_MODEL}")
    print("=" * 60)

    print("\n[1/4] Fetching market data from Kraken...")
    ticker = get_ticker(TRADING_PAIR)
    ohlc = get_ohlc(TRADING_PAIR, interval=60)
    paper_status = get_paper_status()

    print(f"      BTC/USD last price : ${float(ticker.get('last', 0)):,.2f}")
    print(f"      Paper balance      : ${paper_status.get('current_value', 'N/A')}")

    print(f"\n[2/4] Analyzing market data with {RESEARCH_MODEL}...")
    analysis = analyze_market(ticker, ohlc)
    print("\n  --- Market Analysis ---")
    print(analysis)

    print(f"\n[3/4] Making trade decision with {TRADING_MODEL}...")
    decision = make_trade_decision(analysis, paper_status)
    print("\n  --- Trade Decision ---")
    print(f"  Action     : {decision.get('action')}")
    print(f"  Confidence : {decision.get('confidence')}")
    print(f"  Risk level : {decision.get('risk_level')}")
    print(f"  Reasoning  : {decision.get('reasoning')}")

    print("\n[4/4] Executing trade...")
    trade_result = execute_trade(decision, ticker)

    if trade_result:
        print("\n  --- Trade Result ---")
        print(json.dumps(trade_result, indent=2))
    else:
        print(f"  No trade executed (action: {decision.get('action')})")

    print("\n  --- Updated Paper Account ---")
    final_status = get_paper_status()
    print(json.dumps(final_status, indent=2))

    print("\n" + "=" * 60)
    print("  Run complete.")
    print("=" * 60)


if __name__ == "__main__":
    run()
