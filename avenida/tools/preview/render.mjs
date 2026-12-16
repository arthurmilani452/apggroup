// Tira os screenshots da prévia do mapa (1280 x 720), uma imagem por câmera.
//
//   node avenida/tools/preview/render.mjs <cena.json> <pasta> [câmera ...]
//
// Sobe um servidor http local (o Chromium não carrega módulos ES de file://), abre a index.html
// no Chromium do Playwright (WebGL por software, SwiftShader) e grava <pasta>/<câmera>.png.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const HERE = path.dirname(fileURLToPath(import.meta.url));
const [sceneArg, outArg, ...only] = process.argv.slice(2);
if (!sceneArg || !outArg) {
	console.error('uso: node render.mjs <cena.json> <pasta> [câmera ...]');
	process.exit(1);
}
const scenePath = path.resolve(sceneArg);
const outDir = path.resolve(outArg);
fs.mkdirSync(outDir, { recursive: true });

const THREE_DIR = path.join(HERE, 'node_modules', 'three');
if (!fs.existsSync(THREE_DIR)) {
	console.error('falta o three: rode "npm install" em avenida/tools/preview');
	process.exit(1);
}
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };

const server = http.createServer((req, res) => {
	const url = decodeURIComponent(new URL(req.url, 'http://x').pathname);
	let file;
	if (url === '/' || url === '/index.html') file = path.join(HERE, 'index.html');
	else if (url === '/main.js') file = path.join(HERE, 'main.js');
	else if (url === '/scene.json') file = scenePath;
	else if (url.startsWith('/three/')) file = path.join(THREE_DIR, path.normalize(url.slice('/three/'.length)));
	if (!file || !file.startsWith(url.startsWith('/three/') ? THREE_DIR : '/') || !fs.existsSync(file)) {
		res.writeHead(404);
		res.end();
		return;
	}
	res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream' });
	fs.createReadStream(file).pipe(res);
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const port = server.address().port;

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
	const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
	page.on('pageerror', (e) => console.error('erro na página:', e.message));
	page.on('console', (m) => { if (m.type() === 'error') console.error('console:', m.text()); });
	await page.goto(`http://127.0.0.1:${port}/`);
	await page.waitForFunction(() => window.ready !== undefined, null, { timeout: 60000 });
	await page.evaluate(() => window.ready);
	const names = only.length ? only : await page.evaluate(() => window.viewNames());
	for (const name of names) {
		const t0 = Date.now();
		await page.evaluate((n) => window.view(n), name);
		const file = path.join(outDir, `${name}.png`);
		await page.locator('#wrap').screenshot({ path: file });
		console.log(`${path.relative(process.cwd(), file)} (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
	}
} finally {
	await browser.close();
	server.close();
}
