from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import PlainTextResponse
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import VoiceResponse, Gather

from app.ai import respond
from app.config import settings
from app.integrations import backend
from app.state import decode_state, encode_state

app = FastAPI(title="ServiceApp AI Receptionist", version="0.1.0")


def _validate_twilio(request: Request, form: dict) -> None:
    if not settings.twilio_auth_token or not settings.public_base_url:
        raise HTTPException(status_code=503, detail="Twilio webhook validation is not configured")
    signature = request.headers.get("X-Twilio-Signature", "")
    validator = RequestValidator(settings.twilio_auth_token)
    # Use the externally configured URL; reverse proxies may otherwise expose an
    # internal host/scheme that does not match the URL Twilio signed.
    signed_url = settings.public_base_url.rstrip("/") + request.url.path
    if request.url.query:
        signed_url += "?" + request.url.query
    if not validator.validate(signed_url, form, signature):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature")


def _gather(response: VoiceResponse, state_token: str, prompt: str) -> None:
    gather = Gather(
        input="speech",
        action=f"{settings.public_base_url.rstrip('/')}/voice/gather?state={state_token}",
        method="POST",
        language=settings.twilio_voice_language,
        speech_timeout="auto",
        timeout=7,
    )
    gather.say(prompt, language=settings.twilio_voice_language)
    response.append(gather)
    response.say("Não consegui ouvir sua resposta. Obrigado por ligar. Até logo.",
                 language=settings.twilio_voice_language)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "serviceapp-ai-receptionist",
        "ai_configured": bool(settings.openai_api_key),
        "twilio_configured": bool(settings.twilio_auth_token and settings.public_base_url),
        "serviceapp_backend_configured": backend.configured,
    }


@app.post("/voice/incoming", response_class=PlainTextResponse)
async def incoming(request: Request):
    form = dict(await request.form())
    _validate_twilio(request, form)
    call_sid = form.get("CallSid", "")
    caller = form.get("From", "")
    called_number = form.get("To", "")
    response = VoiceResponse()
    if not backend.configured or not called_number:
        response.say("O atendimento automático está temporariamente indisponível. Por favor, tente novamente mais tarde.", language=settings.twilio_voice_language)
        response.hangup()
        return Response(content=str(response), media_type="application/xml")
    try:
        provider = await backend.resolve_provider(called_number)
    except Exception:
        provider = {}
    if not provider.get("providerId") or provider.get("active") is not True:
        response.say("Não foi possível localizar o profissional para este número. Por favor, tente novamente mais tarde.", language=settings.twilio_voice_language)
        response.hangup()
        return Response(content=str(response), media_type="application/xml")
    state = {
        "call_sid": call_sid,
        "caller": caller,
        "called_number": called_number,
        "provider": provider,
        "turns": [],
        "customer": {"phone": caller},
        "proposed_slot": None,
    }
    token = encode_state(state)
    _gather(response, token, f"Olá! Você ligou para o atendimento de {provider.get('displayName') or 'nosso profissional'} pelo ServiceApp. Como posso ajudar? Qual serviço você precisa?")
    return Response(content=str(response), media_type="application/xml")


@app.post("/voice/gather", response_class=PlainTextResponse)
async def gather(request: Request):
    form = dict(await request.form())
    _validate_twilio(request, form)
    try:
        state = decode_state(request.query_params.get("state"))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid call state")
    speech = (form.get("SpeechResult") or "").strip() or "O cliente não respondeu."
    state["turns"].append({"role": "user", "content": speech})

    result = await respond(state["turns"], state.get("customer", {}), state.get("provider", {}))
    customer = result.get("customer") or state.get("customer", {})
    state["customer"] = customer
    assistant_message = str(result.get("assistant_message") or "Pode me informar mais detalhes?")
    intent = result.get("intent", "collect")

    # Availability is always checked against the existing backend, never inferred by AI.
    if intent == "availability":
        if not backend.configured:
            assistant_message = "Ainda não consigo consultar a agenda automaticamente. Posso registrar sua preferência para o profissional retornar?"
            intent = "human_followup"
        else:
            try:
                availability = await backend.check_availability({
                    "callSid": state.get("call_sid"),
                    "providerId": state.get("provider", {}).get("providerId"),
                    "customer": customer,
                })
                slot = availability.get("slot")
                slot_label = slot.get("display") if isinstance(slot, dict) else None
                if availability.get("available") is True and slot and slot_label:
                    state["proposed_slot"] = slot
                    assistant_message = f"Encontrei este horário disponível: {slot_label}. Você confirma esse agendamento?"
                else:
                    state["proposed_slot"] = None
                    assistant_message = "Esse horário não está disponível. Qual outro dia ou horário seria melhor para você?"
            except Exception:
                assistant_message = "Não consegui consultar a agenda agora. Posso registrar seu pedido para retorno do profissional?"
                intent = "human_followup"

    # A booking can only be created after the caller explicitly confirms the exact
    # slot previously returned by the real provider calendar.
    if intent == "booking":
        if not backend.configured or not state.get("proposed_slot"):
            assistant_message = "Antes de confirmar, preciso consultar a agenda do profissional. Posso registrar seu pedido para retorno?"
            intent = "human_followup"
        elif result.get("customer_confirmed_booking") is not True:
            assistant_message = "Para confirmar esse horário, por favor diga claramente: sim, pode confirmar."
        else:
            try:
                booking = await backend.create_booking({
                    "callSid": state.get("call_sid"),
                    "providerId": state.get("provider", {}).get("providerId"),
                    "customer": customer,
                    "slot": state["proposed_slot"],
                })
                if booking.get("confirmed") is True:
                    assistant_message = "Seu agendamento foi confirmado. Obrigado por ligar!"
                    state["proposed_slot"] = None
                    state["terminal_status"] = "booking_confirmed"
                    intent = "human_followup"  # End the call after a confirmed booking.
                else:
                    assistant_message = "O pedido foi recebido, mas o horário ainda não está confirmado. O profissional retornará em breve."
                    intent = "human_followup"
            except Exception:
                assistant_message = "Não consegui confirmar esse horário agora. O profissional retornará para finalizar o agendamento."
                intent = "human_followup"

    state["turns"].append({"role": "assistant", "content": assistant_message})
    if intent == "human_followup" or len(state["turns"]) >= 16:
        if backend.configured:
            try:
                await backend.log_call({
                    "callSid": state.get("call_sid"),
                    "from": state.get("caller"),
                    "providerId": state.get("provider", {}).get("providerId"),
                    "customer": customer,
                    "transcript": state["turns"],
                    "status": state.get("terminal_status", "needs_follow_up"),
                })
            except Exception:
                pass
        response = VoiceResponse()
        response.say(assistant_message, language=settings.twilio_voice_language)
        response.say("Obrigado por ligar. Até logo.", language=settings.twilio_voice_language)
        response.hangup()
        return Response(content=str(response), media_type="application/xml")

    token = encode_state(state)
    response = VoiceResponse()
    _gather(response, token, assistant_message)
    return Response(content=str(response), media_type="application/xml")
