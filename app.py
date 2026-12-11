import os
import time
import uuid
import urllib.parse
import requests
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from memory_manager import (
    load_memori,
    simpan_fakta_baru,
    hapus_fakta_lama,
    load_semua_sesi,
    save_sesi,
    hapus_sesi,
)

load_dotenv()

st.set_page_config(page_title="Si Alam - AI Assistant", page_icon="🌌", layout="centered")
st.title("🌌 Si Alam")
st.caption("Sang Pengendali Alam Semesta • Auto-Memory, Multimodal & FLUX Image Gen")

@st.cache_resource
def get_client():
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

client = get_client()

DAFTAR_MODEL = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash"
]

# --- TOOL PEMBUAT GAMBAR MULTI-ENGINE (HF FLUX -> HF SDXL -> POLLINATIONS) ---
def buat_gambar_ai(deskripsi_gambar_inggris: str) -> str:
    """Menghasilkan atau membuat gambar baru dari deskripsi teks (poster, banner, ilustrasi, foto, logo, desain grafis).
    Gunakan fungsi ini SETIAP KALI user meminta dibuatkan gambar, desain visual, banner, poster, atau ilustrasi.

    Args:
        deskripsi_gambar_inggris: Deskripsi visual yang sangat detail dalam bahasa Inggris (gaya desain, komposisi, pencahayaan, warna). Jika ada teks/tulisan di dalam desain, wajib diapit tanda kutip ganda seperti text "SELAMAT DATANG".
    """
    hf_token = os.getenv("HF_TOKEN")
    log_error = []

    # 1. Jalur Utama: Hugging Face FLUX.1-schnell & SDXL
    if hf_token:
        hf_models = [
            "black-forest-labs/FLUX.1-schnell",
            "stabilityai/stable-diffusion-xl-base-1.0"
        ]
        headers = {
            "Authorization": f"Bearer {hf_token}",
            "Content-Type": "application/json"
        }
        payload = {"inputs": deskripsi_gambar_inggris}

        for model_id in hf_models:
            api_url = f"https://router.huggingface.co/hf-inference/models/{model_id}"
            try:
                res = requests.post(api_url, headers=headers, json=payload, timeout=45)
                if res.status_code == 200 and res.headers.get("content-type", "").startswith("image/"):
                    st.session_state.generated_image_bytes = res.content
                    return f"Gambar berhasil dibuat menggunakan {model_id} dan sudah ditampilkan ke layar user."
                elif res.status_code == 503:
                    time.sleep(4)
                    res = requests.post(api_url, headers=headers, json=payload, timeout=45)
                    if res.status_code == 200 and res.headers.get("content-type", "").startswith("image/"):
                        st.session_state.generated_image_bytes = res.content
                        return f"Gambar berhasil dibuat menggunakan {model_id} dan sudah ditampilkan ke layar user."
                log_error.append(f"{model_id} ({res.status_code}): {res.text[:80]}")
            except Exception as e:
                log_error.append(f"{model_id}: {str(e)}")

    # 2. Jalur Cadangan Otomatis: Pollinations Flux
    try:
        prompt_encoded = urllib.parse.quote(deskripsi_gambar_inggris)
        fallback_url = f"https://image.pollinations.ai/prompt/{prompt_encoded}?width=1280&height=720&model=flux&nologo=true"
        res_fb = requests.get(fallback_url, timeout=45)
        if res_fb.status_code == 200 and res_fb.content:
            st.session_state.generated_image_bytes = res_fb.content
            return "Gambar berhasil dibuat melalui jalur cadangan dan sudah ditampilkan ke layar user."
        log_error.append(f"Fallback ({res_fb.status_code})")
    except Exception as e:
        log_error.append(f"Fallback: {str(e)}")

    return f"Semua server gambar gagal merespons. Detail teknis: {' | '.join(log_error)}"

def get_web_chat_config() -> types.GenerateContentConfig:
    memori_terkini = load_memori()
    daftar_fakta = "\n".join([f"- {m}" for m in memori_terkini]) if memori_terkini else "- Belum ada catatan."

    system_instruction = (
        "Nama kamu adalah 'Si Alam' dengan gelar 'Sang Pengendali Alam Semesta'. "
        "Kamu adalah asisten AI pribadi yang cerdas, santai, sedikit jenaka, dan to-the-point. "
        "Gunakan bahasa Indonesia sehari-hari yang natural.\n\n"
        "ATURAN TOOLS:\n"
        "1. Jika user memberi fakta baru atau minta 'catat'/'inget', panggil `simpan_fakta_baru`.\n"
        "2. Jika user minta dibuatkan gambar, banner, poster, logo, atau ilustrasi, WAJIB panggil tool `buat_gambar_ai`. "
        "Tulis `deskripsi_gambar_inggris` dengan sangat detail dalam bahasa Inggris (misalnya: 'professional modern event banner graphic design, clean typography, rich navy blue and gold geometric accents, 3D lighting, high resolution, with bold clear text \"SELAMAT DATANG\" centered'). "
        "Jika tool mengembalikan pesan gagal, sampaikan detail teknisnya ke user agar mudah diperbaiki.\n"
        "3. Gunakan daftar FAKTA PERMANEN berikut dalam percakapan:\n"
        f"{daftar_fakta}"
    )

    return types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.7,
        tools=[simpan_fakta_baru, hapus_fakta_lama, buat_gambar_ai],
    )

