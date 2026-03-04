from flask import current_app
from flask_mail import Message
from .. import mail


def send_invitation_email(to_email: str, player_token: str, room_title: str):
    frontend_url = current_app.config["FRONTEND_URL"]
    play_url = f"{frontend_url}/play/{player_token}"

    subject = f"Uitnodiging: {room_title}"
    body = f"""Hallo!

Je bent uitgenodigd om deel te nemen aan de digitale escape room: "{room_title}".

Klik op de onderstaande link om te starten:
{play_url}

Veel succes!
"""
    html_body = f"""
<div style="font-family: sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
  <h2 style="color: #4f46e5;">Je bent uitgenodigd!</h2>
  <p>Je bent uitgenodigd om deel te nemen aan de digitale escape room:</p>
  <h3 style="color: #1e293b;">{room_title}</h3>
  <p>Klik op de onderstaande knop om te starten:</p>
  <a href="{play_url}"
     style="display: inline-block; background-color: #4f46e5; color: white;
            padding: 12px 24px; border-radius: 6px; text-decoration: none;
            font-weight: bold; margin: 16px 0;">
    Start de Escape Room
  </a>
  <p style="color: #64748b; font-size: 14px;">
    Of kopieer deze link in je browser:<br>
    <a href="{play_url}" style="color: #4f46e5;">{play_url}</a>
  </p>
  <p>Veel succes!</p>
</div>
"""

    msg = Message(
        subject=subject,
        recipients=[to_email],
        body=body,
        html=html_body,
    )
    mail.send(msg)
