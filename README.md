# ServiceApp AI Receptionist

Multilingual public website for ServiceApp AI Receptionist.

## Website

- Entry point: `index.html` (static site; no build step or framework required).
- Languages (32): English, Portuguese, Spanish, French, Polish, German, Italian, Dutch, Bulgarian, Croatian, Greek, Czech, Danish, Estonian, Finnish, Hungarian, Latvian, Lithuanian, Luxembourgish, Maltese, Norwegian Bokmål, Romanian, Slovak, Slovenian, Swedish, Hindi, Indonesian, Japanese, Malay, Thai, Arabic (RTL) and Chinese (Hong Kong).
- `?lang=xx` (e.g. `?lang=pl`, `?lang=ja`, `?lang=ar`) takes precedence over saved choice and auto-detection; `?country=XX` is the next fallback. Landing-page CTAs link with matching `lang`+`country`+UTM.
- The language selector displays a flag and the language name.
- Language selection is remembered in the visitor's browser.
- First-visit language selection uses the browser locale where it identifies a supported country, then IP-country lookup as a fallback, and finally English.
- Country-to-language defaults include Portuguese for Brazil and Portugal, Spanish for Spain and Spanish-speaking Latin America, French for France/Belgium/Monaco, German for Germany/Austria/Switzerland, Italian for Italy, Dutch for the Netherlands, Polish for Poland, and English for the UK/Ireland/US/Canada/Australia/New Zealand.

## Local preview

Open `index.html` in a browser. No package installation or compilation is required.

## Deployment

This repository does not currently contain a hosting/deployment workflow. Publishing these files to `receptionist.serviceapp.mobi` requires connecting the existing website hosting to this repository or deploying the static file to the already-approved hosting target. No backend, Stripe, Twilio, iOS or Android code is part of this website change.

## Important scope

Website UI languages (32) are wider than the documented AI Receptionist voice-language set (en/es/pt/fr/pl/de/it/nl) in the mobile clients and backend. Website copy and the language selector are localized independently of the phone-call voice configuration.
