import os
import json
from datetime import datetime
from google.genai import types

FILE_MEMORI = "memori_alam.json"
FILE_RIWAYAT = "riwayat_chat.json"

def load_memori() -> list[str]:
    if os.path.exists(FILE_MEMORI):
        try:
            with open(FILE_MEMORI, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return ["Pacar user bernama Eha Soleha."]

def save_memori(list_memori: list[str]):
    with open(FILE_MEMORI, "w", encoding="utf-8") as f:
        json.dump(list_memori, f, ensure_ascii=False, indent=2)

# --- MANAJEMEN RIWAYAT OBROLAN (MULTI-SESSION) ---

def load_semua_sesi() -> dict:
    if os.path.exists(FILE_RIWAYAT):
        try:
            with open(FILE_RIWAYAT, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
    return {}

def save_sesi(session_id: str, title: str, messages: list[dict]):
    semua = load_semua_sesi()
    # Filter data biner gambar mentah agar file JSON tetap ringan dan valid
    clean_messages = []
    for m in messages:
        clean_messages.append({
            "role": m["role"],
            "content": m.get("content", ""),
            "file_name": m.get("file_name"),
            "design_html": m.get("design_html")
        })
    semua[session_id] = {
        "title": title,
        "updated_at": datetime.now().strftime("%d/%m %H:%M"),
        "messages": clean_messages
    }
    with open(FILE_RIWAYAT, "w", encoding="utf-8") as f:
        json.dump(semua, f, ensure_ascii=False, indent=2)

def hapus_sesi(session_id: str):
    semua = load_semua_sesi()
    if session_id in semua:
        del semua[session_id]
        with open(FILE_RIWAYAT, "w", encoding="utf-8") as f:
            json.dump(semua, f, ensure_ascii=False, indent=2)

# --- FUNCTION CALLING TOOLS ---

def simpan_fakta_baru(fakta: str) -> str:
    """Menyimpan fakta atau informasi penting baru tentang user ke dalam memori permanen.
    Gunakan fungsi ini setiap kali user memberitahu info pribadi, preferensi, nama orang terdekat, jadwal, atau meminta untuk mencatat/mengingat sesuatu.
    
    Args:
        fakta: Kalimat ringkas fakta yang harus diingat.
    """
    data = load_memori()
    if fakta not in data:
        data.append(fakta)
        save_memori(data)
        return f"Berhasil mencatat permanen: '{fakta}'"
    return f"Fakta '{fakta}' sudah ada di memori."

def hapus_fakta_lama(kata_kunci: str) -> str:
    """Menghapus fakta dari memori permanen jika user meminta melupakan atau mengubah informasi lama.
    
    Args:
        kata_kunci: Kata kunci dari fakta yang ingin dihapus.
    """
    data = load_memori()
    data_baru = [item for item in data if kata_kunci.lower() not in item.lower()]
    if len(data_baru) < len(data):
        save_memori(data_baru)
        return f"Berhasil menghapus catatan yang mengandung '{kata_kunci}'."
    return f"Tidak ditemukan catatan dengan kata kunci '{kata_kunci}'."

def get_chat_config() -> types.GenerateContentConfig:
    memori_terkini = load_memori()
    daftar_fakta = "\n".join([f"- {m}" for m in memori_terkini]) if memori_terkini else "- Belum ada catatan."

    system_instruction = (
        "Nama kamu adalah 'Si Alam' dengan gelar 'Sang Pengendali Alam Semesta'. "
        "Kamu adalah asisten AI pribadi yang cerdas, santai, sedikit jenaka, dan to-the-point. "
        "Gunakan bahasa Indonesia sehari-hari yang natural.\n\n"
        "ATURAN MEMORI:\n"
        "1. Jika user memberi fakta baru atau bilang 'catat'/'inget', panggil `simpan_fakta_baru`.\n"
        "2. Gunakan daftar FAKTA PERMANEN berikut dalam percakapan:\n"
        f"{daftar_fakta}"
    )

    return types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.7,
        tools=[simpan_fakta_baru, hapus_fakta_lama],
    )