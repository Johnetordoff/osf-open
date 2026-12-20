// Explicitly opt in. Reads only the fixed public metadata below, without credentials.
import {lookupFinder, assessFinder} from "./finder.mjs";
import {strict as assert} from "node:assert";

const cases = [
  ["zenodo:10916799", "10916799", "10.5281/zenodo.10916799", /matplotlib/i],
  ["figshare:35443633.v2", "35443633.v2", "10.6084/m9.figshare.35443633.v2", /white-tailed deer/i],
  ["dataverse:10.7910/DVN/RV80FW", "10.7910/DVN/RV80FW", "10.7910/DVN/RV80FW", /election results/i],
  ["doi:10.5281/zenodo.10916799", "10.5281/zenodo.10916799", "10.5281/zenodo.10916799", /matplotlib/i],
  ["crossref:10.31235/osf.io/kqxy8_v1", "10.31235/osf.io/kqxy8_v1", "10.31235/osf.io/kqxy8_v1", /hallucinated references/i],
];
const [opt, provider] = process.argv.slice(2);
const selected = cases.filter(([key]) => !provider || (provider === "indexed" ? !key.startsWith("zenodo:") : key.startsWith(provider + ":")));
if (opt !== "--live" || !selected.length) {
  console.log("No calls made. Run node live-finder.mjs --live [zenodo|figshare|dataverse|doi|crossref|indexed].");
} else {
  let indexed = false;
  for (const [ref, id, doi, title] of selected) {
    if (indexed && ref.startsWith("doi:")) {
      console.log("SKIP", ref, "DataCite already consulted for the same public DOI");
      continue;
    }
    const routes = [];
    try {
      const result = await lookupFinder(ref, async (url, opts) => {
        if (ref.startsWith("zenodo:") && url.startsWith("https://api.datacite.org/")) indexed = true;
        const response = await fetch(url, opts);
        routes.push(new URL(url).hostname + " HTTP " + response.status);
        return response;
      });
      assert.equal(result.id, id);
      assert.match(result.title, title);
      assert.equal(result.doi.toLowerCase(), doi.toLowerCase());
      assert.equal(assessFinder(result,{doi}).status, "match");
      console.log("PASS", ref, result.source, routes.join(", "));
    } catch (e) {
      console.error("UNVERIFIED", ref, routes.join(", "), e.retryAfter ? "Backoff seconds: " + e.retryAfter : "");
      process.exitCode = 1;
      if (e.retryAfter || e.status === 429) break;
    }
  }
}
