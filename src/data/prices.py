"""Validate daily bars without filling gaps or silently dropping bad data."""
from datetime import date
import re
import numpy as np
import pandas as pd

COLUMNS = ['open', 'high', 'low', 'close', 'adj_close', 'volume', 'dividends', 'splits']


def symbol_name(value):
    value = str(value).strip().upper()
    if not re.fullmatch(r'[A-Z0-9&._-]+\.NS', value):
        raise ValueError('Expected an NSE symbol such as RELIANCE.NS')
    return value


def clean_prices(frame):
    if frame.empty:
        raise ValueError('Provider returned no prices')
    frame = frame.copy()
    if isinstance(frame.columns, pd.MultiIndex):
        raise ValueError('Expected one symbol, not multi-symbol columns')
    frame.columns = [str(c).lower().replace(' ', '_').replace('stock_splits', 'splits') for c in frame.columns]
    if frame.columns.duplicated().any() or set(COLUMNS) - set(frame.columns):
        raise ValueError('Missing or duplicate price columns')
    frame = frame[COLUMNS]
    index = pd.DatetimeIndex(pd.to_datetime(frame.index, errors='raise'))
    if index.tz is not None:
        index = index.tz_convert('Asia/Kolkata').tz_localize(None)
    frame.index = index.normalize()
    frame.index.name = 'date'
    if frame.index.isna().any() or frame.index.duplicated().any():
        raise ValueError('Missing or duplicate trading dates')
    frame = frame.apply(pd.to_numeric, errors='raise').sort_index()
    if not np.isfinite(frame.to_numpy(dtype=float)).all():
        raise ValueError('Missing or non-finite price values')
    bad_prices = (frame[['open','high','low','close','adj_close']] <= 0).any(axis=1)
    if bad_prices.any():
        dates = ', '.join(frame.index[bad_prices].strftime('%Y-%m-%d')[:5])
        raise ValueError(f'Prices must be positive: {int(bad_prices.sum())} bad rows; first dates: {dates}')
    if (frame[['volume','dividends','splits']] < 0).any().any():
        raise ValueError('Volume and actions cannot be negative')
    if (frame.volume % 1 != 0).any():
        raise ValueError('Volume must be an integer')
    bad_range = ((frame.high < frame[['open','close','low']].max(axis=1)) |
                 (frame.low > frame[['open','close','high']].min(axis=1)))
    if bad_range.any():
        dates = ', '.join(frame.index[bad_range].strftime('%Y-%m-%d')[:5])
        raise ValueError(f'Inconsistent OHLC range: {int(bad_range.sum())} bad rows; first dates: {dates}')
    return frame
