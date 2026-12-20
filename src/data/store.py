"""One validated row per symbol/date; each ingest records its provenance."""
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import pandas as pd
from .prices import COLUMNS, clean_prices, symbol_name


class PriceStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS prices (symbol TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, adj_close REAL, volume INTEGER, dividends REAL, splits REAL, PRIMARY KEY(symbol,date))')
            db.execute('CREATE TABLE IF NOT EXISTS price_snapshots (ingest_id INTEGER, date TEXT, open REAL, high REAL, low REAL, close REAL, adj_close REAL, volume INTEGER, dividends REAL, splits REAL, PRIMARY KEY(ingest_id,date))')
            db.execute('CREATE TABLE IF NOT EXISTS ingests (id INTEGER PRIMARY KEY, symbol TEXT, source TEXT, retrieved_at TEXT, first_date TEXT, last_date TEXT, rows INTEGER, provider_version TEXT)')

    def save(self, symbol, frame, source='yfinance', provider_version='unknown'):
        symbol = symbol_name(symbol)
        frame = clean_prices(frame)
        rows = [(symbol, day.date().isoformat(), *map(float, row)) for day, row in frame.iterrows()]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany('INSERT OR REPLACE INTO prices VALUES (?,?,?,?,?,?,?,?,?,?)', rows)
            cursor = db.execute('INSERT INTO ingests VALUES (NULL,?,?,?,?,?,?,?)',
                       (symbol, source, datetime.now(timezone.utc).isoformat(), rows[0][1], rows[-1][1], len(rows), provider_version))
            db.executemany('INSERT INTO price_snapshots VALUES (?,?,?,?,?,?,?,?,?,?)', [(cursor.lastrowid,*row[1:]) for row in rows])
        return len(rows)

    def load(self, symbol, start=None, end=None):
        query = 'SELECT date,' + ','.join(COLUMNS) + ' FROM prices WHERE symbol=?'
        args = [symbol_name(symbol)]
        if start:
            query += ' AND date>=?'; args.append(start)
        if end:
            query += ' AND date<?'; args.append(end)
        with closing(sqlite3.connect(self.path)) as db:
            frame = pd.read_sql_query(query + ' ORDER BY date', db, params=args, index_col='date', parse_dates=['date'])
        return clean_prices(frame) if not frame.empty else frame

    def load_snapshot(self, ingest_id):
        """Reload an immutable download version for reproducible experiments."""
        with closing(sqlite3.connect(self.path)) as db:
            frame = pd.read_sql_query('SELECT date,' + ','.join(COLUMNS) + ' FROM price_snapshots WHERE ingest_id=? ORDER BY date', db, params=[ingest_id], index_col='date', parse_dates=['date'])
        return clean_prices(frame) if not frame.empty else frame
