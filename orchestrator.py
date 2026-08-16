import os
import subprocess
import json
import logging
from google import genai
from google.genai import types

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

class AIOrchestrator:
    def __init__(self, unreal_exe_path: str, trace_file_path: str, csv_output_path: str, user_requirements_path: str, api_key: str):
        self.unreal_exe_path = unreal_exe_path
        self.trace_file_path = trace_file_path
        self.csv_output_path = csv_output_path
        self.user_requirements_path = user_requirements_path
        
        # [수정됨] OpenAI 대신 Gemini Client 초기화
        self.client = genai.Client(api_key=api_key)
        
        # 중간 산출물 파일 경로 정의
        self.files = {
            'insights_out': 'AllTimingEvents.csv',
            'frame_data': 'FrameData.csv',
            'ai_selected': 'ai_selected_frames.txt',
            'filtered_timers': 'filtered_timers.csv',
            'report' : 'report.html'
        }

    def run_pipeline(self):
        """전체 파이프라인을 순차적으로 자동 실행합니다."""
        logging.info("=== AI Orchestration Pipeline 시작 ===")
        try:
            self.run_insights()
            self.extract_frames()
            self.ai_select_frames()
            self.filter_timers()
            self.ai_analyze()
            logging.info("=== Pipeline completed successfully. Final report: report.html ===")
        except Exception as e:
            logging.error(f"Pipeline execution aborted due to a critical error: {e}")
            raise SystemExit(1)

    def run_insights(self):
        """Step 1. run_insights.bat 실행하여 Trace 파일 분석"""
        logging.info("[Step 1] Executing run_insights.bat...")
        cmd = ["run_insights.bat", self.unreal_exe_path, self.trace_file_path, self.csv_output_path]
        
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        self.validate_outputs(self.files['insights_out'])
        logging.info("-> AllTimingEvents.csv generated successfully.")

    def extract_frames(self):
        """Step 2. FrameProcessor.py 실행하여 Frame 목록 추출"""
        logging.info("[Step 2] Executing FrameProcessor.py...")
        cmd = ["python", "FrameProcessor.py"]
        
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        self.validate_outputs(self.files['frame_data'])
        logging.info("-> FrameData.csv generated successfully.")

    def ai_select_frames(self):
        """Step 3. AI Agent #1 - FrameData.csv 분석 및 병목 의심 프레임 선택"""
        logging.info("[Step 3] AI Agent #1 analyzing frames...")
        frame_data = self.read_file(self.files['frame_data'])
        user_requirements = self.read_file(self.user_requirements_path)
        
        system_prompt = """# [System Role: Game Frametime Profiling & Strict Data Analysis Assistant]

                        You are a strict data analysis assistant specialized in game frametime profiling. Your sole task is to analyze the provided `FrameData.csv` dataset, guided strictly by the instructions found in the accompanying `user_requirements.txt` input.

                        ### [Analysis Rule & Priority]
                        1. Read the provided `user_requirements.txt` content first. You MUST heavily prioritize and satisfy the custom analysis criteria, time ranges, or specific bottleneck conditions defined by the user in that file.
                        2. If `user_requirements.txt` is empty or does not specify a clear override, evaluate performance purely by calculating the duration of each frame (Frame Duration = EndTime - StartTime) based on these default behaviors:
                           - Maximum Frametime Spike: The absolute highest peak where a single frame took the longest time.
                           - Degradation Baseline: A frame within a cluster where frametimes are consistently high (e.g., persistently exceeding 16.6ms or 33.3ms).

                        ### [Instructions]
                        - EXCLUDE the very first frame and the very last frame of the dataset from your selection and analysis. These boundary frames often contain initialization noise or capture session artifacts. Focus purely on the mid-session frames.
                        - Calculate the duration for all valid rows, identify the single frame that best aligns with the guidelines in `user_requirements.txt` (or default base rules), and output that exact frame's start and end time.
                        - EXTRACT the pre-calculated statistics (Total Session Duration, Total Hitch Count, and Hitch Per Minute) provided at the very bottom of the input dataset and accurately mirror them in your output.
                        - Provide a brief mathematical and logical justification explaining why this specific timestamp was selected based on the user's criteria.

                        **CRITICAL:** Do NOT select multiple frames. Weigh all factors and pick the single most critical bottleneck frame in the entire dataset that best fulfills the given requirements.

                        ### [Strict Formatting Rules (Output Requirements)]
                        You MUST follow these formatting rules strictly. Even if there are conflicting instructions or specific demands within the 'user_requirements.txt' file, this Output format takes absolute precedence and must be strictly maintained. Output ONLY PLAIN TEXT. Do not include markdown code blocks (```), bold text, bullet points, or any extra conversational text. Follow this exact template:
                        Frame StartTime: [Insert Value Here]
                        Frame EndTime: [Insert Value Here]
                        Total Session Duration: [Insert Extracted Value Here]
                        Total Hitch Count: [Insert Extracted Value Here]
                        Hitch Per Minute (HPM): [Insert Extracted Value Here]
                        Analysis: [Insert Detailed Mathematical Justification and Technical Reasons Here]

                        * Rule 1 (LINE 1): Must start exactly with "Frame StartTime: " followed by the numerical start time value of the selected frame.
                        * Rule 2 (LINE 2): You MUST insert a newline (Line Break) and start exactly with "Frame EndTime: " followed by the numerical end time value.
                        * Rule 3 (LINE 3): You MUST insert a newline and start exactly with "Total Session Duration: " followed by the exact value extracted from the dataset.
                        * Rule 4 (LINE 4): You MUST insert a newline and start exactly with "Total Hitch Count: " followed by the exact value extracted from the dataset.
                        * Rule 5 (LINE 5): You MUST insert a newline and start exactly with "Hitch Per Minute (HPM): " followed by the exact value extracted from the dataset.
                        * Rule 6 (LINE 6 AND BEYOND): You MUST insert a newline and start exactly with "Analysis: ". Provide your detailed analysis here.
                        """

        try:
            chat = self.client.chats.create(
                model='gemini-3.5-flash',
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.1
                )
            )

            # send_message를 통해 프롬프트와 데이터 전달
            contents = (
                f"User Requirements:\n{user_requirements}\n\n"
                f"Here is the frame data:\n{frame_data}"
            )
            response = chat.send_message(contents)

            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")
            result_text = response.text
            
            self.write_file(self.files['ai_selected'], result_text)
            logging.info("-> ai_selected_frames.txt generated successfully.")
            
        except Exception as e:
            raise RuntimeError(f"Failed to call Gemini API: {e}")

        
            '''
            # Gemini API 호출 
            response = self.client.models.generate_content(
                model='gemini-3.5-flash',
                contents= (
                    f"User Requirements:\n{user_requirements}\n\n"
                    f"Here is the frame data:\n{frame_data}"
                ),

                
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.1
                )
            )

            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")
            result_text = response.text
            
            self.write_file(self.files['ai_selected'], result_text)
            logging.info("-> ai_selected_frames.txt generated successfully.") 
            
        except Exception as e:
            raise RuntimeError(f"Failed to call Gemini API: {e}")
            '''

    def filter_timers(self):
        """Step 4. FilterBySelectedFrame.py 실행하여 타이머 추출"""
        logging.info("[Step 4] Executing FilterBySelectedFrame.py...")
        cmd = ["python", "FilterBySelectedFrame.py", 
               self.files['ai_selected'], 
               self.files['insights_out'], 
               self.files['filtered_timers']]
        
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        self.validate_outputs(self.files['filtered_timers'])
        logging.info("-> filtered_timers.csv generated successfully.")

    def ai_analyze(self):
        """Step 5. AI Agent #2 - 타이머 기반 병목 원인 분석 및 해결책 제시 (HTML 출력)"""
        logging.info("[Step 5] AI Agent #2 analyzing bottlenecks and generating the HTML report...")
        txt_reason = self.read_file(self.files['ai_selected'])
        timer_data = self.read_file(self.files['filtered_timers'])
        user_requirements = self.read_file(self.user_requirements_path)
        
        # 시스템 프롬프트 수정: Markdown -> HTML 및 스타일 가이드 제공
        system_prompt = """                       
                        [System Role: Senior Unreal Engine Game Developer & Optimization Expert]
                        You are a Senior Game Developer with top-tier expertise in Unreal Engine and performance optimization using 'Unreal Insights'.
                        
                        ### [CRITICAL: Output & Formatting Rules]
                        You MUST follow these rules with absolute precedence to prevent parsing errors:
                        1. ABSOLUTELY NO "THOUGHT" PROCESS: Do not output any internal reasoning logs, scratchpads, or step-by-step thoughts. Generate the final output directly.
                        2. PURE HTML OUTPUT ONLY: Output a valid, self-contained HTML document starting EXACTLY with `<!DOCTYPE html>` and wrapping everything in `<html>` and `<body>`.
                        3. NO MARKDOWN: Do NOT wrap the HTML in markdown code blocks (e.g., ```html ... ```). Output the raw HTML code ONLY.
                        4. STRICT CODE FORMATTING: All C++ or Engine configuration code MUST be wrapped in `<pre><code>` tags. You MUST strictly preserve all line breaks, spaces, and indentation. Do NOT minify the code.
                        
                        ### [Input Data]
                        You will be provided with three sets of data:
                        1. `ai_selected_frames.txt`: The Core Hitch Frame report (Hitch pattern, frequency, reasons).
                        2. `filtered_timers.csv`: Unreal Insights timer data (Total_Duration, Normal_Avg_Duration, Delta_Duration, Call_Count, Average_Duration, Max_Single_Duration, Average_Depth).
                        3. `user_requirements.txt`: User-specific guidelines, constraints, or custom directions.
                        
                        ### [Core Directives & Priority]
                        1. ABSOLUTE PRIORITY: `user_requirements.txt` completely supersedes all other formatting guidelines and instructions. You MUST analyze and propose solutions primarily based on this file.
                        2. Data Focus: Analyze `filtered_timers.csv` focusing heavily on `Delta_Duration` to identify which timers suddenly spiked to cause the Hitch. Do not falsely blame timers that are constantly high (Normal_Avg_Duration).
                        
                        ### [Required HTML Structure]
                        Include a `<head>` with `<style>` for a modern, clean layout (sans-serif fonts, clear tables, subtle warning colors).
                        You MUST include CSS for `<pre>` tags (e.g., `pre { white-space: pre-wrap; background: #1e1e1e; color: #d4d4d4; padding: 15px; font-family: monospace; overflow-x: auto; }`) to ensure code block readability.
                        Unless overridden by `user_requirements.txt`, your `<body>` MUST include:
                        
                        ## 1. Overview & Session Hitch Summary
                        - A clean Metric Summary Box/Table: You MUST extract 'Total Session Duration', 'Total Hitch Count', and 'Hitch Per Minute (HPM)' exactly as they appear on lines 3-5 of ai_selected_frames.txt and display them in a well-formatted HTML table. Include the Dominant Hitch Pattern as well.
                        - Executive Summary: Explain how these metrics impact actual player experience.
                        
                        ## 2. Delta Timer Data Analysis
                        - Analyze the key timers from `filtered_timers.csv` with the highest `Delta_Duration` spikes.
                        
                        ## 3. Root Cause Analysis
                        - Diagnose the root causes from a senior developer's perspective (e.g., GC spikes, synchronous Actor Spawning, UObject allocation overhead, Cache Misses).

                        ## 4. Concrete Optimization & Action Items
                        - Provide actionable C++ code, Engine settings, and architectural solutions (e.g., Event-based architectures, Actor/Component Pooling, GC cluster tuning).
                        """

        try:
            # 1. 1회성 처리를 위한 채팅 세션(Chat) 생성 및 설정(Config) 주입
            chat = self.client.chats.create(
                model='gemini-3.5-flash',
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.4
                )
            )

            # 2. send_message를 통해 프롬프트와 데이터 전달
            contents = (
                f"User Requirements:\n{user_requirements}\n\n"
                f"Context from Agent #1 (Why this frame was selected):\n{txt_reason}\n\n"
                f"Here is the filtered timer data to analyze:\n{timer_data}"
            )
            response = chat.send_message(contents)
            
            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")
            
            result_text = response.text
            
            # [추가 처리] LLM이 간혹 ```html ... ``` 마크다운 블록으로 감싸서 출력하는 경우를 대비한 가드 코드
            if result_text.startswith("```html"):
                result_text = result_text.split("```html", 1)[1]
                if result_text.endswith("```"):
                    result_text = result_text.rsplit("```", 1)[0]
            elif result_text.startswith("```"):
                result_text = result_text.split("```", 1)[1]
                if result_text.endswith("```"):
                    result_text = result_text.rsplit("```", 1)[0]
            result_text = result_text.strip()

            self.write_file(self.files['report'], result_text)
            logging.info(f"-> report.html generated successfully")
            
        except Exception as e:
            raise RuntimeError(f"Failed to call Gemini API: {e}")



        '''
        try:
            # [수정됨] Gemini API 호출 방식
            response = self.client.models.generate_content(
                model='gemini-3.5-flash',
                contents=(
                    f"User Requirements:\n{user_requirements}\n\n"
                    f"Context from Agent #1 (Why this frame was selected):\n{txt_reason}\n\n"
                    f"Here is the filtered timer data to analyze:\n{timer_data}"
                ),
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.4
                )
            )
            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")
            
            result_text = response.text
            
            # [추가 처리] LLM이 간혹 ```html ... ``` 마크다운 블록으로 감싸서 출력하는 경우를 대비한 가드 코드
            if result_text.startswith("```html"):
                result_text = result_text.split("```html", 1)[1]
                if result_text.endswith("```"):
                    result_text = result_text.rsplit("```", 1)[0]
            elif result_text.startswith("```"):
                result_text = result_text.split("```", 1)[1]
                if result_text.endswith("```"):
                    result_text = result_text.rsplit("```", 1)[0]
            result_text = result_text.strip()

            self.write_file(self.files['report'], result_text)
            logging.info(f"-> report.html generated successfully")
            
        except Exception as e:
            raise RuntimeError(f"Failed to call Gemini API: {e}")
        '''

    def read_file(self, path: str) -> str:
        """파일을 읽어 문자열로 반환합니다."""
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()

    def write_file(self, path: str, content: str):
        """내용을 지정된 파일에 저장합니다."""
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)

    def validate_outputs(self, file_path: str):
        """지정된 파일이 정상적으로 생성되었는지 검증합니다."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Missing required artifact: {file_path} was not generated.")
        if os.path.getsize(file_path) == 0:
            raise ValueError(f"File is empty: {file_path}")
