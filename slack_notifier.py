import os
from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

def send_slack_notification(file_path):
    # 환경 변수 로드
    load_dotenv()
    slack_token = os.getenv("SLACK_BOT_TOKEN")
    slack_channel = os.getenv("SLACK_CHANNEL_ID")

    
    if not slack_token:
        print("Error: SLACK_BOT_TOKEN is not configured. Check the .env file.")
        return
    if not slack_channel:
        print("Error: SLACK_CHANNEL_ID is not configured. Check the .env file.")
        return

    if not os.path.exists(file_path):
        print(f"Error: 슬랙으로 전송할 보고서 파일을 찾을 수 없습니다. ({file_path})")
        return

    client = WebClient(token=slack_token)
    message = "AI Orchestrator 작업 완료! \nUnreal Insights 데이터 분석 보고서가 생성되었습니다. 아래 HTML 파일을 브라우저에서 열어보세요."

    try:
        print(f"슬랙 채널로 보고서를 전송하는 중...")
        response = client.files_upload_v2(
            channel=slack_channel,
            file=file_path,
            title="Unreal Engine AI Trace Report",
            initial_comment=message
        )
        print("슬랙 알림 전송 완료!")
    except SlackApiError as e:
        print(f"슬랙 알림 전송 실패: {e.response['error']}")

# 테스트용
if __name__ == "__main__":
    test_html_path = r"C:\Users\c\Desktop\AI\report.html"
    send_slack_notification(test_html_path)
