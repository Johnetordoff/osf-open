// Source: scripts/finders/affiliation.mjs. Copied into each R1 university Finder by r1/build.py.
// https://support.datacite.org/docs/api-queries
// One Finder per institution: DataCite DOIs whose creators or contributors list the
// institution's ROR ID. A record without that ID is never reported as a match.
import {clean, serveRepository} from './repository.mjs';

const origin = 'https://api.datacite.org';
const doiPattern = /^10\.\d{4,9}\/[^\s"<>\\]{1,280}$/;
// Keep the prefix/suffix slash; escape anything else that could change the request path.
const doiPath = doi => doi.split('/').map(encodeURIComponent).join('/');
export const rorId = value => {
  const m = typeof value === 'string' && value.trim().match(/^(?:https?:\/\/ror\.org\/)?(0[a-hj-km-np-tv-z0-9]{6}[0-9]{2})$/i);
  return m ? m[1].toLowerCase() : null;
};

export function affiliationProvider({rors, institution, ...provider}) {
  const scope = new Set(rors.map(rorId));
  if (!scope.size || scope.has(null)) throw new Error('Expected ROR IDs');
  const primary = rorId(rors[0]);

  function normalize(id) {
    if (typeof id !== 'string' || id.length > 320) throw new Error('invalid');
    const doi = id.trim().replace(/^(?:doi:\s*|dc:\s*|https?:\/\/(?:dx\.)?doi\.org\/)/i, '');
    if (!doiPattern.test(doi)) throw new Error('invalid');
    return doi.toLowerCase();
  }

  // Return the first affiliation on a creator or contributor that carries an in-scope ROR ID.
  function matchedAffiliation(a) {
    for (const person of [...(Array.isArray(a.creators) ? a.creators : []), ...(Array.isArray(a.contributors) ? a.contributors : [])]) {
      for (const aff of Array.isArray(person?.affiliation) ? person.affiliation : []) {
        const ror = rorId(aff?.affiliationIdentifier);
        if (ror && scope.has(ror) && (!aff.affiliationIdentifierScheme || /^ror$/i.test(aff.affiliationIdentifierScheme)))
          return {ror: 'https://ror.org/' + ror, name: clean(aff.name, 200) || institution};
      }
    }
    return null;
  }

  function verified(item, requested) {
    const a = item?.attributes;
    if (item?.type !== 'dois' || a?.state !== 'findable') throw new Error('unavailable');
    let id;
    try {
      id = normalize(item.id);
      if (id !== normalize(a.doi) || (requested && id !== requested)) throw new Error('mismatch');
    } catch { throw new Error('schema'); }
    const title = clean(a.titles?.[0]?.title, 500);
    if (!title) throw new Error('schema');
    const affiliation = matchedAffiliation(a);
    if (!affiliation) throw new Error('unavailable');
    const authors = Array.isArray(a.creators) ? a.creators : [];
    const result = {
      id, doi: id, title, url: 'https://doi.org/' + id,
      source: 'DataCite public DOI metadata only', institution, affiliation,
      metadataUrl: origin + '/dois/' + doiPath(id),
      publisher: clean(typeof a.publisher === 'string' ? a.publisher : a.publisher?.name, 200) || null,
      resourceType: clean(a.types?.resourceTypeGeneral, 60) || null,
      authors: authors.slice(0, requested ? 40 : 5)
        .map(c => clean(c?.name || [c?.givenName, c?.familyName].filter(Boolean).join(' '), 160)).filter(Boolean),
      authorCount: Array.isArray(a.creators) ? authors.length : null,
      published: Number.isInteger(a.publicationYear) ? String(a.publicationYear) : null,
      version: clean(a.version, 48) || null,
      license: clean(a.rightsList?.[0]?.rights || a.rightsList?.[0]?.rightsUri, 250) || null
    };
    if (requested) {
      const abstract = Array.isArray(a.descriptions) && a.descriptions.find(d => d?.descriptionType === 'Abstract');
      result.summary = clean(abstract?.description, 1500) || null;
    }
    return result;
  }

  async function search(requestJSON, query, limit, page) {
    const params = new URLSearchParams({
      // DataCite filters on one affiliation ID, so search on the primary ROR. Records that
      // list any of this campus's IDs, including a second official one, still verify.
      query, 'affiliation-id': primary, affiliation: 'true',
      'page[number]': String(page), 'page[size]': String(limit), 'disable-facets': 'true'
    });
    const response = await requestJSON(origin + '/dois?' + params);
    if (!Array.isArray(response?.data)) throw new Error('schema');
    return {rows: response.data, parse: item => verified(item), total: response.meta?.total};
  }

  async function record(requestJSON, doi) {
    const response = await requestJSON(origin + '/dois/' + doiPath(doi) + '?affiliation=true');
    return verified(response?.data, doi);
  }

  const searchBy = 'whose DataCite metadata lists ' + institution + ' as an author or contributor affiliation, by public keywords';
  return {...provider, origin, searchBy, normalize, search, record, institution, rors: [...scope]};
}

export const serveAffiliation = options => serveRepository(affiliationProvider(options));
