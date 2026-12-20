import sqlite3
import pandas as pd
import pytest
from src.data.prices import clean_prices, symbol_name
from src.data.store import PriceStore
from src.data.provider import YahooProvider
from src.data.plot import plot_prices


def test_clean_sort_timezone_and_no_fill(bars):
    cleaned = clean_prices(bars.iloc[[2,0]])
    assert list(cleaned.index) == [pd.Timestamp('2024-01-01'),pd.Timestamp('2024-01-03')]
    assert len(cleaned) == 2
    assert cleaned.adj_close.iloc[0] != cleaned.close.iloc[0]


@pytest.mark.parametrize('column,value', [('Close',float('nan')),('Open',0),('Volume',-1),('Volume',1.5),('High',50),('Stock Splits',-1),('Low',110),('Adj Close',float('inf'))])
def test_reject_invalid_bars(bars,column,value):
    bars[column] = bars[column].astype(float)
    bars.iloc[0,bars.columns.get_loc(column)] = value
    with pytest.raises(ValueError): clean_prices(bars)


def test_reject_empty_duplicate_missing(bars):
    for frame in [bars.iloc[:0],pd.concat([bars,bars.iloc[:1]]),bars.drop(columns=['Close'])]:
        with pytest.raises(ValueError): clean_prices(frame)


def test_sqlite_roundtrip_idempotency_and_filter(tmp_path,bars):
    store = PriceStore(tmp_path/'prices.sqlite3')
    assert store.save('reliance.ns',bars,'fixture','test') == 3
    store.save('RELIANCE.NS',bars,'fixture','test')
    pd.testing.assert_frame_equal(store.load('RELIANCE.NS'),clean_prices(bars),check_dtype=False,check_freq=False)
    assert len(store.load('RELIANCE.NS','2024-01-02','2024-01-03')) == 1
    assert store.load('TCS.NS').empty
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT count(*) FROM ingests').fetchone()[0] == 2
    broken = bars.copy(); broken['Low'] = -1
    with pytest.raises(ValueError): store.save('RELIANCE.NS',broken)
    assert len(store.load('RELIANCE.NS')) == 3


def test_provider_options_and_date_filter(monkeypatch,tmp_path,bars):
    import yfinance
    calls = {}
    class Ticker:
        def __init__(self,symbol): calls['symbol'] = symbol
        def history(self,**kwargs): calls.update(kwargs); return bars
    monkeypatch.setattr(yfinance,'Ticker',Ticker)
    monkeypatch.setattr(yfinance,'set_tz_cache_location',lambda path: None)
    result = YahooProvider(tmp_path).fetch('reliance.ns','2024-01-01','2024-01-03')
    assert len(result) == 2
    assert calls['auto_adjust'] is False and calls['actions'] is True
    assert calls['interval'] == '1d' and calls['symbol'] == 'RELIANCE.NS'
    with pytest.raises(ValueError): YahooProvider(tmp_path).fetch('TCS.NS','2024-01-03','2024-01-01')


def test_chart(tmp_path,bars):
    output = tmp_path/'chart.png'
    plot_prices(clean_prices(bars),'TEST.NS',output)
    assert output.read_bytes().startswith(b'\x89PNG')


@pytest.mark.parametrize('symbol',['../bad','AAPL','', 'TCS.NS/evil'])
def test_symbol_rejected(symbol):
    with pytest.raises(ValueError): symbol_name(symbol)


def test_immutable_download_snapshots(tmp_path,bars):
    store = PriceStore(tmp_path/'prices.sqlite3')
    store.save('TCS.NS',bars)
    revised = bars.copy(); revised['Adj Close'] += 1
    store.save('TCS.NS',revised)
    assert store.load_snapshot(1).adj_close.iloc[0] == 100
    assert store.load_snapshot(2).adj_close.iloc[0] == 101
    assert store.load('TCS.NS').adj_close.iloc[0] == 101


def test_universe_validation():
    from src.data.universe import parse_membership
    valid = 'Symbol\n'+'\n'.join(f'TEST{i}' for i in range(50))
    assert len(parse_membership(valid)) == 50
    for invalid in ['Symbol\nTCS',valid.replace('TEST49','TEST0'),'Other\nTCS']:
        with pytest.raises(ValueError): parse_membership(invalid)


def test_provider_empty_errors_and_max(monkeypatch,tmp_path,bars):
    import yfinance
    calls = {}
    class Ticker:
        def __init__(self,symbol): pass
        def history(self,**kwargs): calls.update(kwargs); return bars
    monkeypatch.setattr(yfinance,'Ticker',Ticker)
    monkeypatch.setattr(yfinance,'set_tz_cache_location',lambda path: None)
    YahooProvider(tmp_path).fetch('TCS.NS',end='2024-01-04')
    assert calls['period'] == 'max'
    monkeypatch.setattr(Ticker,'history',lambda *a,**k: pd.DataFrame())
    with pytest.raises(ValueError): YahooProvider(tmp_path).fetch('TCS.NS',end='2024-01-04')


def test_rejected_provider_data_preserved(monkeypatch,tmp_path,bars):
    import yfinance
    bars['Adj Close'] = -1
    class Ticker:
        def __init__(self,symbol): pass
        def history(self,**kwargs): return bars
    monkeypatch.setattr(yfinance,'Ticker',Ticker)
    monkeypatch.setattr(yfinance,'set_tz_cache_location',lambda path: None)
    with pytest.raises(ValueError,match='raw response saved'):
        YahooProvider(tmp_path/'cache').fetch('TCS.NS',end='2024-01-04')
    assert len(list((tmp_path/'rejected').glob('*.csv'))) == 1
    assert '3 bad rows' in next((tmp_path/'rejected').glob('*.txt')).read_text()
