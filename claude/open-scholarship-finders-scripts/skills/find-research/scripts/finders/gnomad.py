"""gnomAD: the gene reference records of the Genome Aggregation Database, on GRCh38. No variants.

https://gnomad.broadinstitute.org/data#api
"""
import re

from finder_core import FinderError, I, clean, form_encode, get, is_safe_integer, num, to_json, trim
from lookup import returned_id

ORIGIN = "https://gnomad.broadinstitute.org"
SEARCH = "query($q:String!){gene_search(query:$q,reference_genome:GRCh38){ensembl_id symbol}}"
GENE = ("query($id:String,$symbol:String){gene(gene_id:$id,gene_symbol:$symbol,reference_genome:GRCh38)"
        "{gene_id gene_version symbol name chrom start stop strand hgnc_id ncbi_id omim_id canonical_transcript_id}}")
ENSEMBL = re.compile("ENSG[0-9]{11}")


def normalize(rid):
    found = re.fullmatch(r"(?:https://gnomad\.broadinstitute\.org/gene/)?([a-z0-9][a-z0-9_.-]{0,29})(?:\?dataset=[a-z0-9_]{1,40})?",
                         trim(rid) if isinstance(rid, str) else "", I)
    if not found:
        raise FinderError("invalid")
    name = found.group(1)
    return name.upper() if ENSEMBL.fullmatch(name.upper()) else name


def gene_id(value):
    rid = returned_id(normalize, value)
    if not ENSEMBL.fullmatch(rid):
        raise FinderError("schema")
    return rid


async def ask(request_json, query, **variables):
    data = await request_json(ORIGIN + "/api?" + form_encode([("query", query), ("variables", to_json(variables))]))
    problems = get(data, "errors")
    if problems:
        said = clean(get(get(problems, 0), "message")).lower()
        raise FinderError("busy" if "rate limit" in said else "unavailable" if "not found" in said else "schema")
    return get(data, "data")


def found_gene(rid, symbol, **more):
    return {"id": rid, "title": clean(symbol, 60) or rid, "url": ORIGIN + "/gene/" + rid + "?dataset=gnomad_r4",
            "source": "gnomAD gene reference", "referenceGenome": "GRCh38", **more}


async def search(request_json, query, limit, page):
    # gnomAD answers with a few genes at once and has no pages.
    rows = get(await ask(request_json, SEARCH, q=query), "gene_search")
    if not isinstance(rows, list):
        raise FinderError("schema")
    return {"rows": rows[limit * (page - 1):], "total": len(rows),
            "parse": lambda row: found_gene(gene_id(get(row, "ensembl_id")), get(row, "symbol"))}


async def record(request_json, rid):
    row = get(await ask(request_json, GENE, **{"id" if ENSEMBL.fullmatch(rid) else "symbol": rid}), "gene")
    if row is None:
        raise FinderError("unavailable")
    found = gene_id(get(row, "gene_id"))
    if rid.upper() not in (found, clean(get(row, "symbol"), 60).upper()):
        raise FinderError("schema")
    start, stop = get(row, "start"), get(row, "stop")
    return found_gene(found, get(row, "symbol"), name=clean(get(row, "name"), 300) or None,
                      version=clean(get(row, "gene_version"), 12) or None, chromosome=clean(get(row, "chrom"), 12) or None,
                      start=num(start) if is_safe_integer(start) else None, stop=num(stop) if is_safe_integer(stop) else None,
                      strand=clean(get(row, "strand"), 4) or None, hgncId=clean(get(row, "hgnc_id"), 20) or None,
                      ncbiGeneId=clean(get(row, "ncbi_id"), 20) or None, omimId=clean(get(row, "omim_id"), 20) or None,
                      canonicalTranscript=clean(get(row, "canonical_transcript_id"), 30) or None)


PROVIDER = {
    "key": "gnomad", "name": "gnomAD", "origin": ORIGIN, "searchBy": "by gene symbol or Ensembl gene ID",
    "idHelp": "Use a gene symbol such as BRCA1, an Ensembl gene ID or a gnomAD gene link.",
    "normalize": normalize, "search": search, "record": record,
}
