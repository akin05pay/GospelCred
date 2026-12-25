"""Contratos para homologação futura, sem implementação financeira."""

from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class Request:
    customer: str
    organization: str
    key: str
    operation: Literal[
        "baas",
        "pix",
        "accounts",
        "cards",
        "acquiring",
        "open_finance",
        "fx",
        "reconciliation",
        "payments",
    ]
    authorization_ref: str


class Authorizer(Protocol):
    def authorize(self, request: Request) -> bool: ...


class BankingProvider(Protocol):
    def submit(self, request: Request) -> str: ...
    def status(
        self, reference: str
    ) -> Literal["PENDING", "CONFIRMED", "REJECTED", "UNKNOWN"]: ...
