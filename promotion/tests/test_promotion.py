import sys; sys.path.insert(0,".")
from promotion.config import Config
from promotion.content import draft, daily_plan, pick_hook
from promotion.landing import manifest, page, deploy, COUNTRIES, LANGS
from promotion.leads import queue, Suppression, should_pause, verify_email
from promotion.catalog import price_for
from datetime import date
def test_dry_run_locked():
    assert Config.from_env().dry_run is True
    for fn in (deploy,):
        try: fn(); assert False
        except RuntimeError: pass
def test_content_drafts_only():
    for ch in ["instagram_reel","instagram_story","tiktok","facebook_group","linkedin","discussion_reply","lead_dm","lead_email"]:
        d=draft(ch); assert d["publish"] is False and "DRAFT" in d["status"]
    assert len(daily_plan())==6
def test_rotation():
    used=[("Perdeu cliente porque não atendeu o telefone?",date.today())]
    assert pick_hook("pt",used)!=used[0][0]
def test_landing():
    m=manifest(); assert m["count"]>300 and m["deployed"] is False
    br=page("BR","São Paulo","eletricista"); assert "97" in br["html"] and br["price_gap"] is False
    ar=page("AR","Buenos Aires","electricista"); assert ar["price_gap"] is True
    assert price_for("AR") is None
    # Local language for every country; no English fallback outside en countries.
    assert m["countries"] == 60 and m["count"] == 1576
    assert all(p["lang"] in LANGS for p in m["pages"])
    pl = page("PL", "Warszawa", "electrician")
    assert pl["lang"] == "pl" and 'lang="pl"' in pl["html"]
    assert "Odbiera telefony" in pl["html"] and "for elektryk" not in pl["html"]
    assert page("BG", "sofia", "electrician")["lang"] == "bg"
    assert page("JP", "tokyo", "electrician")["lang"] == "ja"
    assert page("AE", "dubai", "electrician")["lang"] == "ar"
    assert 'dir="rtl"' in page("AE", "dubai", "electrician")["html"]
    # Multilingual variants + hreflang equivalents.
    ca_fr = page("CA", "montreal", "plumber", lang="fr")
    assert ca_fr["lang"] == "fr" and 'hreflang="en"' in ca_fr["html"]
    assert 'hreflang="x-default"' in ca_fr["html"]
    assert page("BE", "brussels", "electrician", lang="nl")["lang"] == "nl"
    assert page("BE", "brussels", "electrician", lang="fr")["lang"] == "fr"
    for lg in ("de", "fr", "it"):
        assert page("CH", "geneva", "electrician", lang=lg)["lang"] == lg
    # Graphic template: hero/phone/cards/pricing/FAQ, fast, own logo only.
    assert 'class="hero"' in pl["html"] and 'class="phone"' in pl["html"]
    assert 'serviceapp-logo.webp' in pl["html"] and len(pl["html"].encode()) < 60_000
    assert 'og:image' in pl["html"] and 'utm_campaign=receptionist_pl' in pl["html"]
    slugs = [p["slug"] for p in m["pages"]]
    assert len(slugs) == len(set(slugs))
def test_leads_caps_suppression():
    s=Suppression(); s.add("b@example.com","bounce")
    q=queue([{"email":"a@gmail.com"},{"email":"b@example.com"},{"email":"bad"}],s)
    assert [x["email"] for x in q]==["a@gmail.com"]  # personal email kept
    assert verify_email("x@gmail.com")
    assert should_pause(5,20) and not should_pause(4,20)

def test_seo_plan_and_review():
    from promotion.seo import plan, monthly_review, uniqueness, internal_links, page_audit, link_prospects, utm_url, submit_sitemap
    from promotion.targeting import segments, score
    from promotion.landing import page as lpage
    p = plan(); assert p["dry_run"] and p["caps"]["directory_submissions_per_week"] == 5
    assert len(segments(min_priority=4)) >= 5
    assert score({"owner_operated": True, "misses_calls_signal": True,
                  "segment_priority": 5})["tier"] == "A"
    assert score({"large_chain": True})["action"] == "skip"
    r = monthly_review([
        {"slug": "a", "clicks": 0, "impressions": 0, "position": 0, "indexed": False},
        {"slug": "b", "clicks": 0, "impressions": 200, "position": 15, "indexed": True},
        {"slug": "c", "clicks": 20, "impressions": 300, "position": 5, "indexed": True}])
    assert [x["slug"] for x in r["merge_or_remove"]] == ["a"]
    assert [x["slug"] for x in r["improve"]] == ["b"]
    assert [x["slug"] for x in r["expand"]] == ["c"]
    dup = uniqueness([{"slug": "x", "text": "a b c d e f g h"},
                      {"slug": "y", "text": "a b c d e f g h"},
                      {"slug": "z", "text": "completely different words here now today ok"}])
    assert len(dup) == 1 and dup[0]["action"] == "rewrite_unique_or_merge"
    pages = [{"slug": "s1", "url": "u1", "city_key": "sp", "country": "BR", "industry_key": "electrician"},
             {"slug": "s2", "url": "u2", "city_key": "sp", "country": "BR", "industry_key": "plumber"},
             {"slug": "s3", "url": "u3", "city_key": "rj", "country": "BR", "industry_key": "electrician"}]
    assert internal_links(pages[0], pages) == ["u2", "u3"]
    br = lpage("BR", "São Paulo", "eletricista")
    assert page_audit(br["html"], has_price=True)["pass"]
    assert "utm_source=tiktok" in utm_url(br["url"], "tiktok", "social")
    lp = link_prospects([{"type": "directory", "name": "d"},
                         {"type": "link_farm", "name": "x"},
                         {"type": "partner", "name": "p", "paid_link": True}])
    assert [x["name"] for x in lp] == ["d"] and lp[0]["submit"] is False
    try: submit_sitemap(); assert False
    except RuntimeError: pass
    d = draft("tiktok", landing_url=br["url"])
    assert "utm_source=tiktok" in d["text"] and d["publish"] is False


def test_cta_language_mapping():
    from promotion.landing import page, cta_lang, MAIN_SITE_UI_LANGS
    assert len(MAIN_SITE_UI_LANGS) == 32
    pl = page("PL","warszawa","electrician")
    assert pl["lang"]=="pl" and pl["cta_lang"]=="pl" and not pl["main_site_lang_gap"]
    assert "receptionist.serviceapp.mobi/?lang=pl&country=PL" in pl["html"]
    assert "utm_source=landing" in pl["html"]
    de = page("DE","berlin","electrician")
    assert de["lang"]=="de" and de["cta_lang"]=="de" and not de["main_site_lang_gap"]
    assert "?lang=de&country=DE" in de["html"]
    jp = page("JP","tokyo","electrician")
    assert jp["cta_lang"]=="ja" and not jp["main_site_lang_gap"]
    ae = page("AE","dubai","electrician")
    assert ae["cta_lang"]=="ar" and "?lang=ar&country=AE" in ae["html"]
