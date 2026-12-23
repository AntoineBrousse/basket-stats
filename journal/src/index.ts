/**
 * Worker Cloudflare de journalisation pour Extra Pass (extrapass.app).
 *
 * Principes :
 * - Laisse passer chaque requête vers GitHub Pages sans rien modifier.
 * - Enregistre en arrière-plan (ctx.waitUntil) après la réponse : si la base
 *   ou l'enregistrement échoue, le site continue de fonctionner normalement.
 * - Aucune adresse IP, aucun cookie, aucun identifiant de visiteur, aucune
 *   query string enregistrée.
 *
 * Seule exception au laissez-passer : POST /evenement, les pages vues et les
 * parties jouées que le site envoie lui-même (evenements.ts).
 */

import { CHEMIN_EVENEMENT, lireEvenement } from './evenements';

export interface D1PreparedStatement {
  bind(...values: unknown[]): D1PreparedStatement;
  run(): Promise<unknown>;
}

export interface D1Database {
  prepare(query: string): D1PreparedStatement;
}

export interface Env {
  DB?: D1Database;
}

export interface ExecutionContext {
  waitUntil(promise: Promise<unknown>): void;
}

type Categorie = 'ia' | 'moteur' | 'social' | 'autre_robot' | 'navigateur' | 'inconnu';

interface Classification {
  categorie: Categorie;
  robot: string | null;
}

const SIGNATURES_IA: readonly [string, RegExp][] = [
  ['OAI-SearchBot', /oai-searchbot/i],
  ['ChatGPT-User', /chatgpt-user/i],
  ['GPTBot', /gptbot/i],
  ['ClaudeBot', /claudebot/i],
  ['Claude-User', /claude-user/i],
  ['Claude-SearchBot', /claude-searchbot/i],
  ['Claude-Web', /claude-web/i],
  ['anthropic-ai', /anthropic-ai/i],
  ['Perplexity-User', /perplexity-user/i],
  ['PerplexityBot', /perplexitybot/i],
  ['Google-Extended', /google-extended/i],
  ['DuckAssistBot', /duckassistbot/i],
  ['MistralAI-User', /mistralai-user/i],
  ['Meta-ExternalAgent', /meta-externalagent/i],
  ['Meta-ExternalFetcher', /meta-externalfetcher/i],
  ['Meta-WebIndexer', /meta-webindexer/i],
  ['Applebot-Extended', /applebot-extended/i],
  ['Bytespider', /bytespider/i],
  ['CCBot', /ccbot/i],
  ['Amazonbot', /amazonbot/i],
  ['Diffbot', /diffbot/i],
  ['YouBot', /youbot/i],
];

const SIGNATURES_MOTEURS: readonly [string, RegExp][] = [
  ['Googlebot', /googlebot/i],
  ['Bingbot', /bingbot/i],
  ['Applebot', /applebot/i],
  ['DuckDuckBot', /duckduckbot/i],
  ['YandexBot', /yandexbot/i],
  ['Slurp', /slurp/i],
  ['Baiduspider', /baiduspider/i],
  ['Brave', /bravebot|brave search/i],
];

const SIGNATURES_SOCIAUX: readonly [string, RegExp][] = [
  ['Twitterbot', /twitterbot/i],
  ['facebookexternalhit', /facebookexternalhit/i],
  ['LinkedInBot', /linkedinbot/i],
  ['Discordbot', /discordbot/i],
  ['Slackbot', /slackbot/i],
  ['Bluesky', /bluesky/i],
  ['WhatsApp', /whatsapp/i],
  ['TelegramBot', /telegrambot/i],
];

