import csv
import json
import os
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yfinance as yf

# ==========================================
# CONFIGURATION & FREEDOM24 SMART RULES
# ==========================================
STATE_FILE = "sim_state.json"
DAILY_LOG = "daily_log.csv"
TRADES_LOG = "trades_log.csv"
REPORT_FILE = "REPORT.md"

FX_SPREAD = 0.002       # 0.20% estimated EUR/USD conversion spread
SLIPPAGE = 0.0015       # 0.15% execution slippage penalty per fill
DIV_TAX_RATE = 0.20     # 20% estimated dividend withholding tax
MIN_ORDER_EUR = 250.0   # Fee-efficiency floor for Strategy A
COOLDOWN_DAYS = 5       # Trading days before Strategy A can re-buy a stopped ticker
MAX_RISKY_SLOTS = 2     # Max concurrent holdings in Strategy A

CURRENCIES = {
    "RUI.PA": "EUR",    # Rubis SCA (Euronext Paris)
    "EXH9.DE": "EUR",   # iShares STOXX Europe 600 Utilities (Xetra)
    "EXH1.DE": "EUR",   # iShares STOXX Europe 600 Oil & Gas (Xetra)
    "VUAA.DE": "EUR",   # Vanguard S&P 500 UCITS ETF Acc (Xetra)
    "QDVE.DE": "EUR",   # iShares S&P 500 Info Tech UCITS ETF Acc (Xetra)
    "VVSM.DE": "EUR",   # VanEck Semiconductor UCITS ETF Acc (Xetra)
    "DFEN.DE": "EUR",   # VanEck Defense UCITS ETF Acc (Xetra)
    "XDEM.DE": "EUR",   # Xtrackers MSCI World Momentum UCITS ETF (Xetra)
    "PPFB.DE": "EUR",   # iShares Physical Gold ETC (Xetra)
    "VLN": "USD",       # Valens Semiconductor (NYSE)
    "SPCX": "USD",      # Space Exploration Technologies (Nasdaq)
}

RISKY_UNIVERSE = [
    "QDVE.DE", "VVSM.DE", "DFEN.DE", "XDEM.DE", "EXH1.DE", "PPFB.DE", "SPCX"
]

STARTING_POSITIONS = {
    "RUI.PA": 5,
    "EXH9.DE": 4,
    "EXH1.DE": 6,
    "VLN": 60,
    "SPCX": 2,
}
STARTING_CASH_EUR = 40.75


# ==========================================
# STATE & MARKET DATA HELPERS
# ==========================================
def create_book(track_stops=False):
    book = {
        "initialized": False,
        "cash_eur": STARTING_CASH_EUR,
        "positions": dict(STARTING_POSITIONS),
        "fees_eur": 0.0,
        "dividends_eur": 0.0,
        "paid_divs": [],
        "pending_orders": [],
    }
    if track_stops:
        book["entry_px"] = {}
        book["peak_px"] = {}
        book["cooldown"] = {}
    return book


def initial_state():
    return {
        "start_date": None,
        "start_equity_eur": None,
        "last_run_date": None,
        "actual": create_book(track_stops=False),
        "risky": create_book(track_stops=True),
        "medium": create_book(track_stops=False),
    }


def fetch_single_history(symbol, retries=3):
    for attempt in range(retries):
        try:
            df = yf.Ticker(symbol).history(
                period="90d", interval="1d", auto_adjust=False, actions=True
            )
            if df is not None and not df.empty:
                df = df.copy()
                df.index = pd.to_datetime(df.index).tz_localize(None)
                df = df.dropna(subset=["Open", "High", "Low", "Close"])
                df = df[(df["Open"] > 0) & (df["Close"] > 0)]
                if not df.empty:
                    return df
        except Exception as exc:
            if attempt == retries - 1:
                print(f"[WARN] Failed to fetch {symbol}: {exc}")
        time.sleep(0.5)
    return None


