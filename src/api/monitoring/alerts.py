"""
Sistema de alertas por email para errores críticos.
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from typing import List, Optional
import traceback


class AlertManager:
    """Gestor de alertas por email."""
    
    def __init__(self):
        """Inicializa configuración de SMTP."""
        self.enabled = bool(os.getenv("SMTP_HOST"))
        
        if self.enabled:
            self.smtp_host = os.getenv("SMTP_HOST")
            self.smtp_port = int(os.getenv("SMTP_PORT", 587))
            self.smtp_user = os.getenv("SMTP_USER")
            self.smtp_password = os.getenv("SMTP_PASSWORD")
            self.smtp_from = os.getenv("SMTP_FROM", self.smtp_user)
            self.alert_recipients = os.getenv("ALERT_RECIPIENTS", "").split(",")
            self.alert_recipients = [r.strip() for r in self.alert_recipients if r.strip()]
            
            if not self.alert_recipients:
                print("[WARN] SMTP configurado pero ALERT_RECIPIENTS vacío")
                self.enabled = False
        else:
            print("[INFO] Alertas por email deshabilitadas (SMTP_HOST no configurado)")
    
    def send_alert(
        self,
        subject: str,
        body: str,
        severity: str = "error",
        recipients: Optional[List[str]] = None
    ) -> bool:
        """
        Envía una alerta por email.
        
        Args:
            subject: Asunto del email
            body: Cuerpo del email (puede ser HTML)
            severity: Nivel (info, warning, error, critical)
            recipients: Lista de destinatarios (default: ALERT_RECIPIENTS)
        
        Returns:
            True si se envió correctamente
        """
        if not self.enabled:
            print(f"[ALERT] {severity.upper()}: {subject}")
            print(f"  {body[:200]}...")
            return False
        
        recipients = recipients or self.alert_recipients
        
        if not recipients:
            print(f"[WARN] No hay destinatarios para alerta: {subject}")
            return False
        
        try:
            # Crear mensaje
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"[{severity.upper()}] {subject}"
            msg["From"] = self.smtp_from
            msg["To"] = ", ".join(recipients)
            msg["Date"] = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
            
            # Body (texto plano y HTML)
            text_part = MIMEText(body, "plain")
            html_part = MIMEText(self._format_html(subject, body, severity), "html")
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            # Enviar
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                if self.smtp_user and self.smtp_password:
                    server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            print(f"[ALERT] Email enviado: {subject} -> {recipients}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Falló envío de alerta: {e}")
            traceback.print_exc()
            return False
    
    def alert_error(self, error: Exception, context: dict = None):
        """
        Alerta sobre un error capturado.
        
        Args:
            error: Excepción capturada
            context: Contexto adicional (request, user, etc.)
        """
        subject = f"Error en API: {type(error).__name__}"
        
        body_parts = [
            f"Error: {str(error)}",
            f"Tipo: {type(error).__name__}",
            f"Timestamp: {datetime.now(timezone.utc).isoformat()}Z",
            "",
            "Traceback:",
            traceback.format_exc()
        ]
        
        if context:
            body_parts.insert(3, "")
            body_parts.insert(4, "Contexto:")
            for key, value in context.items():
                body_parts.insert(5, f"  {key}: {value}")
        
        body = "\n".join(body_parts)
        
        self.send_alert(subject, body, severity="error")
    
    def alert_critical(self, message: str, details: dict = None):
        """
        Alerta crítica (ej: servicio caído, BD inaccesible).
        
        Args:
            message: Mensaje descriptivo
            details: Detalles adicionales
        """
        subject = f"CRÍTICO: {message}"
        
        body_parts = [
            message,
            f"Timestamp: {datetime.now(timezone.utc).isoformat()}Z",
        ]
        
        if details:
            body_parts.append("")
            body_parts.append("Detalles:")
            for key, value in details.items():
                body_parts.append(f"  {key}: {value}")
        
        body = "\n".join(body_parts)
        
        self.send_alert(subject, body, severity="critical")
    
    def alert_rate_limit_exceeded(self, ip: str, limit: int):
        """
        Alerta cuando un IP excede rate limit repetidamente.
        
        Args:
            ip: IP que excedió el límite
            limit: Límite configurado
        """
        subject = f"Rate limit excedido: {ip}"
        body = f"""
IP: {ip}
Límite: {limit} requests/hora
Acción: Bloqueado temporalmente
Timestamp: {datetime.now(timezone.utc).isoformat()}Z

Revisar logs para más detalles.
        """.strip()
        
        self.send_alert(subject, body, severity="warning")
    
    def _format_html(self, subject: str, body: str, severity: str) -> str:
        """Formatea el body como HTML con estilos."""
        severity_colors = {
            "info": "#3b82f6",
            "warning": "#f59e0b",
            "error": "#ef4444",
            "critical": "#dc2626"
        }
        
        color = severity_colors.get(severity, "#6b7280")
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: system-ui, sans-serif; margin: 0; padding: 20px; background: #f3f4f6; }}
        .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        .header {{ background: {color}; color: white; padding: 20px; }}
        .header h1 {{ margin: 0; font-size: 20px; }}
        .content {{ padding: 20px; }}
        .content pre {{ background: #f9fafb; padding: 12px; border-radius: 4px; overflow-x: auto; font-size: 13px; }}
        .footer {{ padding: 20px; text-align: center; color: #6b7280; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{subject}</h1>
        </div>
        <div class="content">
            <pre>{body}</pre>
        </div>
        <div class="footer">
            TikTok AI Kit - Automated Alert System
        </div>
    </div>
</body>
</html>
        """.strip()


# Instancia global
alert_manager = AlertManager()


# Funciones de conveniencia
def alert_error(error: Exception, context: dict = None):
    """Alerta sobre un error."""
    alert_manager.alert_error(error, context)


def alert_critical(message: str, details: dict = None):
    """Alerta crítica."""
    alert_manager.alert_critical(message, details)


def alert_rate_limit(ip: str, limit: int):
    """Alerta de rate limit excedido."""
    alert_manager.alert_rate_limit_exceeded(ip, limit)
