# Prod launch checklist — AI Receptionist promotion (NOT DONE)

Do not launch until Pawel explicitly says so. Then, in order:
1. Microsoft 365/Dynamics payment fixed (Dataverse/Receptionist gating).
2. Verify Stripe Price IDs per country incl. CL/UY; decide AR/BO/EC/GY/
   PY/SR/VE price mapping (currently no amount shown).
3. Secrets (names only, values via GitHub Settings, never chat):
   DEEPSEEK_API_KEY (text AI; no Serper, no Qwen for Lead),
   RESEND_API_KEY, DATAVERSE_URL/TENANT_ID/CLIENT_ID/CLIENT_SECRET,
   CRM_FIELD_PREFIX, CRM_PUBLISHER_PREFIX, CRM_FIELD_CITY,
   EXA_API_KEY or TAVILY_API_KEY if Pawel chooses discovery,
   SERVICEAPP_GA_MEASUREMENT_ID, verified WhatsApp +55 if exists.
4. Workflow env lines for Dataverse (GitHub App may 403 on workflow
   files — manual edit or grant workflows permission).
5. Browser sign-ins in scheduled-worker session: Instagram
   @serviceapp.mobi, TikTok @serviceapp.mobi (phone verification),
   Facebook ServiceApp Mobi. Verify identity before any publish.
6. Unlock dry-run in code, enable schedules one channel at a time,
   verify first real publish/send per channel before calling it live.
7. Deploy landings to S3 bucket console-eu.serviceapp.mobi `landing/`
   (backup first, homepage untouched, CloudFront invalidation),
   submit sitemap in Search Console.
8. DMARC strengthening decision for serviceapp.mobi before email scale.
9. SEO: submit sitemap in Pawel's Search Console, weekly indexation
   check, monthly review — see docs/SEO_PROMOTION_PLAN.md. No paid
   links/link farms; external-link submissions ≤5/week after approval.
