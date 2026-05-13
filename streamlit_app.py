import streamlit as st
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import tempfile
import colorsys

# Tập ký tự có mật độ cao để giữ màu tốt nhất
ASCII_CHARS = "N@#W$9876543210?!abc;:+=-,._ "

def enhance_color(r, g, b, saturation_factor=2.2):
    """Tăng cường độ bão hòa màu sắc để hiển thị rõ trên nền đen"""
    h, s, v = colorsys.rgb_to_hsv(r/255.0, g/255.0, b/255.0)
    s = min(1.0, s * saturation_factor)
    v = min(1.0, v * 1.1) 
    r_n, g_n, b_n = colorsys.hsv_to_rgb(h, s, v)
    return (int(r_n*255), int(g_n*255), int(b_n*255))

def process_to_ascii_art(frame, width=100, mode="Color", sat_factor=2.0):
    """Chuyển đổi 1 frame/ảnh sang ASCII chuẩn tỉ lệ và màu sắc"""
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h_orig, w_orig = frame.shape[:2]
    
    # Chống kéo giãn: Ký tự font monospace cao gấp đôi rộng -> giảm chiều cao ảnh xuống 0.5
    aspect_ratio = h_orig / w_orig
    new_width = width
    new_height = int(new_width * aspect_ratio * 0.5) 
    
    small_frame = cv2.resize(frame_rgb, (new_width, new_height), interpolation=cv2.INTER_LANCZOS4)
    
    # Vẽ lên canvas chất lượng cao
    cell_size = 12 
    out_w, out_h = new_width * cell_size, new_height * cell_size
    ascii_img = Image.new("RGB", (out_w, out_h), color="black")
    draw = ImageDraw.Draw(ascii_img)
    
    try:
        font = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 11)
    except:
        font = ImageFont.load_default()

    pixels = np.array(small_frame)
    for y in range(new_height):
        for x in range(new_width):
            r, g, b = pixels[y, x]
            brightness = int(0.299*r + 0.587*g + 0.114*b)
            char = ASCII_CHARS[int((brightness / 255) * (len(ASCII_CHARS) - 1))]
            
            if mode == "Color":
                current_color = enhance_color(r, g, b, sat_factor)
            elif mode == "Green (Matrix)":
                current_color = (0, 255, 70) if brightness > 40 else (0, 60, 0)
            else:
                current_color = (255, 255, 255)
            
            draw.text((x * cell_size, y * cell_size), char, fill=current_color, font=font)
            
    return ascii_img

# --- GIAO DIỆN ---
st.set_page_config(page_title="ASCII Art Pro Max", layout="wide")
st.title("🎨 ASCII Art & Video Converter")
st.markdown("Dành cho iOS/Android - Chống kéo giãn & Màu rực rỡ")

with st.sidebar:
    st.header("Cài đặt")
    mode = st.selectbox("Chế độ", ["Color", "Green (Matrix)", "Black & White"])
    detail = st.slider("Độ chi tiết (Width)", 40, 150, 100)
    sat_val = st.slider("Độ rực màu", 1.0, 4.0, 2.2)
    fps_out = st.number_input("FPS Video", 1, 60, 24)

tab1, tab2 = st.tabs(["🖼️ Hình ảnh", "🎥 Video"])

# XỬ LÝ HÌNH ẢNH
with tab1:
    img_file = st.file_uploader("Tải ảnh lên", type=['jpg', 'jpeg', 'png'])
    if img_file:
        file_bytes = np.asarray(bytearray(img_file.read()), dtype=np.uint8)
        img = cv2.imdecode(file_bytes, 1)
        
        with st.spinner("Đang vẽ..."):
            result_img = process_to_ascii_art(img, detail, mode, sat_val)
            st.image(result_img, caption="Kết quả ASCII Art", use_column_width=True)
            
            # Tải về ảnh PNG sắc nét
            temp_img = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
            result_img.save(temp_img.name)
            with open(temp_img.name, "rb") as f:
                st.download_button("📥 TẢI ẢNH PNG", f, "ascii_art.png", "image/png")

# XỬ LÝ VIDEO
with tab2:
    vid_file = st.file_uploader("Tải video lên", type=['mp4', 'mov', 'avi'])
    if vid_file:
        tfile = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
        tfile.write(vid_file.read())
        
        cap = cv2.VideoCapture(tfile.name)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if st.button(f"BẮT ĐẦU RENDER VIDEO ({total_frames} FRAMES)"):
            output_path = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4').name
            
            # Lấy thông số frame đầu
            ret, frame = cap.read()
            if ret:
                sample = process_to_ascii_art(frame, detail, mode, sat_val)
                out_w, out_h = sample.size
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                out = cv2.VideoWriter(output_path, fourcc, fps_out, (out_w, out_h))
                
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                progress = st.progress(0)
                preview = st.empty()
                
                for i in range(total_frames):
                    ret, frame = cap.read()
                    if not ret: break
                    
                    ascii_frame_pil = process_to_ascii_art(frame, detail, mode, sat_val)
                    # Chuyển PIL sang OpenCV format để ghi video
                    ascii_frame_cv = cv2.cvtColor(np.array(ascii_frame_pil), cv2.COLOR_RGB2BGR)
                    out.write(ascii_frame_cv)
                    
                    if i % 10 == 0:
                        progress.progress((i + 1) / total_frames)
                        preview.image(ascii_frame_pil, width=600)
                
                out.release()
                cap.release()
                st.success("Render xong!")
                with open(output_path, "rb") as f:
                    st.download_button("📥 TẢI VIDEO MP4", f, "ascii_video.mp4", "video/mp4")
