import csv
from datetime import datetime
from pathlib import Path
from typing import Any


class TradeJournal:
    def __init__(self, path: str = "trade_journal.csv") -> None:
        self.path = Path(path)
        self._ensure_header()

    def _ensure_header(self) -> None:
        if self.path.exists():
            return
        with self.path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "timestamp",
                    "symbol",
                    "side",
                    "qty",
                    "price",
                    "order_id",
                    "perm_id",
                    "exec_id",
                ]
            )

    def record_fill(self, fill: Any) -> None:
        execution = fill.execution
        contract = fill.contract
        side = execution.side
        qty = execution.shares
        price = execution.price
        with self.path.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    datetime.now().isoformat(timespec="seconds"),
                    contract.symbol,
                    side,
                    qty,
                    price,
                    execution.orderId,
                    execution.permId,
                    execution.execId,
                ]
            )
