import streamlit as st
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import tempfile
import os

# Tập ký tự ASCII
ASCII_CHARS = "@#S%?*+;:,."

def frame_to_ascii_image(frame, width=120, mode="Color"):
    """Chuyển một frame thành một tấm ảnh chứa các ký tự ASCII"""
    # Tính toán kích thước
    h_orig, w_orig = frame.shape[:2]
    ratio = h_orig / w_orig
    new_width = width
    new_height = int(new_width * ratio * 0.5)
    
    # Resize frame nhỏ lại để lấy mã ký tự
    small_frame = cv2.resize(frame, (new_width, new_height))
    
    # Tạo một ảnh nền đen mới để vẽ ASCII lên (độ phân giải cao hơn để nét)
    multiplier = 10  # Phóng đại để chữ không bị nhòe
    out_w, out_h = new_width * multiplier, new_height * multiplier
    ascii_img = Image.new("RGB", (out_w, out_h), color="black")
    draw = ImageDraw.Draw(ascii_img)
    
    # Thử load font mặc định (font chữ máy tính)
    try:
        font = ImageFont.truetype("DejaVuSansMono.ttf", 8)
    except:
        font = ImageFont.load_default()

    for y in range(new_height):
        for x in range(new_width):
            b, g, r = small_frame[y, x]
            brightness = int(0.299*r + 0.587*g + 0.114*b)
            char = ASCII_CHARS[min(brightness // 25, len(ASCII_CHARS)-1)]
            
            color = (r, g, b)
            if mode == "Green (Matrix)":
                color = (0, g, 0)
            elif mode == "Black & White":
                color = (255, 255, 255)
                
            draw.text((x * multiplier, y * multiplier), char, fill=color, font=font)
            
    return cv2.cvtColor(np.array(ascii_img), cv2.COLOR_RGB2BGR)

st.set_page_config(page_title="ASCII Video Pro", layout="wide")
st.title("🎬 High-Quality ASCII Video Converter")

with st.sidebar:
    st.header("Cài đặt")
    mode = st.selectbox("Chế độ màu", ["Color", "Green (Matrix)", "Black & White"])
    detail = st.slider("Độ phân giải ASCII (Width)", 60, 150, 100)
    fps_input = st.number_input("FPS Video đầu ra", 1, 60, 24)

uploaded_video = st.file_uploader("Tải video lên", type=['mp4', 'mov', 'avi'])

if uploaded_video:
    # Lưu video gốc vào file tạm
    tfile = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
    tfile.write(uploaded_video.read())
    
    cap = cv2.VideoCapture(tfile.name)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    if st.button(f"Bắt đầu xử lý toàn bộ {total_frames} frames"):
        # Đường dẫn file output
        output_path = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4').name
        
        # Lấy frame đầu tiên để xác định kích thước video output
        ret, first_frame = cap.read()
        if ret:
            sample_ascii_frame = frame_to_ascii_image(first_frame, width=detail, mode=mode)
            out_h, out_w = sample_ascii_frame.shape[:2]
            
            # Khởi tạo VideoWriter (Dùng codec 'mp4v' để tương thích tốt)
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps_input, (out_w, out_h))
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            preview = st.empty()
            
            # Reset video về đầu
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            count = 0
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret: break
                
                # Chuyển frame thành ASCII
                ascii_frame = frame_to_ascii_image(frame, width=detail, mode=mode)
                
                # Ghi vào file video
                out.write(ascii_frame)
                
                # Cập nhật UI
                count += 1
                if count % 5 == 0: # Cập nhật preview mỗi 5 frame để mượt hơn
                    progress_bar.progress(count / total_frames)
                    status_text.text(f"Đang xử lý frame {count}/{total_frames}...")
                    # Hiển thị preview nhỏ cho người dùng đỡ sốt ruột
                    preview.image(ascii_frame, channels="BGR", width=400)
            
            out.release()
            cap.release()
            
            st.success("✅ Đã xử lý xong toàn bộ video!")
            
            # Đọc file để cho phép download
            with open(output_path, "rb") as f:
                st.download_button(
                    label="📥 TẢI VIDEO MP4 VỀ MÁY",
                    data=f,
                    file_name="ascii_output.mp4",
                    mime="video/mp4"
                )
