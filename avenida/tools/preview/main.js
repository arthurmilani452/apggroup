// Prévia do mapa do Avenida do Assalto em three.js.
// Lê /scene.json (feito pelo export.py), monta as peças com InstancedMesh e expõe window.view(nome),
// que posiciona a câmera, acerta a luz da zona e desenha um quadro. O render.mjs tira os screenshots.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const [W, H] = (new URLSearchParams(location.search).get('tamanho') || '1280x720').split('x').map(Number); // render.mjs --tamanho=LxA
const LATITUDE = THREE.MathUtils.degToRad(41.73); // Lighting.GeographicLatitude padrão do Roblox

// Material do Roblox -> aspereza e metal (aproximação; sem texturas)
const MATS = {
	Plastic: [0.6, 0], SmoothPlastic: [0.5, 0], Wood: [0.8, 0], WoodPlanks: [0.8, 0], Marble: [0.3, 0.05],
	Slate: [0.85, 0], Concrete: [0.9, 0], Granite: [0.75, 0], Brick: [0.9, 0], Pebble: [0.9, 0], Cobblestone: [0.9, 0],
	Rock: [0.9, 0], Sandstone: [0.9, 0], CorrodedMetal: [0.7, 0.35], DiamondPlate: [0.4, 0.55], Foil: [0.3, 0.6],
	Metal: [0.4, 0.5], Grass: [0.95, 0], LeafyGrass: [0.95, 0], Sand: [0.95, 0], Fabric: [0.95, 0], Snow: [0.8, 0],
	Mud: [0.95, 0], Ground: [0.95, 0], Asphalt: [0.95, 0], Salt: [0.9, 0], Ice: [0.15, 0], Glacier: [0.2, 0],
	Glass: [0.05, 0], ForceField: [0.5, 0],
};

const ACTORS = new URLSearchParams(location.search).has('atores'); // render.mjs --atores: o filme só com os atores, em fundo transparente
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: ACTORS });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
document.getElementById('wrap').style.cssText += `;width:${W}px;height:${H}px`;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;
document.getElementById('wrap').prepend(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(70, W / H, 0.5, 9000); // FieldOfView 70 como no Roblox

// ---------------------------------------------------------------- formas

function wedgeGeometry() {
	// WedgePart: fundo inteiro, costas (+Z) inteiras, rampa descendo para a frente (-Z)
	const A = [-0.5, -0.5, -0.5], B = [0.5, -0.5, -0.5], C = [-0.5, -0.5, 0.5], D = [0.5, -0.5, 0.5];
	const E = [-0.5, 0.5, 0.5], F = [0.5, 0.5, 0.5];
	const tris = [A, B, D, A, D, C, C, D, F, C, F, E, A, E, F, A, F, B, A, C, E, B, F, D];
	const g = new THREE.BufferGeometry();
	g.setAttribute('position', new THREE.Float32BufferAttribute(tris.flat(), 3));
	g.computeVertexNormals();
	return g;
}

const GEO = {
	0: new THREE.SphereGeometry(0.5, 24, 16),
	1: new THREE.BoxGeometry(1, 1, 1),
	2: new THREE.CylinderGeometry(0.5, 0.5, 1, 24).rotateZ(-Math.PI / 2), // eixo em X, como o Cylinder do Roblox
	3: wedgeGeometry(),
};
GEO[4] = GEO[3];
GEO[6] = GEO[0]; // a SpecialMesh Sphere: a mesma bola, esticada no tamanho da peça

function material(name, transparency) {
	if (name === 'Neon') {
		const m = new THREE.MeshBasicMaterial({ color: 0xffffff });
		m.color.setScalar(1.5); // Neon do Roblox: cor cheia, sem sombra; o brilho vem do bloom seletivo
		m.userData.neon = true;
		if (transparency > 0) Object.assign(m, { transparent: true, opacity: 1 - transparency, depthWrite: false });
		return m;
	}
	const [roughness, metalness] = MATS[name] || MATS.Plastic;
	const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness, metalness });
	if (name === 'Glass') {
		Object.assign(m, { transparent: true, opacity: Math.max(0.25, (1 - transparency) * 0.75), depthWrite: false, envMapIntensity: 1.6 });
	} else if (transparency > 0) {
		Object.assign(m, { transparent: true, opacity: 1 - transparency, depthWrite: false });
	}
	return m;
}

// ---------------------------------------------------------------- terreno (Config.Terrain + TerrainPlan, pelo export.py)

// ruído de valor em GLSL: dá ao chão uma textura leve (manchas largas e grão fino), sem imagem
const NOISE_GLSL = `
	varying vec3 vWpos;
	float tHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
	float tNoise(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
		return mix(mix(tHash(i), tHash(i + vec2(1, 0)), u.x), mix(tHash(i + vec2(0, 1)), tHash(i + vec2(1, 1)), u.x), u.y); }
`;

// grain: atributo por vértice (0 a 1) com o quanto de grão fino o material tem (a grama mais, a neve menos)
function textured(mat, coarse, fine, perVertex = false) {
	mat.onBeforeCompile = (sh) => {
		sh.vertexShader = sh.vertexShader
			.replace('#include <common>', '#include <common>\nvarying vec3 vWpos;\nvarying float vGrain;' + (perVertex ? '\nattribute float grain;' : ''))
			.replace('#include <begin_vertex>', `#include <begin_vertex>
				vWpos = (modelMatrix * vec4(transformed, 1.0)).xyz;
				vGrain = ${perVertex ? 'grain' : '1.0'};`);
		sh.fragmentShader = sh.fragmentShader
			.replace('#include <common>', '#include <common>\nvarying float vGrain;\n' + NOISE_GLSL)
			.replace('#include <color_fragment>', `#include <color_fragment>
				float tBig = tNoise(vWpos.xz * 0.045) * 0.6 + tNoise(vWpos.xz * 0.11) * 0.4;
				float tGrain = tNoise(vWpos.xz * 1.3) * 0.45 + tNoise(vWpos.xz * 3.7) * 0.35 + tNoise(vWpos.xz * 9.0) * 0.2;
				float fine = ${fine.toFixed(3)} * vGrain;
				diffuseColor.rgb *= (1.0 - ${coarse.toFixed(3)} + ${(2 * coarse).toFixed(3)} * tBig) * (1.0 - fine + 2.0 * fine * tGrain);`);
	};
	return mat;
}

// grão de cada material do terreno do Roblox (aproximação: a grama tem folhas, a neve é lisa)
const GRAIN = { Grass: 1.0, LeafyGrass: 0.8, Ground: 0.7, Sand: 0.55, Sandstone: 0.6, Mud: 0.7, Rock: 0.7, Basalt: 0.6, CrackedLava: 0.8,
	Limestone: 0.5, Asphalt: 0.4, Snow: 0.25, Salt: 0.5, Glacier: 0.2 };

// Colunas de 4 studs (topo, material, água) viram uma malha só: cada canto fica na média das colunas em volta
// (o terreno do Roblox também arredonda os degraus entre voxels) e a cor mistura os materiais vizinhos.
function terrainMeshes(T) {
	const cell = T.cell;
	let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
	for (const c of T.cells) {
		x0 = Math.min(x0, c[0]); x1 = Math.max(x1, c[0]); z0 = Math.min(z0, c[1]); z1 = Math.max(z1, c[1]);
	}
	const nx = x1 - x0 + 1, nz = z1 - z0 + 1;
	const top = new Float32Array(nx * nz).fill(NaN);
	const water = new Float32Array(nx * nz).fill(NaN);
	const mat = new Int16Array(nx * nz);
	for (const [ix, iz, t, m, w] of T.cells) {
		const k = (ix - x0) * nz + (iz - z0);
		if (t !== false) top[k] = t;
		if (w !== false) water[k] = w;
		mat[k] = m;
	}
	const colorOf = T.materials.map((name) => rgb3(T.colors[name] || [128, 128, 128]));
	const grainOf = T.materials.map((name) => GRAIN[name] ?? 0.5);
	const hash = (a, b) => { const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return v - Math.floor(v); };
	// cantos: altura e cor médias das colunas com chão que tocam o canto
	const cw = nz + 1;
	const ch = new Float32Array((nx + 1) * cw), cr = new Float32Array((nx + 1) * cw), cg = new Float32Array((nx + 1) * cw), cb = new Float32Array((nx + 1) * cw);
	const cgr = new Float32Array((nx + 1) * cw);
	for (let i = 0; i <= nx; i++) {
		for (let j = 0; j <= nz; j++) {
			let h = 0, r = 0, g = 0, b = 0, gr = 0, n = 0;
			for (const [di, dj] of [[-1, -1], [-1, 0], [0, -1], [0, 0]]) {
				const a = i + di, c = j + dj;
				if (a < 0 || c < 0 || a >= nx || c >= nz) continue;
				const k = a * nz + c;
				if (Number.isNaN(top[k])) continue;
				const col = colorOf[mat[k] - 1];
				h += top[k]; r += col.r; g += col.g; b += col.b; gr += grainOf[mat[k] - 1]; n++;
			}
			const q = i * cw + j;
			const jit = 0.95 + 0.1 * hash(i + x0, j + z0);
			ch[q] = n ? h / n : NaN; cr[q] = n ? r / n * jit : 0; cg[q] = n ? g / n * jit : 0; cb[q] = n ? b / n * jit : 0;
			cgr[q] = n ? gr / n : 0;
		}
	}
	const pos = [], colors = [], grains = [];
	const wpos = [], walpha = [];
	const corner = (i, j) => [(i + x0) * cell, ch[i * cw + j], (j + z0) * cell];
	const cornerColor = (i, j) => { const q = i * cw + j; return [cr[q], cg[q], cb[q]]; };
	for (let i = 0; i < nx; i++) {
		for (let j = 0; j < nz; j++) {
			const k = i * nz + j;
			if (!Number.isNaN(top[k])) {
				const A = [i, j], B = [i + 1, j], C = [i + 1, j + 1], D = [i, j + 1];
				for (const [a, b, c] of [[A, D, C], [A, C, B]]) {
					for (const v of [a, b, c]) {
						pos.push(...corner(...v));
						colors.push(...cornerColor(...v));
						grains.push(cgr[v[0] * cw + v[1]]);
					}
				}
			}
			if (!Number.isNaN(water[k])) {
				// água: mais transparente no raso, mais cheia no fundo (o Roblox escurece a água com a profundidade)
				const y = water[k];
				for (const [ci, cj] of [[i, j], [i, j + 1], [i + 1, j + 1], [i, j], [i + 1, j + 1], [i + 1, j]]) {
					wpos.push((ci + x0) * cell, y, (cj + z0) * cell);
					const floor = ch[ci * cw + cj];
					const depth = Number.isNaN(floor) ? 8 : Math.max(0, y - floor);
					walpha.push(1, 1, 1, Math.min(0.92, 0.5 + depth * 0.06));
				}
			}
		}
	}
	const g = new THREE.BufferGeometry();
	g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
	g.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
	g.setAttribute('grain', new THREE.Float32BufferAttribute(grains, 1));
	g.computeVertexNormals();
	const ground = new THREE.Mesh(g, textured(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 }), 0.07, 0.13, true));
	ground.receiveShadow = true;
	ground.castShadow = true;
	const out = [ground];
	if (wpos.length) {
		const wg = new THREE.BufferGeometry();
		wg.setAttribute('position', new THREE.Float32BufferAttribute(wpos, 3));
		wg.setAttribute('color', new THREE.Float32BufferAttribute(walpha, 4));
		wg.computeVertexNormals();
		const wt = T.water || {};
		const wm = new THREE.MeshStandardMaterial({
			color: rgb3(wt.Color || [40, 190, 205]), roughness: 0.08, metalness: 0.1, transparent: true, vertexColors: true,
			opacity: 1 - (wt.Transparency ?? 0.45) * 0.4, depthWrite: false, envMapIntensity: 1.4,
		});
		const sea = new THREE.Mesh(wg, textured(wm, 0.05, 0.03));
		sea.receiveShadow = true;
		sea.renderOrder = 1;
		out.push(sea);
	}
	return out;
}

// ---------------------------------------------------------------- textos (SurfaceGui)

// os quadros (Frame) da tela da esteira (parte D: plots.luau) vêm com bg (a cor de fundo), radius (o canto, em studs), stroke e
// strokeW (o contorno), textStroke (o contorno do texto) e layer (os de dentro por cima); sem bg, só o texto, como antes
// o que é escrito à mão no jogo (Font do TextLabel) é escrito à mão aqui também: a letra em art/blender/fontes (o resto, DejaVu)
const FACES = { 32: 'LuckiestGuy-Regular', 38: 'PermanentMarker-Regular' };
// um escrito pode ser uma figura pronta (img = data:image/...): a folha do mapa na tábua do túnel (tunel.py)
const PICTURES = {};
async function loadPictures(texts) {
	for (const t of texts) {
		if (!t.img || PICTURES[t.img]) continue;
		const tex = await new THREE.TextureLoader().loadAsync(t.img);
		tex.colorSpace = THREE.SRGBColorSpace;
		tex.anisotropy = 8;
		PICTURES[t.img] = tex;
	}
}

async function loadFaces(texts) {
	for (const n of new Set(texts.map((t) => t.font))) {
		if (FACES[n]) document.fonts.add(await new FontFace(FACES[n], `url("/fontes/${FACES[n]}.ttf")`).load());
	}
}
function textMesh(t) {
	const ppu = Math.min(t.bg !== undefined ? 160 : 48, 2048 / Math.max(t.w, t.h));
	const cw = Math.max(32, Math.round(t.w * ppu)), ch = Math.max(16, Math.round(t.h * ppu));
	const canvas = document.createElement('canvas');
	canvas.width = cw;
	canvas.height = ch;
	const ctx = canvas.getContext('2d');
	const hex = (c) => '#' + c.toString(16).padStart(6, '0');
	if (t.bg !== undefined) {
		const r = Math.min((t.radius || 0) * (cw / t.w), cw / 2, ch / 2);
		const line = t.stroke !== undefined ? Math.max(1, (t.strokeW || 0) * (cw / t.w)) : 0;
		ctx.beginPath();
		ctx.roundRect(line / 2, line / 2, cw - line, ch - line, r);
		ctx.fillStyle = hex(t.bg);
		ctx.fill();
		if (line) {
			ctx.lineWidth = line;
			ctx.strokeStyle = hex(t.stroke);
			ctx.stroke();
		}
	}
	ctx.textAlign = 'center';
	ctx.textBaseline = 'middle';
	const color = hex(t.color);
	const lines = (t.text || '').split('\n'); // (o texto de duas linhas das plaquinhas escritas à mão)
	let size = (ch * 0.86) / (1 + (lines.length - 1) * 1.05);
	const face = FACES[t.font] || (typeof t.font === 'string' && t.font) || (t.hand && 'Mao'); // a letra à mão dos cartazes e das entradas das zonas
	const font = (s) => (face ? `400 ${s}px "${face}", ` : `900 ${s}px `) + '"DejaVu Sans", "Liberation Sans", sans-serif';
	let step = 0;
	if (t.hand) {
		// a letra de pincel, no tamanho do TextScaled do Roblox (medido lá): a linha é a altura inteira da fonte, uma colada na outra
		ctx.font = font(100);
		const box = ctx.measureText('A'), tall = (box.fontBoundingBoxAscent + box.fontBoundingBoxDescent) / 100;
		step = Math.min(ch / lines.length, (cw * tall * 100) / Math.max(1, ...lines.map((l) => ctx.measureText(l).width)));
		size = step / tall;
	} else {
		ctx.font = font(size);
		const width = Math.max(...lines.map((l) => ctx.measureText(l).width));
		if (width > cw * 0.96) size *= (cw * 0.96) / width;
		step = size * 1.05;
	}
	ctx.font = font(size);
	ctx.fillStyle = color;
	lines.forEach((line, i) => {
		const y = ch / 2 + size * 0.04 + (i - (lines.length - 1) / 2) * step;
		if (line && t.textStroke !== undefined) {
			ctx.lineWidth = size * 0.14;
			ctx.lineJoin = 'round';
			ctx.strokeStyle = hex(t.textStroke);
			ctx.strokeText(line, cw / 2, y);
		}
		if (line) ctx.fillText(line, cw / 2, y);
	});
	const tex = new THREE.CanvasTexture(canvas);
	tex.colorSpace = THREE.SRGBColorSpace;
	tex.anisotropy = 4;
	const mat = new THREE.MeshBasicMaterial({ map: (t.img && PICTURES[t.img]) || tex, transparent: true, depthWrite: false, toneMapped: false });
	const mesh = new THREE.Mesh(new THREE.PlaneGeometry(t.w, t.h), mat);
	const u = new THREE.Vector3(...t.u), v = new THREE.Vector3(...t.v);
	const n = new THREE.Vector3().crossVectors(u, v);
	mesh.matrixAutoUpdate = false;
	mesh.matrix.makeBasis(u, v, n).setPosition(...t.c);
	mesh.renderOrder = 2 + (t.layer || 0);
	return mesh;
}

