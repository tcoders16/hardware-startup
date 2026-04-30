from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Backend root — the directory that contains app/, requirements.txt, etc.
BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_ROOT / ".env", extra="ignore")

    anthropic_api_key: str = ""        # legacy — no longer used
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"   # alerts + chat
    mqtt_broker: str = "broker.hivemq.com"
    mqtt_port: int = 1883
    mqtt_topic_prefix: str = "factory-pulse-omkumarsolanki"
    # Absolute path so backend + seed + scripts all share one DB regardless of CWD
    db_path: str = str(BACKEND_ROOT / "factory_pulse.db")

    # WhatsApp Cloud API — optional, alerts skipped if blank
    whatsapp_token: str = ""
    whatsapp_phone_id: str = ""
    # Owner's WhatsApp number in E.164 format, e.g. "+919876543210"
    owner_whatsapp_number: str = ""
    # Language for alerts: gujarati | hindi | english
    alert_language: str = "gujarati"

    @property
    def telemetry_topic(self) -> str:
        return f"{self.mqtt_topic_prefix}/+/telemetry"

    def machine_topic(self, machine_id: str) -> str:
        return f"{self.mqtt_topic_prefix}/{machine_id}/telemetry"


settings = Settings()
