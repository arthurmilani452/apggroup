--[[
	Monta as 7 bases do lugar com o PlotBuilder EMBUTIDO no lugar (o mesmo código que o servidor roda) e
	escreve as peças no formato do export.py, para a prévia mostrar as casas, cercas, farm e pistões.

	  lune run avenida/tools/preview/plots.luau <lugar.rbxlx> <saída.json> [<pasta dos FBX>] [vizinhos=2,3,5] [niveis=1,3,5,6,10,14,30]

	niveis (export.py --niveis=...): o nível da base (Shared/LevelBook) dos terrenos 1, 2, 3...; sem ele, os do LEVELS abaixo.

	vizinhos (export.py --vizinhos=2,3,5): estes terrenos saem como a casa de quem está fora do jogo (Game/Neighbors), com a placa do portão.

	Com a pasta dos FBX (avenida/art/blender/out), cada Casa<n>.fbx que existir entra como um modelo de mentira em Models3D
	(só a peça Pivot): o PlotBuilder monta a casa como no jogo com o modelo (a estrutura quase invisível, sem enfeites em
	blocos, as luzes da planta) e o JSON ganha swaps = [{ name, model, pos, yaw, scale, colors, alphas }] no frame da casa
	(o mesmo formato das âncoras do export.py): a prévia põe o FBX ali. Task 27: o mesmo para os outros modelos que o
	PlotBuilder troca na hora (Muralha1..8 e PortaoMinerio1..8, Farm, Esteira1..15, Maquina1..15, Porta e as travas), cada um no frame em que o PlotBuilder o
	pôs (o pivô do clone); a tela do alambrado o alpha da tela, a porta a cor da casa e o portão desenhado na cerca some (o Portao<n> fica no
	lugar). As travas saem na ordem das vagas (slot), e as de um terreno sendo invadido com o movimento de recolhidas, a porta de escancarada e o
	portão de arrombado (moves, o que o DoorFX e o GateFX fazem na tela).

	Cada terreno ganha um nível diferente (LEVELS abaixo): do Barraco com cerca de madeira (1) ao Sobrado com muro (4).
	O terreno 6 aparece sendo invadido (Open: porta girada, travas recolhidas e portão quebrado, com as contas do
	Invasion), para ver a base aberta.
	Lugar antigo (outro PlotBuilder) também serve: é assim que a prévia "antes" sai do commit anterior.
	A tela da esteira (parte D, Task 6: o SurfaceGui TreadmillScreen na Console) sai POSADA: no jogo a tela de cada jogador
	(WorldSigns) escreve o título e a velocidade e enche a barra pelos atributos que o servidor publica; aqui o mesmo, em
	português, com a esteira de cada terreno do LEVELS (Treadmill = { Tier, Level, Bar }). Cada quadro e texto da tela vira um
	item de `texts` (o formato do export.py, mais bg, radius, stroke e layer para os quadros), no pedaço da face que ocupa.
	A estante de troféus (Built.Shelf) sai com o que a tela de cada um põe nela (TrophyShelf): as miniaturas dos primeiros `Trophies` da lista, de
	ouro e de arco-íris nos números de Gold e Rainbow, as sombras do que falta (Shades = a própria estante) e a placa escrita à mão.
	JSON: parts e lights (formato do export.py), texts, swaps e plots = [{ index, house, fence, farm, pistons, parts }].
]]

local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local Shim = require("./plotshim")

-- terreno -> níveis (House, Fence, Farm, Pistons)
local LEVELS = {
	[1] = { Treasures = "Coxinha=1", NextTreasure = "BoiaFlamingo", Guards = { Dog = 1 }, House = 1, Fence = 0, Farm = 1, Pistons = {}, Treadmill = { Tier = 1, Level = 0, Bar = 8 }, Trophies = 0, Shades = true, Owner = "DUDA" },
	[2] = { Treasures = "TachoOuro=2,BoiaFlamingo=1,CaldoCana=1", NextTreasure = "Prancha", Guards = { Dog = 2 }, House = 2, Fence = 1, Farm = 3, Pistons = { Ferro = 1 }, Treadmill = { Tier = 2, Level = 5, Bar = 30 }, Trophies = 13, Gold = { 2 }, Rainbow = { 9 }, Shades = true, Owner = "BIA" },
	[3] = { Treasures = "Prancha=3,TachoOuro=2,BoiaFlamingo=1,Coxinha=1", Guards = { Dog = 3 }, House = 3, Fence = 2, Farm = 6, Pistons = { Ferro = 1, Aco = 2 }, Treadmill = { Tier = 2, Level = 9, Bar = 10 }, Trophies = 22, Gold = { 3, 12 }, Owner = "TINHO" },
	[4] = { Treasures = "@6", Guards = { Dog = 5 }, House = 4, Fence = 3, Farm = 10, Pistons = { Ferro = 1, Aco = 1, Blindado = 2 }, Treadmill = { Tier = 3, Level = 12, Bar = 50 }, Trophies = 99, Gold = { 1, 11, 20, 29, 36 }, Rainbow = { 5, 24, 39 }, Owner = "NINA" },
	[5] = { Treasures = "Prancha=1,TachoOuro=1,CaldoCana=1", Guards = { Dog = 4 }, House = 2, Fence = 3, Farm = 5, Pistons = { Aco = 2 }, Treadmill = { Tier = 5, Level = 80, Bar = 0 }, Trophies = 34, Gold = { 7 }, Owner = "CAIO" },
	[6] = { Treasures = "BoiaFlamingo=1,CaldoCana=1", Guards = { Dog = 0 }, House = 3, Fence = 1, Farm = 9, Pistons = { Blindado = 1, Ferro = 1 }, Open = true, Treadmill = { Tier = 4, Level = 40, Bar = 600 }, Trophies = 27, Owner = "RAFA" },
	[7] = { Treasures = "Coxinha=1", Guards = { Dog = 0 }, House = 4, Fence = 2, Farm = 7, Pistons = { Ferro = 4 }, Treadmill = { Tier = 1, Level = 3, Bar = 20 }, Trophies = 4, Owner = "GUTO" },
}

