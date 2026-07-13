import socket
import cv2
import pickle
import struct
import time
import threading

HOST = "127.0.0.1"
PORT = 5002
VIDEO_PATH = "udp/videos/demo.mp4"

# Set untuk melacak client yang aktif dan Lock untuk keamanan thread-safety
clients = set()
clients_lock = threading.Lock()

def receive_commands(server_socket):
    while True:
        try:
            data, addr = server_socket.recvfrom(1024)
            if data == b"START":
                with clients_lock:
                    clients.add(addr)
                    print(f"Client terhubung/diperbarui: {addr}")
            elif data == b"STOP":
                with clients_lock:
                    clients.discard(addr)
                    print(f"Client terputus: {addr}")
        except Exception as e:
            print(f"Error pada thread receiver: {e}")
            break

def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((HOST, PORT))

    print("=" * 50)
    print("UDP VIDEO SERVER (Multi-Client)")
    print(f"Running on {HOST}:{PORT}")
    print("=" * 50)
    print("Menunggu client...")

    # Jalankan thread untuk memproses command START/STOP
    rcv_thread = threading.Thread(target=receive_commands, args=(server_socket,), daemon=True)
    rcv_thread.start()

    cap = cv2.VideoCapture(VIDEO_PATH)
    
    # Ambil FPS video untuk timing/delay
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 0:
        fps = 30.0
    frame_delay = 1.0 / fps

    try:
        while True:
            start_time = time.time()

            with clients_lock:
                active_clients = list(clients)

            # Jika tidak ada client aktif, hemat CPU
            if not active_clients:
                time.sleep(0.1)
                continue

            ret, frame = cap.read()
            if not ret:
                # Loop video dari awal
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue

            # Resize frame agar ukuran packet di bawah limit UDP MTU/65KB
            frame = cv2.resize(frame, (640, 360))

            # Kompres frame menjadi JPEG
            success, encoded = cv2.imencode(
                ".jpg",
                frame,
                [int(cv2.IMWRITE_JPEG_QUALITY), 60] # Quality 60
            )
            if not success:
                continue

            # Serialize array ke bytes menggunakan pickle
            data = pickle.dumps(encoded)
            size = len(data)

            # Sesuai dengan protokol client: Q size + pickle data
            message = struct.pack("Q", size) + data

            # Kirim data ke setiap client terdaftar
            with clients_lock:
                for client_addr in active_clients:
                    try:
                        server_socket.sendto(message, client_addr)
                    except Exception as e:
                        print(f"Error mengirim ke {client_addr}: {e}")

            # Batasi FPS streaming
            elapsed = time.time() - start_time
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