def bangun_ulang_history_sdk(messages_list: list[dict]) -> list[types.Content]:
    history = []
    for m in messages_list:
        role = "user" if m["role"] == "user" else "model"
        teks = m.get("content", "").strip()
        if teks:
            history.append(
                types.Content(role=role, parts=[types.Part.from_text(text=teks)])
            )
    return history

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

# --- INISIALISASI SESI AKTIF ---
semua_sesi = load_semua_sesi()

if "current_session_id" not in st.session_state:
    if semua_sesi:
        id_terakhir = list(semua_sesi.keys())[-1]
        st.session_state.current_session_id = id_terakhir
        st.session_state.messages = semua_sesi[id_terakhir]["messages"]
        st.session_state.sdk_history = bangun_ulang_history_sdk(st.session_state.messages)
    else:
        st.session_state.current_session_id = str(uuid.uuid4())[:8]
        st.session_state.messages = []
        st.session_state.sdk_history = []

if "generated_image_bytes" not in st.session_state:
    st.session_state.generated_image_bytes = None

# --- SIDEBAR: RIWAYAT CHAT & BUKU TAKDIR ---
with st.sidebar:
    if st.button("➕ Chat Baru", type="primary", use_container_width=True):
        st.session_state.current_session_id = str(uuid.uuid4())[:8]
        st.session_state.messages = []
        st.session_state.sdk_history = []
        st.rerun()

    st.subheader("💬 Riwayat Obrolan")
    if not semua_sesi:
        st.caption("Belum ada riwayat tersimpan.")
    else:
        for sid, data_sesi in reversed(list(semua_sesi.items())):
            col1, col2 = st.columns([5, 1])
            is_active = (sid == st.session_state.current_session_id)
            label_tombol = f"{'🟢' if is_active else '💭'} {data_sesi['title']}"
            
            with col1:
                if st.button(label_tombol, key=f"open_{sid}", use_container_width=True):
                    st.session_state.current_session_id = sid
                    st.session_state.messages = data_sesi["messages"]
                    st.session_state.sdk_history = bangun_ulang_history_sdk(data_sesi["messages"])
                    st.rerun()
            with col2:
                if st.button("🗑️", key=f"del_{sid}", help="Hapus obrolan ini"):
                    hapus_sesi(sid)
                    if is_active:
                        st.session_state.current_session_id = str(uuid.uuid4())[:8]
                        st.session_state.messages = []
                        st.session_state.sdk_history = []
                    st.rerun()

    st.divider()
    st.subheader("🧠 Buku Takdir (Sinkron)")
    for item in load_memori():
        st.info(f"📌 {item}")

# --- TAMPILKAN ISI CHAT AKTIF ---
for idx, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        if msg.get("file_name"):
            st.caption(f"📎 Lampiran: **{msg['file_name']}**")
        if msg.get("image_bytes"):
            st.image(msg["image_bytes"], use_container_width=True)
            if msg["role"] == "assistant":
                st.download_button(
                    label="⬇️ Download Gambar (HD)",
                    data=msg["image_bytes"],
                    file_name=f"si_alam_{st.session_state.current_session_id}_{idx}.png",
                    mime="image/png",
                    key=f"dl_{st.session_state.current_session_id}_{idx}"
                )
        if msg.get("content"):
            st.markdown(msg["content"])

# --- INPUT CHAT + UPLOAD FILE ---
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
        with st.spinner("Si Alam sedang meracik jawaban & gambar..."):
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

                judul_sesi = st.session_state.messages[0]["content"][:32]
                if len(st.session_state.messages[0]["content"]) > 32:
                    judul_sesi += "..."
                save_sesi(st.session_state.current_session_id, judul_sesi, st.session_state.messages)

                st.rerun()
                
            except Exception as e:
                st.error(f"Semua jalur server sedang penuh, coba beberapa saat lagi: {e}")