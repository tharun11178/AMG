"""Synthetic product catalog master data generator."""

import random
from typing import Any, Dict, List

# Core 5 products matching Phase 1 & Phase 3.
BASE_PRODUCTS: List[Dict[str, Any]] = [
    {
        "product_id": "PRD001",
        "product_name": "Shaft",
        "material_id": "MAT003",
        "complexity": 3,
        "weight_kg": 2.5,
        "description": "Cylindrical power-transmission shaft requiring turning, drilling, and grinding.",
    },
    {
        "product_id": "PRD002",
        "product_name": "Bracket",
        "material_id": "MAT001",
        "complexity": 2,
        "weight_kg": 1.2,
        "description": "Structural mounting bracket with milled faces and fastener holes.",
    },
    {
        "product_id": "PRD003",
        "product_name": "Gear",
        "material_id": "MAT004",
        "complexity": 5,
        "weight_kg": 3.1,
        "description": "Precision mechanical gear requiring turning, drilling, milling, and grinding.",
    },
    {
        "product_id": "PRD004",
        "product_name": "Plate",
        "material_id": "MAT002",
        "complexity": 1,
        "weight_kg": 4.0,
        "description": "Flat mounting plate requiring face milling and hole drilling.",
    },
    {
        "product_id": "PRD005",
        "product_name": "Housing",
        "material_id": "MAT005",
        "complexity": 4,
        "weight_kg": 6.5,
        "description": "Complex cast enclosure requiring multi-face milling, turning, drilling, and grinding.",
    },
]

_EXTRA_PRODUCT_ARCHETYPES: List[str] = [
    "Flange",
    "Bushing",
    "Coupling",
    "Spindle",
    "Manifold",
    "Hub",
    "Valve Body",
    "Bearing Cap",
    "Pulley",
    "Adapter Block",
    "Sleeve",
    "Pinion",
    "Cover",
    "Collar",
    "Support Arm",
]


def generate_products(
    num_products: int,
    materials: List[Dict[str, Any]],
    rng: random.Random,
) -> List[Dict[str, Any]]:
    """Generate products records matching Phase 3 schema."""
    rows: List[Dict[str, Any]] = [dict(row) for row in BASE_PRODUCTS[:num_products]]
    material_ids = [str(m["material_id"]) for m in materials]

    for idx in range(len(rows) + 1, num_products + 1):
        name = _EXTRA_PRODUCT_ARCHETYPES[(idx - 6) % len(_EXTRA_PRODUCT_ARCHETYPES)]
        material_id = rng.choice(material_ids)
        complexity = rng.randint(1, 5)
        weight = round(rng.uniform(0.8, 8.5), 2)
        rows.append(
            {
                "product_id": f"PRD{idx:03d}",
                "product_name": name,
                "material_id": material_id,
                "complexity": complexity,
                "weight_kg": weight,
                "description": f"Simulated industrial component ({name}) for scaled testing.",
            }
        )

    return rows
