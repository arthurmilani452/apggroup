--[[
	BaseUpRules (ModuleScript em ReplicatedStorage > Shared): as contas da festa de "melhorou a base" (StarterPlayerScripts/BaseUp), sem Roblox.
	Os números são do Config.BaseUp; quem paga, troca a peça e decide o nível é o servidor.
	  BaseUpRules.Kind(tipo)              a peça desta compra (Config.BaseUp.Kinds), ou nil se a compra não mexe na base
	  BaseUpRules.Level(tipo, state)      o nível que o jogador tem no State
	  BaseUpRules.Film(tipo, nível)       a câmera vai até lá? (a primeira vez de cada coisa e os níveis grandes)
	  BaseUpRules.Mine(tipo, nome)        este filho do Built é desta peça?
	  BaseUpRules.Pick(filho, andar, peça, nível, antiga)   subindo a base para o `nível`: esta peça chega agora (ou, com antiga, é das que vão embora)? filho = o nome
	                                             do filho do Built; andar = o pavimento do prédio em que ela está
	  BaseUpRules.Total()                 quanto dura tudo, até a câmera voltar (s)
	  BaseUpRules.Old(t)                  a antiga em t segundos: { shake, size } (tremendo cada vez mais, depois encolhendo; size 0 = sumiu)
	  BaseUpRules.Height(linha, tamanho, teto?)  de que altura ela cai (dentro de casa, de logo embaixo do teto)
	  BaseUpRules.New(t, altura, pulo, alarga, brota?)   a nova: { lift, tall, wide, landed } (cai esticada, amassa no chão, quica e assenta em 1);
	                                             brota = começa pequena e cresce caindo: no salão ela não tem céu de onde vir
	  BaseUpRules.Note(def, sorte, t, chão)      uma nota de dinheiro solta no ar: onde está em t e como gira (sorte = os 6 números de 0 a 1 dela)
]]

local Config = require(script.Parent.Config)
local LevelRules = require(script.Parent.LevelRules)

local BaseUpRules = {}

local B = Config.BaseUp

-- os pontos da borracha depois de bater: { parte do quique, altura do corpo, quanto sai do chão (0 a 1) }
local RUBBER = {
	{ 0, 1.1, 0 },
	{ 0.1, 0.7, 0 },
	{ 0.24, 1.04, 0.15 },
	{ 0.38, 1.12, 1 },
	{ 0.54, 1.02, 0.12 },
	{ 0.62, 0.86, 0 },
	{ 0.78, 1.05, 0 },
	{ 0.9, 0.985, 0 },
	{ 1, 1, 0 },
}

function BaseUpRules.Kind(kind: any): any
	return if type(kind) == "string" then B.Kinds[kind] else nil
end

function BaseUpRules.Level(kind: string, state: any): number
	if type(state) ~= "table" then
		return 0
	elseif kind == "Level" then
		return LevelRules.Level(state)
	end
	if kind == "Treadmill" then
		local tread = state.Treadmill
		return math.floor(tonumber(type(tread) == "table" and tread.Tier) or 1)
	end
	return math.floor(tonumber(state[kind]) or (if kind == "Fence" then 0 else 1))
end

function BaseUpRules.Film(kind: string, level: any): boolean
	local row = B.Kinds[kind]
	return row ~= nil and type(level) == "number" and table.find(row.Film, level) ~= nil
end

