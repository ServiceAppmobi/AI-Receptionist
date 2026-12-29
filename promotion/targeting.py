"""Micro/small-firm targeting for AI Receptionist. Planning only.

Best target: owner-operated firms that lose revenue when a call is missed
while the owner is working, with a client, or after hours. Message is the
pain (missed call = lost client), not the technology ("AI").
"""
SEGMENTS = [
 # key, label, pain, priority 1-5, best channels
 ("trades", "electricians/plumbers/builders/locksmiths/HVAC", "on a job, cannot answer", 5,
  ["reel", "tiktok", "facebook_group", "landing", "lead_email"]),
 ("home_services", "cleaning/moving/renovation/gardening", "at client site all day", 5,
  ["reel", "tiktok", "facebook_group", "landing"]),
 ("beauty", "hairdressers/beauty/barbers", "hands busy, booking calls missed", 4,
  ["instagram_story", "reel", "landing"]),
 ("health", "dentists/physio/clinics/vets", "reception overloaded, after-hours demand", 4,
  ["linkedin", "landing", "lead_email"]),
 ("auto", "workshops/tyres/detailing", "in the workshop, phone in office", 4,
  ["reel", "facebook_group", "landing"]),
 ("hospitality", "restaurants/cafes/small hotels/pensjonaty", "evening/weekend reservations", 4,
  ["instagram_story", "landing", "lead_email"]),
 ("professional", "lawyers/accountants/real estate/insurance", "in meetings, high value per call", 3,
  ["linkedin", "landing", "lead_email"]),
 ("education", "language schools/tutors/driving schools", "lessons during enquiry hours", 3,
  ["landing", "lead_email", "linkedin"]),
]
HOOKS_PAIN = {
 "pt": ["Ligação não atendida = cliente perdido.",
        "Atende fora do horário, quando você já fechou.",
        "Agenda enquanto você trabalha."],
 "es": ["Llamada no contestada = cliente perdido.",
        "Contesta fuera de horario, cuando ya cerraste.",
        "Agenda mientras trabajas."],
 "en": ["Missed call = lost client.",
        "Answers after hours, when you are closed.",
        "Books appointments while you work."],
 "pl": ["Nieodebrany telefon = utracony klient.",
        "Odbiera po godzinach, gdy już zamknąłeś.",
        "Umawia wizyty, gdy pracujesz."],
}

def segments(min_priority=1):
    return [{"key": k, "label": label, "pain": pain, "priority": p,
             "channels": ch, "firm_size": "micro/small (1-20)",
             "status": "PLAN_ONLY"}
            for k, label, pain, p, ch in SEGMENTS if p >= min_priority]

def score(candidate):
    """Rank a firm/directory/discussion candidate; never contacts anyone."""
    s = 0
    if candidate.get("owner_operated"): s += 3
    if candidate.get("misses_calls_signal"): s += 3  # e.g. 'call us', no booking form
    if candidate.get("after_hours_demand"): s += 2
    if candidate.get("segment_priority", 0) >= 4: s += 2
    if candidate.get("has_website") is False: s += 1  # landing can be their page
    if candidate.get("large_chain"): s -= 5
    return {"score": s, "tier": "A" if s >= 7 else "B" if s >= 4 else "C",
            "action": "shortlist_for_approval" if s >= 4 else "skip"}
