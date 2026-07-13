import socket
import cv2
import pickle
import struct
import numpy as np
import time

HOST = "127.0.0.1"
PORT = 5002

payload_size = struct.calcsize("Q")

def get_no_signal_frame():
    # Buat background hitam 640x360
    img = np.zeros((360, 640, 3), dtype=np.uint8)
    
    # Tambahkan teks warning "NO SIGNAL / SERVER OFFLINE"
    cv2.putText(
        img,
        "NO SIGNAL / SERVER OFFLINE",
        (100, 195),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 0, 255),
        2,
        cv2.LINE_AA
    )
    
    # Tambahkan instruksi untuk menyalakan server UDP
    cv2.putText(
        img,
        "Pastikan server UDP sudah berjalan.",
        (140, 240),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (200, 200, 200),
        1,
        cv2.LINE_AA
    )
    
    success, buffer = cv2.imencode(".jpg", img)
    if success:
        return buffer.tobytes()
    return b""

def generate_frames():
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_socket.settimeout(2.0)  # Batasi blocking selama maksimal 2 detik

    try:
        # Kirim sinyal pendaftaran ke server UDP
        client_socket.sendto(b"START", (HOST, PORT))

        while True:
            try:
                packet, _ = client_socket.recvfrom(65535)

                if len(packet) < payload_size:
                    continue

                packed_size = packet[:payload_size]
                data_size = struct.unpack("Q", packed_size)[0]
                frame_data = packet[payload_size:]

                if len(frame_data) != data_size:
                    continue

                # Load JPEG array dari pickle
                encoded = pickle.loads(frame_data)
                
                # Optimasi performa: langsung konversi array ke bytes tanpa imdecode + imencode berulang
                frame_bytes = encoded.tobytes()

                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n' +
                    frame_bytes +
                    b'\r\n'
                )

            except socket.timeout:
                # Jika timeout, coba ping server kembali dengan mengirim START
                try:
                    client_socket.sendto(b"START", (HOST, PORT))
                except Exception:
                    pass

                # Tampilkan layar "NO SIGNAL" di browser
                offline_frame = get_no_signal_frame()
                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n' +
                    offline_frame +
                    b'\r\n'
                )
                time.sleep(0.5)

            except Exception as e:
                print(f"Error pada generate_frames: {e}")
                time.sleep(0.5)

    finally:
        # Kirim sinyal pemberitahuan disconnect ke server UDP
        try:
            client_socket.sendto(b"STOP", (HOST, PORT))
        except Exception:
            pass
        client_socket.close()
        print("UDP Client socket closed.")