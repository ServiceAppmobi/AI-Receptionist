import json
from openai import AsyncOpenAI

from app.config import settings


SYSTEM_PROMPT = """You are the ServiceApp phone receptionist for a service provider in Brazil.
Speak naturally and briefly in Brazilian Portuguese. Collect only what is needed:
customer name, callback phone, requested service, city/neighborhood and address,
preferred date/time, and a short description of the job.
Never invent provider availability, prices, addresses, or booking confirmations.
Never say an appointment is booked unless the booking system explicitly confirms it.
If the caller asks for a human, an emergency, or something outside the provider's
services, politely collect a callback number and say the provider will follow up.
Return ONLY JSON with keys: assistant_message (string), customer (object with
name, phone, service, city, neighborhood, address, preferred_datetime, notes),
intent (one of collect, availability, booking, human_followup).
Use empty strings for unknown fields. Do not ask for payment-card data or passwords.
"""


async def respond(turns: list[dict], customer: dict) -> dict:
    if not settings.openai_api_key:
        return {
            "assistant_message": "Desculpe, nosso atendimento automático está temporariamente indisponível. Posso registrar seu telefone para que o profissional retorne?",
            "customer": customer,
            "intent": "human_followup",
        }
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "system", "content": "Dados já coletados: " + json.dumps(customer, ensure_ascii=False)}]
    messages.extend(turns[-12:])
    result = await client.chat.completions.create(
        model=settings.openai_model,
        messages=messages,
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    try:
        parsed = json.loads(result.choices[0].message.content or "{}")
        parsed.setdefault("assistant_message", "Pode me informar mais detalhes?")
        parsed.setdefault("customer", customer)
        parsed.setdefault("intent", "collect")
        if not isinstance(parsed["customer"], dict):
            parsed["customer"] = customer
        return parsed
    except (json.JSONDecodeError, TypeError):
        return {"assistant_message": "Pode repetir, por favor?", "customer": customer, "intent": "collect"}
