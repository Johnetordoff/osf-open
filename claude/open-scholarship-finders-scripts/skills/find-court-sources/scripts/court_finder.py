"""Local public-source directory. No network, credentials, or telemetry."""
import argparse
import json
import pathlib
import re
import sys
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent
MAX_FEED = 2_000_000
MESSAGES = {
'en': {'directory':'Court source directory (not live case search)','feed':'Local feed snapshot; provenance and current status unverified','missing':'No matching entry','guide':'Open the official source to verify the result.','error':'Invalid input or unsupported scope'},
'es': {'directory':'Directorio de fuentes judiciales (sin búsqueda de casos en directo)','feed':'Copia local del canal; procedencia y vigencia sin verificar','missing':'No hay coincidencias','guide':'Abra la fuente oficial para verificar el resultado.','error':'Entrada inválida o ámbito no admitido'},
'fr': {'directory':'Répertoire des sources judiciaires (sans recherche de dossiers en direct)','feed':'Copie locale du flux ; provenance et actualité non vérifiées','missing':'Aucun résultat correspondant','guide':'Consultez la source officielle pour vérifier le résultat.','error':'Entrée invalide ou périmètre non pris en charge'},
'ar': {'directory':'دليل المصادر القضائية (لا يشمل البحث المباشر في القضايا)','feed':'نسخة محلية من الخلاصة؛ لم يُتحقق من المصدر أو الحالة الراهنة','missing':'لا توجد نتائج مطابقة','guide':'افتح المصدر الرسمي للتحقق من النتيجة.','error':'إدخال غير صالح أو نطاق غير مدعوم'},
'zh': {'directory':'法院来源目录（不提供实时案件检索）','feed':'本地订阅源快照；来源及最新状态未经核实','missing':'无匹配条目','guide':'请查阅官方来源核实结果。','error':'输入无效或范围不受支持'},
'ru': {'directory':'Каталог судебных источников (без поиска дел в реальном времени)','feed':'Локальная копия ленты; источник и актуальность не проверены','missing':'Совпадений нет','guide':'Откройте официальный источник для проверки результата.','error':'Недопустимый ввод или неподдерживаемая область'},
}
# How legal citations shorten a state's name. The two-letter postal code and the full name work as well.
CITED = {
    'Alabama':'ala','Arizona':'ariz','Arkansas':'ark','California':'cal','Colorado':'colo','Connecticut':'conn','Delaware':'del',
    'Florida':'fla','Hawaii':'haw','Illinois':'ill','Indiana':'ind','Kansas':'kan','Massachusetts':'mass','Michigan':'mich',
    'Minnesota':'minn','Mississippi':'miss','Montana':'mont','Nebraska':'neb','Nevada':'nev','Northern Mariana Islands':'nmari',
    'Oklahoma':'okla','Oregon':'or','Tennessee':'tenn','Texas':'tex','Washington':'wash','West Virginia':'wva','Wisconsin':'wis',
    'Wyoming':'wyo','Pennsylvania':'penn',
}
def normalize(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def words(s):
    """The words to match: without periods, and with U.S., 2d and 3d as the directory writes them."""
    same={'us':'united states','2d':'2nd','3d':'3rd','ct':'court','bankr':'bankruptcy'}
    return ' '.join(same.get(w,w) for w in re.sub(r'[.,]','',normalize(s)).split())
def short_names(r):
    """How people write a federal trial court: SDNY, N.D. Cal. or D. Mass."""
    if r['kind'] not in ('district','bankruptcy_scope'):return set()
    side=re.search(r'\b(Northern|Southern|Eastern|Western|Middle|Central) District',r['name'])
    code=r['govinfo_code'][:-1]
    state={code[:-1] if side else code,CITED.get(r['region'],''),re.sub('[^a-z]','',r['region'].lower())}-{''}
    return {(side[1][0].lower() if side else '')+'d'+name for name in state}
def load_catalog():
    return json.loads((ROOT/'court-catalog.json').read_text(encoding='utf-8'))
def directory_search(rows, query, kind=None, offset=0, limit=20):
    if not 1<=limit<=50 or offset<0 or offset>10000 or len(query)>200:
        raise ValueError()
    rows=[r for r in rows if not kind or r['kind']==kind]
    # A short name for one court, such as EDNY or Bankr. D. Del., comes before a search for its letters.
    brief=re.sub('[^a-z0-9]','',normalize(query))
    plain=re.sub('bankruptcycourt|bankruptcy|bankr|^us(?=[nsewmc]?d)','',brief)
    items=[r for r in rows if plain in short_names(r) and r['kind']==('bankruptcy_scope' if 'bankr' in brief else 'district')]
    if not items:
        items=[r for r in rows if all(t in words(' '.join(r[k] for k in ('id','name','region','circuit','kind','govinfo_code'))) for t in words(query).split())]
    return {'total':len(items),'offset':offset,'next_offset':offset+limit if offset+limit<len(items) else None,'records':items[offset:offset+limit]}
def directory_lookup(rows, key):
    result=[r for r in rows if normalize(r['id'])==normalize(key)]
    return result[0] if len(result)==1 else None
def safe_detail(link, code):
    # Only exact canonical public GovInfo opinion detail links. No URL fetch.
    try:u=urllib.parse.urlsplit(link)
    except ValueError:return None
    if u.scheme!='https' or u.netloc!='www.govinfo.gov' or u.query or u.fragment:
        return None
    parts=u.path.split('/')
    if len(parts)!=5 or parts[:3]!=['','app','details']:return None
    pkg,granule=parts[3:]
    if not re.fullmatch(r'USCOURTS-'+re.escape(code)+r'-[A-Za-z0-9_-]{1,110}',pkg):return None
    if not re.fullmatch(re.escape(pkg)+r'-[0-9]{1,8}',granule):return None
    return (pkg,granule)
def feed_snapshot(rows,key,raw):
    r=directory_lookup(rows,key)
    if not r or r['rss_index_listed']!='listed' or not r['govinfo_code'] or len(raw)>MAX_FEED:
        raise ValueError()
    # ElementTree does not resolve external entities; reject DTD/entity declarations and non-UTF8 before parse.
    txt=raw.decode('utf-8-sig')
    if re.search(r'<!\s*(?:DOCTYPE|ENTITY)',txt,re.I) or '\x00' in txt:raise ValueError()
    root=ET.fromstring(txt)
    if root.tag!='rss' or root.find('channel') is None:raise ValueError()
    out={}
    for item in root.findall('./channel/item')[:500]:
        link=(item.findtext('link') or '').strip()
        ids=safe_detail(link,r['govinfo_code'])
        if not ids:continue
        pkg,granule=ids
        # Do not retain party/caption text or any source descriptions.
        rec={'id':granule,'package_id':pkg,'court_id':key,'court':r['name'],'source_url':link,'feed_timestamp':(item.findtext('pubDate') or '').strip()[:80],
             'status':'local_snapshot_unverified'}
        out[granule]=rec
    return list(out.values())
def main():
    p=argparse.ArgumentParser(description='Offline court directory. No live case search.')
    p.add_argument('--language',choices=MESSAGES,default='en')
    sub=p.add_subparsers(dest='op',required=True)
    d=sub.add_parser('search');d.add_argument('query');d.add_argument('--kind');d.add_argument('--limit',type=int,default=20);d.add_argument('--offset',type=int,default=0)
    l=sub.add_parser('lookup');l.add_argument('id')
    h=sub.add_parser('route');h.add_argument('id')
    f=sub.add_parser('import-feed');f.add_argument('court_id');f.add_argument('file',type=pathlib.Path);f.add_argument('--id',help='Exact opinion granule ID')
    a=p.parse_args();m=MESSAGES[a.language]
    rows=load_catalog()
    try:
        if a.op=='search':
            result=directory_search(rows,a.query,a.kind,a.offset,a.limit);msg=m['directory']
        elif a.op=='route':
            r=directory_lookup(rows,a.id)
            if not r:result=None;msg=m['missing']
            else:
                result={'evidence_type':'directory_source_lead','scope_id':r['id'],
                    'court':r['name'],'official_source':r['source_url'],
                    'court_site':r.get('court_url'),'govinfo_page':r.get('govinfo_url'),
                    'documentation':r['evidence_url'],'access':r['access'],
                    'access_status':r['status'],'live_qa':r['live_qa'],
                    'next_step':r['technical_route'],'identifier_scheme':r['lookup_key'],
                    'study_ledger_handoff':'manual export; no project access or write performed'}
                msg=m['directory']
        elif a.op=='lookup':
            result=directory_lookup(rows,a.id);msg=m['directory'] if result else m['missing']
        else:
            with a.file.open('rb') as fh:raw=fh.read(MAX_FEED+1)
            result=feed_snapshot(rows,a.court_id,raw);msg=m['feed']
            if a.id:result=[r for r in result if r['id']==a.id]
        print(json.dumps({'notice':msg,'verify':m['guide'],'data':result},ensure_ascii=False,indent=2))
        return 0
    except (ValueError,OSError,ET.ParseError):
        print(json.dumps({'error':m['error']},ensure_ascii=False));return 2
if __name__=='__main__':sys.exit(main())
