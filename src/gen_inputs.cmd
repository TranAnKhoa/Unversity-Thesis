@echo off
set PYTHONDONTWRITEBYTECODE=1
set PKG=C:\Users\pc-3\sec4\extra_runs_20261203\results
set HICA_REPO=%PKG%\common\code\repo
set HICA_WORK=%PKG%\common\code\work
set EXPANDED_CODE=%PKG%\common\code\workers
set EXTRA_CODE=%PKG%\extra_code
set INPUTS_DIR=%PKG%\common\inputs\synthetic
set CPLEX_PYTHON_PATH=C:\Program Files\IBM\ILOG\CPLEX_Studio1210\cplex\python\3.7\x64_win64
cd /d C:\Users\pc-3\part2_part3
C:\KhoanDat\hica37\python.exe -u gen_inputs.py run3 gen > gen_run3.log 2>&1
C:\KhoanDat\hica37\python.exe -u gen_inputs.py rmiss gen > gen_rmiss.log 2>&1
