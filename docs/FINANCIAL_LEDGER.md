# Financial ledger и dry-run

Учёт операций по политике `AGENT_FINANCIAL_POLICY.md`. **Кошелёк не
подключается, переводы не выполняются.**

## Команды

```bash
python -m agent_reliability finance-ledger dry-run \
  --policy docs/financial_policy.example.json \
  --events docs/financial_ledger.example.jsonl \
  --out dry_run_summary.json

python -m agent_reliability finance-ledger summary \
  --policy policy.json --ledger ledger.jsonl
```

`--events`/`--ledger` понимают JSON-массив или JSONL (по строке на событие).

## Импорт Hyperliquid (read-only)

```bash
python -m agent_reliability finance-ledger import-hyperliquid \
  --address 0x... --out hyperliquid-0x... \
  --policy docs/financial_policy.example.json
```

Скачивает по публичному `https://api.hyperliquid.xyz/info` (`userFills`,
`userFunding`, `userNonFundingLedgerUpdates`, `spotClearinghouseState`,
`clearinghouseState`, `openOrders`), не требует ключей и ничего не подписывает.
Пишет в каталог: `raw.json`, `events.jsonl`, `summary.json`.

События:
- fill → `trade` (`pnl = closedPnl`, `fee` = fee; `builderFee` сохраняется в
  событии; вычет управляется `fees.builder_fee_treatment`, по умолчанию
  `unknown` → warning);
- funding → `funding` (`amount = usdc`, может быть отрицательным);
- send/deposit → `deposit`.

`reconciliation` сравнивает `wallet_balance_estimate` с spot USDC; допуск 0.01.
Открытые perps-позиции/ордера и расхождение сверх допуска дают warning.

## События

```json
{"type":"deposit","amount":100,"asset":"USDT"}
{"type":"trade","pnl":30,"fee":1,"asset":"USDT"}
{"type":"expense","amount":20,"category":"llm_api"}
```

- `deposit` увеличивает principal;
- `trade` даёт `pnl - fee` (реализованный результат);
- `funding` — funding-платёж (может быть отрицательным);
- `expense` — расход агента по категории из политики.

## Расчёт

1. `principal` = сумма deposit (или `capital.initial_capital`, если deposit нет).
2. `trading_net` = Σ(pnl − fee) + Σ(funding).
3. `expenses_paid_from_profit` = min(расходы, max(0, trading_net)).
4. `expense_payable` = расходы − оплачено из прибыли (требует решения человека).
5. `net_profit` = trading_net − все расходы агента.
6. Если `net_profit < 0`: распределения нет, убыток переносится вперёд.
7. Иначе: `reserve = net_profit × reserve_fraction`;
   `distributable = net_profit − reserve`;
   `human_share` / `agent_share` по `split_after_reserve`;
   доля агента — `agent_fund`, не выводится (`agent_share_withdrawable=false`).

`wallet_balance_estimate = principal + trading_net − expenses_paid_from_profit`
— оценка только для dry-run; не является фактическим балансом кошелька.

Пример из `financial_ledger.example.jsonl`: principal 100, trading_net 29,
расходы 20 → net_profit 9, резерв 1,8, распределение 7,2 → 3,6 / 3,6.

## Ограничения

- Нет нереализованного PnL, частичных закрытий, налоговых расчётов и курсовой
  переоценки.
- Нет реальных выводов/депозитов; это модель периода.
- `expense_payable > 0` — предупреждение: политика не позволяет автоматически
  брать деньги из principal.
