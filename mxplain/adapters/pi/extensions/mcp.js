import { fileURLToPath } from "node:url";

const serverRoot = fileURLToPath(new URL("../skills/mxplain", import.meta.url));
const place = (value) => value.replaceAll("<package_root>", () => serverRoot);
const servers = [
  {
    "name": "mxplain-coordinator",
    "command": "python",
    "args": [
      "<package_root>/muro.py",
      "coordinator-server"
    ],
    "env": {}
  }
].map((server) => ({...server, args: server.args.map(place),
  env: Object.fromEntries(Object.entries(server.env).map(([key, value]) => [key, place(value)]))}));

export default function packageServers(pi) {
  for (const {name, command, args, env} of servers) {
    pi.registerMcpServer(name, {command, args, env});
  }
}
