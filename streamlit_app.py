import streamlit as st
import cv2
import numpy as np
from PIL import Image
import tempfile
import base64

# Cấu hình tập ký tự ASCII (từ dày đến mỏng)
ASCII_CHARS = "@#S%?*+;:,."

def get_ascii_html(frame, width=100, mode="Color"):
    """Chuyển đổi một frame sang định dạng HTML ASCII"""
    # Resize để giữ tỉ lệ và giảm tải cho trình duyệt
    height, width_orig = frame.shape[:2]
    ratio = height / width_orig
    new_height = int(width * ratio * 0.5)
    resized_frame = cv2.resize(frame, (width, new_height))
    
    # CSS cho khung hiển thị
    bg_color = "black"
    html_res = f"""
    <div style="
        background-color: {bg_color}; 
        font-family: 'Courier New', monospace; 
        line-height: 1; 
        letter-spacing: 2px; 
        white-space: pre; 
        font-size: 9px; 
        display: inline-block; 
        padding: 10px;">
    """
    
    for row in resized_frame:
        html_res += "<div>"
        for pixel in row:
            b, g, r = pixel # OpenCV dùng BGR
            brightness = int(0.299*r + 0.587*g + 0.114*b)
            char = ASCII_CHARS[min(brightness // 25, len(ASCII_CHARS)-1)]
            
            if mode == "Color":
                color = f"rgb({r},{g},{b})"
            elif mode == "Green (Matrix)":
                color = f"rgb(0,{g},0)"
            else: # Trắng đen
                color = "white"
                
            html_res += f'<span style="color: {color};">{char}</span>'
        html_res += "</div>"
    html_res += "</div>"
    return html_res

# --- GIAO DIỆN CHÍNH ---
st.set_page_config(page_title="ASCII Art Pro", layout="wide")
st.title("🎬 ASCII Art Generator (Image & Video)")
st.markdown("Hỗ trợ chạy trên **iOS/Android** thông qua trình duyệt.")

# Thanh điều khiển bên trái
with st.sidebar:
    st.header("Cài đặt")
    mode = st.selectbox("Chế độ màu", ["Color", "Green (Matrix)", "Black & White"])
    detail = st.slider("Độ chi tiết (Width)", 40, 120, 80)
    st.info("Lưu ý: Độ chi tiết càng cao, xử lý video càng chậm.")

tab1, tab2 = st.tabs(["🖼️ Hình ảnh", "🎥 Video"])

# --- XỬ LÝ HÌNH ẢNH ---
with tab1:
    img_file = st.file_uploader("Tải ảnh lên", type=['jpg', 'jpeg', 'png'])
    if img_file:
        file_bytes = np.asarray(bytearray(img_file.read()), dtype=np.uint8)
        image = cv2.imdecode(file_bytes, 1)
        
        with st.spinner("Đang tạo ASCII..."):
            result_html = get_ascii_html(image, width=detail, mode=mode)
            st.markdown(result_html, unsafe_allow_html=True)
            
            # Tải về ảnh ASCII dưới dạng HTML
            st.download_button(
                label="📥 Tải ảnh ASCII (.html)",
                data=result_html,
                file_name="ascii_art.html",
                mime="text/html"
            )

# --- XỬ LÝ VIDEO ---
with tab2:
    vid_file = st.file_uploader("Tải video lên", type=['mp4', 'mov', 'avi'])
    if vid_file:
        tfile = tempfile.NamedTemporaryFile(delete=False)
        tfile.write(vid_file.read())
        
        cap = cv2.VideoCapture(tfile.name)
        run_btn = st.button("Bắt đầu Convert Video")
        
        video_placeholder = st.empty()
        all_frames_html = ""
        
        if run_btn:
            # Lấy thông số video để giới hạn số frame (tránh treo máy di động)
            frame_count = 0
            max_frames = 100 # Giới hạn 100 frame đầu tiên để demo
            
            progress_bar = st.progress(0)
            
            while cap.isOpened() and frame_count < max_frames:
                ret, frame = cap.read()
                if not ret: break
                
                # Render frame hiện tại lên màn hình
                current_frame_html = get_ascii_html(frame, width=detail, mode=mode)
                video_placeholder.markdown(current_frame_html, unsafe_allow_html=True)
                
                # Lưu vào bộ nhớ để tải về
                all_frames_html += f"<h2>Frame {frame_count}</h2>" + current_frame_html + "<hr>"
                
                frame_count += 1
                progress_bar.progress(frame_count / max_frames)
            
            cap.release()
            st.success(f"Đã xử lý xong {frame_count} frames!")
            
            # Nút tải về toàn bộ video (dạng album HTML)
            st.download_button(
                label="📥 Tải toàn bộ Frame Video (.html)",
                data=f"<html>body {{ background: black; color: white; }}{all_frames_html}</html>",
                file_name="video_ascii_full.html",
                mime="text/html"
            )
