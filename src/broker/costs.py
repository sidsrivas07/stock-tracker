"""Explicit per-side fee rules; no built-in Indian brokerage or tax rates."""
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path

PAISE = Decimal('0.01')


def decimal(value):
    if isinstance(value, (float, bool)):
        raise ValueError('Use a decimal string or integer, not float/bool')
    try:
        result = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError('Invalid decimal value') from None
    if not result.is_finite():
        raise ValueError('Money must be finite')
    return result


def money(value):
    return decimal(value).quantize(PAISE, rounding=ROUND_HALF_UP)


class CostModel:
    def __init__(self, config, *, allow_synthetic=False):
        # Copy so a caller cannot change a validated config underneath an account.
        self.config = json.loads(json.dumps(config))
        c = self.config
        synthetic = c.get('synthetic') is True
        if synthetic and not allow_synthetic:
            raise ValueError('Synthetic costs require explicit allow_synthetic=True')
        if not synthetic and (c.get('verified') is not True or not c.get('sources') or not c.get('verified_on')):
            raise ValueError('Cost rules must be verified; unknown costs are not zero')
        if c.get('currency') != 'INR' or c.get('rounding') != 'ROUND_HALF_UP':
            raise ValueError('Expected INR and explicit ROUND_HALF_UP rounding')
        self.start = date.fromisoformat(c['effective_from'])
        self.end = date.fromisoformat(c['effective_until'])
        if self.end < self.start:
            raise ValueError('Invalid cost effective dates')
        self.slippage = decimal(c['slippage_bps'])
        if not 0 <= self.slippage < 10000:
            raise ValueError('Slippage must be between 0 and 10000 basis points')
        for side in ('BUY', 'SELL'):
            rules = c['rules'][side]
            if not isinstance(rules, list):
                raise ValueError('Fee rules must be a list')
            seen = set()
            for rule in rules:
                name = rule['name']
                if not isinstance(name, str) or not name or name in seen:
                    raise ValueError('Fee names must be unique and nonempty')
                basis = rule['basis']
                if basis not in ('turnover', 'flat', 'fees'):
                    raise ValueError('Unknown fee basis')
                if basis == 'fees' and (not rule.get('components') or not set(rule['components']) <= seen):
                    raise ValueError('Fee dependencies must refer to earlier rules')
                if decimal(rule['value']) < 0:
                    raise ValueError('Negative fee')
                if rule.get('cap') is not None and decimal(rule['cap']) < 0:
                    raise ValueError('Negative cap')
                seen.add(name)

    @classmethod
    def from_file(cls, path):
        return cls(json.loads(Path(path).read_text()))

    def calculate(self, side, quantity, reference_price, day):
        if side not in ('BUY', 'SELL') or type(quantity) is not int or quantity <= 0:
            raise ValueError('Invalid side or whole-share quantity')
        if not self.start <= day <= self.end:
            raise ValueError('Costs are not verified for the execution date')
        reference_price = decimal(reference_price)
        if reference_price <= 0:
            raise ValueError('Price must be positive')
        direction = 1 if side == 'BUY' else -1
        price = money(reference_price * (1 + direction * self.slippage / 10000))
        if price <= 0:
            raise ValueError('Execution price rounds to zero')
        turnover = money(price * quantity)
        fees = {}
        for rule in self.config['rules'][side]:
            basis = rule['basis']
            base = turnover if basis == 'turnover' else (sum((fees[n] for n in rule['components']), Decimal(0)) if basis == 'fees' else Decimal(1))
            charge = base * decimal(rule['value'])
            if rule.get('cap') is not None:
                charge = min(charge, decimal(rule['cap']))
            fees[rule['name']] = money(charge)
        return price, turnover, fees
