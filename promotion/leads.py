"""Lead/company outreach drafts: caps, suppression, approval queue.
Mirrors Lead Agent + company agent rules. Sends nothing."""
import re
from .config import Config
EMAIL=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
def verify_email(addr):
    # Never reject personal emails (audience: small entrepreneurs).
    return bool(EMAIL.match(addr or ""))
class Suppression:
    def __init__(self): self.blocked=set()
    def add(self,addr,reason): self.blocked.add(addr.lower())
    def suppressed(self,addr): return addr.lower() in self.blocked
def queue(candidates, suppression, sent_today=0):
    cfg=Config(); cap=min(cfg.warmup_emails_per_day,cfg.max_emails_per_day)
    out=[]
    for c in candidates:
        if len(out)+sent_today>=cap: break
        if not verify_email(c.get("email","")): continue
        if suppression.suppressed(c["email"]): continue
        out.append({**c,"status":"DRAFT_REQUIRES_APPROVAL","send":False,
                    "subject":{"pt":"Nunca mais perca uma ligação de cliente",
                               "es":"No pierdas nunca más una llamada de un cliente",
                               "en":"Never miss a client call again"}.get(c.get("lang","pt"))})
    return out
def should_pause(bounces_7d,sends_7d,complaints_7d=0):
    cfg=Config()
    if complaints_7d>0: return True
    return sends_7d>=cfg.bounce_min_sample_7d and bounces_7d/max(sends_7d,1)>cfg.bounce_pause_threshold
def send(*a,**k): Config().assert_not_live("send lead/company email")
