import os
import sys
from dotenv import load_dotenv
from google import genai
from memory_manager import get_chat_config

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("[Error]: GEMINI_API_KEY belum diisi di file .env!")
    sys.exit(1)

client = genai.Client(api_key=api_key)

# Menyimpan riwayat obrolan sesi terminal
riwayat_chat = []

print("==========================================================")
print("🌌 Si Alam (Terminal Mode) Siap!")
print("   - Memori otomatis sinkron dengan versi Web")
print("   - Ketik 'reset' untuk bersihkan layar obrolan")
print("   - Ketik 'exit' untuk keluar")
print("==========================================================\n")

while True:
    try:
        user_input = input("Lo: ")
    except (KeyboardInterrupt, EOFError):
        print("\n\nSi Alam: Sip bos, semesta istirahat dulu!")
        break

    perintah = user_input.strip().lower()

    if perintah in ["exit", "keluar", "quit"]:
        print("\nSi Alam: Sip bos, semesta istirahat dulu!")
        break

    if perintah == "reset":
        riwayat_chat = []
        print("\n[Sistem]: Layar obrolan di-reset (Buku Takdir tetap aman).\n")
        continue

    if not user_input.strip():
        continue

    print("Si Alam: ", end="", flush=True)

    try:
        # Buat sesi dengan memori JSON terbaru + riwayat obrolan saat ini
        chat = client.chats.create(
            model="gemini-3.5-flash-lite",
            config=get_chat_config(),
            history=riwayat_chat
        )
        
        response = chat.send_message(user_input)
        print(response.text + "\n")
        
        # Update riwayat sesi
        riwayat_chat = chat.get_history()
        
    except Exception as e:
        print(f"\n[Error]: {e}\n")