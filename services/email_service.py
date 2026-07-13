from flask_mail import Mail, Message

mail = Mail()


# ============================================================
# Kirim email notifikasi login (lama)
# ============================================================
def send_login_email(user):
    try:
        subject = "NetConnect - Login Notification"

        body = f"""
Halo {user.fullname},

Login ke akun NetConnect berhasil.

Detail Login

Nama  : {user.fullname}
Email : {user.email}

Jika login ini bukan dilakukan oleh Anda,
segera ubah password akun Anda.

Terima kasih.

NetConnect System
"""

        msg = Message(
            subject=subject,
            recipients=[user.email],
            body=body
        )

        mail.send(msg)
        return True
    except Exception as e:
        print(f"SMTP Error (login notification): {e}")
        return False


# ============================================================
# Kirim kode OTP 2FA ke email user
# ============================================================
def send_otp_email(user, otp):
    try:
        subject = "NetConnect - Kode Verifikasi Login (OTP)"

        body = f"""
Halo {user.fullname},

Kami menerima permintaan login ke akun NetConnect Anda.

Kode Verifikasi (OTP) Anda:

    {otp}

Kode ini berlaku selama 5 menit.
Jangan bagikan kode ini kepada siapapun.

Jika Anda tidak merasa melakukan login,
abaikan email ini.

Terima kasih.

NetConnect System
"""

        msg = Message(
            subject=subject,
            recipients=[user.email],
            body=body
        )

        mail.send(msg)
        return True
    except Exception as e:
        print(f"SMTP Error (OTP): {e}")
        return False