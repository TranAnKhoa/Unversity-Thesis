@echo off
cd /d C:\Users\pc-3\part2_part3
C:\Users\pc-3\lz_run\venv\Scripts\python.exe run_e56.py --manifest manifest.json --out out_smoke --workers 6 --keys m40_n40_a0.9_r00 > smoke_e56.log 2>&1
