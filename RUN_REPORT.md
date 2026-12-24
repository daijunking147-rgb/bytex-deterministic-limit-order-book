# Trading engine run report

Reproduce: `python3 run_report.py` · Tests: `python3 -m unittest -v`
Engine: `engine.py` (stdlib only, Decimal money, deterministic).

## Price-time priority with partial fills

- trades: 2
- total cash (incl. fee account): 20000.000000
- detail: `{"asks_left": [["10.05", 20]], "buy_status": "filled", "fills": [["10.00", 40], ["10.05", 10]]}`
- accounts: `{"__fees__": {"cash": "0.350350", "positions": {}}, "alice": {"cash": "9499.249750", "positions": {"ACME": 50}}, "bob": {"cash": "5399.920000", "positions": {"ACME": 60}}, "carol": {"cash": "5100.479900", "positions": {"ACME": 40}}}`

## Market order IOC + cash-limited fills

- trades: 1
- total cash (incl. fee account): 105.000000
- detail: `{"cash_left": "4.950000", "filled": 10, "remaining": 90, "status": "cancelled"}`
- accounts: `{"__fees__": {"cash": "0.070000", "positions": {}}, "bob": {"cash": "99.980000", "positions": {"ACME": 90}}, "poor": {"cash": "4.950000", "positions": {"ACME": 10}}}`

## Risk rejections (collar / tick / balance / duplicate)

- trades: 1
- total cash (incl. fee account): 20000.000000
- detail: `{"rejection_reasons": ["price_collar", "off_tick", "insufficient_cash", "duplicate_order_id", "insufficient_position"]}`
- accounts: `{"__fees__": {"cash": "0.070000", "positions": {}}, "alice": {"cash": "9899.950000", "positions": {"ACME": 10}}, "bob": {"cash": "5099.980000", "positions": {"ACME": 90}}, "carol": {"cash": "5000", "positions": {"ACME": 50}}}`

## Self-trade prevention + cancellation

- trades: 0
- total cash (incl. fee account): 20000
- detail: `{"asks_left": [], "cancelled": true, "self_fills": 0}`
- accounts: `{"__fees__": {"cash": "0", "positions": {}}, "alice": {"cash": "10000", "positions": {}}, "bob": {"cash": "5000", "positions": {"ACME": 100}}, "carol": {"cash": "5000", "positions": {"ACME": 50}}}`

Invariant checked in every scenario: total cash including the fee account is conserved; positions are conserved; no account balance goes negative.
