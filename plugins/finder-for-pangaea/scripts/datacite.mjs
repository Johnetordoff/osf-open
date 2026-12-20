// Source: scripts/finders/datacite.mjs. Sync portable copies with scripts/sync_finders.py.
// https://support.datacite.org/docs/api-queries
import {clean, serveRepository} from './repository.mjs';

const origin = 'https://api.datacite.org';

export function serveDataCite({client, prefix, pattern, canonical, titleOnly = false, ...provider}) {
  function normalize(id) {
    if (typeof id !== 'string' || id.length > 320) throw new Error('invalid');
    const doi = id.trim().replace(/^(?:doi:\s*|https?:\/\/(?:dx\.)?doi\.org\/)/i, '');
    if (!pattern.test(doi)) throw new Error('invalid');
    return canonical(doi);
  }

  function indexedMetadata(item, requested) {
    const owner = item?.relationships?.client?.data;
    const a = item?.attributes;
    if (item?.type !== 'dois' || owner?.type !== 'clients' ||
        owner.id !== client || a?.state !== 'findable') throw new Error('unavailable');
    let id;
    try {
      id = normalize(item.id);
      if (id !== normalize(a.doi) || (requested && id !== requested)) throw new Error('mismatch');
    } catch { throw new Error('schema'); }
    const title = clean(a.titles?.[0]?.title, 500);
    if (!title) throw new Error('schema');
    const authors = Array.isArray(a.creators) ? a.creators : [];
    const result = {
      id, doi: id, title, url: 'https://doi.org/' + id,
      source: 'DataCite public DOI metadata only', repository: provider.name,
      metadataUrl: origin + '/dois/' + id,
      authors: authors.slice(0, requested ? 40 : 5)
        .map(c => clean(c?.name || [c?.givenName, c?.familyName].filter(Boolean).join(' '), 160)).filter(Boolean),
      authorCount: authors.length, published: Number.isInteger(a.publicationYear) ? String(a.publicationYear) : null,
      version: clean(a.version, 48) || null,
      license: clean(a.rightsList?.[0]?.rights || a.rightsList?.[0]?.rightsUri, 250) || null
    };
    if (requested) {
      const abstract = Array.isArray(a.descriptions) && a.descriptions.find(d => d?.descriptionType === 'Abstract');
      result.summary = clean(abstract?.description, 1500) || null;
      result.publisher = clean(a.publisher, 200) || null;
    }
    return result;
  }

  async function search(requestJSON, query, limit, page) {
    const params = new URLSearchParams({
      'client-id': client, prefix,
      query: titleOnly ? 'titles.title:"' + query.replace(/["\\]/g, ' ').trim() + '"' : query,
      'page[number]': String(page), 'page[size]': String(limit), 'disable-facets': 'true'
    });
    const response = await requestJSON(origin + '/dois?' + params);
    if (!Array.isArray(response?.data)) throw new Error('schema');
    return response.data.slice(0, limit).map(item => indexedMetadata(item));
  }

  async function record(requestJSON, doi) {
    const response = await requestJSON(origin + '/dois/' + doi);
    return indexedMetadata(response?.data, doi);
  }

  const searchBy = 'indexed by DataCite by ' + (titleOnly ? 'a public title phrase' : 'public keywords');
  return serveRepository({...provider, origin, searchBy, normalize, search, record});
}
