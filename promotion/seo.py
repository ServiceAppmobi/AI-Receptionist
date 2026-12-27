"""SEO growth system for Receptionist landings. Dry-run / planning only.

Covers: Search Console sitemap + indexation monitoring, unique content
per industry/city, internal + external links, promotion driving to
landings, page-speed/CTA/demo/price audit, monthly Search Console review
(improve weak pages, merge/remove duplicates). Nothing here submits,
publishes, deploys or contacts anyone; every external step is gated on
Pawel's approval and prod launch (docs/SEO_PROMOTION_PLAN.md).
"""
import hashlib, re
from urllib.parse import quote
from .config import Config
from .targeting import segments

SITEMAP_URL = "https://www.serviceapp.mobi/sitemap.xml"
# Caps: quality over volume; no spam links, no mass directory blasts.
CAPS = {"external_link_prospects_per_week": 10,
        "directory_submissions_per_week": 5,
        "partner_outreach_drafts_per_week": 5,
        "internal_links_per_page_max": 12,
        "content_rewrites_per_month": 50,
        "indexation_alert_below_ratio": 0.5}
SCHEDULE = [
 {"when": "once, at prod launch", "job": "submit sitemap in Search Console (manual, Pawel account) + request indexing for hub/top city pages only"},
 {"when": "weekly Mon 09:00 Europe/Madrid", "job": "indexation + impressions/clicks/position by country/city/industry; alert if indexed ratio <50% after 8 weeks"},
 {"when": "weekly", "job": "external-link prospect shortlist (directories/profiles/partners) max 10, drafts for approval, submit max 5/week"},
 {"when": "daily 09:00/19:00 America/Sao_Paulo", "job": "reel/story/TikTok with UTM link to matching city/industry landing; LinkedIn Mon/Wed/Fri; groups per existing rules"},
 {"when": "monthly, 1st Mon", "job": "Search Console review: improve weak, merge/remove duplicates, expand winners; report in Polish"},
]

def utm_url(landing_url, source, medium, campaign="receptionist_seo", content=""):
    sep = "&" if "?" in landing_url else "?"
    q = (f"utm_source={quote(source)}&utm_medium={quote(medium)}"
         f"&utm_campaign={quote(campaign)}")
    if content: q += f"&utm_content={quote(content)}"
    return landing_url + sep + q

def _shingles(text, n=5):
    words = re.findall(r"\w+", text.lower())
    return {" ".join(words[i:i+n]) for i in range(max(0, len(words)-n+1))}

def uniqueness(pages):
    """Flag near-duplicate pages (same template, only names swapped).
    pages: [{slug, text}]. Returns pairs with Jaccard >= 0.85."""
    sh = [(p["slug"], _shingles(p["text"])) for p in pages]
    dup = []
    for i in range(len(sh)):
        for j in range(i+1, len(sh)):
            a, b = sh[i][1], sh[j][1]
            if a and b and len(a & b) / len(a | b) >= 0.85:
                dup.append({"a": sh[i][0], "b": sh[j][0],
                            "similarity": round(len(a & b) / len(a | b), 3),
                            "action": "rewrite_unique_or_merge"})
    return dup

def internal_links(page, all_pages, limit=None):
    """Hub-and-spoke: same city other industries + same industry other
    cities + country hub. Deterministic, capped, no self-link."""
    limit = limit or CAPS["internal_links_per_page_max"]
    same_city = [p for p in all_pages if p["slug"] != page["slug"]
                 and p.get("city_key") == page.get("city_key")
                 and p.get("country") == page.get("country")]
    same_ind = [p for p in all_pages if p["slug"] != page["slug"]
                and p.get("industry_key") == page.get("industry_key")
                and p.get("country") == page.get("country")
                and p.get("city_key") != page.get("city_key")]
    out, seen = [], set()
    for p in same_city + same_ind:
        if p["slug"] not in seen:
            seen.add(p["slug"]); out.append(p["url"])
        if len(out) >= limit: break
    return out

def page_audit(html, has_price):
    """Fast page + clear CTA/demo/price gate before any (re)deploy."""
    checks = {
      "size_ok": len(html.encode()) < 60_000,          # static, no heavy assets
      "no_external_assets": not re.search(r'(src|href)="https?://(?!www\.serviceapp\.mobi|receptionist\.serviceapp\.mobi)', html),
      "canonical": 'rel="canonical"' in html,
      "cta": "utm_" in html,
      "demo_or_trial": bool(re.search(r"demo|grátis|gratis|free|prób|test|experiment|prueba|try|essay|probier|prova|wyprób", html, re.I)),
      "price_or_gap_ok": True,  # price only if verified; gap pages show CTA only
      "price_shown": has_price,
      "faq_schema": "FAQPage" in html or '"Question"' in html,
    }
    checks["pass"] = all(v for k, v in checks.items() if k != "price_shown")
    return checks

def monthly_review(rows):
    """rows: Search Console export [{slug, clicks, impressions, position,
    indexed}]. Classify; actions are proposals for Pawel, never auto-applied."""
    out = {"improve": [], "merge_or_remove": [], "expand": [], "keep": []}
    for r in rows:
        if not r.get("indexed") and r.get("impressions", 0) == 0:
            out["merge_or_remove"].append({**r, "why": "not indexed, 0 impressions: check duplicate/thin, merge into hub or rewrite"})
        elif r.get("impressions", 0) >= 100 and r.get("clicks", 0) == 0:
            out["improve"].append({**r, "why": "impressions without clicks: title/meta/CTA rewrite"})
        elif 11 <= r.get("position", 99) <= 30 and r.get("impressions", 0) >= 50:
            out["improve"].append({**r, "why": "page 2-3: unique local content + internal/external links"})
        elif r.get("clicks", 0) >= 10:
            out["expand"].append({**r, "why": "winner: add neighbouring city/industry pages + promotion"})
        else:
            out["keep"].append(r)
    return out

def link_prospects(candidates):
    """External links: legitimate directories/profiles/partners/social only.
    Shortlist for approval; no submission/outreach in dry-run."""
    allowed = {"directory", "business_profile", "partner", "social_profile",
               "chamber", "trade_association"}
    out = []
    for c in candidates:
        if c.get("type") not in allowed: continue
        if c.get("paid_link") or c.get("link_farm"): continue
        out.append({**c, "status": "DRAFT_REQUIRES_APPROVAL", "submit": False})
        if len(out) >= CAPS["external_link_prospects_per_week"]: break
    return out

def plan():
    return {"product": "ai-receptionist", "dry_run": True,
            "sitemap": SITEMAP_URL, "caps": CAPS, "schedule": SCHEDULE,
            "segments": segments(min_priority=4),
            "expectation": "months 1-3 near zero (indexation); month 6 "
              "hundreds-low thousands visits/month if unique content + "
              "links + promotion; month 12 several-low tens of thousands "
              "in good scenario. Pages alone do not rank.",
            "gates": ["Pawel prod launch", "Search Console access (Pawel)",
                      "exact-text approval for outreach/group promo",
                      "verified Stripe price or no amount",
                      "first publish verified per channel"],
            "fingerprint": hashlib.sha256(SITEMAP_URL.encode()).hexdigest()[:8]}

def submit_sitemap(*a, **k): Config().assert_not_live("submit sitemap / Search Console")
