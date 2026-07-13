from flask_mail import Mail, Message

mail = Mail()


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
        print(f"SMTP Error: {e}")
        return False