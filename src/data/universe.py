"""Fetch today's membership; never claim it is historical membership."""
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from urllib.request import Request, urlopen
import json
import pandas as pd
from .prices import symbol_name

NIFTY50_URL = 'https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv'


def parse_membership(csv_text):
    frame = pd.read_csv(StringIO(csv_text))
    if 'Symbol' not in frame or len(frame) != 50:
        raise ValueError('Expected 50 members and a Symbol column from the official Nifty CSV')
    symbols = [symbol_name(str(s)+'.NS') for s in frame['Symbol']]
    if len(set(symbols)) != 50:
        raise ValueError('Duplicate universe members')
    return sorted(symbols)


def current_nifty50(directory):
    request = Request(NIFTY50_URL, headers={'User-Agent':'Mozilla/5.0'})
    with urlopen(request, timeout=30) as response:
        text = response.read().decode('utf-8-sig')
    symbols = parse_membership(text)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    stem = now.strftime('%Y%m%dT%H%M%S%fZ')
    (directory/f'{stem}.csv').write_text(text)
    (directory/f'{stem}.json').write_text(json.dumps({'source':NIFTY50_URL,'retrieved_at':now.isoformat(),
        'symbols':symbols,'warning':'Current membership only. Historical tests using this list have survivorship bias.'},indent=2))
    return symbols
