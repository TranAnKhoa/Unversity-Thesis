"""Part I (one private parameter b): entry point.

Part I is the paper itself: its code (hica/, Algorithm A locked to C6) and results live in the Q1 repo,
so they are NOT copied here. This file only finds and runs the reproduce.py of a Part I table there.

Usage:
    python main_partI.py list                       list the tables that can be reproduced
    python main_partI.py Table4_pool_postbid        run results/<name>/reproduce.py of the Q1 repo
Set Q1_REPO if the repo is not at K:\\Data Science\\Q1 Research.
Note: the reproduce.py scripts of the paper need Python 3.7 + CPLEX 12.10 (see the README of each table).
"""
import os
import subprocess
import sys
from pathlib import Path

Q1 = Path(os.environ.get('Q1_REPO', r'K:\Data Science\Q1 Research'))
RES = Q1 / 'results'

if __name__ == '__main__':
    tables = sorted(p.parent.name for p in RES.glob('*/reproduce.py'))
    if len(sys.argv) < 2 or sys.argv[1] == 'list' or sys.argv[1] not in tables:
        print(__doc__)
        print('Available:', ', '.join(tables) if tables else '(Q1 repo not found at %s)' % Q1)
        sys.exit(0 if len(sys.argv) > 1 and sys.argv[1] == 'list' else 2)
    script = RES / sys.argv[1] / 'reproduce.py'
    sys.exit(subprocess.call([sys.executable, str(script)] + sys.argv[2:], cwd=str(script.parent)))