// ---------------------------------------------------------------- céu

// O céu de desenho (Task 29): as 6 faces de art/ceu (as mesmas que vão para o Sky do jogo, servidas em /ceu/), em três horas (dia, tarde e
// noite, pela hora como o DayCycle.SkyPhase). O mapeamento é o do art/ceu/make.py: ft olha -Z, bk +Z, rt +X, lf -X, up +Y, dn -Y. O sol
// do Roblox continua (o brilho somado por cima); a imagem não tem sol.
const SKY_FACES = ['ft', 'bk', 'lf', 'rt', 'up', 'dn'];
const SKY_DUSK = 1; // Config.DayCycle.SkyDusk
function skyPhase(clock) {
	const near = (c) => clock >= c - SKY_DUSK && clock < c + SKY_DUSK;
	if (near(SUNRISE) || near(SUNSET)) return 'tarde';
	return clock >= SUNRISE && clock < SUNSET ? 'dia' : 'noite';
}
const skyTextures = {}; // fase -> { ft, bk, ... } (carregadas no load())
async function loadSkyTextures() {
	const loader = new THREE.TextureLoader();
	for (const phase of ['dia', 'tarde', 'noite']) {
		skyTextures[phase] = {};
		for (const f of SKY_FACES) {
			const t = await loader.loadAsync(`/ceu/${phase === 'dia' ? 'ceu' : 'ceu_' + phase}_${f}.png`);
			t.colorSpace = THREE.SRGBColorSpace;
			t.generateMipmaps = false;
			t.minFilter = t.magFilter = THREE.LinearFilter;
			t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
			skyTextures[phase][f] = t;
		}
	}
}
const skyUniforms = {
	sunDir: { value: new THREE.Vector3(0, 1, 0) }, sunColor: { value: new THREE.Color() },
	...Object.fromEntries(SKY_FACES.map((f) => [f, { value: null }])),
};
const skyMat = new THREE.ShaderMaterial({
	uniforms: skyUniforms, side: THREE.BackSide, depthWrite: false, fog: false,
	vertexShader: `varying vec3 vDir; void main() { vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
	fragmentShader: `
		uniform sampler2D ft; uniform sampler2D bk; uniform sampler2D lf; uniform sampler2D rt; uniform sampler2D up; uniform sampler2D dn;
		uniform vec3 sunDir; uniform vec3 sunColor;
		varying vec3 vDir;
		void main() {
			vec3 d = normalize(vDir);
			vec3 a = abs(d);
			vec3 col;
			if (a.z >= a.x && a.z >= a.y) {
				if (d.z < 0.0) col = texture2D(ft, vec2(d.x / -d.z, d.y / -d.z) * 0.5 + 0.5).rgb;
				else col = texture2D(bk, vec2(-d.x / d.z, d.y / d.z) * 0.5 + 0.5).rgb;
			} else if (a.x >= a.y) {
				if (d.x > 0.0) col = texture2D(rt, vec2(d.z / d.x, d.y / d.x) * 0.5 + 0.5).rgb;
				else col = texture2D(lf, vec2(d.z / d.x, d.y / -d.x) * 0.5 + 0.5).rgb;
			} else if (d.y > 0.0) {
				col = texture2D(up, vec2(-d.x / d.y, -d.z / d.y) * 0.5 + 0.5).rgb;
			} else {
				col = texture2D(dn, vec2(d.x / -d.y, -d.z / -d.y) * 0.5 + 0.5).rgb;
			}
			float s = max(dot(d, sunDir), 0.0);
			col += sunColor * (pow(s, 900.0) * 6.0 + pow(s, 12.0) * 0.18);
			gl_FragColor = vec4(col, 1.0);
			#include <tonemapping_fragment>
			#include <colorspace_fragment>
		}`,
});
const sky = new THREE.Mesh(new THREE.SphereGeometry(8000, 48, 24), skyMat);
sky.frustumCulled = false;
scene.add(sky);

// A lua e as estrelas (de noite, como no Roblox): a lua no caminho dela (moonDirection), com o Sky.MoonAngularSize do lugar em graus (11 sem ele)
// e a imagem do MoonTextureId (art/ceu/lua.png; sem ela, um disco claro no lugar da lua do Roblox); StarCount estrelas (3000 sem ele)
// espalhadas pelo céu. As duas somam ao céu, atrás de tudo do mapa.
const nightSky = new THREE.Group();
nightSky.visible = false;
scene.add(nightSky);
const moon = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, fog: false,
	blending: THREE.AdditiveBlending, toneMapped: false }));
moon.renderOrder = -1;
const stars = new THREE.Group();
nightSky.add(moon, stars);
async function loadNightSky() {
	const S = DATA.lighting.Sky || {};
	const count = Math.round(S.StarCount ?? 3000), pos = [], col = [];
	let seed = 11;
	const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
	for (let k = 0; k < count; k++) {
		const y = rnd() * 2 - 1, a = rnd() * Math.PI * 2, r = Math.sqrt(1 - y * y), b = 0.25 + 0.75 * rnd() ** 2;
		pos.push(7600 * r * Math.cos(a), 7600 * y, 7600 * r * Math.sin(a));
		col.push(b, b, b * 1.05);
	}
	const geo = new THREE.BufferGeometry();
	geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
	geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
	const points = new THREE.Points(geo, new THREE.PointsMaterial({ size: 1.8, sizeAttenuation: false, vertexColors: true, transparent: true, depthWrite: false,
		fog: false, blending: THREE.AdditiveBlending, toneMapped: false }));
	points.renderOrder = -2;
	stars.add(points);
	if (S.MoonImage) {
		moon.material.map = await new THREE.TextureLoader().loadAsync(`/ceu/${S.MoonImage}.png`);
		moon.material.map.colorSpace = THREE.SRGBColorSpace;
	} else {
		const cv = document.createElement('canvas');
		cv.width = cv.height = 256;
		const ctx = cv.getContext('2d');
		ctx.fillStyle = '#d9d9d2';
		ctx.beginPath();
		ctx.arc(128, 128, 122, 0, Math.PI * 2);
		ctx.fill();
		moon.material.map = new THREE.CanvasTexture(cv);
		moon.material.map.colorSpace = THREE.SRGBColorSpace;
	}
	moon.material.needsUpdate = true;
	const size = 2 * 7400 * Math.tan(((S.MoonAngularSize ?? 11) / 2) * (Math.PI / 180));
	moon.scale.set(size, size, 1);
}
// O caminho da lua é o do Roblox (Lighting:GetMoonDirection, medido num servidor em 24/12/2026): nasce às 18 h no fim da avenida (+X),
// um pouco para o lado +Z, passa alta à meia-noite (72 graus) e se põe às 6 h do lado das bases. Não é o oposto do sol.
const MOON_TILT = LATITUDE - THREE.MathUtils.degToRad(23.5);
function moonDirection(clock) {
	const h = THREE.MathUtils.degToRad(clock * 15);
	return new THREE.Vector3(-Math.cos(MOON_TILT) * Math.sin(h), Math.cos(MOON_TILT) * Math.cos(h), Math.sin(MOON_TILT));
}
// as estrelas só no céu da noite; a lua sempre que aparece por cima do horizonte (também no fim de tarde, como na Cidade Neon)
function placeNightSky(clock) {
	const shown = (DATA.lighting.Sky || {}).CelestialBodiesShown !== false;
	const dir = moonDirection(clock);
	stars.visible = shown && skyPhase(clock) === 'noite';
	moon.visible = shown && dir.y > -Math.sin(THREE.MathUtils.degToRad(((DATA.lighting.Sky || {}).MoonAngularSize ?? 11) / 2));
	nightSky.visible = stars.visible || moon.visible;
	nightSky.position.copy(camera.position);
	moon.position.copy(dir).multiplyScalar(7400);
	moon.lookAt(camera.position);
}

const skyScene = new THREE.Scene();
skyScene.add(new THREE.Mesh(new THREE.SphereGeometry(100, 32, 16), skyMat));

// ---------------------------------------------------------------- luzes

const sun = new THREE.DirectionalLight(0xffffff, 3);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.15;
scene.add(sun, sun.target);
const hemi = new THREE.HemisphereLight(0xffffff, 0x445533, 0.6);
scene.add(hemi);
const pointLights = [];

const pmrem = new THREE.PMREMGenerator(renderer);
let envRT = null;

const rgb = (n) => new THREE.Color().setHex(n, THREE.SRGBColorSpace);
const rgb3 = (a) => new THREE.Color().setRGB(a[0] / 255, a[1] / 255, a[2] / 255, THREE.SRGBColorSpace);
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

function sunDirection(clock) {
	// sol ao meio-dia no sul (+Z), nasce no leste (+X) e se põe no oeste (-X); declinação 0
	const hAng = THREE.MathUtils.degToRad((clock - 12) * 15);
	const up = Math.cos(LATITUDE) * Math.cos(hAng);
	const west = Math.sin(hAng);
	const south = Math.cos(hAng) * Math.sin(LATITUDE);
	return new THREE.Vector3(-west, up, south).normalize();
}

// ---------------------------------------------------------------- dia e noite (Task 22)

// ?clock=<hora> (a opção --clock do render.mjs): a hora de todas as fotos; sem ela, cada zona usa a hora dela
const CLOCK = new URLSearchParams(location.search).has('clock') ? Number(new URLSearchParams(location.search).get('clock')) : null;
const SUNRISE = 6.5, SUNSET = 18.5; // Config.DayCycle
// ?leve (a opção --leve do render.mjs): os "gráficos baixos" do jogo (atributo LowGfx): sem o brilho (Bloom) e com as luzes dos postes apagadas
// ?grafico=normal|leve|maisleve (render.mjs --grafico): some o que a tela tira de longe com cada gráfico (o ModelCull; os números vêm do Config, em DATA.cull)
const GRAPHICS = new URLSearchParams(location.search).get('grafico');
const LOW = new URLSearchParams(location.search).has('leve') || (GRAPHICS !== null && GRAPHICS !== 'normal');
const NIGHT = CLOCK !== null && (CLOCK >= SUNSET || CLOCK < SUNRISE);
// as mesmas contas do NightLights.luau: uma janela em cada cinco fica apagada, e as acesas têm um de três tons quentes
const WARM_HEX = ['FFD078', 'FFC460', 'FFE2A0'];
function windowLook(x, y, z) {
	const h = Math.floor(Math.abs(x * 12.9898 + z * 78.233 + y * 3.7)) % 1000;
	return h % 5 === 0 ? null : WARM_HEX[h % 3];
}

// ---------------------------------------------------------------- semáforos (Task 32)

// ?semaforo=<s> (a opção --semaforo do render.mjs): o instante da foto no ciclo dos semáforos; sem ela, 0 s
const TRAFFIC_T = new URLSearchParams(location.search).has('semaforo') ? Number(new URLSearchParams(location.search).get('semaforo')) : 0;
// a lâmpada acesa no instante t da fase `phase` (as mesmas contas do WorldLifeRules.TrafficLamp; T = Config.WorldLife.Traffic)
function trafficLamp(t, phase, T) {
	const p = Math.max(T.Phase, 1e-3);
	const u = (((t + (phase % 2) * p) % (2 * p)) + 2 * p) % (2 * p);
	return u < p - T.Yellow ? 'Verde' : u < p ? 'Amarelo' : 'Vermelho';
}

// ---------------------------------------------------------------- cena

let DATA = null;
// estado da porta da frente de cada loja na foto (Task 19): ?portas=Pastelaria=fechada,Joalheria=aberta,Posto=fora
const DOOR_STATES = Object.fromEntries((new URLSearchParams(location.search).get('portas') || '').split(',')
	.filter((s) => s.includes('=')).map((s) => s.split('=')));
// o alarme com cara de filme (parte D, Task 9), POSADO numa loja: ?alarme=<Id>[,<Id>] (o render.mjs --alarme=<Id>) e
// ?giro=<graus> (o ângulo do espelho do farol na foto; no jogo ele gira a Config.FX.Siren.SpinSpeed)
const ALARMED = new Set((new URLSearchParams(location.search).get('alarme') || '').split(',').filter(Boolean));
const ALARM_TURN = Number(new URLSearchParams(location.search).get('giro') ?? 35);
// o giroflex da viatura da polícia (parte C, Task 3), POSADO: ?sirene=<1|2> (o render.mjs --sirene) é qual dos dois está aceso
const SIREN_LIT = Number(new URLSearchParams(location.search).get('sirene') || 0);
const sirenLights = []; // as luzes dos giroflex acesos, no formato de lights
// o segurar E com cara de filme (parte D, Task 8), POSADO: ?caixa=<Id>[,<Id>] (o render.mjs --caixa) no caixa dessas lojas e
// ?anel=<Id>:<lugar>[,...] (--anel) em volta desses itens; ?progresso=<0 a 1> (--progresso) é o quanto do segurar já passou
const ROBBED = new Set((new URLSearchParams(location.search).get('caixa') || '').split(',').filter(Boolean));
const RINGED = (new URLSearchParams(location.search).get('anel') || '').split(',').filter((s) => s.includes(':'));
const ROB_PROGRESS = Number(new URLSearchParams(location.search).get('progresso') ?? 0.6);
let composer = null, bloomComposer = null, bloom = null;
const dark = new THREE.MeshBasicMaterial({ color: 0x000000, fog: false });

// ---------------------------------------------------------------- modelos do Blender (FBX no lugar da versão em blocos)

const FBX_NAME = /_([0-9A-Fa-f]{6})(?:_(\w+?))?(?:\.\d+)?$/; // <Rótulo>_<RRGGBB>[_<Material>] (o Models do jogo pinta pelo nome)
const modelMats = new Map();

// cada malha vira cor chapada: Neon emissivo, Glass translúcido, o resto o material do projeto para aquele nome
function modelMaterial(hex, name) {
	const key = `${hex}|${name}`;
	if (!modelMats.has(key)) {
		const m = material(MATS[name] || name === 'Neon' ? name : 'Plastic', 0);
		m.color.setHex(parseInt(hex, 16), THREE.SRGBColorSpace);
		if (name === 'Neon') m.color.multiplyScalar(1.5);
		modelMats.set(key, m);
	}
	return modelMats.get(key);
}

// carrega /models/<nome>.fbx; devolve a árvore pintada, ou null se o arquivo não existe (fica a versão em blocos).
// O importador do Roblox gira todo FBX 180 graus no eixo vertical (o models_check mediu): a prévia gira igual, para
// mostrar o que o jogo mostra (o lowpoly já exporta os modelos do mapa girados ao contrário).
async function loadModel(name) {
	const res = await fetch(`/models/${encodeURIComponent(name)}.fbx`);
	if (!res.ok) return null;
	const fbx = new FBXLoader().parse(await res.arrayBuffer(), '');
	fbx.rotateY(Math.PI);
	const root = new THREE.Group();
	root.add(fbx);
	root.traverse((o) => {
		if (!o.isMesh) return;
		if (o.name === 'Pivot') {
			o.visible = false; // a origem do modelo: não aparece
			return;
		}
		const m = FBX_NAME.exec(o.name);
		o.material = m ? modelMaterial(m[1], m[2] || 'Plastic') : modelMaterial('B4B4B4', 'Plastic');
		o.castShadow = !(m && m[2] === 'Glass' || m && m[2] === 'Neon');
		o.receiveShadow = !(m && m[2] === 'Neon');
	});
	return root;
}

// caixa do modelo carregado, sem a malha Pivot (para o --check-models do render.mjs)
function modelBox(root) {
	root.updateMatrixWorld(true);
	const box = new THREE.Box3();
	root.traverse((o) => { if (o.isMesh && o.visible) box.expandByObject(o); });
	return { min: box.min.toArray(), max: box.max.toArray(), size: box.getSize(new THREE.Vector3()).toArray() };
}

const MODEL_BOXES = {};
window.modelBoxes = () => MODEL_BOXES;

// põe `move` (no frame do modelo) nas malhas <rótulo>_... de uma cópia do modelo ainda na origem; rótulo vazio = o modelo inteiro
function moveParts(inst, label, move) {
	inst.updateMatrixWorld(true);
	const meshes = [];
	inst.traverse((o) => { if (o.isMesh && (!label || o.name.startsWith(`${label}_`))) meshes.push(o); });
	const back = new THREE.Matrix4().copy(inst.matrixWorld).invert();
	for (const o of meshes) {
		const inModel = new THREE.Matrix4().multiplyMatrices(back, o.matrixWorld);
		const world = new THREE.Matrix4().multiplyMatrices(inst.matrixWorld, new THREE.Matrix4().multiplyMatrices(move, inModel));
		const parent = new THREE.Matrix4().copy(o.parent.matrixWorld).invert();
		new THREE.Matrix4().multiplyMatrices(parent, world).decompose(o.position, o.quaternion, o.scale);
	}
}

// o disco macio da fumaça
function puffTexture() {
	const c = document.createElement('canvas');
	c.width = c.height = 64;
	const ctx = c.getContext('2d');
	const grad = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
	grad.addColorStop(0, 'rgba(255,255,255,1)');
	grad.addColorStop(0.35, 'rgba(255,255,255,0.75)');
	grad.addColorStop(1, 'rgba(255,255,255,0)');
	ctx.fillStyle = grad;
	ctx.fillRect(0, 0, 64, 64);
	return new THREE.CanvasTexture(c);
}

// a nuvem de fumaça: bolotas amontoadas, de fora para dentro, cada uma mais clara no meio (no jogo é a textura de fumaça)
function smokeTexture() {
	const c = document.createElement('canvas');
	c.width = c.height = 128;
	const ctx = c.getContext('2d');
	for (let i = 30; i >= 0; i--) {
		const far = 38 * Math.sqrt(i / 30), x = 64 + far * Math.cos(i * 2.4), y = 64 + far * Math.sin(i * 2.4), size = 24 - far * 0.2 + 3 * Math.sin(i * 1.7);
		const grad = ctx.createRadialGradient(x, y, 0, x, y, size);
		grad.addColorStop(0, 'rgba(255,255,255,0.6)');
		grad.addColorStop(0.55, 'rgba(240,236,230,0.42)');
		grad.addColorStop(1, 'rgba(214,206,196,0)');
		ctx.fillStyle = grad;
		ctx.fillRect(0, 0, 128, 128);
	}
	return new THREE.CanvasTexture(c);
}

// vapor, poeira e faísca parados num instante: [{at, size, color, alpha, glow, turn}], discos macios de frente para a câmera (com turn, a nuvem de fumaça, virada)
let puffMap = null, smokeMap = null;
function puffSprites(list) {
	const made = [];
	if (list.length && !puffMap) [puffMap, smokeMap] = [puffTexture(), smokeTexture()];
	for (const p of list) {
		const mat = new THREE.SpriteMaterial({ map: p.turn === undefined ? puffMap : smokeMap, rotation: p.turn || 0, color: new THREE.Color(`#${p.color}`),
			transparent: true, opacity: p.alpha, depthWrite: false, blending: p.glow ? THREE.AdditiveBlending : THREE.NormalBlending });
		if (p.glow) mat.userData.neon = true;
		const s = new THREE.Sprite(mat);
		s.position.set(...p.at);
		s.scale.setScalar(p.size);
		s.renderOrder = 4;
		made.push(s);
	}
	return made;
}
function puffLayer(list) {
	for (const s of puffSprites(list || [])) scene.add(s);
}

