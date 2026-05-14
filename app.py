import json
import queue
import threading
import time
from flask import Flask, Response, render_template, stream_with_context
from dotenv import load_dotenv
from market_data import get_ticker, get_ohlc, get_paper_status, paper_buy, paper_sell
from agent import analyze_market, make_trade_decision, execute_trade, TRADING_PAIR, TRADE_SIZE_USD

load_dotenv()

app = Flask(__name__)

def event(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


def run_agent_stream(q: queue.Queue):
    def emit(type: str, **kwargs):
        q.put({"type": type, **kwargs})

    try:
        emit("step", index=1, label="Fetching live market data from Kraken...")
        ticker = get_ticker(TRADING_PAIR)
        ohlc = get_ohlc(TRADING_PAIR, interval=60)
        paper_status = get_paper_status()
        emit("market", ticker=ticker, paper=paper_status)

        emit("step", index=2, label="Analyzing market data with Qwen2.5-72B...")
        analysis = analyze_market(ticker, ohlc)
        emit("analysis", text=analysis)

        emit("step", index=3, label="Making trade decision with DeepSeek-V3.2...")
        decision = make_trade_decision(analysis, paper_status)
        emit("decision", **decision)

        emit("step", index=4, label="Executing trade...")
        trade_result = execute_trade(decision, ticker)
        if trade_result:
            emit("trade", result=trade_result)
        else:
            emit("trade", result=None, action=decision.get("action"))

        final_status = get_paper_status()
        emit("complete", paper=final_status)

    except Exception as e:
        emit("error", message=str(e))
    finally:
        q.put(None)


@app.route("/")
def index():
    return render_template("index.html", pair=TRADING_PAIR, trade_size=TRADE_SIZE_USD)


@app.route("/api/snapshot")
def snapshot():
    try:
        ticker = get_ticker(TRADING_PAIR)
        paper = get_paper_status()
        return {"ticker": ticker, "paper": paper}
    except Exception as e:
        return {"error": str(e)}, 500


@app.route("/api/run")
def run_agent():
    q = queue.Queue()
    thread = threading.Thread(target=run_agent_stream, args=(q,), daemon=True)
    thread.start()

    def generate():
        while True:
            msg = q.get()
            if msg is None:
                break
            yield event(msg)

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if __name__ == "__main__":
    app.run(debug=False, port=5000, threaded=True)
