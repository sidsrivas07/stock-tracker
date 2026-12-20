import pandas as pd
import pytest


@pytest.fixture
def bars():
    return pd.DataFrame({'Open':[100.,101.,102.], 'High':[104.,105.,106.],
                         'Low':[99.,100.,101.], 'Close':[102.,103.,104.],
                         'Adj Close':[100.,101.,102.], 'Volume':[1000,2000,3000],
                         'Dividends':[0.,0.,0.], 'Stock Splits':[0.,0.,0.]},
                        index=pd.date_range('2024-01-01',periods=3,tz='Asia/Kolkata'))


@pytest.fixture
def synthetic_costs():
    # Deliberately artificial numbers for arithmetic tests, NOT Indian rates.
    return {'synthetic':True, 'verified':False, 'currency':'INR',
            'rounding':'ROUND_HALF_UP', 'effective_from':'2024-01-01',
            'effective_until':'2024-12-31', 'slippage_bps':'10',
            'rules':{side:[{'name':'commission','basis':'turnover','value':'0.001','cap':'5'},
                           {'name':'flat','basis':'flat','value':'1'},
                           {'name':'fee_tax','basis':'fees','components':['commission','flat'],'value':'0.1'}]
                     for side in ('BUY','SELL')}}
