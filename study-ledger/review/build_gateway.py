"""Build the offline publishing gateway or the same assets for the Pages bundler."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWL = "052928257b6d02b97af1711ab7a6f64dc9320c4adbbd5bf498d293649f81d93c"


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def build(logo):
    if sha256(logo).hexdigest() != OWL:
        raise ValueError("Unrecognized brand asset")

    def read(name):
        return (HERE / name).read_bytes().decode("utf-8")

    css, init = read("gateway.css"), read("publish.js")
    institutions = json.loads(read("institutions.json"))
    for item in institutions:
        item.pop("discovery", None)
    data = compact(dict(institutions=institutions, locales=json.loads(read("gateway-labels.json"))))
    code = read("gateway.js") + "\nconst {institutions,locales}=" + data.replace("<", "\\u003c") + ";\n"
    image = '<img src="data:image/png;base64,' + b64encode(logo).decode("ascii") + '" alt="" width="52" height="52">'
    html = read("publish.html").replace("/* gateway styles */", css, 1).replace("<!-- owl -->", image, 1)
    script = code + init
    digest = b64encode(sha256(script.encode()).digest()).decode("ascii")
    policy = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; '
              "style-src 'unsafe-inline'; script-src 'sha256-" + digest + "'; base-uri 'none'; form-action 'none'\">")
    tag = '<script type="module" src="/review/publish.mjs"></script>'
    if html.count(tag) != 1 or html.count("<!-- policy -->") != 1 or "</script" in script.lower():
        raise ValueError("Unexpected offline script or policy boundary")
    offline = html.replace("<!-- policy -->", policy).replace(tag, "<script>" + script + "</script>")
    js = "text/javascript; charset=utf-8"
    assets = {
        "/review/publish": ["text/html; charset=utf-8", html],
        "/review/gateway.mjs": [js, code + "export {mountGateway,institutions,locales};"],
        "/review/publish.mjs": [js, "import {mountGateway,institutions,locales} from './gateway.mjs';\n" + init],
    }
    return {"assets": assets, "offline": offline, "css": css}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", action="store_true", help="Read logo bytes on stdin and write the full asset map")
    args = parser.parse_args()
    logo = sys.stdin.buffer.read() if args.assets else (HERE.parents[1] / "marketing/finder-logos/master.png").read_bytes()
    result = build(logo)
    sys.stdout.buffer.write((compact(result) if args.assets else result["offline"]).encode())