const SIGNATURES_AUTRES_ROBOTS: readonly [string, RegExp][] = [
  ['curl', /\bcurl\//i],
  ['wget', /\bwget\//i],
  ['python-requests', /python-requests/i],
  ['httpx', /\bhttpx\//i],
  ['Go-http-client', /go-http-client/i],
  ['node-fetch', /node-fetch|\bundici\b/i],
];

const EXTENSIONS_STATIQUES = /\.(?:css|js|mjs|map|woff2?|ttf|otf|eot|png|jpe?g|webp|avif|gif|svg|ico)$/i;
const FICHIERS_SEO = /^\/(?:robots\.txt|sitemap(?:-index|-\d+)?\.xml|llms(?:-full)?\.txt)$/i;

export function classerUserAgent(ua: string | null): Classification {
  if (!ua || !ua.trim()) {
    return { categorie: 'inconnu', robot: null };
  }
  for (const [nom, motif] of SIGNATURES_IA) {
    if (motif.test(ua)) return { categorie: 'ia', robot: nom };
  }
  for (const [nom, motif] of SIGNATURES_MOTEURS) {
    if (motif.test(ua)) return { categorie: 'moteur', robot: nom };
  }
  for (const [nom, motif] of SIGNATURES_SOCIAUX) {
    if (motif.test(ua)) return { categorie: 'social', robot: nom };
  }
  for (const [nom, motif] of SIGNATURES_AUTRES_ROBOTS) {
    if (motif.test(ua)) return { categorie: 'autre_robot', robot: nom };
  }
  // « AhrefsBot », « HeadlessChrome », « GoogleOther » : le mot est souvent collé au nom.
  // Les téléphones Cubot ne sont pas des robots.
  if (/(?<!cu)bot\b|crawler|spider|scraper|headless|googleother|google-inspectiontool/i.test(ua)) {
    return { categorie: 'autre_robot', robot: null };
  }
  if (/mozilla\//i.test(ua)) {
    return { categorie: 'navigateur', robot: null };
  }
  return { categorie: 'inconnu', robot: null };
}

export function doitJournaliser(chemin: string, accept: string | null): boolean {
  if (accept && /text\/markdown/i.test(accept)) return true;
  if (FICHIERS_SEO.test(chemin)) return true;
  if (EXTENSIONS_STATIQUES.test(chemin)) return false;
  return true;
}

export function detecterLangue(chemin: string): 'fr' | 'en' | 'autre' {
  if (FICHIERS_SEO.test(chemin)) return 'autre';
  if (chemin === '/fr' || chemin.startsWith('/fr/')) return 'fr';
  return 'en';
}

export function extraireHoteReferent(referer: string | null, hoteCourant: string): string | null {
  if (!referer) return null;
  try {
    const hote = new URL(referer).hostname.toLowerCase();
    const courant = hoteCourant.toLowerCase().replace(/^www\./, '');
    if (!hote || hote.replace(/^www\./, '') === courant) return null;
    return hote.slice(0, 120);
  } catch {
    return null;
  }
}

function tronquer(valeur: string | null, max: number): string | null {
  if (!valeur) return null;
  const propre = valeur.trim();
  return propre ? propre.slice(0, max) : null;
}

interface CfInfo {
  country?: unknown;
  asn?: unknown;
  asOrganization?: unknown;
}

function extraireReseau(request: Request): { pays: string | null; asn: number | null; operateur: string | null } {
  const cf = (request as Request & { cf?: CfInfo }).cf;
  const pays = typeof cf?.country === 'string' && /^[A-Z]{2}$/.test(cf.country) ? cf.country : null;
  const asn = typeof cf?.asn === 'number' && Number.isInteger(cf.asn) && cf.asn > 0 ? cf.asn : null;
  const operateur = typeof cf?.asOrganization === 'string' ? tronquer(cf.asOrganization, 120) : null;
  return { pays, asn, operateur };
}

async function enregistrer(env: Env, request: Request, statut: number): Promise<void> {
  if (!env.DB) return;

  const url = new URL(request.url);
  const accept = request.headers.get('accept');
  if (!doitJournaliser(url.pathname, accept)) return;

  const userAgent = request.headers.get('user-agent');
  const { categorie, robot } = classerUserAgent(userAgent);
  const acceptMarkdown = accept && /text\/markdown/i.test(accept) ? 1 : 0;
  const { pays, asn, operateur } = extraireReseau(request);

  await env.DB.prepare(
    `INSERT INTO visites (
      horodatage, chemin, langue, statut, methode,
      accept_markdown, accept, referent_hote, user_agent,
      categorie, robot, pays, asn, operateur
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
  )
    .bind(
      new Date().toISOString(),
      url.pathname.slice(0, 256),
      detecterLangue(url.pathname),
      statut,
      request.method.slice(0, 16),
      acceptMarkdown,
      tronquer(accept, 120),
      extraireHoteReferent(request.headers.get('referer'), url.hostname),
      tronquer(userAgent, 256),
      categorie,
      robot,
      pays,
      asn,
      operateur
    )
    .run();
}

async function recevoirEvenement(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
  const vide = new Response(null, { status: 204, headers: { 'cache-control': 'no-store' } });
  try {
    const { host } = new URL(request.url);
    const origine = request.headers.get('origin')?.replace(/^https?:\/\//, ''); // le site lui-même, pas un autre
    // Un robot qui exécute le JavaScript s'annonce quand même dans son user-agent.
    const { categorie } = classerUserAgent(request.headers.get('user-agent'));
    if (!env.DB || origine !== host || categorie !== 'navigateur') return vide;
    if (Number(request.headers.get('content-length') ?? 0) > 1000) return vide;
    const e = lireEvenement(await request.text(), host);
    if (!e) return vide;
    const { pays, asn, operateur } = extraireReseau(request);
    const ecriture = env.DB.prepare(
      `INSERT INTO evenements (
        horodatage, type, langue, chemin, referent_hote, jeu, mode, groupe,
        niveau, resultat, essais, pays, asn, operateur
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
    )
      .bind(
        new Date().toISOString(), e.type, e.langue, e.chemin, e.referent_hote, e.jeu, e.mode, e.groupe,
        e.niveau, e.resultat, e.essais, pays, asn, operateur
      )
      .run();
    ctx.waitUntil(ecriture.catch(() => {}));
  } catch {
    // Un message perdu ne doit gêner personne.
  }
  return vide;
}

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    if (request.method === 'POST' && new URL(request.url).pathname === CHEMIN_EVENEMENT) {
      return recevoirEvenement(request, env, ctx);
    }
    const reponse = await fetch(request);
    try {
      ctx.waitUntil(enregistrer(env, request, reponse.status).catch(() => {}));
    } catch {
      // Ne jamais perturber la réponse si la journalisation échoue.
    }
    return reponse;
  },
};
