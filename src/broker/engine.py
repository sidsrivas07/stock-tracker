"""Long-only, whole-share market fills with persistent atomic accounting.

The caller supplies the next tradable quote. No live execution, leverage,
shorting, partial fills, or automatic corporate-action processing.
"""
from contextlib import closing
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
import json
from pathlib import Path
import sqlite3
from .costs import CostModel, decimal, money
from src.data.prices import symbol_name


def timestamp(value):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError('Timestamps must include a timezone')
    return result


class PaperBroker:
    def __init__(self, path, initial_cash, costs: CostModel):
        initial = decimal(initial_cash)
        if initial <= 0 or initial != money(initial):
            raise ValueError('Initial cash must be positive and in whole paise')
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.costs = costs
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS account (id INTEGER PRIMARY KEY CHECK(id=1), state TEXT, initial_cash TEXT, costs TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, request TEXT, result TEXT)')
            existing = db.execute('SELECT initial_cash,costs FROM account WHERE id=1').fetchone()
            encoded = json.dumps(costs.config, sort_keys=True)
            if existing:
                if existing != (str(money(initial)), encoded):
                    raise ValueError('Existing account has different initial cash or cost rules')
            else:
                state = {'cash':str(money(initial)), 'realized_pnl':'0.00', 'positions':{}, 'last_fill':None}
                db.execute('INSERT INTO account VALUES (1,?,?,?)', (json.dumps(state),str(money(initial)),encoded))

    def snapshot(self):
        with closing(sqlite3.connect(self.path)) as db:
            return json.loads(db.execute('SELECT state FROM account WHERE id=1').fetchone()[0])

    def orders(self):
        with closing(sqlite3.connect(self.path)) as db:
            return [json.loads(row[0]) for row in db.execute('SELECT result FROM orders ORDER BY rowid')]

    def execute(self, order_id, symbol, side, quantity, reference_price, submitted_at, executed_at):
        """Fill against an explicit later quote; repeated identical IDs are idempotent."""
        if not isinstance(order_id, str) or not order_id.strip():
            raise ValueError('A nonempty unique order ID is required')
        symbol = symbol_name(symbol)
        if side not in ('BUY','SELL') or type(quantity) is not int or quantity <= 0:
            raise ValueError('Use BUY/SELL and a positive integer quantity')
        reference = decimal(reference_price)
        submitted, executed = timestamp(submitted_at), timestamp(executed_at)
        if executed <= submitted:
            raise ValueError('Execution must follow submission; do not fill on the signal bar')
        price, turnover, fees = self.costs.calculate(side, quantity, reference, executed.astimezone(ZoneInfo('Asia/Kolkata')).date())
        total_fees = sum(fees.values(), Decimal(0))
        request = json.dumps([symbol,side,quantity,str(reference),submitted_at,executed_at])
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            previous = db.execute('SELECT request,result FROM orders WHERE id=?',(order_id,)).fetchone()
            if previous:
                if previous[0] != request:
                    raise ValueError('Order ID already used for a different request')
                return json.loads(previous[1])
            state = json.loads(db.execute('SELECT state FROM account WHERE id=1').fetchone()[0])
            if state['last_fill'] and executed < timestamp(state['last_fill']):
                raise ValueError('Cannot execute earlier than the last fill')
            cash = decimal(state['cash'])
            position = state['positions'].get(symbol, {'quantity':0,'cost_basis':'0.00'})
            basis = decimal(position['cost_basis'])
            reason = None
            pnl = Decimal(0)
            if side == 'BUY':
                debit = turnover + total_fees
                if debit > cash:
                    reason = 'Insufficient cash including fees'
                else:
                    state['cash'] = str(money(cash-debit))
                    state['positions'][symbol] = {'quantity':position['quantity']+quantity,'cost_basis':str(money(basis+debit))}
            else:
                if quantity > position['quantity']:
                    reason = 'Insufficient shares; short selling is disabled'
                elif cash + turnover - total_fees < 0:
                    reason = 'Insufficient cash for sell fees'
                else:
                    # Allocate buy costs proportionally; final sale consumes the remainder.
                    allocated = basis if quantity == position['quantity'] else money(basis*quantity/position['quantity'])
                    pnl = money(turnover-total_fees-allocated)
                    state['cash'] = str(money(cash+turnover-total_fees))
                    state['realized_pnl'] = str(money(decimal(state['realized_pnl'])+pnl))
                    remaining = position['quantity']-quantity
                    if remaining:
                        state['positions'][symbol] = {'quantity':remaining,'cost_basis':str(money(basis-allocated))}
                    else:
                        state['positions'].pop(symbol)
            result = {'order_id':order_id,'symbol':symbol,'side':side,'quantity':quantity,
                      'submitted_at':submitted_at,'executed_at':executed_at,
                      'status':'REJECTED' if reason else 'FILLED','reason':reason,
                      'reference_price':str(reference),'fill_price':None if reason else str(price),
                      'turnover':None if reason else str(turnover),
                      'fees':{} if reason else {k:str(v) for k,v in fees.items()},
                      'realized_pnl':str(money(pnl)), 'cash_after':state['cash']}
            if not reason:
                state['last_fill'] = executed_at
                db.execute('UPDATE account SET state=? WHERE id=1',(json.dumps(state),))
            db.execute('INSERT INTO orders VALUES (?,?,?)',(order_id,request,json.dumps(result)))
            return result

    def value(self, marks):
        """Mark holdings at caller-supplied prices; excludes hypothetical exit costs."""
        state = self.snapshot()
        market = Decimal(0)
        basis = Decimal(0)
        for symbol, position in state['positions'].items():
            if symbol not in marks:
                raise ValueError('Missing mark for ' + symbol)
            price = decimal(marks[symbol])
            if price <= 0:
                raise ValueError('Marks must be positive')
            market += money(price*position['quantity'])
            basis += decimal(position['cost_basis'])
        return {'cash':state['cash'], 'market_value':str(money(market)),
                'equity':str(money(decimal(state['cash'])+market)),
                'realized_pnl':state['realized_pnl'], 'unrealized_pnl':str(money(market-basis))}
