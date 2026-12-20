"""Provider boundary: callers depend on fetch(), not Yahoo internals."""
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Protocol
import pandas as pd
from .prices import clean_prices, symbol_name


class PriceProvider(Protocol):
    def fetch(self, symbol: str, start: str | None = None, end: str | None = None) -> pd.DataFrame: ...


class YahooProvider:
    def __init__(self, cache_dir='data/provider_cache'):
        self.cache_dir = Path(cache_dir)

    def fetch(self, symbol, start=None, end=None):
        import yfinance as yf
        symbol = symbol_name(symbol)
        # Exclude today's potentially unfinished daily bar; end is exclusive.
        today = pd.Timestamp.now(tz='Asia/Kolkata').date().isoformat()
        end = end or today
        date.fromisoformat(end)
        if end > today:
            raise ValueError('End date must not include unfinished or future bars')
        if start and date.fromisoformat(start) >= date.fromisoformat(end):
            raise ValueError('Start must precede the exclusive end date')
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        yf.set_tz_cache_location(str(self.cache_dir))
        kwargs = dict(interval='1d', auto_adjust=False, actions=True, end=end, raise_errors=True)
        if start:
            kwargs['start'] = start
        else:
            kwargs['period'] = 'max'
        raw = yf.Ticker(symbol).history(**kwargs)
        try:
            frame = clean_prices(raw)
        except ValueError as error:
            # Preserve rejected provider data for inspection, never as tradable bars.
            rejected = self.cache_dir.parent / 'rejected'
            rejected.mkdir(parents=True, exist_ok=True)
            stem = symbol + '-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            raw.to_csv(rejected / (stem + '.csv'))
            (rejected / (stem + '.txt')).write_text(str(error))
            raise ValueError(f'{error}; raw response saved in {rejected / (stem + ".csv")}') from error
        frame = frame.loc[frame.index < pd.Timestamp(end)]
        if start:
            frame = frame.loc[frame.index >= pd.Timestamp(start)]
        return clean_prices(frame)
