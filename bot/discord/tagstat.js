// Rift OS Discord: keeps the "RIFT tag" stats channel at the number of members wearing the server tag.
// Run every 10 minutes (Discord allows 2 renames of a channel per 10 minutes).
const fs = require('fs');
const TOKEN = process.env.DISCORD_TOKEN, G = process.env.RIFT_GUILD_ID;
if (!TOKEN || !G) { console.error('rift-tagstat: set DISCORD_TOKEN and RIFT_GUILD_ID'); process.exit(1); }
const H = { Authorization: 'Bot ' + TOKEN, 'Content-Type': 'application/json' };
const API = 'https://discord.com/api/v10';
const STATE = process.env.RIFT_TAGSTAT_STATE || 'rift-tagstat.json';
const api = async (p, o = {}) => { const r = await fetch(API + p, { headers: H, ...o }); return r.status === 204 ? {} : r.json(); };
(async () => {
  const st = fs.existsSync(STATE) ? JSON.parse(fs.readFileSync(STATE)) : {};
  let after = '0', tag = 0;
  for (;;) { const ms = await api(`/guilds/${G}/members?limit=1000&after=${after}`);
    if (!Array.isArray(ms)) throw new Error('members: ' + JSON.stringify(ms).slice(0, 150));
    for (const m of ms) { const pg = m.user.primary_guild; if (pg && pg.identity_guild_id === G && pg.identity_enabled) tag++; }
    if (ms.length < 1000) break; after = ms[ms.length - 1].user.id; }
  const name = `🏷️ RIFT tag: ${tag}`;
  if (!st.channel) {
    const chans = await api(`/guilds/${G}/channels`);
    const ref = chans.find(c => c.type === 2 && /^Members:/i.test(c.name));
    const ch = await api(`/guilds/${G}/channels`, { method: 'POST', body: JSON.stringify({ name, type: 2, parent_id: ref ? ref.parent_id : null, position: ref ? ref.position + 1 : undefined, permission_overwrites: ref ? ref.permission_overwrites : [] }) });
    if (!ch.id) throw new Error('channel: ' + JSON.stringify(ch).slice(0, 150));
    st.channel = ch.id; st.count = tag; fs.writeFileSync(STATE, JSON.stringify(st)); console.log('created', name); return;
  }
  if (st.count === tag) return;
  const r = await api(`/channels/${st.channel}`, { method: 'PATCH', body: JSON.stringify({ name }) });
  if (r.id) { st.count = tag; fs.writeFileSync(STATE, JSON.stringify(st)); console.log('updated', name); }
})().catch(e => { console.error('rift-tagstat:', e.message); process.exitCode = 1; });
