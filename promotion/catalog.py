# Prices copied from verified Stripe catalogue file
# ~/workspace/stripe-subscription/receptionist-prices.json (42 prices / 14 regions,
# minutes 100/300/800). Countries without a verified local mapping have
# price=None -- never invent a price. Gaps: AR BO EC GY PY SR VE (no local
# mapping in catalogue; LATAM_USD exists but mapping to those countries is
# unverified, so it is NOT applied automatically).
PRICES = {
 "BR": ("BRL", [(100,"97"),(300,"197"),(800,"397")]),
 "MX": ("MXN", [(100,"499"),(300,"999"),(800,"1999")]),
 "CL": ("CLP", [(100,"24900"),(300,"49900"),(800,"99900")]),
 "CO": ("COP", [(100,"79900"),(300,"159900"),(800,"319900")]),
 "PE": ("PEN", [(100,"69"),(300,"139"),(800,"279")]),
 "UY": ("UYU", [(100,"990"),(300,"1990"),(800,"3990")]),
 "US": ("USD", [(100,"49"),(300,"99"),(800,"199")]),
 "CA": ("CAD", [(100,"69"),(300,"139"),(800,"269")]),
 "GB": ("GBP", [(100,"29"),(300,"59"),(800,"119")]),
 "PL": ("PLN", [(100,"99"),(300,"199"),(800,"399")]),
}
PRICE_GAPS = ["AR","BO","EC","GY","PY","SR","VE"]
def price_for(country):
    return PRICES.get(country)  # None => show no amount, CTA only
