// Citation fields from MODS 3 XML, without dependencies. Elements are matched by namespace,
// never by prefix. Titles and names count only as direct children of <mods>, so those of a
// subject, series or host item are never mistaken for the work itself.
const MODS = "http://www.loc.gov/mods/v3";
const NAME = "[\\p{L}_][\\p{L}\\p{N}\\p{M}._-]*";
const TAG = new RegExp(`^<(/?)((?:${NAME}:)?${NAME})((?:\\s+(?:${NAME}:)?${NAME}\\s*=\\s*(?:"[^"<]*"|'[^'<]*'))*)\\s*(/?)>$`, "u");
const ATTRIBUTE = new RegExp(`((?:${NAME}:)?${NAME})\\s*=\\s*(?:"([^"]*)"|'([^']*)')`, "gu");
const ENTITIES = {amp: "&", lt: "<", gt: ">", quot: '"', apos: "'"};
const fail = () => { throw new Error("schema"); };

function decode(text) {
  return text.replace(/&([^;&]{0,12});|&/g, (_, ref) => {
    if (Object.hasOwn(ENTITIES, ref ?? "")) return ENTITIES[ref];
    const number = ref?.match(/^#(?:(\d{1,7})|x([0-9a-fA-F]{1,6}))$/) ?? fail();
    const code = number[1] ? Number(number[1]) : parseInt(number[2], 16);
    if (!(code === 9 || code === 10 || code === 13 || code >= 32) || code > 0x10ffff || (code >= 0xd800 && code <= 0xdfff)) fail();
    return String.fromCodePoint(code);
  });
}

// Small well-formedness parser. DTDs are refused, so there is no entity expansion.
export function parseXML(xml) {
  if (typeof xml !== "string" || xml.length > 4 * 1024 * 1024) fail();
  const document = {children: [], scope: {xml: "http://www.w3.org/XML/1998/namespace"}};
  const stack = [document];
  let at = xml.startsWith("\ufeff") ? 1 : 0, count = 0;
  const until = (end, from) => { const i = xml.indexOf(end, from); return i < 0 ? fail() : i; };
  while (at < xml.length) {
    const parent = stack.at(-1);
    if (xml[at] !== "<") {
      const next = xml.indexOf("<", at), text = xml.slice(at, next < 0 ? xml.length : next);
      if (stack.length > 1) parent.children.push(decode(text));
      else if (text.trim()) fail();
      at += text.length;
    } else if (xml.startsWith("<!--", at)) {
      at = until("-->", at + 4) + 3;
    } else if (xml.startsWith("<![CDATA[", at)) {
      if (stack.length === 1) fail();
      const end = until("]]>", at);
      parent.children.push(xml.slice(at + 9, end));
      at = end + 3;
    } else if (xml.startsWith("<?", at)) {
      at = until("?>", at) + 2;
    } else {
      // A quoted attribute value may contain ">".
      let end = at + 1;
      for (let quote = ""; end < xml.length && (quote || xml[end] !== ">"); end++) {
        if (quote ? xml[end] === quote : /["']/.test(xml[end])) quote = quote ? "" : xml[end];
      }
      const [, closing, name, raw, empty] = xml.slice(at, end + 1).match(TAG) ?? fail();
      at = end + 1;
      if (closing) {
        if (raw || empty || parent.name !== name) fail();
        stack.pop();
        continue;
      }
      if (++count > 50000 || stack.length > 64 || (stack.length === 1 && document.children.length)) fail();
      const attributes = {}, scope = {...parent.scope};
      for (const [, key, double, single] of raw.matchAll(ATTRIBUTE)) {
        if (Object.hasOwn(attributes, key)) fail();
        attributes[key] = decode(double ?? single);
        if (key === "xmlns") scope[""] = attributes[key];
        else if (key.startsWith("xmlns:")) scope[key.slice(6)] = attributes[key];
      }
      const [prefix, local] = name.includes(":") ? name.split(":") : ["", name];
      if (prefix && !Object.hasOwn(scope, prefix)) fail();
      const node = {name, local, namespace: scope[prefix] ?? "", attributes, scope, children: []};
      parent.children.push(node);
      if (!empty) stack.push(node);
    }
  }
  if (stack.length > 1 || !document.children.length) fail();
  return document.children[0];
}

const is = (node, local) => node.namespace === MODS && node.local === local;
const all = (node, local) => node.children.filter(child => typeof child === "object" && is(child, local));
const text = node => node.children.map(c => typeof c === "string" ? c : text(c)).join("").replace(/\s+/g, " ").trim();
const texts = (node, local) => all(node, local).map(text).filter(Boolean);

function title(info) {
  const main = texts(info, "title")[0];
  if (!main) return "";
  const article = texts(info, "nonSort")[0] ?? "";
  let full = article + (article && !/['\u2019-]$/.test(article) ? " " : "") + main;
  for (const sub of texts(info, "subTitle")) full += (/[:;,.?!]$/.test(full) ? " " : ": ") + sub;
  for (const part of [...texts(info, "partNumber"), ...texts(info, "partName")]) full += (/[.,]$/.test(full) ? " " : ". ") + part;
  return full;
}

function person(name) {
  const parts = type => all(name, "namePart").filter(p => (p.attributes.type ?? "") === type).map(text).filter(Boolean);
  const [whole, family, given, terms] = ["", "family", "given", "termsOfAddress"].map(parts);
  const base = whole.length ? whole.join(" ") : [family.join(" "), given.join(" ")].filter(Boolean).join(", ");
  return base ? [base, ...terms].join(", ") : texts(name, "displayForm")[0] ?? "";
}

// Tulane's guidelines record the digitizer as a <name> with the role Facsimilist, and theses name
// their advisors, so only a stated author or creator role makes someone an author.
const AUTHOR = /^(?:aut|author|cre|creator)$/i;
function citation(mods) {
  const infos = all(mods, "titleInfo").filter(t => !t.attributes.type);
  const main = title(infos.find(t => t.attributes.usage === "primary") ?? infos[0] ?? fail());
  if (!main) fail();
  const authors = [], otherNames = [];
  for (const node of all(mods, "name")) {
    const name = person(node);
    if (!name) continue;
    const roles = all(node, "role").flatMap(r => texts(r, "roleTerm")).map(r => r.replace(/\.$/, ""));
    if (roles.some(r => AUTHOR.test(r))) authors.push(name);
    else otherNames.push({name, roles});
  }
  return {title: main, authors, otherNames, version: mods.attributes.version ?? null,
    identifiers: all(mods, "identifier").filter(i => i.attributes.invalid !== "yes" && text(i))
      .map(i => ({type: i.attributes.type ?? null, value: text(i)})),
    // Tulane's guidelines put the record address in location/url, not in identifier.
    urls: all(mods, "location").flatMap(l => texts(l, "url")).filter(u => /^https?:\/\/[^\s<>"]+$/.test(u))};
}

// Accepts one record, a modsCollection, or either inside a delivery wrapper such as OAI-PMH.
export function parseMODS(xml) {
  const found = [];
  (function walk(node) {
    if (typeof node === "string") return;
    if (is(node, "mods")) found.push(node);
    else node.children.forEach(walk);
  })(parseXML(xml));
  return found.map(citation);
}
