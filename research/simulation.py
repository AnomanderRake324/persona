"""Compatibility entry point for the shared research core."""

from app.psychometrics.research.simulation import main, simulate, synthetic_bank

__all__ = ["main", "simulate", "synthetic_bank"]

if __name__ == "__main__":
    main()
