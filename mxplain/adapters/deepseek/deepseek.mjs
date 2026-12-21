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
    const raw = read(path).replace(/^\uFEFF/, '');
    const front = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/.exec(raw);
    const field = /^description: (.+)$/m.exec(front?.[1] ?? '')?.[1] ?? dir;
    const description = manifest.mukade.descriptions?.[dir] ?? (field.startsWith('"') ? JSON.parse(field) : field);
    ctx.skills.register({ name: dir, description, path, source: 'bundled',
      invocation: { userInvocable: true, modelInvocable: !manifest.mukade.commands.includes(dir) },
      resourceBase: { kind: 'directory', path: folder }, content: raw.slice(front?.[0].length ?? 0) });
  }
  const policy = join(root, 'policy.md');
  if (existsSync(policy)) {
    ctx.systemPrompt.section({ name: name + ':policy', order: 400, text: () => read(policy) });
  }
  const resources = join(root, 'skills', manifest.mukade.command);
  const place = value => value.replaceAll('<package_root>', resources);
  for (const server of manifest.mukade.servers) {
    const client = await import('@deepseek-ai/dsh-mcp-client');
    await ctx.plugin(client, { serverName: server.name, transport: 'stdio',
      command: place(server.command), args: server.args.map(place),
      env: Object.fromEntries(Object.entries(server.env ?? {}).map(([key, value]) => [key, place(value)])) });
  }
}
