@echo off
title Democracia Simples - servidor local
cd /d "%~dp0"
echo Servidor rodando em http://localhost:8000 (so este computador acessa)
echo Deixe esta janela aberta enquanto usa o portal. Feche-a para parar.
start "" http://localhost:8000
py -m http.server 8000 --bind 127.0.0.1
pause
