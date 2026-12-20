"""Part II (two private parameters a, b): entry point.

Usage (Python 3.13, from this folder):
    python main_partII.py test                      unit tests of frontier2d.py (+ real data if --real DIR)
    python main_partII.py e1  [args of run_e1.py]   E1: pool sizes, LP cost, certificates
    python main_partII.py check-dom [args]          check of Prop. p2-dom (no dominated route)
    python main_partII.py recheck [args]            exact (Fraction) re-check of certificates
    python main_partII.py certs [args]              export certificates
    python main_partII.py postbid [args]            E2-E4 post-bid (Python 3.7 + CPLEX 12.10, see README)
    python main_partII.py tables [args]             build results/tables.tex, tables.md, AUDIT.md

Everything after the sub-command is passed unchanged to the script in src/.
The full experiment (E1-E6 in order, on ws3) is src/chain.py and src/chain2.py.
"""
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'src'
COMMANDS = {
    'test': 'test_frontier2d.py',
    'e1': 'run_e1.py',
    'check-dom': 'check_p2_dom.py',
    'recheck': 'recheck_certs.py',
    'certs': 'export_certs.py',
    'postbid': 'run_postbid.py',
    'tables': 'make_tables.py',
}

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    sys.exit(subprocess.call([sys.executable, COMMANDS[sys.argv[1]]] + sys.argv[2:], cwd=str(SRC)))