// as cores e as transparências que a âncora (ou o quadro de um filme) pede para uma cópia do modelo
function dye(inst, s) {
	// Color_<Rótulo> da âncora: repinta as malhas chamadas <Rótulo>_... (como o Swaps do jogo)
	for (const [label, hex] of Object.entries(s.colors || {})) {
		inst.traverse((o) => {
			if (!o.isMesh || !o.name.startsWith(`${label}_`)) return;
			const m = FBX_NAME.exec(o.name);
			o.material = modelMaterial(hex, m ? m[2] || 'Plastic' : 'Plastic');
		});
	}
	// NeonDim da âncora: as peças de Neon com esse tanto da cor delas (a que o Color_<Rótulo> pôs, ou a do nome), como o Swaps
	if (s.dim !== undefined) {
		inst.traverse((o) => {
			const m = o.isMesh && FBX_NAME.exec(o.name);
			if (!m || m[2] !== 'Neon') return;
			const own = Object.entries(s.colors || {}).find(([label]) => o.name.startsWith(`${label}_`));
			o.material = modelMaterial(toned(own ? own[1] : m[1], s.dim), 'Neon');
		});
	}
	// a cor que está no nome da peça, trocada por outra (só nos filmes: o cardume, Config.CritterLook.Peixe.Paint)
	for (const [tone, hex] of Object.entries(s.tones || {})) {
		inst.traverse((o) => {
			const m = o.isMesh && FBX_NAME.exec(o.name);
			if (m && m[1] === tone) o.material = modelMaterial(hex, m[2] || 'Plastic');
		});
	}
	// Alpha_<Rótulo> da âncora: as malhas <Rótulo>_... ficam com essa transparência (o vidro dos interiores, como o Swaps)
	for (const [label, alpha] of Object.entries(s.alphas || {})) {
		inst.traverse((o) => {
			if (!o.isMesh || (o.name !== label && !o.name.startsWith(`${label}_`))) return; // o rótulo, ou o nome inteiro de uma peça
			if (alpha >= 1) { // invisível (o vidro da loja numa cena de vitrine)
				o.visible = false;
				return;
			}
			const m = FBX_NAME.exec(o.name);
			const mat = material(m && m[2] ? m[2] : 'Plastic', alpha);
			mat.color.copy(o.material.color);
			o.material = mat;
		});
	}
}

const templates = new Map(); // cada FBX é lido uma vez só
// a cor do letreiro aceso (NightTone da âncora: o tanto dela que sobra; sem ele, a cor cheia)
const toned = (hex, tone) => (tone === undefined ? hex
	: [0, 2, 4].map((i) => Math.round(parseInt(hex.slice(i, i + 2), 16) * tone).toString(16).padStart(2, '0')).join(''));

async function placeSwaps(swaps, made = []) {
	const cache = templates;
	for (const name of new Set(swaps.map((s) => s.name))) {
		if (cache.has(name)) continue;
		try {
			cache.set(name, await loadModel(name));
		} catch (e) {
			console.error(`modelo ${name}: ${e.message}`);
			cache.set(name, null);
		}
		MODEL_BOXES[name] = cache.get(name) ? modelBox(cache.get(name)) : null;
	}
	const hidden = new Set();
	for (const s of swaps) {
		const tpl = cache.get(s.name);
		if (!tpl) continue;
		const inst = tpl.clone(true);
		// NightGlow da âncora (Task 22): à noite as peças <rótulo>_... do modelo (as janelas) viram Neon quente
		// (NightSign: um letreiro, que acende sempre, na cor da peça)
		const look = NIGHT && s.glow ? (s.sign ? 'sign' : windowLook(...s.pos)) : null;
		if (look) {
			inst.traverse((o) => {
				if (o.isMesh && s.glow.split(',').includes(o.name.split('_')[0])) o.material = modelMaterial(s.sign ? toned(o.name.split('_')[1], s.tone) : look, 'Neon');
			});
		}
		// a neve pousada do Natal (o export.py --natal): a cor de cada peça que o NatalRules cobre
		if (s.snow) {
			inst.traverse((o) => {
				const m = o.isMesh && s.snow[o.name] && FBX_NAME.exec(o.name);
				if (m) o.material = modelMaterial(s.snow[o.name], m[2] || 'Plastic');
			});
		}
		dye(inst, s);
		// o semáforo (Task 32): só a lâmpada da vez acesa; as outras viram plástico escuro da cor delas (como a Vida no mapa)
		const T = DATA.life && DATA.life.traffic;
		if (s.traffic !== undefined && T) {
			const lit = trafficLamp(TRAFFIC_T, s.traffic, T);
			inst.traverse((o) => {
				const m = o.isMesh && /^(Vermelho|Amarelo|Verde)_([0-9A-Fa-f]{6})/.exec(o.name);
				if (!m || m[1] === lit) return;
				const c = parseInt(m[2], 16);
				const off = [16, 8, 0].map((k) => Math.round(((c >> k) & 255) * T.Dim).toString(16).padStart(2, '0')).join('');
				o.material = modelMaterial(off, 'SmoothPlastic');
			});
		}
		// peças fora do lugar do desenho (a porta da casa e as travas, que o DoorFX move): [{label, offset} ou {label, pivot, axis, deg}], no frame do modelo;
		// ou {label, cf}, com os 12 números de um CFrame (cada membro dos policiais da abertura)
		for (const m of s.moves || []) {
			if (m.cf) {
				moveParts(inst, m.label, matrixOf(m.cf, 1, 1, 1));
				continue;
			}
			const turn = new THREE.Matrix4();
			if (m.deg) turn.makeRotationAxis(new THREE.Vector3(...{ x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }[m.axis || 'y']), THREE.MathUtils.degToRad(m.deg));
			const p = m.pivot || [0, 0, 0], o = m.offset || [0, 0, 0];
			const move = new THREE.Matrix4().makeTranslation(p[0] + o[0], p[1] + o[1], p[2] + o[2]).multiply(turn).multiply(new THREE.Matrix4().makeTranslation(-p[0], -p[1], -p[2]));
			moveParts(inst, m.label, move);
		}
		inst.position.set(...s.pos);
		// folha da porta da frente de uma loja (Task 19): a âncora é a dobradiça; aberta para dentro soma o giro "turn",
		// para fora subtrai (?portas=<Id>=aberta|fora|fechada, do render.mjs --portas)
		const way = s.door ? { aberta: 1, fora: -1 }[DOOR_STATES[s.door.shop]] || 0 : 0;
		inst.rotation.y = THREE.MathUtils.degToRad(s.yaw + (way ? way * s.door.turn : 0));
		// a âncora inclinada (o trecho do varal, Task 21): CFrame.Angles(0, yaw, tilt) = a ordem XYZ do three com x = 0
		if (s.tilt) inst.rotation.z = THREE.MathUtils.degToRad(s.tilt);
		if (s.rot) inst.quaternion.setFromRotationMatrix(turnOf(s.rot)); // nos quadros das cenas: o giro inteiro, por linhas
		// Model3DScale: um número (a mesma escala nos 3 eixos) ou [x, y, z], cada eixo do frame do modelo (como o Swaps)
		if (Array.isArray(s.scale)) inst.scale.set(...s.scale);
		else inst.scale.multiplyScalar(s.scale);
		inst.userData.swap = s;
		scene.add(inst);
		made.push(inst);
		hidden.add(s.model);
	}
	return hidden;
}

// --grafico: as contas do CullRules (Rule e Range) para cada modelo do mapa, da câmera desta foto
const standing = [];
const tied = []; // [o desenho, a tag da troca e o caminho da loja que o levam junto quando somem]
const shopOf = (path) => (/^Workspace\/(Shops|SmallShops|BigHeists)\//.test(path) ? path.split('/').slice(0, 3).join('/') : null);
function cullFrom(eye) {
	if (GRAPHICS === null) return;
	const { details: D } = DATA.cull;
	const low = GRAPHICS === 'normal' ? null : DATA.cull[GRAPHICS];
	const gone = new Set();
	let off = 0;
	for (const inst of standing) {
		const s = inst.userData.swap, box = MODEL_BOXES[s.name].size;
		const size = Math.max(s.big || 0, ...box.map((v, i) => v * (Array.isArray(s.scale) ? s.scale[i] : s.scale)));
		const cfg = s.near ? { ModelCullRange: s.near, SizeFactor: 0 } : size <= D.Size ? D : low;
		const far = s.stays || !cfg ? Infinity : Math.max(cfg.ModelCullRange, size * cfg.SizeFactor);
		inst.visible = Math.hypot(s.pos[0] - eye.x, s.pos[2] - eye.z) <= far;
		if (inst.visible) continue;
		off++;
		if (s.tag) gone.add(s.tag);
		if (/\/(Shell|Fachada)$/.test(s.model) && shopOf(s.model)) gone.add(shopOf(s.model)); // a fachada leva a loja
	}
	for (const inst of standing) {
		const s = inst.userData.swap;
		if (s.stays && inst.visible && gone.has(shopOf(s.model))) (inst.visible = false), off++;
	}
	for (const [mesh, of, shop] of tied) mesh.visible = !gone.has(of) && !gone.has(shop);
	console.log(`${GRAPHICS}: ${standing.length - off} modelos na tela, ${off} longe demais`);
}

const turnOf = (r) => new THREE.Matrix4().set(r[0], r[1], r[2], 0, r[3], r[4], r[5], 0, r[6], r[7], r[8], 0, 0, 0, 0, 1);

// Chão em xadrez: uma placa fina por região, com o PNG de avenida/art/checker repetido a cada `tile` studs (a Texture do Roblox)
async function checkerLayer(list) {
	const loader = new THREE.TextureLoader();
	const tex = new Map();
	for (const key of new Set(list.map((c) => c.image || c.key))) { // (image: a região com outro desenho, o calçadão da Cidade Neon)
		const t = await loader.loadAsync(`/checker/${list.some((c) => c.image === key) ? key : `xadrez_${key}`}.png`);
		t.wrapS = t.wrapT = THREE.RepeatWrapping;
		t.colorSpace = THREE.SRGBColorSpace;
		t.anisotropy = 8;
		tex.set(key, t);
	}
	for (const c of list) {
		const w = c.x[1] - c.x[0], d = c.z[1] - c.z[0];
		const t = tex.get(c.image || c.key).clone();
		t.needsUpdate = true;
		t.repeat.set(w / c.tile[0], d / c.tile[1]);
		const plane = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshStandardMaterial({ map: t, roughness: 0.95, metalness: 0 }));
		if (c.image) {
			plane.material.color.setHex(c.tint, THREE.SRGBColorSpace);
			if (c.alpha < 1) { // a Texture meio transparente: a cor da peça aparece embaixo
				const under = new THREE.Mesh(plane.geometry, new THREE.MeshStandardMaterial({ color: new THREE.Color().setHex(c.base, THREE.SRGBColorSpace), roughness: 0.95, metalness: 0 }));
				under.rotation.x = -Math.PI / 2;
				under.position.set((c.x[0] + c.x[1]) / 2, c.top - 0.02, (c.z[0] + c.z[1]) / 2);
				under.receiveShadow = true;
				scene.add(under);
				Object.assign(plane.material, { transparent: true, opacity: c.alpha, depthWrite: false });
			}
		}
		plane.rotation.x = -Math.PI / 2;
		plane.position.set((c.x[0] + c.x[1]) / 2, c.top, (c.z[0] + c.z[1]) / 2);
		plane.receiveShadow = true;
		scene.add(plane);
	}
}

// Texture na face de cima de uma peça (o ladrilho da calçada, Task 20; a espuma do mar, Task 31): uma placa por face com o PNG
// de avenida/art/checker repetido a cada `tile` studs e tingido pela `color` (Texture.Color3 multiplica a imagem, como no
// Roblox), um fio à frente da face para não cintilar com a peça, que continua sendo desenhada embaixo. Numa
// peça opaca (o ladrilho) a placa é opaca, como sempre; numa peça transparente (`part`, a espuma do mar: a peça é a faixa e a
// Texture põe a renda) a imagem vai com o alfa do PNG, depois do que é translúcido embaixo dela (a água, renderOrder 1). Se o
// Roblox apaga a Texture junto com a peça, não se sabe ao certo: a prévia mostra a renda inteira
async function textureLayer(list) {
	const loader = new THREE.TextureLoader();
	const tex = new Map();
	for (const name of new Set(list.map((t) => t.image))) {
		const t = await loader.loadAsync(`/checker/${name}.png`);
		t.wrapS = t.wrapT = THREE.RepeatWrapping;
		t.colorSpace = THREE.SRGBColorSpace;
		t.anisotropy = 8;
		tex.set(name, t);
	}
	const basis = new THREE.Matrix4();
	for (const f of list) {
		const t = tex.get(f.image).clone();
		t.needsUpdate = true;
		t.repeat.set(f.w / f.tile[0], f.h / f.tile[1]);
		const mat = new THREE.MeshStandardMaterial({ map: t, color: new THREE.Color().setHex(f.color, THREE.SRGBColorSpace), roughness: 0.9,
			metalness: 0 });
		if (f.part) Object.assign(mat, { transparent: true, depthWrite: false });
		const plane = new THREE.Mesh(new THREE.PlaneGeometry(f.w, f.h), mat);
		const u = new THREE.Vector3(...f.u), v = new THREE.Vector3(...f.v);
		plane.quaternion.setFromRotationMatrix(basis.makeBasis(u, v, new THREE.Vector3().crossVectors(u, v)));
		plane.position.set(...f.c).addScaledVector(new THREE.Vector3().crossVectors(u, v), 0.008); // um fio acima da face: o polygonOffset tapava, de longe, a tinta e o remendo da rua (0,03 a 0,05 acima dela)
		plane.receiveShadow = true;
		if (f.part) plane.renderOrder = 2;
		scene.add(plane);
	}
}

