"""Learning loop: bounded weights, exploration, journal. Caps/senders/
pause thresholds stay outside the loop (same rule as existing agents)."""
def weight(yield_rate):
    return max(0.25,min(2.0,0.25+yield_rate*1.75))
def weekly_report(stats):
    return {"sent":stats.get("sent",0),"cap":20,
            "bounce_rate":stats.get("bounces",0)/max(stats.get("sent",0),1),
            "opens":stats.get("opens",0),"replies":stats.get("replies",0),
            "payments":stats.get("payments",0),
            "note":"journal must persist between runs (cache/DB) or learning resets"}

def seo_weights(rows):
    """Bounded [0.25,2.0] weights per slug from Search Console rows;
    exploration floor keeps new pages testable. Caps/gates unchanged."""
    out={}
    for r in rows:
        rate=(r.get("clicks",0)+1)/max(r.get("impressions",0)+20,1)
        out[r["slug"]]=weight(min(rate*10,1.0))
    return out
