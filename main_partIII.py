"""Part III (unbounded and finite report domains, lexicographic frontier): entry point.

Usage (Python 3.13, from this folder):
    python main_partIII.py test                     unit tests of part3.py (24 tests; --real DIR adds real data)
    python main_partIII.py e56 [args of run_e56.py] E5 (cap on the report) and E6 (finite menus): pool sizes
    python main_partIII.py postbid [args]           post-bid of E5/E6 (Python 3.7 + CPLEX 12.10, see README)
    python main_partIII.py tables [args]            build results/tables.tex, tables.md, AUDIT.md

Everything after the sub-command is passed unchanged to the script in src/.
E5/E6 need the manifests of Part II (src/make_manifests.py) and the pools R of the paper.
"""
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'src'
COMMANDS = {
    'test': 'test_part3.py',
    'e56': 'run_e56.py',
    'postbid': 'run_postbid.py',
    'tables': 'make_tables.py',
}

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    sys.exit(subprocess.call([sys.executable, COMMANDS[sys.argv[1]]] + sys.argv[2:], cwd=str(SRC)))
