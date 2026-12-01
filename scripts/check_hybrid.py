"""Readiness and optional ONE explicit live OpenCode free-model call.

Usage: python scripts/check_hybrid.py
       python scripts/check_hybrid.py --live
       python scripts/check_hybrid.py --paid-live   # may bill; separate opt-in
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.hybrid_ai import connection_status, opencode_marketing_json, deepseek_json

def main():
    ap=argparse.ArgumentParser(description="MerchantScope OpenCode free + DeepSeek paid fallback")
    mx=ap.add_mutually_exclusive_group()
    mx.add_argument("--live",action="store_true",help="One network request through the OpenCode free model (quota-limited)")
    mx.add_argument("--paid-live",action="store_true",help="One billable DeepSeek API request if configured")
    args=ap.parse_args()
    status=connection_status()
    print(json.dumps(status,ensure_ascii=False,indent=2))
    if args.live:
        try: result=opencode_marketing_json("Return a JSON object with status equal to ok and no other keys.")
        except Exception as exc:
            print("Free OpenCode smoke failed: "+str(getattr(exc,"detail","connection or parsing failure")))
            return 2
        if result.get("status")!="ok":
            print("OpenCode responded, but not with the expected structured output.")
            return 2
        print("OpenCode free-model structured JSON: OK")
    elif args.paid_live:
        if not status["deepseek_configured"]:
            print("DeepSeek paid API not configured.")
            return 2
        result=deepseek_json("Return only JSON with status equal to ok.")
        if result.get("status")!="ok":return 2
        print("DeepSeek paid API contract: OK (may have incurred a charge).")
    return 0

if __name__=="__main__":raise SystemExit(main())
