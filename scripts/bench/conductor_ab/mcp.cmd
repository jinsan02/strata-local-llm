@echo off
set /p STRATA_API_KEY=<C:\strata-lab\.secrets\strata-api-key.txt
set PYTHONIOENCODING=utf-8
C:\ProgramData\anaconda3\envs\strata_local_llm\python.exe C:\strata-wt\p1b\scripts\worker\mcp_server.py
