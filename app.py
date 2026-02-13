import streamlit as st
import os
import tempfile
import numpy as np
import random 
from PIL import Image

# --- FIX 1: AUTO-DETECT VERSI MOVIEPY ---
try:
    from moviepy.editor import (
        AudioFileClip, ImageClip, concatenate_audioclips, 
        VideoClip
    )
except ImportError:
    from moviepy.editor import (
        AudioFileClip, ImageClip, ConcatenateAudioClip, 
        VideoClip
    )
    concatenate_audioclips = ConcatenateAudioClip

# --- Konfigurasi Halaman ---
st.set_page_config(page_title="Audio to Video Maker Pro", layout="wide")

# --- Inisialisasi Session State ---
if 'audio_files' not in st.session_state:
    st.session_state.audio_files = []

# --- LOGIKA BARU: PARTIKEL CUSTOM ---
# Sekarang menerima parameter 'density' (jumlah) dan 'speed_factor' (kecepatan)
def apply_particles_drawing(clip, particle_type='rain', density=200, speed_factor=1.0):
    w, h = clip.size
    
    # 1. Atur Jumlah Partikel sesuai Slider
    n_particles = int(density)
    
    # 2. Atur Posisi Awal
    pos = np.random.rand(n_particles, 2) * [w, h]
    
    # 3. Atur Kecepatan Dasar x Faktor Slider
    base_speed = 15 if particle_type == 'leaves' else 25
    # Variasi kecepatan random + kecepatan dasar
    speeds = np.random.rand(n_particles) * (base_speed * speed_factor) + (10 * speed_factor)
    
    # 4. Tentukan Warna & Ukuran
    if particle_type == 'snow':
        color = np.array([255, 255, 255]) 
        radius = 2
    elif particle_type == 'rain':
        color = np.array([200, 200, 255]) 
        radius = 1
    else: # Leaves
        color = np.array([210, 105, 30]) 
        radius = 3

    # Fungsi Loop Frame
    def filter_frame(get_frame, t):
        # Copy frame asli (RGB)
        img = get_frame(t).copy() 
        
        # Hitung pergerakan Y (Turun)
        current_y = (pos[:, 1] + speeds * t * 20) % h
        current_x = pos[:, 0]
        
        # Gerakan angin (Sinus) khusus daun
        if particle_type == 'leaves':
            current_x = (current_x + np.sin(t * 2 + current_y / 50) * 20) % w
            
        ix = current_x.astype(int)
        iy = current_y.astype(int)
        
        # Gambar titik ke layar
        for x, y in zip(ix, iy):
            if 0 <= y < h and 0 <= x < w:
                img[y, x] = color
                if radius > 1: # Menebalkan titik jika radius besar
                    if 0 <= y+1 < h: img[y+1, x] = color
                    if 0 <= x+1 < w: img[y, x+1] = color

        return img

    return clip.fl(filter_frame)

# --- Fungsi Zoom Ken Burns (High Quality) ---
def zoom_effect(clip, mode='zoom_in', zoom_ratio=1.3):
    w, h = clip.size
    
    def effect(get_frame, t):
        img = get_frame(t)
        progress = t / clip.duration
        
        # Hitung skala zoom saat ini
        if mode == 'zoom_in':
            current_zoom = 1 + (zoom_ratio - 1) * progress
        else: 
            current_zoom = zoom_ratio - (zoom_ratio - 1) * progress
            
        # Hitung dimensi baru
        new_w = int(w / current_zoom)
        new_h = int(h / current_zoom)
        
        im_pil = Image.fromarray(img)
        
        # Center Crop
        left = (w - new_w) / 2
        top = (h - new_h) / 2
        right = (w + new_w) / 2
        bottom = (h + new_h) / 2
        
        im_cropped = im_pil.crop((left, top, right, bottom))
        
        # Resize Halus (LANCZOS)
        try:
            resample_method = Image.Resampling.LANCZOS
        except AttributeError:
            resample_method = Image.ANTIALIAS
            
        im_resized = im_cropped.resize((w, h), resample_method)
        return np.array(im_resized)

    return clip.fl(effect)

# --- UI UTAMA ---
st.title("🎬 Video Maker Pro: Custom Effect")
st.write("Buat video musik dengan kontrol penuh atas partikel dan zoom.")

col1, col2 = st.columns([1, 1.5])

