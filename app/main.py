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
    if not settings.twilio_auth_token:
        raise HTTPException(status_code=503, detail="Twilio webhook validation is not configured")
    signature = request.headers.get("X-Twilio-Signature", "")
    validator = RequestValidator(settings.twilio_auth_token)
    if not validator.validate(str(request.url), form, signature):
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
        "twilio_configured": bool(settings.twilio_auth_token),
        "serviceapp_backend_configured": backend.configured,
    }


@app.post("/voice/incoming", response_class=PlainTextResponse)
async def incoming(request: Request):
    form = dict(await request.form())
    _validate_twilio(request, form)
    call_sid = form.get("CallSid", "")
    caller = form.get("From", "")
    state = {"call_sid": call_sid, "caller": caller, "turns": [], "customer": {"phone": caller}}
    token = encode_state(state)
    response = VoiceResponse()
    _gather(response, token,
            "Olá! Você ligou para o atendimento do profissional pelo ServiceApp. "
            "Como posso ajudar? Qual serviço você precisa?")
    return Response(content=str(response), media_type="application/xml")


@app.post("/voice/gather", response_class=PlainTextResponse)
async def gather(request: Request):
    form = dict(await request.form())
    _validate_twilio(request, form)
    try:
        state = decode_state(request.query_params.get("state"))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid call state")
    speech = (form.get("SpeechResult") or "").strip()
    if not speech:
        speech = "O cliente não respondeu."
    state["turns"].append({"role": "user", "content": speech})

    result = await respond(state["turns"], state.get("customer", {}))
    customer = result.get("customer") or state.get("customer", {})
    state["customer"] = customer
    assistant_message = str(result.get("assistant_message") or "Pode me informar mais detalhes?")
    state["turns"].append({"role": "assistant", "content": assistant_message})

    # The backend is the source of truth. Never confirm a booking from the AI model.
    if result.get("intent") in {"availability", "booking"} and backend.configured:
        try:
            availability = await backend.check_availability({
                "callSid": state.get("call_sid"),
                "customer": customer,
            })
            if availability.get("available") is True:
                booking = await backend.create_booking({
                    "callSid": state.get("call_sid"),
                    "customer": customer,
                    "slot": availability.get("slot"),
                })
                if booking.get("confirmed") is True:
                    assistant_message = "Seu agendamento foi confirmado. Obrigado por ligar!"
                else:
                    assistant_message = "Recebi seu pedido. O profissional precisa confirmar o horário e retornará em breve."
            else:
                assistant_message = "Ainda não consegui confirmar esse horário. Posso registrar sua preferência para retorno do profissional?"
        except Exception:
            assistant_message = "Não consegui confirmar a disponibilidade agora. Vou registrar seu pedido para retorno do profissional."
            result["intent"] = "human_followup"

    if result.get("intent") == "human_followup" or len(state["turns"]) >= 16:
        if backend.configured:
            try:
                await backend.log_call({
                    "callSid": state.get("call_sid"),
                    "from": state.get("caller"),
                    "customer": customer,
                    "transcript": state["turns"],
                    "status": "needs_follow_up",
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
