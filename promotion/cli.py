import argparse, json, sys
from .content import daily_plan
from .landing import manifest, deploy
from .leads import queue, Suppression, send
def main(argv=None):
    p=argparse.ArgumentParser(description="AI Receptionist promotion (dry-run only)")
    p.add_argument("cmd",choices=["plan","landing-manifest","leads-demo","publish","deploy","send"])
    p.add_argument("--lang",default="pt"); p.add_argument("--city",default="São Paulo")
    a=p.parse_args(argv)
    if a.cmd=="plan": print(json.dumps(daily_plan(a.lang,a.city),ensure_ascii=False,indent=1))
    elif a.cmd=="landing-manifest":
        m=manifest(); print(json.dumps({k:m[k] for k in ("product","count","price_gaps","deployed")},indent=1))
    elif a.cmd=="leads-demo":
        print(json.dumps(queue([{"email":"a@example.com","lang":a.lang}],Suppression()),indent=1))
    elif a.cmd in ("publish","deploy","send"):
        try:
            (deploy if a.cmd=="deploy" else send)()
        except RuntimeError as e:
            print(str(e),file=sys.stderr); return 2
    return 0
if __name__=="__main__": raise SystemExit(main())
