"""Entry point for running AgentGuard as a module."""

from .cli import main
import sys

if __name__ == "__main__":
    sys.exit(main())