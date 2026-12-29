"""Content drafts mirroring Marketplace routines. Drafts only, never publish."""
from datetime import date, timedelta

HOOKS = {
 "pt": ["Perdeu cliente porque não atendeu o telefone?",
        "Trabalhando e o telefone tocando sem parar?",
        "Cliente ligou fora do horário e foi para o concorrente?",
        "Sem clientes esta semana? Talvez perdeu as ligações."],
 "es": ["¿Perdiste un cliente por no contestar el teléfono?",
        "¿Trabajando y el teléfono no para de sonar?",
        "¿Te llamaron fuera de horario y se fueron con la competencia?",
        "¿Sin clientes esta semana? Quizá perdiste las llamadas."],
 "en": ["Lost a client because you missed the call?",
        "Working while the phone keeps ringing?",
        "Called after hours and went to a competitor?",
        "No clients this week? You may have missed the calls."],
}
CTA = {"pt":"Conheça grátis: receptionist.serviceapp.mobi",
       "es":"Conócelo gratis: receptionist.serviceapp.mobi",
       "en":"Try it free: receptionist.serviceapp.mobi"}
CHANNELS = ["instagram_reel","instagram_story","tiktok","facebook_group",
            "linkedin","discussion_reply","lead_dm","lead_email"]

def pick_hook(lang, used, today=None):
    """7-day no-repeat rotation, same rule as Marketplace reels."""
    today = today or date.today()
    recent = {h for h,d in used if today - d < timedelta(days=7)}
    for h in HOOKS[lang]:
        if h not in recent:
            return h
    return HOOKS[lang][0]

def draft(channel, lang="pt", city="São Paulo", industry="eletricista", used=(), landing_url=None):
    if channel not in CHANNELS: raise ValueError(channel)
    hook = pick_hook(lang, list(used))
    body = {
      "pt": f"{hook} A AI Receptionist do ServiceApp atende as suas ligações, agenda e regista os pedidos enquanto você trabalha em {city}. {CTA[lang]} #ServiceApp #AIReceptionist",
      "es": f"{hook} La AI Receptionist de ServiceApp contesta tus llamadas, agenda y registra los pedidos mientras trabajas en {city}. {CTA[lang]} #ServiceApp #AIReceptionist",
      "en": f"{hook} ServiceApp AI Receptionist answers your calls, books and logs requests while you work in {city}. {CTA[lang]} #ServiceApp #AIReceptionist",
    }[lang]
    spec = {"channel":channel,"lang":lang,"city":city,"industry":industry,
            "hook":hook,"text":body,"landing_url":landing_url,
            "status":"DRAFT_REQUIRES_APPROVAL",
            "publish":False}
    if landing_url:
        from .seo import utm_url
        spec["landing_url"]=utm_url(landing_url, channel, "social",
                                    content=f"{city}-{industry}")
        spec["text"]=body+" "+spec["landing_url"]
    if channel in ("instagram_reel","tiktok"):
        spec.update(format="video_problem_solution",seconds="10-15",
                    size="1080x1920",captions=lang,
                    structure="hook->pain->solution->CTA")
    if channel == "instagram_story":
        spec.update(format="story",size="1080x1920",
                    link_sticker="https://receptionist.serviceapp.mobi",
                    link_text={"pt":"Teste grátis","es":"Pruébalo gratis","en":"Try free"}[lang])
    if channel == "discussion_reply":
        spec.update(max_per_run=3,rule="current discussion, no existing ServiceApp reply, no DM, stop on 429/block")
    if channel == "facebook_group":
        spec.update(rule="join max 2/day, listen 3-7 days, promo only with admin permission + Pawel-approved exact text")
    if channel == "linkedin":
        spec.update(rule="B2B page ServiceApp S.L., drafts for approval, no autonomous replies, no DMs")
    return spec

def daily_plan(lang="pt", city="São Paulo"):
    """Mirror Marketplace: reel+story morning/evening, TikTok same video,
    LinkedIn Mon/Wed/Fri, hourly discussions, daily leads/follows."""
    return [
      {"slot":"09:00 America/Sao_Paulo","items":[draft("instagram_reel",lang,city),draft("instagram_story",lang,city),draft("tiktok",lang,city)]},
      {"slot":"19:00 America/Sao_Paulo","items":[draft("instagram_reel",lang,city),draft("instagram_story",lang,city),draft("tiktok",lang,city)]},
      {"slot":"Mon/Wed/Fri 14:07 Europe/Madrid","items":[draft("linkedin",lang,city)]},
      {"slot":"hourly","items":[draft("discussion_reply",lang,city)]},
      {"slot":"daily 09:07 Europe/Madrid","items":[draft("lead_dm",lang,city)],"max_follows":10},
      {"slot":"daily 11:07 Europe/Madrid","items":[draft("lead_email",lang,city)],"shortlist_max":10},
    ]
