@echo off
cd /d C:\Users\pc-3\part2_part3
set PY=C:\Users\pc-3\lz_run\venv\Scripts\python.exe
%PY% test_frontier2d.py > test_synthetic.log 2>&1
%PY% run_e1.py --manifest manifest.json --out out --workers 24 > e1.log 2>&1
