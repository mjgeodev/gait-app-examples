#!/usr/bin/env python
"""
Simplified import check that avoids the bulk import issue on Windows.
This version imports gait and checks the version without triggering all lazy loads at once.
"""

import gait

if __name__ == "__main__":
    print(f"gait version: {gait.__version__}")
    print("Import successful!")
