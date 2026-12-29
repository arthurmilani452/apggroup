// Tira os screenshots da prévia do mapa (1280 x 720), uma imagem por câmera.
//
//   node avenida/tools/preview/render.mjs <cena.json> <pasta> [--check-models] [--portas <Id>=<estado>,...] [--clock=<hora>]
//        [--pedestres[=<zona>]] [--bichos[=<zona>]] [--clima] [--leve] [--grafico=<normal|leve|maisleve>] [--semaforo=<s>] [--fechada=<Id>,...] [--alarme=<Id>[,<Id>]]
//        [--giro=<graus>] [--sirene=<1|2>] [--policia=<zona>[:c][,...]] [--caixa=<Id>[,<Id>]] [--anel=<Id>:<lugar>[,...]] [--progresso=<0 a 1>] [--debug] [--tamanho=<LxA>] [câmera ...]
//
// --debug: o nome da câmera (ou o "cam:...") escrito no canto de baixo de cada foto, para achar a câmera depois. Sem a opção
// (Task 36a), as fotos saem sem nenhum texto: são as que vão para o dono.
//
// --clock=<hora>: a hora do dia (0 a 24, a do Lighting.ClockTime) de todas as fotos, como o ciclo de dia e noite do jogo
// (Task 22): o sol, o céu e, entre 18,5 e 6,5, a noite (as luzes dos postes e as janelas acesas). A zona com FixedClock (a
// Cidade Neon) mantém a hora dela no céu. Sem a opção, cada zona usa a hora dela, como antes.
//
// --portas: a porta da frente de cada loja na foto (Task 19): aberta (para dentro), fora (aberta para fora) ou fechada
// (o padrão), por exemplo --portas Pastelaria=fechada,Joalheria=aberta,Posto=fora.
// --fechada=<Id>,...: a loja FECHADA, posada (parte D, Task 1): a placa FECHADA da porta e a luz vermelha acesas como o servidor
// (ShopStock) acende quando a loja fica sem estoque na rodada (o export.py guarda a placa acesa em closed). Sem a opção, as
// placas ficam apagadas, como no lugar.
// --check-models: em vez das fotos, imprime a caixa de cada FBX usado nas âncoras contra a do art/blender/out/models.json
// e sai com 1 se algum eixo diferir mais de 5% (a unidade e os eixos do FBX).
// --pedestres[=<zona>]: os pedestres das calçadas (Task 34) de quem está na zona (1 sem número): um marcador (a cápsula na cor
// da roupa) em cada ponto onde um pedestre começa (o WalkPlan.Spawn, pelo export.py) e as pistas como uma faixa no chão.
// --semaforo=<s>: o instante (s) do ciclo dos semáforos das faixas (Task 32) na foto; sem a opção, 0 s (a fase 0 no verde,
// aos 4 s no amarelo, aos 6 s no vermelho; a fase 1 meio ciclo depois).
// --bichos[=<zona>]: os bichinhos (Task 35): os pombos dos bandos da praça (o 1º subindo, espantado por um jogador, a cápsula
// azul), os caranguejos da areia da Praia e o cachorro ou o gato dos pedestres de quem está na zona (1 sem número), com os
// pedestres (as pistas só com --pedestres): os FBX do Blender onde o CritterRules do export.py diz.
// --alarme=<Id>[,<Id>]: o alarme com cara de filme (parte D, Task 9) POSADO nessas lojas, como o Siren do FX.luau na tela do jogo:
// as luzes da loja na cor do Config.FX.Siren.Tint, a luz da peça Alarm acesa e o farol em cima dela (a cúpula, o espelho e os dois
// fachos), parado no ângulo --giro=<graus> (35 sem a opção). Sem a opção, nada muda.
// --sirene=<1|2>: o giroflex da viatura da polícia (parte C, Task 3) POSADO, como o Siren do WorldLife.luau na tela do jogo: o giroflex
// de Color 1 (vermelho) ou 2 (azul) aceso (um halo e uma luz da cor dele, como a PointLight do Config.Police.Post) e o outro apagado
// (escuro). No jogo eles trocam a cada 0,5 s; na foto fica parado. Sem a opção, nada muda.
// --policia=<zona>[:c][,<zona>...]: os policiais (parte C, Task 4) POSADOS no posto da zona (Workspace.Police.Post_<zona>), com um boneco de
// blocos, quantos o Config.Police.PerZone põe ali, na patrulha; com ":c", o primeiro corre atrás de um carregador 14 studs à frente, com
// o contorno vermelho de quem persegue e o dourado de quem carrega. A prévia não tem NPC andando: tudo parado numa pose. Sem a opção,
// nada muda.
// --caixa=<Id>[,<Id>]: o segurar E com cara de filme (parte D, Task 8) POSADO no caixa dessas lojas, como o RobberyFX na tela do
// jogo: o modelo Caixa no lugar do Register com a gaveta aberta, um boneco com os braços na pose do RobberyRules.ArmPose, as notas
// no meio do voo da gaveta para a mão e o anel em volta, aceso até --progresso=<0 a 1> (0,6 sem a opção; 0 = ninguém segurando:
// só o modelo, com a gaveta fechada). --anel=<Id>:<lugar>,...:
// só o anel em volta do item daquele lugar (LootSpots), na cor da raridade. Sem as opções, nada muda.
// --quadros=<arquivo.json>: em vez das câmeras, os quadros de uma cena ([{ name, pos, look, fov, roll, parts, swaps, ... }], o que o
// main.js conta em "quadros de cena"), todos em cima do mesmo mapa: uma foto <name>.png de cada (quem monta o arquivo é o abertura.py).
// --leve: os "gráficos baixos" dos Ajustes (atributo LowGfx), para conferir a noite no celular fraco: sem o brilho e sem a luz dos postes
// --grafico=normal|leve|maisleve: a foto só com os modelos que a tela desenha dali com cada gráfico (StarterPlayerScripts/ModelCull): o normal (sem o
// miúdo de longe), os gráficos leves e o segundo degrau do automático; os dois últimos já vêm com o --leve. Sem a opção, o mapa inteiro aparece.
// --clima: o clima da zona de cada câmera (Task 30): as partículas (folhas, poeira, neve, cinzas) como pontos em volta da câmera, com
// os números do Config.Weather (pelo export.py); zona sem clima (Praia, praça...) fica como está. Sem a opção, nada muda.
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
const args = process.argv.slice(2);
const checkModels = args.includes('--check-models');
const doorsAt = args.indexOf('--portas');
const doors = doorsAt >= 0 ? args[doorsAt + 1] || '' : '';
const skip = new Set(doorsAt >= 0 ? [doorsAt, doorsAt + 1] : []);
const pedArg = args.find((a) => a === '--pedestres' || a.startsWith('--pedestres='));
const pedZone = pedArg ? (pedArg.split('=')[1] || '1') : null;
const weatherArg = args.includes('--clima');
const lowArg = args.includes('--leve');
const graphicsArg = args.find((a) => a.startsWith('--grafico='));
const graphics = graphicsArg ? graphicsArg.slice('--grafico='.length) : null;
const debugArg = args.includes('--debug');
// --tamanho=390x844: a foto em outro formato (o celular em pé)
const sizeArg = args.find((a) => /^--tamanho=\d+x\d+$/.test(a));
const [photoW, photoH] = sizeArg ? sizeArg.slice('--tamanho='.length).split('x').map(Number) : [1280, 720];
const critterArg = args.find((a) => a === '--bichos' || a.startsWith('--bichos='));
const critterZone = critterArg ? (critterArg.split('=')[1] || '1') : null;
const framesArg = args.find((a) => a.startsWith('--quadros='));
const clockArg = args.find((a) => a.startsWith('--clock='));
const clock = clockArg ? Number(clockArg.slice('--clock='.length)) : null;
const trafficArg = args.find((a) => a.startsWith('--semaforo='));
const closedArg = args.find((a) => a.startsWith('--fechada='));
const closedShops = closedArg ? closedArg.slice('--fechada='.length) : null;
const traffic = trafficArg ? Number(trafficArg.slice('--semaforo='.length)) : null;
const alarmArg = args.find((a) => a.startsWith('--alarme='));
const turnArg = args.find((a) => a.startsWith('--giro='));
const turn = turnArg ? Number(turnArg.slice('--giro='.length)) : null;
const sirenArg = args.find((a) => a.startsWith('--sirene='));
const policeArg = args.find((a) => a.startsWith('--policia='));
const robArg = args.find((a) => a.startsWith('--caixa='));
const ringArg = args.find((a) => a.startsWith('--anel='));
const progressArg = args.find((a) => a.startsWith('--progresso='));
// --filme=<filme.json>[:<i>/<n>]: os quadros de uma cena (roubo.py), gravados como q0000.png...; :i/n = só a parte i (de 0) de n, para rodar em paralelo
const filmArg = args.find((a) => a.startsWith('--filme='));
const actors = args.includes('--atores'); // o filme só com os atores e a sombra deles, em PNG transparente (o fundo é uma foto à parte: golpes.py). Com câmeras em vez de filme: a cena do json sem o céu, transparente
const [filmPath, filmPart] = filmArg ? filmArg.slice('--filme='.length).split(':') : [];
const progress = progressArg ? Number(progressArg.slice('--progresso='.length)) : null;
if (progressArg && !(progress >= 0 && progress <= 1)) {
	console.error('--progresso=<0 a 1> pede um número de 0 a 1');
	process.exit(1);
}
if (graphicsArg && !['normal', 'leve', 'maisleve'].includes(graphics)) {
	console.error('--grafico=normal, leve ou maisleve');
	process.exit(1);
}
if (turnArg && !Number.isFinite(turn)) {
	console.error('--giro=<graus> pede um número');
	process.exit(1);
}
if (trafficArg && !Number.isFinite(traffic)) {
	console.error('--semaforo=<s> pede um número (segundos)');
	process.exit(1);
}
if (clockArg && !(clock >= 0 && clock < 24)) {
	console.error('--clock=<hora> pede um número de 0 a 24');
	process.exit(1);
}
const [sceneArg, outArg, ...only] = args.filter(
	(a, i) => a !== '--check-models' && !skip.has(i) && !a.startsWith('--clock=') && a !== pedArg && a !== critterArg && a !== '--clima' && a !== '--leve' && a !== trafficArg && a !== closedArg && a !== '--debug' && a !== sizeArg
		&& a !== alarmArg && a !== sirenArg && a !== policeArg && a !== turnArg && a !== robArg && a !== ringArg && a !== progressArg && a !== framesArg && a !== filmArg && a !== '--atores',
);
if (!sceneArg || !outArg) {
	console.error('uso: node render.mjs <cena.json> <pasta> [--quadros=<arquivo.json>] [--check-models] [--portas <Id>=<estado>,...] [--clock=<hora>] [--pedestres[=<zona>]] [--bichos[=<zona>]] [--semaforo=<s>] [--clima] [--fechada=<Id>,...] [--alarme=<Id>[,<Id>]] [--giro=<graus>] [--sirene=<1|2>] [--policia=<zona>[:c][,...]] [--caixa=<Id>[,<Id>]] [--anel=<Id>:<lugar>[,...]] [--progresso=<0 a 1>] [--debug] [--tamanho=<LxA>] [câmera ...]');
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
const CHECKER_DIR = path.join(HERE, '..', '..', 'art', 'checker');
const CEU_DIR = path.join(HERE, '..', '..', 'art', 'ceu');
const MODELS_DIR = process.env.AVENIDA_MODELS_DIR || path.join(HERE, '..', '..', 'art', 'blender', 'out'); // (AVENIDA_MODELS_DIR: uma pasta de FBX de outro commit, para a foto do antes)
// a letra de mão das plaquinhas (opcional: sem AVENIDA_HAND_FONT, um arquivo .ttf, a prévia usa a letra de sempre)
const HAND_FONT = process.env.AVENIDA_HAND_FONT || '';
const FONTES_DIR = path.join(HERE, '..', '..', 'art', 'blender', 'fontes');
const TELAS_DIR = path.join(HERE, '..', '..', 'art', 'neon', 'telas');
// Task 33: as artes dos tapumes das obras (art/obras/make.py) também são imagens de ImageLabel, pedidas como /telas/<nome>.png
const OBRAS_DIR = path.join(HERE, '..', '..', 'art', 'obras');
const TYPES = { '.png': 'image/png', '.fbx': 'application/octet-stream', '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };

const server = http.createServer((req, res) => {
	const url = decodeURIComponent(new URL(req.url, 'http://x').pathname);
	let file;
	if (url === '/' || url === '/index.html') file = path.join(HERE, 'index.html');
	else if (url === '/main.js') file = path.join(HERE, 'main.js');
	else if (url === '/scene.json') file = scenePath;
	else if (url === '/filme.json' && filmPath) file = path.resolve(filmPath);
	else if (url.startsWith('/checker/')) file = path.join(CHECKER_DIR, path.basename(url));
	else if (url === '/mao.ttf') file = HAND_FONT || undefined;
	else if (url.startsWith('/ceu/')) file = path.join(CEU_DIR, path.basename(url));
	else if (url.startsWith('/fontes/')) file = path.join(FONTES_DIR, path.basename(url));
	else if (url.startsWith('/models/')) file = path.join(MODELS_DIR, path.basename(url));
	else if (url.startsWith('/telas/')) {
		file = path.join(TELAS_DIR, path.basename(url));
		if (!fs.existsSync(file)) file = path.join(OBRAS_DIR, path.basename(url));
	}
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
	const page = await browser.newPage({ viewport: { width: photoW, height: photoH }, deviceScaleFactor: 1 });
	page.setDefaultTimeout(300000); // com o computador cheio, uma foto grande passa dos 30 s de sempre
	page.on('pageerror', (e) => console.error('erro na página:', e.message));
	// um FBX que não existe devolve 404 de propósito (a versão em blocos fica): não é erro
	if (graphics) page.on('console', (m) => { if (m.type() === 'log') console.log(m.text()); });
	page.on('console', (m) => { if (m.type() === 'error' && !m.location().url.includes('/models/')) console.error('console:', m.text()); });
	const query = [];
	if (doors) query.push(`portas=${encodeURIComponent(doors)}`);
	if (clock !== null) query.push(`clock=${clock}`);
	if (weatherArg) query.push('clima=1');
	if (lowArg) query.push('leve=1');
	if (graphics) query.push(`grafico=${graphics}`);
	if (pedZone !== null) query.push(`pedestres=${encodeURIComponent(pedZone)}`);
	if (traffic !== null) query.push(`semaforo=${traffic}`);
	if (critterZone !== null) query.push(`bichos=${encodeURIComponent(critterZone)}`);
	if (closedShops) query.push(`fechada=${encodeURIComponent(closedShops)}`);
	if (alarmArg) query.push(`alarme=${encodeURIComponent(alarmArg.slice('--alarme='.length))}`);
	if (turn !== null) query.push(`giro=${turn}`);
	if (sirenArg) query.push(`sirene=${encodeURIComponent(sirenArg.slice('--sirene='.length))}`);
	if (policeArg) query.push(`policia=${encodeURIComponent(policeArg.slice('--policia='.length))}`);
	if (robArg) query.push(`caixa=${encodeURIComponent(robArg.slice('--caixa='.length))}`);
	if (ringArg) query.push(`anel=${encodeURIComponent(ringArg.slice('--anel='.length))}`);
	if (progress !== null) query.push(`progresso=${progress}`);
	if (debugArg) query.push('debug=1');
	if (actors) query.push('atores=1');
	if (sizeArg) query.push(`tamanho=${photoW}x${photoH}`);
	await page.goto(`http://127.0.0.1:${port}/` + (query.length ? `?${query.join('&')}` : ''));
	await page.waitForFunction(() => window.ready !== undefined, null, { timeout: Number(process.env.AVENIDA_ESPERA || 60) * 1000 }); // (AVENIDA_ESPERA: segundos, para uma máquina cheia)
	await page.evaluate(() => window.ready);
	if (checkModels) process.exitCode = await checkBoxes(page);
	else if (filmPath) await shootFilm(page);
	else await shoot(page);
} finally {
	await browser.close();
	server.close();
}

// --check-models: a caixa de cada FBX carregado contra a do models.json (min, max e tamanho, tolerância de 5% do tamanho)
async function checkBoxes(page) {
	const boxes = await page.evaluate(() => window.modelBoxes());
	const ref = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(MODELS_DIR, 'models.json'), 'utf-8')).map((m) => [m.name, m]));
	const f = (v) => v.map((n) => n.toFixed(3)).join(', ');
	let bad = 0;
	for (const [name, box] of Object.entries(boxes)) {
		const want = ref[name];
		if (!box) {
			console.log(`${name}: FBX não carregou`);
			bad++;
			continue;
		}
		if (!want) {
			console.log(`${name}: sem referência no models.json; caixa carregada min [${f(box.min)}] max [${f(box.max)}]`);
			continue;
		}
		const off = [];
		for (let i = 0; i < 3; i++) {
			const tol = Math.max(0.05 * want.size[i], 0.02);
			for (const k of ['min', 'max', 'size']) if (Math.abs(box[k][i] - want[k][i]) > tol) off.push('xyz'[i] + ' ' + k);
		}
		console.log(`${name}: ${off.length ? 'DIFERE (' + off.join(', ') + ')' : 'ok'}`);
		console.log(`  carregada  min [${f(box.min)}] max [${f(box.max)}] tamanho [${f(box.size)}]`);
		console.log(`  models.json min [${f(want.min)}] max [${f(want.max)}] tamanho [${f(want.size)}]`);
		if (off.length) bad++;
	}
	if (!Object.keys(boxes).length) console.log('nenhuma âncora com modelo na cena');
	return bad ? 1 : 0;
}

