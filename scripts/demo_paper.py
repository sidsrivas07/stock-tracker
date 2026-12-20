"""Offline accounting demonstration with explicitly artificial costs/prices."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from src.broker import PaperBroker, CostModel


def main():
    config = {'synthetic':True,'verified':False,'currency':'INR','rounding':'ROUND_HALF_UP',
              'effective_from':'2024-01-01','effective_until':'2024-12-31','slippage_bps':'10',
              'rules':{side:[{'name':'artificial_flat_fee','basis':'flat','value':'1'}] for side in ['BUY','SELL']}}
    with TemporaryDirectory(prefix='paper_demo_') as directory:
        b = PaperBroker(Path(directory)/'demo.sqlite3','10000',CostModel(config,allow_synthetic=True))
        buy = b.execute('demo-buy','DEMO.NS','BUY',10,'100','2024-01-01T16:00:00+05:30','2024-01-02T09:15:00+05:30')
        marked = b.value({'DEMO.NS':'110'})
        sell = b.execute('demo-sell','DEMO.NS','SELL',10,'110','2024-01-02T16:00:00+05:30','2024-01-03T09:15:00+05:30')
        print(json.dumps({'warning':'SYNTHETIC demonstration; no actual market prices or Indian cost rates.',
                          'buy':buy,'portfolio_before_sell':marked,'sell':sell,'final':b.snapshot()},indent=2))


if __name__ == '__main__':
    main()
