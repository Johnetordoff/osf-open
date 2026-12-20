#!/usr/bin/env python3
"""Build a discovery inventory. Nothing here authorizes calls to registry URLs.

Python 3.10+. Run with --download once to cache the public Zenodo releases
and OpenAlex source pages. Subsequent runs are offline. Use a fresh --cache
directory for a new snapshot. Optionally put previously saved OpenAIRE Graph
v4 "Institutional Repository" pages in CACHE/aire/{page}.json for enrichment.
A page may add repositories or endpoints to the dated dataset. The live
Graph API is never queried by this script. See the inventory source column.

Data: OpenAIRE Graph (Manghi et al., 12.0.0, doi:10.5281/zenodo.23496168,
CC BY 4.0), OpenAlex sources (https://openalex.org, CC0), and ROR
(doi:10.5281/zenodo.25205091, CC0). Filtered, linked, and deduplicated here.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import tarfile
import time
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

FILES = {
    'datasource.tar': (23496168, 'datasource.tar', 'd4597d672047eab76d0e88f0c69b23c9'),
    'organization.tar': (23496168, 'organization.tar', '97c0f0121a311dff2c04daf7a5b741fd'),
    'organization_provides.tar': (23496168, 'organization_provides.tar', '6ec1fbb069d13feb91520ef1d8d725fc'),
    'ror.zip': (25205091, 'v2.17-2026-12-14-ror-data.zip', '1cbe52036e1c87792a16935adf1daf88')
}
ALEX = ('https://api.openalex.org/sources?filter=type:repository&per_page=200'
        '&select=id,display_name,host_organization,host_organization_name,homepage_url,country_code,works_count&page=')
FIELDS = ('name website country institution ror ror_education openalex openaire aliases '
          'openalex_hosts openalex_works openaire_endpoints source').split()
INSTITUTIONAL = 'pubsrepository::institutional'


def cached(path, url, download):
    if download and not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        # Stop on HTTP errors including 429. Preserve completed pages for resume.
        with urlopen(url, timeout=120) as response:
            data = response.read()
        part = path.with_suffix('.part')
        part.write_bytes(data)
        part.replace(path)
        time.sleep(1)
    return path.read_bytes()


def records(path):
    # Stream only data members. No extraction onto the filesystem.
    with tarfile.open(path) as archive:
        for member in archive:
            if member.isfile() and member.name.endswith('.gz'):
                with gzip.open(archive.extractfile(member)) as stream:
                    for line in stream:
                        yield json.loads(line)


def alex_sources(cache, download):
    result = {}
    page = 1
    while True:
        path = cache / 'alex' / f'{page}.json'
        data = json.loads(cached(path, ALEX + str(page), download))
        meta = data['meta']
        if meta['page'] != page or meta['per_page'] != 200:
            raise ValueError(f'Unexpected page {path}')
        for row in data['results']:
            result[row['id']] = row
        if page * 200 >= meta['count']:
            if len(result) != meta['count']:
                raise ValueError('OpenAlex count changed or duplicate pages were returned')
            return result
        page += 1


def ror_index(path):
    orgs = {}
    names = defaultdict(set)
    with zipfile.ZipFile(path) as archive:
        name = next(n for n in archive.namelist() if n.endswith('.csv'))
        with io.TextIOWrapper(archive.open(name), encoding='utf-8-sig') as stream:
            for row in csv.DictReader(stream):
                if row['status'] != 'active':
                    continue
                rid = row['id']
                country = row['locations.geonames_details.country_code'].split(';')[0]
                orgs[rid] = (country, 'education' in row['types'].split('; '))
                labels = [row['names.types.ror_display']]
                labels += [name.partition(': ')[2] for name in row['names.types.label'].split('; ')]
                for label in labels:
                    if label.strip():
                        names[label.strip().casefold()].add(rid)
    return orgs, names


def providers(cache, rows):
    linked = defaultdict(set)
    for row in records(cache / 'organization_provides.tar'):
        if row['target'] in rows and row['sourceType'] == 'organization':
            linked[row['source']].add(row['target'])
    for org in records(cache / 'organization.tar'):
        if org['id'] in linked:
            pids = [p['value'] for p in org.get('pids') or [] if p['scheme'].lower() == 'ror']
            for target in linked[org['id']]:
                yield target, (org.get('legalName'), (org.get('country') or {}).get('code'), pids)


def website_key(url, rid):
    # A missing, ambiguous, or invalid website is never a join key.
    try:
        parts = urlsplit(url)
        if (parts.scheme in ('http', 'https') and parts.hostname and not parts.username
                and not any(c.isspace() for c in url)):
            if parts.query or parts.fragment:
                return ('exact', url)
            return ('web', parts.hostname, parts.port, parts.path or '/')
    except ValueError:
        pass
    return ('record', rid)


def build(cache, download, per_source=False):
    for name, (zenodo_id, key, expected) in FILES.items():
        raw = cached(cache / name, f'https://zenodo.org/api/records/{zenodo_id}/files/{key}/content', download)
        if hashlib.md5(raw, usedforsecurity=False).hexdigest() != expected:
            raise ValueError(f'Download checksum mismatch for {name}')
        del raw
    alex = alex_sources(cache, download)
    orgs, names = ror_index(cache / 'ror.zip')
    rows = {r['id']: r for r in records(cache / 'datasource.tar')
            if (r.get('type') or {}).get('scheme') in (INSTITUTIONAL, 'datarepository::unknown')}
    live = set()
    organizations = defaultdict(list)
    for path in sorted((cache / 'aire').glob('*.json')):
        for row in json.loads(path.read_bytes())['results']:
            if row['type']['scheme'] != INSTITUTIONAL:
                raise ValueError(f'Unexpected OpenAIRE type in {path}')
            rid = row['id']
            rows[rid] = row
            live.add(rid)
            for link in row.get('links') or []:
                if link['header'].get('relationClass') == 'isProvidedBy':
                    pids = [p['value'] for p in link.get('pid') or [] if p['typeCode'].lower() == 'ror']
                    organizations[rid].append((link.get('legalname'), (link.get('country') or {}).get('code'), pids))
    for target, provider in providers(cache, rows):
        if target not in live or not organizations[target]:
            organizations[target].append(provider)
    groups = defaultdict(lambda: defaultdict(list))

    def add(row, info, is_alex):
        rid = row['id']
        url = (row.get('homepage_url' if is_alex else 'websiteUrl') or '').strip()
        fields = defaultdict(list)
        for name, country, ids in info:
            fields['institution'].append(name)
            fields['country'].append(country)
            # Permit a fallback only for a globally unique exact ROR name,
            # with no country contradiction. Never infer from a domain suffix.
            matches = names.get((name or '').strip().casefold(), set())
            if not ids and len(matches) == 1:
                candidate = next(iter(matches))
                if not country or country == orgs[candidate][0]:
                    ids = [candidate]
            fields['ror'].extend(ids)
            for key in ids:
                if key in orgs:
                    fields['country'].append(orgs[key][0])
                    fields['ror_education'].append('yes' if orgs[key][1] else 'no')
        if is_alex:
            fields['openalex'].append(rid.rsplit('/', 1)[-1])
            fields['openalex_hosts'].append((row.get('host_organization') or '').rsplit('/', 1)[-1])
            fields['openalex_works'].append(str(row['works_count']))
            fields['name'].append(row['display_name'])
            fields['source'].append('OpenAlex')
        else:
            if row['type']['scheme'] != INSTITUTIONAL:
                if 'yes' not in fields['ror_education']:
                    return
                fields['source'].append('OpenAIRE data')
            else:
                fields['source'].append('OpenAIRE API' if rid in live else 'OpenAIRE institutional')
            fields['openaire'].append(rid)
            fields['openaire_endpoints'].extend(row.get('endpoints') or [])
            fields['name'].extend([row.get('officialName'), row.get('englishName')])
        fields['website'].append(url)
        group = groups[('record', rid) if per_source else website_key(url, rid)]
        for column, values in fields.items():
            group[column].extend(values)

    for row in sorted(rows.values(), key=lambda row: row['id']):
        add(row, organizations[row['id']], False)
    for row in sorted(alex.values(), key=lambda row: row['id']):
        add(row, [(row.get('host_organization_name'), row.get('country_code'), [])], True)
    print(f'{len(alex)} OpenAlex, {len(live)} OpenAIRE API, {len(groups)} groups')
    for group in groups.values():
        values = {k: list(dict.fromkeys(' '.join(v.split()) for v in vs if v and v.strip()))
                  for k, vs in group.items()}
        labels = values.get('name') or ['']
        values['name'], values['aliases'] = labels[:1], labels[1:]
        values['website'] = sorted(values['website'], key=lambda v: not v.lower().startswith('https://'))[:1]
        statuses = values.get('ror_education', [])
        values['ror_education'] = ['yes' if 'yes' in statuses else 'no' if statuses else 'unknown']
        # Work counts correspond to source IDs in order, even when equal.
        values['openalex_works'] = group['openalex_works']
        yield {key: ' | '.join(values.get(key, [])) for key in FIELDS}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache', type=Path, default=Path('cache'))
    p.add_argument('--output', type=Path, default=Path('registry.csv'))
    p.add_argument('--download', action='store_true', help='Fetch missing pinned releases and OpenAlex source pages')
    p.add_argument('--per-source', action='store_true', help='Keep one row per source ID')
    args = p.parse_args()
    result = sorted(build(args.cache, args.download, args.per_source), key=lambda r: (r['name'].casefold(), r['website']))
    out = args.output.with_suffix('.csv.tmp')
    with out.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(result)
    out.replace(args.output)


if __name__ == '__main__':
    main()
