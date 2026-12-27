import sys; sys.path.insert(0,".")
from promotion.config import Config
from promotion.content import draft, daily_plan, pick_hook
from promotion.landing import manifest, page, deploy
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
def test_leads_caps_suppression():
    s=Suppression(); s.add("b@example.com","bounce")
    q=queue([{"email":"a@gmail.com"},{"email":"b@example.com"},{"email":"bad"}],s)
    assert [x["email"] for x in q]==["a@gmail.com"]  # personal email kept
    assert verify_email("x@gmail.com")
    assert should_pause(5,20) and not should_pause(4,20)
