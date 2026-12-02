"""Coordinator for generating all five master data tables."""

import random
from typing import Any, Dict, List

from src.data_generation.config import GeneratorConfig
from src.data_generation.machines import generate_machines
from src.data_generation.materials import generate_materials
from src.data_generation.processes import generate_processes
from src.data_generation.products import generate_products
from src.data_generation.tools import generate_tools


def generate_master_data(
    config: GeneratorConfig,
    rng: random.Random,
) -> Dict[str, List[Dict[str, Any]]]:
    """Generate machines, materials, processes, tools, and products tables."""
    machines = generate_machines(config.num_machines, rng)
    materials = generate_materials()
    processes = generate_processes()
    tools = generate_tools(rng)
    products = generate_products(config.num_products, materials, rng)

    return {
        "machines": machines,
        "materials": materials,
        "processes": processes,
        "tools": tools,
        "products": products,
    }
