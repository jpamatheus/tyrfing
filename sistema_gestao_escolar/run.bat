@echo off
if not "%1"=="min" start /min cmd /c "%0" min & exit
echo Iniciando Sistema de Gestao Escolar...
cd /d "%~dp0"
python main.py