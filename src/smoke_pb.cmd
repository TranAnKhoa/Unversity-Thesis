@echo off
set PYTHONDONTWRITEBYTECODE=1
set PKG=C:\Users\pc-3\sec4\extra_runs_20261203\results
set HICA_REPO=%PKG%\common\code\repo
set HICA_WORK=%PKG%\common\code\work
set EXPANDED_CODE=%PKG%\common\code\workers
set CPLEX_PYTHON_PATH=C:\Program Files\IBM\ILOG\CPLEX_Studio1210\cplex\python\3.7\x64_win64
cd /d C:\Users\pc-3\part2_part3
C:\lz_dummy 2>nul
C:\Users\pc-3\lz_run\venv\Scripts\python.exe make_manifests.py postbid manifest.json --e1out out --out pb_manifest_smoke.json > smoke_pb.log 2>&1
C:\KhoanDat\hica37\python.exe -u run_postbid.py --manifest pb_manifest_smoke.json --out out_smoke --workers 1 --keys m20_n40_a0.9_r00 --max-profiles 2 >> smoke_pb.log 2>&1
