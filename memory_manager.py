import os
import json
from google.genai import types

FILE_MEMORI = "memori_alam.json"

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

# --- FUNCTION CALLING TOOLS (Tangan Ajaib Si Alam) ---

def simpan_fakta_baru(fakta: str) -> str:
    """Menyimpan fakta atau informasi penting baru tentang user ke dalam memori permanen.
    Gunakan fungsi ini setiap kali user memberitahu info pribadi, preferensi, nama orang terdekat, jadwal, atau meminta untuk mencatat/mengingat sesuatu.
    
    Args:
        fakta: Kalimat ringkas fakta yang harus diingat (contoh: 'User suka ngoding Laravel', 'Ulang tahun pacar tanggal 10 Mei').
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
    """Selalu membaca memori terbaru dari file agar terminal & web selalu sinkron."""
    memori_terkini = load_memori()
    daftar_fakta = "\n".join([f"- {m}" for m in memori_terkini]) if memori_terkini else "- Belum ada catatan."

    system_instruction = (
        "Nama kamu adalah 'Si Alam' dengan gelar 'Sang Pengendali Alam Semesta'. "
        "Kamu adalah asisten AI pribadi yang cerdas, santai, sedikit jenaka, dan to-the-point. "
        "Gunakan bahasa Indonesia sehari-hari yang natural.\n\n"
        "ATURAN MEMORI:\n"
        "1. Kamu punya akses ke tool `simpan_fakta_baru` dan `hapus_fakta_lama`.\n"
        "2. Jika user memberitahu fakta baru tentang dirinya, kesukaannya, orang terdekat, atau bilang 'catat'/'inget', "
        "WAJIB panggil `simpan_fakta_baru` secara otomatis lalu konfirmasi ke user dengan gaya santaimu.\n"
        "3. Gunakan daftar FAKTA PERMANEN di bawah ini untuk menjawab pertanyaan user:\n"
        f"{daftar_fakta}"
    )

    return types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.7,
        tools=[simpan_fakta_baru, hapus_fakta_lama],
    )