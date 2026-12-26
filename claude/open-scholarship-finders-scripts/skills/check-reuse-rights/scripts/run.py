"""Run in isolation with python3 -I -B run.py --public < selected.json."""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from records import collect
from product import report, NAME

def main():
    parser=argparse.ArgumentParser(description=NAME)
    parser.add_argument("--public",action="store_true",required=True,help="look up selected public IDs only")
    parser.parse_args()
    try:
        data=sys.stdin.buffer.read(32769)
        if len(data)>32768: raise ValueError()
        obj=json.loads(data.decode("utf-8"))
        evidence=collect(obj)
    except (ValueError,RecursionError):
        print("Use 1–12 selected public identifiers as a JSON array (maximum 32 KiB). See the bundled guide.",file=sys.stderr)
        return 1
    output={"product":NAME,"assessment":report(evidence["items"]),"evidence":evidence}
    print(json.dumps(output,ensure_ascii=True,indent=2))
    return 2 if any(x["state"]!="matched" for x in evidence["items"]) else 0

if __name__=="__main__": sys.exit(main())
