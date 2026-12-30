--[[
	HomeInside (ModuleScript em StarterPlayer > StarterPlayerScripts): o SALÃO da casa por dentro, na tela de quem está nele (Config.Home.Inside e
	Config.Home.Worlds; as medidas no Shared/HomeLayout). O servidor só diz em que base a pessoa está por dentro (o atributo HomeIn) e põe a colisão
	invisível; todo o resto é daqui, só na tela dela, e some na saída:
	  • o cenário do nível da casa: o modelo CasaDentro<n> do Blender ou, sem ele, o Shared/HomeRooms em peças simples. Em inglês, os letreiros do
	    CasaDentro<n>En por cima;
	  • o mundo de cada casa: a hora parada, o céu, a luz, o ar, a cor e o som de fundo (abafado pela parede). Na saída volta tudo como estava. Chuva,
	    luz de rua e sinais do mapa (rota, setas, marco) calam lá dentro;
	  • o cofre grande no palco, as pilhas de dinheiro que crescem com ele (atributo Vault do terreno) e pulam quando entra dinheiro, e os três
	    troféus que mais valem (atributo Trophies, Shared/TrophyRules) girando nas redomas, com a plaquinha; o que falta é uma sombra com "?";
	  • o que se mexe, pelo nome da peça: Gira_ (Girax_, Giraz_), Balanca_ e Pisca_. Um laço só, e parado em "menos movimento" ou gráficos leves;
	  • quem invade entra de madrugada: as luzes caem, o céu pintado do cenário escurece (o sol vira lua) e sobram a lanterna dele e o vermelho do
	    alarme (que também pisca para o dono);
	  • parede e teto na frente da câmera somem; gente que está dentro de outra casa não aparece flutuando no céu.
	  HomeInside.Start()
	  HomeInside.Frame(base) -> CFrame?          o quadro do salão dessa base (o do HomeLayout)
	  HomeInside.Prepare(base, nível)            monta escondido, enquanto a porta abre (o HomeScene chama)
	  HomeInside.Now() -> base?                  em qual salão a tela está; Level() -> o nível dessa casa; Cover(nome, peças) troca a porta da parede por outra
	  HomeInside.Lantern(boneco, onde)           a lanterna de quem invade, na mão dele: { move(), drop() } (o HomeScene usa na porta da rua)
	  HomeInside.Dim(k)                          a cena da mala apaga o salão: de 0 (aceso) a 1; a luz da própria cena continua. Trocou de salão, acende
	  Para outro módulo mostrar o salão com a pessoa na rua (a cena da máquina de dinheiro nova):
	  HomeInside.Show(base, nível?) -> bool      põe na tela o salão dessa base, com o cofre, os troféus e a luz dele; false = não deu (a pessoa está dentro
	                                             de outra casa). Quem chama termina com o Hide; esquecido, ele sai sozinho em Inside.Borrow segundos
	  HomeInside.Keep()                          ainda está usando: o prazo recomeça (o BedtimeScene, com o cartão aberto)
	  HomeInside.Hide()                          tira o que o Show pôs e devolve a luz de antes; com a pessoa dentro de casa não faz nada
	  HomeInside.Shown(base) -> bool             o salão dessa base está na tela agora (de quem entrou ou do Show)?
	  HomeInside.Changed:Connect(fn(base, bool)) um salão entrou na tela ou saiu dela
	Os ANDARES de cima (Shared/FloorLayout; o atributo HomeFloor diz em qual a pessoa está): a sala daquele minério no lugar do salão, com a mesma luz, a mesma lanterna e as
	mesmas paredes que somem. Só um dos dois está na tela; para quem ouve o Changed, subir é sair do salão. O elevador e o monte são do Floors:
	  HomeInside.Upstairs:Connect(fn(base, andar?, peças)) uma sala de cima entrou na tela (andar), ou saiu dela (nil); peças = a pasta dela
	  HomeInside.Floor() -> andar?               a sala de cima que está na tela
	  HomeInside.PrepareFloor(base, andar)       monta escondida, enquanto o elevador anda;  HomeInside.FloorFrame(base, andar) -> CFrame?   o quadro dela
]]

