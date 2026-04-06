from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ContractInput:
    symbol: str = "AAPL"
    sec_type: str = "STK"
    exchange: str = "SMART"
    currency: str = "USD"
    expiry: str = ""


@dataclass
class ConnectionInput:
    host: str = "127.0.0.1"
    port: int = 7497  # TWS paper default
    client_id: int = 1


@dataclass
class Metrics:
    last_price: str = "-"
    bid_ask: str = "-"
    position: str = "0"
    avg_cost: str = "-"
    account_cash: str = "-"
    unrealized_pnl: str = "-"
    realized_pnl: str = "-"


@dataclass
class AppState:
    mode: str = "PAPER"
    connected: bool = False
    contract_loaded: bool = False
    emergency_stopped: bool = False
    connection: ConnectionInput = field(default_factory=ConnectionInput)
    contract_input: ContractInput = field(default_factory=ContractInput)
    quantity: int = 1
    limit_price: Optional[float] = None
    metrics: Metrics = field(default_factory=Metrics)
