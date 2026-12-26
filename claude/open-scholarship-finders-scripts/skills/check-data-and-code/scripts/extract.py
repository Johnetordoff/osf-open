"""Offline candidate extraction. Never connects or forwards a passage."""
import sys, re, json
from itertools import islice
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from records import identifier

# Papers wrap identifiers in brackets, quotes and markup, so look anywhere in the passage.
# An identifier ends at a space, a quote, an angle bracket or common non-ASCII punctuation.
END=r"[^\s<>\"\u2018\u2019\u201c\u201d\u00ab\u00bb\u2039\u203a，。；：、！？（）【】《》،؛؟]+"
FOUND=re.compile(r"(?i)(?:https?://(?:(?:dx|www)\.)?doi\.org/|doi:\s*(?=10\.)|(?<![\w.])(?=10\.\d{4,9}/)"
                 r"|(?P<github>(?:https?://|(?<![\w./@-]))(?:www\.)?github\.com/))(?P<rest>"+END+")")
LINK=re.compile(r"(?i)https?://"+END)
PAIRS={")":"(","]":"[","}":"{"}

def tidy(text):
    """Drop sentence punctuation and closing brackets that belong to the passage, not the identifier."""
    while text and (text[-1] in ".,;:'*" or (text[-1] in PAIRS and text.count(text[-1])>text.count(PAIRS[text[-1]]))):
        text=text[:-1]
    return text

def candidates(passage):
    found={}  # An ordered set of unique IDs in first-seen order.
    ambiguous=0
    spans=[]
    # These are suggestions only. Preserve uncertain cases for manual review.
    for match in FOUND.finditer(passage):
        spans.append(match.span())
        text=tidy(match["rest"])
        if match["github"]:
            # A link can point at a branch, a file or an issue. The repository is the first two parts.
            parts=re.split(r"[/?#]",text)
            text="/".join(parts[:2]).removesuffix(".git") if len(parts)>1 and parts[1] else ""
        key=identifier(text,"github" if match["github"] else "crossref")
        if key is None or key.count("(")!=key.count(")"):
            ambiguous+=1
            continue
        found[key]=None
    starts={a for a,_ in spans}
    ends={b for _,b in spans}
    others=0
    for match in LINK.finditer(passage):
        # A DOI or GitHub match either begins with the link or ends where the link ends.
        others+=match.start() not in starts and match.end() not in ends
    return {"candidate_identifiers":list(islice(found,12)),"not_shown":max(0,len(found)-12),"ambiguous":ambiguous,
            "other_links":others,
            "review":"Compare each candidate with the original. Open the other links yourself, because only DOIs and GitHub addresses are read. Confirm the registry, role and public status before selecting IDs. No lookup performed."}

if __name__=="__main__":
    buf=sys.stdin.buffer.read(32769)
    if len(buf)>32768: sys.exit("Choose a shorter passage, up to 32 KiB.")
    try: print(json.dumps(candidates(buf.decode("utf-8")),indent=2))
    except UnicodeDecodeError: sys.exit("Use a UTF-8 plain text passage.")
