"""Landing generator: country x city x industry. Generates files/manifest
locally only; deploy() refuses until prod launch."""
import html, json, re, unicodedata
from .catalog import price_for, PRICE_GAPS
from .config import Config

# Stripe supported countries verified 2026-12-27 from https://stripe.com/au/global
# (51 entries incl. Extended network CI/GH/KE/NG/ZA and Preview IN/ID),
# plus extra LatAm AR/CO/CL/PE/UY/EC/PY/BO/VE with existing catalogue/landings.
STRIPE_COUNTRIES = ['AU', 'AT', 'BE', 'BR', 'BG', 'CA', 'CI', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GH', 'GI', 'GR', 'HK', 'HU', 'IN', 'ID', 'IE', 'IT', 'JP', 'KE', 'LV', 'LI', 'LT', 'LU', 'MY', 'MT', 'MX', 'NL', 'NZ', 'NG', 'NO', 'PL', 'PT', 'RO', 'SG', 'SK', 'SI', 'ZA', 'ES', 'SE', 'CH', 'TH', 'AE', 'GB', 'US']
STRIPE_EXTENDED = ['CI', 'GH', 'KE', 'NG', 'ZA']
STRIPE_PREVIEW = ['ID', 'IN']
COUNTRIES = {
 'AU': ('en','Australia',['Sydney', 'Melbourne', 'Brisbane', 'Perth']),
 'AT': ('de','Austria',['Vienna', 'Graz', 'Linz']),
 'BE': ('fr','Belgium',['Brussels', 'Antwerp', 'Ghent']),
 'BR': ('pt','Brasil',['São Paulo', 'Rio de Janeiro', 'Belo Horizonte', 'Curitiba', 'Porto Alegre', 'Salvador', 'Fortaleza', 'Brasília', 'Campinas', 'Santos']),
 'BG': ('en','Bulgaria',['Sofia', 'Plovdiv', 'Varna']),
 'CA': ('en','Canada',['Toronto', 'Vancouver', 'Montreal', 'Calgary']),
 'CI': ('fr',"Côte d'Ivoire",['Abidjan', 'Bouaké']),
 'HR': ('en','Croatia',['Zagreb', 'Split', 'Rijeka']),
 'CY': ('en','Cyprus',['Nicosia', 'Limassol']),
 'CZ': ('en','Czech Republic',['Prague', 'Brno', 'Ostrava']),
 'DK': ('en','Denmark',['Copenhagen', 'Aarhus']),
 'EE': ('en','Estonia',['Tallinn', 'Tartu']),
 'FI': ('en','Finland',['Helsinki', 'Espoo', 'Tampere']),
 'FR': ('fr','France',['Paris', 'Marseille', 'Lyon', 'Toulouse', 'Nice']),
 'DE': ('de','Germany',['Berlin', 'Hamburg', 'Munich', 'Cologne', 'Frankfurt']),
 'GH': ('en','Ghana',['Accra', 'Kumasi']),
 'GI': ('en','Gibraltar',['Gibraltar']),
 'GR': ('en','Greece',['Athens', 'Thessaloniki']),
 'HK': ('en','Hong Kong',['Hong Kong']),
 'HU': ('en','Hungary',['Budapest', 'Debrecen']),
 'IN': ('en','India',['Mumbai', 'Delhi', 'Bengaluru', 'Hyderabad', 'Chennai']),
 'ID': ('en','Indonesia',['Jakarta', 'Surabaya', 'Bandung']),
 'IE': ('en','Ireland',['Dublin', 'Cork', 'Galway']),
 'IT': ('it','Italy',['Rome', 'Milan', 'Naples', 'Turin']),
 'JP': ('en','Japan',['Tokyo', 'Osaka', 'Nagoya']),
 'KE': ('en','Kenya',['Nairobi', 'Mombasa']),
 'LV': ('en','Latvia',['Riga', 'Daugavpils']),
 'LI': ('de','Liechtenstein',['Vaduz']),
 'LT': ('en','Lithuania',['Vilnius', 'Kaunas']),
 'LU': ('fr','Luxembourg',['Luxembourg']),
 'MY': ('en','Malaysia',['Kuala Lumpur', 'George Town']),
 'MT': ('en','Malta',['Valletta', 'Birkirkara']),
 'MX': ('es','México',['Ciudad de México', 'Guadalajara', 'Monterrey', 'Puebla', 'Tijuana', 'León', 'Mérida', 'Querétaro']),
 'NL': ('nl','Netherlands',['Amsterdam', 'Rotterdam', 'Utrecht', 'Eindhoven']),
 'NZ': ('en','New Zealand',['Auckland', 'Wellington', 'Christchurch']),
 'NG': ('en','Nigeria',['Lagos', 'Abuja', 'Kano']),
 'NO': ('en','Norway',['Oslo', 'Bergen']),
 'PL': ('pl','Poland',['Warszawa', 'Kraków', 'Wrocław', 'Poznań', 'Gdańsk']),
 'PT': ('pt','Portugal',['Lisboa', 'Porto', 'Braga']),
 'RO': ('en','Romania',['Bucharest', 'Cluj-Napoca', 'Timisoara']),
 'SG': ('en','Singapore',['Singapore']),
 'SK': ('en','Slovakia',['Bratislava', 'Kosice']),
 'SI': ('en','Slovenia',['Ljubljana', 'Maribor']),
 'ZA': ('en','South Africa',['Johannesburg', 'Cape Town', 'Durban']),
 'ES': ('es','España',['Madrid', 'Barcelona', 'Valencia', 'Sevilla', 'Málaga']),
 'SE': ('en','Sweden',['Stockholm', 'Gothenburg', 'Malmo']),
 'CH': ('de','Switzerland',['Zurich', 'Geneva', 'Basel', 'Bern']),
 'TH': ('en','Thailand',['Bangkok', 'Chiang Mai']),
 'AE': ('en','United Arab Emirates',['Dubai', 'Abu Dhabi', 'Sharjah']),
 'GB': ('en','United Kingdom',['London', 'Manchester', 'Birmingham', 'Leeds', 'Glasgow']),
 'US': ('en','United States',['New York', 'Los Angeles', 'Chicago', 'Houston', 'Miami']),
 'AR': ('es','Argentina',['Buenos Aires', 'Córdoba', 'Rosario', 'Mendoza']),
 'CO': ('es','Colombia',['Bogotá', 'Medellín', 'Cali', 'Barranquilla']),
 'CL': ('es','Chile',['Santiago', 'Valparaíso', 'Concepción']),
 'PE': ('es','Perú',['Lima', 'Arequipa', 'Trujillo']),
 'UY': ('es','Uruguay',['Montevideo', 'Canelones']),
 'EC': ('es','Ecuador',['Quito', 'Guayaquil']),
 'PY': ('es','Paraguay',['Asunción', 'Ciudad del Este']),
 'BO': ('es','Bolivia',['La Paz', 'Santa Cruz']),
 'VE': ('es','Venezuela',['Caracas', 'Valencia']),
}
INDUSTRIES = {
 "pt":["eletricista","encanador","pintor","pedreiro","chaveiro","ar-condicionado","limpeza","mudança"],
 "es":["electricista","plomero","pintor","albañil","cerrajero","aire acondicionado","limpieza","mudanza"],
 "en":["electrician","plumber","painter","builder","locksmith","hvac","cleaning","moving"],
 "de":["elektriker","klempner","maler","schluesseldienst","klima","reinigung","umzug"],
 "fr":["electricien","plombier","peintre","serrurier","climatisation","nettoyage","demenagement"],
 "nl":["elektricien","loodgieter","schilder","slotenmaker","airco","schoonmaak","verhuizing"],
 "it":["elettricista","idraulico","pittore","fabbro","climatizzazione","pulizie","traslochi"],
 "pl":["elektryk","hydraulik","malarz","slusarz","klimatyzacja","sprzatanie","przeprowadzki"],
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
           "en":f"AI Receptionist for {industry} in {city} | ServiceApp"}.get(lang, f"AI Receptionist for {industry} in {city} | ServiceApp")
    faq=[({"pt":"A AI Receptionist atende fora do horário?","es":"¿La AI Receptionist contesta fuera de horario?","en":"Does AI Receptionist answer after hours?"}.get(lang,"Does AI Receptionist answer after hours?"),
          {"pt":"Sim, atende, agenda e regista o pedido.","es":"Sí, contesta, agenda y registra el pedido.","en":"Yes, it answers, books and logs the request."}.get(lang,"Yes, it answers, books and logs the request."))]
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
