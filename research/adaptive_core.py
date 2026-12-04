"""Compatibility entry point for the shared research core."""

from app.psychometrics.research.adaptive_core import (
    STRATEGIES,
    Pool,
    generate_rows,
    legacy,
)

__all__ = ["STRATEGIES", "Pool", "generate_rows", "legacy"]
