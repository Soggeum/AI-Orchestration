import sys
import os
import pandas as pd

def parse_time_from_txt(txt_path):
    """
    Extracts StartTime and EndTime from the first and second lines of the .txt file.
    """
    start_time = None
    end_time = None
    
    with open(txt_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line in lines:
        if "Frame StartTime" in line:
            # Split by colon (:), take the right side, and convert to float
            start_time = float(line.split(':')[1].strip())
        elif "Frame EndTime" in line:
            end_time = float(line.split(':')[1].strip())
            
    if start_time is None or end_time is None:
        raise ValueError(f"Error: Cannot find accurate time information in '{txt_path}' file.")
        
    return start_time, end_time

def filter_events(txt_file, input_csv, output_csv):
    """
    주어진 CSV 파일에서 time_A와 time_B 사이에 일어난 동작만 필터링하여 새 파일로 저장합니다.
    """
    # 1. Dynamically load StartTime (A) and EndTime (B) from the TXT file
    time_A, time_B = parse_time_from_txt(txt_file)
    print(f"[Load Complete] StartTime(A): {time_A} | EndTime(B): {time_B}")

    total_duration = (time_B - time_A) * 1000
    
    # 2. Read the source CSV file
    print(f"Reading data: {input_csv}")
    df = pd.read_csv(input_csv)
    
    # 3. 필터링 조건 설정
    # 조건: StartTime이 A 이상이고, EndTime이 B 이하인 행 (A와 B 시간에 완전히 포함되는 동작)
    condition = (df['StartTime'] >= time_A) & (df['EndTime'] <= time_B)

    # 4. 조건에 맞는 데이터만 추출
    filtered_df = df[condition]

    # 5. 각 타이머의 소요 시간(Duration)을 ms 단위로 계산
    filtered_df["Duration_ms"] = (
        filtered_df["EndTime"] - filtered_df["StartTime"]
    ) * 1000

    # 6. Timer별 통계 생성
    summary_df = (
        filtered_df
        .groupby("TimerName")
        .agg(
            Total_Duration_ms=("Duration_ms", "sum"),
            Call_Count=("Duration_ms", "count"),
            Average_Duration_ms=("Duration_ms", "mean"),
            Median_Duration_ms=("Duration_ms", "median"),
            Max_Single_Duration_ms=("Duration_ms", "max"),
            Min_Single_Duration_ms=("Duration_ms", "min"),
            Min_Depth=("Depth", "min"),
        )
        .reset_index()
    )

    # 7. 전체 실행 시간 대비 비율 계산
    summary_df["Total_Percentage"] = (
        summary_df["Total_Duration_ms"] / total_duration * 100
    )

    # 8. 보기 좋게 반올림
    summary_df["Total_Duration_ms"] = summary_df["Total_Duration_ms"].round(3)
    summary_df["Average_Duration_ms"] = summary_df["Average_Duration_ms"].round(3)
    summary_df["Median_Duration_ms"] = summary_df["Median_Duration_ms"].round(3)
    summary_df["Max_Single_Duration_ms"] = summary_df["Max_Single_Duration_ms"].round(3)
    summary_df["Min_Single_Duration_ms"] = summary_df["Min_Single_Duration_ms"].round(3)
    summary_df["Total_Percentage"] = summary_df["Total_Percentage"].round(2)

    # 9. 총 실행 시간이 큰 순으로 정렬
    summary_df = summary_df.sort_values(
        by="Total_Duration_ms",
        ascending=False
    )

    # 10. AI에 전달할 상위 300개 Timer 저장
    summary_df.head(300).to_csv(
        output_csv,
        index=False
    )
    
    print(f"Filtering complete! Total {len(filtered_df)} rows extracted and saved to '{output_csv}'.\n")

if __name__ == "__main__":
    # Validate the number of input arguments (total must be 4 including the script name)
    if len(sys.argv) < 4:
        print("[Error] Missing input arguments.")
        print("Usage: python script_name.py <TXT_FILE_PATH> <INPUT_CSV_PATH> <OUTPUT_CSV_PATH>")
        sys.exit(1)
        
    # Map command-line arguments
    txt_path = sys.argv[1]
    input_path = sys.argv[2]
    output_path = sys.argv[3]
    
    # Validate file existence
    if not os.path.exists(txt_path):
        print(f"[Error] TXT file not found: {txt_path}")
        sys.exit(1)
    if not os.path.exists(input_path):
        print(f"[Error] Input CSV file not found: {input_path}")
        sys.exit(1)
        
    # Execute the filtering process
    filter_events(txt_path, input_path, output_path)
