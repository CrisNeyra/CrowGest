/**
 * Falla CI si hay vulns high/critical en dependencias de produccion.
 * Allowlist: paquetes sin parche publicado (deuda documentada).
 */
import { execSync } from 'node:child_process';

const ALLOWED_UNPATCHED = new Set(['xlsx', 'firebase']);

let report;
try {
  execSync('npm audit --omit=dev --json', {
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
    shell: true,
  });
  console.log('npm audit: sin vulnerabilidades en dependencias de produccion');
  process.exit(0);
} catch (error) {
  const stdout = error.stdout?.toString?.() || '';
  try {
    report = JSON.parse(stdout);
  } catch {
    console.error(stdout || error.message);
    process.exit(1);
  }
}

const vulns = report.vulnerabilities || {};
const blocking = [];
for (const [name, info] of Object.entries(vulns)) {
  const severity = String(info.severity || '').toLowerCase();
  if (severity !== 'high' && severity !== 'critical') continue;
  if (!info.isDirect) continue;
  if (ALLOWED_UNPATCHED.has(name)) {
    console.warn(`Permitido sin parche (${severity}): ${name}`);
    continue;
  }
  blocking.push(`${name} (${severity})`);
}

if (blocking.length) {
  console.error('npm audit bloqueante:\n' + blocking.map((item) => ` - ${item}`).join('\n'));
  process.exit(1);
}

console.log('npm audit produccion: OK (directas high/critical; allowlist xlsx/firebase)');