async function shoot(page) {
	if (framesArg) {
		for (const frame of JSON.parse(fs.readFileSync(framesArg.slice('--quadros='.length), 'utf-8'))) {
			const t0 = Date.now();
			await page.evaluate((f) => window.quadro(f), frame);
			await page.locator('#wrap').screenshot({ path: path.join(outDir, `${frame.name}.png`) });
			console.log(`${frame.name} (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
		}
		return;
	}
	const names = only.length ? only : await page.evaluate(() => window.viewNames());
	for (const name of names) {
		const t0 = Date.now();
		await page.evaluate((n) => window.view(n), name);
		const file = path.join(outDir, `${name}.png`);
		await page.locator('#wrap').screenshot({ path: file, omitBackground: actors });
		console.log(`${path.relative(process.cwd(), file)} (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
	}
}

async function shootFilm(page) {
	const count = await page.evaluate(() => window.film());
	const [part, of] = (filmPart || '0/1').split('/').map(Number);
	const t0 = Date.now();
	let done = 0;
	for (let i = part; i < count; i += of) {
		await page.evaluate((n) => window.frame(n), i);
		await page.locator('#wrap').screenshot({ path: path.join(outDir, `q${String(i).padStart(4, '0')}.png`), timeout: 180000, omitBackground: actors }); // o primeiro quadro monta tudo: com a máquina cheia, demora
		done++;
	}
	console.log(`${done} quadros em ${((Date.now() - t0) / 1000).toFixed(1)} s`);
}
