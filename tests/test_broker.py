from datetime import date
from decimal import Decimal
import copy
import json
import sqlite3
import pytest
from src.broker import PaperBroker, CostModel
from src.broker.costs import decimal, money


def broker(tmp_path,costs,cash='10000'):
    return PaperBroker(tmp_path/'broker.sqlite3',cash,CostModel(costs,allow_synthetic=True))


def fill(b,oid='buy',side='BUY',quantity=10,price='100',day='02',symbol='TCS.NS'):
    return b.execute(oid,symbol,side,quantity,price,f'2024-01-{day}T09:00:00+05:30',f'2024-01-{day}T09:15:00+05:30')


def test_buy_sell_fee_pnl_and_reopen(tmp_path,synthetic_costs):
    b = broker(tmp_path,synthetic_costs)
    buy = fill(b)
    assert buy['fill_price'] == '100.10'
    assert buy['fees'] == {'commission':'1.00','flat':'1.00','fee_tax':'0.20'}
    assert buy['cash_after'] == '8996.80'
    assert b.snapshot()['positions']['TCS.NS']['cost_basis'] == '1003.20'
    assert b.value({'TCS.NS':'110'})['unrealized_pnl'] == '96.80'
    sell = fill(b,'sell','SELL',4,'110','03')
    assert sell['fill_price'] == '109.89'
    assert sell['realized_pnl'] == '36.70'  # 439.56 - 1.58 - 401.28
    assert b.snapshot()['positions']['TCS.NS'] == {'quantity':6,'cost_basis':'601.92'}
    b = broker(tmp_path,synthetic_costs)
    fill(b,'close','SELL',6,'110','04')
    state = b.snapshot()
    assert state['positions'] == {}
    assert Decimal(state['cash']) - 10000 == Decimal(state['realized_pnl'])
    assert len(b.orders()) == 3


def test_rejections_atomic_and_logged(tmp_path,synthetic_costs):
    b = broker(tmp_path,synthetic_costs,'1000')
    before = b.snapshot()
    assert fill(b)['status'] == 'REJECTED'  # fees and slippage exceed cash
    assert fill(b,'short','SELL',1)['status'] == 'REJECTED'
    assert b.snapshot() == before
    assert len(b.orders()) == 2


def test_idempotent_and_collision(tmp_path,synthetic_costs):
    b = broker(tmp_path,synthetic_costs)
    first = fill(b); snapshot = b.snapshot()
    assert fill(b) == first and b.snapshot() == snapshot and len(b.orders()) == 1
    with pytest.raises(ValueError): fill(b,quantity=11)
    assert b.snapshot() == snapshot


@pytest.mark.parametrize('quantity',[0,-1,1.2,True,'2'])
def test_invalid_quantity(tmp_path,synthetic_costs,quantity):
    b = broker(tmp_path,synthetic_costs)
    with pytest.raises(ValueError): fill(b,quantity=quantity)
    assert b.orders() == []


@pytest.mark.parametrize('price',['0','-1','NaN','Infinity',1.1,True])
def test_invalid_price(tmp_path,synthetic_costs,price):
    b = broker(tmp_path,synthetic_costs)
    with pytest.raises(ValueError): fill(b,price=price)
    assert b.orders() == []


def test_time_guards(tmp_path,synthetic_costs):
    b = broker(tmp_path,synthetic_costs)
    with pytest.raises(ValueError): b.execute('a','TCS.NS','BUY',1,'100','2024-01-01','2024-01-02')
    with pytest.raises(ValueError): b.execute('a','TCS.NS','BUY',1,'100','2024-01-01T10:00:00+05:30','2024-01-01T10:00:00+05:30')
    fill(b,day='03')
    with pytest.raises(ValueError): fill(b,'past',day='02')
    assert len(b.orders()) == 1


def test_unknown_and_expired_costs(synthetic_costs):
    with pytest.raises(ValueError): CostModel.from_file('config/costs.json')
    with pytest.raises(ValueError): CostModel(synthetic_costs)
    model = CostModel(synthetic_costs,allow_synthetic=True)
    with pytest.raises(ValueError): model.calculate('BUY',1,'100',date(2025,1,1))
    price,turnover,fees = model.calculate('BUY',1000,'100',date(2024,1,1))
    assert fees['commission'] == Decimal('5.00')
    assert fees['fee_tax'] == Decimal('0.60')


def test_reopen_config_mismatch(tmp_path,synthetic_costs):
    broker(tmp_path,synthetic_costs)
    with pytest.raises(ValueError): broker(tmp_path,synthetic_costs,'999')
    synthetic_costs['slippage_bps'] = '0'
    with pytest.raises(ValueError): broker(tmp_path,synthetic_costs)


