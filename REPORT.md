# Freedom24 Autonomous Paper-Trading Dashboard

**Last Market Session:** `2026-12-11` | **EUR/USD:** `1.0837` | **Start Date:** `2026-12-03` (`€1149.12`)

## Scoreboard (Net of Fees, Slippage & Dividend Tax)

| Portfolio | Equity (EUR) | Total Return | vs. Actual | Fees Paid | Dividends | Cash (EUR) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Actual Freedom24 (Control)** | €1109.35 | -3.46% | +0.00% | €0.00 | €0.00 | €40.75 |
| **Strategy A: Apex Sprint (High Risk)** | €1101.18 | -4.17% | -0.74% | €16.17 | €0.00 | €16.70 |
| **Strategy B: Steady Core (3-5 Yr)** | €1106.92 | -3.67% | -0.22% | €11.34 | €0.00 | €71.98 |

## Current Holdings & Queued T+1 Orders

- **Actual Freedom24 (Control):** `EXH1.DE`: 6, `EXH9.DE`: 4, `RUI.PA`: 5, `SPCX`: 2, `VLN`: 60 (Cash: €40.75)
- **Strategy A: Apex Sprint:** `DFEN.DE`: 14, `EXH1.DE`: 6 (Cash: €16.70)
  - *Queued for Next Open:* SELL ALL `EXH1.DE` (TrendBreak_BelowSMA20)
- **Strategy B: Steady Core:** `EXH1.DE`: 3, `EXH9.DE`: 4, `SPCX`: 2, `VUAA.DE`: 3 (Cash: €71.98)

## Last 10 Executed Fills & Dividends

| Date | Strategy | Side | Ticker | Qty | Fill (EUR) | Fee (EUR) | Reason |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| 2026-12-04 | Strategy_A | SELL | `EXH1.DE` | 6 | €56.03 | €2.12 | Day0_Risky_Reset |
| 2026-12-04 | Strategy_B | SELL | `RUI.PA` | 5 | €36.39 | €2.10 | Day0_Core_ExitRUI |
| 2026-12-04 | Strategy_B | SELL | `EXH1.DE` | 3 | €56.03 | €2.06 | Day0_Core_TrimEXH1 |
| 2026-12-07 | Strategy_A | SELL | `VLN` | 60 | €1.38 | €3.12 | Day0_Risky_Reset |
| 2026-12-07 | Strategy_A | BUY | `DFEN.DE` | 14 | €53.67 | €2.28 | MomScore_3.19_(7.0%) |
| 2026-12-07 | Strategy_B | SELL | `VLN` | 60 | €1.38 | €3.12 | Day0_Core_ExitVLN |
| 2026-12-07 | Strategy_B | BUY | `VUAA.DE` | 2 | €130.55 | €2.04 | Core_DeployCash |
| 2026-12-08 | Strategy_A | SELL | `SPCX` | 2 | €118.03 | €2.35 | TrendBreak_BelowSMA20 |
| 2026-12-10 | Strategy_A | BUY | `EXH1.DE` | 6 | €56.16 | €2.12 | MomScore_2.17_(3.1%) |
| 2026-12-10 | Strategy_B | BUY | `VUAA.DE` | 1 | €128.87 | €2.02 | Core_DeployCash |
