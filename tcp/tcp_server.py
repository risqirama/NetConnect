import socket
import os
import threading

HOST = "127.0.0.1"
PORT = 5001
UPLOAD_FOLDER = "uploads"

# Pastikan folder uploads ada
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def handle_client(conn, addr):
    print(f"Client Terhubung : {addr}")
    try:
        # Terima nama file
        filename_bytes = conn.recv(1024)
        if not filename_bytes:
            return
        filename = filename_bytes.decode().strip()
        conn.send(b"OK")

        # Terima ukuran file
        filesize_bytes = conn.recv(1024)
        if not filesize_bytes:
            return
        filesize = int(filesize_bytes.decode().strip())
        conn.send(b"OK")

        filepath = os.path.join(UPLOAD_FOLDER, filename)
        print(f"Menerima file '{filename}' ({filesize} bytes) dari {addr}")

        with open(filepath, "wb") as file:
            received = 0
            while received < filesize:
                data = conn.recv(4096)
                if not data:
                    break
                file.write(data)
                received += len(data)

        print(f"Upload selesai : {filename} dari {addr}")
        conn.send(b"UPLOAD SUCCESS")
    except Exception as e:
        print(f"Error handling client {addr}: {e}")
    finally:
        conn.close()
        print(f"Koneksi ditutup : {addr}")

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Izinkan port digunakan kembali tanpa menunggu TIME_WAIT selesai
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(10)

    print("=" * 50)
    print("TCP File Server Berjalan (Threaded)")
    print(f"Host : {HOST}")
    print(f"Port : {PORT}")
    print("=" * 50)

    while True:
        try:
            conn, addr = server.accept()
            client_thread = threading.Thread(target=handle_client, args=(conn, addr))
            client_thread.daemon = True
            client_thread.start()
        except KeyboardInterrupt:
            print("\nTCP Server dihentikan oleh pengguna.")
            break
        except Exception as e:
            print(f"Error menerima koneksi: {e}")

    server.close()

if __name__ == "__main__":
    main()