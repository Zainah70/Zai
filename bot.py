import time
import requests
from datetime import datetime
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import os

# ==========================================
# ⚙️ KONFIGURASI BOT TELEGRAM KAU
# ==========================================
TOKEN = "7964651809:AAFXMrLDM2d5A6hAYpsisIZguIDnJvvfFWU"
CHAT_ID = "6065278352"

def hantar_mesej(teks):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": teks}
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print("Gagal hantar Telegram:", e)

def ambil_data_binance():
    # Guna Coingecko sebagai laluan utama (Sebab tak kena sekat di Malaysia)
    try:
        url = "https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd"
        respons = requests.get(url, timeout=10).json()
        return round(float(respons['pax-gold']['usd']), 2)
    except Exception as e:
        print("Coingecko timeout, cuba backup Binance API...")
        
    # Laluan kecemasan kalau Coingecko pula ada masalah
    try:
        url = "https://api.binance.com/api/v3/ticker/price?symbol=PAXGUSDT"
        respons = requests.get(url, timeout=10).json()
        return round(float(respons['price']), 2)
    except Exception as e:
        print("Gagal ambil data dari semua sumber:", e)
        return None

# -----------------------------------------------
# 🌐 TRICK PORT BYPASS (MANDATORI UNTUK RENDER)
# -----------------------------------------------
class WebServerPalsu(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(b"Bot Emas Hybrid Active and Port-Bound Successfully!")

def jalankan_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), WebServerPalsu)
    print(f"Web Server Palsu aktif pada port {port}")
    server.serve_forever()

# Jalankan server palsu di background thread supaya Render tak bising pasal port
threading.Thread(target=jalankan_server, daemon=True).start()
# -----------------------------------------------

# Ambil harga rujukan pertama semasa bot dihidupkan
harga_rujukan = ambil_data_binance()
while not harga_rujukan:
    print("Menunggu data harga pertama...")
    time.sleep(10)
    harga_rujukan = ambil_data_binance()

# Tetapkan julat atap & lantai kekal berdasarkan harga permulaan
lantai = round(harga_rujukan - 25, 2)
atap = round(harga_rujukan + 25, 2)

hantar_mesej(f"🚀 Bot Emas Hybrid Aktif!\n\nHarga Rujukan: ${harga_rujukan}\n🟢 Julat Lantai BUY: ${lantai}\n🔴 Julat Atap SELL: ${atap}")

status_terakhir = None
jam_terakhir = datetime.now().hour

while True:
    try:
        harga_sekarang = ambil_data_binance()
        waktu_sekarang = datetime.now()
        
        if harga_sekarang:
            print(f"[{waktu_sekarang.strftime('%H:%M:%S')}] PAXG: ${harga_sekarang} | L: ${lantai} | A: ${atap}")
            
            # --- FUNGSI HEARTBEAT (Hantar Mesej Setiap Jam) ---
            if waktu_sekarang.hour != jam_terakhir:
                hantar_mesej(f"📊 [HEARTBEAT] Bot Masih Hidup\n\nHarga Semasa: ${harga_sekarang}\nLantai: ${lantai} | Atap: ${atap}")
                jam_terakhir = waktu_sekarang.hour
            
            # --- LOGIK SIGNAL BUY / SELL ---
            if harga_sekarang >= atap and status_terakhir != "SELL":
                hantar_mesej(f"🔴 SIGNAL SELL (Binance)\n\nPrice: ${harga_sekarang}\n🛑 SL: {round(harga_sekarang+15,2)}\n🎯 TP: {round(harga_sekarang-30,2)}")
                status_terakhir = "SELL"
                
            elif harga_sekarang <= lantai and status_terakhir != "BUY":
                hantar_mesej(f"🟢 SIGNAL BUY (Binance)\n\nPrice: ${harga_sekarang}\n🛑 SL: {round(harga_sekarang-15,2)}\n🎯 TP: {round(harga_sekarang+30,2)}")
                status_terakhir = "BUY"
                
            # Jika harga kembali masuk ke kawasan selamat, reset status untuk signal seterusnya
            if lantai < harga_sekarang < atap:
                status_terakhir = None
                
    except Exception as e:
        print("Error Loop:", e)
        
    time.sleep(60)