// Telões da Cidade Neon (Task 21; e as artes dos tapumes das obras, Task 33, de avenida/art/obras): o ImageLabel do SurfaceGui
// vira uma placa com o PNG de avenida/art/neon/telas (a primeira
// imagem do atributo Screens; na tela do jogo elas trocam), sem luz (brilha como o SurfaceGui com LightInfluence 0)
async function pictureLayer(list) {
	const loader = new THREE.TextureLoader();
	const basis = new THREE.Matrix4();
	for (const f of list) {
		const t = await loader.loadAsync(`/telas/${f.image}.png`);
		t.colorSpace = THREE.SRGBColorSpace;
		t.anisotropy = 8;
		const plane = new THREE.Mesh(new THREE.PlaneGeometry(f.w, f.h), new THREE.MeshBasicMaterial({ map: t, toneMapped: false }));
		const u = new THREE.Vector3(...f.u), v = new THREE.Vector3(...f.v);
		plane.quaternion.setFromRotationMatrix(basis.makeBasis(u, v, new THREE.Vector3().crossVectors(u, v)));
		plane.position.set(...f.c);
		plane.renderOrder = 2;
		if (f.of || f.shop) tied.push([plane, f.of, f.shop]);
		scene.add(plane);
	}
}

// As poças de luz dos postes (SurfaceGui com NightPool, builder/ruas.py), só de noite, e a dos faróis do Posto (always), sempre: a imagem de art/checker deitada no asfalto, sem
// luz do ambiente (LightInfluence 0) e tingida pela ImageColor3, com o alfa dela vezes o do ImageLabel
async function poolLayer(list) {
	const loader = new THREE.TextureLoader(), basis = new THREE.Matrix4(), mats = new Map();
	for (const f of list) {
		if (!NIGHT && !f.always) continue; // (always: os reflexos e as poças da Cidade Neon e os faróis do Posto ficam acesos de dia também)
		const key = `${f.image}|${f.color}|${f.alpha}`;
		if (!mats.has(key)) {
			const t = await loader.loadAsync(`/checker/${f.image}.png`);
			t.colorSpace = THREE.SRGBColorSpace;
			mats.set(key, new THREE.MeshBasicMaterial({ map: t, color: rgb(f.color), opacity: f.alpha, transparent: true, depthWrite: false, toneMapped: false }));
		}
		const plane = new THREE.Mesh(new THREE.PlaneGeometry(f.w, f.h), mats.get(key));
		const u = new THREE.Vector3(...f.u), v = new THREE.Vector3(...f.v);
		plane.quaternion.setFromRotationMatrix(basis.makeBasis(u, v, new THREE.Vector3().crossVectors(u, v)));
		if (f.turn) plane.rotateZ(-f.turn * Math.PI / 180);
		plane.position.set(...f.c);
		plane.renderOrder = 1 + (f.order || 0) * 0.1;
		scene.add(plane);
	}
}

// ---------------------------------------------------------------- vida no mapa (Task 24)

// No jogo, a tela de cada jogador (StarterPlayerScripts/WorldLife) cria isto; a prévia desenha uma foto parada, no instante
// LIFE_T s: os jatos do chafariz (as gotas como pontos e o fio d'água como um tubo, na mesma parábola do WorldLifeRules.Jet)
// e as gaivotas (as mesmas peças e as mesmas contas do GullPlan/Gull/GullWing).
const LIFE_T = 6.2;

// o arco do jato: os pontos (no mundo) da boca até onde cai (a forma não depende da gravidade)
function jetArc(j, n) {
	const vy = Math.sqrt(2 * j.rise);
	const T = vy + Math.sqrt(2 * (j.rise + j.drop));
	const out = [];
	for (let i = 0; i <= n; i++) {
		const t = (T * i) / n;
		const d = (j.reach * t) / T, y = vy * t - (t * t) / 2;
		out.push(new THREE.Vector3(j.p[0] + j.dir[0] * d, j.p[1] + y, j.p[2] + j.dir[1] * d));
	}
	return out;
}

function lifeJets(life) {
	const F = life.fountain;
	if (!F || !life.jets.length) return;
	const water = rgb3(F.Color);
	const drops = [];
	let seed = 1;
	const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
	for (const j of life.jets) {
		const st = F.Styles[j.style];
		if (!st) continue;
		const arc = jetArc(j, 48);
		// as gotas: espalhadas ao longo do arco (Rate x tempo de voo, como o ParticleEmitter vivo), um pouco tremidas
		const count = Math.max(6, Math.round(st.Rate * 1.4));
		for (let k = 0; k < count; k++) {
			const p = arc[Math.floor(rnd() * arc.length)];
			drops.push(p.x + (rnd() - 0.5) * 0.25, p.y + (rnd() - 0.5) * 0.25, p.z + (rnd() - 0.5) * 0.25);
		}
		if (st.Beam > 0) {
			const tube = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(arc), 40, st.Beam / 2, 6, false);
			const mesh = new THREE.Mesh(tube, new THREE.MeshStandardMaterial({ color: water, roughness: 0.15, metalness: 0,
				transparent: true, opacity: 0.6, depthWrite: false }));
			mesh.renderOrder = 2;
			scene.add(mesh);
		}
	}
	const geo = new THREE.BufferGeometry();
	geo.setAttribute('position', new THREE.Float32BufferAttribute(drops, 3));
	// a gota redonda (o ParticleEmitter do jogo usa a textura de brilho): um disco macio desenhado num canvas
	const c = document.createElement('canvas');
	c.width = c.height = 32;
	const ctx = c.getContext('2d');
	const grad = ctx.createRadialGradient(16, 16, 0, 16, 16, 16);
	grad.addColorStop(0, 'rgba(255,255,255,1)');
	grad.addColorStop(0.55, 'rgba(255,255,255,0.85)');
	grad.addColorStop(1, 'rgba(255,255,255,0)');
	ctx.fillStyle = grad;
	ctx.fillRect(0, 0, 32, 32);
	const pts = new THREE.Points(geo, new THREE.PointsMaterial({ color: water.clone().lerp(new THREE.Color(1, 1, 1), 0.6), size: 0.42,
		sizeAttenuation: true, map: new THREE.CanvasTexture(c), transparent: true, opacity: 0.95, depthWrite: false }));
	pts.renderOrder = 3;
	scene.add(pts);
}

// as contas do WorldLifeRules (GullPlan, Gull, GullWing), iguais
function gullPlan(i, n, G) {
	const frac = (k, off) => { const v = i * k + off; return v - Math.floor(v); };
	const lerp = (r, u) => r[0] + (r[1] - r[0]) * u;
	const f1 = frac(0.618034, 0.11), f2 = frac(0.414214, 0.3), f3 = frac(0.732051, 0.6);
	const r = lerp(G.Radius, f1), speed = lerp(G.Speed, f2), dir = i % 2 === 0 ? -1 : 1;
	const ca = (2 * Math.PI * (i - 1)) / Math.max(n, 1), cd = G.Spread * (0.45 + 0.55 * f3);
	const rad = THREE.MathUtils.degToRad;
	return { cx: cd * Math.cos(ca), cz: cd * Math.sin(ca), h0: (2 * f2 - 1) * G.Height, r, w: (dir * speed) / r, phase: 2 * Math.PI * f3,
		bob: G.Bob, bobPeriod: lerp(G.BobPeriod, f1), bank: rad(G.Bank), cycle: lerp(G.Cycle, f3), share: G.FlapShare, flap: rad(G.Flap),
		rate: G.FlapRate, glide: rad(G.Glide), tip: rad(G.Tip) };
}

function gullAt(t, p) {
	const a = p.phase + p.w * t, b = (2 * Math.PI) / p.bobPeriod;
	const pos = new THREE.Vector3(p.cx + p.r * Math.cos(a), p.h0 + p.bob * Math.sin(b * t + p.phase), p.cz + p.r * Math.sin(a));
	const vel = new THREE.Vector3(-p.r * p.w * Math.sin(a), p.bob * b * Math.cos(b * t + p.phase), p.r * p.w * Math.cos(a));
	const u = (((t + (p.phase / (2 * Math.PI)) * p.cycle) % p.cycle) + p.cycle) % p.cycle / p.cycle;
	let wing = p.glide, tip = p.tip;
	if (u < p.share) {
		const beat = Math.sin((Math.PI * u) / p.share) * Math.sin(2 * Math.PI * p.rate * t);
		wing = p.glide + p.flap * beat;
		tip = p.tip - 0.5 * p.flap * beat;
	}
	return { pos, vel, bank: p.w > 0 ? -p.bank : p.bank, wing, tip };
}

function lifeGulls(life) {
	const G = life.gull;
	if (!G || !life.gulls.length) return;
	const k = G.Size;
	const mat = (c) => new THREE.MeshStandardMaterial({ color: rgb3(c), roughness: 0.6, metalness: 0 });
	const white = mat([246, 246, 242]), gray = mat([204, 210, 220]), dark = mat([52, 56, 66]), beak = mat([255, 190, 40]);
	const box = (x, y, z, m) => new THREE.Mesh(new THREE.BoxGeometry(x * k, y * k, z * k), m);
	const M = (x, y, z) => new THREE.Matrix4().makeTranslation(x * k, y * k, z * k);
	const Rz = (a) => new THREE.Matrix4().makeRotationZ(a);
	life.gulls.forEach((spot, s) => {
		for (let i = 1; i <= spot.n; i++) {
			const g = gullAt(LIFE_T, gullPlan(s * spot.n + i, spot.n, G));
			const at = g.pos.add(new THREE.Vector3(...spot.pos));
			// CFrame.lookAt(at, at + vel) * CFrame.Angles(0, 0, bank): a frente (-Z) para onde voa
			const body = new THREE.Matrix4().lookAt(at, at.clone().add(g.vel), new THREE.Vector3(0, 1, 0)).setPosition(at).multiply(Rz(g.bank));
			const parts = [];
			// o corpo: a bola esticada (a SpecialMesh Sphere do jogo), a escala na matriz
			parts.push([new THREE.Mesh(new THREE.SphereGeometry(0.5, 16, 10), white),
				body.clone().multiply(new THREE.Matrix4().makeScale(0.75 * k, 0.7 * k, 2.3 * k))]);
			parts.push([new THREE.Mesh(new THREE.SphereGeometry(0.31 * k, 12, 8), white), body.clone().multiply(M(0, 0.22, -1.05))]);
			parts.push([box(0.14, 0.12, 0.5, beak), body.clone().multiply(M(0, 0.16, -1.5))]);
			parts.push([box(0.55, 0.08, 0.7, gray), body.clone().multiply(M(0, 0.05, 1.3))]);
			for (const sd of [-1, 1]) {
				const hinge = body.clone().multiply(M(sd * 0.3, 0.18, -0.15)).multiply(Rz(sd * g.wing));
				parts.push([box(2.0, 0.09, 0.85, gray), hinge.clone().multiply(M(sd * 1.0, 0, 0))]);
				parts.push([box(1.0, 0.08, 0.62, dark), hinge.clone().multiply(M(sd * 2.0, 0, 0)).multiply(Rz(sd * g.tip)).multiply(M(sd * 0.5, 0, 0))]);
			}
			for (const [mesh, m] of parts) {
				mesh.matrixAutoUpdate = false;
				mesh.matrix.copy(m);
				mesh.castShadow = true;
				scene.add(mesh);
			}
		}
	});
}

// os saltos do mar (Task 31): no jogo, a tela (WorldLife, Fish e Dolphin) faz um cardume saltar a cada 5 a 10 s e o golfinho
// a cada 30 a 60 s, num ponto sorteado; a foto parada POSA um cardume (School peixes, cada um de uma cor das Colors) e um
// golfinho no meio do salto, no ponto de cada peça de saltos mais perto do meio dela, indo para +X, com as mesmas contas
// (WorldLifeRules.Leap, School e LeapSurface) e os respingos de quando saíram da água
function leapAt(u, L) {
	const k = Math.min(Math.max(u, 0), 1), rise = L.Height + L.Depth;
	return [L.Length * k, -L.Depth + rise * 4 * k * (1 - k), Math.atan2(rise * 4 * (1 - 2 * k), L.Length)];
}

const LEAP_POSE = { Peixe: { cfg: 'Fish', u: 0.5 }, Golfinho: { cfg: 'Dolphin', u: 0.42 } };

async function lifeLeaps(life) {
	const drops = [];
	let seed = 7;
	const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
	const hex = (c, k = 1) => c.map((v) => Math.round(v * k).toString(16).padStart(2, '0')).join('').toUpperCase();
	const models = new Map();
	for (const leap of life.leaps || []) {
		const pose = LEAP_POSE[leap.model];
		const L = pose && (life.sea || {})[pose.cfg];
		if (!L || !leap.spots.length) continue;
		if (!models.has(leap.model)) models.set(leap.model, await loadModel(leap.model));
		const tpl = models.get(leap.model);
		if (!tpl) continue;
		const at = leap.spots.reduce((a, b) => (Math.hypot(b[0] - leap.pos[0], b[2] - leap.pos[2]) < Math.hypot(a[0] - leap.pos[0], a[2] - leap.pos[2]) ? b : a));
		const n = L.School || 1, rise = L.Height + L.Depth, uOut = (1 - Math.sqrt(1 - L.Depth / rise)) / 2;
		for (let k = 1; k <= n; k++) {
			const side = (k - (n + 1) / 2) * (L.Spread || 0), delay = (k - 1) * (L.Stagger || 0);
			const u = pose.u - delay / L.Time;
			const [along, up, pitch] = leapAt(u, L);
			const p = new THREE.Vector3(at[0] + along - L.Length / 2, at[1] + up, at[2] + side); // o lado (-dz, 0, dx) do rumo +X é +Z
			const fwd = new THREE.Vector3(Math.cos(pitch), Math.sin(pitch), 0);
			const body = tpl.clone(true);
			if (L.Colors) { // o Corpo de uma cor e a Barbatana um pouco mais escura, como a tela pinta cada peixe
				const c = L.Colors[(k - 1) % L.Colors.length];
				body.traverse((o) => {
					if (o.isMesh && o.name.startsWith('Corpo_')) o.material = modelMaterial(hex(c), 'Plastic');
					if (o.isMesh && o.name.startsWith('Barbatana_')) o.material = modelMaterial(hex(c, 0.82), 'Plastic');
				});
			}
			body.matrixAutoUpdate = false;
			body.matrix.copy(new THREE.Matrix4().lookAt(p, p.clone().add(fwd), new THREE.Vector3(0, 1, 0)).setPosition(p));
			body.traverse((o) => { if (o.isMesh) o.castShadow = true; });
			scene.add(body);
			// os respingos de quando saiu da água, ainda caindo
			const out = new THREE.Vector3(at[0] + L.Length * uOut - L.Length / 2, at[1], at[2] + side);
			for (let i = 0; i < (L.Splash || 8) * 2; i++) {
				const a = rnd() * Math.PI * 2, r = rnd() * L.Length * 0.12, h = rnd() * L.Length * 0.18;
				drops.push(out.x + Math.cos(a) * r, out.y + 0.1 + h, out.z + Math.sin(a) * r);
			}
		}
	}
	if (!drops.length) return;
	const geo = new THREE.BufferGeometry();
	geo.setAttribute('position', new THREE.Float32BufferAttribute(drops, 3));
	const c = document.createElement('canvas');
	c.width = c.height = 32;
	const ctx = c.getContext('2d');
	const grad = ctx.createRadialGradient(16, 16, 0, 16, 16, 16);
	grad.addColorStop(0, 'rgba(255,255,255,1)');
	grad.addColorStop(0.6, 'rgba(255,255,255,0.8)');
	grad.addColorStop(1, 'rgba(255,255,255,0)');
	ctx.fillStyle = grad;
	ctx.fillRect(0, 0, 32, 32);
	const pts = new THREE.Points(geo, new THREE.PointsMaterial({ color: 0xe1f5ff, size: 0.45, sizeAttenuation: true,
		map: new THREE.CanvasTexture(c), transparent: true, opacity: 0.95, depthWrite: false }));
	pts.renderOrder = 3;
	scene.add(pts);
}

