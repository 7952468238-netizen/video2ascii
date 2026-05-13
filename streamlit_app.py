import streamlit as st
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import tempfile
import os

# Tập hợp các ký tự ASCII, từ đậm đến nhạt (bạn có thể thay đổi tập hợp này)
ASCII_CHARS = "@#S%?*+;:,."

def frame_to_ascii_image(frame, width=100, mode="Màu"):
    """
    Chuyển đổi một khung hình (ảnh) thành một hình ảnh chứa nghệ thuật ASCII.
    """
    # 1. Chuyển đổi từ BGR (OpenCV) sang Gray
    gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # 2. Resize lại khung hình để có tỉ lệ ASCII tốt hơn
    # Ký tự thường cao gấp đôi chiều rộng, nên chúng ta cần giảm chiều cao xuống một nửa
    height_orig, width_orig = gray_frame.shape
    aspect_ratio = height_orig / width_orig
    new_width = width
    new_height = int(new_width * aspect_ratio * 0.5)  # 0.5 để bù đắp độ cao ký tự
    resized_gray = cv2.resize(gray_frame, (new_width, new_height))
    
    # 3. Tạo một ảnh nền đen mới để vẽ ASCII lên
    multiplier = 10  # Tăng độ phân giải của ảnh đầu ra để chữ nét
    ascii_img_width = new_width * multiplier
    ascii_img_height = new_height * multiplier
    ascii_img = Image.new("RGB", (ascii_img_width, ascii_img_height), color="black")
    draw = ImageDraw.Draw(ascii_img)
    
    # Thử load một font có chiều rộng cố định (monospace)
    try:
        font = ImageFont.truetype("DejaVuSansMono.ttf", 9)
    except IOError:
        font = ImageFont.load_default()

    # 4. Vẽ từng ký tự ASCII với màu tương ứng
    for y in range(new_height):
        for x in range(new_width):
            brightness = resized_gray[y, x]
            # Map giá trị xám (0-255) vào tập ký tự ASCII_CHARS
            char = ASCII_CHARS[brightness // 25] 
            
            # Chọn màu cho ký tự dựa trên Mode
            if mode == "Màu":
                b, g, r = frame[int(y*height_orig/new_height), int(x*width_orig/new_width)]
                color = (r, g, b)
            elif mode == "Trắng Đen":
                color = (255, 255, 255)
            else:  # Matrix
                color = (0, 255, 0)
                
            draw.text((x * multiplier, y * multiplier), char, fill=color, font=font)
            
    return ascii_img

# --- GIAO DIỆN CHÍNH ---
st.set_page_config(page_title="ASCII Art Master", layout="wide")
st.title("🎨 ASCII Art Converter (Image & Video)")
st.write("Biến hình ảnh và video của bạn thành nghệ thuật ASCII có màu!")

# Thanh điều khiển bên trái
st.sidebar.header("Cài đặt")
mode_select = st.sidebar.selectbox("Chế độ hiển thị", ["Màu", "Trắng Đen", "Matrix (Xanh)"])
width_slider = st.sidebar.slider("Độ chi tiết (Width)", 50, 200, 100)

# Chức năng chính: Chọn loại file
app_mode = st.radio("Chọn loại tập tin", ["Hình ảnh", "Video"])

# --- XỬ LÝ HÌNH ẢNH ---
if app_mode == "Hình ảnh":
    uploaded_image = st.file_uploader("Chọn một tấm ảnh...", type=["jpg", "jpeg", "png"])
    
    if uploaded_image:
        image = Image.open(uploaded_image)
        # Chuyển đổi PIL Image sang mảng numpy của OpenCV (BGR)
        frame = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        with st.spinner("Đang chuyển đổi ảnh..."):
            result_ascii_img = frame_to_ascii_image(frame, width=width_slider, mode=mode_select)
            st.image(result_ascii_img, caption="Kết quả ASCII Art", use_column_width=True)
            
            # Tạo đường dẫn tạm để lưu ảnh đầu ra cho nút download
            temp_img = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
            result_ascii_img.save(temp_img.name)
            
            # Nút tải về cho hình ảnh
            with open(temp_img.name, "rb") as f:
                st.download_button("Tải kết quả (PNG)", f, file_name="ascii_art.png", mime="image/png")

# --- XỬ LÝ VIDEO ---
elif app_mode == "Video":
    uploaded_video = st.file_uploader("Chọn một video...", type=["mp4", "mov", "avi"])
    
    if uploaded_video:
        # Lưu file tạm để OpenCV có thể đọc được
        tfile = tempfile.NamedTemporaryFile(delete=False)
        tfile.write(uploaded_video.read())
        cap = cv2.VideoCapture(tfile.name)
        
        # Thiết lập các thông số cho video output
        st_frame = st.empty() # Chỗ trống để hiển thị preview
        output_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
        fourcc = cv2.VideoWriter_fourcc(*'mp4v') # Codec phổ biến cho MP4
        
        if st.button("Bắt đầu Convert Video"):
            frame_count = 0
            
            with st.spinner("Đang chuyển đổi video (có thể mất một chút thời gian)..."):
                while cap.isOpened():
                    ret, frame = cap.read()
                    if not ret:
                        break
                    
                    # Chuyển đổi khung hình
                    ascii_frame = frame_to_ascii_image(frame, width=width_slider, mode=mode_select)
                    
                    # Chuyển đổi PIL Image (RGB) ngược lại BGR để ghi bằng OpenCV
                    frame_to_write = cv2.cvtColor(np.array(ascii_frame), cv2.COLOR_RGB2BGR)
                    
                    # Khởi tạo VideoWriter một lần duy nhất với kích thước của khung hình ASCII đầu tiên
                    if frame_count == 0:
                        f_height, f_width, _ = frame_to_write.shape
                        out = cv2.VideoWriter(output_temp.name, fourcc, 15, (f_width, f_height))
                        
                    # Ghi vào file video output
                    out.write(frame_to_write)
                    
                    # Cập nhật preview trên giao diện web
                    st_frame.image(ascii_frame, channels="RGB")
                    frame_count += 1
                
                # Giải phóng tài nguyên
                cap.release()
                out.release()
                
                # Thông báo thành công và nút tải về
                st.success(f"Xử lý hoàn tất {frame_count} khung hình!")
                
                # Nút tải về cho video
                with open(output_temp.name, "rb") as f:
                    st.download_button("Tải kết quả (MP4)", f, file_name="ascii_video.mp4", mime="video/mp4")
