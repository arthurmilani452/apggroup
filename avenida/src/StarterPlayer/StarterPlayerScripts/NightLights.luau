--[[
	NightLights (ModuleScript em StarterPlayer > StarterPlayerScripts): as luzes do mapa que acendem de noite (Task 22). O dia e a
	noite vêm do relógio do servidor (Shared/DayCycle), então todo jogador vê o mesmo. Só na tela de cada jogador.
	  • as luzes dos postes (PointLight/SpotLight com o atributo NightLight, nos StreetLamp e GardenLamp do gerador) começam
	    apagadas, ligam à noite e apagam de dia; "gráficos baixos" (atributo LowGfx do jogador) as deixa apagadas;
	  • as janelas viram Neon (luz de janela, quente) à noite e voltam ao que eram de dia:
	      - NightGlow = true numa peça: a janela em blocos (casas, mansões, casinhas de adobe, faixas de vidro dos prédios);
	      - NightGlow = "<Rótulo>[,<Rótulo>...]" numa âncora (o gerador põe "Janela"): depois da troca, as peças <Rótulo>_<cor> do clone
	        Model3D (as janelas de um modelo do Blender são MeshParts avulsas, uma por cor, e uma peça de modelo não troca de
	        material sozinha; por isso o clone é varrido quando chega: DescendantAdded, que também pega o modelo que chega
	        depois do Swaps.Init). O modelo que nunca chega deixa a janela em blocos, que já acende.
	        NightSign = true na mesma âncora: é um letreiro (o nome do Museu do Sol): acende sempre, na cor dele, ou num tom
	        mais fundo dela (NightTone, de 0 a 1: letra quase branca acesa no tom cheio vira um borrão de luz);
	    Uma parte das janelas (uma em cada cinco, pela posição) fica apagada, para a vizinhança não parecer toda igual.
	  • as poças de luz embaixo dos postes (SurfaceGui com o atributo NightPool: uma imagem no asfalto, do gerador, ruas.py) aparecem
	    à noite e somem de dia; não são luz de verdade, então ficam também com "gráficos baixos", onde os postes não iluminam;
	  • Config.DayCycle.NightLights = false desliga o ciclo: as janelas ficam como de dia e as luzes dos postes (que o gerador deixa
	    apagadas) ficam sempre ligadas (DayCycle.LampsOn), em vez de mortas.
	Como fica leve: um laço de meio em meio segundo só olha a hora e age quando o dia vira noite (ou a noite, dia); nenhum laço
	por quadro e nenhuma varredura do mapa depois da primeira. As luzes e janelas entram numa lista quando aparecem.
	  • NightLights.Start()
	  • NightLights.IsNight() -> se é noite agora
	  • NightLights.Hold(noite?, depois?) - a cena de abertura é de noitinha: segura as luzes acesas (true) ou apagadas (false); nil devolve ao
	    relógio (com `depois`, só daqui a tantos segundos)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local DayCycle = require(Shared:WaitForChild("DayCycle"))

local NightLights = {}

local CFG = Config.DayCycle
local CHECK = 0.5 -- de quanto em quanto tempo a tela olha a hora (s)
local WARM = { Color3.fromRGB(255, 208, 120), Color3.fromRGB(255, 196, 96), Color3.fromRGB(255, 226, 160) }
local DARK_EVERY = 5 -- uma janela em cada 5 fica apagada à noite

local player = Players.LocalPlayer

type Glow = { part: BasePart, material: Enum.Material, color: Color3, lit: boolean, tint: Color3 }

local lights: { Light } = {}
local glows: { Glow } = {}
local pools: { SurfaceGui } = {}
local seen: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local night = false
local started = false
local held: boolean? = nil -- a noite da cena de abertura (nil: a do relógio)
local asked = 0 -- o último pedido de segurar ou soltar vale; o que estava marcado para depois e foi trocado, não
local dark = false -- o apagão do clima maluco: nenhum poste, janela ou letreiro acende

function NightLights.IsNight(): boolean
	return night
end

local function nightNow(): boolean
	if held ~= nil then
		return held
	elseif dark then
		return false
	end
	return DayCycle.IsNight(DayCycle.ClockAt(Workspace:GetServerTimeNow(), CFG), CFG)
end

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function setLight(light: Light)
	light.Enabled = DayCycle.LampsOn(night, CFG) and not lowGfx()
end

local function setPool(pool: SurfaceGui)
	pool.Enabled = DayCycle.LampsOn(night, CFG)
end

local function setGlow(g: Glow)
	if night and g.lit then
		g.part.Material = Enum.Material.Neon
		g.part.Color = g.tint
	else
		g.part.Material = g.material
		g.part.Color = g.color
	end
end

-- a mesma janela sempre cai no mesmo grupo (pela posição): uns acendem e outros não
local function pick(part: BasePart): (boolean, Color3)
	local p = part.Position
	local h = math.floor(math.abs(p.X * 12.9898 + p.Z * 78.233 + p.Y * 3.7)) % 1000
	return h % DARK_EVERY ~= 0, WARM[h % #WARM + 1]
end

local function addLight(light: Light)
	table.insert(lights, light)
	setLight(light)
end

-- always: o letreiro (NightSign) acende sempre, na cor dele (vezes tone, o NightTone); as janelas entram no sorteio
local function addGlow(part: BasePart, always: boolean?, tone: number?)
	if seen[part] then
		return
	end
	seen[part] = true
	local lit, tint = pick(part)
	if always then
		lit, tint = true, Color3.new():Lerp(part.Color, tone or 1)
	end
	local g: Glow = { part = part, material = part.Material, color = part.Color, lit = lit, tint = tint }
	table.insert(glows, g)
	setGlow(g)
end

-- o clone Model3D de uma âncora com NightGlow = "<Rótulo>[,<Rótulo>...]": as peças <Rótulo>_... dele acendem (o letreiro das
-- lojas tem um nome por idioma: "NomePt,NomeEn")
local function addModelWindows(clone: Instance)
	local label = clone.Parent and clone.Parent:GetAttribute("NightGlow")
	if type(label) ~= "string" or label == "" then
		return
	end
	local always = clone.Parent and clone.Parent:GetAttribute("NightSign") == true
	local tone = clone.Parent and clone.Parent:GetAttribute("NightTone")
	local labels: { [string]: boolean } = {}
	for name in string.gmatch(label, "[^,%s]+") do
		labels[name] = true
	end
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") and labels[string.match(d.Name, "^([^_]+)_") or ""] then
			addGlow(d, always, if type(tone) == "number" then math.clamp(tone, 0, 1) else nil)
		end
	end
end

local function consider(inst: Instance)
	if inst:IsA("Light") then
		if inst:GetAttribute("NightLight") == true and not seen[inst] then
			seen[inst] = true
			addLight(inst)
		end
	elseif inst:IsA("BasePart") then
		if inst:GetAttribute("NightGlow") == true then
			addGlow(inst)
		end
	elseif inst:IsA("SurfaceGui") then
		if inst:GetAttribute("NightPool") == true and not seen[inst] then
			seen[inst] = true
			table.insert(pools, inst)
			setPool(inst)
		end
	elseif inst.Name == "Model3D" and inst:IsA("Model") then
		addModelWindows(inst)
	end
end

-- a virada: dia vira noite (ou o contrário) e tudo da lista muda de uma vez; o que sumiu do mapa sai da lista
local function applyAll()
	local i = 1
	while i <= #lights do
		local light = lights[i]
		if light.Parent then
			setLight(light)
			i += 1
		else
			table.remove(lights, i)
		end
	end
	i = 1
	while i <= #pools do
		local pool = pools[i]
		if pool.Parent then
			setPool(pool)
			i += 1
		else
			table.remove(pools, i)
		end
	end
	i = 1
	while i <= #glows do
		local g = glows[i]
		if g.part.Parent then
			setGlow(g)
			i += 1
		else
			table.remove(glows, i)
		end
	end
end

-- confere a hora e, se virou, muda tudo de uma vez
local function check()
	local now = nightNow()
	if now ~= night then
		night = now
		applyAll()
	end
end

function NightLights.Hold(on: boolean?, after: number?)
	asked += 1
	local mine = asked
	if after and after > 0 then
		task.delay(after, function()
			if mine == asked then
				NightLights.Hold(on)
			end
		end)
		return
	end
	held = on
	if started and CFG.NightLights then
		check()
	end
end

-- o apagão (ClimaFX); a cena de abertura ganha dele
function NightLights.Dark(on: boolean)
	dark = on
	if started and CFG.NightLights then
		check()
	end
end

-- a luz ou a janela é deste módulo? (quem apaga o resto da rua não mexe nela)
function NightLights.Owns(inst: Instance): boolean
	return seen[inst] == true
end

function NightLights.Start()
	if started then
		return
	end
	started = true
	night = CFG.NightLights and nightNow()
	for _, d in Workspace:GetDescendants() do
		consider(d)
	end
	Workspace.DescendantAdded:Connect(consider)
	player:GetAttributeChangedSignal("LowGfx"):Connect(function()
		local slow = lowGfx() and player:GetAttribute("LowGfxAuto") == true -- pelo AutoGfx, as lâmpadas se apagam uma a uma
		for i, light in lights do
			if light.Parent then
				setLight(light)
				if slow and i % 2 == 0 then
					task.wait()
				end
			end
		end
	end)
	if not CFG.NightLights then
		return -- sem ciclo: nada vira de dia para noite
	end
	task.spawn(function()
		while true do
			local ok, err = pcall(check)
			if not ok then
				warn("[NightLights]", err)
			end
			task.wait(CHECK)
		end
	end)
end

return NightLights
