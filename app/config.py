from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    public_base_url: str = ""
    state_signing_secret: str = "development-only-change-me"

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_voice_number: str = ""
    twilio_voice_language: str = "pt-BR"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    serviceapp_api_base_url: str = ""
    serviceapp_receptionist_token: str = ""
    serviceapp_provider_lookup_path: str = "/api/receptionist/providers/resolve-phone"
    serviceapp_availability_path: str = "/api/receptionist/availability"
    serviceapp_booking_path: str = "/api/receptionist/bookings"
    serviceapp_call_log_path: str = "/api/receptionist/calls"

    twilio_sms_from: str = ""
    twilio_whatsapp_from: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