def fetch_market_data():
    fx_df = fetch_single_history("EURUSD=X")
    if fx_df is None or fx_df.empty:
        raise RuntimeError("Could not download EURUSD=X exchange rate.")

    eurusd_open = float(fx_df["Open"].iloc[-1])
    eurusd_close = float(fx_df["Close"].iloc[-1])
    market = {}

    for ticker in CURRENCIES:
        df = fetch_single_history(ticker)
        if df is None or len(df) < 21:
            print(f"[WARN] Insufficient data for {ticker}; skipping.")
            continue

        close = df["Close"]
        high = df["High"]
        low = df["Low"]
        prev_close = close.shift(1)

        tr = pd.concat(
            [high - low, (high - prev_close).abs(), (low - prev_close).abs()],
            axis=1,
        ).max(axis=1)
        atr14 = float(tr.tail(14).mean())
        latest_close = float(close.iloc[-1])
        returns = close.pct_change().dropna()

        market[ticker] = {
            "date": df.index[-1].strftime("%Y-%m-%d"),
            "open": float(df["Open"].iloc[-1]),
            "close": latest_close,
            "volume": float(df["Volume"].iloc[-1]),
            "dividend": float(df["Dividends"].iloc[-1]) if "Dividends" in df else 0.0,
            "sma20": float(close.tail(20).mean()),
            "mom20": float((close.iloc[-1] / close.iloc[-20]) - 1.0),
            "vol20": max(float(returns.tail(20).std()), 1e-6),
            "atr_pct": atr14 / latest_close,
            "high60": float(high.tail(60).max()),
        }

    if not market:
        raise RuntimeError("No market data downloaded.")

    session_date = max(info["date"] for info in market.values())
    return market, eurusd_open, eurusd_close, session_date


def to_eur(ticker, amount, eurusd):
    return amount if CURRENCIES[ticker] == "EUR" else amount / eurusd


def f24_fee_eur(ticker, qty, gross_eur, eurusd):
    if CURRENCIES[ticker] == "EUR":
        return 2.00 + 0.02 * qty
    commission_eur = (2.00 + 0.02 * qty) / eurusd
    return commission_eur + (gross_eur * FX_SPREAD)


def portfolio_equity_eur(book, market, eurusd_close):
    holdings_val = 0.0
    for t, qty in book["positions"].items():
        if t in market:
            holdings_val += qty * to_eur(t, market[t]["close"], eurusd_close)
    return book["cash_eur"] + holdings_val


# ==========================================
# PHASE 1 & 2: DIVIDENDS & T+1 OPEN FILLS
# ==========================================
def credit_dividends(book_name, book, market, eurusd_close, trades_buffer):
    for ticker, qty in book["positions"].items():
        if ticker not in market or qty <= 0:
            continue
        div_raw = market[ticker]["dividend"]
        ex_date = market[ticker]["date"]
        div_key = f"{ticker}:{ex_date}"
        if div_raw > 0 and div_key not in book["paid_divs"]:
            gross_eur = qty * to_eur(ticker, div_raw, eurusd_close)
            net_eur = gross_eur * (1.0 - DIV_TAX_RATE)
            book["cash_eur"] += net_eur
            book["dividends_eur"] += net_eur
            book["paid_divs"].append(div_key)
            trades_buffer.append([
                ex_date, book_name, "DIV", ticker, qty,
                round(div_raw, 4), round(net_eur, 2), 0.0, "NetDividend_20%Tax"
            ])


