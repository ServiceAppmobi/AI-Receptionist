"""Landing generator: country x city x industry, in the local language.

Every country is generated in its primary official/local language (never an
English fallback for a non-English country). Multilingual countries get
extra language variants with hreflang equivalents: CA en/fr, BE nl/fr,
CH de/fr/it. Generates files/manifest locally only; deploy() refuses until
prod launch.
"""
import html, json, re, unicodedata
from .catalog import price_for, PRICE_GAPS
from .config import Config

# Stripe supported countries verified 2026-12-27 from https://stripe.com/au/global
# (51 entries incl. Extended network CI/GH/KE/NG/ZA and Preview IN/ID),
# plus extra LatAm AR/CO/CL/PE/UY/EC/PY/BO/VE with existing catalogue/landings.
STRIPE_COUNTRIES = ['AU', 'AT', 'BE', 'BR', 'BG', 'CA', 'CI', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GH', 'GI', 'GR', 'HK', 'HU', 'IN', 'ID', 'IE', 'IT', 'JP', 'KE', 'LV', 'LI', 'LT', 'LU', 'MY', 'MT', 'MX', 'NL', 'NZ', 'NG', 'NO', 'PL', 'PT', 'RO', 'SG', 'SK', 'SI', 'ZA', 'ES', 'SE', 'CH', 'TH', 'AE', 'GB', 'US']
STRIPE_EXTENDED = ['CI', 'GH', 'KE', 'NG', 'ZA']
STRIPE_PREVIEW = ['ID', 'IN']

# Canonical industry keys (used in slugs); display labels are localized.
INDUSTRY_KEYS = ["electrician", "plumber", "painter", "builder",
                 "locksmith", "hvac", "cleaning", "moving"]

# Per-language template: title/intro/benefits/faq/cta/per-month/industries.
# {industry} = localized industry label, {city}, {country} localized names.
LANGS = {
 "en": dict(
  title="AI Receptionist for {industry} in {city} | ServiceApp",
  intro="AI Receptionist answers calls for {industry} businesses in {city}, {country}, books jobs and logs every request — also after hours and at weekends.",
  benefits=["Answers calls 24/7", "Books appointments", "Logs every request"],
  faq=[("Does AI Receptionist answer after hours?", "Yes, it answers, books and logs the request."),
       ("Does it replace my team?", "No. It supports your team and passes urgent requests on to you.")],
  cta="Try AI Receptionist", per_month="/month",
  industries=["electrician", "plumber", "painter", "builder", "locksmith", "air conditioning", "cleaning", "moving"]),
 "pt": dict(
  title="AI Receptionist para {industry} em {city} | ServiceApp",
  intro="A AI Receptionist atende chamadas de empresas de {industry} em {city}, {country}, agenda serviços e regista cada pedido — também fora do horário e ao fim de semana.",
  benefits=["Atende chamadas 24/7", "Agenda serviços", "Regista cada pedido"],
  faq=[("A AI Receptionist atende fora do horário?", "Sim, atende, agenda e regista o pedido."),
       ("Substitui a minha equipa?", "Não. Apoia a sua equipa e passa-lhe os pedidos urgentes.")],
  cta="Experimente a AI Receptionist", per_month="/mês",
  industries=["eletricista", "encanador", "pintor", "pedreiro", "chaveiro", "ar-condicionado", "limpeza", "mudança"]),
 "es": dict(
  title="AI Receptionist para {industry} en {city} | ServiceApp",
  intro="AI Receptionist contesta llamadas de empresas de {industry} en {city}, {country}, agenda trabajos y registra cada solicitud, también fuera de horario y los fines de semana.",
  benefits=["Contesta llamadas 24/7", "Agenda trabajos", "Registra cada solicitud"],
  faq=[("¿AI Receptionist contesta fuera de horario?", "Sí, contesta, agenda y registra la solicitud."),
       ("¿Sustituye a mi equipo?", "No. Apoya a tu equipo y te pasa las solicitudes urgentes.")],
  cta="Prueba AI Receptionist", per_month="/mes",
  industries=["electricista", "plomero", "pintor", "albañil", "cerrajero", "aire acondicionado", "limpieza", "mudanza"]),
 "de": dict(
  title="KI-Rezeptionist für {industry} in {city} | ServiceApp",
  intro="Der KI-Rezeptionist nimmt Anrufe für {industry}-Betriebe in {city}, {country} entgegen, vereinbart Termine und protokolliert jede Anfrage — auch außerhalb der Geschäftszeiten und am Wochenende.",
  benefits=["Nimmt Anrufe rund um die Uhr entgegen", "Vereinbart Termine", "Protokolliert jede Anfrage"],
  faq=[("Antwortet der KI-Rezeptionist außerhalb der Geschäftszeiten?", "Ja, er nimmt Anrufe entgegen, vereinbart Termine und protokolliert die Anfrage."),
       ("Ersetzt er mein Team?", "Nein. Er unterstützt Ihr Team und leitet dringende Anfragen an Sie weiter.")],
  cta="KI-Rezeptionist testen", per_month="/Monat",
  industries=["Elektriker", "Klempner", "Maler", "Bauunternehmer", "Schlüsseldienst", "Klimaanlagen", "Reinigung", "Umzug"]),
 "fr": dict(
  title="Réceptionniste IA pour {industry} à {city} | ServiceApp",
  intro="Le réceptionniste IA répond aux appels des entreprises de {industry} à {city}, {country}, prend les rendez-vous et enregistre chaque demande, aussi en dehors des horaires et le week-end.",
  benefits=["Répond aux appels 24h/24", "Prend les rendez-vous", "Enregistre chaque demande"],
  faq=[("Le réceptionniste IA répond-il en dehors des horaires ?", "Oui, il répond, prend le rendez-vous et enregistre la demande."),
       ("Remplace-t-il mon équipe ?", "Non. Il soutient votre équipe et vous transmet les demandes urgentes.")],
  cta="Essayer le réceptionniste IA", per_month="/mois",
  industries=["électricien", "plombier", "peintre", "maçon", "serrurier", "climatisation", "nettoyage", "déménagement"]),
 "nl": dict(
  title="AI-receptionist voor {industry} in {city} | ServiceApp",
  intro="De AI-receptionist neemt telefoontjes aan voor {industry}-bedrijven in {city}, {country}, plant afspraken in en registreert elke aanvraag — ook buiten werktijden en in het weekend.",
  benefits=["Neemt 24/7 telefoontjes aan", "Plant afspraken in", "Registreert elke aanvraag"],
  faq=[("Neemt de AI-receptionist ook buiten werktijden op?", "Ja, hij neemt op, plant de afspraak in en registreert de aanvraag."),
       ("Vervangt hij mijn team?", "Nee. Hij ondersteunt uw team en geeft dringende aanvragen aan u door.")],
  cta="Probeer de AI-receptionist", per_month="/maand",
  industries=["elektricien", "loodgieter", "schilder", "aannemer", "slotenmaker", "airco", "schoonmaak", "verhuizing"]),
 "it": dict(
  title="Receptionist IA per {industry} a {city} | ServiceApp",
  intro="Il receptionist IA risponde alle chiamate delle imprese di {industry} a {city}, {country}, fissa gli appuntamenti e registra ogni richiesta, anche fuori orario e nei fine settimana.",
  benefits=["Risponde alle chiamate 24/7", "Fissa gli appuntamenti", "Registra ogni richiesta"],
  faq=[("Il receptionist IA risponde fuori orario?", "Sì, risponde, fissa l'appuntamento e registra la richiesta."),
       ("Sostituisce la mia squadra?", "No. Supporta la tua squadra e ti passa le richieste urgenti.")],
  cta="Prova il receptionist IA", per_month="/mese",
  industries=["elettricista", "idraulico", "pittore", "muratore", "fabbro", "climatizzazione", "pulizie", "traslochi"]),
 "pl": dict(
  title="AI Receptionist dla firm: {industry}, {city} | ServiceApp",
  intro="AI Receptionist odbiera telefony firm z branży {industry} w mieście {city} ({country}), umawia zlecenia i zapisuje każde zgłoszenie — także po godzinach i w weekendy.",
  benefits=["Odbiera telefony 24/7", "Umawia zlecenia", "Zapisuje każde zgłoszenie"],
  faq=[("Czy AI Receptionist odbiera po godzinach?", "Tak, odbiera, umawia i zapisuje zgłoszenie."),
       ("Czy zastępuje mój zespół?", "Nie. Wspiera Twój zespół i przekazuje Ci pilne zgłoszenia.")],
  cta="Wypróbuj AI Receptionist", per_month="/mies.",
  industries=["elektryk", "hydraulik", "malarz", "budowlaniec", "ślusarz", "klimatyzacja", "sprzątanie", "przeprowadzki"]),
 "bg": dict(
  title="AI рецепционист за {industry} в {city} | ServiceApp",
  intro="AI рецепционистът отговаря на обаждания на фирми за {industry} в {city}, {country}, записва часове и регистрира всяка заявка — и извън работно време и през уикенда.",
  benefits=["Отговаря на обаждания 24/7", "Записва часове", "Регистрира всяка заявка"],
  faq=[("Отговаря ли AI рецепционистът извън работно време?", "Да, отговаря, записва час и регистрира заявката."),
       ("Заменя ли екипа ми?", "Не. Подпомага екипа ви и ви предава спешните заявки.")],
  cta="Пробвайте AI рецепциониста", per_month="/месец",
  industries=["електротехник", "водопроводчик", "бояджия", "строител", "ключар", "климатици", "почистване", "преместване"]),
 "hr": dict(
  title="AI recepcionar za {industry} u gradu {city} | ServiceApp",
  intro="AI recepcionar odgovara na pozive tvrtki za {industry} u gradu {city}, {country}, dogovara termine i bilježi svaki upit — i izvan radnog vremena i vikendom.",
  benefits=["Odgovara na pozive 24/7", "Dogovara termine", "Bilježi svaki upit"],
  faq=[("Odgovara li AI recepcionar izvan radnog vremena?", "Da, odgovara, dogovara termin i bilježi upit."),
       ("Zamjenjuje li moj tim?", "Ne. Podržava vaš tim i prosljeđuje vam hitne upite.")],
  cta="Isprobajte AI recepcionara", per_month="/mjesec",
  industries=["električar", "vodoinstalater", "soboslikar", "građevinar", "bravar", "klimatizacija", "čišćenje", "selidbe"]),
 "el": dict(
  title="AI ρεσεψιονίστ για {industry} στην πόλη {city} | ServiceApp",
  intro="Ο AI ρεσεψιονίστ απαντά στις κλήσεις επιχειρήσεων {industry} στην πόλη {city}, {country}, κλείνει ραντεβού και καταγράφει κάθε αίτημα — και εκτός ωραρίου και τα Σαββατοκύριακα.",
  benefits=["Απαντά σε κλήσεις 24/7", "Κλείνει ραντεβού", "Καταγράφει κάθε αίτημα"],
  faq=[("Απαντά ο AI ρεσεψιονίστ εκτός ωραρίου;", "Ναι, απαντά, κλείνει ραντεβού και καταγράφει το αίτημα."),
       ("Αντικαθιστά την ομάδα μου;", "Όχι. Υποστηρίζει την ομάδα σας και σας προωθεί τα επείγοντα αιτήματα.")],
  cta="Δοκιμάστε τον AI ρεσεψιονίστ", per_month="/μήνα",
  industries=["ηλεκτρολόγος", "υδραυλικός", "ελαιοχρωματιστής", "οικοδόμος", "κλειδαράς", "κλιματισμός", "καθαρισμός", "μετακομίσεις"]),
 "cs": dict(
  title="AI recepční pro {industry} ve městě {city} | ServiceApp",
  intro="AI recepční přijímá hovory firem z oboru {industry} ve městě {city}, {country}, domlouvá termíny a zaznamenává každou poptávku — i mimo pracovní dobu a o víkendech.",
  benefits=["Přijímá hovory 24/7", "Domlouvá termíny", "Zaznamenává každou poptávku"],
  faq=[("Přijímá AI recepční hovory i mimo pracovní dobu?", "Ano, přijme hovor, domluví termín a zaznamená poptávku."),
       ("Nahrazuje můj tým?", "Ne. Podporuje váš tým a předává vám urgentní poptávky.")],
  cta="Vyzkoušejte AI recepčního", per_month="/měsíc",
  industries=["elektrikář", "instalatér", "malíř", "stavbař", "zámečník", "klimatizace", "úklid", "stěhování"]),
 "da": dict(
  title="AI-receptionist til {industry} i {city} | ServiceApp",
  intro="AI-receptionisten besvarer opkald for {industry}-virksomheder i {city}, {country}, booker aftaler og registrerer hver forespørgsel — også uden for åbningstiden og i weekenden.",
  benefits=["Besvarer opkald døgnet rundt", "Booker aftaler", "Registrerer hver forespørgsel"],
  faq=[("Besvarer AI-receptionisten uden for åbningstiden?", "Ja, den besvarer, booker og registrerer forespørgslen."),
       ("Erstatter den mit team?", "Nej. Den støtter dit team og sender hastende forespørgsler videre til dig.")],
  cta="Prøv AI-receptionisten", per_month="/md.",
  industries=["elektriker", "VVS-installatør", "maler", "byggearbejder", "låsesmed", "aircondition", "rengøring", "flytning"]),
 "et": dict(
  title="AI-retseptsionist: {industry}, {city} | ServiceApp",
  intro="AI-retseptsionist vastab {industry} ettevõtete kõnedele linnas {city}, {country}, broneerib aegu ja salvestab iga päringu — ka väljaspool tööaega ja nädalavahetusel.",
  benefits=["Vastab kõnedele ööpäev läbi", "Broneerib aegu", "Salvestab iga päringu"],
  faq=[("Kas AI-retseptsionist vastab ka väljaspool tööaega?", "Jah, ta vastab, broneerib aja ja salvestab päringu."),
       ("Kas ta asendab minu meeskonda?", "Ei. Ta toetab teie meeskonda ja edastab kiired päringud teile.")],
  cta="Proovi AI-retseptsionisti", per_month="/kuu",
  industries=["elektrik", "torulukksepp", "maaler", "ehitaja", "lukksepp", "kliimaseade", "koristus", "kolimine"]),
 "fi": dict(
  title="AI-vastaanottaja: {industry}, {city} | ServiceApp",
  intro="AI-vastaanottaja vastaa {industry}-yritysten puheluihin kaupungissa {city}, {country}, varaa aikoja ja kirjaa jokaisen pyynnön — myös työajan ulkopuolella ja viikonloppuisin.",
  benefits=["Vastaa puheluihin ympäri vuorokauden", "Varaa aikoja", "Kirjaa jokaisen pyynnön"],
  faq=[("Vastaako AI-vastaanottaja työajan ulkopuolella?", "Kyllä, se vastaa, varaa ajan ja kirjaa pyynnön."),
       ("Korvaako se tiimini?", "Ei. Se tukee tiimiäsi ja välittää kiireelliset pyynnöt sinulle.")],
  cta="Kokeile AI-vastaanottajaa", per_month="/kk",
  industries=["sähköasentaja", "putkimies", "maalari", "rakentaja", "lukkoseppä", "ilmastointi", "siivous", "muutto"]),
 "hu": dict(
  title="AI recepciós: {industry}, {city} | ServiceApp",
  intro="Az AI recepciós fogadja a {industry} vállalkozások hívásait {city} városában ({country}), időpontot egyeztet és minden megkeresést rögzít — munkaidőn kívül és hétvégén is.",
  benefits=["Éjjel-nappal fogadja a hívásokat", "Időpontot egyeztet", "Minden megkeresést rögzít"],
  faq=[("Fogad hívást az AI recepciós munkaidőn kívül is?", "Igen, fogadja a hívást, időpontot egyeztet és rögzíti a megkeresést."),
       ("Helyettesíti a csapatomat?", "Nem. Támogatja a csapatát, és a sürgős megkereséseket továbbítja Önnek.")],
  cta="Próbálja ki az AI recepcióst", per_month="/hó",
  industries=["villanyszerelő", "vízvezeték-szerelő", "festő", "építő", "lakatos", "klíma", "takarítás", "költöztetés"]),
 "hi": dict(
  title="{city} में {industry} के लिए AI रिसेप्शनिस्ट | ServiceApp",
  intro="AI रिसेप्शनिस्ट {city}, {country} में {industry} व्यवसायों की कॉल का जवाब देता है, अपॉइंटमेंट बुक करता है और हर अनुरोध दर्ज करता है — काम के घंटों के बाद और सप्ताहांत पर भी।",
  benefits=["24/7 कॉल का जवाब देता है", "अपॉइंटमेंट बुक करता है", "हर अनुरोध दर्ज करता है"],
  faq=[("क्या AI रिसेप्शनिस्ट काम के घंटों के बाद भी जवाब देता है?", "हाँ, वह जवाब देता है, अपॉइंटमेंट बुक करता है और अनुरोध दर्ज करता है।"),
       ("क्या वह मेरी टीम की जगह लेता है?", "नहीं। वह आपकी टीम की मदद करता है और ज़रूरी अनुरोध आपको भेजता है।")],
  cta="AI रिसेप्शनिस्ट आज़माएँ", per_month="/माह",
  industries=["इलेक्ट्रीशियन", "प्लंबर", "पेंटर", "बिल्डर", "तालासाज़", "एयर कंडीशनिंग", "सफाई", "मूविंग"]),
 "id": dict(
  title="Resepsionis AI untuk {industry} di {city} | ServiceApp",
  intro="Resepsionis AI menjawab panggilan bisnis {industry} di {city}, {country}, membuat janji dan mencatat setiap permintaan — juga di luar jam kerja dan akhir pekan.",
  benefits=["Menjawab panggilan 24/7", "Membuat janji", "Mencatat setiap permintaan"],
  faq=[("Apakah resepsionis AI menjawab di luar jam kerja?", "Ya, ia menjawab, membuat janji, dan mencatat permintaan."),
       ("Apakah ia menggantikan tim saya?", "Tidak. Ia mendukung tim Anda dan meneruskan permintaan mendesak kepada Anda.")],
  cta="Coba resepsionis AI", per_month="/bulan",
  industries=["teknisi listrik", "tukang ledeng", "tukang cat", "tukang bangunan", "tukang kunci", "AC", "kebersihan", "pindahan"]),
 "ja": dict(
  title="{city}の{industry}向けAI受付 | ServiceApp",
  intro="AI受付は{country}・{city}の{industry}事業者の電話に応答し、予約を受け付け、すべての依頼を記録します。営業時間外や週末も対応します。",
  benefits=["24時間電話応答", "予約受付", "すべての依頼を記録"],
  faq=[("営業時間外もAI受付は応答しますか？", "はい。応答して予約を受け付け、依頼を記録します。"),
       ("スタッフの代わりになりますか？", "いいえ。スタッフをサポートし、緊急の依頼をお伝えします。")],
  cta="AI受付を試す", per_month="/月",
  industries=["電気工事士", "配管工", "塗装工", "建設業者", "鍵屋", "エアコン", "清掃", "引越し"]),
 "lv": dict(
  title="AI reģistratūra: {industry}, {city} | ServiceApp",
  intro="AI reģistratūra atbild uz {industry} uzņēmumu zvaniem pilsētā {city}, {country}, pieraksta vizītes un reģistrē katru pieprasījumu — arī ārpus darba laika un nedēļas nogalēs.",
  benefits=["Atbild uz zvaniem visu diennakti", "Pieraksta vizītes", "Reģistrē katru pieprasījumu"],
  faq=[("Vai AI reģistratūra atbild ārpus darba laika?", "Jā, tā atbild, pieraksta vizīti un reģistrē pieprasījumu."),
       ("Vai tā aizstāj manu komandu?", "Nē. Tā atbalsta jūsu komandu un nodod jums steidzamos pieprasījumus.")],
  cta="Izmēģiniet AI reģistratūru", per_month="/mēn.",
  industries=["elektriķis", "santehniķis", "krāsotājs", "celtnieks", "atslēdznieks", "gaisa kondicionēšana", "uzkopšana", "pārvākšanās"]),
 "lt": dict(
  title="AI registratūra: {industry}, {city} | ServiceApp",
  intro="AI registratūra atsiliepia į {industry} įmonių skambučius mieste {city}, {country}, registruoja vizitus ir kiekvieną užklausą — taip pat po darbo valandų ir savaitgaliais.",
  benefits=["Atsiliepia visą parą", "Registruoja vizitus", "Užrašo kiekvieną užklausą"],
  faq=[("Ar AI registratūra atsiliepia po darbo valandų?", "Taip, atsiliepia, registruoja vizitą ir užrašo užklausą."),
       ("Ar ji pakeičia mano komandą?", "Ne. Ji padeda jūsų komandai ir perduoda jums skubias užklausas.")],
  cta="Išbandykite AI registratūrą", per_month="/mėn.",
  industries=["elektrikas", "santechnikas", "dažytojas", "statybininkas", "spynų meistras", "oro kondicionavimas", "valymas", "kraustymasis"]),
 "lb": dict(
  title="KI-Rezeptioun fir {industry} zu {city} | ServiceApp",
  intro="D'KI-Rezeptioun hëlt Uruff fir {industry}-Betriber zu {city}, {country} entgéint, mécht Rendez-vousen a protokolléiert all Ufro — och ausserhalb vun den Aarbechtszäiten an um Weekend.",
  benefits=["Hëlt Uruff ronderëm d'Auer entgéint", "Mécht Rendez-vousen", "Protokolléiert all Ufro"],
  faq=[("Äntwert d'KI-Rezeptioun ausserhalb vun den Aarbechtszäiten?", "Jo, si hëlt den Uruff entgéint, mécht e Rendez-vous a protokolléiert d'Ufro."),
       ("Ersetzt si mäin Team?", "Nee. Si ënnerstëtzt Äert Team a gëtt dréngend Ufroen un Iech weider.")],
  cta="KI-Rezeptioun testen", per_month="/Mount",
  industries=["Elektriker", "Installateur", "Moler", "Bauaarbechter", "Schlësselmécher", "Klimaanlag", "Botzen", "Plënneren"]),
 "ms": dict(
  title="Penyambut tetamu AI untuk {industry} di {city} | ServiceApp",
  intro="Penyambut tetamu AI menjawab panggilan perniagaan {industry} di {city}, {country}, membuat temu janji dan merekodkan setiap permintaan — juga di luar waktu kerja dan hujung minggu.",
  benefits=["Menjawab panggilan 24/7", "Membuat temu janji", "Merekodkan setiap permintaan"],
  faq=[("Adakah penyambut tetamu AI menjawab di luar waktu kerja?", "Ya, ia menjawab, membuat temu janji dan merekodkan permintaan."),
       ("Adakah ia menggantikan pasukan saya?", "Tidak. Ia menyokong pasukan anda dan menyampaikan permintaan segera kepada anda.")],
  cta="Cuba penyambut tetamu AI", per_month="/bulan",
  industries=["juruelektrik", "tukang paip", "tukang cat", "pembina", "tukang kunci", "penyaman udara", "pembersihan", "pemindahan"]),
 "mt": dict(
  title="Riċevitur AI għal {industry} f'{city} | ServiceApp",
  intro="Ir-riċevitur AI jwieġeb it-telefonati ta' negozji ta' {industry} f'{city}, {country}, jagħmel appuntamenti u jirreġistra kull talba — anke wara l-ħin tax-xogħol u fi tmiem il-ġimgħa.",
  benefits=["Iwieġeb it-telefonati 24/7", "Jagħmel appuntamenti", "Jirreġistra kull talba"],
  faq=[("Iwieġeb ir-riċevitur AI wara l-ħin tax-xogħol?", "Iva, iwieġeb, jagħmel appuntament u jirreġistra t-talba."),
       ("Jissostitwixxi t-tim tiegħi?", "Le. Jappoġġja t-tim tiegħek u jgħaddilek it-talbiet urġenti.")],
  cta="Ipprova r-riċevitur AI", per_month="/xahar",
  industries=["elettriċista", "plamer", "pittur", "bennej", "serratur", "arja kundizzjonata", "tindif", "ġarr"]),
 "nb": dict(
  title="AI-resepsjonist for {industry} i {city} | ServiceApp",
  intro="AI-resepsjonisten svarer på telefoner for {industry}-bedrifter i {city}, {country}, booker avtaler og registrerer hver forespørsel — også utenfor arbeidstid og i helgen.",
  benefits=["Svarer på telefoner døgnet rundt", "Booker avtaler", "Registrerer hver forespørsel"],
  faq=[("Svarer AI-resepsjonisten utenfor arbeidstid?", "Ja, den svarer, booker og registrerer forespørselen."),
       ("Erstatter den teamet mitt?", "Nei. Den støtter teamet ditt og sender hastende forespørsler videre til deg.")],
  cta="Prøv AI-resepsjonisten", per_month="/md.",
  industries=["elektriker", "rørlegger", "maler", "byggmester", "låsesmed", "klimaanlegg", "rengjøring", "flytting"]),
 "ro": dict(
  title="Recepționer AI pentru {industry} în {city} | ServiceApp",
  intro="Recepționerul AI răspunde la apelurile firmelor de {industry} din {city}, {country}, programează lucrări și înregistrează fiecare cerere — și în afara programului și în weekend.",
  benefits=["Răspunde la apeluri 24/7", "Programează lucrări", "Înregistrează fiecare cerere"],
  faq=[("Răspunde recepționerul AI în afara programului?", "Da, răspunde, programează și înregistrează cererea."),
       ("Îmi înlocuiește echipa?", "Nu. Îți sprijină echipa și îți transmite cererile urgente.")],
  cta="Încearcă recepționerul AI", per_month="/lună",
  industries=["electrician", "instalator", "zugrav", "constructor", "lăcătuș", "aer condiționat", "curățenie", "mutări"]),
 "sk": dict(
  title="AI recepčný pre {industry} v meste {city} | ServiceApp",
  intro="AI recepčný prijíma hovory firiem z odboru {industry} v meste {city}, {country}, dohodne termíny a zaznamená každý dopyt — aj mimo pracovného času a cez víkendy.",
  benefits=["Prijíma hovory 24/7", "Dohodne termíny", "Zaznamená každý dopyt"],
  faq=[("Prijíma AI recepčný hovory aj mimo pracovného času?", "Áno, prijme hovor, dohodne termín a zaznamená dopyt."),
       ("Nahrádza môj tím?", "Nie. Podporuje váš tím a odovzdá vám urgentné dopyty.")],
  cta="Vyskúšajte AI recepčného", per_month="/mesiac",
  industries=["elektrikár", "inštalatér", "maliar", "stavbár", "zámočník", "klimatizácia", "upratovanie", "sťahovanie"]),
 "sl": dict(
  title="AI receptor za {industry} v kraju {city} | ServiceApp",
  intro="AI receptor odgovarja na klice podjetij za {industry} v kraju {city}, {country}, dogovarja termine in zabeleži vsako povpraševanje — tudi izven delovnega časa in ob vikendih.",
  benefits=["Odgovarja na klice 24/7", "Dogovarja termine", "Zabeleži vsako povpraševanje"],
  faq=[("Ali AI receptor odgovarja izven delovnega časa?", "Da, odgovori, dogovori termin in zabeleži povpraševanje."),
       ("Ali nadomesti mojo ekipo?", "Ne. Podpira vašo ekipo in vam posreduje nujna povpraševanja.")],
  cta="Preizkusite AI receptorja", per_month="/mesec",
  industries=["električar", "vodovodar", "pleskar", "gradbinec", "ključavničar", "klimatske naprave", "čiščenje", "selitve"]),
 "sv": dict(
  title="AI-receptionist för {industry} i {city} | ServiceApp",
  intro="AI-receptionisten svarar på samtal för {industry}-företag i {city}, {country}, bokar tider och registrerar varje förfrågan — även utanför arbetstid och på helger.",
  benefits=["Svarar på samtal dygnet runt", "Bokar tider", "Registrerar varje förfrågan"],
  faq=[("Svarar AI-receptionisten utanför arbetstid?", "Ja, den svarar, bokar och registrerar förfrågan."),
       ("Ersätter den mitt team?", "Nej. Den stöttar ditt team och skickar brådskande förfrågningar vidare till dig.")],
  cta="Prova AI-receptionisten", per_month="/mån",
  industries=["elektriker", "rörmokare", "målare", "byggare", "låssmed", "luftkonditionering", "städning", "flytt"]),
 "th": dict(
  title="พนักงานต้อนรับ AI สำหรับ{industry}ใน{city} | ServiceApp",
  intro="พนักงานต้อนรับ AI รับสายให้ธุรกิจ{industry}ใน{city}, {country} นัดหมายงานและบันทึกทุกคำขอ — รวมถึงนอกเวลาทำงานและวันหยุดสุดสัปดาห์",
  benefits=["รับสายตลอด 24 ชั่วโมง", "นัดหมายงาน", "บันทึกทุกคำขอ"],
  faq=[("พนักงานต้อนรับ AI รับสายนอกเวลาทำงานหรือไม่?", "ใช่ รับสาย นัดหมาย และบันทึกคำขอ"),
       ("มันแทนที่ทีมของฉันหรือไม่?", "ไม่ มันช่วยทีมของคุณและส่งคำขอด่วนให้คุณ")],
  cta="ลองใช้พนักงานต้อนรับ AI", per_month="/เดือน",
  industries=["ช่างไฟฟ้า", "ช่างประปา", "ช่างทาสี", "ช่างก่อสร้าง", "ช่างกุญแจ", "เครื่องปรับอากาศ", "ทำความสะอาด", "ขนย้าย"]),
 "ar": dict(
  title="موظف استقبال بالذكاء الاصطناعي لـ{industry} في {city} | ServiceApp",
  intro="يرد موظف الاستقبال بالذكاء الاصطناعي على مكالمات شركات {industry} في {city}، {country}، ويحجز المواعيد ويسجل كل طلب — أيضًا خارج ساعات العمل وفي عطلات نهاية الأسبوع.",
  benefits=["يرد على المكالمات على مدار الساعة", "يحجز المواعيد", "يسجل كل طلب"],
  faq=[("هل يرد موظف الاستقبال بالذكاء الاصطناعي خارج ساعات العمل؟", "نعم، يرد ويحجز الموعد ويسجل الطلب."),
       ("هل يحل محل فريقي؟", "لا. إنه يدعم فريقك ويمرر إليك الطلبات العاجلة.")],
  cta="جرّب موظف الاستقبال بالذكاء الاصطناعي", per_month="/شهر",
  industries=["كهربائي", "سباك", "دهان", "بنّاء", "صانع أقفال", "تكييف", "تنظيف", "نقل"]),
 "zh": dict(
  title="{city}{industry} AI 前台 | ServiceApp",
  intro="AI 前台为{country}{city}的{industry}企业接听电话、预约工作并记录每一个请求——下班后和周末也不例外。",
  benefits=["全天候接听电话", "预约工作", "记录每一个请求"],
  faq=[("AI 前台在下班后也会接听吗？", "会，它会接听、预约并记录请求。"),
       ("它会取代我的团队吗？", "不会。它支持您的团队，并把紧急请求转给您。")],
  cta="试用 AI 前台", per_month="/月",
  industries=["电工", "水管工", "油漆工", "建筑工", "锁匠", "空调", "清洁", "搬家"]),
}

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

# country -> (localized country name, [(lang, [(city_key, city_display), ...]), ...])
# First variant is the primary language; extra variants are hreflang equivalents.
def _cities(*names):
    return [(slug(n), n) for n in names]

COUNTRIES = {
 'AU': ('Australia', [('en', _cities('Sydney', 'Melbourne', 'Brisbane', 'Perth'))]),
 'AT': ('Österreich', [('de', _cities('Wien', 'Graz', 'Linz'))]),
 'BE': ('België/Belgique', [
   ('nl', [('brussels', 'Brussel'), ('antwerp', 'Antwerpen'), ('ghent', 'Gent')]),
   ('fr', [('brussels', 'Bruxelles'), ('antwerp', 'Anvers'), ('ghent', 'Gand')])]),
 'BR': ('Brasil', [('pt', _cities('São Paulo', 'Rio de Janeiro', 'Belo Horizonte', 'Curitiba', 'Porto Alegre', 'Salvador', 'Fortaleza', 'Brasília', 'Campinas', 'Santos'))]),
 'BG': ('България', [('bg', [('sofia', 'София'), ('plovdiv', 'Пловдив'), ('varna', 'Варна')])]),
 'CA': ('Canada', [
   ('en', _cities('Toronto', 'Vancouver', 'Montreal', 'Calgary')),
   ('fr', [('toronto', 'Toronto'), ('vancouver', 'Vancouver'), ('montreal', 'Montréal'), ('calgary', 'Calgary')])]),
 'CI': ("Côte d'Ivoire", [('fr', _cities('Abidjan', 'Bouaké'))]),
 'HR': ('Hrvatska', [('hr', _cities('Zagreb', 'Split', 'Rijeka'))]),
 'CY': ('Κύπρος', [('el', [('nicosia', 'Λευκωσία'), ('limassol', 'Λεμεσός')])]),
 'CZ': ('Česko', [('cs', _cities('Praha', 'Brno', 'Ostrava'))]),
 'DK': ('Danmark', [('da', _cities('København', 'Aarhus'))]),
 'EE': ('Eesti', [('et', _cities('Tallinn', 'Tartu'))]),
 'FI': ('Suomi', [('fi', _cities('Helsinki', 'Espoo', 'Tampere'))]),
 'FR': ('France', [('fr', _cities('Paris', 'Marseille', 'Lyon', 'Toulouse', 'Nice'))]),
 'DE': ('Deutschland', [('de', _cities('Berlin', 'Hamburg', 'München', 'Köln', 'Frankfurt'))]),
 'GH': ('Ghana', [('en', _cities('Accra', 'Kumasi'))]),
 'GI': ('Gibraltar', [('en', _cities('Gibraltar'))]),
 'GR': ('Ελλάδα', [('el', [('athens', 'Αθήνα'), ('thessaloniki', 'Θεσσαλονίκη')])]),
 'HK': ('香港', [('zh', [('hong-kong', '香港')])]),
 'HU': ('Magyarország', [('hu', _cities('Budapest', 'Debrecen'))]),
 'IN': ('भारत', [('hi', [('mumbai', 'मुंबई'), ('delhi', 'दिल्ली'), ('bengaluru', 'बेंगलुरु'), ('hyderabad', 'हैदराबाद'), ('chennai', 'चेन्नई')])]),
 'ID': ('Indonesia', [('id', _cities('Jakarta', 'Surabaya', 'Bandung'))]),
 'IE': ('Ireland', [('en', _cities('Dublin', 'Cork', 'Galway'))]),
 'IT': ('Italia', [('it', _cities('Roma', 'Milano', 'Napoli', 'Torino'))]),
 'JP': ('日本', [('ja', [('tokyo', '東京'), ('osaka', '大阪'), ('nagoya', '名古屋')])]),
 'KE': ('Kenya', [('en', _cities('Nairobi', 'Mombasa'))]),
 'LV': ('Latvija', [('lv', _cities('Rīga', 'Daugavpils'))]),
 'LI': ('Liechtenstein', [('de', _cities('Vaduz'))]),
 'LT': ('Lietuva', [('lt', _cities('Vilnius', 'Kaunas'))]),
 'LU': ('Lëtzebuerg', [('lb', _cities('Lëtzebuerg'))]),
 'MY': ('Malaysia', [('ms', _cities('Kuala Lumpur', 'George Town'))]),
 'MT': ('Malta', [('mt', _cities('Valletta', 'Birkirkara'))]),
 'MX': ('México', [('es', _cities('Ciudad de México', 'Guadalajara', 'Monterrey', 'Puebla', 'Tijuana', 'León', 'Mérida', 'Querétaro'))]),
 'NL': ('Nederland', [('nl', _cities('Amsterdam', 'Rotterdam', 'Utrecht', 'Eindhoven'))]),
 'NZ': ('New Zealand', [('en', _cities('Auckland', 'Wellington', 'Christchurch'))]),
 'NG': ('Nigeria', [('en', _cities('Lagos', 'Abuja', 'Kano'))]),
 'NO': ('Norge', [('nb', _cities('Oslo', 'Bergen'))]),
 'PL': ('Polska', [('pl', _cities('Warszawa', 'Kraków', 'Wrocław', 'Poznań', 'Gdańsk'))]),
 'PT': ('Portugal', [('pt', _cities('Lisboa', 'Porto', 'Braga'))]),
 'RO': ('România', [('ro', _cities('București', 'Cluj-Napoca', 'Timișoara'))]),
 'SG': ('Singapore', [('en', _cities('Singapore'))]),
 'SK': ('Slovensko', [('sk', _cities('Bratislava', 'Košice'))]),
 'SI': ('Slovenija', [('sl', _cities('Ljubljana', 'Maribor'))]),
 'ZA': ('South Africa', [('en', _cities('Johannesburg', 'Cape Town', 'Durban'))]),
 'ES': ('España', [('es', _cities('Madrid', 'Barcelona', 'Valencia', 'Sevilla', 'Málaga'))]),
 'SE': ('Sverige', [('sv', _cities('Stockholm', 'Göteborg', 'Malmö'))]),
 'CH': ('Schweiz/Suisse/Svizzera', [
   ('de', [('zurich', 'Zürich'), ('geneva', 'Genf'), ('basel', 'Basel'), ('bern', 'Bern')]),
   ('fr', [('zurich', 'Zurich'), ('geneva', 'Genève'), ('basel', 'Bâle'), ('bern', 'Berne')]),
   ('it', [('zurich', 'Zurigo'), ('geneva', 'Ginevra'), ('basel', 'Basilea'), ('bern', 'Berna')])]),
 'TH': ('ประเทศไทย', [('th', [('bangkok', 'กรุงเทพฯ'), ('chiang-mai', 'เชียงใหม่')])]),
 'AE': ('الإمارات العربية المتحدة', [('ar', [('dubai', 'دبي'), ('abu-dhabi', 'أبوظبي'), ('sharjah', 'الشارقة')])]),
 'GB': ('United Kingdom', [('en', _cities('London', 'Manchester', 'Birmingham', 'Leeds', 'Glasgow'))]),
 'US': ('United States', [('en', _cities('New York', 'Los Angeles', 'Chicago', 'Houston', 'Miami'))]),
 'AR': ('Argentina', [('es', _cities('Buenos Aires', 'Córdoba', 'Rosario', 'Mendoza'))]),
 'CO': ('Colombia', [('es', _cities('Bogotá', 'Medellín', 'Cali', 'Barranquilla'))]),
 'CL': ('Chile', [('es', _cities('Santiago', 'Valparaíso', 'Concepción'))]),
 'PE': ('Perú', [('es', _cities('Lima', 'Arequipa', 'Trujillo'))]),
 'UY': ('Uruguay', [('es', _cities('Montevideo', 'Canelones'))]),
 'EC': ('Ecuador', [('es', _cities('Quito', 'Guayaquil'))]),
 'PY': ('Paraguay', [('es', _cities('Asunción', 'Ciudad del Este'))]),
 'BO': ('Bolivia', [('es', _cities('La Paz', 'Santa Cruz'))]),
 'VE': ('Venezuela', [('es', _cities('Caracas', 'Valencia'))]),
}

# Multilingual notes: primary language chosen / extra variants generated.
LANGUAGE_NOTES = {
 'CA': 'en primary + fr variant (hreflang)',
 'BE': 'nl primary + fr variant (hreflang); de not generated',
 'CH': 'de primary + fr + it variants (hreflang); rm not generated',
 'IN': 'hi primary; en (co-official) not generated',
 'IE': 'en primary (main spoken); ga not generated',
 'KE': 'en primary (official, business); sw not generated',
 'LU': 'lb primary (national); fr/de not generated',
 'MT': 'mt primary; en (co-official) not generated',
 'SG': 'en primary; zh/ms/ta not generated',
 'ZA': 'en primary (business); af/zu/xh etc. not generated',
 'HK': 'zh (Traditional, zh-HK) primary; en not generated',
 'CY': 'el primary; tr not generated',
 'ES': 'es primary; ca/eu/gl not generated',
 'PY': 'es primary; gn not generated',
 'BO': 'es primary; qu/ay not generated',
 'NZ': 'en primary; mi not generated',
}

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def _industry_key(industry, lang):
    """Accept a canonical key or a localized label (back-compat)."""
    if industry in INDUSTRY_KEYS:
        return industry
    for lg in [lang] + [l for l in LANGS if l != lang]:
        labels = LANGS[lg]["industries"]
        if industry in labels:
            return INDUSTRY_KEYS[labels.index(industry)]
    raise ValueError(f"unknown industry: {industry!r}")

def _slug(country, lang, city_key, industry_key):
    # Keep the established pt/es slug shape; other languages get an explicit
    # language segment so variants never collide.
    if lang in ("pt", "es"):
        label = LANGS[lang]["industries"][INDUSTRY_KEYS.index(industry_key)]
        return f"recepcionista-ia-{country.lower()}-{city_key}-{slug(label)}"
    # Language segment only where a country has several variants (CA/BE/CH),
    # so variant slugs never collide.
    if len(COUNTRIES[country][1]) > 1:
        return f"ai-receptionist-{country.lower()}-{lang}-{city_key}-{industry_key}"
    return f"ai-receptionist-{country.lower()}-{city_key}-{industry_key}"

# Main site receptionist.serviceapp.mobi: UI in all 32 landing languages
# (added 2026-12-27, Pawel approved), ?lang= takes precedence over saved
# choice/auto-detection. CTA therefore always same language as landing.
MAIN_SITE_UI_LANGS = ["en","es","pt","fr","pl","de","it","nl","bg","hr",
 "el","cs","da","et","fi","hu","lv","lt","lb","mt","nb","ro","sk","sl",
 "sv","hi","id","ja","ms","th","ar","zh"]
MAIN_SITE_VOICE_LANGS = ["en", "es", "pt", "fr", "pl", "de", "it", "nl"]
CTA_LANG_MAP = {lg: (lg if lg in MAIN_SITE_UI_LANGS else "en")
                for lg in []}  # filled below after LANGS defined
def cta_lang(lang):
    return lang if lang in MAIN_SITE_UI_LANGS else "en"

def _url(country, lang, city_key, industry_key):
    return f"{Config().landing_base}{_slug(country, lang, city_key, industry_key)}/"

def page(country, city, industry, lang=None):
    cname, variants = COUNTRIES[country]
    if lang is None:
        lang = variants[0][0]
    cities = dict(variants)[lang]
    city_key, city_display = next(
        ((k, d) for k, d in cities if city in (k, d)), (slug(city), city))
    ikey = _industry_key(industry, lang)
    label = LANGS[lang]["industries"][INDUSTRY_KEYS.index(ikey)]
    t = LANGS[lang]
    cfg = Config()
    s = _slug(country, lang, city_key, ikey)
    url = f"{cfg.landing_base}{s}/"
    # hreflang equivalents: same country/city/industry in other variants.
    alternates = [(lg, _url(country, lg, city_key, ikey))
                  for lg, _ in variants if lg != lang]
    hreflang = "".join(
        f'<link rel="alternate" hreflang="{lg}" href="{u}">'
        for lg, u in [(lang, url)] + alternates)
    if alternates:
        hreflang += (f'<link rel="alternate" hreflang="x-default" '
                     f'href="{_url(country, variants[0][0], city_key, ikey)}">')
    price = price_for(country)
    if price:
        cur, tiers = price
        price_html = "".join(
            f"<li>{m} min — {cur} {a}{t['per_month']}</li>" for m, a in tiers)
        offers = [{"@type": "Offer", "priceCurrency": cur, "price": a,
                   "name": f"{m} min"} for m, a in tiers]
    else:
        price_html = ""; offers = []  # gap: no invented price
    fmt = dict(industry=label, city=city_display, country=cname)
    title = t["title"].format(**fmt)
    intro = t["intro"].format(**fmt)
    faq = t["faq"]
    ld = {"@context": "https://schema.org", "@type": "Product", "name": title,
          "inLanguage": lang, "offers": offers,
          "mainEntity": [{"@type": "Question", "name": q,
                          "acceptedAnswer": {"@type": "Answer", "text": a}}
                         for q, a in faq]}
    benefits = "".join(
        f'<div class="card"><span class="ic">✓</span><p>{html.escape(b)}</p></div>'
        for b in t["benefits"])
    faq_html = "".join(
        f"<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>"
        for q, a in faq)
    direction = ' dir="rtl"' if lang == "ar" else ""
    html_lang = "zh-HK" if (country, lang) == ("HK", "zh") else lang
    cl = cta_lang(lang)
    cta_url = (f"{cfg.base_url}/?lang={cl}&country={country}"
               f"&utm_source=landing&utm_medium=seo"
               f"&utm_campaign=receptionist_{country.lower()}&utm_content={s}")
    price_cards = ""
    if price:
        cur, tiers = price
        price_cards = '<section class="wrap"><div class="prices">' + "".join(
            f'<div class="price"><b>{m} min</b><span>{cur} {a}{t["per_month"]}</span></div>'
            for m, a in tiers) + "</div></section>"
    # Graphic template matching receptionist.serviceapp.mobi style: blue
    # hexagon logo gradient, hero, phone mockup with call transcript,
    # benefit cards, pricing, FAQ. Inline CSS/SVG only + shared optimized
    # logo (landing/assets/serviceapp-logo.webp, 5.3 KB, lazy below fold
    # not needed in header). No external assets, HTML well under 60 KB.
    css = ("*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#0b1f3a;background:#f4f8ff;line-height:1.55}"
      ".wrap{max-width:1080px;margin:auto;padding:24px}header{display:flex;align-items:center;gap:12px;padding:18px 24px;max-width:1080px;margin:auto}"
      "header img{width:44px;height:39px}header b{font-size:20px}header span{color:#0b63ce}"
      ".hero{background:linear-gradient(135deg,#062a5e,#0b63ce 55%,#19b5e6);color:#fff;border-radius:28px;padding:44px;display:grid;grid-template-columns:1.2fr .8fr;gap:32px;align-items:center;overflow:hidden;position:relative}"
      ".hero:before{content:'';position:absolute;width:420px;height:420px;border:70px solid rgba(255,255,255,.12);transform:rotate(30deg);right:-150px;top:-180px;border-radius:60px}"
      "h1{font-size:clamp(30px,5vw,52px);line-height:1.08;margin:0 0 16px}.hero p{font-size:18px;opacity:.94}"
      ".btn{display:inline-block;background:#fff;color:#0b63ce;font-weight:800;padding:15px 26px;border-radius:999px;text-decoration:none;box-shadow:0 10px 28px rgba(0,0,0,.22)}"
      ".btn2{background:#0b63ce;color:#fff}.phone{background:#fff;color:#0b1f3a;border-radius:34px;padding:20px;box-shadow:0 24px 60px rgba(0,0,0,.3);position:relative;z-index:1;max-width:340px;margin:auto;width:100%}"
      ".phone:before{content:'';display:block;width:90px;height:6px;background:#dbe7f5;border-radius:99px;margin:0 auto 16px}"
      ".call{display:flex;gap:12px;align-items:center}.avatar{width:52px;height:52px;border-radius:50%;background:linear-gradient(135deg,#19b5e6,#0b63ce);display:grid;place-items:center;color:#fff;font-size:24px}"
      ".wave{display:flex;gap:3px;align-items:center;height:34px;margin:16px 0}.wave i{flex:1;background:#19b5e6;border-radius:99px;animation:p 1.2s infinite alternate}"
      ".wave i:nth-child(odd){height:55%}.wave i:nth-child(even){height:100%}.wave i:nth-child(3n){height:35%}@keyframes p{to{transform:scaleY(.55)}}"
      ".bubble{background:#eef6ff;border-radius:16px;padding:12px 14px;margin:10px 0}.bubble.me{background:#0b63ce;color:#fff;margin-inline-start:36px}"
      ".cards{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:28px 0}.card{background:#fff;border-radius:20px;padding:24px;box-shadow:0 8px 30px rgba(6,42,94,.08)}"
      ".ic{display:grid;place-items:center;width:42px;height:42px;border-radius:12px;background:#e3f2ff;color:#0b63ce;font-weight:900;font-size:20px}.card p{font-weight:700}"
      ".prices{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}.price{background:#fff;border:2px solid #d7e9ff;border-radius:20px;padding:24px;text-align:center}.price b{display:block;color:#0b63ce}.price span{font-size:24px;font-weight:800}"
      "details{background:#fff;border-radius:16px;padding:18px 22px;margin:12px 0;box-shadow:0 6px 24px rgba(6,42,94,.06)}summary{font-weight:800;cursor:pointer}"
      ".cta{text-align:center;background:linear-gradient(135deg,#0b63ce,#19b5e6);color:#fff;border-radius:28px;padding:40px;margin:28px 0}footer{text-align:center;color:#5b7290;padding:28px}"
      "@media(max-width:760px){.hero{grid-template-columns:1fr;padding:30px 22px}.cards,.prices{grid-template-columns:1fr}}")
    body = f"""<!doctype html><html lang="{html_lang}"{direction}><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><link rel="canonical" href="{url}">{hreflang}
<meta name="description" content="{html.escape(intro)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(intro)}">
<meta property="og:type" content="website">
<meta property="og:image" content="https://www.serviceapp.mobi/landing/assets/serviceapp-logo.webp">
<link rel="icon" href="../assets/serviceapp-logo.webp">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{css}</style></head>
<body><header><img src="../assets/serviceapp-logo.webp" alt="ServiceApp" width="44" height="39"><b>Service<span>App</span></b></header>
<main class="wrap"><section class="hero"><div><h1>{html.escape(title)}</h1><p>{html.escape(intro)}</p>
<p><a class="btn" href="{cta_url}">{html.escape(t['cta'])}</a></p></div>
<div class="phone" aria-hidden="true"><div class="call"><div class="avatar">☎</div><div><b>AI Receptionist</b><br><small>{html.escape(city_display)} · 24/7</small></div></div>
<div class="wave"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
<div class="bubble">{html.escape(faq[0][0])}</div><div class="bubble me">{html.escape(faq[0][1])}</div></div></section>
<section class="cards">{benefits}</section>{price_cards}
<section>{faq_html}</section>
<section class="cta"><h2>{html.escape(t['cta'])}</h2><p>{html.escape(intro)}</p>
<a class="btn" href="{cta_url}">{html.escape(t['cta'])}</a></section></main>
<footer>ServiceApp · AI Receptionist · {html.escape(city_display)}, {html.escape(cname)}</footer>
</body></html>"""
    return {"slug": s, "url": url, "country": country, "city": city_display,
            "city_key": city_key, "industry": label, "industry_key": ikey,
            "lang": lang, "cta_lang": cl,
            "main_site_lang_gap": cl != lang,
            "price_gap": country in PRICE_GAPS, "html": body}

def manifest():
    pages = []
    for cc, (_cname, variants) in COUNTRIES.items():
        for lang, cities in variants:
            for city_key, _display in cities:
                for ikey in INDUSTRY_KEYS:
                    p = page(cc, city_key, ikey, lang=lang)
                    p.pop("html"); pages.append(p)
    langs = {}
    for cc, (_cname, variants) in COUNTRIES.items():
        langs[cc] = [lg for lg, _ in variants]
    return {"product": "ai-receptionist", "count": len(pages),
            "countries": len(COUNTRIES), "languages": langs,
            "language_notes": LANGUAGE_NOTES,
            "price_gaps": PRICE_GAPS, "pages": pages,
            "sitemap": [p["url"] for p in pages], "deployed": False}

def deploy(*a, **k):
    Config().assert_not_live("deploy landing pages to www")
