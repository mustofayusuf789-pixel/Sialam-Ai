import os
import time
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from memory_manager import load_memori, get_chat_config

load_dotenv()

st.set_page_config(page_title="Si Alam - AI Assistant", page_icon="🌌", layout="centered")
st.title("🌌 Si Alam")
st.caption("Sang Pengendali Alam Semesta • Auto-Retry & Multimodal Upload")

@st.cache_resource
def get_client():
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

client = get_client()

# Daftar model urut dari yang utama ke cadangan jika server 503
DAFTAR_MODEL = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash"
]

def kirim_dengan_auto_retry(isi_pesan, history_sekarang):
    error_terakhir = None
    for nama_model in DAFTAR_MODEL:
        # Coba maksimal 2 kali per model sebelum pindah ke model cadangan
        for percobaan in range(2):
            try:
                chat = client.chats.create(
                    model=nama_model,
                    config=get_chat_config(),
                    history=history_sekarang
                )
                response = chat.send_message(isi_pesan)
                return response.text, chat.get_history()
            except Exception as e:
                error_terakhir = e
                pesan_err = str(e)
                # Jika 503 (padat) atau 429 (limit sementara), tunggu 1.5 detik lalu ulangi
                if "503" in pesan_err or "429" in pesan_err or "UNAVAILABLE" in pesan_err:
                    time.sleep(1.5)
                    continue
                # Jika model 404 tidak tersedia di akun ini, langsung lompat ke model berikutnya
                elif "404" in pesan_err or "NOT_FOUND" in pesan_err:
                    break
                else:
                    raise e
    raise error_terakhir

if "messages" not in st.session_state:
    st.session_state.messages = []
if "sdk_history" not in st.session_state:
    st.session_state.sdk_history = []

# Sidebar: Buku Takdir
with st.sidebar:
    st.header("🧠 Buku Takdir (Sinkron)")
    st.caption("Otomatis terisi saat lo cerita di Chat maupun Terminal:")
    
    for item in load_memori():
        st.info(f"📌 {item}")

    if st.button("🔄 Sinkronkan Buku Takdir", use_container_width=True):
        st.rerun()

    st.divider()
    if st.button("🗑️ Bersihkan Layar Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.sdk_history = []
        st.rerun()

# Tampilkan riwayat chat di layar
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("file_name"):
            st.caption(f"📎 Lampiran: **{msg['file_name']}**")
        if msg.get("image_bytes"):
            st.image(msg["image_bytes"], width=300)
        if msg.get("content"):
            st.markdown(msg["content"])

# Input Chat + Tombol Upload File
submission = st.chat_input(
    "Ketik pesan atau upload foto/PDF soal di sini...",
    accept_file=True,
    file_type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "csv", "py", "php", "js"]
)

if submission:
    prompt_text = submission.text or ""
    uploaded_files = submission.files or []

    isi_pesan_gemini = []
    file_name_ui = None
    image_bytes_ui = None

    if uploaded_files:
        file_obj = uploaded_files[0]
        file_bytes = file_obj.getvalue()
        mime_type = file_obj.type or "application/octet-stream"
        file_name_ui = file_obj.name

        isi_pesan_gemini.append(
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type)
        )

        if mime_type.startswith("image/"):
            image_bytes_ui = file_bytes

        if not prompt_text.strip():
            prompt_text = "Tolong analisis, baca, atau kerjakan isi file yang saya lampirkan ini."

    if prompt_text.strip():
        isi_pesan_gemini.append(prompt_text)

    st.session_state.messages.append({
        "role": "user",
        "content": prompt_text,
        "file_name": file_name_ui,
        "image_bytes": image_bytes_ui
    })

    with st.chat_message("user"):
        if file_name_ui:
            st.caption(f"📎 Lampiran: **{file_name_ui}**")
        if image_bytes_ui:
            st.image(image_bytes_ui, width=300)
        st.markdown(prompt_text)

    with st.chat_message("assistant"):
        with st.spinner("Si Alam sedang berpikir..."):
            try:
                jawaban, history_baru = kirim_dengan_auto_retry(
                    isi_pesan_gemini,
                    st.session_state.sdk_history
                )
                
                st.markdown(jawaban)
                st.session_state.messages.append({"role": "assistant", "content": jawaban})
                st.session_state.sdk_history = history_baru
                st.rerun()
                
            except Exception as e:
                st.error(f"Semua jalur server sedang penuh, coba beberapa saat lagi: {e}")