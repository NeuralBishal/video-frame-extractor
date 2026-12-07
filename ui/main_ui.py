"""
Main UI Components - No YouTube
"""
import streamlit as st
import os
import tempfile
import time

from src.utils import check_ffmpeg
from src.audio_processor import (
    transcribe_audio, 
    extract_audio_from_video,
    get_language_name,
    get_language_flag
)
from src.video_processor import *
from src.text_processor import *
from src.document_generator import *
from .components import *


def render_header():
    """Render the main header"""
    st.markdown("""
    <div class="main-header">
        <h1>🎬 Video Frame Extractor Pro</h1>
        <p>Extract frames, generate documents, and create audio from your videos</p>
    </div>
    """, unsafe_allow_html=True)


def render_features():
    """Render feature cards"""
    col1, col2, col3, col4 = st.columns(4)

    features = [
        ("📤", "Easy Upload", "Upload any video file to get started"),
        ("⚙️", "Customizable", "Adjust interval, quality & resize options"),
        ("📥", "Bulk Download", "Download all frames as ZIP archive"),
        ("📄", "Smart Documents", "PDF, PPTX & Audio from video content")
    ]

    for col, (icon, title, desc) in zip([col1, col2, col3, col4], features):
        with col:
            feature_card(icon, title, desc)


def render_video_input():
    """Render video input section - File Upload Only"""
    st.markdown("## 📁 Upload Video")

    # Initialize a counter for the uploader key if it doesn't exist
    if "uploader_key_counter" not in st.session_state:
        st.session_state["uploader_key_counter"] = 0

    # Use the counter in the key. When the counter changes, the widget resets.
    uploaded_file = st.file_uploader(
        "Choose a video file",
        type=['mp4', 'avi', 'mov', 'mkv', 'webm', 'flv', 'm4v'],
        help="Supported formats: MP4, AVI, MOV, MKV, WEBM, FLV",
        key=f"video_uploader_{st.session_state['uploader_key_counter']}"
    )

    video_path = None
    video_filename = None

    if uploaded_file:
        with st.spinner("Loading video..."):
            ext = os.path.splitext(uploaded_file.name)[1] or ".mp4"
            tfile = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
            tfile.write(uploaded_file.read())
            video_path = tfile.name
            video_filename = uploaded_file.name
        success_badge(f"✅ Loaded: {uploaded_file.name}")

        # ============================================
        # NEW: Detect language immediately on upload
        # ============================================
        if st.session_state.get('detected_lang_name') is None:
            with st.spinner("🔍 Detecting spoken language..."):
                try:
                    audio_path = extract_audio_from_video(video_path)
                    if audio_path and os.path.exists(audio_path):
                        result = transcribe_audio(audio_path, language=None)
                        detected_lang = result.get("detected_language", "unknown")
                        
                        if detected_lang != "unknown":
                            st.session_state["detected_lang_name"] = get_language_name(detected_lang)
                            st.session_state["detected_lang_flag"] = get_language_flag(detected_lang)
                            
                        if os.path.exists(audio_path):
                            os.unlink(audio_path)
                except Exception as e:
                    st.warning(f"Could not pre-detect language: {str(e)}")

    return video_path, video_filename

def render_video_info(video_info):
    """Render video information"""
    st.markdown("## 📊 Video Information")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🎞️ Total Frames", f"{video_info['total_frames']:,}")
    with col2:
        st.metric("⚡ FPS", f"{video_info['fps']:.2f}")
    with col3:
        st.metric("⏱️ Duration", f"{video_info['duration']:.1f}s")
    with col4:
        st.metric("📐 Resolution", f"{video_info['width']}×{video_info['height']}")


def render_real_time_subtitles(video_path):
    """Render subtitle generator panel"""
    st.markdown("---")
    st.markdown("## 🎙️ Subtitle Generator")
    st.markdown("*Generate subtitles from your video using Groq Whisper*")

    col1, col2 = st.columns([2, 1])
    with col1:
        enable = st.checkbox("🔴 Enable Subtitle Generation", value=False)
    with col2:
        if enable:
            subtitle_mode = st.selectbox(
                "Display mode",
                ["Plain English (Simplified)", "Original text", "Key phrases only"],
            )

    if enable:
        render_subtitle_player(video_path, subtitle_mode)


def render_subtitle_player(video_path, subtitle_mode="Plain English (Simplified)"):
    """Render subtitle player using Groq Whisper"""
    st.markdown("### 📝 Live Subtitles")
    current_subtitle_placeholder = st.empty()

    if 'subtitle_history' not in st.session_state:
        st.session_state.subtitle_history = []

    def update_subtitle(text):
        if not text:
            return
        st.session_state.subtitle_history.append({
            'time': time.strftime("%H:%M:%S"),
            'text': text,
        })
        if len(st.session_state.subtitle_history) > 10:
            st.session_state.subtitle_history = st.session_state.subtitle_history[-10:]

        current_subtitle_placeholder.markdown(
            f'<div class="subtitle-box">🎯 {text}</div>',
            unsafe_allow_html=True,
        )

    if st.button("🎬 Generate Subtitles", use_container_width=True):
        if not check_ffmpeg():
            st.error("FFmpeg is not installed.")
            return

        with st.spinner("Transcribing with Groq Whisper..."):
            try:
                audio_path = extract_audio_from_video(video_path)
                if not audio_path or not os.path.exists(audio_path):
                    st.error("Audio extraction failed")
                    return

                result = transcribe_audio(audio_path)

                for segment in result["segments"]:
                    text = segment["text"]
                    if subtitle_mode == "Plain English (Simplified)":
                        from src.text_processor import simplify_english
                        text = simplify_english(text)
                    elif subtitle_mode == "Key phrases only":
                        # Very small "key phrases" filter: keep sentences with keywords
                        keywords = ("important", "key", "remember", "note", "crucial")
                        if not any(k in text.lower() for k in keywords):
                            continue

                    update_subtitle(text)
                    time.sleep(0.1)

                os.unlink(audio_path)
                success_badge("✅ Subtitle generation complete!")
            except Exception as e:
                st.error(f"Error: {str(e)}")