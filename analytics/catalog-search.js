// Inline at the end of the public catalog so search works independently of
// the optional accordion/video script. No requests or persisted search terms.
(() => {
  const field = document.getElementById("find");
  const count = document.getElementById("count");
  if (!field || !count) return;
  const entries = [...document.querySelectorAll("details.catalog-entry")];
  const original = count.textContent;
  function filter() {
    const term = field.value.trim().toLowerCase();
    let matches = 0;
    for (const entry of entries) {
      const visible = entry.textContent.toLowerCase().includes(term);
      entry.hidden = !visible;
      if (visible) matches++;
      else entry.open = false;
    }
    count.textContent = term
      ? matches + " matching catalog " + (matches === 1 ? "entry" : "entries")
      : original;
  }
  field.addEventListener("input", filter);
  filter();
})();
