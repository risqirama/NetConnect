import socket
import cv2
import pickle
import struct
import time
import threading
import os
import numpy as np

HOST = "127.0.0.1"
PORT = 5002

# Ganti nama file video di sini, atau atur environment variable VIDEO_PATH
VIDEO_PATH = os.getenv("VIDEO_PATH", "udp/videos/demo.mp4")

# ============================================================
# State global
# ============================================================
clients      = set()          # Set alamat client aktif
clients_lock = threading.Lock()

# Flag untuk signal ke streaming thread agar reload video
reload_flag = threading.Event()


def receive_commands(server_socket):
    """
    Thread yang mendengarkan perintah START / STOP dari client.
    Setiap kali ada client BARU mengirim START, set reload_flag
    agar streaming thread membuka ulang file video (picks up file terbaru).
    """
    while True:
        try:
            data, addr = server_socket.recvfrom(1024)

            if data == b"START":
                with clients_lock:
                    is_new = addr not in clients
                    clients.add(addr)

                if is_new:
                    print(f"[+] Client baru terhubung: {addr}")
                    # Sinyal ke streaming thread untuk reload video
                    reload_flag.set()
                else:
                    print(f"[~] Client ping ulang: {addr}")

            elif data == b"STOP":
                with clients_lock:
                    clients.discard(addr)
                print(f"[-] Client terputus: {addr}")

        except Exception as e:
            print(f"Error pada thread receiver: {e}")
            break


def open_video():
    """
    Buka file video dari disk setiap dipanggil.
    Selalu membaca VIDEO_PATH saat itu (dinamis), sehingga
    mengganti file video di folder cukup diikuti refresh browser.
    """
    # Baca ulang VIDEO_PATH dari env setiap kali (supaya fleksibel)
    path = os.getenv("VIDEO_PATH", VIDEO_PATH)
    # Gunakan cv2.CAP_FFMPEG secara eksplisit untuk mencegah error NAL unit decoder di Windows
    cap  = cv2.VideoCapture(path, cv2.CAP_FFMPEG)

    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 0:
        fps = 30.0

    print(f"[Video] Membuka: {path}  |  FPS: {fps:.1f}")
    return cap, fps


def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((HOST, PORT))

    print("=" * 50)
    print("UDP VIDEO SERVER (Multi-Client, Hot-Reload)")
    print(f"Running on {HOST}:{PORT}")
    print("=" * 50)
    print("Menunggu client...\n")

    # Jalankan thread penerima perintah
    rcv_thread = threading.Thread(
        target=receive_commands,
        args=(server_socket,),
        daemon=True
    )
    rcv_thread.start()

    # Buka video pertama kali
    cap, fps = open_video()
    frame_delay = 1.0 / fps

    try:
        while True:
            start_time = time.time()

            # ── Cek apakah perlu reload video ──────────────────────
            if reload_flag.is_set():
                reload_flag.clear()
                cap.release()
                cap, fps = open_video()
                frame_delay = 1.0 / fps
            # ───────────────────────────────────────────────────────

            with clients_lock:
                active_clients = list(clients)

            # Jika tidak ada client aktif, hemat CPU
            if not active_clients:
                time.sleep(0.1)
                continue

            ret, frame = cap.read()
            if not ret or frame is None:
                # Video habis atau error -> ulangi dari awal
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                time.sleep(0.05)  # Beri jeda agar tidak membuat CPU 100% jika video corrupt
                
                # Coba baca sekali lagi
                ret, frame = cap.read()
                if not ret or frame is None:
                    # Jika masih gagal membaca, buat frame kosong sebagai fallback
                    frame = np.zeros((360, 640, 3), dtype=np.uint8)
                    cv2.putText(
                        frame,
                        "VIDEO DECODE ERROR",
                        (170, 180),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 0, 255),
                        2,
                        cv2.LINE_AA
                    )
                    cv2.putText(
                        frame,
                        "Sebab: file video tidak valid/corrupt",
                        (140, 220),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (200, 200, 200),
                        1,
                        cv2.LINE_AA
                    )

            # Resize agar paket UDP tidak melampaui batas 65 KB
            if frame is not None:
                frame = cv2.resize(frame, (640, 360))

            # Kompres ke JPEG
            success, encoded = cv2.imencode(
                ".jpg",
                frame,
                [int(cv2.IMWRITE_JPEG_QUALITY), 60]
            )
            if not success:
                continue

            # Serialize dan kirim ke semua client
            data    = pickle.dumps(encoded)
            message = struct.pack("Q", len(data)) + data

            with clients_lock:
                for client_addr in list(clients):
                    try:
                        server_socket.sendto(message, client_addr)
                    except Exception as e:
                        print(f"Error mengirim ke {client_addr}: {e}")

            # Throttle FPS
            elapsed    = time.time() - start_time
            sleep_time = frame_delay - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

    except KeyboardInterrupt:
        print("\nUDP Server dihentikan oleh pengguna.")
    finally:
        cap.release()
        server_socket.close()
        print("UDP Server closed.")


if __name__ == "__main__":
    main()