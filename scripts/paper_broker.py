"""CLI for one persistent paper account; requires verified costs."""
import argparse
import json
from src.broker import PaperBroker, CostModel


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',default='data/paper.sqlite3')
    p.add_argument('--costs',default='config/costs.json')
    p.add_argument('--initial-cash',required=True,help='Decimal INR string; must match when reopening')
    commands = p.add_subparsers(dest='command',required=True)
    commands.add_parser('status'); commands.add_parser('orders')
    order = commands.add_parser('order')
    order.add_argument('--id',required=True)
    order.add_argument('--symbol',required=True)
    order.add_argument('--side',choices=['BUY','SELL'],required=True)
    order.add_argument('--quantity',type=int,required=True)
    order.add_argument('--price',required=True)
    order.add_argument('--submitted-at',required=True)
    order.add_argument('--executed-at',required=True)
    args = p.parse_args()
    try:
        b = PaperBroker(args.db,args.initial_cash,CostModel.from_file(args.costs))
        if args.command == 'status': result = b.snapshot()
        elif args.command == 'orders': result = b.orders()
        else: result = b.execute(args.id,args.symbol,args.side,args.quantity,args.price,args.submitted_at,args.executed_at)
        print(json.dumps(result,indent=2))
        return 1 if isinstance(result,dict) and result.get('status') == 'REJECTED' else 0
    except (ValueError,KeyError,OSError) as error:
        p.exit(1,f'Cannot run paper broker: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