with col1:
    st.header("1. Audio Playlist")
    uploaded_audios = st.file_uploader("Upload Audio (MP3/WAV)", type=['mp3', 'wav'], accept_multiple_files=True)
    
    if uploaded_audios:
        current_names = [f.name for f in st.session_state.audio_files]
        for aud in uploaded_audios:
            if aud.name not in current_names:
                st.session_state.audio_files.append(aud)

    if st.session_state.audio_files:
        c_btn1, c_btn2 = st.columns(2)
        with c_btn1:
            if st.button("🔀 Acak Urutan"):
                random.shuffle(st.session_state.audio_files)
                st.rerun()
        with c_btn2:
            if st.button("🗑️ Hapus Semua"):
                st.session_state.audio_files = []
                st.rerun()

        st.caption("Daftar Lagu:")
        for i, audio in enumerate(st.session_state.audio_files):
            st.text(f"{i+1}. {audio.name}")

    st.markdown("---")
    st.header("2. Visual & Efek")
    bg_image_file = st.file_uploader("Upload Background", type=['jpg', 'jpeg', 'png'])
    
    # --- PENGATURAN PARTIKEL ---
    st.subheader("⚙️ Setting Partikel")
    effect_choice = st.selectbox("Tipe Partikel", ["None", "Hujan (Rain)", "Salju (Snow)", "Daun (Leaves)"])
    
    # Variabel default
    p_density = 200
    p_speed = 1.0
    
    if effect_choice != "None":
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            p_density = st.slider("Jumlah Partikel", min_value=50, max_value=500, value=200, step=10, help="Semakin besar, semakin lebat")
        with col_p2:
            p_speed = st.slider("Kecepatan Gerak", min_value=0.5, max_value=3.0, value=1.0, step=0.1, help="1.0 adalah normal. 2.0 lebih cepat.")

    # --- PENGATURAN ZOOM ---
    st.subheader("🔍 Setting Zoom")
    zoom_choice = st.selectbox("Arah Zoom", ["None", "Zoom In (Maju)", "Zoom Out (Mundur)"])
    
    z_intensity = 1.3
    if zoom_choice != "None":
        z_intensity = st.slider("Level Zoom (Kehalusan)", min_value=1.1, max_value=2.0, value=1.3, step=0.1, help="1.1 = Zoom dikit, 2.0 = Zoom banget")

    output_name = st.text_input("Nama File Output", "video_keren.mp4")

with col2:
    st.header("Preview & Render")
    
    if bg_image_file:
        st.image(bg_image_file, caption="Preview Background", use_container_width=True)
    else:
        st.info("Upload background untuk melihat preview.")
    
    st.markdown("---")

    if st.session_state.audio_files and bg_image_file:
        # Tombol Render
        if st.button("🚀 PROSES VIDEO (High Quality)", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            try:
                temp_dir = tempfile.mkdtemp()
                
                # 1. PROSES AUDIO
                status_text.text("Menggabungkan Audio...")
                audio_clips = []
                for aud_file in st.session_state.audio_files:
                    path = os.path.join(temp_dir, aud_file.name)
                    with open(path, "wb") as f:
                        f.write(aud_file.getbuffer())
                    audio_clips.append(AudioFileClip(path))
                
                final_audio = concatenate_audioclips(audio_clips)
                duration = final_audio.duration
                progress_bar.progress(20)
                
                # 2. PROSES GAMBAR
                status_text.text("Memproses Background...")
                img_path = os.path.join(temp_dir, bg_image_file.name)
                with open(img_path, "wb") as f:
                    f.write(bg_image_file.getbuffer())
                
                # Setup Clip
                bg_clip = ImageClip(img_path).set_duration(duration)
                bg_clip = bg_clip.resize(width=1280) # Resolusi HD 720p (Cukup tajam & ringan)
                
                if bg_clip.h % 2 != 0:
                     bg_clip = bg_clip.crop(y2=bg_clip.h-1)
                
                # 3. TERAPKAN ZOOM (Sesuai Slider)
                if zoom_choice == "Zoom In (Maju)":
                    bg_clip = zoom_effect(bg_clip, mode='zoom_in', zoom_ratio=z_intensity)
                elif zoom_choice == "Zoom Out (Mundur)":
                    bg_clip = zoom_effect(bg_clip, mode='zoom_out', zoom_ratio=z_intensity)
                
                progress_bar.progress(40)

                # 4. TERAPKAN PARTIKEL (Sesuai Slider)
                if effect_choice != "None":
                    status_text.text(f"Merender Partikel: {effect_choice} (Jml: {p_density}, Speed: {p_speed}x)...")
                    
                    p_type = 'rain'
                    if "Snow" in effect_choice: p_type = 'snow'
                    if "Leaves" in effect_choice: p_type = 'leaves'
                    
                    # Panggil fungsi dengan parameter custom
                    bg_clip = apply_particles_drawing(
                        bg_clip, 
                        particle_type=p_type, 
                        density=p_density, 
                        speed_factor=p_speed
                    )
                
                # 5. RENDER FINAL
                status_text.text("Final Rendering... (Mungkin agak lama demi kualitas halus)")
                final_video = bg_clip.set_audio(final_audio)
                output_path = os.path.join(temp_dir, output_name)
                
                # Kita gunakan fps=30 agar gerakan zoom & partikel lebih halus (standar video sosmed)
                final_video.write_videofile(
                    output_path, 
                    fps=30, 
                    codec='libx264', 
                    audio_codec='aac',
                    preset='ultrafast', # Gunakan 'medium' jika ingin size lebih kecil tapi render lama
                    logger=None
                )
                
                progress_bar.progress(100)
                st.success("Selesai! Video berhasil dibuat.")
                
                with open(output_path, "rb") as file:
                    st.download_button("⬇️ Download Video Hasil", file, file_name=output_name)
                    
            except Exception as e:
                st.error("Terjadi kesalahan:")
                st.code(str(e))
