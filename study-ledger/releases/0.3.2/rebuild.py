from pathlib import Path
import json, hashlib, argparse
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser();parser.add_argument("--out",required=True,type=Path);args=parser.parse_args()
OUT=args.out.resolve()
if OUT == (ROOT.parents[1]/"downloads"/"0.3.2").resolve(): raise SystemExit("Build into a separate directory to preserve the published files.")
OUT.mkdir(parents=True,exist_ok=True)
GATEWAY="https://open-scholarship-analytics.john-e-tordoff.workers.dev"
VERSION="0.3.2"
EXPECTED={"chatgpt":"e8f80e0966b564be3f7602a672829c2a87a3651cfdb611575086381610339548","claude":"b10c72c49f4a351b771c12d240cb19690ff0983018193034f936ca2591852c8e","deepseek":"0b29cd0ff62ff57b46b087dd6944342675467331939459eac5738825e54e55e8"}
def encode(obj): return (json.dumps(obj,indent=2)+"\n").encode()
def read(kind):
    path=ROOT.parents[1]/"downloads"/f"study-ledger-{kind}.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==EXPECTED[kind]
    with ZipFile(path) as z:
        assert z.testzip() is None
        return {n:z.read(n) for n in z.namelist()}
def write(kind,files):
    path=OUT/f"study-ledger-{kind}.zip"
    with ZipFile(path,"w") as z:
        for n,data in sorted(files.items()):
            info=ZipInfo(n); info.create_system=3; info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(path) as z:
        assert z.testzip() is None
        assert {n:z.read(n) for n in z.namelist()}==files
    return hashlib.sha256(path.read_bytes()).hexdigest()+"  "+path.name
def bump(files,path):
    item=json.loads(files[path]);item["version"]=VERSION;files[path]=encode(item)
lines=[]
chat=read("chatgpt");bump(chat,"plugin.json")
c=json.loads(chat["mcp.json"]);c["mcpServers"]["study-ledger"]["url"]=GATEWAY+"/mcp/chatgpt";chat["mcp.json"]=encode(c)
lines.append(write("chatgpt",chat))
for target in ("claude","claude-code"):
    files=read("claude");bump(files,".claude-plugin/plugin.json")
    p=json.loads(files[".claude-plugin/plugin.json"]);p["network"]["hosts"]=[GATEWAY.removeprefix("https://")];files[".claude-plugin/plugin.json"]=encode(p)
    j=json.loads(files[".mcp.json"]);j["mcpServers"]["study-ledger"]["url"]=GATEWAY+"/mcp/"+target;files[".mcp.json"]=encode(j)
    files["README.md"]=(ROOT/(target+".md")).read_bytes()+b"\n"
    lines.append(write(target,files))
    if target=="claude-code":
        mirror=OUT/"mirror"
        for n,d in files.items():
            dest=mirror/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(d)
deep=read("deepseek");prefix="study-ledger-deepseek/"
bump(deep,prefix+"plugin.json");bump(deep,prefix+"harness/package.json")
j=json.loads(deep[prefix+"harness/cordis.patch.yml"]);j[0]["insert"][0]["config"]["url"]=GATEWAY+"/mcp/deepseek";deep[prefix+"harness/cordis.patch.yml"]=encode(j)
deep[prefix+"server.json"]=(ROOT/"server.json").read_bytes()+b"\n"
deep[prefix+"README.md"]=deep[prefix+"clients/DEEPSEEK.md"]=(ROOT/"deepseek.md").read_bytes()+b"\n"
deep[prefix+"clients/deepseek_release.py"]=(ROOT/"deepseek_release.py").read_bytes()+b"\n"
lines.append(write("deepseek",deep))
(OUT/"SHA256SUMS").write_text("\n".join(lines)+"\n")
(OUT/"study-ledger-deepseek.sha256").write_text(lines[-1]+"\n")
print("\n".join(lines))
