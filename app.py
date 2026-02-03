import streamlit as st
import easyocr
import numpy as np
import cv2
import re
import io
import zipfile
from PIL import Image

# 1. 페이지 설정
st.set_page_config(page_title="운송장 번호 변환기", page_icon="📦")
st.title("📦 운송장 번호 일괄 변환기")
st.write("여러 장의 사진을 드래그해서 넣으세요. **한 장에서만 운송장 번호를 찾아도 모든 파일 이름을 통일**해줍니다.")

# 2. EasyOCR 캐싱 (매번 새로 로딩하지 않도록 설정)
@st.cache_resource
def load_reader():
    return easyocr.Reader(['ko', 'en'], gpu=False)

reader = load_reader()

# 3. 파일 업로더 (여러 파일 허용)
uploaded_files = st.file_uploader("사진을 여기에 드래그 하세요", accept_multiple_files=True, type=['png', 'jpg', 'jpeg'])

if uploaded_files:
    if st.button("변환 시작"):
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        found_tracking_number = None
        
        # --- [1단계] 운송장 번호 탐색 ---
        status_text.text("🔍 사진들을 스캔하여 운송장 번호를 찾는 중...")
        
        # 업로드된 파일들을 하나씩 검사
        for i, uploaded_file in enumerate(uploaded_files):
            # 바이트 데이터를 이미지로 변환
            file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
            img = cv2.imdecode(file_bytes, 1)
            
            # 파일 포인터 초기화 (나중에 다시 읽을 때를 대비)
            uploaded_file.seek(0)
            
            # OCR 읽기
            result = reader.readtext(img, detail=0)
            full_text = " ".join(result)
            
            # 숫자 패턴 찾기
            match = re.search(r'(\d{10,14})', full_text)
            
            if match:
                found_tracking_number = match.group(1)
                st.success(f"✅ 운송장 번호 발견: **{found_tracking_number}** (파일명: {uploaded_file.name})")
                break # 번호 찾았으니 탐색 중지
            
            # 진행률 업데이트 (탐색 단계)
            progress_bar.progress((i + 1) / len(uploaded_files) * 0.5)

        # --- [2단계] 압축 파일 생성 및 이름 변경 ---
        if found_tracking_number:
            status_text.text("📦 파일 이름을 변경하고 압축하는 중...")
            
            # 메모리 내에 ZIP 파일 생성
            zip_buffer = io.BytesIO()
            
            with zipfile.ZipFile(zip_buffer, "w") as zf:
                count = 1
                total_files = len(uploaded_files)
                
                # 원본 파일명 순서대로 정렬하고 싶다면 파일 이름을 기준으로 sort 필요
                # uploaded_files는 리스트이므로 이름 순 정렬
                sorted_files = sorted(uploaded_files, key=lambda x: x.name)

                for i, file in enumerate(sorted_files):
                    # 확장자 추출
                    file_ext = file.name.split('.')[-1]
                    
                    # 새 이름 생성: 12345(1).jpg
                    new_filename = f"{found_tracking_number}({count}).{file_ext}"
                    
                    # 파일 데이터 읽기
                    file.seek(0)
                    file_data = file.read()
                    
                    # ZIP 파일에 추가 (새 이름으로)
                    zf.writestr(new_filename, file_data)
                    
                    count += 1
                    # 진행률 업데이트 (변환 단계)
                    # 50% 부터 100% 까지 채움
                    progress = 0.5 + ((i + 1) / total_files * 0.5)
                    progress_bar.progress(progress)

            # 압축 파일 준비 완료
            zip_buffer.seek(0)
            
            st.divider()
            st.write("🎉 작업이 완료되었습니다! 아래 버튼을 눌러 다운로드하세요.")
            
            # 다운로드 버튼 생성
            st.download_button(
                label="📥 변환된 파일 다운로드 (ZIP)",
                data=zip_buffer,
                file_name=f"{found_tracking_number}_변환완료.zip",
                mime="application/zip"
            )
            
        else:
            st.error("❌ 모든 사진을 검사했지만 운송장 번호를 찾지 못했습니다. 사진을 확인해주세요.")
            progress_bar.empty()