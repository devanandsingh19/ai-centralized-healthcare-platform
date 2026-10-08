#!/usr/bin/env python
"""
Root entrypoint wrapper for deterministic synthetic healthcare data generator.

Dispatches to backend/scripts/generate_demo_data.py
"""
import os
import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))
os.chdir(str(backend_dir))

from scripts.generate_demo_data import main

if __name__ == "__main__":
    main()
