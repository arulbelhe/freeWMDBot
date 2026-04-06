from __future__ import annotations

from typing import Callable, Optional

from ib_insync import Contract, IB, LimitOrder, MarketOrder, Ticker, util

from state import ContractInput, Metrics


class IBBroker:
    def __init__(self, log: Callable[[str], None], on_fill: Callable[[object], None]) -> None:
        util.logToConsole(False)
        self.ib = IB()
        self.log = log
        self.on_fill = on_fill
        self.contract: Optional[Contract] = None
        self.ticker: Optional[Ticker] = None

    def connect(self, host: str, port: int, client_id: int) -> bool:
        if self.ib.isConnected():
            self.log("Already connected.")
            return True
        try:
            self.ib.connect(host, port, clientId=client_id, readonly=False, timeout=5)
            self.log(f"Connected to IB at {host}:{port} clientId={client_id}")
            if port in (7496, 4001):
                self.log("WARNING: This port is typically LIVE. Use paper ports (7497/4002).")
            return True
        except Exception as exc:  # pragma: no cover - network dependent
            self.log(f"Connect failed: {exc}")
            return False

    def disconnect(self) -> None:
        if self.ib.isConnected():
            self.ib.disconnect()
            self.log("Disconnected from IB.")
        self.contract = None
        self.ticker = None

    def load_contract(self, contract_input: ContractInput) -> bool:
        contract = Contract(
            symbol=contract_input.symbol,
            secType=contract_input.sec_type,
            exchange=contract_input.exchange,
            currency=contract_input.currency,
            lastTradeDateOrContractMonth=contract_input.expiry,
        )
        try:
            contracts = self.ib.qualifyContracts(contract)
            if not contracts:
                self.log("No matching contract found.")
                return False
            self.contract = contracts[0]
            self.ticker = self.ib.reqMktData(self.contract, "", False, False)
            self.log(
                f"Contract loaded: {self.contract.symbol} {self.contract.secType} "
                f"{self.contract.exchange}/{self.contract.currency}"
            )
            return True
        except Exception as exc:  # pragma: no cover - network dependent
            self.log(f"Contract load failed: {exc}")
            return False

    def place_market(self, action: str, qty: int):
        self._require_contract()
        order = MarketOrder(action, qty)
        return self._place_order(order)

    def place_limit(self, action: str, qty: int, limit_price: float):
        self._require_contract()
        order = LimitOrder(action, qty, limit_price)
        return self._place_order(order)

    def cancel_all(self) -> None:
        self.ib.reqGlobalCancel()
        self.log("Requested cancel-all.")

    def flatten(self, quantity: int | None = None) -> None:
        self._require_contract()
        position = self.current_position()
        if position == 0:
            self.log("No open position to flatten.")
            return
        qty = abs(position) if quantity is None else min(abs(position), abs(quantity))
        action = "SELL" if position > 0 else "BUY"
        order = MarketOrder(action, qty)
        self._place_order(order)
        self.log(f"Flatten order sent: {action} {qty}")

    def current_position(self) -> int:
        if not self.contract:
            return 0
        for pos in self.ib.positions():
            if pos.contract.conId == self.contract.conId:
                return int(pos.position)
        return 0

    def metrics(self) -> Metrics:
        m = Metrics()
        if self.ticker:
            if self.ticker.last:
                m.last_price = f"{self.ticker.last:.2f}"
            bid = self.ticker.bid
            ask = self.ticker.ask
            if bid is not None and ask is not None:
                m.bid_ask = f"{bid:.2f} / {ask:.2f}"

        if self.contract:
            for pos in self.ib.positions():
                if pos.contract.conId == self.contract.conId:
                    m.position = str(int(pos.position))
                    m.avg_cost = f"{pos.avgCost:.2f}"
                    break

        try:
            summary = {row.tag: row.value for row in self.ib.accountSummary()}
            m.account_cash = summary.get("TotalCashValue", "-")
            m.unrealized_pnl = summary.get("UnrealizedPnL", "-")
            m.realized_pnl = summary.get("RealizedPnL", "-")
        except Exception:
            pass
        return m

    def pump(self) -> None:
        if self.ib.isConnected():
            self.ib.sleep(0.0)

    def _place_order(self, order):
        trade = self.ib.placeOrder(self.contract, order)
        trade.fillEvent += self._on_fill
        self.log(f"Order sent: {order.action} {order.totalQuantity} {order.orderType}")
        return trade

    def _on_fill(self, trade, fill) -> None:
        self.log(
            f"Fill: {fill.execution.side} {fill.execution.shares} @ {fill.execution.price} "
            f"(execId={fill.execution.execId})"
        )
        self.on_fill(fill)

    def _require_contract(self) -> None:
        if not self.contract:
            raise RuntimeError("No contract loaded")
