from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from broker_ib import IBBroker
from journal import TradeJournal
from logger import AppLogger
from state import AppState, ContractInput
from validators import parse_int, parse_optional_float, required_text


class TradingApp:
    REFRESH_MS = 1000

    def __init__(self) -> None:
        self.state = AppState()
        self.root = tk.Tk()
        self.root.title("IB Paper Trading Desktop")
        self.logger = AppLogger(self._append_log)
        self.journal = TradeJournal()
        self.broker = IBBroker(log=self.logger.log, on_fill=self.journal.record_fill)

        self.vars: dict[str, tk.StringVar] = {}
        self._build_ui()
        self._refresh_ui()

    def run(self) -> None:
        self.root.mainloop()

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=10)
        container.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        fields = [
            ("Host", "host", self.state.connection.host),
            ("Port", "port", str(self.state.connection.port)),
            ("Client ID", "client_id", str(self.state.connection.client_id)),
            ("Symbol", "symbol", self.state.contract_input.symbol),
            ("Sec Type", "sec_type", self.state.contract_input.sec_type),
            ("Exchange", "exchange", self.state.contract_input.exchange),
            ("Currency", "currency", self.state.contract_input.currency),
            ("Expiry", "expiry", self.state.contract_input.expiry),
            ("Quantity", "quantity", str(self.state.quantity)),
            ("Limit Price", "limit_price", ""),
        ]

        for i, (label, key, value) in enumerate(fields):
            ttk.Label(container, text=label).grid(row=i, column=0, sticky="w", padx=4, pady=2)
            var = tk.StringVar(value=value)
            self.vars[key] = var
            ttk.Entry(container, textvariable=var, width=16).grid(row=i, column=1, sticky="ew", padx=4, pady=2)

        button_frame = ttk.Frame(container)
        button_frame.grid(row=0, column=2, rowspan=10, sticky="ns", padx=8)

        self.buttons: dict[str, ttk.Button] = {}
        self._mk_btn(button_frame, "connect", "Connect", self.connect, 0)
        self._mk_btn(button_frame, "disconnect", "Disconnect", self.disconnect, 1)
        self._mk_btn(button_frame, "load", "Load Contract", self.load_contract, 2)
        self._mk_btn(button_frame, "buy_mkt", "Buy Market", lambda: self.place_market("BUY"), 3)
        self._mk_btn(button_frame, "sell_mkt", "Sell Market", lambda: self.place_market("SELL"), 4)
        self._mk_btn(button_frame, "buy_lmt", "Buy Limit", lambda: self.place_limit("BUY"), 5)
        self._mk_btn(button_frame, "sell_lmt", "Sell Limit", lambda: self.place_limit("SELL"), 6)
        self._mk_btn(button_frame, "flatten", "Flatten", self.flatten, 7)
        self._mk_btn(button_frame, "cancel", "Cancel All", self.cancel_all, 8)
        self._mk_btn(button_frame, "kill", "Kill Switch", self.kill_switch, 9)

        status_frame = ttk.LabelFrame(container, text="Status", padding=8)
        status_frame.grid(row=10, column=0, columnspan=3, sticky="ew", pady=(8, 0))

        self.status_vars: dict[str, tk.StringVar] = {}
        status_fields = [
            ("Connection", "connection_status"),
            ("Mode", "mode"),
            ("Last Price", "last_price"),
            ("Bid/Ask", "bid_ask"),
            ("Position", "position"),
            ("Avg Cost", "avg_cost"),
            ("Account Cash", "account_cash"),
            ("Unrealized PnL", "unrealized_pnl"),
            ("Realized PnL", "realized_pnl"),
        ]

        for idx, (label, key) in enumerate(status_fields):
            ttk.Label(status_frame, text=label).grid(row=idx // 3, column=(idx % 3) * 2, sticky="w", padx=4, pady=2)
            var = tk.StringVar(value="-")
            self.status_vars[key] = var
            ttk.Label(status_frame, textvariable=var, width=18).grid(
                row=idx // 3,
                column=(idx % 3) * 2 + 1,
                sticky="w",
                padx=4,
                pady=2,
            )

        log_frame = ttk.LabelFrame(container, text="Log", padding=4)
        log_frame.grid(row=11, column=0, columnspan=3, sticky="nsew", pady=(8, 0))
        container.rowconfigure(11, weight=1)
        container.columnconfigure(1, weight=1)

        self.log_text = tk.Text(log_frame, height=12, wrap="word", state="disabled")
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        self.log_text.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

    def _mk_btn(self, parent, key, text, command, row):
        btn = ttk.Button(parent, text=text, command=command)
        btn.grid(row=row, column=0, sticky="ew", pady=2)
        self.buttons[key] = btn

    def connect(self) -> None:
        try:
            host = required_text("Host", self.vars["host"].get())
            port = parse_int("Port", self.vars["port"].get(), minimum=1)
            client_id = parse_int("Client ID", self.vars["client_id"].get(), minimum=0)
        except ValueError as exc:
            self.logger.log(str(exc))
            return

        if self.broker.connect(host, port, client_id):
            self.state.connected = True
            self.state.connection.host = host
            self.state.connection.port = port
            self.state.connection.client_id = client_id

    def disconnect(self) -> None:
        self.broker.disconnect()
        self.state.connected = False
        self.state.contract_loaded = False

    def load_contract(self) -> None:
        if not self.state.connected:
            self.logger.log("Connect first.")
            return
        try:
            contract = ContractInput(
                symbol=required_text("Symbol", self.vars["symbol"].get()),
                sec_type=required_text("Sec Type", self.vars["sec_type"].get()),
                exchange=required_text("Exchange", self.vars["exchange"].get()),
                currency=required_text("Currency", self.vars["currency"].get()),
                expiry=self.vars["expiry"].get().strip(),
            )
        except ValueError as exc:
            self.logger.log(str(exc))
            return

        if self.broker.load_contract(contract):
            self.state.contract_loaded = True
            self.state.contract_input = contract

    def place_market(self, action: str) -> None:
        if not self._trading_enabled():
            return
        qty = self._read_quantity()
        if qty is None:
            return
        self.broker.place_market(action, qty)

    def place_limit(self, action: str) -> None:
        if not self._trading_enabled():
            return
        qty = self._read_quantity()
        if qty is None:
            return
        try:
            limit_price = parse_optional_float("Limit Price", self.vars["limit_price"].get())
            if limit_price is None:
                raise ValueError("Limit Price is required for limit orders")
        except ValueError as exc:
            self.logger.log(str(exc))
            return
        self.broker.place_limit(action, qty, limit_price)

    def flatten(self) -> None:
        if not self._trading_enabled():
            return
        self.broker.flatten()

    def cancel_all(self) -> None:
        if not self.state.connected:
            return
        self.broker.cancel_all()

    def kill_switch(self) -> None:
        if not self.state.connected:
            self.logger.log("Kill switch ignored: not connected.")
            return
        self.logger.log("KILL SWITCH ACTIVATED")
        self.broker.cancel_all()
        try:
            if self.state.contract_loaded:
                self.broker.flatten()
        except Exception as exc:
            self.logger.log(f"Flatten during kill switch failed: {exc}")
        self.state.emergency_stopped = True
        self.logger.log("Trading controls disabled. Restart app to re-enable.")

    def _trading_enabled(self) -> bool:
        if self.state.emergency_stopped:
            self.logger.log("Trading disabled by kill switch.")
            return False
        if not self.state.connected:
            self.logger.log("Not connected.")
            return False
        if not self.state.contract_loaded:
            self.logger.log("Load contract first.")
            return False
        return True

    def _read_quantity(self):
        try:
            qty = parse_int("Quantity", self.vars["quantity"].get(), minimum=1)
            self.state.quantity = qty
            return qty
        except ValueError as exc:
            self.logger.log(str(exc))
            return None

    def _refresh_ui(self) -> None:
        self.broker.pump()
        if self.state.connected:
            self.state.metrics = self.broker.metrics()

        self.status_vars["connection_status"].set("Connected" if self.state.connected else "Disconnected")
        self.status_vars["mode"].set("PAPER ONLY")
        self.status_vars["last_price"].set(self.state.metrics.last_price)
        self.status_vars["bid_ask"].set(self.state.metrics.bid_ask)
        self.status_vars["position"].set(self.state.metrics.position)
        self.status_vars["avg_cost"].set(self.state.metrics.avg_cost)
        self.status_vars["account_cash"].set(self.state.metrics.account_cash)
        self.status_vars["unrealized_pnl"].set(self.state.metrics.unrealized_pnl)
        self.status_vars["realized_pnl"].set(self.state.metrics.realized_pnl)

        can_trade = self.state.connected and self.state.contract_loaded and not self.state.emergency_stopped
        for key in ("buy_mkt", "sell_mkt", "buy_lmt", "sell_lmt", "flatten", "cancel", "kill"):
            self.buttons[key]["state"] = "normal" if can_trade else "disabled"

        self.buttons["connect"]["state"] = "disabled" if self.state.connected else "normal"
        self.buttons["disconnect"]["state"] = "normal" if self.state.connected else "disabled"
        self.buttons["load"]["state"] = "normal" if self.state.connected and not self.state.emergency_stopped else "disabled"

        self.root.after(self.REFRESH_MS, self._refresh_ui)

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")
