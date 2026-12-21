// The existing analytics D1 database stores a single, non-personal provider hold.
// Local state also prevents retries if the D1 operation is temporarily unavailable.
// Do not clear a longer shared deadline if an earlier in-flight request finishes.
let localProviderHold = null;
export function providerGate(db) {
  return {
    async current() {
      const now = Date.now();
      let row = null;
      try {
        if (db) row = await db.prepare("SELECT until_ms, status, source FROM osf_provider_hold WHERE provider = 'osf' AND until_ms > ?").bind(now).first();
      } catch {}
      if (row && Number.isSafeInteger(row.until_ms) && [429,503].includes(row.status) &&
          ["provider","fallback"].includes(row.source) &&
          (!localProviderHold || row.until_ms > localProviderHold.until))
        localProviderHold = {until:row.until_ms,status:row.status,source:row.source};
      return localProviderHold && localProviderHold.until > now ? localProviderHold : null;
    },
    async hold(value) {
      if (!localProviderHold || value.until > localProviderHold.until) localProviderHold = value;
      try {
        if (db) await db.prepare("INSERT INTO osf_provider_hold(provider,until_ms,status,source) VALUES('osf',?,?,?) ON CONFLICT(provider) DO UPDATE SET until_ms=excluded.until_ms,status=excluded.status,source=excluded.source WHERE excluded.until_ms>osf_provider_hold.until_ms").bind(value.until,value.status,value.source).run();
      } catch {}
    }
  };
}

