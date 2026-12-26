--[[
	Os clipes do corpo (Shared/BodyClips) aplicados no boneco R15 padrão (boneco_r15.json), fora do Roblox: onde fica cada peça em cada
	segundo pedido. Serve para as fotos (folhas_fase3.py) e para os testes de pose (tests/test_animacoes.py).
	  lune run avenida/tools/preview/poses entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { "clip": "Punch", "t": 0.1 }, ... ]  (sem "t": o clipe inteiro, 1 quadro a cada 1/30 s, com "all": true)
	saída:   [ { "clip", "t", "parts": { peça: [x, y, z, r00..r22] } } ]  com a raiz (HumanoidRootPart) na origem
	também: { "cloud": 16 } -> { "balls": as bolas do EscapeFxRules.Cloud }, e { "sewer": 0.5 } -> { "part", "u", "dark", "rings", "dive": [atrás, altura, mira] } da cena
	do bueiro (CutRules, com os números do Config.Cutscenes.Sewer), e { "base": { junta: [x, y, z em graus] }, "clip": "Carry", "t": 0.2 }: a pose
	dada, com o clipe (opcional) por cima, como o BodyAnim faz com a corrida do Roblox (a cena de abertura, abertura.py). "scale": [altura, largura,
	profundidade] = um corpo de outro tamanho (os seguranças da casa, guardas.py). "soft": true = o clipe entra e sai aos poucos, como no jogo (presente.py)
]]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local HERE = "avenida/tools/preview/"
local BodyClips = luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/BodyClips.luau"))() :: any
for name, clip in luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/DanceClips.luau"))() :: any do
	BodyClips.Clips[name] = clip -- as danças da loja (o StoreFX faz o mesmo no jogo)
end
for name, clip in luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/BeltClips.luau"))() :: any do
	BodyClips.Clips[name] = clip -- os mini-jogos da esteira (o TreadmillGames também)
end
for name, clip in luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/RaceClips.luau"))() :: any do
	BodyClips.Clips[name] = clip -- as cenas da corrida (o RaceScene)
end
for name, clip in luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/GiftClips.luau"))() :: any do
	BodyClips.Clips[name] = clip -- a entrega do presente (o GiftScene)
end
local rig = serde.decode("json", fs.readFile(HERE .. "boneco_r15.json")) :: any

type CF = { number } -- x, y, z e a matriz por linhas, como o CFrame:GetComponents()

local function mul(a: CF, b: CF): CF
	local o = table.create(12, 0)
	for r = 0, 2 do
		local a1, a2, a3 = a[4 + r * 3], a[5 + r * 3], a[6 + r * 3]
		o[1 + r] = a[1 + r] + a1 * b[1] + a2 * b[2] + a3 * b[3]
		for c = 0, 2 do
			o[4 + r * 3 + c] = a1 * b[4 + c] + a2 * b[7 + c] + a3 * b[10 + c]
		end
	end
	return o
end

local function at(x: number, y: number, z: number): CF
	return { x, y, z, 1, 0, 0, 0, 1, 0, 0, 0, 1 }
end

-- o mesmo que CFrame.new(px, py, pz) * CFrame.Angles(rx, ry, rz)
local function pose(v: { number }): CF
	local cx, sx, cy, sy, cz, sz = math.cos(v[1]), math.sin(v[1]), math.cos(v[2]), math.sin(v[2]), math.cos(v[3]), math.sin(v[3])
	local rx: CF = { v[4], v[5], v[6], 1, 0, 0, 0, cx, -sx, 0, sx, cx }
	local ry: CF = { 0, 0, 0, cy, 0, sy, 0, 1, 0, -sy, 0, cy }
	local rz: CF = { 0, 0, 0, cz, -sz, 0, sz, cz, 0, 0, 0, 1 }
	return mul(mul(rx, ry), rz)
end

local function solve(angles: { [string]: { number } }, scale: { number }?): { [string]: CF }
	local tall, wide, deep = 1, 1, 1
	if scale then
		tall, wide, deep = scale[1], scale[2], scale[3]
	end
	local parts: { [string]: CF } = { HumanoidRootPart = at(0, 0, 0) }
	local left: { [string]: any } = table.clone(rig.joints)
	while next(left) do
		local moved = false
		for name, j in left do
			local base = parts[j[1]]
			if base then
				local c0, c1 = j[3], j[4]
				local cf = mul(base, at(c0[1] * wide, c0[2] * tall, c0[3] * deep))
				if angles[name] then
					cf = mul(cf, pose(angles[name]))
				end
				parts[j[2]] = mul(cf, at(-c1[1] * wide, -c1[2] * tall, -c1[3] * deep))
				left[name] = nil
				moved = true
				break
			end
		end
		if not moved then
			error("junta solta no boneco_r15.json")
		end
	end
	return parts
end

local function shared(name: string): any
	return luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau"))()
end

local out = {}
for _, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	if ask.cloud then
		table.insert(out, { balls = shared("EscapeFxRules").Cloud(ask.cloud) })
		continue
	elseif ask.sewer then
		local Cut, cfg = shared("CutRules"), shared("Config").Cutscenes.Sewer
		local part, u, dark = Cut.Sewer(ask.sewer, cfg)
		local rings = {}
		for i = 1, cfg.Rings do
			rings[i] = Cut.Ring(u, i, cfg.Rings)
		end
		table.insert(out, { part = part, u = u, dark = dark, rings = rings, dive = { Cut.Dive(u, cfg) } } :: any)
		continue
	end
	if ask.base then
		local angles: { [string]: { number } } = {}
		for joint, v in ask.base do
			angles[joint] = { math.rad(v[1]), math.rad(v[2]), math.rad(v[3]), v[4] or 0, v[5] or 0, v[6] or 0 }
		end
		if ask.clip then
			local over = BodyClips.Get(ask.clip) or error("clipe que não existe: " .. tostring(ask.clip))
			local cursor, weight = BodyClips.Cursor(over, ask.t, ask.seconds)
			for joint, v in BodyClips.Sample(over, cursor) do
				local was, now = angles[joint] or { 0, 0, 0, 0, 0, 0 }, {}
				for k = 1, 6 do
					local a, b = was[k] or 0, v[k] or 0
					now[k] = if ask.soft then a + (b - a) * math.clamp(weight, 0, 1) else b
				end
				angles[joint] = now
			end
		end
		table.insert(out, { parts = solve(angles, ask.scale) } :: any)
		continue
	end
	local clip = BodyClips.Get(ask.clip) or error("clipe que não existe: " .. tostring(ask.clip))
	local times = { ask.t }
	if ask.all then
		times = {}
		for i = 0, math.ceil(clip.Length * 30) do
			table.insert(times, math.min(clip.Length, i / 30))
		end
	end
	for _, t in times do
		table.insert(out, { clip = ask.clip, t = t, parts = solve(BodyClips.Sample(clip, t)) })
	end
end
fs.writeFile(process.args[2], serde.encode("json", out))