def fill_pending_orders(book_name, book, market, eurusd_open, trades_buffer):
    pending = book.get("pending_orders", [])
    if not pending:
        return

    # Execute SELL orders before BUY orders
    pending_sorted = sorted(pending, key=lambda o: 0 if o["side"] == "SELL" else 1)
    still_pending = []

    for order in pending_sorted:
        ticker = order["ticker"]
        side = order["side"]

        # Wait if ticker data missing, exchange closed today, or bar is stale
        if ticker not in market:
            still_pending.append(order)
            continue
        bar = market[ticker]
        if bar["date"] <= order["signal_date"] or bar["volume"] <= 0:
            still_pending.append(order)
            continue

        raw_open_eur = to_eur(ticker, bar["open"], eurusd_open)

        if side == "SELL":
            held = book["positions"].get(ticker, 0)
            qty = held if order["qty"] == "ALL" else min(held, int(order["qty"]))
            if qty <= 0:
                continue

            fill_eur = raw_open_eur * (1.0 - SLIPPAGE)
            gross = qty * fill_eur
            fee = f24_fee_eur(ticker, qty, gross, eurusd_open)
            book["cash_eur"] += (gross - fee)
            book["fees_eur"] += fee
            book["positions"][ticker] = held - qty

            if book["positions"][ticker] <= 0:
                del book["positions"][ticker]
                if "entry_px" in book:
                    book["entry_px"].pop(ticker, None)
                    book["peak_px"].pop(ticker, None)
            if order.get("set_cooldown") and "cooldown" in book:
                book["cooldown"][ticker] = COOLDOWN_DAYS

            trades_buffer.append([
                bar["date"], book_name, "SELL", ticker, qty,
                round(bar["open"], 4), round(fill_eur, 2), round(fee, 2), order["reason"]
            ])

        elif side == "BUY":
            fill_eur = raw_open_eur * (1.0 + SLIPPAGE)
            budget = min(book["cash_eur"], float(order.get("budget_eur", book["cash_eur"])))
            qty = int(budget // fill_eur)
            while qty > 0:
                gross = qty * fill_eur
                fee = f24_fee_eur(ticker, qty, gross, eurusd_open)
                if gross + fee <= book["cash_eur"] and gross + fee <= budget + 1e-6:
                    break
                qty -= 1

            if qty <= 0:
                continue

            gross = qty * fill_eur
            fee = f24_fee_eur(ticker, qty, gross, eurusd_open)
            prev_qty = book["positions"].get(ticker, 0)
            book["cash_eur"] -= (gross + fee)
            book["fees_eur"] += fee
            book["positions"][ticker] = prev_qty + qty

            if "entry_px" in book:
                prev_entry = book["entry_px"].get(ticker, fill_eur)
                avg_entry = ((prev_qty * prev_entry) + (qty * fill_eur)) / (prev_qty + qty)
                book["entry_px"][ticker] = avg_entry
                book["peak_px"][ticker] = max(book["peak_px"].get(ticker, fill_eur), fill_eur)

            trades_buffer.append([
                bar["date"], book_name, "BUY", ticker, qty,
                round(bar["open"], 4), round(fill_eur, 2), round(fee, 2), order["reason"]
            ])

    book["pending_orders"] = still_pending


def queue_order(book, side, ticker, qty, signal_date, reason, budget_eur=None, set_cooldown=False):
    for o in book["pending_orders"]:
        if o["side"] == side and o["ticker"] == ticker:
            return
    order = {
        "side": side,
        "ticker": ticker,
        "qty": qty,
        "signal_date": signal_date,
        "reason": reason,
        "set_cooldown": set_cooldown,
    }
    if budget_eur is not None:
        order["budget_eur"] = round(float(budget_eur), 2)
    book["pending_orders"].append(order)


# ==========================================
# PHASE 3: END-OF-DAY STRATEGY SIGNALS
# ==========================================
def run_strategy_a_signals(risky, market, eurusd_close, session_date):
    # Tick down cooldowns once per session
    for t in list(risky["cooldown"].keys()):
        risky["cooldown"][t] -= 1
        if risky["cooldown"][t] <= 0:
            del risky["cooldown"][t]

    # Day 0 initialization: queue liquidation of slow/defensive positions
    if not risky["initialized"]:
        for t in ["VLN", "RUI.PA", "EXH9.DE", "EXH1.DE"]:
            if risky["positions"].get(t, 0) > 0:
                queue_order(risky, "SELL", t, "ALL", session_date, "Day0_Risky_Reset")
        if "SPCX" in risky["positions"] and "SPCX" in market:
            px = to_eur("SPCX", market["SPCX"]["close"], eurusd_close)
            risky["entry_px"]["SPCX"] = px
            risky["peak_px"]["SPCX"] = px
        risky["initialized"] = True
        return

    # 1. Check ATR trailing stops & trend breakdowns on held positions
    pending_sells = {o["ticker"] for o in risky["pending_orders"] if o["side"] == "SELL"}
    for t in list(risky["positions"].keys()):
        if t not in market or t in pending_sells:
            continue
        bar = market[t]
        cur_eur = to_eur(t, bar["close"], eurusd_close)
        peak = max(risky["peak_px"].get(t, cur_eur), cur_eur)
        risky["peak_px"][t] = peak

        stop_pct = min(max(2.5 * bar["atr_pct"], 0.06), 0.18)
        if cur_eur <= peak * (1.0 - stop_pct):
            queue_order(
                risky, "SELL", t, "ALL", session_date,
                f"ATR_TrailStop_-{stop_pct*100:.1f}%", set_cooldown=True
            )
            pending_sells.add(t)
        elif bar["close"] < bar["sma20"] and bar["mom20"] < 0:
            queue_order(
                risky, "SELL", t, "ALL", session_date,
                "TrendBreak_BelowSMA20", set_cooldown=True
            )
            pending_sells.add(t)

    # 2. Check unbiased multi-sector momentum entries
    pending_buys = [o for o in risky["pending_orders"] if o["side"] == "BUY"]
    active_count = len([t for t in risky["positions"] if t not in pending_sells]) + len(pending_buys)
    slots_open = MAX_RISKY_SLOTS - active_count
    reserved_cash = sum(float(o.get("budget_eur", 0.0)) for o in pending_buys)
    free_cash = risky["cash_eur"] - reserved_cash

    if slots_open <= 0 or free_cash < MIN_ORDER_EUR:
        return

    held_or_pending = set(risky["positions"].keys()) | {o["ticker"] for o in pending_buys}
    candidates = []
    for t in RISKY_UNIVERSE:
        if t not in market or t in held_or_pending or t in risky["cooldown"]:
            continue
        bar = market[t]
        if bar["close"] > bar["sma20"] and bar["mom20"] > 0.02:
            score = bar["mom20"] / bar["vol20"]
            candidates.append((score, t, bar["mom20"]))

    candidates.sort(reverse=True)
    if not candidates:
        return

    if slots_open >= 2 and len(candidates) >= 2 and free_cash >= 2 * MIN_ORDER_EUR:
        per_slot = free_cash / 2.0
        for score, t, mom in candidates[:2]:
            queue_order(
                risky, "BUY", t, "MAX", session_date,
                f"MomScore_{score:.2f}_({mom*100:.1f}%)", budget_eur=per_slot
            )
    else:
        score, t, mom = candidates[0]
        queue_order(
            risky, "BUY", t, "MAX", session_date,
            f"MomScore_{score:.2f}_({mom*100:.1f}%)", budget_eur=free_cash
        )


def run_strategy_b_signals(medium, market, eurusd_close, session_date):
    # Day 0 initialization: Trade Plan #1 rebalance
    if not medium["initialized"]:
        if medium["positions"].get("VLN", 0) > 0:
            queue_order(medium, "SELL", "VLN", "ALL", session_date, "Day0_Core_ExitVLN")
        if medium["positions"].get("RUI.PA", 0) > 0:
            queue_order(medium, "SELL", "RUI.PA", "ALL", session_date, "Day0_Core_ExitRUI")
        if medium["positions"].get("EXH1.DE", 0) >= 3:
            queue_order(medium, "SELL", "EXH1.DE", 3, session_date, "Day0_Core_TrimEXH1")
        medium["initialized"] = True
        return

    med_eq = portfolio_equity_eur(medium, market, eurusd_close)

    # Rule 1: Trim SPCX if weight > 30% and price > $185
    if "SPCX" in medium["positions"] and "SPCX" in market:
        spcx_val = medium["positions"]["SPCX"] * to_eur("SPCX", market["SPCX"]["close"], eurusd_close)
        if spcx_val / med_eq > 0.30 and market["SPCX"]["close"] > 185 and medium["positions"]["SPCX"] >= 2:
            queue_order(medium, "SELL", "SPCX", 1, session_date, "Trim_SPCX_30%Cap")

    # Rule 2: Opportunistic dip rebalance if VUAA.DE drops 12%+ from 60d high
    if "VUAA.DE" in market and "EXH9.DE" in medium["positions"] and "EXH9.DE" in market:
        vuaa_bar = market["VUAA.DE"]
        exh9_val = medium["positions"]["EXH9.DE"] * market["EXH9.DE"]["close"]
        if vuaa_bar["close"] <= vuaa_bar["high60"] * 0.88 and exh9_val / med_eq > 0.22 and medium["positions"]["EXH9.DE"] >= 2:
            queue_order(medium, "SELL", "EXH9.DE", 1, session_date, "DipRebalance_TrimEXH9")

    # Rule 3: Deploy cash into VUAA.DE once 1 full share + fee/slippage buffer is affordable
    pending_buys = [o for o in medium["pending_orders"] if o["side"] == "BUY"]
    reserved_cash = sum(float(o.get("budget_eur", 0.0)) for o in pending_buys)
    free_cash = medium["cash_eur"] - reserved_cash

    if "VUAA.DE" in market:
        vuaa_est = market["VUAA.DE"]["close"] * (1.0 + SLIPPAGE) + 5.0
        if free_cash >= vuaa_est:
            queue_order(
                medium, "BUY", "VUAA.DE", "MAX", session_date,
                "Core_DeployCash", budget_eur=free_cash
            )


# ==========================================
# PHASE 4: REPORTING & MAIN LOOP
# ==========================================
def write_markdown_report(state, market, eurusd_close, session_date):
    start_eq = state["start_equity_eur"]
    rows = []
    for key, label in [
        ("actual", "Actual Freedom24 (Control)"),
        ("risky", "Strategy A: Apex Sprint (High Risk)"),
        ("medium", "Strategy B: Steady Core (3-5 Yr)"),
    ]:
        b = state[key]
        eq = portfolio_equity_eur(b, market, eurusd_close)
        ret = ((eq / start_eq) - 1.0) * 100.0
        rows.append((key, label, eq, ret, b["fees_eur"], b["dividends_eur"], b["cash_eur"]))

    actual_eq = rows[0][2]
    lines = [
        "# Freedom24 Autonomous Paper-Trading Dashboard",
        "",
        f"**Last Market Session:** `{session_date}` | **EUR/USD:** `{eurusd_close:.4f}` | **Start Date:** `{state['start_date']}` (`€{start_eq:.2f}`)",
        "",
        "## Scoreboard (Net of Fees, Slippage & Dividend Tax)",
        "",
        "| Portfolio | Equity (EUR) | Total Return | vs. Actual | Fees Paid | Dividends | Cash (EUR) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, label, eq, ret, fees, divs, cash in rows:
        vs_act = ((eq / actual_eq) - 1.0) * 100.0
        lines.append(
            f"| **{label}** | €{eq:.2f} | {ret:+.2f}% | {vs_act:+.2f}% | €{fees:.2f} | €{divs:.2f} | €{cash:.2f} |"
        )

    lines.extend(["", "## Current Holdings & Queued T+1 Orders", ""])
    for key, label in [
        ("actual", "Actual Freedom24 (Control)"),
        ("risky", "Strategy A: Apex Sprint"),
        ("medium", "Strategy B: Steady Core"),
    ]:
        b = state[key]
        pos_str = ", ".join(f"`{t}`: {q}" for t, q in sorted(b["positions"].items())) or "100% Cash"
        lines.append(f"- **{label}:** {pos_str} (Cash: €{b['cash_eur']:.2f})")
        if b["pending_orders"]:
            pend_str = "; ".join(
                f"{o['side']} {o['qty']} `{o['ticker']}` ({o['reason']})" for o in b["pending_orders"]
            )
            lines.append(f"  - *Queued for Next Open:* {pend_str}")

    if os.path.exists(TRADES_LOG):
        tdf = pd.read_csv(TRADES_LOG).tail(10)
        if not tdf.empty:
            lines.extend([
                "", "## Last 10 Executed Fills & Dividends", "",
                "| Date | Strategy | Side | Ticker | Qty | Fill (EUR) | Fee (EUR) | Reason |",
                "| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :--- |",
            ])
            for _, r in tdf.iterrows():
                lines.append(
                    f"| {r['Date']} | {r['Strategy']} | {r['Side']} | `{r['Ticker']}` | {r['Qty']} | €{r['Fill_Px_EUR']:.2f} | €{r['Fee_EUR']:.2f} | {r['Reason']} |"
                )

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def run_day():
    state = json.load(open(STATE_FILE, encoding="utf-8")) if os.path.exists(STATE_FILE) else initial_state()
    market, eurusd_open, eurusd_close, session_date = fetch_market_data()

    # Prevent duplicate runs on the same market day
    if state["last_run_date"] == session_date:
        print(f"Already processed market session {session_date}. Nothing to update.")
        return

    if state["start_date"] is None:
        state["start_date"] = session_date
        state["start_equity_eur"] = round(portfolio_equity_eur(state["actual"], market, eurusd_close), 2)

    trades_buffer = []

    # 1. Credit ex-date dividends for all 3 portfolios
    for name in ["actual", "risky", "medium"]:
        credit_dividends(name, state[name], market, eurusd_close, trades_buffer)

    # 2. Fill yesterday's queued T+1 orders at today's official Open
    fill_pending_orders("Strategy_A", state["risky"], market, eurusd_open, trades_buffer)
    fill_pending_orders("Strategy_B", state["medium"], market, eurusd_open, trades_buffer)

    # 3. Generate end-of-day signals for tomorrow's Open
    run_strategy_a_signals(state["risky"], market, eurusd_close, session_date)
    run_strategy_b_signals(state["medium"], market, eurusd_close, session_date)

    state["last_run_date"] = session_date

    # 4. Save state, append logs, and refresh dashboard
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

    if trades_buffer:
        write_t_header = not os.path.exists(TRADES_LOG)
        with open(TRADES_LOG, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if write_t_header:
                w.writerow(["Date", "Strategy", "Side", "Ticker", "Qty", "Raw_Open", "Fill_Px_EUR", "Fee_EUR", "Reason"])
            w.writerows(trades_buffer)

    a_eq = round(portfolio_equity_eur(state["actual"], market, eurusd_close), 2)
    r_eq = round(portfolio_equity_eur(state["risky"], market, eurusd_close), 2)
    m_eq = round(portfolio_equity_eur(state["medium"], market, eurusd_close), 2)
    r_vs_a = round(((r_eq / a_eq) - 1.0) * 100.0, 2)
    m_vs_a = round(((m_eq / a_eq) - 1.0) * 100.0, 2)
    leader = max([("Actual", a_eq), ("Strategy_A", r_eq), ("Strategy_B", m_eq)], key=lambda x: x[1])[0]

    write_d_header = not os.path.exists(DAILY_LOG)
    with open(DAILY_LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if write_d_header:
            w.writerow([
                "Date", "Actual_EUR", "Risky_EUR", "Risky_Fees",
                "Medium_EUR", "Medium_Fees", "Risky_vs_Actual_%", "Medium_vs_Actual_%", "Leader"
            ])
        w.writerow([
            session_date, a_eq, r_eq, round(state["risky"]["fees_eur"], 2),
            m_eq, round(state["medium"]["fees_eur"], 2), r_vs_a, m_vs_a, leader
        ])

    write_markdown_report(state, market, eurusd_close, session_date)

    print(f"\n=== Updated for {session_date} (EUR/USD: {eurusd_close:.4f}) ===")
    print(f"Actual Control : €{a_eq:.2f}")
    print(f"Strategy A     : €{r_eq:.2f} ({r_vs_a:+.2f}% vs Actual | Fees: €{state['risky']['fees_eur']:.2f})")
    print(f"Strategy B     : €{m_eq:.2f} ({m_vs_a:+.2f}% vs Actual | Fees: €{state['medium']['fees_eur']:.2f})")
    print(f"Leader         : {leader} | Queued A: {len(state['risky']['pending_orders'])} | Queued B: {len(state['medium']['pending_orders'])}")


if __name__ == "__main__":
    run_day()