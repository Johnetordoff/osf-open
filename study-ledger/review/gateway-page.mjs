// Build-time bridge for Pages and offline regression checks. Never shipped in the Worker.
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
export async function publicationAssets(logo) {
  const builder = fileURLToPath(new URL('./build_gateway.py', import.meta.url));
  return JSON.parse(execFileSync(process.env.PYTHON || 'python3', [builder, '--assets'],
    {input:logo, encoding:'utf8', maxBuffer:16*1024*1024}));
}
