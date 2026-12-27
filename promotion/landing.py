"""Landing generator: country x city x industry. Generates files/manifest
locally only; deploy() refuses until prod launch."""
import html, json, re, unicodedata
from .catalog import price_for, PRICE_GAPS
from .config import Config

COUNTRIES = {
 "BR": ("pt","Brasil",["São Paulo","Rio de Janeiro","Belo Horizonte","Curitiba","Porto Alegre","Salvador","Fortaleza","Brasília","Campinas","Santos"]),
 "MX": ("es","México",["Ciudad de México","Guadalajara","Monterrey","Puebla","Tijuana","León","Mérida","Querétaro"]),
 "AR": ("es","Argentina",["Buenos Aires","Córdoba","Rosario","Mendoza"]),
 "CO": ("es","Colombia",["Bogotá","Medellín","Cali","Barranquilla"]),
 "CL": ("es","Chile",["Santiago","Valparaíso","Concepción"]),
 "PE": ("es","Perú",["Lima","Arequipa","Trujillo"]),
 "UY": ("es","Uruguay",["Montevideo","Canelones"]),
 "EC": ("es","Ecuador",["Quito","Guayaquil"]),
 "PY": ("es","Paraguay",["Asunción","Ciudad del Este"]),
 "BO": ("es","Bolivia",["La Paz","Santa Cruz"]),
 "VE": ("es","Venezuela",["Caracas","Valencia"]),
 "US": ("en","United States",["New York","Los Angeles","Chicago","Houston","Miami"]),
 "CA": ("en","Canada",["Toronto","Vancouver","Montreal"]),
}
INDUSTRIES = {
 "pt":["eletricista","encanador","pintor","pedreiro","chaveiro","ar-condicionado","limpeza","mudança"],
 "es":["electricista","plomero","pintor","albañil","cerrajero","aire acondicionado","limpieza","mudanza"],
 "en":["electrician","plumber","painter","builder","locksmith","hvac","cleaning","moving"],
}
def slug(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")

def page(country, city, industry):
    lang, cname, _ = COUNTRIES[country]
    cfg=Config()
    s=f"recepcionista-ia-{country.lower()}-{slug(city)}-{slug(industry)}" if lang!="en" else f"ai-receptionist-{country.lower()}-{slug(city)}-{slug(industry)}"
    url=f"{cfg.landing_base}{s}/"
    price=price_for(country)
    if price:
        cur,tiers=price
        price_html="".join(f"<li>{m} min — {cur} {a}/mês</li>" if lang=="pt" else f"<li>{m} min — {cur} {a}/mes</li>" if lang=="es" else f"<li>{m} min — {cur} {a}/mo</li>" for m,a in tiers)
        offers=[{"@type":"Offer","priceCurrency":cur,"price":a,"name":f"{m} min"} for m,a in tiers]
    else:
        price_html=""; offers=[]  # gap: no invented price
    title={"pt":f"AI Receptionist para {industry} em {city} | ServiceApp",
           "es":f"AI Receptionist para {industry} en {city} | ServiceApp",
           "en":f"AI Receptionist for {industry} in {city} | ServiceApp"}[lang]
    faq=[({"pt":"A AI Receptionist atende fora do horário?","es":"¿La AI Receptionist contesta fuera de horario?","en":"Does AI Receptionist answer after hours?"}[lang],
          {"pt":"Sim, atende, agenda e regista o pedido.","es":"Sí, contesta, agenda y registra el pedido.","en":"Yes, it answers, books and logs the request."}[lang])]
    ld={"@context":"https://schema.org","@type":"Product","name":title,
        "offers":offers,
        "mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in faq]}
    body=f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<title>{html.escape(title)}</title><link rel="canonical" href="{url}">
<meta property="og:title" content="{html.escape(title)}">
<script type="application/ld+json">{json.dumps(ld,ensure_ascii=False)}</script></head>
<body><h1>{html.escape(title)}</h1><ul>{price_html}</ul>
<p><a href="{cfg.base_url}/?utm_source=landing&utm_medium=seo&utm_campaign=receptionist_{country.lower()}&utm_content={s}">ServiceApp AI Receptionist</a></p>
</body></html>"""
    return {"slug":s,"url":url,"country":country,"city":city,"industry":industry,
            "lang":lang,"price_gap":country in PRICE_GAPS,"html":body}

def manifest():
    pages=[]
    for cc,(lang,_,cities) in COUNTRIES.items():
        for city in cities:
            for ind in INDUSTRIES[lang]:
                p=page(cc,city,ind); p.pop("html"); pages.append(p)
    return {"product":"ai-receptionist","count":len(pages),
            "price_gaps":PRICE_GAPS,"pages":pages,
            "sitemap":[p["url"] for p in pages],"deployed":False}

def deploy(*a,**k):
    Config().assert_not_live("deploy landing pages to www")
