# SEO + promotion plan — AI Receptionist landings (DRAFT, NOT LAUNCHED)

Goal: traffic to the 1,576 local-language landings (60 countries) and
conversions from micro/small firms that lose clients on missed calls.
Nothing here runs in prod until Pawel's explicit launch. Dry-run locked;
publish/send/deploy/submit raise in code.

## Targeting (all firm types, micro/small first)
Owner-operated firms, 1–20 people, phone = orders: trades, home services,
beauty, health (dentist/physio/vet), auto workshops, hospitality,
professional (lawyer/accountant/real estate), education. Hook = pain, not
"AI": missed call = lost client; answers after hours; books while you
work. City + industry + pain in every title/post. See
`promotion/targeting.py` (segment priority + candidate scoring).

## Elements, schedule, caps, gates
1. **Search Console / indexation** — at launch Pawel submits
   `https://www.serviceapp.mobi/sitemap.xml` (2,491 URLs) in his Search
   Console; request indexing only for hubs/top cities. Weekly Mon 09:00
   Europe/Madrid: indexed ratio, impressions/clicks/position by
   country/city/industry; alert if <50% indexed after 8 weeks; fix
   noindex/canonical/Product-snippet errors first. No GA ID invented —
   add `SERVICEAPP_GA_MEASUREMENT_ID` when Pawel supplies it.
2. **Unique content** — no name-swap duplicates: per industry local pain,
   example call, FAQ, price (verified Stripe only, else no amount), demo
   CTA. `seo.uniqueness()` flags Jaccard ≥0.85 pairs → rewrite or merge.
   Max 50 rewrites/month, winners first.
3. **Internal links** — hub-and-spoke: country hub → city → industry,
   same-city/other-industry + same-industry/other-city, max 12/page,
   hreflang only true equivalents (CA/BE/CH).
4. **External links** — legitimate only: business profiles, directories,
   chambers/trade associations, partners, social profiles. Shortlist
   max 10/week for Pawel approval, submit max 5/week, no paid links, no
   link farms, no mass blasts. Partner outreach = drafts, exact-text
   approval, same caps/suppression as email agents (20/day, warmup 5,
   bounce pause >20% min 20/7d or complaint; personal emails never
   rejected).
5. **Promotion → landings** — reels/Stories/TikTok 09:00+19:00 São Paulo
   (problem→solution 10–15s, 7-day rotation), LinkedIn Mon/Wed/Fri B2B
   drafts, Facebook groups BR/MX (join ≤2/day, listen 3–7 days, promo
   only admin permission + approved text), hourly discussions ≤3/run.
   Every post links the matching city/industry landing with UTM
   (`seo.utm_url`) so Search Console/GA shows what converts.
6. **Fast page / CTA / demo / price** — static HTML <60 KB, no external
   assets, canonical, FAQ schema, one clear CTA to
   receptionist.serviceapp.mobi with UTM, demo/trial wording, verified
   price or none. `seo.page_audit()` gates any (re)deploy.
7. **Monthly review** (1st Mon, Polish report) — `seo.monthly_review()`:
   impressions-no-clicks → title/meta/CTA; position 11–30 → unique
   content + links; not indexed/0 impressions → merge into hub or
   rewrite/remove duplicate; winners → expand neighbouring city/industry
   + promotion. Actions are proposals; Pawel approves removals/merges.

## Learning loop
Weights [0.25, 2.0] per country/city/industry/channel from indexed
ratio, impressions, clicks, UTM conversions, replies, payments;
exploration ≥20% so new segments get tested; journal must persist
(cache/DB) or learning resets. Caps, senders, pause thresholds and
approval gates stay outside the loop. Weekly report Mondays 09:00
Europe/Madrid (Polish), monthly SEO review as above.

## Which existing agent does what (integration, no prod change now)
- **AI-Receptionist (this draft PR #2)**: targeting, SEO plan/audit/
  review, landing generator, content drafts, lead/company drafts.
- **Social-Groups-Bot**: landing generator/publisher + sitemap (PR #8
  red CI — workflow fix manual, GitHub App 403); consumes this plan's
  uniqueness/internal-link/audit gates before publish.
- **Social-Media-Bot**: traffic posts linking landings with UTM (PR #90
  merged); rotation/no-repeat rules shared.
- **Working-AI-Agents**: Growth Readiness audit (extend from 100 BR
  sample to all countries/products), company email + learning loop,
  weekly report; Growth Manager fixed 26 Dec (PR #54).
- **ServiceApp-Lead-Agent**: provider discovery for outreach shortlists;
  DeepSeek only, no Serper/Qwen; CRM fallback inert until secrets.

## Expectation (honest)
Months 1–3: near zero while Google indexes. Month 6: hundreds to low
thousands of visits/month across 2,491 URLs if content is unique and
links/promotion run. Month 12: several to low tens of thousands/month
in a good scenario. Pages alone, without links and promotion, will not
reach top 10 — that is why elements 2–5 exist.
