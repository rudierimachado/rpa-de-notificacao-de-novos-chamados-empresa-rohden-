@echo off
REM ————————————————
REM   Robô WhatsApp - Versão Ultra Robusta
REM ————————————————

REM Verifica se está sendo executado como administrador
net session >nul 2>&1
if %errorLevel% == 0 (
    echo Executando como administrador...
    goto :executar_robo
) else (
    echo Elevando privilégios...
    REM Re-executa o script com privilégios de administrador
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

:executar_robo
REM ==========================================
REM CONFIGURAÇÃO DE DIRETÓRIOS
REM ==========================================

REM Define o diretório base do robô
set ROBO_DIR=C:\Robo_whats\3.0

REM Muda para o diretório do robô
cd /d "%ROBO_DIR%"

REM Verifica se o diretório existe
if not exist "%ROBO_DIR%" (
    echo ERRO: Diretório do robô não encontrado: %ROBO_DIR%
    pause
    exit /b 1
)

REM Caminho para o Python.exe
set PYTHON_EXE=C:\Program Files\Python313\python.exe

REM Caminho para o script Python
set SCRIPT_PY=%ROBO_DIR%\3.0.py

REM ==========================================
REM VERIFICAÇÕES E PREPARAÇÃO
REM ==========================================

REM Verifica se o Python existe
if not exist "%PYTHON_EXE%" (
    echo ERRO: Python não encontrado em %PYTHON_EXE%
    pause
    exit /b 1
)

REM Verifica se o script existe
if not exist "%SCRIPT_PY%" (
    echo ERRO: Script não encontrado em %SCRIPT_PY%
    pause
    exit /b 1
)

REM Cria pasta de imagens se não existir
if not exist "%ROBO_DIR%\img" (
    echo Criando pasta de imagens...
    mkdir "%ROBO_DIR%\img"
)

REM Verifica se as imagens necessárias existem
set IMAGENS_FALTANDO=0

if not exist "%ROBO_DIR%\img\opcoes.PNG" (
    echo AVISO: Imagem opcoes.PNG não encontrada em %ROBO_DIR%\img\
    set IMAGENS_FALTANDO=1
)

REM Lista todas as imagens na pasta
echo ==========================================
echo IMAGENS ENCONTRADAS:
dir /b "%ROBO_DIR%\img\*.PNG" 2>nul
echo ==========================================

REM ==========================================
REM CONFIGURAÇÃO DE AMBIENTE
REM ==========================================

REM Define variáveis de ambiente
set PYTHONPATH=%ROBO_DIR%
set PYTHONIOENCODING=utf-8
set ROBO_WORKING_DIR=%ROBO_DIR%

REM Mostra informações de debug
echo ==========================================
echo INFORMAÇÕES DE EXECUÇÃO:
echo Diretório atual: %CD%
echo Diretório do robô: %ROBO_DIR%
echo Script Python: %SCRIPT_PY%
echo Pasta de imagens: %ROBO_DIR%\img
echo Python Path: %PYTHONPATH%
echo ==========================================

REM ==========================================
REM EXECUÇÃO
REM ==========================================

echo Iniciando robô...
echo Aguarde...

REM Executa o script Python com redirecionamento de saída
"%PYTHON_EXE%" "%SCRIPT_PY%" 2>&1

REM Verifica o resultado
set RESULTADO=%errorlevel%

if %RESULTADO% == 0 (
    echo ==========================================
    echo SUCESSO: Robô executado com sucesso!
    echo ==========================================
) else (
    echo ==========================================
    echo ERRO: Robô falhou com código %RESULTADO%
    echo ==========================================
)

REM Pausa para ver o resultado
echo Pressione qualquer tecla para continuar...
pause >nul

exit /b %RESULTADO%