// os pedestres das calçadas (Task 34, ?pedestres=<zona> do render.mjs --pedestres): no jogo, R15 de verdade só na tela de cada
// jogador; aqui um marcador em cada ponto onde começa um pedestre de quem está na zona (o WalkPlan.Spawn do export.py): a
// cápsula na cor da camisa, a faixa da calça embaixo e a cabeça na cor da pele com o cabelo, do tamanho do R15 (5,2 de altura),
// virada para onde ele anda; e as pistas (as peças Lane) como uma faixa fina no chão
function pedestrianLayer(ped, zone, lanes = true) {
	if (!ped || !ped.zones || !ped.zones[zone]) return;
	const stripe = new THREE.MeshBasicMaterial({ color: 0xfff3a0, transparent: true, opacity: 0.55, depthWrite: false });
	for (const [ax, ay, az, bx, by, bz] of lanes ? ped.lanes : []) {
		const len = Math.hypot(bx - ax, bz - az);
		const m = new THREE.Mesh(new THREE.BoxGeometry(len, 0.04, 0.35), stripe);
		m.position.set((ax + bx) / 2, Math.max(ay, by) + 0.03, (az + bz) / 2);
		m.rotation.y = Math.atan2(-(bz - az), bx - ax);
		m.renderOrder = 2;
		scene.add(m);
	}
	const mat = (c) => new THREE.MeshStandardMaterial({ color: new THREE.Color().setHex(c, THREE.SRGBColorSpace), roughness: 0.55, metalness: 0 });
	for (const w of ped.zones[zone]) {
		const g = new THREE.Group();
		const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.85, 2.3, 6, 16), mat(w.shirt));
		body.position.y = 2.0;
		const legs = new THREE.Mesh(new THREE.CylinderGeometry(0.8, 0.8, 1.5, 16), mat(w.pants));
		legs.position.y = 0.75;
		const head = new THREE.Mesh(new THREE.SphereGeometry(0.62, 16, 12), mat(w.skin));
		head.position.y = 4.45;
		const hair = new THREE.Mesh(new THREE.SphereGeometry(0.66, 16, 8, 0, Math.PI * 2, 0, Math.PI * 0.42), mat(w.hair));
		hair.position.y = 4.5;
		const nose = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.3, 0.35), mat(w.shirt)); // a frente (-Z), para onde anda
		nose.position.set(0, 3.0, -0.9);
		for (const m of [body, legs, head, hair, nose]) {
			m.castShadow = true;
			g.add(m);
		}
		g.position.set(w.x, w.y, w.z);
		g.rotation.y = w.yaw; // CFrame.Angles(0, yaw, 0): a frente -Z olha para onde anda
		scene.add(g);
	}
}

// os bichinhos (Task 35, ?bichos=<zona> do render.mjs --bichos): no jogo, a tela de cada jogador (StarterPlayerScripts/Critters)
// põe os modelos do Blender; aqui os mesmos FBX (Pombo, Caranguejo, Cachorro, Gato) onde o CritterRules do export.py diz, numa
// foto parada: os pombos bicando (o corpo inclinado pelo pitch em volta do quadril) e o 1º bando subindo com as asas abertas (as
// malhas AsaE_/AsaD_ giradas pelo wing em volta do Z da dobradiça), os caranguejos na areia, o jogador que espantou o bando (uma
// cápsula azul) e o cachorro ou o gato de cada pedestre de quem está na zona, com os pedestres (sem a faixa das pistas, se o
// --pedestres não foi pedido). Sem o FBX, o bicho não aparece.
async function critterLayer(cr, ped, zone, withLanes) {
	if (!cr) return;
	const models = {};
	for (const name of ['Pombo', 'Caranguejo', 'Cachorro', 'Gato']) {
		try {
			models[name] = await loadModel(name);
		} catch (e) {
			console.error(`modelo ${name}: ${e.message}`);
		}
	}
	const hat = cr.hats ? await loadModel('GorroNatal') : null; // o Natal (export.py --natal): o gorro do NatalScreenRules.Hats
	const hinge = cr.hinge || [0, 0, 0];
	const put = (b) => {
		const tpl = models[b.kind];
		if (!tpl) return;
		const inst = tpl.clone(true);
		if (b.wing) {
			// as asas: cada malha AsaD_/AsaE_ vai para um grupo na dobradiça (a da esquerda no espelho) e gira em volta do Z
			const wings = [];
			inst.traverse((o) => { if (o.isMesh && /^Asa[DE]_/.test(o.name)) wings.push(o); });
			inst.updateMatrixWorld(true);
			for (const o of wings) {
				const side = o.name.startsWith('AsaD_') ? 1 : -1;
				const pivot = new THREE.Group();
				pivot.position.set(side * hinge[0], hinge[1], hinge[2]);
				inst.add(pivot);
				pivot.updateMatrixWorld(true);
				pivot.attach(o);
				pivot.rotation.z = side * b.wing;
			}
		}
		// CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0) * quadril * CFrame.Angles(pitch, 0, 0) * quadril⁻¹ (o Critters)
		const outer = new THREE.Group();
		outer.position.set(b.x, b.y, b.z);
		outer.rotation.y = b.yaw;
		const hip = new THREE.Group();
		hip.position.set(0, 0.3, 0);
		hip.rotation.x = b.pitch || 0;
		inst.position.set(0, -0.3, 0);
		hip.add(inst);
		const wear = hat && cr.hats[b.kind];
		if (wear) {
			const h = hat.clone(true);
			h.position.set(wear.at[0], wear.at[1] - 0.3, wear.at[2]);
			h.rotation.x = THREE.MathUtils.degToRad(wear.tilt);
			h.scale.setScalar(wear.scale);
			hip.add(h);
		}
		outer.add(hip);
		scene.add(outer);
	};
	for (const b of cr.bodies || []) put(b);
	for (const p of cr.players || []) {
		const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.9, 3.2, 6, 16), new THREE.MeshStandardMaterial({ color: 0x3c82ff, roughness: 0.5 }));
		m.position.set(p.x, p.y + 2.5, p.z);
		m.castShadow = true;
		scene.add(m);
	}
	if (zone === null) return;
	for (const b of (cr.pets || {})[zone] || []) put({ ...b, pitch: 0, wing: 0 });
	pedestrianLayer(ped, zone, withLanes);
}

// o clima da zona da câmera (Task 30, ?clima=1 do render.mjs --clima): no jogo, partículas que seguem a câmera (StarterPlayerScripts/
// Weather); aqui uma foto parada: pontos soltos na caixa em volta da câmera (DATA.weather.box, a mesma do Config.Weather), tantos
// quanto o ParticleEmitter tem vivos (taxa x vida média), na cor e no tamanho do efeito. Zona sem clima (ou sem zona): nada.
let weatherPoints = null;
function weatherLayer(v) {
	if (weatherPoints) {
		scene.remove(weatherPoints);
		weatherPoints.geometry.dispose();
		weatherPoints = null;
	}
	const W = DATA.weather;
	const dark = NIGHT && W?.nights ? W.nights[String(v.zone ?? 0)] : null; // de noite, o efeito da noite (os vagalumes) no lugar do da zona
	const fx = dark || (W ? W.zones[String(v.zone ?? 0)] : null);
	if (!fx) return;
	const box = fx.box || W.box;
	const count = Math.round(fx.rate * (fx.life[0] + fx.life[1]) / 2);
	const pos = [];
	let seed = 7;
	const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
	const c = v.pos;
	for (let k = 0; k < count; k++) {
		pos.push(c.x + (rnd() - 0.5) * box[0], (fx.floor ?? c.y + fx.drop) + (rnd() - 0.5) * box[1], c.z + (rnd() - 0.5) * box[2]);
	}
	const geo = new THREE.BufferGeometry();
	geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
	const cv = document.createElement('canvas');
	cv.width = cv.height = 32;
	const ctx = cv.getContext('2d');
	const grad = ctx.createRadialGradient(16, 16, 0, 16, 16, 16);
	grad.addColorStop(0, 'rgba(255,255,255,1)');
	grad.addColorStop(0.6, 'rgba(255,255,255,0.9)');
	grad.addColorStop(1, 'rgba(255,255,255,0)');
	ctx.fillStyle = grad;
	ctx.fillRect(0, 0, 32, 32);
	// o ponto é do tamanho médio da partícula (um pouco maior: um ponto de 0,3 stud some numa foto de 1280 px)
	weatherPoints = new THREE.Points(geo, new THREE.PointsMaterial({ color: new THREE.Color().setHex(fx.color, THREE.SRGBColorSpace),
		size: ((fx.size[0] + fx.size[1]) / 2) * 2.2, sizeAttenuation: true, map: new THREE.CanvasTexture(cv), transparent: true,
		opacity: 0.95, depthWrite: false }));
	if (dark) Object.assign(weatherPoints.material, { blending: THREE.AdditiveBlending, toneMapped: false, fog: false });
	weatherPoints.renderOrder = 4;
	scene.add(weatherPoints);
}

// o farol do alarme em cima da peça Alarm de cada loja de ?alarme=, como o Siren do FX.luau monta com gráficos bons: a cúpula
// (cilindro em pé e meia bola, Neon vermelho meio transparente), o espelho dentro dela (girado ALARM_TURN graus, parado na foto) e
// os dois fachos (Beam: abrem de 0,6 da cúpula até ShaftWidth em Shaft studs, sumindo na ponta); as luzes vêm no setLighting
const alarmBeacons = []; // { c: o meio da cúpula, yaw (rad) }
function alarmLayer(A) {
	const S = A.siren;
	if (!S) return;
	const red = rgb3(S.Color);
	const neon = (color, alpha) => {
		const m = material('Neon', alpha);
		m.color.copy(color).multiplyScalar(1.5);
		return m;
	};
	for (const id of ALARMED) {
		const shop = A.shops[id];
		if (!shop || !shop.alarm) continue;
		const { pos, size } = shop.alarm;
		const d = Math.min(size[0], size[2]) * 0.8;
		const h = d * 0.7;
		const c = new THREE.Vector3(pos[0], pos[1] + size[1] / 2 + h / 2, pos[2]);
		const lens = new THREE.Mesh(new THREE.CylinderGeometry(d / 2, d / 2, h, 32), neon(red, 0.4));
		lens.position.copy(c);
		const dome = new THREE.Mesh(new THREE.SphereGeometry(d / 2, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), neon(red, 0.4));
		dome.position.copy(c).add(new THREE.Vector3(0, h / 2, 0));
		const yaw = (ALARM_TURN * Math.PI) / 180;
		const spin = new THREE.Group();
		spin.position.copy(c);
		spin.rotation.y = yaw;
		spin.add(new THREE.Mesh(new THREE.BoxGeometry(d * 0.75, h * 0.85, 0.12), neon(rgb3([255, 236, 214]), 0)));
		for (const dir of [-1, 1]) {
			const wide = S.ShaftWidth / 2, thin = (d * 0.6) / 2;
			const geo = new THREE.CylinderGeometry(dir > 0 ? wide : thin, dir > 0 ? thin : wide, S.Shaft, 24, 8, true);
			geo.rotateX(Math.PI / 2); // o eixo do cilindro (Y) vira o Z do espelho; o lado largo na ponta
			geo.translate(0, 0, (dir * S.Shaft) / 2);
			const p = geo.attributes.position;
			const colors = new Float32Array(p.count * 4);
			for (let i = 0; i < p.count; i++) {
				const t = Math.min(1, Math.abs(p.getZ(i)) / S.Shaft); // 0 no espelho, 1 na ponta
				colors.set([red.r, red.g, red.b, 0.65 * (1 - t)], i * 4);
			}
			geo.setAttribute('color', new THREE.BufferAttribute(colors, 4));
			const m = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide,
				blending: THREE.AdditiveBlending, fog: false });
			m.userData.neon = true;
			const beam = new THREE.Mesh(geo, m);
			beam.renderOrder = 3;
			spin.add(beam);
		}
		for (const o of [lens, dome]) o.renderOrder = 2;
		scene.add(lens, dome, spin);
		alarmBeacons.push({ c, yaw });
	}
}

// o giroflex da viatura (parte C, Task 3), como o Siren do WorldLife.luau na tela: o aceso ganha um halo (bola de neon aditiva) e uma
// PointLight da cor dele; o apagado, uma capa escura (plástico escuro). O Config.Police.Post.Light vira o alcance da luz.
function sirenLayer(list) {
	for (const g of list) {
		const c = new THREE.Vector3(...g.pos);
		if (g.which === SIREN_LIT) {
			const col = rgb(g.color);
			const halo = new THREE.Mesh(new THREE.SphereGeometry(g.size[0] * 2.6, 24, 12),
				new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.45, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
			halo.position.copy(c);
			halo.renderOrder = 3;
			const core = new THREE.Mesh(new THREE.BoxGeometry(...g.size.map((v) => v * 1.04)), new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(1.4), fog: false }));
			core.position.copy(c);
			scene.add(halo, core);
			sirenLights.push([...g.pos, g.color, 6, 2.5]);
		} else {
			const cover = new THREE.Mesh(new THREE.BoxGeometry(...g.size.map((v) => v * 1.04)), material('SmoothPlastic', 0));
			cover.material.color.copy(rgb(g.color)).multiplyScalar(0.12);
			cover.position.copy(c);
			scene.add(cover);
		}
	}
}

// o segurar E com cara de filme (parte D, Task 8) POSADO, como o RobberyFX da tela monta no instante ROB_PROGRESS do segurar:
//   • ?caixa=<Id>: o modelo Caixa do Blender no lugar do Register (como o Shops.dressRegister: a largura do Register, a base na base
//     dele, a frente para a avenida), a gaveta aberta (as malhas Gaveta_ para a frente DrawerOut vezes a escala), um boneco de
//     blocos na frente do balcão com os braços na pose do RobberyRules.ArmPose (a mão direita no fundo da gaveta), as notas no
//     meio do voo da gaveta para a mão (Bills, no arco do FX.Notas) e o anel em volta (RingRadius vezes a escala, girado,
//     ROB_PROGRESS aceso);
//     Com ?progresso=0 (o HeldBy em 0: ninguém segurando), só o modelo, com a gaveta fechada (a volta de tudo);
//   • ?anel=<Id>:<lugar>: o anel em volta do item daquele lugar, na cor da raridade (Config.Loot.Glow).
const COUNTER = 3.05 / 4; // a altura do balcão embaixo do Register, por stud de largura dele (shops.py: 4 de largura em y0 + 3,05)
const ROB_CYCLE = 0.2; // o ponto do ciclo dos braços na foto (RobberyRules.ArmPose: a direita quase no fundo)
function robberyRing(R, center, color, scale) {
	const C = R.config, K = C.Holding;
	const n = K.Segments, r = C.RobberyFX.RingRadius * scale;
	const arc = (2 * Math.PI * r) / n;
	const lit = Math.floor(ROB_PROGRESS * n + 1e-9);
	const on = material('Neon', 0);
	on.color.copy(rgb3(color)).multiplyScalar(1.5);
	const off = material('SmoothPlastic', K.Dim);
	off.color.copy(rgb3(K.DimColor));
	const geo = new THREE.BoxGeometry(K.Thick, K.Tall, arc * 0.7);
	const spin = 0.7; // o anel gira: um ângulo qualquer na foto
	for (let i = 0; i < n; i++) {
		const a = -(i * 2 * Math.PI) / n + spin; // como o RobberyFX: CFrame.Angles(0, -(i - 1) * 2pi / n, 0) * CFrame.new(r, 0, 0)
		const m = new THREE.Mesh(geo, i < lit ? on : off);
		m.position.set(center.x + Math.cos(a) * r, center.y, center.z - Math.sin(a) * r);
		m.rotation.y = a;
		if (i >= lit) m.renderOrder = 1;
		scene.add(m);
	}
}

