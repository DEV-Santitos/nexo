"""
Backend de correo SIMULADO.

En lugar de enviar correos reales, cada mensaje se guarda en el modelo
SimulatedEmail y se puede leer desde /correo-simulado/. Así la demo del
hackathon funciona sin configurar Gmail/Outlook/SMTP.

Para producción basta con cambiar EMAIL_BACKEND en .env por
django.core.mail.backends.smtp.EmailBackend y configurar el SMTP.
"""
from django.core.mail.backends.base import BaseEmailBackend


class DatabaseEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        from .models import SimulatedEmail

        sent = 0
        for message in email_messages:
            html = ""
            for content, mimetype in getattr(message, "alternatives", []) or []:
                if mimetype == "text/html":
                    html = content
            for recipient in message.to:
                SimulatedEmail.objects.create(
                    to=recipient.lower(),
                    subject=message.subject,
                    body=message.body,
                    html_body=html,
                )
            sent += 1
        return sent
