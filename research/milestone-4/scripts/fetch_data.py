"""Fetch all empirical datasets (US FRED/ALFRED/SPF + 6-country BIS/ECB/FRED)."""
import sys
from pathlib import Path

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.data.fetch import fetch_all

if __name__ == "__main__":
    fetch_all(M4 / "data", include_intl=True, include_alfred=True)
