import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const backend = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'backend');
const winPy = path.join(backend, '.venv', 'Scripts', 'python.exe');
const nixPy = path.join(backend, '.venv', 'bin', 'python');
const args = ['app.main:app', '--host', '127.0.0.1', '--port', '8000'];

function run(command, commandArgs) {
  const child = spawn(command, commandArgs, {
    cwd: backend,
    stdio: 'inherit',
    shell: false,
    env: process.env,
  });
  child.on('exit', (code) => process.exit(code ?? 1));
}

if (existsSync(winPy)) {
  run(winPy, ['-m', 'uvicorn', ...args]);
} else if (existsSync(nixPy)) {
  run(nixPy, ['-m', 'uvicorn', ...args]);
} else {
  run('uv', ['run', 'uvicorn', ...args]);
}
