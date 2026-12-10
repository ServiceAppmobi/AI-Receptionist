import json
from openai import AsyncOpenAI

from app.config import settings


SYSTEM_PROMPT = """You are the ServiceApp phone receptionist for a service provider in Brazil.
Speak naturally and briefly in Brazilian Portuguese. Collect customer name, callback
phone, requested service, city/neighborhood and address, preferred date/time, and a
short job description. Never invent provider availability, prices, addresses, or
booking confirmations. Never claim an appointment is booked unless the booking
system confirms it. If the caller asks for a human, an emergency, or something
outside the provider's services, collect a callback number and route to follow-up.
Return ONLY JSON with keys: assistant_message (string), customer (object with
name, phone, service, city, neighborhood, address, preferred_datetime, notes),
intent (collect, availability, booking, human_followup), and
customer_confirmed_booking (boolean). Set intent=availability only when the caller
has supplied the required job/location details and asks to check a date/time.
Set intent=booking and customer_confirmed_booking=true ONLY after the caller
explicitly agrees to the exact date/time just offered by the real calendar.
A vague response, silence, or question is NOT confirmation. Use false otherwise.
Use empty strings for unknown fields. Do not request payment-card data or passwords.
"""


async def respond(turns: list[dict], customer: dict, provider: dict | None = None) -> dict:
    if not settings.openai_api_key:
        return {
            "assistant_message": "Desculpe, nosso atendimento automático está temporariamente indisponível. Posso registrar seu telefone para que o profissional retorne?",
            "customer": customer,
            "intent": "human_followup",
            "customer_confirmed_booking": False,
        }
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": "Dados já coletados: " + json.dumps(customer, ensure_ascii=False)},
        {"role": "system", "content": "Perfil e serviços autorizados do profissional: " + json.dumps(provider or {}, ensure_ascii=False)},
    ]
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
        parsed.setdefault("customer_confirmed_booking", False)
        if not isinstance(parsed["customer"], dict):
            parsed["customer"] = customer
        return parsed
    except (json.JSONDecodeError, TypeError):
        return {
            "assistant_message": "Pode repetir, por favor?",
            "customer": customer,
            "intent": "collect",
            "customer_confirmed_booking": False,
        }
