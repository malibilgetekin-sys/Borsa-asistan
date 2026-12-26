"""Compatibility imports for the existing diagnostic tools."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from ai_evidence import Record, resolve
