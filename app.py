import os
import time
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from google import genai
from google.genai import types
from memory_manager import load_memori, simpan_fakta_baru, hapus_fakta_lama

load_dotenv()

st.set_page_config(page_title="Si Alam - AI Assistant", page_icon="🌌", layout="centered")
st.title("🌌 Si Alam")
st.caption("Sang Pengendali Alam Semesta • Auto-Memory, Multimodal & Canvas Designer")

@st.cache_resource
def get_client():
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

client = get_client()

DAFTAR_MODEL = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash"
]

# --- TOOL CANVAS DESIGNER (HTML/CSS + AUTO PNG DOWNLOAD) ---
def render_desain_banner(kode_html_css: str, judul_desain: str = "desain_si_alam") -> str:
    """Merender desain visual (banner, poster, kartu ucapan, sertifikat, spanduk) menggunakan HTML & CSS modern yang tajam, presisi, dan bebas typo.
    Gunakan fungsi ini SETIAP KALI user meminta dibuatkan desain banner, poster, spanduk, kartu, atau visual grafis yang mengandung teks.

    Args:
        kode_html_css: Kode HTML & CSS lengkap (termasuk Google Fonts jika perlu) untuk elemen desain utama berukuran proporsional (misal width: 100%; aspect-ratio: 16/9 atau 4/5, padding rapi, gradasi elegan, tipografi tegas). Jangan sertakan tag <html> atau <body>, cukup langsung <style> dan <div id="canvas-area">...</div>.
        judul_desain: Nama file singkat tanpa spasi untuk tombol download PNG (contoh: banner_selamat_datang).
    """
    st.session_state.generated_html = {
        "code": kode_html_css,
        "filename": judul_desain
    }
    return "Desain banner/poster HD telah berhasil dirender ke layar user lengkap dengan tombol Download PNG."

def tampilkan_canvas_dengan_download(html_code: str, filename: str, uid: str):
    """Membungkus HTML desain user dengan html2canvas agar bisa di-download langsung jadi file PNG."""
    full_widget = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; }}
            body {{ background: transparent; font-family: system-ui, -apple-system, sans-serif; }}
            #capture-wrapper {{
                width: 100%;
                overflow: hidden;
                border-radius: 12px;
                box-shadow: 0 8px 24px rgba(0,0,0,0.15);
            }}
            .btn-dl {{
                margin-top: 10px;
                padding: 8px 16px;
                background: #ff4b4b;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                display: inline-flex;
                align-items: center;
                gap: 6px;
            }}
            .btn-dl:hover {{ background: #e03e3e; }}
        </style>
    </head>
    <body>
        <div id="capture-wrapper">
            {html_code}
        </div>
        <button class="btn-dl" onclick="downloadPNG()">⬇️ Download PNG (HD)</button>

        <script>
            function downloadPNG() {{
                const target = document.getElementById('capture-wrapper');
                html2canvas(target, {{ scale: 2, useCORS: true }}).then(canvas => {{
                    const link = document.createElement('a');
                    link.download = '{filename}_{uid}.png';
                    link.href = canvas.toDataURL('image/png');
                    link.click();
                }});
            }}
        </script>
    </body>
    </html>
    """
    components.html(full_widget, height=440, scrolling=False)

def get_web_chat_config() -> types.GenerateContentConfig:
    memori_terkini = load_memori()
    daftar_fakta = "\n".join([f"- {m}" for m in memori_terkini]) if memori_terkini else "- Belum ada catatan."

    system_instruction = (
        "Nama kamu adalah 'Si Alam' dengan gelar 'Sang Pengendali Alam Semesta'. "
        "Kamu adalah asisten AI pribadi yang cerdas, santai, sedikit jenaka, dan to-the-point. "
        "Gunakan bahasa Indonesia sehari-hari yang natural.\n\n"
        "ATURAN TOOLS:\n"
        "1. Jika user memberi fakta baru atau minta 'catat'/'inget', panggil `simpan_fakta_baru`.\n"
        "2. Jika user minta dibuatkan desain banner, poster, spanduk, atau kartu ucapan, WAJIB panggil tool `render_desain_banner`. "
        "Buat kode HTML + CSS yang SANGAT ESTETIK, profesional, modern, pakai Google Fonts (seperti Poppins/Playfair Display/Montserrat), warna gradasi mewah, ornamen geometris CSS yang rapi, dan pastikan seluruh teks bahasa Indonesia ejaannya 100% tepat dan kontras terbaca jelas. Atur container utama dengan width: 100%; height: 370px; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; padding: 32px.\n"
        "3. Gunakan daftar FAKTA PERMANEN berikut dalam percakapan:\n"
        f"{daftar_fakta}"
    )

    return types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.7,
        tools=[simpan_fakta_baru, hapus_fakta_lama, render_desain_banner],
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
if "generated_html" not in st.session_state:
    st.session_state.generated_html = None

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
            st.image(msg["image_bytes"], width=300)
        if msg.get("design_html"):
            tampilkan_canvas_dengan_download(
                msg["design_html"]["code"],
                msg["design_html"]["filename"],
                str(idx)
            )
        if msg.get("content"):
            st.markdown(msg["content"])

# Input Chat + Tombol Upload File
submission = st.chat_input(
    "Ketik pesan, minta buatin desain banner, atau upload file...",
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
        with st.spinner("Si Alam sedang meracik jawaban & desain..."):
            try:
                st.session_state.generated_html = None
                jawaban, history_baru = kirim_dengan_auto_retry(
                    isi_pesan_gemini,
                    st.session_state.sdk_history
                )
                
                hasil_desain = st.session_state.generated_html
                if hasil_desain:
                    tampilkan_canvas_dengan_download(
                        hasil_desain["code"],
                        hasil_desain["filename"],
                        str(len(st.session_state.messages))
                    )
                
                st.markdown(jawaban)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": jawaban,
                    "design_html": hasil_desain
                })
                st.session_state.sdk_history = history_baru
                st.rerun()
                
            except Exception as e:
                st.error(f"Semua jalur server sedang penuh, coba beberapa saat lagi: {e}")