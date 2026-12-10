import os
import time
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from memory_manager import load_memori, simpan_fakta_baru, hapus_fakta_lama

load_dotenv()

st.set_page_config(page_title="Si Alam - AI Assistant", page_icon="🌌", layout="centered")
st.title("🌌 Si Alam")
st.caption("Sang Pengendali Alam Semesta • Auto-Memory, Multimodal & Image Gen")

@st.cache_resource
def get_client():
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

client = get_client()

DAFTAR_MODEL = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash"
]

# --- TOOL PEMBUAT GAMBAR ---
def buat_gambar_ai(deskripsi_gambar_inggris: str) -> str:
    """Menghasilkan atau membuat gambar baru dari deskripsi teks (poster, banner, ilustrasi, foto, logo).
    Gunakan fungsi ini setiap kali user meminta dibuatkan gambar, desain visual, banner, atau ilustrasi.

    Args:
        deskripsi_gambar_inggris: Terjemahkan dan perjelas permintaan gambar user ke dalam bahasa Inggris yang detail (gaya visual, warna, komposisi, pencahayaan).
    """
    try:
        # Coba pakai Imagen 3 dulu
        result = client.models.generate_images(
            model="imagen-3.0-generate-002",
            prompt=deskripsi_gambar_inggris,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                output_mime_type="image/png",
                aspect_ratio="16:9",
            )
        )
        for generated_image in result.generated_images:
            st.session_state.generated_image_bytes = generated_image.image.image_bytes
            return "Gambar berhasil dibuat dan sudah ditampilkan ke layar user."
    except Exception as e1:
        # Fallback jika Imagen tidak aktif di tier API key, gunakan Gemini multimodal image
        try:
            res = client.models.generate_content(
                model="gemini-2.5-flash-image",
                contents=deskripsi_gambar_inggris,
                config=types.GenerateContentConfig(response_modalities=["IMAGE"])
            )
            for part in res.candidates[0].content.parts:
                if part.inline_data:
                    st.session_state.generated_image_bytes = part.inline_data.data
                    return "Gambar berhasil dibuat dan sudah ditampilkan ke layar user."
        except Exception as e2:
            return f"Gagal membuat gambar karena limit API tier saat ini: {e1} | {e2}"
    return "Gagal menghasilkan gambar."

def get_web_chat_config() -> types.GenerateContentConfig:
    memori_terkini = load_memori()
    daftar_fakta = "\n".join([f"- {m}" for m in memori_terkini]) if memori_terkini else "- Belum ada catatan."

    system_instruction = (
        "Nama kamu adalah 'Si Alam' dengan gelar 'Sang Pengendali Alam Semesta'. "
        "Kamu adalah asisten AI pribadi yang cerdas, santai, sedikit jenaka, dan to-the-point. "
        "Gunakan bahasa Indonesia sehari-hari yang natural.\n\n"
        "ATURAN TOOLS:\n"
        "1. Jika user memberi fakta baru atau minta 'catat'/'inget', panggil `simpan_fakta_baru`.\n"
        "2. Jika user minta dibuatkan gambar, banner, desain, atau ilustrasi, WAJIB panggil tool `buat_gambar_ai` dengan prompt bahasa Inggris yang detail, jangan bilang tidak bisa.\n"
        "3. Gunakan daftar FAKTA PERMANEN berikut dalam percakapan:\n"
        f"{daftar_fakta}"
    )

    return types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.7,
        tools=[simpan_fakta_baru, hapus_fakta_lama, buat_gambar_ai],
    )

def kirim_dengan_auto_retry(isi_pesan, history_sekarang):
    error_terakhir = None
    for nama_model in DAFTAR_MODEL:
        for percobaan in range(2):
            try:
                chat = client.chats.create(
                    model=nama_model,
                    config=get_web_chat_config(),
                    history=history_sekarang
                )
                response = chat.send_message(isi_pesan)
                return response.text, chat.get_history()
            except Exception as e:
                error_terakhir = e
                pesan_err = str(e)
                if "503" in pesan_err or "429" in pesan_err or "UNAVAILABLE" in pesan_err:
                    time.sleep(1.5)
                    continue
                elif "404" in pesan_err or "NOT_FOUND" in pesan_err:
                    break
                else:
                    raise e
    raise error_terakhir

if "messages" not in st.session_state:
    st.session_state.messages = []
if "sdk_history" not in st.session_state:
    st.session_state.sdk_history = []
if "generated_image_bytes" not in st.session_state:
    st.session_state.generated_image_bytes = None

# Sidebar: Buku Takdir
with st.sidebar:
    st.header("🧠 Buku Takdir (Sinkron)")
    st.caption("Otomatis terisi saat lo cerita di Chat:")
    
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
for idx, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        if msg.get("file_name"):
            st.caption(f"📎 Lampiran: **{msg['file_name']}**")
        if msg.get("image_bytes"):
            st.image(msg["image_bytes"], use_container_width=True)
            if msg["role"] == "assistant":
                st.download_button(
                    label="⬇️ Download Gambar",
                    data=msg["image_bytes"],
                    file_name=f"si_alam_design_{idx}.png",
                    mime="image/png",
                    key=f"dl_{idx}"
                )
        if msg.get("content"):
            st.markdown(msg["content"])

# Input Chat + Tombol Upload File
submission = st.chat_input(
    "Ketik pesan, minta buatin gambar, atau upload file...",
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
        with st.spinner("Si Alam sedang meracik jawaban..."):
            try:
                st.session_state.generated_image_bytes = None
                jawaban, history_baru = kirim_dengan_auto_retry(
                    isi_pesan_gemini,
                    st.session_state.sdk_history
                )
                
                hasil_gambar = st.session_state.generated_image_bytes
                if hasil_gambar:
                    st.image(hasil_gambar, use_container_width=True)
                
                st.markdown(jawaban)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": jawaban,
                    "image_bytes": hasil_gambar
                })
                st.session_state.sdk_history = history_baru
                st.rerun()
                
            except Exception as e:
                st.error(f"Semua jalur server sedang penuh, coba beberapa saat lagi: {e}")