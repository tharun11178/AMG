"""Synthetic raw material master data generator."""

from typing import Any, Dict, List

# Simulated material catalog reconciling Phase 1 product materials and Phase 3 additions.
BASE_MATERIALS: List[Dict[str, Any]] = [
    {
        "material_id": "MAT001",
        "material_name": "Aluminum",
        "material_type": "Metal",
        "hardness": 70.0,
        "density": 2.70,
        "unit_cost": 250.0,
        "unit": "kg",
    },
    {
        "material_id": "MAT002",
        "material_name": "Mild Steel",
        "material_type": "Metal",
        "hardness": 125.0,
        "density": 7.85,
        "unit_cost": 140.0,
        "unit": "kg",
    },
    {
        "material_id": "MAT003",
        "material_name": "Carbon Steel",
        "material_type": "Metal",
        "hardness": 180.0,
        "density": 7.85,
        "unit_cost": 180.0,
        "unit": "kg",
    },
    {
        "material_id": "MAT004",
        "material_name": "Alloy Steel",
        "material_type": "Metal",
        "hardness": 240.0,
        "density": 7.85,
        "unit_cost": 310.0,
        "unit": "kg",
    },
    {
        "material_id": "MAT005",
        "material_name": "Cast Iron",
        "material_type": "Metal",
        "hardness": 210.0,
        "density": 7.20,
        "unit_cost": 160.0,
        "unit": "kg",
    },
    {
        "material_id": "MAT006",
        "material_name": "Stainless Steel",
        "material_type": "Metal",
        "hardness": 220.0,
        "density": 7.90,
        "unit_cost": 360.0,
        "unit": "kg",
    },
    {
        "material_id": "MAT007",
        "material_name": "Brass",
        "material_type": "Metal",
        "hardness": 95.0,
        "density": 8.50,
        "unit_cost": 420.0,
        "unit": "kg",
    },
]


def generate_materials() -> List[Dict[str, Any]]:
    """Return simulated materials records matching Phase 3 schema."""
    return [dict(row) for row in BASE_MATERIALS]
