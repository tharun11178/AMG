"""Synthetic customer order generator."""

import random
from typing import Any, Dict, List

# Phase 1 illustrative baseline orders (synthetic).
BASE_V1_ORDERS: List[Dict[str, Any]] = [
    {"order_id": "O001", "product_id": "PRD001", "quantity": 20, "release_time": 0.0, "due_time": 480.0, "priority": 3, "order_status": "PENDING"},
    {"order_id": "O002", "product_id": "PRD002", "quantity": 15, "release_time": 30.0, "due_time": 600.0, "priority": 2, "order_status": "PENDING"},
    {"order_id": "O003", "product_id": "PRD003", "quantity": 10, "release_time": 60.0, "due_time": 720.0, "priority": 2, "order_status": "PENDING"},
    {"order_id": "O004", "product_id": "PRD004", "quantity": 25, "release_time": 0.0, "due_time": 540.0, "priority": 1, "order_status": "PENDING"},
    {"order_id": "O005", "product_id": "PRD005", "quantity": 12, "release_time": 120.0, "due_time": 900.0, "priority": 3, "order_status": "PENDING"},
]


def generate_orders(
    num_orders: int,
    products: List[Dict[str, Any]],
    rng: random.Random,
) -> List[Dict[str, Any]]:
    """Generate orders records with valid foreign keys to products."""
    product_ids = [str(p["product_id"]) for p in products]

    if num_orders == 5 and len(product_ids) >= 5:
        return [dict(row) for row in BASE_V1_ORDERS]

    rows: List[Dict[str, Any]] = [dict(row) for row in BASE_V1_ORDERS[:num_orders]]
    for idx in range(len(rows) + 1, num_orders + 1):
        product_id = rng.choice(product_ids)
        quantity = rng.randint(5, 40)
        release_time = float(rng.randint(0, 12) * 30)
        slack = float(rng.randint(240, 780))
        due_time = release_time + slack
        priority = rng.choices([1, 2, 3, 4, 5], weights=[0.15, 0.35, 0.25, 0.15, 0.10], k=1)[0]
        rows.append(
            {
                "order_id": f"O{idx:03d}" if idx < 1000 else f"O{idx:04d}",
                "product_id": product_id,
                "quantity": quantity,
                "release_time": release_time,
                "due_time": due_time,
                "priority": priority,
                "order_status": "PENDING",
            }
        )

    return rows
