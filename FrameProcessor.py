import csv

input_file = "AllTimingEvents.csv"
output_file = "FrameData.csv"

HITCH_THRESHOLD_SEC = 0.0333

min_start_time = float('inf')
max_end_time = float('-inf')
total_hitch_count = 0
frame_count = 0

# 1. 파일을 읽고 'TimerName'이 'Frame'인 행만 필터링하여 저장 + 연산
with open(input_file, mode="r", encoding="utf-8") as infile, open(
    output_file, mode="w", newline="", encoding="utf-8"
) as outfile:

    reader = csv.DictReader(infile)
    writer = csv.DictWriter(outfile, fieldnames=reader.fieldnames)

    writer.writeheader()

    # 마지막 프레임을 제외하기 위한 임시 저장 변수
    last_frame_row = None

    for row in reader:
        if row["TimerName"].strip() == "Frame":
            if last_frame_row is not None:
                writer.writerow(last_frame_row)
                
                start_time = float(last_frame_row["StartTime"])
                end_time = float(last_frame_row["EndTime"])
                duration = end_time - start_time
                
                if start_time < min_start_time:
                    min_start_time = start_time
                if end_time > max_end_time:
                    max_end_time = end_time
                    
                if duration > HITCH_THRESHOLD_SEC:
                    total_hitch_count += 1
                    
                frame_count += 1
            
            last_frame_row = row

# 2. 통계 최종 계산
if frame_count > 0:
    total_session_duration = max_end_time - min_start_time
    if total_session_duration > 0:
        hpm = total_hitch_count / (total_session_duration / 60.0)
    else:
        hpm = 0.0
else:
    total_session_duration = 0.0
    hpm = 0.0

# 3. 추출된 CSV 파일 마지막에 통계 정보 덧붙이기
with open(output_file, mode="a", encoding="utf-8") as outfile:
    outfile.write("\n")
    outfile.write(f"Total Session Duration: {total_session_duration:.2f}s\n")
    outfile.write(f"Total Hitch Count: {total_hitch_count}\n")
    outfile.write(f"Hitch Per Minute (HPM): {hpm:.2f}\n")

print(f"Extraction & Calculation completed! Saved as '{output_file}'. (Last frame excluded)")
