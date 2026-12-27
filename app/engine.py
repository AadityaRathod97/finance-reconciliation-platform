"""Deterministic, auditable transaction reconciliation. Monetary values are integer cents."""
from dataclasses import dataclass
from collections import defaultdict
from typing import Iterable

@dataclass(frozen=True)
class Record:
    id: str
    reference: str
    currency: str
    cents: int

def reconcile(invoices: Iterable[Record], payments: Iterable[Record]) -> list[dict]:
    groups = defaultdict(list)
    seen = set()
    for p in payments:
        if p.id in seen:
            raise ValueError(f"Duplicate payment ID: {p.id}")
        if p.cents <= 0:
            raise ValueError("Payment must be positive")
        seen.add(p.id)
        groups[(p.reference.strip().upper(), p.currency)].append(p)
    results = []
    seen_refs = set()
    for invoice in invoices:
        key = (invoice.reference.strip().upper(), invoice.currency)
        if key in seen_refs or invoice.cents <= 0:
            raise ValueError("Invoice reference/currency must be unique and amount positive")
        seen_refs.add(key)
        matched = groups.pop(key, [])
        received = sum(p.cents for p in matched)
        variance = received - invoice.cents
        status = ("matched" if variance == 0 else "unpaid" if not matched else
                  "underpaid" if variance < 0 else "overpaid")
        results.append(dict(id=invoice.id,reference=invoice.reference,currency=invoice.currency,
                            expected=invoice.cents,received=received,variance=variance,status=status,
                            payment_ids=[p.id for p in matched]))
    for (reference, currency), items in sorted(groups.items()):
        received = sum(p.cents for p in items)
        results.append(dict(id="UNMATCHED:"+currency+":"+reference,reference=reference,currency=currency,
                            expected=0,received=received,variance=received,status="unmatched",
                            payment_ids=[p.id for p in items]))
    return results
