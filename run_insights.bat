@echo off
:: CMD 창의 글자 깨짐 방지 (UTF-8 변경)
chcp 65001 > nul

:: 1. 파이썬에서 던져준 3가지 주소를 순서대로 변수에 저장 
set InsightsPath=%~1
set TracePath=%~2
set OutputPath=%~3

echo [INFO] Starting Unreal Insights analysis and CSV extraction...
echo [INFO] Please wait a moment until the task finishes.
echo.
echo [Verifying Received Paths]
echo  - UnrealInsights.exe Location: %InsightsPath%
echo  - Trace File Location: %TracePath%
echo  - Output Save Location: %OutputPath%
echo.

:: 2. 필수 입력값이 하나라도 비어있는지 확인 (안전장치)
if "%InsightsPath%"=="" (echo [Error] EXE executable path is missing! & pause & exit /b 1)
if "%TracePath%"=="" (echo [Error] .utrace file path is missing! & pause & exit /b 1)
if "%OutputPath%"=="" (echo [Error] Output .csv file path is missing! & pause & exit /b 1)

:: 3. 동적 변수를 적용하여 언리얼 인사이트 명령어 실행
:: 경로에 공백이 있을 수 있으므로 변수 좌우를 큰따옴표 ""로 감싸줍니다.
"%InsightsPath%" -OpenTraceFile="%TracePath%" -NoUI -log -AutoQuit -ExecOnAnalysisCompleteCmd="TimingInsights.ExportTimingEvents %OutputPath% -threads=GameThread -timers=* -columns=TimerName,StartTime,EndTime,Depth"

echo.
echo [INFO] All task processes are complete.