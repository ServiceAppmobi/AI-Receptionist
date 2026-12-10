# ServiceApp AI Receptionist

An isolated FastAPI/Twilio Voice application for a Portuguese (Brazil) phone receptionist. It is designed to integrate with the **existing** ServiceApp backend; Dynamics remains the system of record behind that backend.

## Implemented in this repository

- Twilio Voice webhooks with request-signature validation.
- Brazilian Portuguese speech collection using Twilio <Gather>.
- AI dialogue through OpenAI Chat Completions, with bounded conversation history.
- Signed, stateless call state (no new database).
- Configurable adapter for availability, booking, and call-log operations on the existing ServiceApp backend.
- Fail-closed booking: an appointment is called confirmed only when the backend responds with `confirmed: true`.
- Human follow-up path when AI, availability, or booking is unavailable.
- Health endpoint, Dockerfile, and unit tests.

## Integration still required before live use

This repository does **not** assume Dynamics entity names, custom fields, or undocumented API routes. The existing ServiceApp backend must expose and authenticate these routes:

- `POST SERVICEAPP_PROVIDER_LOOKUP_PATH`: accepts `{phoneNumber}`; returns `{providerId, active: true, displayName, services, timeZone}` for exactly one active provider. Reject unknown or ambiguous numbers.
- `POST SERVICEAPP_AVAILABILITY_PATH`: accepts `{callSid, customer}`; returns `{available: true, slot: {...}}` only for a real provider calendar slot.
- `POST SERVICEAPP_BOOKING_PATH`: accepts `{callSid, customer, slot}`; returns `{confirmed: true, bookingId: "..."}` only after a durable booking has been saved.
- `POST SERVICEAPP_CALL_LOG_PATH`: accepts `{callSid, from, customer, transcript, status}`; persists call/customer details in CRM.

All three must write through the existing backend's Dynamics integration. Do not create a second customer database.

Also required: provider working hours/time zone, appointment duration/buffer rules, and a tested notification path. These must be connected to existing ServiceApp data; no default provider or calendar is assumed. The call flow now fails closed unless the called number resolves to exactly one active provider.

## Run locally

1. Copy `.env.example` to `.env` and configure credentials.
2. Install: `pip install -r requirements.txt`.
3. Start: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
4. Expose the app on public HTTPS and configure the Twilio phone-number Voice webhook as `POST /voice/incoming`.

Required for live voice: `PUBLIC_BASE_URL`, `STATE_SIGNING_SECRET`, `TWILIO_AUTH_TOKEN`, and `OPENAI_API_KEY`.

Required for real booking/CRM: `SERVICEAPP_API_BASE_URL`, `SERVICEAPP_RECEPTIONIST_TOKEN`, and the three backend routes above.

## Not yet implemented

- Sending SMS or WhatsApp confirmations.
- Provider onboarding/configuration UI and phone-number mapping.
- Verified ServiceApp backend routes and Dynamics persistence.
- End-to-end Twilio call test and production deployment.

## Safety and rollout

- No outbound SMS/WhatsApp is sent by this application.
- No booking is confirmed without a positive response from the existing backend.
- Do not point a production Twilio number at this service until webhook URL, credentials, provider identity, consent, calendar rules, and backend routes have been verified.
- Keep provider-specific routing explicit: a phone number must map to exactly one authorized ServiceApp provider before customer or booking data is accessed.
- Use HTTPS and a strong signing secret. Configure Twilio webhook signature validation before production.

## Deployment

The container is compatible with a container-capable host, but no deployment target is assumed or provisioned here. This change does not create or deploy a new service.