// boneco de blocos (proporções do R15: os pés no chão, ombros a 4,5, braços de 2,2) virado para `facing`, com os ombros girados
// para a frente (CFrame.Angles(a, 0, 0), como o Motor6D.Transform do RobberyFX); devolve a ponta da mão direita no mundo
function robberFigure(feet, facing, right, left) {
	const g = new THREE.Group();
	const paint = (rgb) => {
		const m = material('SmoothPlastic', 0);
		m.color.copy(rgb3(rgb));
		return m;
	};
	const shirt = paint([40, 44, 56]), pants = paint([61, 139, 255]), skin = paint([255, 204, 153]), mask = paint([20, 22, 28]);
	const box = (w, h, d, mat, x, y, z, parent = g) => {
		const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
		m.position.set(x, y, z);
		m.castShadow = true;
		parent.add(m);
		return m;
	};
	box(0.9, 2, 0.9, pants, -0.5, 1, 0);
	box(0.9, 2, 0.9, pants, 0.5, 1, 0);
	box(2, 2.6, 1, shirt, 0, 3.3, 0);
	box(1.2, 1.2, 1.2, skin, 0, 5.2, 0);
	box(1.25, 0.5, 1.25, mask, 0, 5.35, 0); // a touca de assaltante
	let hand = null;
	for (const [x, a, isRight] of [[1.5, right, true], [-1.5, left, false]]) {
		const shoulder = new THREE.Group();
		shoulder.position.set(x, 4.5, 0);
		shoulder.rotation.x = a;
		g.add(shoulder);
		box(0.9, 2.2, 0.9, shirt, 0, -1.1, 0, shoulder);
		box(0.9, 0.4, 0.9, skin, 0, -2.2, 0, shoulder);
		if (isRight) hand = shoulder;
	}
	g.position.copy(feet);
	g.rotation.y = Math.atan2(-facing.x, -facing.z);
	scene.add(g);
	g.updateMatrixWorld(true);
	return hand.localToWorld(new THREE.Vector3(0, -2.2, 0));
}

// os policiais (parte C, Task 4), POSADOS com o boneco de blocos (a prévia não tem NPC andando): ?policia=<zona>[:c][,<zona>...] põe os
// policiais da zona (Config.Police.PerZone) no posto, um a 3 studs do outro ao longo da pista (como o Game/Police). Sem o ":c", na
// patrulha (andando, o cassetete na mão); com ":c", o primeiro correndo atrás de um carregador (o malote no ombro) 14 studs à
// frente, com o contorno vermelho que a tela do jogo põe em quem persegue (Highlights, IsGuard + Chasing) e o dourado em quem carrega.
const POLICE_PER_ZONE = { 2: 1, 3: 2, 4: 2, 5: 2 };
function blockFigure(feet, facing, look) {
	const g = new THREE.Group();
	const paint = (rgb) => {
		const m = material('SmoothPlastic', 0);
		m.color.copy(rgb3(rgb));
		return m;
	};
	const hull = look.outline ? new THREE.MeshBasicMaterial({ color: rgb3(look.outline), side: THREE.BackSide, fog: false }) : null;
	const box = (w, h, d, mat, x, y, z, parent = g) => {
		const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
		m.position.set(x, y, z);
		m.castShadow = true;
		parent.add(m);
		if (hull) { // o contorno: a mesma caixa um pouco maior, só o avesso
			const o = new THREE.Mesh(new THREE.BoxGeometry(w + 0.34, h + 0.34, d + 0.34), hull);
			o.position.set(x, y, z);
			parent.add(o);
		}
		return m;
	};
	const shirt = paint(look.shirt), pants = paint(look.pants), skin = paint([255, 204, 153]), cap = paint(look.cap);
	const swing = look.run ? 0.9 : 0.45; // quanto os braços e as pernas balançam (rad)
	for (const [x, a] of [[-0.5, swing], [0.5, -swing]]) {
		const hip = new THREE.Group();
		hip.position.set(x, 2, 0);
		hip.rotation.x = a;
		g.add(hip);
		box(0.9, 2, 0.9, pants, 0, -1, 0, hip);
	}
	box(2, 2.6, 1, shirt, 0, 3.3, 0);
	box(1.2, 1.2, 1.2, skin, 0, 5.2, 0);
	box(1.3, 0.35, 1.3, cap, 0, 5.75, 0);
	if (look.visor) box(1.3, 0.12, 0.6, cap, 0, 5.62, -0.8);
	for (const [x, a] of [[1.5, -swing], [-1.5, swing]]) {
		const shoulder = new THREE.Group();
		shoulder.position.set(x, 4.5, 0);
		shoulder.rotation.x = a;
		g.add(shoulder);
		box(0.9, 2.2, 0.9, shirt, 0, -1.1, 0, shoulder);
		box(0.9, 0.4, 0.9, skin, 0, -2.2, 0, shoulder);
		if (x > 0 && look.baton) box(0.28, 0.28, 2.2, paint([20, 22, 28]), 0, -2.2, -1.0, shoulder); // o cassetete
	}
	if (look.bag) box(1.5, 1.5, 0.9, paint([226, 172, 46]), 0, 3.6, 0.95); // o malote nas costas
	g.position.copy(feet);
	g.rotation.y = Math.atan2(-facing.x, -facing.z);
	scene.add(g);
	return g;
}
function policeLayer(posts, lanes, spec) {
	for (const part of spec.split(',').filter(Boolean)) {
		const [zone, mode] = part.split(':');
		const post = (posts || {})[zone];
		if (!post) {
			console.error(`policia: a zona ${zone} não tem posto policial`);
			continue;
		}
		const feet = new THREE.Vector3(post.pos[0], post.pos[1] - post.size[1] / 2, post.pos[2]);
		// a pista do posto (a mais perto): o policial anda no sentido dela
		let dir = new THREE.Vector3(1, 0, 0), best = 1e9;
		for (const l of lanes || []) {
			if (String(l[6]) !== zone) continue;
			const a = new THREE.Vector3(l[0], 0, l[2]), b = new THREE.Vector3(l[3], 0, l[5]);
			const ab = b.clone().sub(a);
			const t = Math.min(1, Math.max(0, feet.clone().setY(0).sub(a).dot(ab) / ab.lengthSq()));
			const d = a.clone().addScaledVector(ab, t).distanceTo(feet.clone().setY(0));
			if (d < best) { best = d; dir = ab.normalize(); }
		}
		const chase = mode === 'c';
		const blue = { shirt: [28, 52, 120], pants: [20, 28, 56], cap: [18, 30, 70], visor: true, baton: true };
		for (let n = 0; n < (POLICE_PER_ZONE[zone] || 1); n++) {
			if (chase && n > 0) break; // na perseguição, só o primeiro (o outro fica na patrulha)
			const at = feet.clone().addScaledVector(dir, 3 * n);
			blockFigure(at, dir, chase ? { ...blue, run: true, outline: [255, 40, 40] } : blue);
		}
		if (chase) { // o carregador: de costas para o policial, fugindo, com o contorno dourado de quem carrega
			const runner = feet.clone().addScaledVector(dir, 14);
			blockFigure(runner, dir, { shirt: [40, 44, 56], pants: [61, 139, 255], cap: [20, 22, 28], run: true, bag: true, outline: [255, 200, 61] });
		}
	}
}

async function robberyLayer(R) {
	const C = R.config;
	if (!C) return;
	const caixa = ROBBED.size ? await loadModel('Caixa') : null;
	let seed = 11;
	const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
	for (const id of ROBBED) {
		const reg = (R.shops[id] || {}).register;
		if (!reg) {
			console.error(`caixa: a loja ${id} não tem Register`);
			continue;
		}
		// a frente do caixa: para a avenida (z = 0), como a placa da loja que o Shops.dressRegister segue
		const look = new THREE.Vector3(0, 0, -Math.sign(reg.pos[2]));
		const base = new THREE.Vector3(reg.pos[0], reg.pos[1] - reg.size[1] / 2, reg.pos[2]);
		let drawer = base.clone().add(new THREE.Vector3(0, 0.5, 0)).addScaledVector(look, reg.size[2] / 2 + C.RobberyFX.DrawerOut);
		let k = 1; // a escala do clone (o atributo Scale do Caixa3D)
		if (caixa) {
			const inst = caixa.clone(true);
			const box = modelBox(inst);
			k = Math.max(reg.size[0], reg.size[2]) / Math.max(...box.size);
			inst.scale.setScalar(k);
			inst.rotation.y = Math.atan2(-look.x, -look.z);
			const center = new THREE.Vector3(...box.min).add(new THREE.Vector3(...box.max)).multiplyScalar(0.5 * k).applyEuler(inst.rotation);
			inst.position.copy(base).add(new THREE.Vector3(0, (k * box.size[1]) / 2, 0)).sub(center);
			scene.add(inst);
			inst.updateMatrixWorld(true);
			if (ROB_PROGRESS <= 0) continue; // ninguém segurando: a gaveta fechada, sem boneco, notas nem anel
			// a gaveta aberta: cada malha Gaveta_ anda DrawerOut x a escala para a frente (o slide_axes da Caixa: -Z do modelo)
			const out = look.clone().multiplyScalar(C.RobberyFX.DrawerOut * k);
			const meshes = [];
			inst.traverse((o) => { if (o.isMesh && o.name.startsWith('Gaveta_')) meshes.push(o); });
			for (const o of meshes) o.position.copy(o.parent.worldToLocal(o.getWorldPosition(new THREE.Vector3()).add(out)));
			inst.updateMatrixWorld(true);
			const open = new THREE.Box3();
			for (const o of meshes) open.expandByObject(o);
			if (!open.isEmpty()) drawer = open.getCenter(new THREE.Vector3());
		} else if (ROB_PROGRESS <= 0) {
			continue;
		}
		// o boneco: na frente do balcão, de frente para o caixa, a mão direita no fundo da gaveta
		const right = C.RobberyFX.Reach * Math.sin(Math.PI * Math.min(1, ROB_CYCLE * 2)) ** 2;
		const feet = base.clone().setY(base.y - COUNTER * Math.max(reg.size[0], reg.size[2])).addScaledVector(look, reg.size[2] / 2 + 3.4);
		const hand = robberFigure(feet, look.clone().negate(), right, 0);
		// as notas no meio do voo (o arco do FX.Notas: da gaveta à mão, subindo Arc no meio)
		const N = C.Notas;
		const billMat = material('SmoothPlastic', 0);
		billMat.color.copy(rgb3(C.Bills));
		const billGeo = new THREE.BoxGeometry(...N.Size);
		const n = C.RobberyFX.Bills;
		for (let i = 0; i < n; i++) {
			const u = (i + 0.5) / n;
			const from = drawer.clone().add(new THREE.Vector3((rnd() - 0.5) * N.Size[0], 0, (rnd() - 0.5) * N.Size[0]));
			const mid = from.clone().add(hand).multiplyScalar(0.5).add(new THREE.Vector3(0, N.Arc, 0));
			const p = from.clone().multiplyScalar((1 - u) * (1 - u)).addScaledVector(mid, 2 * u * (1 - u)).addScaledVector(hand, u * u);
			const bill = new THREE.Mesh(billGeo, billMat);
			bill.position.copy(p);
			bill.rotation.set(rnd() * 6 * u, rnd() * 6 * u, rnd() * 6 * u);
			bill.castShadow = true;
			scene.add(bill);
		}
		robberyRing(R, base.clone().add(new THREE.Vector3(0, C.Holding.Lift, 0)), C.Gold, k);
	}
	for (const pick of RINGED) {
		const [id, slot] = pick.split(':');
		const spot = ((R.shops[id] || {}).loot || []).find((l) => String(l.slot) === slot);
		if (!spot) {
			console.error(`anel: a loja ${id} não tem o lugar ${slot}`);
			continue;
		}
		const p = new THREE.Vector3(...spot.pos);
		robberyRing(R, p.add(new THREE.Vector3(0, C.Holding.Lift, 0)), C.Glow[spot.rarity] || C.Gold, 1);
	}
}

async function load() {
	const params = new URLSearchParams(location.search);
	DATA = await (await fetch(params.get('scene') || '/scene.json')).json();
	// a loja FECHADA, posada (parte D, Task 1; ?fechada=Pastelaria,...): a placa da porta e a luz vermelha acesas como o servidor
	// acende quando a loja fica sem estoque (o export.py guarda a placa acesa em closed; no lugar ela fica apagada)
	for (const id of (params.get('fechada') || '').split(',').filter(Boolean)) {
		const c = (DATA.closed || {})[id];
		if (!c) {
			console.error(`fechada: a loja ${id} não tem a placa FechadoSign`);
			continue;
		}
		DATA.parts.push(...c.parts);
		DATA.texts.push(...c.texts);
		DATA.lights.push(...c.lights);
	}
	const hidden = await placeSwaps(DATA.swaps || [], standing); // as peças em blocos de uma âncora com modelo carregado somem
	puffLayer(DATA.puffs);
	// ?caixa= (Task 8, posado): o Register e a RegisterScreen somem, como o Shops.dressRegister faz quando põe o modelo Caixa
	const robbedParts = new Set();
	for (const id of ROBBED) for (const i of ((DATA.robbery || {}).shops || {})[id]?.hide || []) robbedParts.add(i);
	const groups = new Map();
	const glowing = new Set(NIGHT ? DATA.glows || [] : []);
	for (const [index, part] of DATA.parts.entries()) {
		let p = part;
		if (p[20] && hidden.has(p[20])) continue;
		if (robbedParts.has(index)) continue;
		if (glowing.has(index)) { // a janela em blocos acende à noite (uma em cada cinco fica apagada)
			const look = windowLook(p[1], p[2], p[3]);
			if (look) p = [...p.slice(0, 16), parseInt(look, 16), 'Neon', 0, 0, ...p.slice(20)];
		}
		const [shape, , , , , , , , , , , , , , , , , mat, tr, cast] = p;
		const t = Math.round(tr * 20) / 20;
		const key = `${shape}|${mat}|${t}|${cast}|${(GRAPHICS !== null && (DATA.loose || {})[index]) || ''}`;
		if (!groups.has(key)) groups.set(key, []);
		groups.get(key).push(p);
	}
	const m4 = new THREE.Matrix4();
	const col = new THREE.Color();
	for (const [key, list] of groups) {
		const [shape, mat, t, cast, shop] = key.split('|');
		const im = new THREE.InstancedMesh(GEO[shape], material(mat, Number(t)), list.length);
		list.forEach((p, i) => {
			const [, x, y, z, r0, r1, r2, r3, r4, r5, r6, r7, r8] = p;
			let [sx, sy, sz] = [p[13], p[14], p[15]];
			if (shape === '0') sx = sy = sz = Math.min(sx, sy, sz);
			if (shape === '2') sy = sz = Math.min(sy, sz);
			m4.set(r0 * sx, r1 * sy, r2 * sz, x, r3 * sx, r4 * sy, r5 * sz, y, r6 * sx, r7 * sy, r8 * sz, z, 0, 0, 0, 1);
			im.setMatrixAt(i, m4);
			im.setColorAt(i, col.setHex(p[16], THREE.SRGBColorSpace));
		});
		im.castShadow = cast === '1' && mat !== 'Glass' && Number(t) < 0.5;
		im.receiveShadow = mat !== 'Neon';
		im.computeBoundingSphere();
		if (Number(t) > 0) im.renderOrder = 1;
		if (shop) tied.push([im, null, shop]);
		scene.add(im);
	}
	if (DATA.texts.some((t) => t.hand)) {
		try {
			document.fonts.add(await new FontFace('Mao', 'url(/mao.ttf)').load()); // sem o arquivo, a letra de sempre
		} catch { /* a letra de sempre */ }
	}
	await loadFaces(DATA.texts);
	await loadPictures(DATA.texts);
	for (const t of DATA.texts) {
		if (!(t.text || t.img || t.bg !== undefined)) continue;
		const mesh = textMesh(t);
		if (t.of || t.shop) tied.push([mesh, t.of, t.shop]);
		scene.add(mesh);
	}
	if (DATA.terrain) for (const mesh of terrainMeshes(DATA.terrain)) scene.add(mesh);
	await loadSkyTextures();
	await checkerLayer(DATA.checker || []);
	await textureLayer(DATA.textures || []);
	await pictureLayer(DATA.pictures || []);
	await poolLayer(DATA.pools || []);
	await loadNightSky();
	if (DATA.life) {
		lifeJets(DATA.life);
		lifeGulls(DATA.life);
		await lifeLeaps(DATA.life);
	}
	if (ALARMED.size && DATA.alarms) alarmLayer(DATA.alarms);
	if (SIREN_LIT && DATA.sirens) sirenLayer(DATA.sirens);
	if (params.has('policia')) policeLayer(DATA.posts, (DATA.pedestrians || {}).lanes, params.get('policia'));
	if ((ROBBED.size || RINGED.length) && DATA.robbery) await robberyLayer(DATA.robbery);
	if (params.has('bichos')) await critterLayer(DATA.critters, DATA.pedestrians, params.get('bichos') || '1', params.has('pedestres'));
	if (params.has('pedestres') && params.get('pedestres') !== params.get('bichos')) pedestrianLayer(DATA.pedestrians, params.get('pedestres') || '1');

	// bloom seletivo: só o Neon brilha (no Roblox o Threshold 1,6 deixa de fora o plástico iluminado pelo sol)
	const renderPass = new RenderPass(scene, camera);
	bloomComposer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }));
	bloomComposer.renderToScreen = false;
	bloomComposer.addPass(renderPass);
	// limiar 0,15 (luminância linear): neon escuro (as janelas acesas) não brilha, como no Roblox com o Threshold 1,6
	bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.8, 0.5, 0.15);
	bloomComposer.addPass(bloom);
	const mix = new ShaderPass(new THREE.ShaderMaterial({
		uniforms: { baseTexture: { value: null }, bloomTexture: { value: bloomComposer.renderTarget2.texture } },
		vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
		fragmentShader: 'uniform sampler2D baseTexture; uniform sampler2D bloomTexture; varying vec2 vUv; void main() { gl_FragColor = texture2D(baseTexture, vUv) + texture2D(bloomTexture, vUv); }',
	}), 'baseTexture');
	mix.needsSwap = true;
	composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }));
	composer.addPass(renderPass);
	composer.addPass(mix);
	composer.addPass(new OutputPass());
}

