@echo off
set M=C:\strata-ab\m\%1
if exist %M% rmdir /s /q %M%
git clone -q --no-checkout C:\strata-lab\work\x4\bundles\packaging.bundle %M% || exit /b 1
git -C %M% config core.autocrlf false
git -C %M% checkout -q -B ab 6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc || exit /b 1
echo prep ok %M%
