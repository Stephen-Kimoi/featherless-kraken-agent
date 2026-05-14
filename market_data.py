import subprocess
import json
import os
from dotenv import load_dotenv

load_dotenv()

KRAKEN = os.getenv("KRAKEN_CLI_PATH", "kraken")
KRAKEN_API_KEY = os.getenv("KRAKEN_API_KEY")
KRAKEN_API_SECRET = os.getenv("KRAKEN_API_SECRET")

def _run(args: list[str]) -> dict | list:
    env = os.environ.copy()
    env["KRAKEN_API_KEY"] = KRAKEN_API_KEY
    env["KRAKEN_API_SECRET"] = KRAKEN_API_SECRET
    result = subprocess.run(
        [KRAKEN] + args + ["--output", "json"],
        capture_output=True, text=True, env=env
    )
    if result.returncode != 0:
        raise RuntimeError(f"kraken CLI error: {result.stderr.strip()}")
    return json.loads(result.stdout)


def get_ticker(pair: str) -> dict:
    # Response: {"BTC/USD": {"a": [ask,...], "b": [bid,...], "c": [last,...],
    #            "h": [high_today, high_24h], "l": [low_today, low_24h],
    #            "v": [vol_today, vol_24h], "o": open}}
    data = _run(["ticker", pair])
    raw = data.get(pair, {})
    return {
        "pair": pair,
        "ask": raw.get("a", [None])[0],
        "bid": raw.get("b", [None])[0],
        "last": raw.get("c", [None])[0],
        "high_24h": (raw.get("h") or [None, None])[1],
        "low_24h": (raw.get("l") or [None, None])[1],
        "volume_24h": (raw.get("v") or [None, None])[1],
        "open": raw.get("o"),
    }


def get_ohlc(pair: str, interval: int = 60) -> list[dict]:
    # Response: {"BTC/USD": [[timestamp, open, high, low, close, vwap, volume, count], ...]}
    data = _run(["ohlc", pair, "--interval", str(interval)])
    candles = data.get(pair, []) if isinstance(data, dict) else data
    return [
        {
            "timestamp": c[0],
            "open": c[1],
            "high": c[2],
            "low": c[3],
            "close": c[4],
            "vwap": c[5],
            "volume": c[6],
        }
        for c in candles
        if isinstance(c, list) and len(c) >= 7
    ]


def get_paper_status() -> dict:
    env = os.environ.copy()
    env["KRAKEN_API_KEY"] = KRAKEN_API_KEY
    env["KRAKEN_API_SECRET"] = KRAKEN_API_SECRET
    result = subprocess.run(
        [KRAKEN, "paper", "status", "--output", "json"],
        capture_output=True, text=True, env=env
    )
    if result.returncode != 0:
        raise RuntimeError(f"kraken CLI error: {result.stderr.strip()}")
    return json.loads(result.stdout)


def paper_buy(pair: str, volume: float) -> dict:
    env = os.environ.copy()
    env["KRAKEN_API_KEY"] = KRAKEN_API_KEY
    env["KRAKEN_API_SECRET"] = KRAKEN_API_SECRET
    result = subprocess.run(
        [KRAKEN, "paper", "buy", pair, str(volume), "--output", "json", "--yes"],
        capture_output=True, text=True, env=env
    )
    if result.returncode != 0:
        raise RuntimeError(f"kraken paper buy error: {result.stderr.strip()}")
    return json.loads(result.stdout)


def paper_sell(pair: str, volume: float) -> dict:
    env = os.environ.copy()
    env["KRAKEN_API_KEY"] = KRAKEN_API_KEY
    env["KRAKEN_API_SECRET"] = KRAKEN_API_SECRET
    result = subprocess.run(
        [KRAKEN, "paper", "sell", pair, str(volume), "--output", "json", "--yes"],
        capture_output=True, text=True, env=env
    )
    if result.returncode != 0:
        raise RuntimeError(f"kraken paper sell error: {result.stderr.strip()}")
    return json.loads(result.stdout)
