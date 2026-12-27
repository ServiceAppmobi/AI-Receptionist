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
    slugs = [p["slug"] for p in m["pages"]]
    assert len(slugs) == len(set(slugs))
def test_leads_caps_suppression():
    s=Suppression(); s.add("b@example.com","bounce")
    q=queue([{"email":"a@gmail.com"},{"email":"b@example.com"},{"email":"bad"}],s)
    assert [x["email"] for x in q]==["a@gmail.com"]  # personal email kept
    assert verify_email("x@gmail.com")
    assert should_pause(5,20) and not should_pause(4,20)
