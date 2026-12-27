// Audit the actual static output delivered by Pages. No network or analytics credentials.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const root = process.argv.find(a => a.startsWith('--root='))?.slice(7) || 'docs';
const read = file => readFileSync(join(root, file), 'utf8');
const origin = 'https://audicap.work';
const urls = [...read('sitemap.xml').matchAll(/<loc>(.*?)<\/loc>/g)].map(m => new URL(m[1]).pathname);
const edges = new Map();
const languages = new Map();
const issues = {};
let storeLinks = 0, tracked = 0;
function report(key, path) {
  (issues[key] ??= []).push(path);
}
for (const path of urls) {
  const html = read(path.endsWith('/') ? path + 'index.html' : path);
  const locale = path.match(/^\/(es|pt|de|fr|ja|zh-hant)\//)?.[1] ?? 'en';
  if (html.match(/<html[^>]* lang="([^"]+)"/i)?.[1].toLowerCase() !== locale) report('wrongLanguage', path);
  const alternates = [...html.matchAll(/<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"/gi)];
  languages.set(path, Object.fromEntries(alternates.map(([,lang,url])=>[lang.toLowerCase(),new URL(url).pathname])));
  if (/<meta[^>]+name="robots"[^>]+noindex/i.test(html)) report('noindex', path);
  if (!/<title>\s*[^<\s]/.test(html) || !/<meta name="description" content="[^"]+"/.test(html)) report('missingMetadata', path);
  if ((html.match(/<h1\b/g) || []).length !== 1) report('headingCount', path);
  for (const [,data] of html.matchAll(/<script[^>]*type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/gi)) {
    try { JSON.parse(data); } catch { report('invalidJsonLd', path); }
  }
  const links = new Set();
  const markup = html.replace(/<script\b[^>]*>[\s\S]*?<\/script>|<!--[\s\S]*?-->/gi, '');
  for (const [,href] of markup.matchAll(/<a\b[^>]*?\bhref="([^"]+)"/gi)) {
    const url = new URL(href.replaceAll('&amp;', '&'), origin + path);
    if (url.origin === origin && url.pathname !== path && urls.includes(url.pathname)) links.add(url.pathname);
    if (url.hostname !== 'chromewebstore.google.com') continue;
    storeLinks++;
    if (['utm_source','utm_medium','utm_campaign'].every(key => url.searchParams.get(key))) tracked++;
    else report('untrackedStoreLink', path);
  }
  edges.set(path, links);
}
const reachable = new Set(['/']);
for (const path of reachable) for (const next of edges.get(path) ?? []) reachable.add(next);
for (const [path, translations] of languages) {
  if (!reachable.has(path)) report('unreachableFromHome', path);
  if (![...edges.values()].some(links => links.has(path))) report('noIncomingLinks', path);
  if (!Object.keys(translations).length) continue;
  const self = Object.entries(translations).find(([lang,url])=>lang !== 'x-default' && url === path);
  if (!self) report('missingSelfAlternate',path);
  else if (Object.values(translations).some(target => languages.get(target)?.[self[0]] !== path)) report('missingReturnAlternate',path);
}
const summary = { pages: urls.length, reachable: reachable.size, storeLinks, tracked, issues };
console.log(JSON.stringify(summary,null,2));
if (process.argv.includes('--strict') && Object.keys(issues).length) process.exitCode = 1;