local args = process.args
if #args < 2 then
	print("uso: lune run plots.luau <lugar.rbxlx> <saída.json>")
	process.exit(1)
end

-- os terrenos que são de um vizinho fora do jogo
local away: { [number]: boolean } = {}
for _, arg in args do
	for n in string.gmatch(string.match(arg, "^vizinhos=([%d,]+)$") or "", "%d+") do
		away[tonumber(n) :: number] = true
	end
end

local game = roblox.deserializePlace(fs.readFile(args[1]))

-- textos dos módulos embutidos no lugar: tudo de ReplicatedStorage.Shared e o PlotBuilder
local sources: { [string]: string } = {}
local shared = game:GetService("ReplicatedStorage"):FindFirstChild("Shared")
for _, m in shared:GetChildren() do
	if m:IsA("ModuleScript") then
		sources[m.Name] = m.Source
	end
end
for _, d in game:GetService("ServerScriptService"):GetDescendants() do
	if d:IsA("ModuleScript") and d.Name == "PlotBuilder" then
		sources.PlotBuilder = d.Source
	end
end
assert(sources.PlotBuilder, "o lugar não tem o PlotBuilder")

-- os modelos do Blender das bases que existem: um Model de mentira (só a Pivot, na origem) em Models3D
local models = roblox.Instance.new("Folder")
models.Name = "Models3D"
local fbx = if sources.HouseLayout and not string.find(args[3] or "vizinhos=", "^vizinhos=") then args[3] else nil -- lugar antigo (sem a planta das casas): só os blocos
local RUNTIME = { "Casa1", "Casa2", "Casa3", "Casa4", "Cerca1", "Cerca2", "Cerca3", "Portao1", "Portao2", "Portao3", "Farm", "Esteira",
	"Porta", "TravaFerro", "TravaAco", "TravaBlindado", "TravaVazia", "Estante" }
for n = 1, 15 do
	table.insert(RUNTIME, "Esteira" .. n) -- a esteira de cada nível (Shared/TreadmillLook)
	table.insert(RUNTIME, "EsteiraTema" .. n) -- a do tema: entra na frente assim que tiver número no Config.Models
	table.insert(RUNTIME, "Maquina" .. n) -- a máquina de dinheiro de cada nível (Shared/MintLook)
end
for _, name in { "ArvoreFlorida", "Banco", "BoiaPato", "CadeiraPraia", "Flores", "FonteNobre", "GuardaSol", "TopiariaBola", "TufoFlores", "Vaso" } do
	table.insert(RUNTIME, name) -- o cantinho do quintal, com a máquina dentro de casa (Config.PlotLook.Corner)
end
for n = 1, 4 do
	table.insert(RUNTIME, "VitrineTesouro" .. n) -- o mostruário dos tesouros de cada casa (Shared/TreasureBook)
end
for n = 1, 8 do -- os oito minérios (Shared/LevelBook)
	table.insert(RUNTIME, "Muralha" .. n)
	table.insert(RUNTIME, "PortaoMinerio" .. n)
	table.insert(RUNTIME, "Predio" .. n)
	table.insert(RUNTIME, "Andar" .. n) -- o pavimento de cada nível dentro do minério
	table.insert(RUNTIME, "Portaria" .. n)
end
for n = 0, 5 do
	table.insert(RUNTIME, "CasinhaCao" .. n) -- a casinha do cachorro de cada nível (Config.HomeGuards)
end
local centers = {} -- modelo → o meio de cada peça dele (models.json, junto dos FBX)
if fbx and fs.isFile(fbx .. "/models.json") then
	for _, row in serde.decode("json", fs.readFile(fbx .. "/models.json")) :: any do
		centers[row.name] = row.part_centers
	end
