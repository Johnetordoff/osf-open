// External verification on rollout. Run away from the scheduled windows.
// Leave capacity for interactive users. Stop on throttling and respect Retry-After.
import {clients} from "./collector.mjs";
import {checkIntegration,frameworkGroup} from "./framework.mjs";
import {setTimeout as pause} from "node:timers/promises";
let lastWindow = Date.now(), lookups = 0;
const names = [4,9,14,20].flatMap(m => frameworkGroup(clients,m));
for (const name of names) {
  if (clients.includes(name) && lookups === 7) {
    await pause(Math.max(0, 65000 - (Date.now()-lastWindow)));
    lastWindow = Date.now(); lookups = 0;
  }
  const row = await checkIntegration(name,request=>fetch(request),{});
  console.log(JSON.stringify(row));
  if (clients.includes(name)) lookups++;
  if (row.reason !== "pass") process.exitCode = 1;
  if (row.status === 429 || row.throttled || row.unavailable || row.reason === "unverified" ||
      (row.phase === "record" && (row.status >= 500 || row.reason === "network"))) break;
}
