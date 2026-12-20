import {serveDataCite} from './datacite.mjs';

await serveDataCite({
  key: 'mendeley_data',
  name: 'Mendeley Data',
  idHelp: 'A Mendeley Data DOI or doi.org link, including its version suffix when present. Only public DataCite metadata is available.',
  client: 'bl.mendeley',
  prefix: '10.17632',
  pattern: /^10\.17632\/[a-z0-9]{5,36}(?:\.[1-9]\d{0,6})?$/i,
  canonical: doi => doi.toLowerCase()
});
