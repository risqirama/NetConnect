import socket
import os

HOST = "127.0.0.1"
PORT = 5001

def send_file(file):
    filename = file.filename

    # Dapatkan ukuran file
    file.seek(0, os.SEEK_END)
    filesize = file.tell()
    file.seek(0)

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(5.0)  # Timeout 5 detik agar tidak memblokir selamanya

    try:
        client.connect((HOST, PORT))

        # Kirim nama file
        client.send(filename.encode())
        res1 = client.recv(1024)
        if res1 != b"OK":
            return "Gagal sinkronisasi nama file dengan TCP Server."

        # Kirim ukuran file
        client.send(str(filesize).encode())
        res2 = client.recv(1024)
        if res2 != b"OK":
            return "Gagal sinkronisasi ukuran file dengan TCP Server."

        # Kirim isi file
        while True:
            data = file.read(4096)
            if not data:
                break
            client.sendall(data)

        # Terima response sukses dari server
        response = client.recv(1024).decode()
        return response
    except socket.timeout:
        return "Gagal mengunggah: Koneksi ke TCP Server timeout (waktu habis)."
    except ConnectionRefusedError:
        return "Gagal mengunggah: TCP Server offline. Pastikan server TCP sudah dijalankan."
    except Exception as e:
        return f"Gagal mengunggah: {str(e)}"
    finally:
        client.close()