local ContentProvider = game:GetService("ContentProvider")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local FloorLayout = require(Shared:WaitForChild("FloorLayout"))
local ModelStore = require(Shared:WaitForChild("ModelStore"))
local FloorRooms = require(Shared:WaitForChild("FloorRooms"))
local Layout = require(Shared:WaitForChild("HomeLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rooms = require(Shared:WaitForChild("HomeRooms"))
local Rules = require(Shared:WaitForChild("HomeSceneRules"))
local Ambience = require(script.Parent:WaitForChild("Ambience"))
local FX = require(script.Parent:WaitForChild("FX"))
local NightLights = require(script.Parent:WaitForChild("NightLights"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))
local Weather = require(script.Parent:WaitForChild("Weather"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local HomeInside = {}

local I, S = Config.Home.Inside, Config.Home.Scene
local LAYOUT = Layout :: any -- as frentes do cenário podem pôr Lights e Moves por nível
local HEROES = Layout.Heroes
local FOOT = 0.35 -- o pé do modelo Cofre: o centro dele fica 1,5 + isto acima do chão (a mesma conta do servidor)
local player = Players.LocalPlayer

type Mover = { part: BasePart, before: CFrame, after: CFrame, axis: Vector3, kind: string, phase: number }
type Blinker = { parts: { BasePart }, colors: { Color3 }, materials: { Enum.Material }, phase: number, on: boolean, turn: number? } -- turn = 0 ou 1: reveza com a irmã
type Lamp = { light: PointLight, bright: number }
type Dusk = { part: BasePart, day: Color3, night: Color3 }
export type Lantern = { character: Model, move: () -> (), drop: () -> () }
type Pile = { at: CFrame, size: number, models: { [number]: Model }, shown: Model?, rel: { CFrame }, parts: { BasePart } }
type Hero = { at: CFrame, big: number, item: string?, folder: Instance, parts: { BasePart }, rel: { CFrame }, base: CFrame, label: TextLabel, phase: number }
type Room = {
	index: number, level: number, plot: Instance, frame: CFrame, folder: Folder, raid: boolean, movers: { Mover }, blinkers: { Blinker }, lamps: { Lamp }, shows: { Lamp },
	bulbs: Blinker, dusk: { Dusk },
	walls: { [string]: { BasePart } }, hidden: { [string]: boolean }, piles: { Pile }, heroes: { Hero }, vault: number, hopAt: number, hopHigh: number, alarm: { PointLight },
	torch: Lantern?, links: { RBXScriptConnection }, step: RBXScriptConnection?, t: number, still: boolean, tight: number,
	floor: number?, box: any, near: number, look: any, zoom: number, -- floor = é um andar de cima; box = as paredes; near = a até quanto delas a peça some; look = o mundo dela
}

local room: Room? = nil -- o salão na tela
local borrowed: number? = nil -- foi o Show que pôs (a hora em que pôs): a pessoa está na rua
local changed = Instance.new("BindableEvent")
local upstairs = Instance.new("BindableEvent")
local kept: Room? = nil -- o último montado, guardado fora do mundo: voltar para a mesma casa não monta de novo
local above: Room? = nil -- e o último andar de cima
local veiled: { [Player]: boolean } = {} -- quem está em outra casa e não aparece aqui
local saved: { [Instance]: { [string]: any } } = {} -- a luz de antes de entrar
local zoomBefore: number? = nil
local shade = 0 -- o quanto a cena da mala apagou o salão (HomeInside.Dim)
local routeGui: ScreenGui? = nil
local started = false

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function hex(n: number): Color3
	return Color3.fromRGB(bit32.rshift(n, 16), bit32.band(bit32.rshift(n, 8), 255), bit32.band(n, 255))
end

local function starts(text: string, prefix: string): boolean
	return string.sub(text, 1, #prefix) == prefix
end

-- a frente da base (os troféus) pode não ter chegado: sem ela, os pedestais mostram a sombra
local function trophyRules(): any
	local module = Shared:FindFirstChild("TrophyRules")
	if not module then
		return nil
	end
	local ok, rules = pcall(require, module)
	return if ok then rules else nil
end

local function plotOf(index: number): (Instance?, BasePart?)
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	local anchors = plot and plot:FindFirstChild("Anchors")
	return plot, if anchors and anchors:IsA("BasePart") then anchors else nil
end

function HomeInside.Frame(index: number): CFrame?
	local _, anchors = plotOf(index)
	return if anchors then anchors.CFrame * CFrame.new(0, Layout.Up, Layout.DoorZ) else nil
end

function HomeInside.FloorFrame(index: number, floor: number): CFrame?
	local hall = HomeInside.Frame(index)
	return if hall then hall * CFrame.new(0, FloorLayout.First + (floor - 2) * FloorLayout.Step, FloorLayout.Z) else nil
end

HomeInside.Changed = changed.Event
HomeInside.Upstairs = upstairs.Event

function HomeInside.Now(): number?
	return if room and not (room :: Room).floor then (room :: Room).index else nil
end

function HomeInside.Level(): number?
	return if room and not (room :: Room).floor then (room :: Room).level else nil
end

function HomeInside.Floor(): number?
	return if room then (room :: Room).floor else nil
end

-- outra coisa no lugar das peças da parede da porta que começam com este nome (a porta que abre, do StaffDoor): elas somem, e as novas passam a ser da parede
-- (com a câmera do lado de fora, somem junto com ela). Devolve a função que põe as de antes de volta
function HomeInside.Cover(prefix: string, parts: { BasePart }): () -> ()
	local target = room
	if not target then
		return function() end
	end
	local before, painted, now = target.walls.Front or {}, {}, table.clone(parts)
	for _, part in before do
		table.insert(if starts(part.Name, prefix) then painted else now, part)
	end
	local function show(list: { BasePart }, on: boolean)
		for _, part in list do
			part.LocalTransparencyModifier = if on and not target.hidden.Front then 0 else 1
		end
	end
	show(painted, false)
	show(parts, true)
	target.walls.Front = now
	return function()
		target.walls.Front = before
		show(painted, true)
	end
end

function HomeInside.Shown(index: number): boolean
	return HomeInside.Now() == index
end

---------------------------------------------------------------------
-- O cenário
---------------------------------------------------------------------

-- modelo do Blender: a origem é a peça Pivot dele (como a casa da rua no PlotBuilder)
local function settle(model: Model, at: CFrame)
	local pivot = model:FindFirstChild("Pivot", true)
	if pivot and pivot:IsA("BasePart") then
		local origin = pivot.CFrame
		pivot:Destroy()
		model.PrimaryPart = nil
		model.WorldPivot = origin
	end
	model:PivotTo(at)
end

local function piece(name: string, kind: string, size: Vector3, color: Color3, material: string, alpha: number, at: CFrame, parent: Instance): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Shape = (Enum.PartType :: any)[kind]
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery = true, false, false, false
	part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	part.Size, part.Color, part.Material, part.Transparency = size, color, (Enum.Material :: any)[material], alpha
	part.CastShadow = material ~= "Neon" and alpha == 0 and not starts(name, "Ceu_")
	part.CFrame = at
	part.Parent = parent
	return part
end

-- as luzes redondas do modelo (Layout.Globes): a acesa encolhe e vira a lâmpada; em volta, o globo de vidro
local function globes(model: Model, level: number)
	local G = Layout.Globes
	for _, label in G[level] or {} do
		for _, part in model:GetDescendants() do
			if part:IsA("BasePart") and part.Material == Enum.Material.Neon and starts(part.Name, label .. "_") then
				local wide = math.max(part.Size.X, part.Size.Y, part.Size.Z) * G.Size
				part.Size *= G.Bulb
				piece("Vidro", "Ball", Vector3.new(wide, wide, wide), Color3.fromRGB(G.Color[1], G.Color[2], G.Color[3]), "Glass", G.Alpha, part.CFrame, model)
			end
		end
	end
end

local function simpleRoom(list: { any }, frame: CFrame): Model
	local model = Instance.new("Model")
	for _, def in list do
		local turn = def.Turn or { 0, 0, 0 }
		local at = frame * CFrame.new(def.At[1], def.At[2], def.At[3]) * CFrame.Angles(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3]))
		piece(def.Name, def.Kind, Vector3.new(def.Size[1], def.Size[2], def.Size[3]), hex(def.Color), def.Material, def.Alpha, at, model)
	end
	return model
end

-- a caixa de uma peça nos eixos do salão: o meio e a metade de cada lado
local function reach(frame: CFrame, part: BasePart): (Vector3, Vector3)
	local rel = frame:ToObjectSpace(part.CFrame)
	local x, y, z = rel.XVector * part.Size.X / 2, rel.YVector * part.Size.Y / 2, rel.ZVector * part.Size.Z / 2
	return rel.Position, Vector3.new(math.abs(x.X) + math.abs(y.X) + math.abs(z.X), math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y), math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z))
end

-- de que lado do salão a peça é parede (ou teto): some quando a câmera passa para trás dela
local function sideOf(target: Room, part: BasePart): string?
	local frame = target.frame
	if starts(part.Name, "Frente") then
		return "Front"
	elseif starts(part.Name, "Ceu_") then
		return nil
	end
	local at, half = reach(frame, part)
	local R, near = target.box, target.near
	if at.Y - half.Y >= R.H - near then
		return "Top"
	elseif at.X + half.X <= R.X0 + near then
		return "Left"
	elseif at.X - half.X >= R.X1 - near then
		return "Right"
	elseif at.Z + half.Z <= R.Z0 + near then
		return "Back"
	end
	return nil
end

-- o neon do cenário e o dos pedestais, mais fraco (Worlds.Glow): é a cor dele que faz o clarão em volta (o dono: "tem que diminuir o brilho dentro das casas")
local function calm(model: Instance, glow: number)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Material == Enum.Material.Neon then
			part.Color = Color3.new(part.Color.R * glow, part.Color.G * glow, part.Color.B * glow)
		end
	end
end

-- o que brilha no cenário e segue igual de madrugada: as luzes da cidade, a lua, as estrelas e o que tem dono (o que pisca e as lâmpadas)
local BRIGHT = { "Pisca", "Luz", "Estrela", "Lua", "Janela", "Farol", "Ceu_Janela", "Ceu_Farol", "Ceu_Lua" }

local function duskOf(part: BasePart): Dusk?
	if part.Material ~= Enum.Material.Neon then
		return nil
	end
	for _, name in BRIGHT do
		if starts(part.Name, name) then
			return nil
		end
	end
	local day = part.Color
	local r, g, b = Rules.Dusk(day.R, day.G, day.B, starts(part.Name, "Ceu"), I.Raid.Night)
	return { part = part, day = day, night = Color3.new(r, g, b) }
end

-- as peças que se mexem, juntas pelo nome: as de cores diferentes da mesma coisa giram em volta do mesmo ponto. E as paredes de cada lado
local function sortParts(target: Room, model: Model)
	local groups: { [string]: { BasePart } } = {}
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local side = sideOf(target, part)
			if side then
				target.walls[side] = target.walls[side] or {}
				table.insert(target.walls[side], part)
			end
			local dusk = duskOf(part)
			if dusk then
				table.insert(target.dusk, dusk)
			end
			local kind, name = string.match(part.Name, "^(%a+)_([^_]+)")
			if kind == "Gira" or kind == "Girax" or kind == "Giraz" or kind == "Balanca" or kind == "Pisca" then
				local key = kind .. "_" .. (name :: string)
				groups[key] = groups[key] or {}
				table.insert(groups[key], part)
			elseif kind == "Luz" and part.Material == Enum.Material.Neon then
				table.insert(target.bulbs.parts, part)
				table.insert(target.bulbs.colors, part.Color)
				table.insert(target.bulbs.materials, part.Material)
			end
		end
	end
	local known: { [string]: { number } } = if model:GetAttribute("Simple") then Rooms.Moves(target.level) else {}
	local extra = if target.floor then {} else LAYOUT.Moves and LAYOUT.Moves[target.level] or {}
	local n = 0
	for key, parts in groups do
		n += 1
		local phase = (n * 0.37) % 1
		local kind = string.match(key, "^%a+") :: string
		if kind == "Pisca" then
			local one: Blinker = { parts = parts, colors = {}, materials = {}, phase = phase, on = true }
			for _, part in parts do
				table.insert(one.colors, part.Color)
				table.insert(one.materials, part.Material)
			end
			local twin, side = string.match(key, "^(.-)([AB])$")
			if twin and groups[twin .. "A"] and groups[twin .. "B"] then -- Pisca_PistaA e Pisca_PistaB: uma acende quando a outra apaga
				one.turn = if side == "A" then 0 else 1
			end
			table.insert(target.blinkers, one)
			continue
		end
		local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
		for _, part in parts do
			local at, half = reach(target.frame, part)
			low, high = low:Min(at - half), high:Max(at + half)
		end
		local middle, size = (low + high) / 2, high - low
		local point, axis = middle, Vector3.yAxis
		if kind == "Girax" then
			axis = Vector3.xAxis
		elseif kind == "Giraz" then
			axis = Vector3.zAxis
		elseif kind == "Balanca" then -- pendurada pelo topo, no varal que passa pelo lado comprido dela
			point = Vector3.new(middle.X, high.Y, middle.Z)
			axis = if size.X >= size.Z then Vector3.xAxis else Vector3.zAxis
		end
		local own = known[key] or extra[key]
		if own then
			point, axis = Vector3.new(own[1], own[2], own[3]), Vector3.new(own[4], own[5], own[6]).Unit
		end
		for _, part in parts do
			local rel = target.frame:ToObjectSpace(part.CFrame)
			table.insert(target.movers, {
				part = part, before = target.frame * CFrame.new(point), after = CFrame.new(-point) * rel, axis = axis, kind = if kind == "Balanca" then "Swing" else "Turn", phase = phase,
			})
		end
	end
end

local function holder(target: Room, name: string, at: Vector3): Attachment
	local point = Instance.new("Attachment")
	point.Name = name
	point.Parent = target.folder:FindFirstChild("Stand") :: BasePart
	point.WorldPosition = target.frame * at
	return point
end

local function lamp(target: Room, list: { Lamp }, at: Vector3, range: number, bright: number, color: Color3)
	if #list >= I.Lamps then
		return
	end
	local light = Instance.new("PointLight")
	light.Range, light.Brightness, light.Color, light.Shadows = range, bright, color, false
	light.Parent = holder(target, "Lamp", at)
	table.insert(list, { light = light, bright = bright })
end

local function lamps(target: Room, simple: boolean)
	if target.floor then
		for _, row in FloorRooms.Lights(target.floor) do
			lamp(target, target.lamps, Vector3.new(row[1], row[2], row[3]), row[4], row[5], Color3.fromRGB(row[6], row[7], row[8]))
		end
		return
	end
	local all, tone, D = target.lamps, rgb(Config.Home.Worlds[target.level].Lamp), I.Door
	lamp(target, all, Vector3.new(D.At[1], D.At[2], D.At[3]), D.Range, D.Brightness, tone)
	local spot, glow = LAYOUT.Machine, I.Machine
	if spot then -- o canto da máquina de dinheiro: a luz na frente dela, do lado do meio do salão
		lamp(target, all, Vector3.new(spot.X - glow.Out, glow.Up, spot.Z), glow.Range, glow.Brightness, rgb(glow.Color))
	end
	local list = LAYOUT.Lights and LAYOUT.Lights[target.level] or if simple then Rooms.Lights(target.level) else nil
	if list then
		for _, row in list do
			lamp(target, all, Vector3.new(row[1], row[2], row[3]), row[4], row[5], Color3.fromRGB(row[6], row[7], row[8]))
		end
		return
	end
	-- uma sempre em cima do cofre, e as lâmpadas do próprio cenário (Luz_)
	lamp(target, all, Vector3.new(0, 12, -35), 30, 1.5, tone)
	for _, part in target.bulbs.parts do
		lamp(target, all, target.frame:PointToObjectSpace(part.Position) - Vector3.new(0, 0.6, 0), 24, 1.1, part.Color)
	end
	for _, at in { { -14, 13, -20 }, { 16, 13, -18 }, { 0, 14, -10 } } do -- cenário sem lâmpada: o salão não fica escuro
		if #all < 6 then
			lamp(target, all, Vector3.new(at[1], at[2], at[3]), 28, 1.1, tone)
		end
	end
end

---------------------------------------------------------------------
-- O cofre, as pilhas e os troféus
---------------------------------------------------------------------

local function vaultModel(target: Room)
	local V, scale = Layout.Vault, Layout.Vault.Scale
	local at = target.frame * CFrame.new(V.X, Layout.Stage.Top + (1.5 + FOOT) * scale, V.Z)
	local ready = FX.Prop("Cofre")
	local model: Model = ready or Instance.new("Model")
	if ready then
		model:ScaleTo(scale)
		model:PivotTo(at)
	else
		local steel, dark, gold = Color3.fromRGB(84, 88, 102), Color3.fromRGB(60, 62, 72), Color3.fromRGB(255, 200, 61)
		piece("Body", "Block", Vector3.new(3.2, 3 + FOOT, 2.2) * scale, dark, "Metal", 0, at * CFrame.new(0, -FOOT / 2 * scale, 0), model)
		piece("Door", "Block", Vector3.new(2.5, 2.4, 0.2) * scale, steel, "Metal", 0, at * CFrame.new(0, 0, 1.2 * scale), model)
		piece("Wheel", "Cylinder", Vector3.new(0.2, 1.1, 1.1) * scale, gold, "Metal", 0, at * CFrame.new(0, 0, 1.35 * scale) * CFrame.Angles(0, math.pi / 2, 0), model)
	end
	model.Name = "Cofre"
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CastShadow = true
		end
	end
	model.Parent = target.folder
end

local function gather(model: Model, frame: CFrame): ({ BasePart }, { CFrame })
	local parts, rel = {}, {}
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			table.insert(parts, part)
			table.insert(rel, frame:ToObjectSpace(part.CFrame))
		end
	end
	return parts, rel
end

-- sem o modelo da pilha: maços de verdade, um por cima do outro
local function simplePile(size: number, at: CFrame): Model
	local model = Instance.new("Model")
	for i = 0, ({ 4, 8, 14 })[size] - 1 do
		local col, row = i % 4, i // 4
		local cf = at * CFrame.new((col % 2 - 0.5) * 1.5, 0.32 + row * 0.62, (col // 2 - 0.5) * 1.05) * CFrame.Angles(0, math.rad((i * 37) % 17 - 8), 0)
		piece("Maco", "Block", Vector3.new(1.36, 0.58, 0.86), if i % 3 == 0 then hex(0x45B566) else hex(0x57C976), "SmoothPlastic", 0, cf, model)
		piece("Cinta", "Block", Vector3.new(0.42, 0.62, 0.9), hex(0xFFF1C9), "SmoothPlastic", 0, cf, model)
	end
	return model
end

local function showPile(target: Room, pile: Pile, size: number)
	if pile.size == size then
		return
	end
	pile.size = size
	if pile.shown then
		pile.shown.Parent = nil
	end
	pile.shown, pile.parts, pile.rel = nil, {}, {}
	if size < 1 then
		return
	end
	local model = pile.models[size]
	if not model then
		local ready = FX.Prop("PilhaGrana" .. size)
		if ready then
			settle(ready, pile.at)
		end
		model = ready or simplePile(size, pile.at)
		pile.models[size] = model
	end
	model.Parent = target.folder
	pile.shown = model
	pile.parts, pile.rel = gather(model, pile.at)
end

-- quanto cabe no cofre dele: a máquina de dinheiro (Built.Mint) diz o nível dela; sem achar, o primeiro
local function vaultCap(target: Room): number
	local built = target.plot:FindFirstChild("Built")
	local mint = built and built:FindFirstChild("Mint")
	local level = tonumber(mint and mint:GetAttribute("Level")) or 1
	local ok, cap = pcall(Formulas.VaultCap, target.level, level)
	return if ok then cap else 1
end

local function money(target: Room, quiet: boolean)
	local vault = tonumber(target.plot:GetAttribute("Vault")) or 0
	local cap = vaultCap(target)
	local size = Rules.Pile(vault, cap, I.Piles.Steps)
	local set = I.Piles.Sets[size] or { 0, 0, 0, 0 }
	for i, pile in target.piles do
		showPile(target, pile, set[i])
	end
	local gain = vault - target.vault
	target.vault = vault
	local now = os.clock()
	if gain > 0 and not quiet and not target.still and now - target.hopAt >= I.Hop then
		local share = gain / math.max(cap, 1)
		target.hopAt = now
		target.hopHigh = math.clamp(share * 40, 0.3, 1) -- a renda de sempre dá um pulinho; o malote cheio, um pulão
		if share > 0.02 then
			FX.Sound("Notas", (target.frame * CFrame.new(Layout.Vault.X, 3, Layout.Vault.Z)).Position, I.Chime)
		end
	end
end

local GOLD, SHADE = Color3.fromRGB(255, 200, 61), rgb(I.Shade)

-- 0 = a sombra de quem falta, 1 = como ele é, 2 = o dourado (o mesmo da estante), 3 = o arco-íris
local function finish(parts: { BasePart }, kind: number)
	for i, part in parts do
		if kind == 0 then
			part.Color, part.Material = SHADE, Enum.Material.SmoothPlastic
		elseif kind == 2 then
			local c = part.Color -- o desenho continua: o claro fica mais claro
			part.Color = GOLD:Lerp(Color3.new(1, 0.96, 0.8), math.clamp((c.R + c.G + c.B) / 3 - 0.45, 0, 0.55))
			part.Material, part.Reflectance = Enum.Material.Metal, 0.12
		elseif kind == 3 then
			part.Color, part.Material = Color3.fromHSV(i / #parts, 0.6, 1), Enum.Material.SmoothPlastic
		end
	end
end

-- um "?" gordinho, de bolinhas
local function question(): Model
	local model = Instance.new("Model")
	piece("Dot", "Ball", Vector3.one * 0.46, SHADE, "SmoothPlastic", 0, CFrame.new(0, 0.23, 0), model)
	piece("Stem", "Ball", Vector3.one * 0.42, SHADE, "SmoothPlastic", 0, CFrame.new(0, 0.86, 0), model)
	piece("Stem", "Ball", Vector3.one * 0.44, SHADE, "SmoothPlastic", 0, CFrame.new(0.05, 1.1, 0), model)
	for i = 0, 8 do
		local a = math.rad(190 - i * 31)
		piece("Hook", "Ball", Vector3.one * 0.46, SHADE, "SmoothPlastic", 0, CFrame.new(math.cos(a) * 0.54, 1.8 + math.sin(a) * 0.54, 0), model)
	end
	return model
end

local function heroFrame(hero: Hero, t: number): CFrame
	return hero.at * CFrame.new(0, I.Hero.Lift + math.sin(t * 1.6 + hero.phase) * I.Hero.Bob, 0) * CFrame.Angles(0, t * math.rad(I.Hero.Turn) + hero.phase, 0) * hero.base
end

local function fillHero(hero: Hero, best: any?)
	local key = if best then best.Trophy.Item .. best.Finish else "?"
	if hero.item == key then
		return
	end
	hero.item = key
	hero.folder:ClearAllChildren()
	hero.label.Text = if best then UI.upper(Locale.T("ITEM_" .. best.Trophy.Item)) else "?"
	local tint = best and (Config.Loot.Glow :: any)[best.Trophy.Rarity]
	hero.label.TextColor3 = if tint then rgb(tint):Lerp(Color3.new(1, 1, 1), 0.35) else hex(if best then 0xFFECB2 else 0x969EBE)
	local model = (best and FX.Prop(best.Trophy.Model)) or question()
	local _, size = model:GetBoundingBox()
	local fit = I.Hero.Fit
	model:ScaleTo(model:GetScale() * math.min(fit[1] / size.X, fit[2] / size.Y, fit[3] / size.Z) * (if best then hero.big else 0.85))
	local box, tall = model:GetBoundingBox()
	hero.base = CFrame.new(0, tall.Y / 2, 0)
	hero.parts, hero.rel = gather(model, CFrame.new(box.Position))
	finish(hero.parts, if best then best.Finish else 0)
	local at = heroFrame(hero, 0)
	for i, part in hero.parts do
		part.CFrame = at * hero.rel[i]
	end
	model.Parent = hero.folder
end

local function trophies(target: Room)
	local rules = trophyRules()
	local list = {}
	local text = target.plot:GetAttribute("Trophies")
	if rules and rules.Top and text ~= nil then
		local ok, top = pcall(rules.Top, text, #HEROES.At)
		list = if ok and type(top) == "table" then top else {}
	end
	local places = Rules.Heroes(list)
	for i, hero in target.heroes do
		fillHero(hero, places[i])
	end
end

local function pedestal(target: Room, i: number, x: number, z: number)
	local at = target.frame * CFrame.new(x, 0, z) * CFrame.Angles(0, math.pi / 2, 0) -- a frente (+Z dele) para o meio do salão
	local ready = FX.Prop("PedestalTrofeu")
	local model: Model = ready or Instance.new("Model")
	if ready then
		settle(model, at)
	else
		local up = CFrame.Angles(0, 0, math.pi / 2)
		for _, row in { { 0, 0.5, 3.2, 0xF2C14E }, { 0.5, 2.8, 2.5, 0x2B2F4A }, { 2.8, 3.2, 3, 0xF2C14E } } do
			piece("Base", "Cylinder", Vector3.new(row[2] - row[1], row[3], row[3]), hex(row[4]), "SmoothPlastic", 0, at * CFrame.new(0, (row[1] + row[2]) / 2, 0) * up, model)
		end
		piece("Halo", "Cylinder", Vector3.new(0.1, 2.5, 2.5), hex(0xFFF3C8), "Neon", 0.2, at * CFrame.new(0, HEROES.Top + 0.02, 0) * up, model)
		piece("Dome", "Ball", Vector3.one * 3.7, hex(0xC4ECFF), "Glass", 0.82, at * CFrame.new(0, HEROES.Top + 1.5, 0), model)
		piece("Plate", "Block", Vector3.new(2.1, 0.9, 0.16), hex(0x24202E), "SmoothPlastic", 0, at * CFrame.new(0, 1.62, 1.3), model)
	end
	for _, part in model:GetDescendants() do -- a redoma bem limpa: o troféu é que tem que aparecer
		if part:IsA("BasePart") and (starts(part.Name, "Vidro") or part.Name == "Dome") then
			part.Transparency = I.Hero.Glass
		end
	end
	calm(model, target.look.Glow)
	model.Name = "Pedestal" .. i
	model.Parent = target.folder
	local plate = piece("PlateText", "Block", Vector3.new(1.94, 0.74, 0.04), Color3.new(), "SmoothPlastic", 1, at * CFrame.new(0, 1.62, 1.42), target.folder)
	local gui = UI.create("SurfaceGui", {
		Name = "HomePlate", Adornee = plate, Face = Enum.NormalId.Back, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 90, LightInfluence = 0.3, MaxDistance = I.Hero.Far,
		ResetOnSpawn = false, Parent = plate,
	})
	local label = UI.create("TextLabel", {
		Name = "Item", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Font = UI.TitleFont, TextScaled = true, Text = "?", TextColor3 = Color3.new(1, 1, 1), Parent = gui,
	}, { UI.create("UITextSizeConstraint", { MaxTextSize = I.Hero.Plate, MinTextSize = 12 }) })
	local shine = I.Hero.Light
	lamp(target, target.shows, Vector3.new(x + shine.Out, HEROES.Top + shine.Up, z), shine.Range, shine.Brightness, rgb(shine.Color))
	local folder = Instance.new("Folder")
	folder.Name = "Trophy" .. i
	folder.Parent = target.folder
	table.insert(target.heroes, {
		at = target.frame * CFrame.new(x, HEROES.Top, z) * CFrame.Angles(0, math.pi / 2, 0), big = if i == 2 then I.Hero.Middle else 1, item = nil, folder = folder, parts = {}, rel = {},
		base = CFrame.identity, label = label, phase = i * 0.7,
	})
end

---------------------------------------------------------------------
-- Montar
---------------------------------------------------------------------

local function redLights(target: Room, spots: { Vector3 }) -- o vermelho do alarme
	for _, at in spots do
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness, light.Shadows, light.Enabled = rgb(S.Red.Color), S.Red.Range * 1.4, 0, false, false
		light.Parent = holder(target, "Alarm", at)
		table.insert(target.alarm, light)
	end
end

local function build(index: number, level: number): Room?
	local plot = plotOf(index)
	local frame = HomeInside.Frame(index)
	if not (plot and frame) then
		return nil
	end
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaHome"
	piece("Stand", "Block", Vector3.one * 0.2, Color3.new(), "SmoothPlastic", 1, frame * CFrame.new(0, 1, -20), folder) -- onde as lâmpadas ficam presas
	local fresh: Room = {
		index = index, level = level, plot = plot, frame = frame, folder = folder, raid = false, movers = {}, blinkers = {}, lamps = {}, shows = {}, bulbs = { parts = {}, colors = {}, materials = {}, phase = 0, on = true },
		dusk = {}, walls = {}, hidden = {}, piles = {}, heroes = {}, vault = math.huge, hopAt = 0, hopHigh = 0, alarm = {}, torch = nil, links = {}, step = nil, t = 0, still = false, tight = 0,
		floor = nil, box = Layout.Room, near = I.Wall, look = Config.Home.Worlds[level], zoom = I.Zoom,
	}
	local ready = FX.Prop("CasaDentro" .. level)
	local scene: Model = ready or simpleRoom(Rooms.Parts(level), frame)
	if ready then
		settle(scene, frame)
		globes(scene, level)
		for _, part in scene:GetDescendants() do -- a casca faz sombra: o sol não atravessa o teto
			if part:IsA("BasePart") and part.Material ~= Enum.Material.Neon and part.Transparency < 0.1 and math.max(part.Size.X, part.Size.Z) > 6 and not starts(part.Name, "Ceu_") then
				part.CastShadow = true
			end
		end
		local R = Layout.Room
		piece("Laje", "Block", Vector3.new(R.X1 - R.X0 + 6, 1, R.Z1 - R.Z0 + 6), hex(0x463E46), "SmoothPlastic", 0, frame * CFrame.new(0, R.H + I.Roof, (R.Z0 + R.Z1) / 2), scene)
		local words = if Locale.Language() == "en" then FX.Prop("CasaDentro" .. level .. "En") else nil
		if words then -- quem lê em inglês: os letreiros da casa em inglês, por cima dos de sempre (CasasIngles.py). Sem o modelo, ficam os de sempre
			settle(words, frame)
			words.Parent = scene
		end
	else
		scene:SetAttribute("Simple", true)
	end
	scene.Name = "Cenario"
	calm(scene, fresh.look.Glow)
	sortParts(fresh, scene)
	for _, row in { { 0, -0.6, 20, 180, 1, 40 }, { -61, 20, 0.6, 70, 80, 1 }, { 61, 20, 0.6, 70, 80, 1 }, { 0, 40.5, 0.6, 54, 40, 1 } } do -- a moldura do corte, em volta do vão
		piece("Moldura", "Block", Vector3.new(row[4], row[5], row[6]), rgb(I.Edge), "SmoothPlastic", 0, frame * CFrame.new(row[1], row[2], row[3]), folder).CastShadow = false
	end
	scene.Parent = folder
	lamps(fresh, not ready)
	vaultModel(fresh)
	for i, at in Layout.Piles do
		table.insert(fresh.piles, { at = frame * CFrame.new(at[1], Layout.Stage.Top, at[2]) * CFrame.Angles(0, math.rad(i * 40), 0), size = -1, models = {}, shown = nil, rel = {}, parts = {} })
	end
	for i, at in HEROES.At do
		pedestal(fresh, i, at[1], at[2])
	end
	redLights(fresh, { Vector3.new(-20, 15, -36), Vector3.new(20, 15, -14) })
	return fresh
end

-- a sala de um andar de cima: o modelo AndarDentro<n> ou, sem ele, as peças do Shared/FloorRooms; em volta, a casca escura no lugar do céu
local function buildFloor(index: number, floor: number): Room?
	local plot, frame = plotOf(index), HomeInside.FloorFrame(index, floor)
	if not (plot and frame) then
		return nil
	end
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaHome"
	piece("Stand", "Block", Vector3.one * 0.2, Color3.new(), "SmoothPlastic", 1, frame * CFrame.new(0, 1, -10), folder)
	local R = FloorLayout.Room
	local fresh: Room = {
		index = index, level = 0, plot = plot, frame = frame, folder = folder, raid = false, movers = {}, blinkers = {}, lamps = {}, shows = {}, bulbs = { parts = {}, colors = {}, materials = {}, phase = 0, on = true },
		dusk = {}, walls = {}, hidden = {}, piles = {}, heroes = {}, vault = math.huge, hopAt = 0, hopHigh = 0, alarm = {}, torch = nil, links = {}, step = nil, t = 0, still = false, tight = 0,
		floor = floor, box = R, near = FloorLayout.Deep, look = FloorLayout.World, zoom = FloorLayout.Zoom,
	}
	local ready = FX.Prop("AndarDentro" .. floor)
	local scene: Model = ready or simpleRoom(FloorRooms.Room(floor), frame)
	if ready then
		settle(scene, frame)
	else
		scene:SetAttribute("Simple", true)
	end
	scene.Name = "Cenario"
	calm(scene, fresh.look.Glow)
	sortParts(fresh, scene)
	local far, mid = FloorLayout.Shell, (R.Z0 + R.Z1) / 2
	local wide, deep, tall = R.X1 - R.X0 + 2 * far, R.Z1 - R.Z0 + 2 * far, R.H + 2 * far
	for _, row in { { 0, -far, mid, wide, 1, deep }, { 0, R.H + far, mid, wide, 1, deep }, { R.X0 - far, R.H / 2, mid, 1, tall, deep }, { R.X1 + far, R.H / 2, mid, 1, tall, deep }, { 0, R.H / 2, R.Z0 - far, wide, tall, 1 }, { 0, R.H / 2, R.Z1 + far, wide, tall, 1 } } do
		-- (faz sombra: as malhas do modelo chegam sem, e a lua atravessaria o teto)
		piece("Ceu_Casca", "Block", Vector3.new(row[4], row[5], row[6]), rgb(I.Edge), "SmoothPlastic", 0, frame * CFrame.new(row[1], row[2], row[3]), folder).CastShadow = true
	end
	scene.Parent = folder
	lamps(fresh, true)
	redLights(fresh, { Vector3.new(-12, 11, -21), Vector3.new(12, 11, -7) })
	return fresh
end

local function discard(old: Room?)
	if old then
		old.folder:Destroy()
		for _, pile in old.piles do
			for _, model in pile.models do
				model:Destroy()
			end
		end
	end
end

-- montada com a sala simples, e o modelo dela chegou depois (Game/ModelFeed)?
local function stale(old: Room): boolean
	local scene = old.folder:FindFirstChild("Cenario")
	return scene ~= nil and scene:GetAttribute("Simple") == true and ModelStore.Here(if old.floor then "AndarDentro" .. old.floor else "CasaDentro" .. old.level)
end

-- as malhas já vão chegando antes de a sala aparecer
local function preload(fresh: Room?)
	if fresh then
		task.spawn(function()
			pcall(ContentProvider.PreloadAsync, ContentProvider, { fresh.folder })
		end)
	end
end

local function readyFloor(index: number, floor: number): Room?
	if not (above and above.index == index and above.floor == floor and above.plot == plotOf(index) and not stale(above)) then
		discard(above)
		above = nil
		above = buildFloor(index, floor)
		preload(above)
	end
	return above
end

local function ready(index: number, level: number): Room?
	local plot = plotOf(index)
	if kept and kept.index == index and kept.level == level and kept.plot == plot and not stale(kept) then
		return kept
	end
	discard(kept)
	kept = nil
	local fresh = build(index, level)
	kept = fresh
	preload(fresh)
	return fresh
end

local function levelOf(index: number): number
	local homes = Workspace:FindFirstChild("Homes")
	local home = homes and homes:FindFirstChild("Home" .. index)
	return math.clamp(math.floor(tonumber(home and home:GetAttribute("Level")) or 1), 1, Layout.Levels)
end

HomeInside.LevelOf = levelOf -- o nível da casa, visto da rua

function HomeInside.Prepare(index: number, level: number?)
	if Config.Home.On and not room then
		local ok, err = pcall(ready, index, math.clamp(math.floor(level or levelOf(index)), 1, Layout.Levels))
		if not ok then
			warn("[HomeInside]", err)
		end
	end
end

function HomeInside.PrepareFloor(index: number, floor: number)
	if Config.Home.On and not (room and room.floor) then -- (de um andar direto a outro: a que está na tela ainda não pode sair, e a nova é montada na chegada)
		local ok, err = pcall(readyFloor, index, floor)
		if not ok then
			warn("[HomeInside]", err)
		end
	end
end

-- chegou perto da porta da casa dele: o salão já fica montado, para a cena não engasgar na hora de abrir
local function near()
	local index = tonumber(player:GetAttribute("Plot"))
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	local frame = if index then HomeInside.Frame(index) else nil
	if index and frame and root and root:IsA("BasePart") then
		local at = (frame * CFrame.new(0, -Layout.Up, -Layout.DoorZ - 2)):PointToObjectSpace(root.Position)
		if at.Magnitude < I.Near then
			HomeInside.Prepare(index)
		end
	end
end

---------------------------------------------------------------------
-- O mundo da casa: a luz, o céu e o som
---------------------------------------------------------------------

local function set(instance: Instance?, props: { [string]: any })
	if not instance then
		return
	end
	local old = saved[instance] or {}
	saved[instance] = old
	for key, value in props do
		if old[key] == nil then
			old[key] = (instance :: any)[key]
		end
		(instance :: any)[key] = value
	end
end

-- a luz do dia e a do ambiente lá dentro, com o que a cena da mala apagou
local function daylight(target: Room)
	local look: any = if target.raid then I.Raid else target.look
	local black = Color3.new()
	set(Lighting, { Ambient = rgb(look.Ambient):Lerp(black, shade), OutdoorAmbient = rgb(look.Outdoor):Lerp(black, shade), Brightness = look.Brightness * (1 - shade) })
end

local function world(target: Room)
	local W = target.look
	local look: any = if target.raid then I.Raid else W
	local grade, air = W.Grade, look.Air
	ZoneLight.Rest(true)
	ZoneLight.Hold(look.Clock)
	Weather.Hush(true)
	NightLights.Hold(false)
	daylight(target)
	set(Lighting, { ColorShift_Top = rgb(look.Shift) })
	set(Lighting:FindFirstChildWhichIsA("Atmosphere"), {
		Density = air.Density, Haze = air.Haze, Glare = air.Glare, Offset = air.Offset, Color = rgb(air.Color), Decay = rgb(air.Decay),
	})
	set(Lighting:FindFirstChildWhichIsA("ColorCorrectionEffect"), {
		TintColor = if target.raid then rgb(I.Raid.Tint) else rgb(grade.Tint), Saturation = grade.Saturation, Contrast = grade.Contrast, Brightness = grade.Brightness,
	})
	set(Lighting:FindFirstChildWhichIsA("BloomEffect"), { Intensity = W.Bloom })
	set(Lighting:FindFirstChildWhichIsA("SunRaysEffect"), { Intensity = 0 }) -- lá dentro o sol não risca a tela
	Ambience.Room({ Id = AssetIds[W.Sound] or "", Volume = if target.raid then W.Volume * 0.5 else W.Volume, Speed = W.Speed, Muffle = W.Muffle })
end

local function giveBack()
	for instance, old in saved do
		for key, value in old do
			(instance :: any)[key] = value
		end
	end
	table.clear(saved)
	ZoneLight.Hold(nil)
	ZoneLight.Rest(false)
	Weather.Hush(false)
	NightLights.Hold(nil)
	Ambience.Room(nil)
end

-- a rota, as setas e o marco: lá dentro não há para onde apontar
local function mapSignals(on: boolean)
	Wayfinder.Indoors(not on)
	if on then
		if routeGui then
			routeGui.Enabled = true
			routeGui = nil
		end
		return
	end
	local gui = player:FindFirstChildOfClass("PlayerGui")
	local route = gui and gui:FindFirstChild("AvenidaRoute")
	if route and route:IsA("ScreenGui") and route.Enabled then
		route.Enabled = false
		routeGui = route
	end
end

---------------------------------------------------------------------
-- O que muda com o tempo
---------------------------------------------------------------------

local function light(one: Blinker, on: boolean)
	if one.on ~= on then
		one.on = on
		for i, part in one.parts do
			part.Color = if on then one.colors[i] else one.colors[i]:Lerp(Color3.new(0.06, 0.06, 0.1), 0.72)
			part.Material = if on then one.materials[i] else Enum.Material.SmoothPlastic
		end
	end
end

local function dress(target: Room)
	local low, dim = lowGfx(), (if target.raid then I.Raid.Dim else 1) * (1 - shade)
	for i, one in target.lamps do
		one.light.Enabled = i <= (if low then I.LowLamps else I.Lamps)
		one.light.Brightness = one.bright * dim
	end
	for _, one in target.shows do -- a luzinha de cada troféu
		one.light.Enabled = not low
		one.light.Brightness = one.bright * dim
	end
	light(target.bulbs, not target.raid)
	for _, one in target.dusk do -- de madrugada o céu pintado escurece e o neon da casa cai
		one.part.Color = if target.raid then one.night else one.day:Lerp(one.night, shade)
	end
end

local function alarmed(target: Room): boolean
	return target.raid or target.plot:GetAttribute("Alarm") == true
end

local SIDES = { "Front", "Back", "Left", "Right", "Top" }

local function walls(target: Room)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local at = target.frame:PointToObjectSpace(camera.CFrame.Position)
	local R = target.box
	for _, side in SIDES do
		local past = (side == "Front" and at.Z > R.Z1 - 0.3) or (side == "Back" and at.Z < R.Z0 + 0.3) or (side == "Left" and at.X < R.X0 + 0.3) or (side == "Right" and at.X > R.X1 - 0.3)
			or (side == "Top" and at.Y > R.H - 0.3)
		if (target.hidden[side] == true) ~= past then
			target.hidden[side] = past
			for _, part in target.walls[side] or {} do
				part.LocalTransparencyModifier = if past then 1 else 0
			end
		end
	end
end

-- um quadro: o que gira, balança e pisca, o pulo das pilhas, os troféus e o alarme
local function step(target: Room, dt: number)
	target.t += dt
	local t = target.t
	local parts: { BasePart }, frames: { CFrame } = {}, {}
	local red = alarmed(target)
	for i, one in target.alarm do
		one.Enabled = red
		if red then -- sobe e desce macio: alarme, não luz de festa
			local wave = 0.5 + 0.5 * math.sin((t / S.Red.Every) * math.pi + i * 0.6)
			one.Brightness = S.Red.Brightness * (if target.still then 0.35 else 0.1 + 0.9 * wave * wave) * 0.6
		end
	end
	if not target.still then
		local turn, swing, every = math.rad(I.Turn), I.Swing, I.Blink
		for _, one in target.movers do
			local angle = if one.kind == "Turn" then t * turn else math.rad(swing[1]) * math.sin((t * swing[2] + one.phase) * math.pi * 2)
			table.insert(parts, one.part)
			table.insert(frames, one.before * CFrame.fromAxisAngle(one.axis, angle) * one.after)
		end
		for _, one in target.blinkers do
			light(one, if one.turn then t // every[1] % 2 == one.turn else (t + one.phase * 3) % (every[1] * (2 + one.phase)) > every[2])
		end
		for _, hero in target.heroes do
			local at = heroFrame(hero, t)
			for i, part in hero.parts do
				table.insert(parts, part)
				table.insert(frames, at * hero.rel[i])
			end
		end
	end
	if target.hopHigh > 0 then
		local since = os.clock() - target.hopAt
		for i, pile in target.piles do
			local up, tall = Rules.Hop(since - (i - 1) * 0.05, I.Piles.Hop)
			local at = pile.at * CFrame.new(0, up * target.hopHigh, 0)
			for k, part in pile.parts do
				local rel = pile.rel[k]
				table.insert(parts, part)
				table.insert(frames, at * CFrame.new(0, rel.Y * (tall - 1) * target.hopHigh, 0) * rel)
			end
		end
		if since > I.Piles.Hop.Time + 0.3 then
			target.hopHigh = 0
		end
	end
	if target.torch then
		target.torch.move()
	end
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

-- a lanterna de quem invade: a luz, e na mão direita a peça com o facho que se vê no ar, apontadas para onde a pessoa vai. Quem pede
-- chama move a cada quadro e drop no fim: o HomeScene na rua, o salão lá dentro
function HomeInside.Lantern(character: Model, parent: Instance): Lantern?
	local root = character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		return nil
	end
	local T = S.Torch
	local down = CFrame.Angles(math.rad(-T.Tilt), 0, 0)
	local eye, spot = Instance.new("Attachment"), Instance.new("SpotLight")
	eye.Name = "HomeTorch"
	eye.CFrame = CFrame.new(T.At[1], T.At[2], T.At[3]) * down
	spot.Face, spot.Color, spot.Range, spot.Brightness, spot.Angle, spot.Shadows = Enum.NormalId.Front, rgb(T.Color), T.Range, T.Brightness, T.Angle, false
	spot.Parent = eye
	eye.Parent = root
	local hand = character:FindFirstChild("RightHand")
	local arm = hand or character:FindFirstChild("Right Arm") -- o boneco antigo não tem mão: a ponta do braço
	if not (arm and arm:IsA("BasePart")) then
		return { character = character, move = function() end, drop = function()
			eye:Destroy()
		end }
	end
	local model = Instance.new("Model")
	model.Name = "HomeLantern"
	local grip = piece("Cabo", "Cylinder", Vector3.new(T.Body[2], T.Body[1], T.Body[1]), hex(0x2B2F4A), "SmoothPlastic", 0, arm.CFrame, model)
	local glass = piece("Lente", "Cylinder", Vector3.new(T.Glass[2], T.Glass[1], T.Glass[1]), rgb(T.Color), "Neon", 0, arm.CFrame, model)
	if not lowGfx() then
		local from, to, beam = Instance.new("Attachment"), Instance.new("Attachment"), Instance.new("Beam")
		to.Position = Vector3.new(T.Beam[3], 0, 0)
		from.Parent, to.Parent = glass, glass
		beam.Attachment0, beam.Attachment1 = from, to
		beam.Width0, beam.Width1, beam.Segments, beam.FaceCamera = T.Beam[1], T.Beam[2], 1, true
		beam.Color, beam.LightEmission, beam.LightInfluence = ColorSequence.new(rgb(T.Color)), 1, 0
		beam.Transparency = NumberSequence.new(T.Beam[4], 1)
		beam.Parent = glass
	end
	local tip = CFrame.new(0, if hand then 0 else -arm.Size.Y / 2, 0)
	local back, front = CFrame.new(0, 0, -T.Body[2] * 0.2) * CFrame.Angles(0, math.pi / 2, 0), CFrame.new(0, 0, -T.Body[2] * 0.72) * CFrame.Angles(0, math.pi / 2, 0)
	local function move()
		local head = if character:GetAttribute("AtWork") == true then character:FindFirstChild("Head") else nil
		local at = if head and head:IsA("BasePart")
			then head.CFrame * CFrame.new(0, -0.24, -0.5) -- as duas mãos estão no cofre (RobHands): a lanterna vai na boca
			else CFrame.new((arm.CFrame * tip).Position) * root.CFrame.Rotation * down
		grip.CFrame, glass.CFrame = at * back, at * front
	end
	move()
	model.Parent = parent
	return { character = character, move = move, drop = function()
		eye:Destroy()
		model:Destroy()
	end }
end

local function torch(target: Room)
	local character = player.Character
	if not target.raid or not character or (target.torch and target.torch.character == character) then
		return
	end
	if target.torch then
		target.torch.drop()
	end
	target.torch = HomeInside.Lantern(character, target.folder)
end

---------------------------------------------------------------------
-- Entrar e sair
---------------------------------------------------------------------

local function close()
	local old = room
	room, borrowed, shade = nil, nil, 0
	if not old then
		return
	end
	for _, link in old.links do
		link:Disconnect()
	end
	table.clear(old.links)
	if old.step then
		old.step:Disconnect()
		old.step = nil
	end
	if old.torch then
		old.torch.drop()
		old.torch = nil
	end
	old.folder.Parent = nil
	giveBack()
	mapSignals(true)
	if zoomBefore then
		player.CameraMaxZoomDistance = zoomBefore
		zoomBefore = nil
	end
	if old.floor then
		upstairs:Fire(old.index, nil, old.folder)
	else
		changed:Fire(old.index, false)
	end
end

-- visit = a pessoa está lá dentro; senão é só a câmera de uma cena (o Show), e o corpo dela continua na rua
local function open(index: number, level: number, visit: boolean, floor: number?)
	close()
	local target = if floor then readyFloor(index, floor) else ready(index, level)
	if not target then
		return
	end
	room, borrowed = target, if visit then nil else os.clock()
	target.raid = target.plot:GetAttribute("Owner") ~= player.UserId
	target.still = UI.lessMotion() or lowGfx()
	target.hopHigh = 0
	world(target)
	dress(target)
	if not floor then
		money(target, true)
		trophies(target)
	end
	target.folder.Parent = Workspace
	walls(target)
	torch(target)
	mapSignals(false)
	if visit then
		zoomBefore = player.CameraMaxZoomDistance
		player.CameraMaxZoomDistance = math.min(player.CameraMaxZoomDistance, S.Behind.Max) -- chega de perto; logo depois já dá para afastar mais (o Tick)
	end
	target.tight = 0
	if not floor then
		table.insert(target.links, target.plot:GetAttributeChangedSignal("Vault"):Connect(function()
			money(target, false)
		end))
		table.insert(target.links, target.plot:GetAttributeChangedSignal("Trophies"):Connect(function()
			trophies(target)
		end))
	end
	target.step = RunService.PreRender:Connect(function(dt)
		local ok, err = pcall(step, target, dt)
		if not ok then
			warn("[HomeInside]", err)
		end
	end)
	if floor then
		upstairs:Fire(index, floor, target.folder)
	else
		changed:Fire(index, true)
	end
end

local function sync()
	local at = tonumber(player:GetAttribute("HomeIn"))
	local floor = if at then tonumber(player:GetAttribute("HomeFloor")) else nil
	if at and (borrowed or not room or at ~= room.index or floor ~= room.floor) then
		open(at, levelOf(at), true, floor)
	elseif not at and room and (not borrowed or os.clock() - borrowed > I.Borrow) then
		close()
	end
end

function HomeInside.Show(index: number, level: number?): boolean
	if not Config.Home.On or (player:GetAttribute("HomeIn") ~= nil and not HomeInside.Shown(index)) then
		return false
	end
	if player:GetAttribute("HomeIn") == nil then
		local ok, err = pcall(open, index, math.clamp(math.floor(level or levelOf(index)), 1, Layout.Levels), false)
		if not ok then
			warn("[HomeInside]", err)
		end
	end
	return HomeInside.Shown(index)
end

function HomeInside.Hide()
	if borrowed then
		local ok, err = pcall(close)
		if not ok then
			warn("[HomeInside]", err)
		end
	end
end

-- a cena de quem pegou o salão emprestado ainda está nele: o prazo do Inside.Borrow recomeça
function HomeInside.Keep()
	borrowed = if borrowed then os.clock() else nil
end

function HomeInside.Dim(k: number)
	k = math.clamp(k, 0, 1)
	if room and k ~= shade then
		shade = k
		daylight(room)
		dress(room)
	end
end

-- quem está dentro de outra casa anda no céu desta tela: some (e volta a aparecer quando sai de lá)
local function others()
	local mine, floor = player:GetAttribute("HomeIn"), player:GetAttribute("HomeFloor")
	for _, other in Players:GetPlayers() do
		local at = other:GetAttribute("HomeIn")
		local hide = other ~= player and at ~= nil and (at ~= mine or other:GetAttribute("HomeFloor") ~= floor) -- (em outro andar da mesma casa também)
		if hide or veiled[other] then
			veiled[other] = if hide then true else nil
			for _, d in if other.Character then other.Character:GetDescendants() else {} do
				if d:IsA("BasePart") or d:IsA("Decal") then
					(d :: any).LocalTransparencyModifier = if hide then 1 else 0
				end
			end
		end
	end
end

function HomeInside.Tick()
	sync()
	local target = room
	if not target then
		return
	end
	if not borrowed and not target.floor and target.level ~= levelOf(target.index) then -- comprou a casa nova: o salão novo aparece em volta
		open(target.index, levelOf(target.index), true)
		return
	elseif not borrowed and stale(target) then -- o modelo dela chegou com a pessoa lá dentro
		open(target.index, target.level, true, target.floor)
		return
	end
	local still = UI.lessMotion() or lowGfx()
	if still ~= target.still then
		target.still = still
		for _, one in target.blinkers do
			light(one, true)
		end
	end
	dress(target)
	walls(target)
	torch(target)
	local camera = Workspace.CurrentCamera
	if zoomBefore and target.tight < 5 and camera and camera.CameraType == Enum.CameraType.Custom then
		target.tight += 1
		if target.tight == 5 then
			player.CameraMaxZoomDistance = math.min(zoomBefore, target.zoom)
		end
	end
end

function HomeInside.Start()
	if started or not Config.Home.On then
		return
	end
	started = true
	for _, name in { "HomeIn", "HomeFloor" } do
		player:GetAttributeChangedSignal(name):Connect(function()
			local ok, err = pcall(sync)
			if not ok then
				warn("[HomeInside]", err)
			end
			pcall(others)
		end)
	end
	Players.PlayerRemoving:Connect(function(other)
		veiled[other] = nil
	end)
	local turn = 0
	while true do
		local ok, err = pcall(HomeInside.Tick)
		if not ok then
			warn("[HomeInside]", err)
		end
		turn += 1
		if turn % 5 == 0 then
			pcall(others)
			pcall(near)
		end
		task.wait(I.Tick)
	end
end

return HomeInside
