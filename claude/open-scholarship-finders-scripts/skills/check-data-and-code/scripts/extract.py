"""Offline candidate extraction. Never connects or forwards a passage."""
import sys, re, json
from itertools import islice
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from records import identifier

def candidates(passage):
    found={}  # An ordered set of unique IDs in first-seen order.
    ambiguous=0
    # Separate common non-ASCII punctuation without rewriting identifier bytes.
    # These are suggestions only. Preserve uncertain cases for manual review.
    for raw in re.split(r"[\s，。；：、！？（）【】《》‘’“”«»‹›،؛؟]+",passage):
        token=raw.strip('<>"')
        if not re.match(r"(?i)^(?:https://(?:dx\.)?doi\.org/|https://github\.com/|doi:|10\.\d{4,9}/)",token): continue
        github=token.lower().startswith("https://github.com/")
        if token.endswith((".",",",";",":")): token=token[:-1]
        key=identifier(token,"github" if github else "crossref")
        if key is None or key.count("(")!=key.count(")"):
            ambiguous+=1
            continue
        found[key]=None
    return {"candidate_identifiers":list(islice(found,12)),"not_shown":max(0,len(found)-12),"ambiguous":ambiguous,
            "review":"Compare each candidate with the original. Confirm the registry, role and public status before selecting IDs. No lookup performed."}

if __name__=="__main__":
    buf=sys.stdin.buffer.read(32769)
    if len(buf)>32768: sys.exit("Choose a shorter passage, up to 32 KiB.")
    try: print(json.dumps(candidates(buf.decode("utf-8")),indent=2))
    except UnicodeDecodeError: sys.exit("Use a UTF-8 plain text passage.")
