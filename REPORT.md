# Freedom24 Autonomous Paper-Trading Dashboard

**Last Market Session:** `2026-12-04` | **EUR/USD:** `1.0798` | **Start Date:** `2026-12-03` (`€1149.12`)

## Scoreboard (Net of Fees, Slippage & Dividend Tax)

| Portfolio | Equity (EUR) | Total Return | vs. Actual | Fees Paid | Dividends | Cash (EUR) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Actual Freedom24 (Control)** | €1150.90 | +0.16% | +0.00% | €0.00 | €0.00 | €40.75 |
| **Strategy A: Apex Sprint (High Risk)** | €1140.58 | -0.74% | -0.90% | €6.30 | €0.00 | €796.37 |
| **Strategy B: Steady Core (3-5 Yr)** | €1145.24 | -0.34% | -0.49% | €4.16 | €0.00 | €386.59 |

## Current Holdings & Queued T+1 Orders

- **Actual Freedom24 (Control):** `EXH1.DE`: 6, `EXH9.DE`: 4, `RUI.PA`: 5, `SPCX`: 2, `VLN`: 60 (Cash: €40.75)
- **Strategy A: Apex Sprint:** `SPCX`: 2, `VLN`: 60 (Cash: €796.37)
  - *Queued for Next Open:* SELL ALL `VLN` (Day0_Risky_Reset); BUY MAX `DFEN.DE` (MomScore_3.19_(7.0%))
- **Strategy B: Steady Core:** `EXH1.DE`: 3, `EXH9.DE`: 4, `SPCX`: 2, `VLN`: 60 (Cash: €386.59)
  - *Queued for Next Open:* SELL ALL `VLN` (Day0_Core_ExitVLN); BUY MAX `VUAA.DE` (Core_DeployCash)

## Last 10 Executed Fills & Dividends

| Date | Strategy | Side | Ticker | Qty | Fill (EUR) | Fee (EUR) | Reason |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| 2026-12-04 | Strategy_A | SELL | `RUI.PA` | 5 | €36.39 | €2.10 | Day0_Risky_Reset |
| 2026-12-04 | Strategy_A | SELL | `EXH9.DE` | 4 | €60.96 | €2.08 | Day0_Risky_Reset |
| 2026-12-04 | Strategy_A | SELL | `EXH1.DE` | 6 | €56.03 | €2.12 | Day0_Risky_Reset |
| 2026-12-04 | Strategy_B | SELL | `RUI.PA` | 5 | €36.39 | €2.10 | Day0_Core_ExitRUI |
| 2026-12-04 | Strategy_B | SELL | `EXH1.DE` | 3 | €56.03 | €2.06 | Day0_Core_TrimEXH1 |
