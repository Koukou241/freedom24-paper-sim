# Freedom24 Autonomous Paper-Trading Dashboard

**Last Market Session:** `2026-12-07` | **EUR/USD:** `1.0874` | **Start Date:** `2026-12-03` (`€1149.12`)

## Scoreboard (Net of Fees, Slippage & Dividend Tax)

| Portfolio | Equity (EUR) | Total Return | vs. Actual | Fees Paid | Dividends | Cash (EUR) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Actual Freedom24 (Control)** | €1120.27 | -2.51% | +0.00% | €0.00 | €0.00 | €40.75 |
| **Strategy A: Apex Sprint (High Risk)** | €1100.87 | -4.20% | -1.73% | €11.70 | €0.00 | €122.10 |
| **Strategy B: Steady Core (3-5 Yr)** | €1109.07 | -3.49% | -1.00% | €9.32 | €0.00 | €202.87 |

## Current Holdings & Queued T+1 Orders

- **Actual Freedom24 (Control):** `EXH1.DE`: 6, `EXH9.DE`: 4, `RUI.PA`: 5, `SPCX`: 2, `VLN`: 60 (Cash: €40.75)
- **Strategy A: Apex Sprint:** `DFEN.DE`: 14, `SPCX`: 2 (Cash: €122.10)
  - *Queued for Next Open:* SELL ALL `SPCX` (TrendBreak_BelowSMA20)
- **Strategy B: Steady Core:** `EXH1.DE`: 3, `EXH9.DE`: 4, `SPCX`: 2, `VUAA.DE`: 2 (Cash: €202.87)
  - *Queued for Next Open:* BUY MAX `VUAA.DE` (Core_DeployCash)

## Last 10 Executed Fills & Dividends

| Date | Strategy | Side | Ticker | Qty | Fill (EUR) | Fee (EUR) | Reason |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| 2026-12-04 | Strategy_A | SELL | `RUI.PA` | 5 | €36.39 | €2.10 | Day0_Risky_Reset |
| 2026-12-04 | Strategy_A | SELL | `EXH9.DE` | 4 | €60.96 | €2.08 | Day0_Risky_Reset |
| 2026-12-04 | Strategy_A | SELL | `EXH1.DE` | 6 | €56.03 | €2.12 | Day0_Risky_Reset |
| 2026-12-04 | Strategy_B | SELL | `RUI.PA` | 5 | €36.39 | €2.10 | Day0_Core_ExitRUI |
| 2026-12-04 | Strategy_B | SELL | `EXH1.DE` | 3 | €56.03 | €2.06 | Day0_Core_TrimEXH1 |
| 2026-12-07 | Strategy_A | SELL | `VLN` | 60 | €1.38 | €3.12 | Day0_Risky_Reset |
| 2026-12-07 | Strategy_A | BUY | `DFEN.DE` | 14 | €53.67 | €2.28 | MomScore_3.19_(7.0%) |
| 2026-12-07 | Strategy_B | SELL | `VLN` | 60 | €1.38 | €3.12 | Day0_Core_ExitVLN |
| 2026-12-07 | Strategy_B | BUY | `VUAA.DE` | 2 | €130.55 | €2.04 | Core_DeployCash |