def test_marks_and_multiple_buys(tmp_path,synthetic_costs):
    b = broker(tmp_path,synthetic_costs)
    fill(b); fill(b,'b2',quantity=5,price='200',day='03')
    assert b.snapshot()['positions']['TCS.NS'] == {'quantity':15,'cost_basis':'2006.40'}
    with pytest.raises(ValueError): b.value({})
    with pytest.raises(ValueError): b.value({'TCS.NS':'NaN'})
    value = b.value({'TCS.NS':'150'})
    assert Decimal(value['equity']) - 10000 == Decimal(value['realized_pnl'])+Decimal(value['unrealized_pnl'])


def test_transaction_rollback(tmp_path,synthetic_costs):
    b = broker(tmp_path,synthetic_costs)
    with sqlite3.connect(b.path) as db:
        db.execute("CREATE TRIGGER fail_order BEFORE INSERT ON orders BEGIN SELECT RAISE(ABORT, 'simulated disk failure'); END")
    before = b.snapshot()
    with pytest.raises(sqlite3.IntegrityError): fill(b)
    assert b.snapshot() == before and b.orders() == []


def test_rounding_remainder_and_loss(tmp_path,synthetic_costs):
    b = broker(tmp_path,synthetic_costs)
    fill(b,quantity=3,price='100.01')
    for i in range(3): fill(b,f'sell{i}','SELL',1,'90',str(3+i).zfill(2))
    assert b.snapshot()['positions'] == {}
    assert Decimal(b.snapshot()['cash'])-10000 == Decimal(b.snapshot()['realized_pnl']) < 0


@pytest.mark.parametrize('value',['NaN','Infinity','-Infinity',1.2,True])
def test_decimal_rejection(value):
    with pytest.raises(ValueError): decimal(value)


def test_round_half_up():
    assert money('1.005') == Decimal('1.01')
    assert money('-1.005') == Decimal('-1.01')


def test_zero_cost_exact_cash_and_full_sale(tmp_path,synthetic_costs):
    synthetic_costs['rules'] = {'BUY':[], 'SELL':[]}
    synthetic_costs['slippage_bps'] = '0'
    b = broker(tmp_path,synthetic_costs,'1000')
    assert fill(b)['cash_after'] == '0.00'
    assert fill(b,'sell','SELL',10,'100','03')['cash_after'] == '1000.00'
    assert b.snapshot()['realized_pnl'] == '0.00'


def test_multi_symbol_positions(tmp_path,synthetic_costs):
    b = broker(tmp_path,synthetic_costs)
    fill(b); fill(b,'other',quantity=5,symbol='RELIANCE.NS')
    fill(b,'sell','SELL',10,'100','03')
    assert set(b.snapshot()['positions']) == {'RELIANCE.NS'}
    values = b.value({'RELIANCE.NS':'100'})
    assert Decimal(values['equity'])-10000 == Decimal(values['realized_pnl'])+Decimal(values['unrealized_pnl'])


def test_sell_fee_cash_rejection(tmp_path,synthetic_costs):
    synthetic_costs['rules']['SELL'] = [{'name':'fee','basis':'flat','value':'10000'}]
    b = broker(tmp_path,synthetic_costs)
    fill(b)
    before = b.snapshot()
    assert fill(b,'sell','SELL',1,'1','03')['status'] == 'REJECTED'
    assert b.snapshot() == before


@pytest.mark.parametrize('field,value',[('slippage_bps','NaN'),('slippage_bps','-1'),('slippage_bps','10000'),('currency','USD'),('rounding','unknown'),('effective_until','2023-01-01')])
def test_invalid_cost_config(synthetic_costs,field,value):
    synthetic_costs[field] = value
    with pytest.raises(ValueError): CostModel(synthetic_costs,allow_synthetic=True)


@pytest.mark.parametrize('rule',[
    {'name':'negative','basis':'flat','value':'-1'},
    {'name':'bad','basis':'unknown','value':'0'},
    {'name':'bad','basis':'fees','components':['future'],'value':'0.1'},
    {'name':'bad','basis':'flat','value':'0','cap':'-1'},
])
def test_invalid_fee_rules(synthetic_costs,rule):
    synthetic_costs['rules']['BUY'] = [rule]
    with pytest.raises(ValueError): CostModel(synthetic_costs,allow_synthetic=True)


def test_concurrent_duplicate_order(tmp_path,synthetic_costs):
    from concurrent.futures import ThreadPoolExecutor
    b = broker(tmp_path,synthetic_costs)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _:fill(b),range(2)))
    assert results[0] == results[1]
    assert len(b.orders()) == 1 and b.snapshot()['positions']['TCS.NS']['quantity'] == 10


def test_india_effective_date(tmp_path,synthetic_costs):
    synthetic_costs['effective_from'] = '2024-01-02'
    b = broker(tmp_path,synthetic_costs)
    result = b.execute('timezone','TCS.NS','BUY',1,'100','2024-01-01T18:00:00+00:00','2024-01-01T19:00:00+00:00')
    assert result['status'] == 'FILLED'