function renderFrame() {
	if (ACTORS) { // sem o brilho em volta: o compositor não guarda a transparência
		if (!film.frames.length) { // com câmeras em vez de filme: a cena inteira do json, sem o céu, em fundo transparente
			sky.visible = nightSky.visible = false;
			for (const e of [document.body, document.documentElement, document.getElementById('wrap')]) e.style.background = 'transparent';
			document.getElementById('tint').style.display = 'none';
		}
		renderer.setRenderTarget(null);
		renderer.render(scene, camera);
		return;
	}
	const saved = [], smoke = [];
	scene.traverse((o) => {
		if (o.isSprite && o.visible && !o.material.userData.neon) { // a fumaça não tapa o brilho de trás com um quadrado preto
			o.visible = false;
			smoke.push(o);
		} else if (o.material && !o.material.userData.neon) {
			saved.push([o, o.material]);
			o.material = dark;
		}
	});
	const bg = scene.background;
	scene.background = null;
	bloomComposer.render();
	for (const [o, mat] of saved) o.material = mat;
	for (const o of smoke) o.visible = true;
	scene.background = bg;
	composer.render();
}

// ---------------------------------------------------------------- câmeras

function views() {
	const mk = DATA.marks;
	const extra = {};
	const V = (x, y, z) => new THREE.Vector3(x, y, z);
	const out = {};
	const plot = (i) => mk.plots.find((p) => p.name === `Plot${i}`);
	const base = (i, along, side, up) => {
		const p = plot(i);
		const f = V(...p.front);
		const tan = V(f.z, 0, -f.x);
		return V(...p.pos).addScaledVector(f, along).addScaledVector(tan, side).setY(up);
	};
	// quem nasce no terreno 1 (o Barraco sem cerca na prévia), olhando a praça e o arco (no terreno 4, com muro, a
	// câmera só via o portão)
	out.spawn = { pos: base(1, 20, 0, 5), target: V(60, 11, 0) };
	out.praca = { pos: V(15, 6, 40), target: V(-24, 4, -22) };
	// dos caminhos perto da praça, olhando a meia-lua das bases (os terrenos 4, 5 e 6)
	out.bases = { pos: V(-48, 7, 14), target: V(-150, 2, -40) };
	// o terreno 4 de perto (export.py monta o Sobrado com muro, farm 10 e 4 pistões): porta, travas e varanda
	out.base_perto = { pos: base(4, 9, 6, 4.6), target: base(4, -2.5, -1.5, 3.2) };
	for (const z of mk.zones) {
		if (z.n > 5) continue;
		const shop = Object.values(mk.shops).find((s) => s[0] > z.x0 && s[0] < z.x1);
		const s = Math.sign(shop[2]);
		// do meio da zona, olhando a fachada do estabelecimento na diagonal (a pista segue ao fundo)
		out[`zona${z.n}`] = { pos: V(z.x0 + 72, 5, -s * 8), target: V(shop[0] + 24, 6, s * 26), zone: z.n };
	}
	// a praia: de cima da água (do lado sem a loja), olhando a areia e a roda-gigante
	const beach = mk.zones.find((q) => q.n === 2);
	const kiosk = Object.values(mk.shops).find((s) => s[0] > beach.x0 && s[0] < beach.x1);
	const bs = -Math.sign(kiosk[2]);
	out.praia = { pos: V(beach.x0 + 132, 9, bs * 108), target: V(beach.x0 + 66, 15, bs * 52), zone: 2 };
	// Task 25: a vida na calçada, o posto com a cobertura e a placa alta, a rua de neon e o Bairro Nobre
	const zx = (n) => mk.zones.find((q) => q.n === n).x0;
	out.calcada = { pos: V(zx(1) + 50, 5.5, -20.2), target: V(zx(1) + 140, 3.5, -25), zone: 1 };
	const posto = mk.shops.Posto;
	out.deserto = { pos: V(posto[0] - 112, 7, -Math.sign(posto[2]) * 8), target: V(posto[0] - 45, 10, posto[2] - 6), zone: 3 };
	out.neon_rua = { pos: V(zx(4) + 6, 5, 5), target: V(zx(4) + 190, 13, -2), zone: 4 };
	const joia = mk.shops.Joalheria;
	out.nobre = { pos: V(zx(5) + 40, 7, Math.sign(joia[2]) * 21), target: V(zx(5) + 118, 9, -Math.sign(joia[2]) * 50), zone: 5 };
	const bx = mk.barrier[0];
	out.obras = { pos: V(bx - 95, 5, -8), target: V(bx + 160, 24, 0), zone: 5 };
	out.aereo = { pos: V(-250, 230, -160), target: V(420, 0, 30), aerial: true };
	// os marcos de cada zona em fila, de meia altura, da boca da avenida
	out.marcos = { pos: V(zx(1) - 20, 42, -95), target: V(zx(4), 18, 20), aerial: true };
	// câmeras extras (não entram na lista padrão): a fachada de cada estabelecimento de perto
	const K = 2; // as lojas são 2 vezes maiores que o desenho antigo (shops.py, scale = S·S2): as câmeras se afastam junto
	for (const [id, r] of Object.entries(mk.shops)) {
		const s = Math.sign(r[2]);
		const z = mk.zones.find((q) => r[0] > q.x0 && r[0] < q.x1);
		extra[`loja_${id}`] = { pos: V(r[0] - 26 * K, 6 * K, -s * 6 * K), target: V(r[0] + 2 * K, 8 * K, s * 26 * K), zone: z.n };
		extra[`topo_${id}`] = { pos: V(r[0] + 4 * K, 16 * K, -s * 14 * K), target: V(r[0] + 4 * K, 12 * K, s * 34 * K), zone: z.n };
	}
	// as bases montadas pelo export.py (terreno N com a casa do nível N, de 1 a 4), vistas de dentro do terreno
	for (let i = 1; i <= 4; i++) extra[`casa${i}`] = { pos: base(i, 25, 15, 7), target: base(i, -9, -2, 5) };
	extra.portao = { pos: base(4, 46, 9, 5.5), target: base(4, 33, 0, 5) }; // o portão de grade e os pilares, de fora
	extra.cercas = { pos: base(3, 52, 36, 9), target: base(3, 10, 0, 3) }; // o alambrado (3) e a cerca de madeira (2) ao lado
	extra.farm = { pos: base(4, 15, -6, 5), target: base(4, 7, -20, 2) }; // as 3 máquinas de grana do terreno 4
	extra.cofre = { pos: base(4, -3.6, 3, 4.2), target: base(4, -14, 0, 2.2) }; // de dentro da casa, olhando o cofre
	extra.bases_cima = { pos: base(4, 70, 40, 60), target: base(4, -5, 0, 0) }; // o terreno 4 do alto
	extra.aberta = { pos: base(6, 9, 7, 4.5), target: base(6, -3, -1, 3) }; // o terreno 6 sendo invadido: porta e travas abertas
	extra.portao_aberto = { pos: base(6, 41, -9, 5), target: base(6, 30, 1, 2) }; // e o portão quebrado
	// vista de cima do lado oeste (praça e bases), para conferir o chão de terreno
	extra.topo_oeste = { pos: V(-100, 520, 0.1), target: V(-100, 0, 0), aerial: true };
	Object.assign(out, extra);
	return out;
}

// ---------------------------------------------------------------- luz da cena (Config.Lighting + luz da zona)

function setLighting(v) {
	const L = DATA.lighting;
	const lt = L.Lighting || {};
	const zone = v.zone ? DATA.zones[v.zone - 1] : null;
	// --clock: a hora das fotos, menos na zona com FixedClock (a Cidade Neon fica no fim de tarde, como no jogo)
	const clock = CLOCK !== null && !zone?.FixedClock ? CLOCK : zone?.ClockTime ?? lt.ClockTime ?? 14.5;
	const dir = sunDirection(clock);
	if (v.sol) dir.applyAxisAngle(new THREE.Vector3(0, 1, 0), THREE.MathUtils.degToRad(v.sol)); // o quadro que pede o sol de outro lado (lugares.py)
	const day = smooth(-0.08, 0.3, dir.y);
	const low = 1 - smooth(0.05, 0.45, dir.y);

	const atm = L.Atmosphere || {};
	const haze = rgb(atm.Color ?? 0xd7deeb);
	const horizon = haze.clone().lerp(rgb3([255, 170, 120]), low * 0.55).lerp(rgb3([120, 80, 130]), (1 - day) * 0.6); // a névoa
	const faces = skyTextures[skyPhase(clock)];
	for (const f of SKY_FACES) skyUniforms[f].value = faces[f];
	const sunCol = rgb3([255, 247, 232]).lerp(rgb3([255, 150, 80]), low);
	skyUniforms.sunColor.value.copy(sunCol).multiplyScalar(day);
	skyUniforms.sunDir.value.copy(dir);
	placeNightSky(clock);

	const sunUp = dir.y > 0.02 ? dir : new THREE.Vector3(-dir.x, 0.6, -dir.z).normalize(); // abaixo do horizonte: luz fraca (lua)
	sun.color.copy(dir.y > 0.02 ? sunCol : rgb3([150, 160, 255]));
	sun.intensity = dir.y > 0.02 ? 2.5 * (0.35 + 0.65 * day) * (lt.Brightness ?? 3) / 3 : 0.35;
	// sombra = cor da peça x OutdoorAmbient (como no Roblox): hemisfério com o OutdoorAmbient em cima e o Ambient embaixo
	hemi.color.copy(rgb(lt.OutdoorAmbient ?? 0x96a0be)).lerp(new THREE.Color(1, 1, 1), 0.25);
	hemi.groundColor.copy(rgb(lt.Ambient ?? 0x6e7891));
	hemi.intensity = 0.55 + 0.75 * day;

	// sombra: caixa em volta do que a câmera vê
	const fwd = v.target.clone().sub(v.pos).setY(0).normalize();
	const center = v.aerial || v.close ? v.target.clone() : v.pos.clone().addScaledVector(fwd, 120).setY(0);
	const half = v.aerial ? 900 : v.close ?? 190; // close (um filme de perto): uma caixa pequena em volta do alvo, e a sombra nasce na pata, não a um palmo dela
	sun.target.position.copy(center);
	sun.position.copy(center).addScaledVector(sunUp, 2000);
	const sc = sun.shadow.camera;
	Object.assign(sc, { left: -half, right: half, top: half, bottom: -half, near: v.close ? 2000 - 2 * half : 10, far: v.close ? 2000 + 2 * half : 4500 });
	sc.updateProjectionMatrix();
	sun.shadow.normalBias = v.aerial ? 0.6 : v.close ? 0.03 : 0.15;

	// névoa (Atmosphere.Density, vezes o Fog da zona)
	const density = (atm.Density ?? 0.32) * 0.0034 * (zone?.Fog ?? 1);
	scene.fog = new THREE.FogExp2(horizon, v.aerial ? density * 0.45 : density);

	// luz ambiente refletida (IBL) a partir do céu
	if (envRT) envRT.dispose();
	envRT = pmrem.fromScene(skyScene, 0.02);
	scene.environment = envRT.texture;
	scene.environmentIntensity = 0.12 + 0.18 * day;

	// as PointLights mais perto do que a câmera vê
	for (const l of pointLights) scene.remove(l);
	pointLights.length = 0;
	const look = v.pos.clone().addScaledVector(fwd, 60);
	const k = dir.y > 0.2 ? 6 : 14;
	// ?alarme= (Task 9, posado): as luzes da loja na cor do Config.FX.Siren.Tint e a luz da peça Alarm acesa (o servidor liga),
	// sempre na conta (antes das outras); e, no farol, a SpotLight no espelho e a PointLight da cúpula do Siren do FX.luau
	const A = ALARMED.size && DATA.alarms ? DATA.alarms : null;
	const tinted = new Set();
	const extraLights = [];
	if (A && A.siren) {
		for (const id of ALARMED) {
			const shop = A.shops[id];
			if (!shop) continue;
			for (const i of shop.lights) tinted.add(DATA.lights[i]);
			if (shop.alarm) extraLights.push(shop.alarm.light);
		}
	}
	const alarmTint = A && A.siren ? rgb3(A.siren.Tint) : null;
	extraLights.push(...sirenLights, ...(v.lights || []));
	const near = [...extraLights, ...DATA.lights].filter((l) => !l[6] || (NIGHT && !LOW))
		.map((l) => [l, look.distanceTo(new THREE.Vector3(l[0], l[1], l[2])) - (tinted.has(l) || extraLights.includes(l) ? 1e4 : 0)])
		.filter((a) => a[1] < 260).sort((a, b) => a[1] - b[1]).slice(0, NIGHT ? 28 : 12);
	for (const [l] of near) {
		const pl = new THREE.PointLight(tinted.has(l) ? alarmTint : rgb(l[3]), l[5] * k, l[4] * 1.4, 1.3);
		pl.position.set(l[0], l[1], l[2]);
		pointLights.push(pl);
		scene.add(pl);
	}
	for (const b of alarmBeacons) {
		const S = A.siren;
		const red = rgb3(S.Color);
		const spot = new THREE.SpotLight(red, S.Brightness * k, S.Range * 1.4, (S.Angle / 2) * (Math.PI / 180), 0.5, 1.3);
		spot.position.copy(b.c);
		// a Front do espelho (o -Z dele no Roblox) girada pelo yaw
		spot.target.position.copy(b.c).add(new THREE.Vector3(-Math.sin(b.yaw), -0.25, -Math.cos(b.yaw)));
		const glow = new THREE.PointLight(red, 2 * k, 14 * 1.4, 1.3);
		glow.position.copy(b.c);
		for (const l of [spot, spot.target, glow]) {
			pointLights.push(l);
			scene.add(l);
		}
	}

	// pós: bloom e ColorCorrection (contraste, saturação, brilho e tom) pelo CSS do canvas
	const cc = L.ColorCorrectionEffect || {};
	const bl = L.BloomEffect || {};
	bloom.strength = LOW ? 0 : 0.6 * (zone?.Bloom ?? bl.Intensity ?? 0.8) / 0.8;
	const sat = zone?.Saturation ?? cc.Saturation ?? 0.25;
	renderer.domElement.style.filter = `contrast(${1 + (cc.Contrast ?? 0.2) * 0.6}) saturate(${1 + sat * 0.8}) brightness(${1 + (cc.Brightness ?? 0.02)})`;
	const tint = zone?.Tint ? rgb3(zone.Tint) : rgb(cc.TintColor ?? 0xf8f4ff);
	document.getElementById('tint').style.background = `#${tint.getHexString(THREE.SRGBColorSpace)}`;
}

// o nome da câmera no canto de baixo da foto (o carimbo): só com o render.mjs --debug (Task 36a); as fotos do dono saem limpas
const DEBUG = new URLSearchParams(location.search).has('debug');

// câmera livre pelo nome: "cam:x,y,z:alvoX,alvoY,alvoZ[:zona[:lente]]" (para olhar um prop de perto sem mexer na lista)
function freeCam(name) {
	const m = /^cam:([-\d.]+),([-\d.]+),([-\d.]+):([-\d.]+),([-\d.]+),([-\d.]+)(?::(\d)(?::([\d.]+))?)?$/.exec(name);
	if (!m) return null;
	const n = m.slice(1, 7).map(Number);
	return { pos: new THREE.Vector3(n[0], n[1], n[2]), target: new THREE.Vector3(n[3], n[4], n[5]), zone: m[7] ? Number(m[7]) : undefined, fov: m[8] ? Number(m[8]) : undefined };
}

