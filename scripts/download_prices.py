"""Run from the root: python -m scripts.download_prices --symbols RELIANCE.NS"""
import argparse
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import json
from src.data.provider import YahooProvider
from src.data.store import PriceStore
from src.data.plot import plot_prices
from src.data.universe import current_nifty50


def main():
    parser = argparse.ArgumentParser(description='Download completed NSE daily bars; end date is exclusive.')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--symbols', nargs='+')
    selection.add_argument('--nifty50', action='store_true', help='Current members only; not historical membership')
    parser.add_argument('--start')
    parser.add_argument('--end')
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    settings = json.loads((root/'config/settings.json').read_text())['data']
    try:
        symbols = current_nifty50(root/'data/universe') if args.nifty50 else (args.symbols or settings['symbols'])
    except Exception as error:
        parser.exit(1, f'Unable to load Nifty membership: {error}\n')
    if args.nifty50:
        print('WARNING: Current Nifty 50 members; historical tests have survivorship bias.')
    if not symbols:
        parser.error('Supply --symbols or set data.symbols in config/settings.json')
    provider = YahooProvider(root/'data/provider_cache')
    store = PriceStore(root/settings['database_path'])
    failures = []
    results = []
    for symbol in symbols:
        try:
            frame = provider.fetch(symbol, args.start, args.end)
            count = store.save(symbol, frame, provider_version=version('yfinance'))
            reloaded = store.load(symbol, args.start, args.end)
            if args.plot:
                plot_prices(reloaded, symbol, root/'data/charts'/f'{symbol}.png')
            results.append({'symbol':symbol,'status':'OK','rows':count,'first_date':str(frame.index[0].date()),'last_date':str(frame.index[-1].date())})
            print(f'{symbol}: stored {count} rows; reloaded {len(reloaded)} rows')
        except Exception as error:
            failures.append(symbol)
            results.append({'symbol':symbol,'status':'FAILED','reason':str(error)})
            print(f'{symbol}: FAILED: {error}')
    reports = root/'data/reports'
    reports.mkdir(parents=True,exist_ok=True)
    report = reports/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    report.write_text(json.dumps({'current_membership':bool(args.nifty50),'requested_start':args.start,'exclusive_end':args.end,'provider_version':version('yfinance'),'results':results},indent=2))
    print(f'Download report: {report}')
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