function BaseUpRules.Mine(kind: string, name: string): boolean
	local row = B.Kinds[kind]
	for _, prefix in if row then row.Names else {} do
		if string.sub(name, 1, #prefix) == prefix then
			return true
		end
	end
	return false
end

local function floorOf(level: number, index: number?): any
	for _, f in LevelRules.Floors(level) do
		if f.Index == index then
			return f
		end
	end
	return nil
end

function BaseUpRules.Pick(child: string, floor: number?, name: string, level: number, old: boolean, extra: number?): boolean
	local before = math.max(1, level - 1)
	local _, was, step = LevelRules.Ore(before)
	local _, now = LevelRules.Ore(level)
	if child == "Tower" then
		-- a antiga: o que o nível novo não tem mais (o telhado do andar que ganhou outro em cima); a nova: o que o de antes não tinha
		local other = floorOf(if old then level else before, floor)
		if other == nil then
			return true
		elseif extra then -- um pavimento simples: chega o que o nível de antes não tinha
			return extra > other.More
		elseif string.sub(name, 1, 4) == "Topo" then -- o telhado sai da altura de antes e cai na nova
			return true
		end
		return not LevelRules.Keeps(name, other.Step, other.Top)
	elseif child == "Fence" or child == "Gate" or string.sub(child, 1, 8) == "Portaria" then
		return was ~= now or (not old and not LevelRules.Keeps(name, step, false))
	end
	-- a casa da frente (só a madeira tem) e o que mora na porta dela
	return LevelRules.IsTower(before) ~= LevelRules.IsTower(level) or (not LevelRules.IsTower(level) and LevelRules.Gives(before).House ~= LevelRules.Gives(level).House)
end

-- a base que cresceu na câmera: de que altura para cima ela enquadra e quanto, na queda; whole = há mais prédio embaixo, e no fim a câmera recua até ver tudo
function BaseUpRules.View(top: number): { low: number, tall: number, whole: number? }
	local window = B.Kinds.Level.Window
	return if top > window then { low = top - window, tall = window, whole = top } else { low = 0, tall = math.max(top, 20) }
end

-- quanto a câmera já recuou (0 a 1) no instante t da festa; pull = os segundos a mais que ela tem para isso
function BaseUpRules.Back(t: number, pull: number): number
	local from = BaseUpRules.Land() + 0.2
	local u = math.clamp((t - from) / (BaseUpRules.Total() + pull - 0.3 - from), 0, 1)
	return u * u * (3 - 2 * u)
end

function BaseUpRules.Total(): number
	return B.Shake + B.Puff + B.Fall + B.Bounce + B.Stay
end

-- quando a nova começa a cair e quando bate no chão (s)
function BaseUpRules.Drop(): number
	return B.Shake + B.Puff
end

function BaseUpRules.Land(): number
	return B.Shake + B.Puff + B.Fall
end

function BaseUpRules.Old(t: number): { shake: number, size: number }
	if t < B.Shake then
		return { shake = math.clamp(t / B.Shake, 0, 1) ^ 1.5, size = 1 }
	end
	local u = math.clamp((t - B.Shake) / B.Puff, 0, 1)
	return { shake = 1 - u, size = if u >= 1 then 0 else (1 + 0.35 * u) * (1 - u * u) }
end

local function rubber(u: number): (number, number)
	for i = 2, #RUBBER do
		local a, b = RUBBER[i - 1], RUBBER[i]
		if u <= b[1] then
			local k = (u - a[1]) / (b[1] - a[1])
			k = k * k * (3 - 2 * k)
			return a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k
		end
	end
	return 1, 0
end

-- tall = a altura da peça parada: esticada na queda ela ainda cabe embaixo do teto (roof, studs do chão)
function BaseUpRules.Height(row: any, tall: number, roof: number?): number
	return if roof then math.clamp(roof - tall * 1.1 - 0.3, 0, row.Height) else row.Height
end

-- wide = quanto alarga quando amassa (spread de cada peça: a cerca quase nada, para não sair do terreno)
function BaseUpRules.New(t: number, height: number, hop: number, spread: number, sprout: boolean?): { lift: number, tall: number, wide: number, landed: boolean }
	if t < BaseUpRules.Land() then
		local k = math.clamp((t - BaseUpRules.Drop()) / B.Fall, 0, 1)
		local u = if sprout then math.clamp(k / B.Room.Sprout, 0, 1) else 1
		local size = B.Room.Small + (1 - B.Room.Small) * (1 - (1 - u) ^ 2)
		return { lift = height * (1 - k * k), tall = (1 + 0.1 * k) * size, wide = (1 - 0.1 * k * spread) * size, landed = false }
	end
	local tall, up = rubber(math.clamp((t - BaseUpRules.Land()) / B.Bounce, 0, 1))
	return { lift = hop * up, tall = tall, wide = 1 + (1 - tall) * spread, landed = true }
end

-- a nota sobe com força, o ar segura (def.Drag) e ela desce planando, balançando; no chão (floor studs abaixo de onde saiu) ela para.
-- luck = { para que lado, quanto para fora, quanto para cima, o giro, o balanço, o atraso }; devolve x, y, z, giro, tombo e o tamanho (0 a 1)
function BaseUpRules.Note(def: any, luck: { number }, t: number, floor: number): (number, number, number, number, number, number)
	local late = luck[6] * 0.12
	local s = math.max(0, t - late)
	local held = (1 - math.exp(-def.Drag * s)) / def.Drag -- studs que cada stud/s de saída rende até agora
	local out = def.Out[1] + (def.Out[2] - def.Out[1]) * luck[2]
	local up = def.Up[1] + (def.Up[2] - def.Up[1]) * luck[3]
	local y = up * held - def.Fall * (s - held) / def.Drag
	local angle = luck[1] * 2 * math.pi
	local landed = y <= floor
	local sway = if landed then 0 else math.sin(s * 7 + luck[5] * 6.3) * math.min(1, s * 2) * 0.6
	local x, z = math.cos(angle) * out * held - math.sin(angle) * sway, math.sin(angle) * out * held + math.cos(angle) * sway
	local size = math.clamp((def.Life - s) / 0.25, 0, 1)
	return x, math.max(floor, y), z, luck[4] * 6.3 + s * (4 + luck[5] * 5), if landed then 0 else math.sin(s * 9 + luck[4] * 6.3) * 0.9, size
end

return BaseUpRules