end
for _, name in RUNTIME do
	if fbx and fs.isFile(fbx .. "/" .. name .. ".fbx") then
		local m = roblox.Instance.new("Model")
		m.Name = name
		local pivot = roblox.Instance.new("Part")
		pivot.Name = "Pivot"
		pivot.Parent = m
		if string.sub(name, 1, 5) == "Cerca" and not sources.GateRules then
			-- lugar antigo: uma folha do portão de mentira (invisível), para o PlotBuilder pôr na peça Gate e deixar a caixa do portão
			-- invisível, como com o modelo de verdade (as folhas aparecem pelo FBX)
			local leaf = roblox.Instance.new("Part")
			leaf.Name = "Portao_000000"
			leaf.Transparency = 1
			leaf.Parent = m
		end
		for part, at in if string.sub(name, 1, 10) == "CasinhaCao" then centers[name] or {} else {} do
			if string.sub(part, 1, 6) == "Placa_" then -- a tábua do nome: o PlotBuilder escreve na frente dela
				local board = roblox.Instance.new("Part")
				board.Name, board.Transparency = part, 1
				board.CFrame = roblox.CFrame.new(at[1], at[2], at[3])
				board.Parent = m
			end
		end
		m.Parent = models
	end
end

local builder, load = Shim.Load(sources, if #models:GetChildren() > 0 then models else nil)
local Config = load("Config")
local glass = sources.HouseLayout and load("HouseLayout").GlassAlpha
local GateRules = sources.GateRules and load("GateRules")
local LevelRules = sources.LevelRules and load("LevelRules")
local LevelBook = sources.LevelBook and load("LevelBook")
for _, arg in args do
	local i = 0
	for n in string.gmatch(string.match(arg, "^niveis=([%d,]+)$") or "", "%d+") do
		i += 1
		LEVELS[i].Farm, LEVELS[i].House = tonumber(n) :: number, 1
	end
end
for _, level in if LevelRules then LEVELS else {} do
	LevelRules.Raise(level)
end
-- as peças do modelo que o nível ainda não deu somem da prévia, como o PlotBuilder faz
local function unseen(name: string, step: number, top: boolean): { [string]: number }
	local alphas = {}
	for part in centers[name] or {} do
		if not LevelRules.Keeps(part, step, top) then
			alphas[part] = 1
		end
	end
	return alphas
end
local plots = game:GetService("Workspace"):FindFirstChild("Plots")
local parts, lights, info, swaps, texts = {}, {}, {}, {}, {}

local function hex(c: any): number
	return math.floor(c.R * 255 + 0.5) * 65536 + math.floor(c.G * 255 + 0.5) * 256 + math.floor(c.B * 255 + 0.5)
end
local function vec(v: any): { number }
	return { math.floor(v.X * 1000 + 0.5) / 1000, math.floor(v.Y * 1000 + 0.5) / 1000, math.floor(v.Z * 1000 + 0.5) / 1000 }
end

local strings = sources.Strings and load("Strings")
local function strings_pt(): any
	return strings.pt
end
-- a estante de troféus: quem tem o quê, e onde cada miniatura fica (as contas do TrophyShelf)
local trophyRules = sources.TrophyRules and load("TrophyRules")
local boxes: { [string]: any } = {}
if trophyRules and fbx and fs.isFile(fbx .. "/models.json") then
	for _, row in serde.decode("json", fs.readFile(fbx .. "/models.json")) do
		boxes[row.name] = row
	end
end
local function trophyItems(data: any): any
	local items = {}
	for i, trophy in if trophyRules then trophyRules.List else {} do
		if i <= (data.Trophies or 0) then
			items[trophy.Item] = if table.find(data.Gold or {}, i) then 2 elseif table.find(data.Rainbow or {}, i) then 3 else 1
		end
	end
	return items
end
local function shelfAlphas(items: any): { [string]: number }
	local off = {}
	local function hide(label: string)
		off[label], off["Perto" .. label] = 1, 1
	end
	for z = 1, trophyRules.Zones do
		if trophyRules.Done(items, z) then
			hide("Pobre" .. z)
		else
			hide("Rico" .. z)
			hide("Enfeite" .. z)
		end
	end
	hide(if trophyRules.Done(items) then "Poste" else "Ouro")
	return off
end
-- a cor de cada rótulo do modelo com o acabamento: 0 sombra, 2 ouro, 3 arco-íris
local function paintOf(row: any, finish: number): { [string]: string }
	local colors, k = {}, 0
	if finish ~= 1 then
		for part in row.part_centers or {} do
			local label, r, g, b = string.match(part, "^([^_]+)_(%x%x)(%x%x)(%x%x)")
			if label and not colors[label] then
				k += 1
				if finish == 0 then
					local c = Config.Trophies.Shade
					colors[label] = ("%02X%02X%02X"):format(c[1], c[2], c[3])
				elseif finish == 2 then
					local light = math.clamp((tonumber(r, 16) + tonumber(g, 16) + tonumber(b, 16)) / 765 - 0.45, 0, 0.55)
					local c = Config.Trophies.Gold
					colors[label] = ("%02X%02X%02X"):format(c[1] + (255 - c[1]) * light, c[2] + (245 - c[2]) * light, c[3] + (204 - c[3]) * light)
				else
					local hue = (k * 0.17) % 1 * 6
					local x = 1 - 0.6 * math.abs(hue % 2 - 1)
					local wheel = { { 1, x, 0.4 }, { x, 1, 0.4 }, { 0.4, 1, x }, { 0.4, x, 1 }, { x, 0.4, 1 }, { 1, 0.4, x } }
					local c = wheel[math.floor(hue) + 1]
					colors[label] = ("%02X%02X%02X"):format(c[1] * 255, c[2] * 255, c[3] * 255)
				end
			end
		end
	end
	return colors
end
local function addShelf(shelf: any, data: any, path: string)
	local items = trophyItems(data)
	local T = Config.Trophies
	local frame = shelf:FindFirstChild("Anchor").CFrame
	for _, trophy in trophyRules.List do
		local finish, row = items[trophy.Item] or (if data.Shades then 0 else nil), boxes[trophy.Model]
		if finish and row then
			local scale = math.min(T.Mini[1] / row.size[1], T.Mini[2] / row.size[2], T.Mini[3] / row.size[3])
			local x, z, _, foot = trophyRules.Spot(trophy)
			local at = frame * roblox.CFrame.new(x, foot, z) * roblox.CFrame.Angles(0, math.pi + math.rad((trophy.Index * 37) % 17 - 8), 0)
				* roblox.CFrame.new(-row.center[1] * scale, -row.min[2] * scale, -row.center[3] * scale)
			local c = { at:GetComponents() }
			table.insert(swaps, { name = trophy.Model, model = path .. "/" .. trophy.Item, pos = { c[1], c[2], c[3] }, yaw = math.deg(math.atan2(c[6], c[4])), scale = scale, colors = paintOf(row, finish), alphas = {} })
		end
	end
	-- a placa (a face de trás da peça Board olha para a rua)
	local board = shelf:FindFirstChild("Board")
	local cf = board.CFrame
	local n, all = trophyRules.Count(items), #trophyRules.List
	local pt = strings_pt()
	local title = if data.Shades then pt.SHELF_SIGN_MINE else (string.gsub(pt.SHELF_SIGN, "{name}", data.Owner or "?"))
	local count = if n >= all then pt.SHELF_COUNT_ALL else (string.gsub(string.gsub(if data.Shades then pt.SHELF_COUNT_MINE else pt.SHELF_COUNT, "{n}", tostring(n)), "{all}", tostring(all)))
	for i, line in { { title, 0.25, 0.44 }, { count, 0.76, 0.4 } } do
		local c = cf * roblox.CFrame.new(0, board.Size.Y * (0.5 - line[2]), board.Size.Z / 2 + 0.02 * i)
		table.insert(texts, { c = vec(c.Position), u = vec(cf.RightVector), v = vec(cf.UpVector), w = board.Size.X * 0.94, h = board.Size.Y * line[3], text = line[1], color = 0x2B2233, font = 38 })
	end
end

-- os tesouros na frente da base (Built.Treasures), como o TreasureStand os põe: os do terreno, a sombra do próximo e a plaquinha
local treasureBook = sources.TreasureBook and load("TreasureBook")
local treasureRules = sources.TreasureRules and load("TreasureRules")
local function treasuresOf(data: any): string
	local text = data.Treasures
	if text == "@6" then -- os seis melhores que existem
		local all = {}
		for _, trophy in trophyRules.List do
			table.insert(all, { Item = trophy.Item, Rate = treasureRules.Rate(trophy.Item) })
		end
		table.sort(all, function(a, b)
			return if a.Rate ~= b.Rate then a.Rate > b.Rate else a.Item < b.Item
		end)
		text = ("%s=3,%s=2,%s=1,%s=1,%s=1,%s=1"):format(all[1].Item, all[2].Item, all[3].Item, all[4].Item, all[5].Item, all[6].Item)
	end
	return text
end
local medals: { [any]: any } = {} -- a disputa da praça: quem leva o estandarte
if treasureRules and treasureRules.Rank then
	local bases = {}
	for index, level in LEVELS do
		if not away[index] then
			table.insert(bases, { Key = level, Id = index, Name = level.Owner, Text = treasuresOf(level) })
		end
	end
	for _, row in treasureRules.Rank(bases) do
		medals[row.Key] = row.Medal
	end
end
local function addTreasures(m: any, data: any, plot: any, path: string)
	local L, stage = treasureBook.Look, treasureBook.Stand[m:GetAttribute("Level")]
	local frame = plot:FindFirstChild("Anchors").CFrame * roblox.CFrame.new(treasureBook.At.X, 0, treasureBook.At.Z)
	local text = treasuresOf(data)
	local list, income = treasureRules.Decode(text), 0
	local rows = {}
	for _, one in list do
		income += one.Rate
		table.insert(rows, { one.Item, one.Finish })
	end
	if data.NextTreasure and #rows < #stage.Spots then
		table.insert(rows, { data.NextTreasure, 0 })
	end
	for place, one in rows do
		local spot = stage.Spots[place]
		local trophy = trophyRules.Of(one[1])
		local row = trophy and boxes[trophy.Model]
		if spot and row then
			local high = if spot[3] > 0 and math.abs(spot[1]) < 1 then L.Low else L.Item[2]
			local scale = math.min(L.Item[1] / row.size[1], high / row.size[2], L.Item[3] / row.size[3])
			local at = frame * roblox.CFrame.new(spot[1], spot[2], spot[3]) * roblox.CFrame.Angles(0, math.pi + math.rad(-spot[1] * L.Turn), 0)
				* roblox.CFrame.new(-row.center[1] * scale, -(if string.sub(trophy.Model, 1, 4) == "Item" then 0.3 else row.min[2]) * scale, -row.center[3] * scale) -- 0,3: a folga dos Item* (ITEM_FLOAT)
			local c = { at:GetComponents() }
			table.insert(swaps, { name = trophy.Model, model = path .. "/" .. place .. one[1], pos = { c[1], c[2], c[3] }, yaw = math.deg(math.atan2(c[6], c[4])), scale = scale, colors = paintOf(row, one[2]), alphas = {} })
		end
	end
	if medals[data] then
		local at = frame * roblox.CFrame.new(table.unpack(treasureBook.Rank.At))
		local c = { at:GetComponents() }
		table.insert(swaps, { name = treasureBook.Rank.Models[medals[data]], model = path .. "/Estandarte", pos = { c[1], c[2], c[3] }, yaw = math.deg(math.atan2(c[6], c[4])), scale = treasureBook.Rank.Scale, colors = {}, alphas = {} })
	end
	local board = m:FindFirstChild("Board")
	local cf = board.CFrame
	table.insert(texts, { c = vec(cf.Position + cf.LookVector * 0.03), u = vec(-cf.RightVector), v = vec(cf.UpVector), w = board.Size.X * 0.94, h = board.Size.Y * 0.86,
		text = (string.gsub(string.gsub(if medals[data] then strings_pt().TREASURE_SIGN_PLACE else strings_pt().TREASURE_SIGN, "{amount}", tostring(income)), "{n}", tostring(medals[data]))), color = L.Ink[1] * 65536 + L.Ink[2] * 256 + L.Ink[3], font = 38 })
end

-- a tela da esteira posada como a tela do jogo a deixa (WorldSigns), em português: o título, a velocidade e a barra
local rules = sources.TreadmillRules and load("TreadmillRules")
local function poseScreen(gui: any, tread: any, skin: string?)
	local panel = gui:FindFirstChild("Panel")
	local bar = panel and panel:FindFirstChild("Bar")
	if not (rules and strings and rules.Progress and strings.pt.TREADMILL_TITLE and bar) then
		return
	end
	local function fill(text: string, args: { [string]: any }): string
		return (string.gsub(text, "{(%w+)}", function(name)
			return tostring(args[name])
		end))
	end
	local speed = rules.Speed(tread.Level)
	local value = if rules.Shown then tostring(rules.Shown(speed)) elseif speed % 1 == 0 then string.format("%d", speed) else (string.gsub(string.format("%.1f", speed), "%.", ",")) -- km/h; as versões antigas, a WalkSpeed
	local look = sources.TreadmillLook and load("TreadmillLook")
	local name = if not look then "" elseif look.NameKey then strings.pt[look.NameKey(look.Stage(tread.Level), nil, skin or "")] else strings.pt["TREAD_NAME_" .. look.Stage(tread.Level)]
	panel.Title.Text = fill(strings.pt.TREADMILL_TITLE, { name = name, tier = tread.Tier, level = tread.Level })
	bar.Speed.Text = fill(if rules.Need(tread.Level) == nil then strings.pt.TREADMILL_SPEED_MAX else strings.pt.TREADMILL_SPEED, { speed = value })
	bar.Fill.Size = roblox.UDim2.fromScale(rules.Progress(tread.Level, tread.Bar), 1)
end

-- cada quadro e texto de um SurfaceGui na face +X (Right) de `part`, no formato dos textos do export.py (o centro, os eixos
-- u e v e o tamanho do pedaço da face), com a cor de fundo (bg), o raio do canto (radius), o contorno (stroke, strokeW), o
-- contorno do texto (textStroke) e a camada (layer = 10 × a profundidade + o ZIndex: os de dentro e de ZIndex maior por cima).
-- A face Right (a da esteira) ou a Back (a placa do vizinho).
local function guiTexts(gui: any, part: any)
	local back = gui.Face == roblox.Enum.NormalId.Back
	local w, h, pps = if back then part.Size.X else part.Size.Z, part.Size.Y, gui.PixelsPerStud
	local cf = part.CFrame
	local normal = if back then -cf.LookVector else cf.RightVector
	local center = cf.Position + normal * ((if back then part.Size.Z else part.Size.X) / 2 + 0.03)
	local u, v = if back then cf.RightVector else cf:VectorToWorldSpace(roblox.Vector3.new(0, 0, -1)), cf.UpVector
	local function walk(obj: any, x: number, y: number, sw: number, sh: number, layer: number)
		for _, child in obj:GetChildren() do
			if child:IsA("GuiObject") then
				local px = x + child.Position.X.Scale * sw + child.Position.X.Offset / pps
				local py = y + child.Position.Y.Scale * sh + child.Position.Y.Offset / pps
				local cw = child.Size.X.Scale * sw + child.Size.X.Offset / pps
				local ch = child.Size.Y.Scale * sh + child.Size.Y.Offset / pps
				if cw > 1e-3 and ch > 1e-3 then
					local order = 10 * layer + child.ZIndex
					local c = center + u * (px + cw / 2 - w / 2) + v * (h / 2 - (py + ch / 2)) + normal * (0.0005 * order)
					local turn = roblox.CFrame.fromAxisAngle(normal, math.rad(-child.Rotation)) -- (o giro do Roblox é no sentido do relógio)
					local item: { [string]: any } = { c = vec(c), u = vec(turn:VectorToWorldSpace(u)), v = vec(turn:VectorToWorldSpace(v)), w = cw, h = ch, layer = order,
						text = if child:IsA("TextLabel") then child.Text else "", color = hex(if child:IsA("TextLabel") then child.TextColor3 else child.BackgroundColor3),
						font = if back and child:IsA("TextLabel") then child.Font.Value else nil,
						portrait = if child:IsA("ImageLabel") then child.Image else nil } -- (o retrato: a prévia não busca a foto de ninguém)
					if child:IsA("TextLabel") and child.TextStrokeTransparency < 1 then
						item.textStroke = hex(child.TextStrokeColor3)
					end
					if child.BackgroundTransparency < 1 then
						item.bg = hex(child.BackgroundColor3)
						local corner = child:FindFirstChildOfClass("UICorner")
						if corner then
							item.radius = corner.CornerRadius.Scale * math.min(cw, ch) + corner.CornerRadius.Offset / pps
						end
						local stroke = child:FindFirstChildOfClass("UIStroke")
						if stroke then
							item.stroke, item.strokeW = hex(stroke.Color), stroke.Thickness / pps
						end
					end
					table.insert(texts, item)
				end
				walk(child, px, py, cw, ch, layer + 1)
			end
		end
	end
	walk(gui, 0, 0, w, h, 1)
end
for _, plot in plots:GetChildren() do
	local index = plot:GetAttribute("Index")
	local data = index and LEVELS[index]
	if data then
		local level = data
		data = table.clone(level)
		data.Trophies = { Items = trophyItems(level), Paid = {} } -- como no save
		if away[index] then
			data.Plate = { Name = level.Owner, Id = index } -- como o Plots.Settle faz
		end
		local built = Shim.Build(builder, plot, index, data)
		local count = 0
		local house = built and built:FindFirstChild("Casa" .. data.House)
		if house then
			-- o frame da casa (HouseLayout): na âncora Door do terreno, no chão
			local anchors = plot:FindFirstChild("Anchors")
			local door = anchors:FindFirstChild("Door").CFrame.Position
			local frame = anchors.CFrame * roblox.CFrame.new(door.X, 0, door.Z)
			local c = { frame:GetComponents() }
			table.insert(swaps, {
				name = house.Name,
				model = "Plot" .. index .. "/Built/" .. house.Name,
				pos = { c[1], c[2], c[3] },
				yaw = math.deg(math.atan2(c[6], c[4])),
				scale = 1,
				colors = {},
				alphas = { Vidro = glass },
			})
		end
		-- Task 27: os outros modelos que o PlotBuilder pôs (o frame é o pivô do clone)
		local function swap(name: string, clone: any, path: string, colors: any, alphas: any)
			local c = { clone.WorldPivot:GetComponents() }
			table.insert(swaps, {
				name = name,
				model = "Plot" .. index .. "/Built/" .. path,
				pos = { c[1], c[2], c[3] },
				yaw = math.deg(math.atan2(c[6], c[4])),
				scale = 1,
				colors = colors,
				alphas = alphas,
			})
		end
		local function broken(name: string) -- o portão que acabou de entrar, arrombado
			local sum, n = { 0, 0, 0 }, 0
			for part, at in centers[name] or { PertoCadeado_ = { 0, 1.5, 0.4 } } do
				if string.find(part, "Cadeado_", 1, true) then
					n += 1
					for k = 1, 3 do
						sum[k] += at[k]
					end
				end
			end
			swaps[#swaps].moves = Shim.GateMoves(Config, GateRules, data.Fence, { sum[1] / n, sum[2] / n, sum[3] / n })
		end
		if built and LevelRules then
			local _, _, step = LevelRules.Ore(data.Farm)
			local tower = built:FindFirstChild("Tower")
			for _, m in if tower then tower:GetChildren() else {} do
				local clone = m:FindFirstChild(m.Name)
				if clone then
					local top = #LevelRules.Floors(data.Farm) == m:GetAttribute("Floor") - 1 or m:GetAttribute("Floor") == 1
					local lift = 0
					for _, f in if top then LevelRules.Floors(data.Farm) else {} do
						lift = f.More * LevelBook.Tower.Extra
					end
					swap(m.Name, clone, "Tower/" .. m.Name, {}, unseen(m.Name, m:GetAttribute("Step"), top and lift == 0))
					if top and lift > 0 then -- o telhado, que sobe com os pavimentos: outra troca, só com ele
						local alphas = unseen(m.Name, m:GetAttribute("Step"), true)
						for part in centers[m.Name] or {} do
							if string.sub(part, 1, 4) ~= "Topo" then
								alphas[part] = 1
							end
						end
						swap(m.Name, clone, "Tower/" .. m.Name .. "/Topo", {}, alphas)
						swaps[#swaps].pos[2] += lift
					end
				end
				for _, extra in m:GetChildren() do
					if string.sub(extra.Name, 1, 5) == "Andar" then
						swap(extra.Name, extra, "Tower/" .. m.Name .. "/" .. extra.Name, {}, {})
					end
				end
			end
			local wall = built:FindFirstChild("Fence")
			for _, clone in if wall then wall:GetChildren() else {} do
				if string.sub(clone.Name, 1, 8) == "Muralha" .. data.Fence then
					local alphas = unseen(clone.Name, step, false)
					for part in centers[clone.Name] or {} do
						if LevelRules.CrossesBack(data.Farm) and string.sub(part, 1, 6) == "Fundo_" then
							alphas[part] = 1
						end
					end
					swap(clone.Name, clone, "Fence/" .. clone.Name, {}, alphas)
				end
			end
			local porch = built:FindFirstChild("Portaria" .. data.Fence)
			if porch then
				local alphas, stake = unseen(porch.Name, step, false), plot:FindFirstChild("Stake")
				alphas.Vidro = LevelBook.Glass
				local c = if stake then stake.Color else nil
				swap(porch.Name, porch, "Portaria/" .. porch.Name, if c then { Cor = ("%02X%02X%02X"):format(c.R * 255 + 0.5, c.G * 255 + 0.5, c.B * 255 + 0.5) } else {}, alphas)
			end
			local leaves = built:FindFirstChild("Gate") and built.Gate:FindFirstChild("PortaoMinerio" .. data.Fence)
			if leaves then
				swap(leaves.Name, leaves, "Gate/" .. leaves.Name, {}, unseen(leaves.Name, step, false))
				if data.Open then
					broken(leaves.Name)
				end
			end
		end
		if built then
			local fence = built:FindFirstChild("Fence")
			local cerca = fence and fence:FindFirstChild("Cerca" .. data.Fence)
			if cerca then
				local alphas = {}
				local look = Config.PlotLook.Fence[2]
				local mesh = ("%02X%02X%02X"):format(look.Mesh[1], look.Mesh[2], look.Mesh[3])
				if data.Fence == 2 then
					alphas.Tela = look.MeshAlpha -- translúcida, como o PlotBuilder deixa
				end
				if GateRules then
					alphas.Portao = 1 -- o portão desenhado na cerca sai
				elseif data.Open then
					alphas.Portao = Config.Gate.OpenTransparency
				elseif data.Fence == 2 then
					alphas["Portao_" .. mesh] = look.MeshAlpha
				end
				swap(cerca.Name, cerca, "Fence/" .. cerca.Name, {}, alphas)
				local gate = built:FindFirstChild("Gate")
				local portao = gate and gate:FindFirstChild("Portao" .. data.Fence)
				if portao then
					local clear = if data.Fence == 2 then { ["FolhaE_" .. mesh] = look.MeshAlpha, ["FolhaD_" .. mesh] = look.MeshAlpha } else {}
					swap(portao.Name, portao, "Gate/" .. portao.Name, {}, clear)
					if data.Open then
						broken(portao.Name)
					end
				end
			end
			for k = 1, 3 do
				local machine = built:FindFirstChild("FarmMachine" .. k)
				local clone = machine and machine:FindFirstChild("Model3D")
				if clone then
					swap("Farm", clone, machine.Name .. "/Model3D", {}, {})
				end
			end
			local mint = built:FindFirstChild("Mint") -- a máquina de dinheiro grande (o Stage fica no modelo)
			for _, child in mint and mint:GetChildren() or {} do
				if child:GetAttribute("Stage") ~= nil then
					swap(child.Name, child, "Mint/" .. child.Name, {}, {})
					swaps[#swaps].scale = mint:GetAttribute("Scale") or 1
				end
			end
			local corner, thing = built:FindFirstChild("Corner"), 0
			for _, child in corner and corner:GetChildren() or {} do
				if child:IsA("Model") then
					thing += 1
					local row = Config.PlotLook.Corner
					swap(child.Name, child, "Corner/" .. thing, {}, row.Clear)
					swaps[#swaps].scale = row.Houses[data.House].Items[thing][5]
				end
			end
			-- a porta da casa e as travas (os pistões): aberta, como o DoorFX deixa na tela
			local porta = built:FindFirstChild("Porta")
			if porta then
				local cor = Config.PlotLook.House[data.House].Door
				local function tone(k: number): string
					return ("%02X%02X%02X"):format(math.floor(cor[1] * k + 0.5), math.floor(cor[2] * k + 0.5), math.floor(cor[3] * k + 0.5))
				end
				swap("Porta", porta, "Porta", { Cor = tone(1), CorEscura = tone(0.78) }, {})
				if data.Open then
					swaps[#swaps].moves = { { label = "", pivot = { -Config.PlotLook.Door.Width / 2, 0, 0 }, axis = "y", deg = Config.Invasion.DoorSwing } }
				end
			end
			for _, child in built:GetChildren() do
				local slot = child:GetAttribute("Slot")
				if slot ~= nil or child.Name == "TravaVazia" then
					swap(child.Name, child, child.Name, {}, {})
					swaps[#swaps].slot = slot
					if data.Open and slot ~= nil then
						local free = Config.FX.Door.Free
						swaps[#swaps].colors.Luz = ("%02X%02X%02X"):format(free[1], free[2], free[3])
						swaps[#swaps].moves = { { label = "Haste", offset = { -Config.PlotLook.Piston.Pull, 0, 0 } } }
					end
				end
			end
			local kennel = built:FindFirstChild("Kennel")
			for _, child in kennel and kennel:GetChildren() or {} do
				if child:GetAttribute("Stage") ~= nil then
					swap(child.Name, child, "Kennel/" .. child.Name, {}, {})
				end
			end
			local board = kennel and kennel:FindFirstChild("NameBoard")
			if board then -- o nome na tábua, na face da frente (-Z)
				local label = board:FindFirstChild("DogName"):FindFirstChild("Text")
				local cf = board.CFrame
				local text = label.Text
				if text == "" and strings then
					text = strings_pt()[label:GetAttribute("TextKey")] or ""
				end
				table.insert(texts, { c = vec(cf.Position + cf.LookVector * 0.03), u = vec(-cf.RightVector), v = vec(cf.UpVector), w = board.Size.X * 0.94, h = board.Size.Y * 0.94, text = text, color = hex(label.TextColor3) })
			end
			local plate = built:FindFirstChild("Plate") -- a placa do vizinho fora do jogo: as duas folhas escritas, na face de trás (+Z)
			for _, sheet in plate and plate:GetChildren() or {} do
				local gui = sheet:FindFirstChild("Writing")
				if gui then
					for _, label in gui:GetChildren() do
						if label:IsA("TextLabel") and label:GetAttribute("TextKey") and strings then
							label.Text = strings_pt()[label:GetAttribute("TextKey")] or label.Text
						end
					end
					guiTexts(gui, sheet)
				end
			end
			local tuft = plate and plate:FindFirstChild("TufoFlores")
			if tuft then
				swap("TufoFlores", tuft, "Plate/TufoFlores", {}, {})
				swaps[#swaps].scale = 0.9
			end
			local tread = built:FindFirstChild("Treadmill")
			local esteira = nil -- o modelo da esteira do nível (o Stage fica nele)
			for _, child in tread and tread:GetChildren() or {} do
				if child:GetAttribute("Stage") ~= nil then
					esteira = child
				end
			end
			local shelf = built:FindFirstChild("Shelf")
			local estante = shelf and shelf:FindFirstChild("Estante")
			if estante and trophyRules then
				swap("Estante", estante, "Shelf/Estante", {}, shelfAlphas(data.Trophies.Items))
				addShelf(shelf, level, "Plot" .. index .. "/Built/Shelf")
			end
			local stand = built:FindFirstChild("Treasures")
			if stand and treasureRules and trophyRules then
				for _, child in stand:GetChildren() do
					if string.match(child.Name, "^VitrineTesouro%d$") then
						swap(child.Name, child, "Treasures/" .. child.Name, {}, {})
					end
				end
				addTreasures(stand, level, plot, "Plot" .. index .. "/Built/Treasures")
			end
			if esteira then
				swap(esteira.Name, esteira, "Treadmill/" .. esteira.Name, {}, {})
			end
			local console = tread and tread:FindFirstChild("Console")
			local screen = console and console:FindFirstChild("TreadmillScreen")
			if screen and data.Treadmill then
				poseScreen(screen, data.Treadmill, tread:GetAttribute("Skin"))
				guiTexts(screen, screen.Adornee or console)
			end
		end
		if built and data.Open then
			Shim.Open(built, Config, GateRules)
		end
		if built then
			for _, part in Shim.Parts(built) do
				count += 1
				local row = Shim.Row(part)
				if row then
					table.insert(parts, row)
				end
			end
			for _, light in Shim.Lights(built) do
				table.insert(lights, light)
			end
		end
		table.insert(info, { index = index, house = data.House, fence = data.Fence, farm = data.Farm, pistons = data.Pistons, open = data.Open == true, parts = count })
	end
end
table.sort(info, function(a, b)
	return a.index < b.index
end)
-- (sem casas do Blender, sem a chave: a tabela vazia sairia como objeto no JSON)
fs.writeFile(args[2], serde.encode("json", { parts = parts, lights = lights, plots = info, swaps = if #swaps > 0 then swaps else nil,
	texts = if #texts > 0 then texts else nil }))
local summary = {}
for _, p in info do
	table.insert(summary, ("%d:%d"):format(p.index, p.parts))
end
print(("%s: %d peças visíveis, %d luzes (peças por terreno %s)"):format(args[2], #parts, #lights, table.concat(summary, " ")))
