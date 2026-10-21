#!/usr/bin/env python3
"""Source CLI compatibility entry point for the shared app diagnostic digest."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"app"))
from json_digest import main, short, summarise
if __name__=="__main__":
    raise SystemExit(main())
