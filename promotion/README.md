# AI Receptionist promotion system — DRAFT, NOT LAUNCHED IN PROD

Mirrors the Marketplace / Mobile ServiceApp promotion elements, for
AI Receptionist (firms that miss client calls), BR/MX first; landings for all 51 Stripe-supported countries/regions
(verified 2026-12-27, stripe.com/au/global, incl. Extended network
CI/GH/KE/NG/ZA and Preview IN/ID) plus AR/CO/CL/PE/UY/EC/PY/BO/VE:
60 countries, 1,576 country x city x industry pages in manifest, each in the
local language of its country (32 languages; CA en/fr, BE nl/fr and
CH de/fr/it variants with hreflang; no English fallback for non-English
countries).

**Nothing here publishes, sends, deploys or schedules anything.**
`Config.dry_run` is locked on; `publish/deploy/send` raise. The GitHub
workflow is `workflow_dispatch` only (no schedule), read-only permissions,
tests + dry-run manifest only. This code lives on a draft PR branch;
merging/enabling requires Pawel's explicit prod launch.

## Elements (same as Marketplace)
- Instagram reels + Stories 09:00/19:00 São Paulo, problem→solution video
  10–15s 1080x1920 PT captions, 7-day theme/media rotation, link sticker.
- TikTok: same video/caption via WoopSocial, account identity verified.
- Facebook groups BR/MX: join max 2/day (max 5/week first 2 weeks),
  listen 3–7 days, promo only with admin permission + approved exact text;
  mark member groups read when checking.
- LinkedIn B2B Mon/Wed/Fri, ServiceApp S.L. page, discussion drafts for
  approval (no autonomous replies, no DMs).
- Hourly Brazil discussions: max 3 gentle PT replies/run, current only,
  no existing ServiceApp reply, no DM/spam, stop 429/block.
- Daily follows max 10, daily lead shortlist max 10 for approval.
- Lead/company email agents: cap 20/day each, warmup 5→20, address
  verification (personal emails never rejected), suppression, bounce
  pause >20% (min 20 sends/7d) or any complaint, List-Unsubscribe.
- Learning loop: bounded weights [0.25, 2.0], exploration, journal must
  persist; weekly report Mondays 09:00 Europe/Madrid (Polish).
- Landing pages: country × city × industry generator, SEO canonical/OG/
  JSON-LD Product+FAQ, UTM CTA to receptionist.serviceapp.mobi, sitemap
  manifest. Prices only from verified Stripe catalogue; AR/BO/EC/GY/PY/
  SR/VE have no verified local price mapping → no amount shown.

## Run (dry-run only)
```
python -m promotion.cli plan
python -m promotion.cli landing-manifest
python -m pytest tests -q
```
See `docs/PROD_LAUNCH_CHECKLIST.md` for secrets and launch steps.
- SEO growth system (`promotion/seo.py`, `promotion/targeting.py`,
  `docs/SEO_PROMOTION_PLAN.md`): Search Console sitemap/indexation
  monitoring, unique-content duplicate detection, internal hub-and-spoke
  links, external-link prospect shortlists (directories/profiles/
  partners/social, caps, approval), promotion posts UTM-linked to the
  matching city/industry landing, page-speed/CTA/demo/price audit,
  monthly Search Console review (improve weak, merge/remove duplicates,
  expand winners), micro/small-firm targeting (all firm types losing
  calls). Dry-run only; `python -m promotion.cli seo-plan|targeting`.
