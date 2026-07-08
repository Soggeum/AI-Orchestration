import os
from dotenv import load_dotenv
from orchestrator import AIOrchestrator

def main():
    # .env 파일에서 OPENAI_API_KEY 로드
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        print("Error: GEMINI_API_KEY is not configured. Check the .env file.")
        return

    # 1. 배치 파일로 넘겨줄 3가지 주소 정의
    # 문자열 앞에 r을 붙여서 raw string으로 만들면 윈도우 경로의 역슬래시(\)가 오작동하는 것을 막아줍니다.
    unreal_exe_path = r"C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealInsights.exe"
    trace_file_path = r"트레이스_파일_위치\XXX.utrace"
    csv_output_path = r"현재_폴더_위치\AllTimingEvents.csv"
    user_requirements_path = r"현재_폴더_위치\user_requirements.txt"

    
    # 2. Orchestrator 초기화 시 3가지 경로 주소와 API 키를 함께 전달
    orchestrator = AIOrchestrator(
        unreal_exe_path=unreal_exe_path,
        trace_file_path=trace_file_path,
        csv_output_path=csv_output_path,
        user_requirements_path = user_requirements_path,
        api_key=api_key
    )
    orchestrator.run_pipeline()

if __name__ == "__main__":
    main()
