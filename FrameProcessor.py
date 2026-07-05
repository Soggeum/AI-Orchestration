import csv

input_file = "AllTimingEvents.csv"
output_file = "FrameData.csv"

# 파일을 읽고 'TimerName'이 'Frame'인 행만 필터링하여 저장
with open(input_file, mode="r") as infile, open(
    output_file, mode="w", newline=""
) as outfile:

    reader = csv.DictReader(infile)
    writer = csv.DictWriter(outfile, fieldnames=reader.fieldnames)

    # 헤더(컬럼명) 쓰기
    writer.writeheader()

    # 데이터 순회하며 조건에 맞는 행만 쓰기
    for row in reader:
        if row["TimerName"].strip() == "Frame":
            writer.writerow(row)

print(f"Extraction completed! Saved as '{output_file}'.")