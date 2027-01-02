# -*- coding: utf-8 -*-
"""AI PBR Studio — MCP Server, Code Mode SDK, CLI & DCC Bridge."""

from .pricing import PRICING_TABLE, estimate_batch_cost, estimate_single_cost
from .engine import AIPBRClient

__version__ = "1.0.0"

__all__ = [
    "AIPBRClient",
    "PRICING_TABLE",
    "__version__",
    "estimate_batch_cost",
    "estimate_single_cost",
]
