import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('.', import.meta.url));
const read = path => readFileSync(path, 'utf8');
const manifest = JSON.parse(read(join(root, 'package.json')));
export const name = manifest.name;
export const inject = ['skills', 'systemPrompt'];
export async function apply(ctx) {
  for (const dir of readdirSync(join(root, 'skills'))) {
    const folder = join(root, 'skills', dir);
    const path = join(folder, 'SKILL.md');
    if (!existsSync(path)) continue;
    const raw = read(path).replaceAll('\r\n', '\n');
    const end = raw.indexOf('\n---\n', 4);
    const field = /^description: (.+)$/m.exec(raw.slice(0, end))[1];
    const description = field.startsWith('"') ? JSON.parse(field) : field;
    ctx.skills.register({ name: dir, description, path, source: 'bundled',
      invocation: { userInvocable: true, modelInvocable: !manifest.muro.commands.includes(dir) },
      resourceBase: { kind: 'directory', path: folder }, content: raw.slice(end + 5) });
  }
  const policy = join(root, 'policy.md');
  if (existsSync(policy)) {
    ctx.systemPrompt.section({ name: name + ':policy', order: 400, text: () => read(policy) });
  }
  const resources = join(root, 'skills', manifest.muro.command);
  const place = value => value.replaceAll('<package_root>', resources);
  for (const server of manifest.muro.servers) {
    const client = await import('@deepseek-ai/dsh-mcp-client');
    await ctx.plugin(client, { serverName: server.name, transport: 'stdio',
      command: place(server.command), args: server.args.map(place),
      env: Object.fromEntries(Object.entries(server.env ?? {}).map(([key, value]) => [key, place(value)])) });
  }
}
