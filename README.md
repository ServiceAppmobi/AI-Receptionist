# ServiceApp AI Receptionist

Multilingual public website for ServiceApp AI Receptionist.

## Website

- Entry point: `index.html` (static site; no build step or framework required).
- Languages: English, Portuguese, Spanish, French, Polish, German, Italian and Dutch.
- The language selector displays a flag and the language name.
- Language selection is remembered in the visitor's browser.
- First-visit language selection uses the browser locale where it identifies a supported country, then IP-country lookup as a fallback, and finally English.
- Country-to-language defaults include Portuguese for Brazil and Portugal, Spanish for Spain and Spanish-speaking Latin America, French for France/Belgium/Monaco, German for Germany/Austria/Switzerland, Italian for Italy, Dutch for the Netherlands, Polish for Poland, and English for the UK/Ireland/US/Canada/Australia/New Zealand.

## Local preview

Open `index.html` in a browser. No package installation or compilation is required.

## Deployment

This repository does not currently contain a hosting/deployment workflow. Publishing these files to `receptionist.serviceapp.mobi` requires connecting the existing website hosting to this repository or deploying the static file to the already-approved hosting target. No backend, Stripe, Twilio, iOS or Android code is part of this website change.

## Important scope

The eight languages above match the currently documented AI Receptionist voice-language set in the ServiceApp mobile clients and backend. Website copy and the language selector are localized independently of the phone-call voice configuration.