window.view = (name) => {
	const v = freeCam(name) || views()[name];
	if (!v) throw new Error(`câmera desconhecida: ${name}`);
	camera.fov = v.fov || 70;
	camera.updateProjectionMatrix();
	camera.position.copy(v.pos);
	camera.lookAt(v.target);
	camera.updateMatrixWorld();
	sky.position.copy(camera.position);
	cullFrom(camera.position);
	setLighting(v);
	if (new URLSearchParams(location.search).has('clima')) weatherLayer(v);
	renderFrame();
	renderer.getContext().finish();
	if (DEBUG) document.getElementById('label').textContent = name;
	return true;
};

// ---------------------------------------------------------------- quadros de cena (render.mjs --quadros=<arquivo>; quem monta é o abertura.py)
// Um quadro é uma câmera (pos, look, fov e roll em graus, e zone = a zona, para o céu e a névoa dela) e o que a cena põe por cima do mesmo mapa: parts (as mesmas filas do mapa, e a forma
// 5 = caixa de cantos redondos, com o raio no fim), swaps (modelos, com o giro inteiro em rot), lights, texts, cones (o facho de um farol:
// (sol: quantos graus o sol anda em volta do mapa só nesta foto; sem ele, o sol de sempre)
// { from, to, r0, r1, color, alpha }), spots (a luz que ele faz no chão: { from, to, color, power, angle }) e puffs (fumaça e faísca:
// { at, size, color, alpha, glow }). O mapa só é montado uma vez.
let stagePieces = [];
function stagePart(p) {
	const [shape, x, y, z, ...r] = p;
	const size = [p[13], p[14], p[15]];
	const mat = material(p[17], p[18]).clone();
	mat.userData.neon = p[17] === 'Neon';
	mat.color.setHex(p[16], THREE.SRGBColorSpace);
	if (p[17] === 'Neon') mat.color.multiplyScalar(1.5);
	const round = shape === 5;
	const mesh = new THREE.Mesh(round ? new RoundedBoxGeometry(...size, 5, Math.min(p[20] ?? 0.2, Math.min(...size) / 2 - 1e-3)) : GEO[shape], mat);
	mesh.matrixAutoUpdate = false;
	mesh.matrix.copy(turnOf(r)).setPosition(x, y, z);
	if (!round) mesh.matrix.scale(new THREE.Vector3(...size));
	mesh.castShadow = p[19] === 1 && p[18] < 0.5 && p[17] !== 'Neon';
	mesh.receiveShadow = p[17] !== 'Neon' && p[18] < 0.5;
	if (p[18] > 0) mesh.renderOrder = 3;
	return mesh;
}

function stageCone(c) {
	const a = new THREE.Vector3(...c.from), b = new THREE.Vector3(...c.to);
	const geo = new THREE.CylinderGeometry(c.r0, c.r1, a.distanceTo(b), 40, 12, true);
	const color = new THREE.Color(`#${c.color}`), half = a.distanceTo(b) / 2, tone = [];
	const at = geo.getAttribute('position');
	for (let i = 0; i < at.count; i++) { // apaga até c.end (0 a 1) na ponta, como a transparência do Beam
		const k = 1 - (1 - (c.end ?? 0)) * (half - at.getY(i)) / (2 * half);
		tone.push(color.r * k, color.g * k, color.b * k);
	}
	geo.setAttribute('color', new THREE.Float32BufferAttribute(tone, 3));
	const mat = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: c.alpha, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending });
	mat.userData.neon = true;
	const mesh = new THREE.Mesh(geo, mat);
	mesh.position.copy(a).lerp(b, 0.5);
	mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), a.clone().sub(b).normalize());
	mesh.renderOrder = 4;
	return mesh;
}

window.quadro = async (f) => {
	for (const o of stagePieces) scene.remove(o);
	stagePieces = [];
	for (const p of f.parts || []) stagePieces.push(stagePart(p));
	for (const c of f.cones || []) stagePieces.push(stageCone(c));
	for (const t of f.texts || []) stagePieces.push(textMesh(t));
	stagePieces.push(...puffSprites(f.puffs || []));
	for (const o of stagePieces) scene.add(o);
	await placeSwaps(f.swaps || [], stagePieces);
	const v = { pos: new THREE.Vector3(...f.pos), target: new THREE.Vector3(...f.look), lights: f.lights, zone: f.zone, sol: f.sol };
	camera.fov = f.fov || 70;
	camera.updateProjectionMatrix();
	camera.position.copy(v.pos);
	camera.lookAt(v.target);
	camera.rotateZ(THREE.MathUtils.degToRad(f.roll || 0));
	camera.updateMatrixWorld();
	sky.position.copy(camera.position);
	cullFrom(camera.position);
	setLighting(v);
	for (const s of f.spots || []) { // o farol do helicóptero: { from, to, color, power, angle }
		const spot = new THREE.SpotLight(new THREE.Color(`#${s.color}`), s.power, 0, THREE.MathUtils.degToRad(s.angle), 0.25, 1);
		spot.position.set(...s.from);
		spot.target.position.set(...s.to);
		pointLights.push(spot, spot.target);
		scene.add(spot, spot.target);
	}
	renderFrame();
	renderer.getContext().finish();
	return true;
};

// ---------------------------------------------------------------- o filme de uma cena (render.mjs --filme): o mapa é montado uma vez e, a cada
// quadro, mudam só os atores, os modelos que se mexem, o dinheiro e a fumaça. /filme.json = { luz: { pos, target, zone }, frames: [ {
//   cam: [x, y, z, olha x, y, z, lente, tombo em graus], parts: [as mesmas linhas das peças da cena],
//   models: [ { name, at: [x, y, z, r00..r22], scale: um número ou [x, y, z], alpha?: de 0 (some) a 1, flat?: cor chapada, moves: { rótulo: [x, y, z] ou os 12 números, no
//   quadro do modelo }, colors, alphas (como nas âncoras; valem as do primeiro quadro) } ], puffs: [ { at, size, color, alpha, glow } ],
//   tris: { v: [x, y, z, ...], c: [r, g, b, a, ...] } (de 0 a 1, um por vértice: o rastro e o adesivo das armas, sem luz),
//   luz: a deste quadro, se não for a do filme; escuro: de 0 a 1, o quanto a luz do lugar apaga neste quadro } ] }
const film = { frames: [], group: new THREE.Group(), models: new Map(), mats: new Map(), lit: false };
const roundGeos = new Map(); // as peças do boneco são sempre as mesmas: uma geometria por tamanho
function roundGeo(p) {
	const key = [p[13], p[14], p[15], p[20]].join();
	if (!roundGeos.has(key)) roundGeos.set(key, new RoundedBoxGeometry(p[13], p[14], p[15], 5, Math.min(p[20] ?? 0.2, Math.min(p[13], p[14], p[15]) / 2 - 1e-3)));
	return roundGeos.get(key);
}
window.film = async () => {
	const data = await (await fetch('/filme.json')).json();
	film.frames = data.frames;
	film.light = data.luz;
	scene.add(film.group);
	const templates = new Map();
	for (const f of film.frames) for (const m of f.models) if (!templates.has(m.name)) templates.set(m.name, await loadModel(m.name));
	film.templates = templates;
	film.neon = data.luz?.neon ?? 1.5; // a força do Neon do filme: 1 = a cor de verdade, sem lavar (o bicho que é quase todo aceso)
	const lit = new Set();
	for (const tpl of templates.values()) {
		if (tpl && film.neon !== 1.5) tpl.traverse((o) => o.isMesh && o.material.userData.neon && lit.add(o.material));
	}
	for (const m of lit) m.color.multiplyScalar(film.neon / 1.5);
	if (ACTORS) { // o mapa some; fica só a sombra dos atores no chão (data.chao = a altura dele). O fundo é outra foto, colada por quem pediu
		for (const o of scene.children) if (!o.isLight && o !== film.group) o.visible = false;
		scene.background = null;
		const floor = new THREE.Mesh(new THREE.PlaneGeometry(90, 90), new THREE.ShadowMaterial({ color: 0x1c1638, opacity: 0.42 }));
		floor.rotation.x = -Math.PI / 2;
		floor.position.set(data.luz.target[0], data.chao, data.luz.target[2]);
		floor.receiveShadow = true;
		scene.add(floor);
		document.body.style.background = document.getElementById('wrap').style.background = 'transparent';
		document.documentElement.style.background = 'transparent';
		document.getElementById('tint').style.display = 'none';
	}
	return film.frames.length;
};
function filmMaterial(mat, alpha, color) {
	const key = `${mat}|${alpha}|${color}`;
	if (!film.mats.has(key)) {
		const m = material(mat, alpha);
		m.color.setHex(color, THREE.SRGBColorSpace);
		if (mat === 'Neon') m.color.multiplyScalar(film.neon);
		film.mats.set(key, m);
	}
	return film.mats.get(key);
}
// a cópia nº n do modelo, com as peças de cada rótulo que se mexe num grupo só delas
function filmModel(name, n, labels, paint) {
	const key = `${name}#${n}`;
	if (!film.models.has(key)) {
		const tpl = film.templates.get(name);
		if (!tpl) return null;
		const root = tpl.clone(true);
		dye(root, paint);
		const box = new THREE.Group();
		box.add(root);
		film.models.set(key, { box, groups: new Map() });
		scene.add(box);
	}
	const inst = film.models.get(key);
	for (const label of labels) {
		if (inst.groups.has(label)) continue;
		const g = new THREE.Group();
		inst.box.add(g);
		inst.box.updateMatrixWorld(true);
		const meshes = [];
		inst.box.traverse((o) => { if (o.isMesh && o.name.startsWith(`${label}_`)) meshes.push(o); });
		for (const o of meshes) g.attach(o);
		inst.groups.set(label, g);
	}
	return inst;
}
const matrixOf = (a, sx, sy, sz) => new THREE.Matrix4().set(a[3] * sx, a[4] * sy, a[5] * sz, a[0], a[6] * sx, a[7] * sy, a[8] * sz, a[1], a[9] * sx, a[10] * sy, a[11] * sz, a[2], 0, 0, 0, 1);
window.frame = (i) => {
	const f = film.frames[i];
	for (const o of [...film.group.children]) {
		film.group.remove(o);
		if (o.isSprite) o.material.dispose();
	}
	for (const p of f.parts) {
		const round = p[0] === 5; // cantos redondos: a geometria já vem do tamanho certo
		const m = new THREE.Mesh(round ? roundGeo(p) : GEO[p[0]], filmMaterial(p[17], Math.round((p[18] || 0) * 40) / 40, p[16]));
		m.matrixAutoUpdate = false;
		m.matrix.copy(round ? matrixOf(p.slice(1, 13), 1, 1, 1) : matrixOf(p.slice(1, 13), p[13], p[14], p[15]));
		m.castShadow = p[19] === 1 && p[17] !== 'Neon';
		m.receiveShadow = p[17] !== 'Neon';
		film.group.add(m);
	}
	for (const inst of film.models.values()) inst.box.visible = false;
	const count = {};
	for (const m of f.models) {
		count[m.name] = (count[m.name] || 0) + 1;
		const inst = filmModel(m.name, count[m.name], Object.keys(m.moves || {}), m);
		if (!inst) continue;
		inst.box.visible = true;
		inst.box.matrixAutoUpdate = false;
		const s = Array.isArray(m.scale) ? m.scale : [m.scale, m.scale, m.scale];
		inst.box.matrix.copy(matrixOf(m.at, ...s));
		inst.box.matrixWorldNeedsUpdate = true;
		for (const [label, move] of Object.entries(m.moves || {})) {
			const g = inst.groups.get(label);
			if (move.length === 12) {
				g.matrixAutoUpdate = false;
				g.matrix.copy(matrixOf(move, 1, 1, 1));
			} else g.position.set(...move);
		}
		if (m.flat && !inst.flat) { // cor chapada de desenho (no jogo, Neon): sem luz nem sombra
			inst.flat = true;
			inst.box.traverse((o) => {
				if (o.isMesh) o.material = new THREE.MeshBasicMaterial({ color: o.material.color, map: o.material.map, vertexColors: o.material.vertexColors, side: o.material.side });
			});
		}
		if (m.alpha !== undefined || inst.faded) { // a peça que some aos poucos: os materiais dela são só dela
			if (!inst.faded) {
				inst.faded = [];
				inst.box.traverse((o) => {
					if (!o.isMesh) return;
					o.material = o.material.clone();
					o.castShadow = o.receiveShadow = false;
					inst.faded.push(o.material);
				});
			}
			const alpha = m.alpha ?? 1;
			for (const mat of inst.faded) {
				if (mat.transparent !== alpha < 1) mat.needsUpdate = true;
				mat.transparent = alpha < 1;
				mat.opacity = alpha;
			}
		}
	}
	if (!film.puff) film.puff = puffTexture();
	for (const p of f.puffs || []) {
		const mat = new THREE.SpriteMaterial({ map: film.puff, color: new THREE.Color(`#${p.color}`), transparent: true, opacity: p.alpha, depthWrite: false,
			blending: p.glow ? THREE.AdditiveBlending : THREE.NormalBlending });
		if (p.glow) mat.userData.neon = true;
		const s = new THREE.Sprite(mat);
		s.position.set(...p.at);
		s.scale.setScalar(p.size);
		s.renderOrder = 4;
		film.group.add(s);
	}
	if (f.tris && f.tris.v.length) {
		if (!film.flat) film.flat = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, side: THREE.DoubleSide, depthWrite: false, toneMapped: false });
		const geo = new THREE.BufferGeometry();
		geo.setAttribute('position', new THREE.Float32BufferAttribute(f.tris.v, 3));
		geo.setAttribute('color', new THREE.Float32BufferAttribute(f.tris.c, 4));
		const m = new THREE.Mesh(geo, film.flat);
		m.frustumCulled = false;
		m.renderOrder = 5;
		film.group.add(m);
	}
	// as luzes da cena, quadro a quadro: [x, y, z, cor, alcance, brilho]; sempre a mesma quantidade (o three recompila tudo se ela muda)
	if (!film.lamps) film.lamps = Array.from({ length: Math.max(0, ...film.frames.map((g) => (g.lights || []).length)) }, () => {
		const l = new THREE.PointLight(0xffffff, 0, 1, 1.3);
		scene.add(l);
		return l;
	});
	film.lamps.forEach((l, n) => {
		const s = (f.lights || [])[n];
		l.intensity = s ? s[5] * 14 : 0;
		if (!s) return;
		l.position.set(s[0], s[1], s[2]);
		l.color.setHex(s[3], THREE.SRGBColorSpace);
		l.distance = s[4] * 1.4;
	});
	const c = f.cam;
	const v = { pos: new THREE.Vector3(c[0], c[1], c[2]), target: new THREE.Vector3(c[3], c[4], c[5]) };
	camera.fov = c[6];
	camera.updateProjectionMatrix();
	camera.position.copy(v.pos);
	camera.up.set(0, 1, 0);
	camera.lookAt(v.target);
	camera.rotateZ(THREE.MathUtils.degToRad(c[7] || 0));
	camera.updateMatrixWorld();
	sky.position.copy(camera.position);
	const L = f.luz || film.light;
	if (film.lit !== L) { // a luz é uma só no filme todo: não pisca quando a câmera corta (uma série de fotos traz uma luz por quadro: luz)
		film.lit = L;
		setLighting({ pos: new THREE.Vector3(...L.pos), target: new THREE.Vector3(...L.target), zone: L.zone, close: L.sombra });
		bloom.strength *= 0.55 * (L.brilho ?? 1); // de perto, a tela acesa do caixa ocuparia a foto toda com o brilho (luz.brilho: menos ainda, quando o Neon é o bicho)
		film.day = [sun.intensity, hemi.intensity, scene.environmentIntensity];
	}
	const dark = 1 - (f.escuro || 0); // a cena que apaga o lugar (mala.py): o sol e a luz do ambiente mais fracos neste quadro
	[sun.intensity, hemi.intensity, scene.environmentIntensity] = film.day.map((v) => v * dark);
	renderFrame();
	renderer.getContext().finish();
	return true;
};

// câmeras extras (só quando pedidas pelo nome): fachadas das lojas, vistas de cima e as das bases
const EXTRA = /^(loja_|topo_|casa\d|portao$|cercas$|farm$|cofre$|bases_cima$|aberta$|portao_aberto$)/;
window.viewNames = () => Object.keys(views()).filter((n) => !EXTRA.test(n));
window.ready = load().then(() => true);
