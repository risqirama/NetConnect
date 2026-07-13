import socket
import cv2
import pickle
import struct

HOST = "127.0.0.1"
PORT = 5002

client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
client_socket.settimeout(2.0)  # Timeout 2 detik agar tidak hang selamanya

print("Mengirim perintah START ke UDP Server...")
client_socket.sendto(b"START", (HOST, PORT))

payload_size = struct.calcsize("Q")
window_name = "UDP Streaming - NetConnect Client"

try:
    while True:
        try:
            packet, _ = client_socket.recvfrom(65535)
        except socket.timeout:
            print("Timeout: Menunggu paket dari server... Mengirim ulang START")
            try:
                client_socket.sendto(b"START", (HOST, PORT))
            except Exception:
                pass
            continue

        if len(packet) < payload_size:
            continue

        packed_size = packet[:payload_size]
        data_size = struct.unpack("Q", packed_size)[0]
        frame_data = packet[payload_size:]

        if len(frame_data) != data_size:
            continue

        try:
            # Unpickle dan decode JPEG frame
            frame = pickle.loads(frame_data)
            frame = cv2.imdecode(frame, cv2.IMREAD_COLOR)
        except Exception as e:
            print(f"Gagal memproses frame: {e}")
            continue

        if frame is not None:
            cv2.imshow(window_name, frame)

        # Keluar jika tombol Q ditekan
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

        # Keluar jika jendela GUI ditutup (klik X)
        try:
            if cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) < 1:
                break
        except Exception:
            # Mengantisipasi jika window property belum terinisialisasi
            pass

except KeyboardInterrupt:
    print("\nClient dihentikan oleh pengguna.")
finally:
    # Kirim STOP untuk menghapus alamat client dari daftar server
    try:
        print("Mengirim perintah STOP ke UDP Server...")
        client_socket.sendto(b"STOP", (HOST, PORT))
    except Exception:
        pass
    client_socket.close()
    cv2.destroyAllWindows()
    print("UDP Client Closed.")