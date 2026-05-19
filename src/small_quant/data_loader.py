from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


USER_AGENT = "small-quant-research/0.1"


@dataclass(frozen=True)
class DataSourceRecord:
    name: str
    symbol: str
    source: str
    cache_file: Path
    rows: int
    start: str | None
    end: str | None
    downloaded_at: str


class MarketDataLoader:
    def __init__(self, config: dict[str, Any], refresh: bool = False) -> None:
        self.config = config
        self.refresh = refresh
        self.raw_dir = Path(config["data"]["raw_dir"])
        self.processed_dir = Path(config["data"]["processed_dir"])
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.records: list[DataSourceRecord] = []

    def load_strategy_data(self) -> pd.DataFrame:
        dates = self.config["dates"]
        start = dates["data_start"]
        end = dates["end"]
        symbols = self.config["symbols"]

        tqqq = self.load_yahoo_price(symbols["tqqq"], start, end)
        spy = self.load_yahoo_price(symbols["spy"], start, end)
        vix = self.load_vix(start, end)

        spy_calendar = spy.index
        df = pd.DataFrame(index=spy_calendar)
        df.index.name = "date"
        df["tqqq_adj_close"] = tqqq["adj_close"].reindex(spy_calendar)
        df["spy_adj_close"] = spy["adj_close"].reindex(spy_calendar)
        df["vix_close"] = vix.reindex(spy_calendar).ffill(limit=5)
        df["cash_return"] = float(self.config["execution"]["cash_daily_return"])

        processed_path = self.processed_dir / (
            f"tqqq_spy_vix_{start}_{end}.csv".replace(":", "-")
        )
        df.to_csv(processed_path)
        self.write_manifest()
        return df

    def load_yahoo_price(self, symbol: str, start: str, end: str) -> pd.DataFrame:
        cache_file = self.raw_dir / f"yahoo_{safe_symbol(symbol)}_{start}_{end}.csv"
        if cache_file.exists() and not self.refresh:
            df = pd.read_csv(cache_file, parse_dates=["date"]).set_index("date")
            self._record("price", symbol, "yahoo_chart_cache", cache_file, df)
            return df

        period1 = int(pd.Timestamp(start, tz="UTC").timestamp())
        period2 = int((pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)).timestamp())
        encoded_symbol = urllib.parse.quote(symbol, safe="")
        url = (
            f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded_symbol}"
            f"?period1={period1}&period2={period2}&interval=1d"
            "&events=history&includeAdjustedClose=true"
        )
        payload = self._get_json(url)
        result = payload["chart"]["result"][0]
        timestamps = result.get("timestamp") or []
        quote = result["indicators"]["quote"][0]
        adjclose = result["indicators"].get("adjclose", [{}])[0].get("adjclose")

        df = pd.DataFrame(
            {
                "date": pd.to_datetime(timestamps, unit="s", utc=True).tz_convert(None).normalize(),
                "open": quote.get("open"),
                "high": quote.get("high"),
                "low": quote.get("low"),
                "close": quote.get("close"),
                "volume": quote.get("volume"),
                "adj_close": adjclose if adjclose is not None else quote.get("close"),
            }
        ).dropna(subset=["date", "adj_close"])
        df = df.drop_duplicates("date").sort_values("date").set_index("date")
        df.to_csv(cache_file)
        self._record("price", symbol, "yahoo_chart", cache_file, df)
        return df

    def load_vix(self, start: str, end: str) -> pd.Series:
        fred_symbol = self.config["symbols"]["vix_fred"]
        fallback = self.config["symbols"]["vix_yahoo_fallback"]
        fallback_cache = self.raw_dir / f"yahoo_{safe_symbol(fallback)}_{start}_{end}.csv"
        if fallback_cache.exists() and not self.refresh:
            yahoo = self.load_yahoo_price(fallback, start, end)
            return yahoo["adj_close"].rename("vix_close")

        try:
            return self.load_fred_series(fred_symbol, start, end)
        except Exception:
            yahoo = self.load_yahoo_price(fallback, start, end)
            return yahoo["adj_close"].rename("vix_close")

    def load_fred_series(self, symbol: str, start: str, end: str) -> pd.Series:
        cache_file = self.raw_dir / f"fred_{safe_symbol(symbol)}_{start}_{end}.csv"
        if cache_file.exists() and not self.refresh:
            df = pd.read_csv(cache_file, parse_dates=["date"]).set_index("date")
            self._record("risk", symbol, "fred_cache", cache_file, df)
            return df[symbol].rename("vix_close")

        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={urllib.parse.quote(symbol)}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as response:
            df = pd.read_csv(response)

        df = df.rename(columns={"observation_date": "date"})
        df["date"] = pd.to_datetime(df["date"])
        df[symbol] = pd.to_numeric(df[symbol], errors="coerce")
        df = df[(df["date"] >= pd.Timestamp(start)) & (df["date"] <= pd.Timestamp(end))]
        df = df.dropna(subset=[symbol]).sort_values("date").set_index("date")
        df.to_csv(cache_file)
        self._record("risk", symbol, "fred", cache_file, df)
        return df[symbol].rename("vix_close")

    def write_manifest(self) -> None:
        manifest = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "records": [
                {
                    "name": record.name,
                    "symbol": record.symbol,
                    "source": record.source,
                    "cache_file": str(record.cache_file),
                    "rows": record.rows,
                    "start": record.start,
                    "end": record.end,
                    "downloaded_at": record.downloaded_at,
                }
                for record in self.records
            ],
        }
        manifest_path = self.raw_dir / "data_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    def _record(
        self, name: str, symbol: str, source: str, cache_file: Path, df: pd.DataFrame
    ) -> None:
        start = df.index.min().date().isoformat() if len(df) else None
        end = df.index.max().date().isoformat() if len(df) else None
        self.records.append(
            DataSourceRecord(
                name=name,
                symbol=symbol,
                source=source,
                cache_file=cache_file,
                rows=len(df),
                start=start,
                end=end,
                downloaded_at=datetime.now(timezone.utc).isoformat(),
            )
        )

    def _get_json(self, url: str) -> dict[str, Any]:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as response:
            data = response.read().decode("utf-8")
        payload = json.loads(data)
        error = payload.get("chart", {}).get("error")
        if error:
            raise RuntimeError(f"Yahoo chart API error: {error}")
        time.sleep(0.25)
        return payload


def safe_symbol(symbol: str) -> str:
    return symbol.replace("^", "").replace("/", "_").replace(".", "_")
