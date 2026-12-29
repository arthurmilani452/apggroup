--[[
	PlotBuilder: monta o visual do terreno (casa, porta, pistões, cofre, farm, cercado e portão) a partir dos
	níveis do save. Tudo vai numa pasta "Built" dentro do modelo do terreno; quem usa é o Plots (Plots.Rebuild).
	Os números do visual ficam em Config.PlotLook; tudo é medido no espaço do terreno (âncora Anchors:
	X = tangente, Z = frente, Y = para cima).

	O que o resto do jogo lê (não mude sem mudar quem usa):
	- Built.Door: a porta (BasePart, atributo PlotIndex, grupo DoorPlot<i>). O Invasion gira a porta pelo
	  CFrame (atributo ClosedPivot); os enfeites da porta são soldados nela (WeldConstraint) e giram junto.
	- Built.Piston1..N: uma trava por vaga ocupada, os melhores pistões primeiro (atributo PistonId). Cada uma é
	  uma raiz invisível deitada (o eixo Y local corre ao longo da haste); a haste e a ponta são soldadas nela.
	  O Invasion "desce" a peça pelo Y local (PistonSink): a haste entra de volta no cilindro e libera a porta.
	- Built.Vault: o corpo do cofre (os prompts vão nele). Com Config.Home.On ele fica no palco do salão, em cima do terreno (Shared/HomeLayout), no
	  tamanho grande e invisível: o desenho é da tela de quem está lá dentro (HomeInside).
	- Built.Gate: o portão (atributos GatePlot e Level, o cercado; grupo GatePlot<i>), uma caixa invisível que segura quem não é dono;
	  as duas folhas e o cadeado são filhos dele e só enfeite: quem gira, treme e arromba é a tela de cada um (GateFX). Cada peça
	  que se mexe diz de quem é pelo atributo Leaf (em blocos) ou pelo começo do nome (no modelo Portao<n>): FolhaE, FolhaD, Cadeado
	  ou Argola (com Perto na frente, o miúdo do modelo); todas nascem fechadas.
	- Built.FarmMachine1..3: uma máquina de grana por faixa de nível.
	- Cercado: as peças FenceL, FenceR, FenceBack, FenceFrontL e FenceFrontR ficam na mesma linha de sempre (o Plots mede "dentro do
	  cercado" por Config.PlotLook.Wall) e seguram todo mundo, o dono também: só o vão do portão dá passagem.
	Enfeites não colidem, não são tocados e ficam fora das consultas; peça pequena não faz sombra. Cada peça varia
	±6% no brilho com um sorteio fixo por terreno, e peças encostadas ficam afastadas 0,05 (sem cintilação).

	Se existir um modelo em ReplicatedStorage > Models3D com o nome certo (Casa1..4, Cerca1..3, Farm, Cofre, Porta,
	Trava<Id>, TravaVazia), ele é usado no lugar das peças e fica pivotado na âncora. A Casa<n> (casa com o interior, do Blender) é só
	o visual, na âncora Door: a estrutura em blocos continua colidindo, quase invisível, e os móveis grandes da planta
	(Shared/HouseLayout) ganham uma Hitbox cada (modelHouse).

	Task 27 (bases em 3D por completo), do mesmo jeito: o modelo entra sem colisão e o que colide em blocos fica, quase
	invisível (Config.Combat.WallModelAlpha); os enfeites em blocos saem (keepStructure).
	- Cerca<n>: a tela do alambrado (as peças ..._DiamondPlate) fica translúcida e o muro ganha a luz dos lampiões do portão. O portão
	  desenhado nela (peças Portao_..., as duas folhas numa malha só, que não abre) sai.
	- Portao<n>: as duas folhas, as dobradiças e o cadeado do portão, no frame dele (no chão, no meio do vão, +Z = a rua), dentro da
	  peça Gate. Sem ele, as folhas em blocos, que abrem do mesmo jeito.
	- Built.Mint: a máquina de dinheiro grande (Maquina1 a Maquina15, Shared/MintLook), uma por base; SkinMint troca só ela. Com Config.Home.On ela
	  fica no salão, em cima do terreno (HomeLayout.Machine), menor (o atributo Scale), e o canto dela no quintal vira um jardim (Built.Corner,
	  Look.Corner). Sem o modelo dela, as pequenas de sempre, no quintal:
	- Farm (Built.FarmMachine<k>): a máquina de dinheiro fica como uma âncora do mapa (Swaps): a peça fantasma Anchor no
	  frame da máquina, o clone chamado Model3D, os atributos Pivot_<Rótulo>/Axis_<Rótulo> de cada peça que se mexe
	  (Config.PlotLook.Machine.Moving: o Rolo e a Nota, cada um num Model filho do clone com o pivô no ponto e o UpVector no
	  eixo), Spin e Print. Quem mexe é a Vida no mapa (Task 24).
	- Built.Treadmill: a esteira de velocidade (Esteira1 a Esteira15 pelo nível, SkinTreadmill troca só ela; a parte D faz funcionar) na âncora
	  Treadmill, com o giro e a altura dela (sem a âncora: At, Yaw e Up do Config.PlotLook.Treadmill). Ela fica do lado de fora do muro, em cima
	  do palco do gerador (PalcoEsteira), com o -X, o lado enfeitado, virado para a praça. Tudo dela (blocos, modelo, caixas Body, tela) é
	  montado no frame da âncora: a lona Belt (onde se pisa) e o painel Console colidem, e o Attachment SignPoint do
	  painel é o lugar da placa da esteira: a placa ScreenBoard (invisível, sem colisão) com a tela (SurfaceGui
	  TreadmillScreen da Console: o título e a barra, que a tela de cada jogador preenche; o servidor, Game/Treadmill, faz a
	  lona rolar e publica o estado no modelo).
	- Built.Shelf: a estante de troféus (Config.Trophies, o modelo Estante), no salão da casa por dentro ou, com ele desligado, encostada na casa
	  do lado direito da porta (TrophyRules.At): a peça fantasma Anchor no frame dela (no chão, a frente +Z), a placa fantasma Board (o texto é
	  da tela), a caixa Body que não deixa atravessar e o clone, sem as peças que não valem agora (skinShelf). As miniaturas são da tela
	  (TrophyShelf); SkinShelf troca só ela.
	- Placa do vizinho (Built.Plate, só com data.Plate: a casa de quem está fora do jogo, Game/Neighbors): do lado do portão, por fora do muro.
	- Casinha do cachorro (Built.Kennel, Config.HomeGuards): no gramado, a do nível dele (CasinhaCao0 = ainda sem cachorro), com o nome na tábua. A Anchor
	  é onde ele deita, com a porta às costas; SkinKennel troca só ela.
	As peças novas em blocos usam a cor exata (sem sorteio): o resto da base sorteia as mesmas cores de antes.
	Modelo que ainda não chegou (LoadAsset lento): o Built leva o atributo WaitingModels com os nomes que tinham ID em
	Config.Models e ficaram em blocos; PlotBuilder.Waits(built, nome) diz se esse nome falta, e o Plots refaz o terreno quando
	ele chega.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local HouseLayout = require(ReplicatedStorage.Shared.HouseLayout)
local HomeGuardRules = require(ReplicatedStorage.Shared.HomeGuardRules)
local HomeLayout = require(ReplicatedStorage.Shared.HomeLayout)
local HomeRules = require(ReplicatedStorage.Shared.HomeRules)
local LevelBook = require(ReplicatedStorage.Shared.LevelBook)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Rng = require(ReplicatedStorage.Shared.Rng)
local MintLook = require(ReplicatedStorage.Shared.MintLook)
local RivalRules = require(ReplicatedStorage.Shared.RivalRules)
local TreadmillLook = require(ReplicatedStorage.Shared.TreadmillLook)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)
local TreasureBook = require(ReplicatedStorage.Shared.TreasureBook)
local TrophyRules = require(ReplicatedStorage.Shared.TrophyRules)

local PlotBuilder = {}

local Look = Config.PlotLook
local Gap = Config.Plots.PieceGap
local SINK = -Look.Sink -- pé das coisas que tocam o chão
local FT = Look.FloorTop -- piso da casa e da varanda

local UP = CFrame.Angles(0, 0, math.pi / 2) -- cilindro em pé (o cilindro do Roblox deita no eixo X)
local ALONG_Z = CFrame.Angles(0, math.pi / 2, 0) -- cilindro (ou peça) deitado no eixo Z
local SMALL = 3 -- peça com o maior lado abaixo disso não faz sombra

type Opts = {
	solid: boolean?, -- colide e entra nas consultas (paredes, pisos, telhado, cercado, portão, porta)
	group: string?, -- grupo de colisão
	exact: boolean?, -- cor sem variação (neon, ouro)
	shadow: boolean?, -- força fazer (ou não) sombra
	shape: string?, -- "Cylinder" ou "Ball"
	wedge: boolean?, -- WedgePart
	alpha: number?, -- transparência
	weld: BasePart?, -- solda nesta peça (desancorada, gira com ela)
}

-- uma montagem: o CFrame do terreno, o sorteio das cores e a pasta Built
type Ctx = { base: CFrame, rng: any, built: Folder, index: number, stake: Color3? } -- stake = a cor do terreno

local NONE: Opts = {}
local SOLID: Opts = { solid = true }
local EXACT: Opts = { exact = true }

local function groupName(kind: string, index: number): string
	return Config.Plots.Groups[kind] .. index
end

local function tint(ctx: Ctx, rgb: { number }, exact: boolean?): Color3
	local k = if exact then 1 else 1 + ctx.rng:NextNumber(-Look.Jitter, Look.Jitter)
	local function ch(v: number): number
		return math.clamp(math.floor(v * k + 0.5), 0, 255)
	end
	return Color3.fromRGB(ch(rgb[1]), ch(rgb[2]), ch(rgb[3]))
end

local function darker(rgb: { number }, k: number): { number }
	return { rgb[1] * k, rgb[2] * k, rgb[3] * k }
end

-- Peça no espaço do terreno: cf é relativo à âncora (ctx.base)
local function put(ctx: Ctx, parent: Instance, name: string, size: Vector3, cf: CFrame, rgb: { number }, mat: string, o: Opts?): BasePart
	local opts = o or NONE
	local p: BasePart = if opts.wedge then Instance.new("WedgePart") else Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = ctx.base * cf
	p.Color = tint(ctx, rgb, opts.exact)
	p.Material = (Enum.Material :: any)[mat]
	if opts.shape then
		(p :: Part).Shape = (Enum.PartType :: any)[opts.shape]
	end
	if opts.alpha then
		p.Transparency = opts.alpha
	end
	local solid = opts.solid == true
	p.CanCollide = solid
	p.CanQuery = solid
	p.CanTouch = solid
	if opts.shadow ~= nil then
		p.CastShadow = opts.shadow
	else
		p.CastShadow = math.max(size.X, size.Y, size.Z) >= SMALL
	end
	p.CollisionGroup = opts.group or "Default"
	if opts.weld then
		p.Anchored = false
		p.Massless = true
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = opts.weld
		weld.Part1 = p
		weld.Parent = p
	else
		p.Anchored = true
	end
	p.Parent = parent
	return p
end

-- Bloco alinhado ao terreno, pelo centro e pelo tamanho
local function box(ctx: Ctx, parent: Instance, name: string, x: number, y: number, z: number, sx: number, sy: number, sz: number, rgb: { number }, mat: string, o: Opts?): BasePart
	return put(ctx, parent, name, Vector3.new(sx, sy, sz), CFrame.new(x, y, z), rgb, mat, o)
end

-- Bloco pelos cantos (x0..x1, y0..y1, z0..z1)
local function span(ctx: Ctx, parent: Instance, name: string, x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, rgb: { number }, mat: string, o: Opts?): BasePart
	return box(ctx, parent, name, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, math.abs(x1 - x0), math.abs(y1 - y0), math.abs(z1 - z0), rgb, mat, o)
end

-- Cilindro: cf diz onde fica o centro e para onde aponta o eixo (eixo X do cf)
local function cyl(ctx: Ctx, parent: Instance, name: string, cf: CFrame, length: number, diameter: number, rgb: { number }, mat: string, o: Opts?): BasePart
	local opts = table.clone(o or NONE)
	opts.shape = "Cylinder"
	return put(ctx, parent, name, Vector3.new(length, diameter, diameter), cf, rgb, mat, opts)
end

local function ball(ctx: Ctx, parent: Instance, name: string, x: number, y: number, z: number, diameter: number, rgb: { number }, mat: string, o: Opts?): BasePart
	local opts = table.clone(o or NONE)
	opts.shape = "Ball"
	return put(ctx, parent, name, Vector3.new(diameter, diameter, diameter), CFrame.new(x, y, z), rgb, mat, opts)
end

local function light(part: BasePart)
	local l = Instance.new("PointLight")
	l.Color = Color3.fromRGB(Look.Lamp.Color[1], Look.Lamp.Color[2], Look.Lamp.Color[3])
	l.Range = Look.Lamp.Range
	l.Brightness = Look.Lamp.Brightness
	l.Shadows = false
	l.Parent = part
end

local function model(parent: Instance, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

-- Os modelos que o Build procurou em Models3D e não achou, mas que têm ID em Config.Models (ainda podem chegar: LoadAsset
-- lento, revisão final M4). Vão no atributo WaitingModels do Built (nomes separados por vírgula); o Plots refaz o terreno
-- quando um deles entra em Models3D (PlotBuilder.Waits), como o Swaps faz nas âncoras do mapa.
local waiting: { [string]: boolean } = {}

-- o modelo já carregado, ou nil: em ReplicatedStorage ou, as esteiras dos níveis, só no servidor (Models)
local function templateOf(name: string): Instance?
	for _, place in { ReplicatedStorage :: Instance, ServerStorage } do
		local folder = place:FindFirstChild("Models3D")
		local template = folder and folder:FindFirstChild(name)
		if template then
			return template
		end
	end
	return nil
end

-- Modelo de Models3D (clone) pivotado em cf; nil se não existir. Peças ficam ancoradas; com solid == false, sem colisão,
-- sem toque e fora das consultas. Modelo do mapa (Casa<n>): a origem é a peça Pivot desenhada no Blender (o Models.Prepare
-- põe o pivô do Model no centro da caixa), as peças vão para cf a partir dela e a Pivot sai.
local function swapModel(name: string, cf: CFrame, parent: Instance, solid: boolean, group: string?): Instance?
	local template = templateOf(name)
	if not template then
		local id = Config.Models[name]
		if type(id) == "number" and id > 0 then
			waiting[name] = true
		end
		return nil
	end
	local clone = template:Clone()
	local pivot = clone:FindFirstChild("Pivot", true)
	local origin = if pivot and pivot:IsA("BasePart") then pivot.CFrame else nil
	if pivot then
		pivot:Destroy()
	end
	local parts: { BasePart } = {}
	if clone:IsA("BasePart") then
		table.insert(parts, clone)
	end
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(parts, d)
		end
	end
	for _, p in parts do
		p.Anchored = true
		if not solid then
			p.CanCollide = false
			p.CanTouch = false
			p.CanQuery = false
		end
		if group then
			p.CollisionGroup = group
		end
		if string.sub(p.Name, 1, 5) == "Perto" then -- o miúdo (Config.FX.Near): sombra que ninguém nota e o celular paga
			p.CastShadow = false
		end
		if origin then
			p.CFrame = cf * origin:ToObjectSpace(p.CFrame)
		end
	end
	if origin then
		if clone:IsA("Model") then
			clone.WorldPivot = cf
		end
	elseif clone:IsA("Model") then
		clone:PivotTo(cf)
	elseif clone:IsA("BasePart") then
		clone.CFrame = cf
	end
	clone.Parent = parent
	return clone
end

-- Com o modelo do Blender fazendo o visual (Task 27): das peças em blocos de `m` (menos as do clone) fica só o que colide,
-- quase invisível e sem sombra (Config.Combat.WallModelAlpha: abaixo do SeeThrough, segura golpe e tiro como antes), e os
-- enfeites saem
local function keepStructure(m: Instance, clone: Instance)
	local decor = {}
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") and d ~= clone and not d:IsDescendantOf(clone) then
			if d.CanCollide then
				d.Transparency = Config.Combat.WallModelAlpha
				d.CastShadow = false
			else
				table.insert(decor, d)
			end
		end
	end
	for _, d in decor do
		d:Destroy()
	end
end

-- as peças do clone cujo nome começa com o rótulo (<Rótulo>_<RRGGBB>[_<Material>])
local function labeled(clone: Instance, label: string): { BasePart }
	local prefix = label .. "_"
	local list = {}
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") and string.sub(d.Name, 1, #prefix) == prefix then
			table.insert(list, d)
		end
	end
	return list
end

-- o que o nível ainda não deu sai do clone (LevelRules.Keeps): o começo do nome diz a partir de que passo do minério a peça aparece
local function stepped(clone: Instance, step: number, top: boolean)
	local out = {}
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") and not LevelRules.Keeps(d.Name, step, top) then
			table.insert(out, d)
		end
	end
	for _, d in out do
		d:Destroy()
	end
end

-- o frame com a origem em `at` e o UpVector em `up` (de tamanho 1), o RightVector o de `frame` (ou a frente dele, se o
-- eixo for o lado), sem a parte no eixo: o mesmo do Swaps.AxisFrame (as peças que se mexem das âncoras do mapa)
local function axisFrame(at: Vector3, up: Vector3, frame: CFrame): CFrame
	local ref = frame.RightVector
	if math.abs(ref:Dot(up)) > 0.9 then
		ref = frame.LookVector
	end
	local right = (ref - up * ref:Dot(up)).Unit
	return CFrame.fromMatrix(at, right, up)
end

-- Os melhores pistões primeiro, até o número de vagas (mesma regra da Formulas.Security)
local function topPistons(pistons: { [string]: number }, slots: number): { string }
	local list: { { id: string, points: number } } = {}
	for id, count in pistons do
		local def = Config.Pistons[id]
		if def and def.Enabled and count > 0 then
			for _ = 1, math.min(count, slots) do
				table.insert(list, { id = id, points = def.Points })
			end
		end
	end
	table.sort(list, function(a, b)
		if a.points ~= b.points then
			return a.points > b.points
		end
		return a.id < b.id
	end)
	local out = {}
	for i = 1, math.min(slots, #list) do
		out[i] = list[i].id
	end
	return out
end

local function houseLevel(data: any): number
	local level = math.floor(tonumber(data.House) or 1)
	local best = 1
	for n in Look.House do
		if n <= level and n > best then
			best = n
		end
	end
	return best
end

local function machineCount(farmLevel: number): number
	for _, row in Look.FarmMachines do
		if farmLevel >= row.From then
			return row.Count
		end
	end
	return 1
end

-- posição da âncora no espaço do terreno (Attachment.CFrame já é relativo à peça Anchors)
local function anchorLocal(anchors: Instance, name: string): Vector3?
	local att = anchors:FindFirstChild(name)
	if not att or not att:IsA("Attachment") then
		return nil
	end
	return (att :: Attachment).CFrame.Position
end

-- o lugar da esteira no espaço do terreno, com o giro e a altura do palco; num mapa sem a âncora Treadmill, os do Config
local function treadmillFrame(anchors: Instance): CFrame
	local att = anchors:FindFirstChild("Treadmill")
	if att and att:IsA("Attachment") then
		return att.CFrame
	end
	local T = Look.Treadmill
	return CFrame.new(T.At[1], T.Up, T.At[2]) * CFrame.Angles(0, math.rad(T.Yaw), 0)
end

---------------------------------------------------------------------
-- Casa
---------------------------------------------------------------------

-- medidas da casa do nível (frente na âncora Door)
type House = {
	look: any,
	x0: number, -- centro em X (o da porta)
	f: number, -- z da fachada (face de fora da parede da frente)
	back: number, -- z da face de fora do fundo
	ow: number, -- largura do vão da porta
	oh: number, -- topo do vão da porta
	ceiling: number, -- teto do térreo (onde a luminária pendura)
}

local function houseOf(lv: number, door: Vector3): House
	local look = Look.House[lv]
	local oh = FT + Gap + Look.Door.Height + Gap
	local ceiling = if look.Floors >= 2 then look.H / 2 - Look.FloorSlab / 2 else look.H
	-- a fachada fica 0,05 atrás da âncora: a borda do pátio de concreto (world.py) passa na âncora
	local f = door.Z - Gap
	return { look = look, x0 = door.X, f = f, back = f - look.D, ow = Look.Door.Width + 2 * Gap, oh = oh, ceiling = ceiling }
end

-- CFrame no centro de uma face da casa, com +Z local para fora: "Front", "Back", "Left", "Right".
-- u corre ao longo da face (na frente e no fundo é X; nas laterais é Z, a partir do meio da casa).
local function faceCF(h: House, face: string, u: number, y: number): CFrame
	local W, D = h.look.W, h.look.D
	if face == "Front" then
		return CFrame.new(h.x0 + u, y, h.f)
	elseif face == "Back" then
		return CFrame.new(h.x0 + u, y, h.back) * CFrame.Angles(0, math.pi, 0)
	elseif face == "Right" then
		return CFrame.new(h.x0 + W / 2, y, h.f - D / 2 + u) * CFrame.Angles(0, math.pi / 2, 0)
	end
	return CFrame.new(h.x0 - W / 2, y, h.f - D / 2 + u) * CFrame.Angles(0, -math.pi / 2, 0)
end

-- Janela (ou porta de vidro, door = true): fundo do cômodo aceso, vidro, moldura em 4 barras, cruz e peitoril.
-- cf = centro da janela na face da parede, +Z para fora.
local function window(ctx: Ctx, parent: Instance, cf: CFrame, w: number, h: number, trim: { number }, trimMat: string, flowers: boolean?, door: boolean?)
	local fr = Look.Window.Frame
	local function at(x: number, y: number, z: number): CFrame
		return cf * CFrame.new(x, y, z)
	end
	put(ctx, parent, "Room", Vector3.new(w, h, 0.13), at(0, 0, 0.015), Look.Window.Room, "SmoothPlastic", { shadow = false })
	put(ctx, parent, "Glass", Vector3.new(w, h, 0.06), at(0, 0, 0.12), Look.Window.Glass, "Glass", { alpha = Look.Window.GlassAlpha, shadow = false, exact = true })
	put(ctx, parent, "Frame", Vector3.new(w + 2 * fr, fr, 0.3), at(0, h / 2 + fr / 2, 0.1), trim, trimMat)
	put(ctx, parent, "Frame", Vector3.new(w + 2 * fr, fr, 0.3), at(0, -(h / 2 + fr / 2), 0.1), trim, trimMat)
	put(ctx, parent, "Frame", Vector3.new(fr, h, 0.3), at(-(w / 2 + fr / 2), 0, 0.1), trim, trimMat)
	put(ctx, parent, "Frame", Vector3.new(fr, h, 0.3), at(w / 2 + fr / 2, 0, 0.1), trim, trimMat)
	put(ctx, parent, "Mullion", Vector3.new(0.14, h, 0.07), at(0, 0, 0.185), trim, trimMat)
	put(ctx, parent, "Mullion", Vector3.new(w, 0.14, 0.05), at(0, if door then h * 0.18 else 0, 0.18), trim, trimMat)
	if door then
		return
	end
	local sillY = -(h / 2 + fr + 0.1)
	put(ctx, parent, "Sill", Vector3.new(w + 2 * fr + 0.4, 0.2, 0.5), at(0, sillY, 0.2), Look.Window.Sill, "Concrete")
	if flowers then
		local boxY = sillY - 0.1 - Gap - 0.3
		put(ctx, parent, "FlowerBox", Vector3.new(w + 0.2, 0.6, 0.6), at(0, boxY, 0.35), trim, trimMat)
		local color = Look.Flowers[ctx.rng:NextInt(1, #Look.Flowers)]
		put(ctx, parent, "Flowers", Vector3.new(w, 0.35, 0.45), at(0, boxY + 0.3 + 0.175, 0.35), color, "Grass", { shadow = false })
	end
end

-- Paredes, piso, soleira e laje do segundo andar (colidem)
local function buildShell(ctx: Ctx, m: Model, h: House)
	local look = h.look
	local t = Look.Wall
	local W, D, H = look.W, look.D, look.H
	local x0, f = h.x0, h.f
	local mat, wall = look.Material, look.Wall
	local wy, wh = (H + SINK) / 2, H - SINK
	box(ctx, m, "WallL", x0 - W / 2 + t / 2, wy, f - D / 2, t, wh, D, wall, mat, SOLID)
	box(ctx, m, "WallR", x0 + W / 2 - t / 2, wy, f - D / 2, t, wh, D, wall, mat, SOLID)
	box(ctx, m, "WallBack", x0, wy, h.back + t / 2, W - 2 * t, wh, t, wall, mat, SOLID)
	local seg = (W - 2 * t - h.ow) / 2
	box(ctx, m, "WallFrontL", x0 - (h.ow / 2 + seg / 2), wy, f - t / 2, seg, wh, t, wall, mat, SOLID)
	box(ctx, m, "WallFrontR", x0 + (h.ow / 2 + seg / 2), wy, f - t / 2, seg, wh, t, wall, mat, SOLID)
	span(ctx, m, "Lintel", x0 - h.ow / 2, x0 + h.ow / 2, h.oh, H, f - t, f, wall, mat, SOLID)
	span(ctx, m, "Floor", x0 - W / 2 + t, x0 + W / 2 - t, Gap, FT, f - D + t, f - t, Look.Floor, "WoodPlanks", SOLID)
	span(ctx, m, "Threshold", x0 - h.ow / 2, x0 + h.ow / 2, SINK, FT, f - t, f, look.Trim, "Concrete", SOLID)
	if look.Floors >= 2 then
		box(ctx, m, "Floor2", x0, H / 2, f - D / 2, W - 2 * t, Look.FloorSlab, D - 2 * t, Look.Floor, "WoodPlanks", SOLID)
	end
end

-- Telhado de duas águas: empenas (cunhas na cor da parede), duas placas inclinadas com beiral, fiadas de telha,
-- cumeeira, testeiras nas bordas e chaminé
local function buildRoof(ctx: Ctx, m: Model, h: House)
	local look, R = h.look, Look.Roof
	local W, D, H, rise = look.W, look.D, look.H, look.Rise
	local x0, f = h.x0, h.f
	local half = D / 2
	local zr = f - half -- cumeeira
	local alpha = math.atan(rise / half)
	local slope = math.sqrt(half * half + rise * rise)
	local T = R.Thick
	put(ctx, m, "Gable", Vector3.new(W, rise, half), CFrame.new(x0, H + rise / 2, zr + half / 2) * CFrame.Angles(0, math.pi, 0), look.Wall, look.Material, { solid = true, wedge = true })
	put(ctx, m, "Gable", Vector3.new(W, rise, half), CFrame.new(x0, H + rise / 2, zr - half / 2), look.Wall, look.Material, { solid = true, wedge = true })
	local ext = R.Eave / math.cos(alpha) -- beiral, medido ao longo da água
	local s0 = T * math.tan(alpha) -- passa da cumeeira até as faces de cima se encontrarem
	local length = slope + ext + s0
	local wide = W + 2 * R.Gable
	local bands = darker(look.Roof, 0.82)
	for _, side in { 1, -1 } do
		-- u: descendo a água para fora; n: normal para cima e para fora
		local u = Vector3.new(0, -math.sin(alpha), side * math.cos(alpha))
		local n = Vector3.new(0, math.cos(alpha), side * math.sin(alpha))
		local rot = CFrame.Angles(side * alpha, 0, 0)
		local ridge = Vector3.new(x0, H + rise, zr)
		local function on(s: number, lift: number): CFrame
			return CFrame.new(ridge + u * s + n * lift) * rot
		end
		put(ctx, m, "Roof", Vector3.new(wide, T, length), on((slope + ext - s0) / 2, T / 2 + 0.02), look.Roof, look.RoofMaterial, SOLID)
		for k = 1, 3 do
			put(ctx, m, "RoofRow", Vector3.new(wide - 0.3, 0.14, 0.5), on(slope * k / 4, T + 0.02 + 0.07), bands, look.RoofMaterial, { shadow = false })
		end
		put(ctx, m, "Fascia", Vector3.new(wide + 0.5, 0.75, 0.25), on(slope + ext + 0.125 - Gap, T / 2 - 0.08), look.Trim, look.TrimMaterial)
		for _, sx in { -1, 1 } do
			local cf = on((slope + ext - s0) / 2, T / 2 - 0.08) + Vector3.new(sx * (wide / 2 + 0.075), 0, 0)
			put(ctx, m, "Barge", Vector3.new(0.25, 0.75, length), cf, look.Trim, look.TrimMaterial)
		end
	end
	local apex = H + rise + (T + 0.02) / math.cos(alpha)
	cyl(ctx, m, "Ridge", CFrame.new(x0, apex - R.Ridge * 0.2, zr), wide + 0.2, R.Ridge, bands, look.RoofMaterial)
	-- chaminé na água de trás, do lado direito
	local cx, cz = x0 + W / 2 - 2.4, zr - half * 0.45
	local top = H + rise + 1.3
	if look.Chimney == "Pipe" then
		cyl(ctx, m, "Chimney", CFrame.new(cx, (H + 0.5 + top + 0.3) / 2, cz) * UP, top + 0.3 - (H + 0.5), 0.5, Look.Piston.Dark, "Metal")
		cyl(ctx, m, "ChimneyCap", CFrame.new(cx, top + 0.3, cz) * UP, 0.3, 0.85, Look.Piston.Dark, "Metal")
	elseif look.Chimney == "Brick" then
		span(ctx, m, "Chimney", cx - 0.8, cx + 0.8, H + 0.3, top, cz - 0.8, cz + 0.8, Look.Brick, "Brick", { shadow = true })
		span(ctx, m, "ChimneyCap", cx - 1, cx + 1, top, top + 0.35, cz - 1, cz + 1, look.Trim, "Concrete")
		span(ctx, m, "ChimneyHole", cx - 0.55, cx + 0.55, top + 0.35, top + 0.45, cz - 0.55, cz + 0.55, { 30, 30, 34 }, "SmoothPlastic", EXACT)
	end
	-- respiro (ou óculo) no meio de cada empena
	for _, face in { "Left", "Right" } do
		local cf = faceCF(h, face, 0, H + rise * 0.36)
		if look.Floors >= 2 then
			cyl(ctx, m, "Vent", cf * CFrame.new(0, 0, 0.06) * ALONG_Z, 0.22, 1.7, look.Trim, look.TrimMaterial)
			cyl(ctx, m, "Vent", cf * CFrame.new(0, 0, 0.16) * ALONG_Z, 0.12, 1.15, Look.Window.Glass, "Glass", { exact = true })
		else
			put(ctx, m, "Vent", Vector3.new(1.5, 1.1, 0.25), cf * CFrame.new(0, 0, 0.075), look.Trim, look.TrimMaterial)
			put(ctx, m, "Vent", Vector3.new(1.0, 0.65, 0.1), cf * CFrame.new(0, 0, 0.25), { 52, 52, 58 }, "SmoothPlastic", { exact = true })
		end
	end
end

-- Rodapé de pedra, cantos (tábuas, cantoneiras ou pilastras) e faixa entre os andares
local function buildTrim(ctx: Ctx, m: Model, h: House)
	local look = h.look
	local W, H = look.W, look.H
	local x0, f, back = h.x0, h.f, h.back
	local plinthTop = 0
	if look.Plinth then
		plinthTop = 0.9
		local c = look.Plinth
		local door = h.ow / 2 + 0.5
		-- frente e fundo param dentro das faixas dos lados (os cantos são delas)
		local xin = W / 2 - 0.1
		span(ctx, m, "Plinth", x0 - xin, x0 - door, SINK + Gap, plinthTop, f - 0.1, f + 0.25, c, "Slate")
		span(ctx, m, "Plinth", x0 + door, x0 + xin, SINK + Gap, plinthTop, f - 0.1, f + 0.25, c, "Slate")
		span(ctx, m, "Plinth", x0 - xin, x0 + xin, SINK + Gap, plinthTop, back - 0.25, back + 0.1, c, "Slate")
		for _, s in { -1, 1 } do
			local xi, xo = x0 + s * (W / 2 - 0.15), x0 + s * (W / 2 + 0.2)
			span(ctx, m, "Plinth", xi, xo, SINK + 2 * Gap, plinthTop + Gap, back - 0.2, f + 0.2, c, "Slate")
		end
	end
	local corners = look.Corners
	local bottom = if look.Plinth then plinthTop + Gap * 2 else SINK + Gap
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			-- canto (x, z) e o sentido para dentro da casa (ix, iz)
			local x = x0 + sx * W / 2
			local z = if sz > 0 then f else back
			local ix, iz = -sx, -sz
			if corners == "Boards" then
				span(ctx, m, "Corner", x + sx * 0.15, x + ix * 0.45, bottom, H - Gap, z + sz * 0.15, z + iz * 0.45, look.Trim, look.TrimMaterial)
			elseif corners == "Pilasters" then
				span(ctx, m, "Corner", x + sx * 0.2, x + ix * 0.7, bottom, H - Gap, z + sz * 0.2, z + iz * 0.7, look.Trim, look.TrimMaterial)
			elseif corners == "Quoins" then
				local qh = 0.85
				local rows = math.floor((H - Gap - bottom) / qh)
				for r = 0, rows - 1 do
					local long = r % 2 == 0
					local ex, ez = if long then 1.3 else 0.65, if long then 0.65 else 1.3
					local y0 = bottom + r * qh
					span(ctx, m, "Quoin", x + sx * 0.12, x + ix * (ex - 0.12), y0, y0 + qh, z + sz * 0.12, z + iz * (ez - 0.12), look.Trim, look.TrimMaterial)
				end
			end
		end
	end
	if look.Floors >= 2 then
		-- faixa entre os andares (morre dentro das pilastras)
		local y0, y1 = H / 2 - 0.3, H / 2 + 0.3
		span(ctx, m, "Band", x0 - W / 2 + 0.7, x0 + W / 2 - 0.7, y0, y1, f - Gap, f + 0.15, look.Trim, look.TrimMaterial)
		span(ctx, m, "Band", x0 - W / 2 + 0.7, x0 + W / 2 - 0.7, y0, y1, back - 0.15, back + Gap, look.Trim, look.TrimMaterial)
		for _, s in { -1, 1 } do
			span(ctx, m, "Band", x0 + s * (W / 2 - Gap), x0 + s * (W / 2 + 0.15), y0, y1, back + 0.7, f - 0.7, look.Trim, look.TrimMaterial)
		end
	end
end

-- Batente da porta, lâmpada da varanda, varanda (toldo, telhadinho ou sacada) e plantas
local function buildFront(ctx: Ctx, m: Model, h: House)
	local look = h.look
	local W, H = look.W, look.H
	local x0, f, ow, oh = h.x0, h.f, h.ow, h.oh
	local tr = Look.Door.Trim
	-- batente: ombreiras e verga em volta do vão
	local jx = ow / 2 - Gap
	span(ctx, m, "DoorTrim", x0 - jx - tr, x0 - jx, FT, oh + tr, f - Gap, f + 0.3, look.Trim, look.TrimMaterial)
	span(ctx, m, "DoorTrim", x0 + jx, x0 + jx + tr, FT, oh + tr, f - Gap, f + 0.3, look.Trim, look.TrimMaterial)
	span(ctx, m, "DoorTrim", x0 - jx, x0 + jx, oh - Gap, oh + tr, f - Gap, f + 0.3, look.Trim, look.TrimMaterial)
	-- lâmpada à direita da porta (acima das luzes das vagas)
	local lx = x0 + ow / 2 + tr + 1.3
	local ly = oh + 0.2
	span(ctx, m, "LampArm", lx - 0.15, lx + 0.15, ly + 0.2, ly + 0.5, f - Gap, f + 0.55, Look.Piston.Dark, "Metal")
	light(span(ctx, m, "Lamp", lx - 0.3, lx + 0.3, ly - 0.35, ly + 0.2, f + 0.25, f + 0.85, Look.Lamp.Color, "Neon", EXACT))
	local porch = look.Porch
	if porch == "Awning" then
		span(ctx, m, "Landing", x0 - 2.6, x0 + 2.6, SINK, FT, f, f + 1.8, { 150, 150, 146 }, "Concrete", SOLID)
		local top = oh + tr + 0.35
		local tilt = math.rad(14)
		put(ctx, m, "Awning", Vector3.new(6, 0.15, 2.2), CFrame.new(x0, top - math.sin(tilt) * 1.1, f + math.cos(tilt) * 1.1) * CFrame.Angles(tilt, 0, 0), look.Roof, look.RoofMaterial)
		for _, s in { -1, 1 } do
			put(ctx, m, "AwningBrace", Vector3.new(0.2, 0.8, 0.8), CFrame.new(x0 + s * 2.6, top - 0.75, f + 0.4 + Gap) * CFrame.Angles(0, math.pi, 0), look.Trim, look.TrimMaterial, { wedge = true })
		end
		-- caixote e tambor do lado de fora
		span(ctx, m, "Crate", x0 - W / 2 - 1.5, x0 - W / 2 - 0.3, SINK, 0.9, f - 3.4, f - 2.2, { 160, 120, 74 }, "WoodPlanks", { shadow = true })
		cyl(ctx, m, "Drum", CFrame.new(x0 - W / 2 - 1.0, (SINK + 1.3) / 2, f - 4.6) * UP, 1.3 - SINK, 1.1, { 70, 110, 150 }, "Metal")
	elseif porch == "Gable" then
		local deckMat = if look.Material == "Brick" then "Concrete" else "WoodPlanks"
		local deck = if look.Material == "Brick" then { 176, 172, 164 } else darker(look.Wall, 0.85)
		local pd, hw = 2.6, 3.4
		span(ctx, m, "Landing", x0 - hw, x0 + hw, SINK, FT, f, f + pd, deck, deckMat, SOLID)
		local yb = oh + tr + 0.1
		local postW = if look.Material == "Brick" then 0.8 else 0.45
		local postC = if look.Material == "Brick" then Look.Brick else look.Trim
		local postM = if look.Material == "Brick" then "Brick" else look.TrimMaterial
		for _, s in { -1, 1 } do
			local px = x0 + s * (hw - 0.5)
			span(ctx, m, "PorchPost", px - postW / 2, px + postW / 2, FT, yb, f + pd - 0.4 - postW / 2, f + pd - 0.4 + postW / 2, postC, postM)
		end
		span(ctx, m, "PorchBeam", x0 - hw, x0 + hw, yb, yb + 0.4, f + pd - 0.65, f + pd - 0.15, look.Trim, look.TrimMaterial)
		-- telhadinho de duas águas com a cumeeira para a frente (o triângulo branco aparece de frente)
		local rp, depth, wh = 1.1, pd + 0.3, hw
		local y0 = yb + 0.4
		for _, s in { -1, 1 } do
			put(ctx, m, "PorchGable", Vector3.new(depth, rp, wh), CFrame.new(x0 - s * wh / 2, y0 + rp / 2, f + depth / 2) * CFrame.Angles(0, s * math.pi / 2, 0), look.Trim, look.TrimMaterial, { wedge = true })
		end
		local beta = math.atan(rp / wh)
		local slope = math.sqrt(rp * rp + wh * wh)
		local ext = 0.5 / math.cos(beta)
		for _, s in { -1, 1 } do
			-- desce a água para o lado s; o centro fica no meio da água, 0,15 acima dela
			local u = Vector3.new(s * math.cos(beta), -math.sin(beta), 0)
			local n = Vector3.new(s * math.sin(beta), math.cos(beta), 0)
			local c = Vector3.new(x0, y0 + rp, f + depth / 2 + 0.25) + u * ((slope + ext) / 2) + n * 0.17
			put(ctx, m, "PorchRoof", Vector3.new(slope + ext + 0.3, 0.3, depth + 0.5), CFrame.new(c) * CFrame.Angles(0, 0, -s * beta), look.Roof, look.RoofMaterial)
		end
	elseif porch == "Balcony" then
		local pd, hw = 3.4, 4.4
		span(ctx, m, "Landing", x0 - hw + 0.2, x0 + hw - 0.2, SINK, FT, f, f + pd, { 214, 208, 198 }, "Marble", SOLID)
		local sy0, sy1 = H / 2 - 0.35, H / 2 + 0.15 -- laje da sacada
		for _, s in { -1, 1 } do
			cyl(ctx, m, "Column", CFrame.new(x0 + s * (hw - 0.7), (FT + sy0) / 2, f + pd - 0.5) * UP, sy0 - FT, 0.8, look.Trim, look.TrimMaterial, { shadow = true })
		end
		span(ctx, m, "Balcony", x0 - hw, x0 + hw, sy0, sy1, f, f + pd, look.Trim, "Concrete", SOLID)
		-- guarda-corpo: pilaretes nos cantos, corrimão em cima e embaixo e balaústres
		local rail = look.Trim
		local px, pz = hw - 0.2, f + pd - 0.2
		for _, s in { -1, 1 } do
			span(ctx, m, "RailPost", x0 + s * px - 0.175, x0 + s * px + 0.175, sy1, sy1 + 1.4, pz - 0.175, pz + 0.175, rail, "SmoothPlastic")
			span(ctx, m, "Rail", x0 + s * px - 0.15, x0 + s * px + 0.15, sy1 + 1.05, sy1 + 1.3, f + 0.1, pz - 0.15, rail, "SmoothPlastic")
			span(ctx, m, "Rail", x0 + s * px - 0.12, x0 + s * px + 0.12, sy1 + 0.2, sy1 + 0.35, f + 0.1, pz - 0.15, rail, "SmoothPlastic")
			for k = 1, 2 do
				local z = f + 0.1 + (pz - 0.15 - f - 0.1) * k / 3
				span(ctx, m, "Baluster", x0 + s * px - 0.09, x0 + s * px + 0.09, sy1 + 0.35, sy1 + 1.05, z - 0.09, z + 0.09, rail, "SmoothPlastic")
			end
		end
		span(ctx, m, "Rail", x0 - px + 0.05, x0 + px - 0.05, sy1 + 1.05, sy1 + 1.3, pz - 0.15, pz + 0.15, rail, "SmoothPlastic")
		span(ctx, m, "Rail", x0 - px + 0.05, x0 + px - 0.05, sy1 + 0.2, sy1 + 0.35, pz - 0.12, pz + 0.12, rail, "SmoothPlastic")
		for k = 1, 7 do
			local x = x0 - px + 2 * px * k / 8
			span(ctx, m, "Baluster", x - 0.09, x + 0.09, sy1 + 0.35, sy1 + 1.05, pz - 0.09, pz + 0.09, rail, "SmoothPlastic")
		end
		-- porta de vidro da sacada
		local dw, dh = 2.6, 4.4
		local fy = H / 2 + Look.FloorSlab / 2 + Gap + Look.Window.Frame + dh / 2
		window(ctx, m, faceCF(h, "Front", 0, fy), dw, dh, look.Trim, look.TrimMaterial, false, true)
	end
	-- arbustos nos cantos da fachada (um bloco grande e um menor, mais claro, em cima)
	for _, s in { -1, 1 } do
		local bx = x0 + s * (W / 2 - 1.2)
		span(ctx, m, "Bush", bx - 1.0, bx + 1.0, SINK + Gap, 0.78, f + 0.35, f + 1.75, Look.Bush, "Grass")
		if s > 0 then -- à esquerda fica baixo: em cima dele passam os cilindros das travas
			span(ctx, m, "Bush", bx - 0.45, bx + 0.75, 0.78, 1.3, f + 0.6, f + 1.45, { Look.Bush[1] * 1.2, Look.Bush[2] * 1.15, Look.Bush[3] * 1.1 }, "Grass")
		end
	end
end

local function buildWindows(ctx: Ctx, m: Model, h: House)
	local look = h.look
	local w, wh = look.Window[1], look.Window[2]
	local storey = if look.Floors >= 2 then look.H / 2 else look.H
	local y1 = FT + 3.4 + (wh - 2.6) / 4
	for _, u in look.Front do
		window(ctx, m, faceCF(h, "Front", u, y1), w, wh, look.Trim, look.TrimMaterial, look.Flowers)
	end
	local upper = storey + Look.FloorSlab / 2 + 3.6
	for _, u in look.Upper or {} do
		window(ctx, m, faceCF(h, "Front", u, upper), w, wh, look.Trim, look.TrimMaterial, look.Flowers)
	end
	local D = look.D
	for _, face in { "Left", "Right" } do
		for k = 1, look.Side do
			local u = if look.Side == 1 then 0 else D * (k - 1.5) * 0.42
			window(ctx, m, faceCF(h, face, u, y1), w, wh, look.Trim, look.TrimMaterial, false)
			if look.Floors >= 2 then
				window(ctx, m, faceCF(h, face, u, upper), w, wh, look.Trim, look.TrimMaterial, false)
			end
		end
	end
	if look.Patch then
		-- remendos de zinco nas laterais do barraco
		put(ctx, m, "Patch", Vector3.new(3, 2.4, 0.12), faceCF(h, "Left", -4.5, 2.4) * CFrame.new(0, 0, 0.03), look.Patch, "CorrodedMetal")
		put(ctx, m, "Patch", Vector3.new(2.4, 3, 0.12), faceCF(h, "Right", 4.8, 3.2) * CFrame.new(0, 0, 0.03), look.Patch, "CorrodedMetal")
	end
end

-- Luminária no teto em cima do cofre (dá para ver pela porta aberta e pelas janelas à noite)
local function buildCeilingLamp(ctx: Ctx, m: Model, h: House, vault: Vector3)
	local top = h.ceiling
	local z = vault.Z + 0.3
	cyl(ctx, m, "LampCord", CFrame.new(vault.X, top - 0.6, z) * UP, 1.2, 0.08, Look.Piston.Dark, "SmoothPlastic", EXACT)
	cyl(ctx, m, "LampShade", CFrame.new(vault.X, top - 1.35, z) * UP, 0.45, 1.3, { 60, 120, 90 }, "SmoothPlastic")
	light(ball(ctx, m, "LampBulb", vault.X, top - 1.6, z, 0.5, Look.Lamp.Color, "Neon", EXACT))
end

local function buildHouse(ctx: Ctx, h: House, vault: Vector3): Model
	local m = model(ctx.built, "House")
	buildShell(ctx, m, h)
	buildRoof(ctx, m, h)
	buildTrim(ctx, m, h)
	buildWindows(ctx, m, h)
	buildFront(ctx, m, h)
	buildCeilingLamp(ctx, m, h, vault)
	return m
end

-- Com o modelo Casa<n> do Blender (sem colisão) fazendo o visual: da casa em blocos fica só o que colide (paredes, pisos,
-- telhado, varanda), quase invisível (Config.Combat.WallModelAlpha: abaixo do SeeThrough, então segura golpe e tiro como
-- antes) e sem sombra; os enfeites saem. Da planta (HouseLayout, no frame da casa: na âncora Door, no chão): uma Hitbox
-- para cada móvel grande (a escada é uma rampa, WedgePart alta no +Z local, girada para o lado da Ramp) e uma luz em cada
-- lâmpada. O vidro do modelo (Vidro_...) fica transparente.
local RAMP_YAW = { ["+z"] = 0, ["-x"] = -math.pi / 2, ["-z"] = math.pi, ["+x"] = math.pi / 2 }

local function modelHouse(ctx: Ctx, m: Model, lv: number, frame: CFrame, clone: Instance)
	local decor = {}
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") then
			if d.CanCollide then
				d.Transparency = Config.Combat.WallModelAlpha
				d.CastShadow = false
			else
				table.insert(decor, d)
			end
		end
	end
	for _, d in decor do
		d:Destroy()
	end
	for _, it in HouseLayout.Items[lv] do
		if it.Solid then
			local c, s = HouseLayout.Box(lv, it)
			local cf = frame * CFrame.new(c[1], c[2], c[3])
			local size = Vector3.new(s[1], s[2], s[3])
			if it.Ramp then
				local yaw = RAMP_YAW[it.Ramp]
				cf *= CFrame.Angles(0, yaw, 0)
				if math.abs(math.sin(yaw)) > 0.5 then
					size = Vector3.new(s[3], s[2], s[1])
				end
			end
			local hitbox = put(ctx, m, "Hitbox", size, cf, { 255, 255, 255 }, "SmoothPlastic", { solid = true, alpha = 1, shadow = false, wedge = it.Ramp ~= nil })
			hitbox.CanTouch = false
		end
	end
	for i, l in HouseLayout.Lights[lv] do
		light(put(ctx, m, "Light", Vector3.new(0.2, 0.2, 0.2), frame * CFrame.new(l.X, l.Y, l.Z), Look.Lamp.Color, "SmoothPlastic", { alpha = 1, shadow = false }))
		if i == 1 then
			-- a lanterna da porta: um globo de vidro em volta da lâmpada do modelo
			local g = Look.Lamp.Glass
			put(ctx, m, "LampGlass", Vector3.new(g.Size, g.Size, g.Size), frame * CFrame.new(l.X, l.Y, l.Z), g.Color, "Glass", { shape = "Ball", alpha = g.Alpha, shadow = false })
		end
	end
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") and string.sub(d.Name, 1, 6) == "Vidro_" then
			d.Transparency = HouseLayout.GlassAlpha
		end
	end
end

---------------------------------------------------------------------
-- Porta e travas (pistões)
---------------------------------------------------------------------

local function buildDoor(ctx: Ctx, h: House, lv: number)
	local d = Look.Door
	local look = Look.House[lv]
	local cy = FT + Gap + d.Height / 2
	local cz = h.f - Look.Wall / 2 + 0.15 -- dentro do vão, um pouco para trás da fachada
	local cf = CFrame.new(h.x0, cy, cz)
	local door = put(ctx, ctx.built, "Door", Vector3.new(d.Width, d.Height, d.Thick), cf, look.Door, d.Material, { solid = true, group = groupName("Door", ctx.index), shadow = true })
	door:SetAttribute("PlotIndex", ctx.index)
	local skin = swapModel("Porta", ctx.base * cf, ctx.built, false)
	if skin then
		door.Transparency = 1
		for label, rgb in { Cor = look.Door, CorEscura = darker(look.Door, 0.78) } do -- a cor da porta de cada casa
			for _, part in labeled(skin, label) do
				part.Color = Color3.fromRGB(rgb[1], rgb[2], rgb[3])
			end
		end
		return
	end
	-- almofadas, maçaneta e espelho (soldados: giram com a porta)
	local front = d.Thick / 2
	local panel = darker(look.Door, 0.86)
	local weld: Opts = { weld = door }
	put(ctx, door, "DoorPanel", Vector3.new(d.Width - 1.2, 2.1, 0.1), cf * CFrame.new(0, 1.35, front + 0.01), panel, d.Material, weld)
	put(ctx, door, "DoorPanel", Vector3.new(d.Width - 1.2, 2.3, 0.1), cf * CFrame.new(0, -1.35, front + 0.01), panel, d.Material, weld)
	put(ctx, door, "DoorPlate", Vector3.new(0.3, 0.75, 0.08), cf * CFrame.new(d.Width / 2 - 0.45, -0.1, front + 0.03), d.Knob, "Metal", { weld = door, exact = true })
	put(ctx, door, "DoorKnob", Vector3.new(0.38, 0.38, 0.38), cf * CFrame.new(d.Width / 2 - 0.45, -0.1, front + 0.25), d.Knob, "Metal", { weld = door, exact = true, shape = "Ball" })
end

-- Uma trava por vaga ocupada: cilindro na parede à esquerda da porta (cor do tipo, faixa amarela, boca escura),
-- haste cromada atravessando a porta até o encaixe do lado direito. Do lado direito, uma luz por vaga
-- (verde = ocupada, vermelha = vazia).
local function buildPistons(ctx: Ctx, h: House, data: any, slots: number)
	local pl = Look.Piston
	local locks = model(ctx.built, "Locks")
	local list = topPistons(data.Pistons or {}, slots)
	local x0, f, ow = h.x0, h.f, h.ow
	local trim = Look.Door.Trim
	local len, rodD, barD = pl.Size[2], pl.Size[1], pl.Barrel
	local zc = f + 0.4 + barD / 2 -- eixo das travas, na frente do batente
	local xEnd = x0 - ow / 2 - Gap -- boca do cilindro (no batente esquerdo)
	-- a haste começa `inside` dentro do cilindro: recolhida (PistonSink), a ponta fica rente à boca
	local inside = len * (1 - Config.Invasion.PistonSink) + Gap
	local barrelLen = math.ceil((len * Config.Invasion.PistonSink + inside + 0.1) * 10) / 10 -- a haste recolhida cabe nele
	local rod0 = xEnd - inside
	local function rowY(k: number): number
		return FT + pl.First + (k - 1) * pl.Spacing
	end
	local dressed: { [number]: boolean } = {} -- as vagas com modelo (o encaixe e a luz são dele)
	for k, id in list do
		local y = rowY(k)
		local color = pl.Colors[id] or pl.Colors.Ferro
		local mid = rod0 + len / 2
		-- raiz invisível: o Y local corre ao longo da haste, apontando para a direita (Invasion desce no Y local)
		local rootCF = CFrame.new(mid, y, zc) * CFrame.Angles(0, 0, -math.pi / 2)
		local root = put(ctx, ctx.built, "Piston" .. k, Vector3.new(rodD, len, rodD), rootCF, color, "Metal", { shadow = false })
		root.Transparency = 1
		root:SetAttribute("PistonId", id)
		-- o modelo (o tambor, a haste e o encaixe) no frame do meio do vão, na altura da haste, a frente +Z; quem mexe a haste é a tela (DoorFX)
		local skin = swapModel("Trava" .. id, ctx.base * CFrame.new(x0, y, zc), ctx.built, false)
		if skin then
			skin:SetAttribute("Slot", k)
			skin:SetAttribute("PistonId", id)
			dressed[k] = true
		else
			cyl(ctx, root, "Rod", CFrame.new(mid, y, zc), len, rodD, pl.Rod, "Metal", { weld = root, shadow = true })
			cyl(ctx, root, "RodTip", CFrame.new(rod0 + len - 0.2, y, zc), 0.4, rodD + 0.25, color, "Metal", { weld = root })
			local b0 = xEnd - barrelLen
			cyl(ctx, locks, "Barrel", CFrame.new((b0 + xEnd) / 2, y, zc), barrelLen, barD, color, "Metal", { shadow = true })
			cyl(ctx, locks, "BarrelCap", CFrame.new(b0 + 0.2, y, zc), 0.4, barD + 0.14, pl.Dark, "Metal")
			cyl(ctx, locks, "Gland", CFrame.new(xEnd - 0.15, y, zc), 0.3, barD + 0.1, pl.Dark, "Metal")
			cyl(ctx, locks, "Stripe", CFrame.new(xEnd - 0.75, y, zc), 0.4, barD + 0.06, pl.Stripe, "SmoothPlastic", EXACT)
			span(ctx, locks, "Mount", (b0 + xEnd) / 2 - 0.35, (b0 + xEnd) / 2 + 0.35, y - 0.25, y + 0.25, f - Gap, f + 0.45, pl.Dark, "Metal")
			local tipEnd = rod0 + len
			span(ctx, locks, "Catch", tipEnd + Gap, tipEnd + Gap + 0.6, y - 0.42, y + 0.42, f + 0.35, zc + barD / 2, pl.Dark, "Metal")
		end
	end
	local bare = 0
	for k = 1, slots do
		if not list[k] and swapModel("TravaVazia", ctx.base * CFrame.new(x0, rowY(k), zc), ctx.built, false) then
			dressed[k] = true
		end
		bare += if dressed[k] then 0 else 1
	end
	if bare == 0 then
		locks:Destroy()
		return
	end
	-- luzes das vagas (do lado direito da porta, atrás dos encaixes)
	local lx = x0 + ow / 2 + trim + 0.65
	local y0, y1 = rowY(1) - 0.5, rowY(slots) + 0.5
	span(ctx, locks, "SlotPlate", lx - 0.25, lx + 0.25, y0, y1, f - Gap, f + 0.2, pl.Dark, "Metal")
	for k = 1, slots do
		local y = rowY(k)
		local on = list[k] ~= nil
		span(ctx, locks, "SlotLight", lx - 0.16, lx + 0.16, y - 0.16, y + 0.16, f + 0.2, f + 0.36, if on then pl.On else pl.Off, "Neon", EXACT)
	end
end

---------------------------------------------------------------------
-- Cofre
---------------------------------------------------------------------

-- Cofre redondo de desenho: corpo (a peça Vault), porta redonda com aro dourado, segredo e alavanca,
-- dobradiças, pés, tapete, barras de ouro em cima e maços de notas do lado
local function buildVault(ctx: Ctx, vault: Vector3)
	local v = Look.Vault
	if Config.Home.On then
		local big, at = HomeRules.Vault()
		local cf = CFrame.new(at[1], HomeLayout.Up + at[2], HomeLayout.DoorZ + at[3])
		local body = put(ctx, ctx.built, "Vault", Vector3.new(big[1], big[2], big[3]), cf, v.Color, v.Material, { solid = true, shadow = false })
		body.Transparency = 1
		body:SetAttribute("PlotIndex", ctx.index)
		return
	end
	local size = Vector3.new(v.Size[1], v.Size[2], v.Size[3])
	local x, z = vault.X, vault.Z
	local rug = 0.06
	local bottom = FT + rug + v.Feet
	local cy = bottom + size.Y / 2
	local cf = CFrame.new(x, cy, z)
	local part = put(ctx, ctx.built, "Vault", size, cf, v.Color, v.Material, { solid = true, shadow = true })
	part:SetAttribute("PlotIndex", ctx.index)
	if swapModel("Cofre", ctx.base * cf, ctx.built, false) then
		part.Transparency = 1
		return
	end
	local m = model(ctx.built, "Safe")
	span(ctx, m, "Rug", x - 2.6, x + 2.6, FT, FT + rug, z - 2.1, z + 2.9, v.Rug, "Fabric", { shadow = false })
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			local fx, fz = x + sx * (size.X / 2 - 0.4), z + sz * (size.Z / 2 - 0.4)
			span(ctx, m, "Foot", fx - 0.25, fx + 0.25, FT + rug, bottom, fz - 0.25, fz + 0.25, v.Dark, "Metal")
		end
	end
	local face = z + size.Z / 2
	local dy = cy + 0.1
	cyl(ctx, m, "VaultRim", CFrame.new(x, dy, face + 0.05) * ALONG_Z, 0.2, 2.8, v.Gold, "Metal", EXACT)
	cyl(ctx, m, "VaultDoor", CFrame.new(x, dy, face + 0.27) * ALONG_Z, 0.25, 2.5, v.Front, "Metal")
	cyl(ctx, m, "VaultDial", CFrame.new(x, dy + 0.15, face + 0.48) * ALONG_Z, 0.18, 1.0, v.Dial, "Metal", EXACT)
	cyl(ctx, m, "VaultKnob", CFrame.new(x, dy + 0.15, face + 0.62) * ALONG_Z, 0.12, 0.4, v.Dark, "Metal")
	span(ctx, m, "VaultTick", x - 0.05, x + 0.05, dy + 0.5, dy + 0.62, face + 0.57, face + 0.6, { 255, 255, 255 }, "SmoothPlastic", EXACT)
	span(ctx, m, "VaultLever", x + 0.75, x + 0.95, dy - 0.75, dy + 0.05, face + 0.4, face + 0.55, v.Dark, "Metal")
	ball(ctx, m, "VaultLeverKnob", x + 0.85, dy + 0.12, face + 0.5, 0.36, v.Gold, "Metal", EXACT)
	for _, k in { -1, 1 } do
		cyl(ctx, m, "Hinge", CFrame.new(x - 1.3, dy + k * 0.6, face + 0.2) * UP, 0.5, 0.3, v.Dark, "Metal")
	end
	-- ouro em cima e notas do lado
	local top = cy + size.Y / 2
	span(ctx, m, "GoldBar", x - 0.95, x - 0.05, top, top + 0.35, z - 0.3, z + 0.2, v.Gold, "Metal")
	span(ctx, m, "GoldBar", x + 0.05, x + 0.95, top, top + 0.35, z - 0.3, z + 0.2, v.Gold, "Metal")
	span(ctx, m, "GoldBar", x - 0.45, x + 0.45, top + 0.35, top + 0.7, z - 0.25, z + 0.15, v.Gold, "Metal")
	local bills = Look.Machine.Bills
	span(ctx, m, "Cash", x + 1.9, x + 2.4, FT + rug, FT + rug + 0.6, z + 0.6, z + 1.7, bills, "SmoothPlastic")
	span(ctx, m, "Cash", x + 1.95, x + 2.45, FT + rug, FT + rug + 0.35, z - 0.7, z + 0.4, bills, "SmoothPlastic")
end

---------------------------------------------------------------------
-- Farm
---------------------------------------------------------------------

-- Máquina de grana (a frente olha +X, o caminho do meio): base, corpo, tambor com luz verde, painel com faixa
-- Neon, bandeja com maços de notas, engrenagem, botões e chaminé
local function buildMachine(ctx: Ctx, m: Model, x: number, z: number)
	local M = Look.Machine
	local d, bh, w = M.Size[1], M.Size[2], M.Size[3]
	local body = M.BodyColor
	local y0 = FT + Gap -- pé do corpo, em cima da base
	span(ctx, m, "Base", x - d / 2 - 0.3, x + d / 2 + 0.3, SINK, FT, z - w / 2 - 0.2, z + w / 2 + 0.2, M.Base, "Concrete", SOLID)
	local b = span(ctx, m, "Body", x - d / 2, x + d / 2, y0, y0 + bh, z - w / 2, z + w / 2, body, "Metal", SOLID)
	b.CastShadow = true
	local top = y0 + bh
	cyl(ctx, m, "Hood", CFrame.new(x, top, z) * ALONG_Z, w - 0.2, d, darker(body, 1.15), "Metal")
	-- tubo de luz verde aparecendo na frente do tambor (a "janela" da impressora)
	cyl(ctx, m, "Tube", CFrame.new(x + d / 2 - 0.3, top + 0.35, z) * ALONG_Z, w - 1.2, 0.6, M.Light, "Neon", EXACT)
	span(ctx, m, "Trim", x - d / 2 - Gap, x + d / 2 + Gap, top - 0.35, top - Gap * 2, z - w / 2 - Gap, z + w / 2 + Gap, M.TrimColor, "SmoothPlastic")
	span(ctx, m, "Panel", x + d / 2 - Gap, x + d / 2 + 0.15, y0 + 0.45, top - 0.5, z - w / 2 + 0.4, z + w / 2 - 0.4, darker(body, 0.7), "Metal")
	span(ctx, m, "Slot", x + d / 2 + 0.15, x + d / 2 + 0.25, top - 0.9, top - 0.75, z - w / 2 + 0.8, z + w / 2 - 0.8, M.Light, "Neon", EXACT)
	-- bandeja e maços (notas com cinta de papel)
	local ty = y0 + 0.75
	span(ctx, m, "Tray", x + d / 2 + 0.15, x + d / 2 + 1.5, ty, ty + 0.2, z - w / 2 + 0.5, z + w / 2 - 0.5, M.TrimColor, "Metal")
	for _, s in { -1, 1 } do
		local cz = z + s * 0.75
		local h = if s > 0 then 0.55 else 0.4
		span(ctx, m, "Bills", x + d / 2 + 0.35, x + d / 2 + 1.3, ty + 0.2, ty + 0.2 + h, cz - 0.55, cz + 0.55, M.Bills, "SmoothPlastic")
		if s > 0 then
			span(ctx, m, "BillBand", x + d / 2 + 0.6, x + d / 2 + 0.9, ty + 0.2 + Gap, ty + 0.2 + h + Gap, cz - 0.6, cz + 0.6, M.Band, "SmoothPlastic")
		end
	end
	-- engrenagem dourada na lateral, botões e chaminé
	cyl(ctx, m, "Gear", CFrame.new(x - 0.2, y0 + 1.2, z + w / 2 + 0.1) * ALONG_Z, 0.2, 1.6, M.TrimColor, "Metal")
	for k, c in { Look.Piston.On, Look.Piston.Off } do
		local bz = z - w / 2 + 0.75 + (k - 1) * 0.55
		span(ctx, m, "Button", x + d / 2 + 0.15, x + d / 2 + 0.27, y0 + 0.5, y0 + 0.7, bz - 0.15, bz + 0.15, c, "Neon", EXACT)
	end
	cyl(ctx, m, "Pipe", CFrame.new(x - d / 2 + 0.5, top + 0.6, z - w / 2 + 0.6) * UP, 1.6, 0.45, darker(body, 0.8), "Metal")
end

-- A Farm do Blender (Task 27) numa máquina em blocos já montada em `m`: o modelo faz o visual (sem colisão), a base e o
-- corpo em blocos ficam colidindo, quase invisíveis, e os enfeites saem. A máquina fica como uma âncora do mapa (Swaps), para
-- a Vida no mapa achar pelos nomes de sempre: a peça fantasma Anchor no frame dela (cf, no espaço do terreno), o clone
-- chamado Model3D, os atributos Pivot_<Rótulo> (o ponto no frame da máquina) e Axis_<Rótulo> (o eixo) de cada peça que se
-- mexe, com as peças <Rótulo>_... num Model <Rótulo> dentro do clone (o pivô no ponto, o UpVector no eixo), e Spin e Print.
local function modelMachine(ctx: Ctx, m: Model, cf: CFrame, clone: Instance)
	local M = Look.Machine
	keepStructure(m, clone)
	local frame = ctx.base * cf
	for label, mv in M.Moving do
		local point = Vector3.new(mv.Point[1], mv.Point[2], mv.Point[3])
		local axis = Vector3.new(mv.Axis[1], mv.Axis[2], mv.Axis[3]).Unit
		m:SetAttribute("Pivot_" .. label, point)
		m:SetAttribute("Axis_" .. label, axis)
		local parts = labeled(clone, label)
		if #parts > 0 then
			local group = Instance.new("Model")
			group.Name = label
			for _, part in parts do
				part.Parent = group
			end
			group.WorldPivot = axisFrame(frame:PointToWorldSpace(point), frame:VectorToWorldSpace(axis), frame)
			group.Parent = clone
		end
	end
	m:SetAttribute("Spin", M.Spin)
	m:SetAttribute("Print", M.Print)
	clone.Name = "Model3D"
	put(ctx, m, "Anchor", Vector3.new(0.2, 0.2, 0.2), cf, { 255, 255, 255 }, "SmoothPlastic", { alpha = 1, shadow = false, exact = true })
end

-- caixas que colidem, quase invisíveis, no lugar do corpo do modelo (os Body de antes saem): { X0, X1, Z0, Z1, Top } no frame dele, vezes scale
local function solidBoxes(m: Instance, frame: CFrame, boxes: { { number } }, scale: number)
	for _, child in m:GetChildren() do
		if child.Name == "Body" then
			child:Destroy()
		end
	end
	for _, b in boxes do
		local p = Instance.new("Part")
		p.Name = "Body"
		p.Anchored = true
		p.CastShadow = false
		p.Transparency = Config.Combat.WallModelAlpha
		p.Size = Vector3.new(b[2] - b[1], b[5], b[4] - b[3]) * scale
		p.CFrame = frame * CFrame.new((b[1] + b[2]) / 2 * scale, b[5] / 2 * scale, (b[3] + b[4]) / 2 * scale)
		p.Parent = m
	end
end

-- qual das máquinas o save mostra
local function mintStage(data: any): number
	local stats = data.Stats
	return MintLook.Stage(tonumber(data.Farm) or 1, tonumber(data.MintLook), type(stats) == "table" and tonumber(stats.Delivered) or 0)
end

-- Built.Mint, a máquina de dinheiro grande (Maquina1 a Maquina15, Shared/MintLook), uma por base: a peça fantasma Anchor no frame dela (no
-- chão, a frente +X, o caminho do meio), as caixas Body que colidem e o clone com o atributo Stage. O atributo Level (o nível da farm) diz à
-- tela quanto ela rende e o Scale, o tamanho dela no salão; quem gira, pisca, faz as notas voarem e a esconde de quem está fora da casa é a tela
-- de cada um (MintFX)
local function skinMint(m: Model, frame: CFrame, stage: number, scale: number): Instance?
	local clone = swapModel(MintLook.Model(stage), frame, m, false)
	if clone then
		if clone:IsA("Model") and scale ~= 1 then
			clone:ScaleTo(scale) -- o pivô é o frame dela: cresce e encolhe a partir do chão
		end
		clone:SetAttribute("Stage", stage)
		solidBoxes(m, frame, Look.Mint.Stages[stage].Bodies, scale)
	end
	return clone
end

local function buildMint(ctx: Ctx, farm: Vector3, data: any): boolean
	local m = Instance.new("Model")
	m.Name = "Mint"
	local cf, scale = CFrame.new(farm), 1
	if Config.Home.On then
		local room = HomeLayout.Machine
		cf = CFrame.new(room.X, HomeLayout.Up, HomeLayout.DoorZ + room.Z) * CFrame.Angles(0, math.rad(room.Yaw), 0)
		scale = room.Scale
	end
	if not skinMint(m, ctx.base * cf, mintStage(data), scale) then
		m:Destroy()
		return false
	end
	m:SetAttribute("Scale", scale)
	put(ctx, m, "Anchor", Vector3.new(0.2, 0.2, 0.2), cf, { 255, 255, 255 }, "SmoothPlastic", { alpha = 1, shadow = false, exact = true })
	m:SetAttribute("Level", math.clamp(math.floor(tonumber(data.Farm) or 1), 1, Config.Farm.MaxLevel))
	m.Parent = ctx.built
	return true
end

-- Built.Corner: o canto que a máquina deixou no quintal quando foi para dentro de casa (Look.Corner), com o jardim daquela casa
local function buildCorner(ctx: Ctx, farm: Vector3, level: number)
	local look = Look.Corner.Houses[level]
	local m, frame = Instance.new("Model"), ctx.base * CFrame.new(farm)
	m.Name = "Corner"
	for _, item in look.Items do
		local clone = swapModel(item[1], frame * CFrame.new(item[2], 0, item[3]) * CFrame.Angles(0, math.rad(item[4]), 0), m, false)
		if clone and clone:IsA("Model") and item[5] ~= 1 then
			clone:ScaleTo(item[5])
		end
		for label, alpha in if clone then Look.Corner.Clear else {} do
			for _, part in labeled(clone :: Instance, label) do
				part.Transparency = alpha
			end
		end
	end
	if #m:GetChildren() == 0 then
		m:Destroy() -- os modelos ainda não chegaram
		return
	end
	solidBoxes(m, frame, look.Bodies, 1)
	m.Parent = ctx.built
end

-- sem o modelo da máquina grande no grupo: as máquinas pequenas de sempre
local function buildFarm(ctx: Ctx, farm: Vector3, farmLevel: number)
	local count = machineCount(farmLevel)
	local offsets = { 0, -1, 1 }
	for k = 1, count do
		local z = farm.Z + offsets[k] * Look.FarmSpacing
		local m = Instance.new("Model")
		m.Name = "FarmMachine" .. k
		local cf = CFrame.new(farm.X, 0, z)
		buildMachine(ctx, m, farm.X, z)
		local clone = swapModel("Farm", ctx.base * cf, m, false)
		if clone then
			modelMachine(ctx, m, cf, clone)
		end
		m.Parent = ctx.built
	end
end

---------------------------------------------------------------------
-- Cercado e portão
---------------------------------------------------------------------

-- linha do cercado: de a até b (no chão, X/Z do terreno); out = para fora (+1/-1 no eixo perpendicular);
-- room = quanto pode passar da face de fora (os lados e o fundo encostam na borda do terreno: nada)
type Line = { ax: number, az: number, bx: number, bz: number, out: number, room: number }

local function along(line: Line): (boolean, number, number) -- (corre em X?, início, fim)
	if line.az == line.bz then
		return true, math.min(line.ax, line.bx), math.max(line.ax, line.bx)
	end
	return false, math.min(line.az, line.bz), math.max(line.az, line.bz)
end

-- bloco ao longo da linha: de t0 a t1 no sentido da linha, de -inner a +outer no perpendicular (a partir do meio)
local function lineBox(ctx: Ctx, parent: Instance, name: string, line: Line, t0: number, t1: number, inner: number, outer: number, y0: number, y1: number, rgb: { number }, mat: string, o: Opts?)
	local runsX, _, _ = along(line)
	local c = if runsX then line.az else line.ax
	local p0, p1 = c - line.out * inner, c + line.out * outer
	if runsX then
		return span(ctx, parent, name, t0, t1, y0, y1, p0, p1, rgb, mat, o)
	end
	return span(ctx, parent, name, p0, p1, y0, y1, t0, t1, rgb, mat, o)
end

-- pontos dos postes: as pontas e o meio a cada `spacing` no máximo (a primeira ponta fica de fora se skipFirst)
local function postPoints(line: Line, spacing: number, skipFirst: boolean, skipLast: boolean): { Vector3 }
	local dx, dz = line.bx - line.ax, line.bz - line.az
	local len = math.sqrt(dx * dx + dz * dz)
	local n = math.max(1, math.ceil(len / spacing - 1e-6))
	local list = {}
	for i = 0, n do
		if not ((i == 0 and skipFirst) or (i == n and skipLast)) then
			table.insert(list, Vector3.new(line.ax + dx * i / n, 0, line.az + dz * i / n))
		end
	end
	return list
end

-- cadeado (corpo dourado, alça e chapa) no meio do portão, do lado de fora
local function padlock(ctx: Ctx, gate: BasePart, x: number, y: number, z: number)
	local c = Look.Padlock
	span(ctx, gate, "Hasp", x - 0.35, x + 0.35, y - 0.2, y + 0.45, z, z + 0.08, Look.Piston.Dark, "Metal")
	span(ctx, gate, "Padlock", x - 0.28, x + 0.28, y - 0.5, y + 0.08, z + 0.08 + Gap, z + 0.33, c, "Metal", EXACT)
	cyl(ctx, gate, "Shackle", CFrame.new(x, y + 0.2, z + 0.2) * ALONG_Z, 0.1, 0.42, { 200, 200, 210 }, "Metal", EXACT)
	span(ctx, gate, "Keyhole", x - 0.05, x + 0.05, y - 0.32, y - 0.14, z + 0.33, z + 0.36, Look.Piston.Dark, "SmoothPlastic", EXACT)
end

-- as duas folhas do portão e o cadeado em blocos (sem o modelo Portao<n>), filhos da peça Gate, fechados. Cada peça diz de que
-- folha é (Leaf): o GateFX gira a folha inteira na dobradiça dela
local LOCK = { Hasp = "FolhaE", Padlock = "Cadeado", Keyhole = "Cadeado", Shackle = "Argola" }

-- a cara do muro em blocos (enquanto o modelo do minério não chega): a cerca de estacas da Madeira, e o muro com a frente de grade nas cores de cada um
local function fenceLook(level: number): any
	local ore = LevelBook.Ores[level]
	local row = Look.Fence[if level == 1 then 1 else 3]
	return {
		Color = ore.Tone[1], Cap = ore.Tone[2], Pillar = ore.Tone[3], Gate = if level == 1 then row.Gate else ore.Tone[3], Gold = ore.Tone[2], Spacing = row.Spacing,
		Material = if level == 1 then row.Material else "SmoothPlastic",
	}
end

local function blockLeaves(ctx: Ctx, g: BasePart, gate: Vector3, level: number)
	local look = fenceLook(level)
	local H, gw = Config.Fence[level].Height, Look.GateWidth
	local gx, gz = gate.X, gate.Z
	local gc = look.Gate
	for _, s in { -1, 1 } do
		local outer, inner = gx + s * (gw / 2 - 0.25), gx + s * 0.3
		local lo, hi = math.min(gx + s * 0.55, gx + s * (gw / 2 - 0.5)), math.max(gx + s * 0.55, gx + s * (gw / 2 - 0.5))
		if level == 1 then
			for _, x in { outer, inner } do
				span(ctx, g, "Stile", x - 0.2, x + 0.2, 0.2, H - 0.1, gz - 0.15, gz + 0.15, gc, look.Material)
			end
			for _, y in { 0.6, H - 0.55 } do
				span(ctx, g, "GateRail", lo, hi, y - 0.17, y + 0.17, gz - 0.12, gz + 0.12, darker(gc, 0.9), look.Material)
			end
			for k = 1, 3 do
				local x = lo + (hi - lo) * k / 4
				span(ctx, g, "Picket", x - 0.22, x + 0.22, 0.3, H - 0.2, gz + 0.13, gz + 0.25, gc, look.Material)
			end
		else
			for _, x in { outer, inner } do
				span(ctx, g, "Stile", x - 0.2, x + 0.2, 0.15, H - 0.15, gz - 0.2, gz + 0.2, gc, "Metal")
			end
			for _, y in { 0.55, H * 0.45, H - 0.6 } do
				span(ctx, g, "GateRail", lo - 0.1, hi + 0.1, y - 0.16, y + 0.16, gz - 0.14, gz + 0.14, gc, "Metal")
			end
			for k = 1, 3 do
				local x = lo + (hi - lo) * k / 4
				span(ctx, g, "Bar", x - 0.1, x + 0.1, 0.6, H - 0.25, gz - 0.1, gz + 0.1, gc, "Metal")
				ball(ctx, g, "Spear", x, H - 0.15, gz, 0.38, look.Gold, "Metal", EXACT)
			end
		end
	end
	padlock(ctx, g, gx, H * (if level == 1 then 0.62 else 0.45), gz + (if level == 1 then 0.25 else 0.2))
	for _, part in g:GetChildren() do
		if part:IsA("BasePart") then
			local x = ctx.base:ToObjectSpace(part.CFrame).X
			part:SetAttribute("Leaf", LOCK[part.Name] or (if x < gx then "FolhaE" else "FolhaD"))
		end
	end
end

local function buildFence(ctx: Ctx, gate: Vector3, farm: number)
	local _, level, step = LevelRules.Ore(farm)
	local row = Config.Fence[level]
	local look = fenceLook(level)
	local index = ctx.index
	local H, t = row.Height, Look.Wall
	local pw, pd = Config.Map.PlotWidth, Config.Map.PlotDepth
	local gw = Look.GateWidth
	local group = groupName("Gate", index)
	local wall = level > 1
	local m = model(ctx.built, "Fence")
	local decor = swapModel("Muralha" .. level, ctx.base, m, false)
	if decor then
		stepped(decor, step, false)
		for _, part in labeled(decor, "P2" .. "_Vidro") do
			part.Transparency = LevelBook.Glass
		end
		if LevelRules.CrossesBack(farm) then -- o puxadinho, ou o anexo do prédio, está no meio do muro de trás
			for _, part in labeled(decor, "Fundo") do
				part:Destroy()
			end
		end
	end
	-- Caixas de colisão do cercado (sempre na mesma linha). Nos lados e no fundo do muro a caixa é opaca, escondida dentro do modelo: é por ela que a
	-- câmera do Roblox chega para o lado da pessoa, em vez de ficar atrás do muro. Na cerca de madeira e na FRENTE, que é de grade para a praça ver a
	-- base, a caixa é INVISÍVEL de propósito: o Combat (CombatRules.SeeThrough) deixa golpe e tiro passarem pelos vãos que se vê, e ela segura o corpo.
	-- Todas seguram o dono também (o grupo delas é o Default): quem passa, passa pelo portão (grupo GatePlot<i>: o dono, e quem está dentro para sair).
	local function piece(name: string, sx: number, x: number, z: number, sz: number, clear: boolean)
		box(ctx, m, name, x, (H + SINK) / 2, z, sx, H - SINK, sz, look.Color, look.Material, { solid = true, alpha = if clear then 1 else nil, shadow = not clear and not decor })
	end
	piece("FenceL", t, -(pw / 2 - t / 2), 0, pd, not wall)
	piece("FenceR", t, pw / 2 - t / 2, 0, pd, not wall)
	piece("FenceBack", pw - 2 * t, 0, -(pd / 2 - t / 2), t, not wall)
	local seg = pw / 2 - t - gw / 2
	piece("FenceFrontL", seg, -(gw / 2 + seg / 2), gate.Z, t, true)
	piece("FenceFrontR", seg, gw / 2 + seg / 2, gate.Z, t, true)
	-- a parede invisível em cima do cercado, até Config.Plots.Sky: ninguém entra por cima. A do portão é filha dele, some quando ele é arrombado
	local top = Config.Plots.Sky
	local function sky(parent: Instance, name: string, x: number, z: number, sx: number, sz: number, only: string?)
		box(ctx, parent, name, x, (H + top) / 2, z, sx, top - H, sz, look.Color, look.Material, { solid = true, alpha = 1, shadow = false, group = only })
	end
	sky(m, "SkyL", -(pw / 2 - t / 2), 0, t, pd)
	sky(m, "SkyR", pw / 2 - t / 2, 0, t, pd)
	sky(m, "SkyBack", 0, -(pd / 2 - t / 2), pw - 2 * t, t)
	sky(m, "SkyFrontL", -(gw / 2 + seg / 2), gate.Z, seg, t)
	sky(m, "SkyFrontR", gw / 2 + seg / 2, gate.Z, seg, t)
	local g = box(ctx, ctx.built, "Gate", gate.X, H / 2, gate.Z, gw, H, t, look.Gate, look.Material, { solid = true, group = group, alpha = 1, shadow = false })
	g:SetAttribute("GatePlot", index)
	g:SetAttribute("Level", level)
	local skin = swapModel("PortaoMinerio" .. level, ctx.base * CFrame.new(gate.X, 0, gate.Z), g, false)
	if skin then
		stepped(skin, step, false)
	else
		blockLeaves(ctx, g, gate, level)
	end
	sky(g, "Sky", gate.X, gate.Z, gw, t, group) -- (depois das folhas: ela não é de nenhuma, e a tela não a gira com o portão)
	local postW = if wall then 2.2 else 1.0 -- pilar/poste do portão
	local ge = gate.X + gw / 2 + postW / 2 + 2 * Gap -- centro do pilar do portão
	if step >= 2 and (wall or decor) then -- a luz dos lampiões do portão: a do modelo ou, sem ele, em cima de cada pilar
		local lamp = LevelBook.Ores[level].Lamp
		for _, s in { -1, 1 } do
			local at = if decor then CFrame.new(gate.X + s * lamp[1], lamp[2], lamp[3]) else CFrame.new(gate.X + s * (ge - gate.X), H + 2.05, gate.Z)
			light(put(ctx, m, "Light", Vector3.new(0.2, 0.2, 0.2), at, Look.Lamp.Color, "SmoothPlastic", { alpha = 1, shadow = false, exact = true }))
		end
	end
	if decor then
		return
	end

	-- linhas pelo meio das peças: lados e fundo na borda (nada passa para fora), frente com 1 stud de folga
	local sx, bz, fz = pw / 2 - t / 2, -(pd / 2 - t / 2), gate.Z
	local edge = t / 2 - Gap -- até onde pode ir para fora nos lados e no fundo
	local front = pd / 2 - fz - Gap -- idem na frente
	local lines: { Line } = {
		{ ax = -sx, az = fz, bx = -sx, bz = bz, out = -1, room = edge },
		{ ax = -sx, az = bz, bx = sx, bz = bz, out = -1, room = edge },
		{ ax = sx, az = bz, bx = sx, bz = fz, out = 1, room = edge },
		{ ax = sx, az = fz, bx = ge, bz = fz, out = 1, room = front },
		{ ax = -ge, az = fz, bx = -sx, bz = fz, out = 1, room = front },
	}
	local trimEnd = if wall then 0.75 else 0.15 -- as faixas param antes do canto (dentro do poste/pilar)
	local post = look.Color
	for i, line in lines do
		local runsX, a, b = along(line)
		local onFront = i >= 4
		-- na frente, a ponta do lado do portão para dentro do pilar do portão
		local lo = a + (if onFront and math.abs(a) < sx - 1 then postW / 2 - 0.3 else trimEnd)
		local hi = b - (if onFront and math.abs(b) < sx - 1 then postW / 2 - 0.3 else trimEnd)
		if not wall then
			for _, p in postPoints(line, look.Spacing, i > 1, onFront) do
				span(ctx, m, "Post", p.X - 0.275, p.X + 0.275, SINK + Gap, H + 0.35, p.Z - 0.275, p.Z + 0.275, post, look.Material, { shadow = false })
			end
			for _, y in { 1.0, H - 0.7 } do
				lineBox(ctx, m, "Rail", line, lo, hi, 0.1, 0.1, y - 0.22, y + 0.22, darker(post, 0.92), look.Material, { shadow = false })
			end
			continue
		end
		if onFront then -- a mureta e a grade
			lineBox(ctx, m, "WallBase", line, lo, hi, t / 2, t / 2, SINK + Gap, 1.8, look.Color, "SmoothPlastic")
			lineBox(ctx, m, "Coping", line, lo, hi, t / 2 + 0.15, t / 2 + 0.15, 1.8, 2.15, look.Cap, "SmoothPlastic", { shadow = false })
			lineBox(ctx, m, "Rail", line, lo, hi, 0.14, 0.14, H - 0.7, H - 0.4, look.Pillar, "Metal", { shadow = false })
			local n = math.max(1, math.floor((hi - lo) / 7))
			for k = 0, n do
				local x = lo + 0.3 + (hi - lo - 0.6) * k / n
				cyl(ctx, m, "Bar", CFrame.new(x, (2.15 + H) / 2, fz) * UP, H - 2.15, 0.28, look.Pillar, "Metal", { shadow = false })
			end
		else
			lineBox(ctx, m, "Coping", line, lo, hi, t / 2 + 0.2, math.min(line.room, t / 2 + 0.2), H, H + 0.35, look.Cap, "SmoothPlastic")
		end
		for _, p in postPoints(line, look.Spacing, i > 1, onFront) do
			-- pilar: para dentro à vontade; para fora só o que cabe (nos lados e no fundo, quase nada)
			local pin, pout = t / 2 + 0.45, if line.room > 0.9 then 0.8 else line.room - Gap
			local limX, limZ = pw / 2 - 0.1, pd / 2 - 0.1
			local at = if runsX then p.X else p.Z
			local c = if runsX then p.Z else p.X
			local c0, c1 = c - line.out * pin, c + line.out * pout
			local a0, a1 = at - 0.75, at + 0.75
			if runsX then
				span(ctx, m, "Pillar", math.clamp(a0, -limX, limX), math.clamp(a1, -limX, limX), SINK + 2 * Gap, H + 0.8, c0, c1, look.Pillar, "SmoothPlastic")
			else
				span(ctx, m, "Pillar", c0, c1, SINK + 2 * Gap, H + 0.8, math.clamp(a0, -limZ, limZ), math.clamp(a1, -limZ, limZ), look.Pillar, "SmoothPlastic")
			end
		end
	end
	-- postes/pilares do portão
	for _, s in { -1, 1 } do
		local px = gate.X + s * (ge - gate.X)
		if wall then
			span(ctx, m, "GatePillar", px - postW / 2, px + postW / 2, SINK + 2 * Gap, H + 1.2, fz - 1.0, fz + 0.95, look.Pillar, "SmoothPlastic")
			span(ctx, m, "GatePillarCap", px - postW / 2 - 0.2, px + postW / 2 + 0.2, H + 1.2, H + 1.55, fz - 1.2, fz + 0.97, look.Cap, "SmoothPlastic")
			if step >= 2 then
				ball(ctx, m, "GateLamp", px, H + 2.05, fz, 0.9, Look.Lamp.Color, "SmoothPlastic", EXACT)
			end
		else
			span(ctx, m, "GatePost", px - postW / 2 + 0.1, px + postW / 2 - 0.1, SINK + Gap, H + 0.7, fz - 0.4, fz + 0.4, darker(post, 0.85), look.Material)
		end
	end
end

---------------------------------------------------------------------
-- O prédio (Shared/LevelBook): um pavimento por minério no lugar da casa, e o que cada nível põe a mais
---------------------------------------------------------------------

-- A portaria (Portaria<n>, a do minério mais alto): o volume que sai da parede do prédio com a porta da base e um hallzinho atrás dela. Fica no modelo
-- House, como o barraco: as paredes daqui seguram o corpo, o golpe e o tiro; sem o modelo no grupo, elas mesmas são o desenho
local function buildPorch(ctx: Ctx, h: House, farm: number)
	local P, ore, step = LevelBook.Porch, select(2, LevelRules.Ore(farm)), select(3, LevelRules.Ore(farm))
	local tone = LevelBook.Ores[ore].Tone
	local at = CFrame.new(h.x0, 0, h.f + Gap)
	local clone = swapModel("Portaria" .. ore, ctx.base * at, ctx.built, false)
	local m = model(ctx.built, "House")
	local wall: Opts = { solid = true, alpha = if clone then Config.Combat.WallModelAlpha else nil, shadow = clone == nil }
	local z0, z1 = h.f + Gap + P.Back + Gap, h.f - Gap
	local half, side = P.W / 2 - Gap, h.ow / 2
	span(ctx, m, "WallFrontL", h.x0 - half, h.x0 - side, SINK, P.H - Gap, z0, z1, tone[1], "SmoothPlastic", wall)
	span(ctx, m, "WallFrontR", h.x0 + side, h.x0 + half, SINK, P.H - Gap, z0, z1, tone[1], "SmoothPlastic", wall)
	span(ctx, m, "Lintel", h.x0 - side + Gap, h.x0 + side - Gap, h.oh, P.H - 2 * Gap, z0 + Gap, z1 - Gap, tone[1], "SmoothPlastic", wall)
	span(ctx, m, "Floor", h.x0 - side + Gap, h.x0 + side - Gap, SINK + Gap, FT, z0 + Gap, z1 - Gap, tone[3], "SmoothPlastic", wall)
	if not clone then
		span(ctx, m, "Band", h.x0 - half - 0.3, h.x0 + half + 0.3, P.H, P.H + 0.7, z0, z1 + 0.35, tone[2], "SmoothPlastic")
		return
	end
	stepped(clone, step, false)
	for _, part in labeled(clone, "Vidro") do
		part.Transparency = LevelBook.Glass
	end
	for _, part in if ctx.stake then labeled(clone, "Cor") else {} do -- o tapete e a flâmula na cor do terreno
		part.Color = ctx.stake :: Color3
	end
	for _, s in { -1, 1 } do
		local lamp, post = P.Lamps[ore], P.Sides[ore]
		local x, z = h.x0 + s * post[1], h.f + Gap + post[2]
		span(ctx, m, "Column", x - post[3], x + post[3], SINK, post[4], z - post[3], z + post[3], tone[1], "SmoothPlastic", wall) -- a coluna do modelo segura o corpo
		light(put(ctx, m, "Light", Vector3.new(0.2, 0.2, 0.2), at * CFrame.new(s * lamp[1], lamp[2], lamp[3]), Look.Lamp.Color, "SmoothPlastic", { alpha = 1, shadow = false, exact = true }))
	end
	light(put(ctx, m, "Light", Vector3.new(0.2, 0.2, 0.2), at * CFrame.new(P.Hall[1], P.Hall[2], P.Hall[3]), Look.Lamp.Color, "SmoothPlastic", { alpha = 1, shadow = false, exact = true })) -- a do hall
end

local function buildTower(ctx: Ctx, farm: number)
	local floors = LevelRules.Floors(farm)
	if #floors == 0 then
		return
	end
	local T = LevelBook.Tower
	local tower = model(ctx.built, "Tower")
	for _, f in floors do
		local at = if f.Index == 1 then T.Lean.Z else T.Z -- o puxadinho fica atrás do barraco; o prédio, no lugar da casa
		local m = model(tower, "Predio" .. f.Index)
		m:SetAttribute("Floor", f.Index)
		m:SetAttribute("Step", f.Step)
		local clone = swapModel("Predio" .. f.Index, ctx.base * CFrame.new(0, f.Y, at), m, false)
		if clone then
			stepped(clone, f.Step, f.Top)
			for _, part in if f.Top and f.More > 0 then clone:GetDescendants() else {} do -- o telhado sobe com os pavimentos
				if part:IsA("BasePart") and string.sub(part.Name, 1, 4) == "Topo" then
					part.CFrame += Vector3.new(0, f.More * T.Extra, 0)
				end
			end
		end
		local all = LevelRules.Tall(f)
		local tall = all - f.More * T.Extra -- só o andar do minério, sem os pavimentos dos níveis de depois
		local gaps = {} -- os pavimentos simples que ainda não chegaram, com o prédio já aqui: sem eles o telhado ficaria voando
		for k = 1, f.More do
			local extra = swapModel("Andar" .. f.Index, ctx.base * CFrame.new(0, f.Y + tall + (k - 1) * T.Extra, at), m, false)
			if extra then
				extra:SetAttribute("Extra", k)
			elseif clone then
				table.insert(gaps, k)
			end
		end
		local y0 = if f.Y == 0 then SINK - 0.11 else f.Y + Gap
		local half = (if f.Index == 1 then T.Lean.W else T.W) / 2 - 0.04 -- um tico a menos: nenhuma face no mesmo plano das outras da base
		local body: Opts = { solid = true, alpha = if clone then Config.Combat.WallModelAlpha else nil, shadow = clone == nil }
		if f.Index == 1 then -- o puxadinho encosta no barraco
			span(ctx, m, "Body", -half, half, y0, f.Y + all + 0.02, at - T.D / 2, at + T.Lean.Front, f.Ore.Tone[1], "SmoothPlastic", body)
		else
			span(ctx, m, "Body", -half, half, y0, f.Y + all + 0.02, T.Z - T.D / 2, T.Z + T.D / 2, f.Ore.Tone[1], "SmoothPlastic", body)
			if LevelRules.HasAnnex(f) then -- o anexo de trás
				span(ctx, m, "Annex", -T.Wing / 2, T.Wing / 2, y0 - Gap, f.Y + tall - 1, T.Z - T.D / 2 - T.Back, T.Z - T.D / 2 - 2 * Gap, f.Ore.Tone[3], "SmoothPlastic", body)
			end
		end
		for _, k in gaps do
			local y = f.Y + tall + (k - 1) * T.Extra
			span(ctx, m, "Storey", -half, half, y, y + T.Extra - Gap, at - T.D / 2, at + T.D / 2, f.Ore.Tone[1], "SmoothPlastic")
			span(ctx, m, "Band", -half - 0.5, half + 0.5, y + T.Extra - 0.9, y + T.Extra - 0.06, at - T.D / 2 - 0.5, at + T.D / 2 + 0.5, f.Ore.Tone[2], "SmoothPlastic")
			span(ctx, m, "Window", -half * 0.8, half * 0.8, y + T.Extra - 4.14, y + T.Extra - 1.94, at + T.D / 2 - 0.1, at + T.D / 2 + 0.2, Look.Window.Room, "SmoothPlastic", { shadow = false })
		end
		if not clone then -- em blocos, enquanto o modelo não chega: a faixa do andar e as janelas (as do térreo ficam atrás da portaria)
			local wide = 2 * half
			local front = at + (if f.Index == 1 then T.Lean.Front else T.D / 2)
			for k = 0, f.More do
				local y1 = f.Y + tall + k * T.Extra
				span(ctx, m, "Band", -wide / 2 - 0.5, wide / 2 + 0.5, y1 - 0.9, y1 - 0.06, at - T.D / 2 - 0.5, front + 0.5, f.Ore.Tone[2], "SmoothPlastic")
				span(ctx, m, "Window", -wide * 0.4, wide * 0.4, y1 - 4.14, y1 - 1.94, front - 0.1, front + 0.2, Look.Window.Room, "SmoothPlastic", { shadow = false })
			end
		end
	end
end

---------------------------------------------------------------------
-- Esteira (Task 27)
---------------------------------------------------------------------

-- Os momentos da estante: cada prateleira é Pobre<zona> até a zona ficar completa, e aí Rico<zona> com o Enfeite<zona>; com todas, os pés viram de
-- Ouro. O rótulo das peças miúdas leva Perto na frente (BaseNear)
local function shelfKeeps(label: string, items: any, paid: any): boolean
	local kind, zone = string.match(string.gsub(label, "^Perto", ""), "^(%a+)(%d*)$")
	if zone ~= nil and zone ~= "" then
		local done = TrophyRules.Closed(items, paid, tonumber(zone))
		return if kind == "Pobre" then not done else done
	elseif kind == "Poste" or kind == "Ouro" then
		return TrophyRules.Closed(items, paid) == (kind == "Ouro")
	end
	return true
end

local function buildShelf(ctx: Ctx, data: any)
	local T = Config.Trophies
	local items = data.Trophies and data.Trophies.Items
	local paid = data.Trophies and data.Trophies.Paid -- quem já ganhou o prêmio da zona fica com a prateleira fechada
	local m = Instance.new("Model")
	m.Name = "Shelf"
	local x, y, z, yaw = TrophyRules.At()
	local cf = CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(yaw), 0)
	local ghost: Opts = { alpha = 1, shadow = false, exact = true }
	local deco: Opts = { exact = true, shadow = false }
	put(ctx, m, "Anchor", Vector3.new(0.2, 0.2, 0.2), cf, { 255, 255, 255 }, "SmoothPlastic", ghost)
	local clone = swapModel("Estante", ctx.base * cf, m, false)
	if clone then
		clone:SetAttribute("Stage", TrophyRules.Count(items)) -- o miúdo só de perto (BaseNear)
		for _, part in clone:GetDescendants() do
			if part:IsA("BasePart") and not shelfKeeps(string.match(part.Name, "^[^_%.]+") or "", items, paid) then
				part:Destroy()
			end
		end
	else -- sem o modelo no grupo: as tábuas
		local all = TrophyRules.Closed(items, paid)
		for _, sx in { -1, 1 } do -- um pé de cada lado: a base inteira tem teto de peças (plotbuilder_spec)
			cyl(ctx, m, "Post", cf * CFrame.new(sx * 3.32, 4.31, 0) * UP, 8.62, 0.4, if all then T.Gold elseif sx < 0 then { 216, 194, 90 } else { 233, 237, 242 }, if all then "Metal" else "SmoothPlastic", deco)
		end
		for zone, top in T.Tops do
			local color = Config.Zones[zone].Colors[if zone == 4 then 2 else 1]
			local done = TrophyRules.Closed(items, paid, zone)
			put(ctx, m, "Plank", Vector3.new(6.5, 0.16, 2), cf * CFrame.new(0, top - 0.08, 0), if done then color else { 224, 167, 102 }, "SmoothPlastic", deco)
			put(ctx, m, "Riser", Vector3.new(5.5, T.Step, 0.9), cf * CFrame.new(0, top + T.Step / 2, -0.5), if done then color else { 185, 123, 66 }, "SmoothPlastic", deco)
		end
		put(ctx, m, "Panel", Vector3.new(6.36, 7.9, 0.08), cf * CFrame.new(0, 4.5, -0.97), { 201, 154, 99 }, "SmoothPlastic", deco)
		put(ctx, m, "Sign", Vector3.new(4.5, 1, 0.14), cf * CFrame.new(0, 9.17, 0.92), if all then T.Gold else { 224, 167, 102 }, "SmoothPlastic", deco)
	end
	-- a do Centro Financeiro, com o modelo ou sem ele: as três moedas encostadas no pé, de papelão pintado até a zona fechar e aí de ouro. Só existem se a zona tem
	-- loja com vitrine: um lugar que ninguém consegue encher não aparece na casa de ninguém
	local rich = TrophyRules.Closed(items, paid, #T.Tops + 1)
	for _, top in if #TrophyRules.Zone(#T.Tops + 1) > 0 then T.Side.Tops else {} do
		local wide, thick = T.Side.Coin[1], T.Side.Coin[2]
		cyl(ctx, m, "Coin", cf * CFrame.new(T.Side.X, top - thick / 2, T.Side.Z) * UP, thick, wide, if rich then T.Gold else { 201, 154, 99 }, if rich then "Metal" else "SmoothPlastic", deco)
	end
	put(ctx, m, "Board", Vector3.new(T.Board[4], T.Board[5], 0.05), cf * CFrame.new(T.Board[1], T.Board[2], T.Board[3]), { 255, 255, 255 }, "SmoothPlastic", ghost)
	-- a única peça que segura quem anda (e golpe e tiro): quase invisível, do tamanho do corpo do modelo
	local b = T.Body
	put(ctx, m, "Body", Vector3.new(b[2] - b[1], b[5], b[4] - b[3]), cf * CFrame.new((b[1] + b[2]) / 2, b[5] / 2, (b[3] + b[4]) / 2), { 255, 255, 255 }, "SmoothPlastic", { alpha = Config.Combat.WallModelAlpha, shadow = false, solid = true, exact = true })
	m.Parent = ctx.built
end

-- o nome do cachorro na tábua de cima da porta: o que o dono escolheu, ou o de fábrica (no idioma de cada tela: WorldSigns)
local function kennelName(ctx: Ctx, m: Model, at: CFrame, save: HomeGuardRules.Save, plank: boolean)
	local K = Config.HomeGuards.Dog.Kennel
	local size, alpha = Vector3.new(K.Plate[1], K.Plate[2], if plank then 0.16 else 0.05), if plank then 0 else 1 -- sem o modelo, ela mesma é a tábua
	local board = put(ctx, m, "NameBoard", size, at, { 244, 228, 196 }, "SmoothPlastic", { alpha = alpha, shadow = false, exact = true })
	local gui = Instance.new("SurfaceGui")
	gui.Name = "DogName"
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 60
	gui.LightInfluence = 0.6
	gui.MaxDistance = 90
	local text = Instance.new("TextLabel")
	text.Name = "Text"
	text.Size = UDim2.fromScale(0.94, 0.94)
	text.Position = UDim2.fromScale(0.03, 0.03)
	text.BackgroundTransparency = 1
	text.Font = Enum.Font.PermanentMarker
	text.TextScaled = true
	text.TextColor3 = Color3.fromRGB(K.Ink[1], K.Ink[2], K.Ink[3])
	local name = if save.Dog > 0 then HomeGuardRules.DogName(save.Name) else nil
	text.Text = name or ""
	if not name then
		text:SetAttribute("TextKey", "DOG_" .. save.Dog)
	end
	text.Parent = gui
	gui.Parent = board
end

-- A casinha do cachorro, no gramado entre a mesa do plano e o canteiro. Sem o modelo no grupo: uma de tábuas
local function buildKennel(ctx: Ctx, data: any)
	local K = Config.HomeGuards.Dog.Kennel
	local save = HomeGuardRules.Clean(data.Guards)
	local x, z, yaw = HomeGuardRules.Kennel()
	local cf = CFrame.new(x, 0, z) * CFrame.Angles(0, yaw, 0)
	local m = Instance.new("Model")
	m.Name = "Kennel"
	m:SetAttribute("Level", save.Dog)
	put(ctx, m, "Anchor", Vector3.new(0.2, 0.2, 0.2), cf * CFrame.new(0, 1.2, -K.Rest), { 255, 255, 255 }, "SmoothPlastic", { alpha = 1, shadow = false, exact = true })
	put(ctx, m, "Body", Vector3.new(K.Body[1], K.Body[2], K.Body[3]), cf * CFrame.new(0, K.Body[2] / 2, 0), { 255, 255, 255 }, "SmoothPlastic", { solid = true, alpha = Config.Combat.WallModelAlpha, shadow = false, exact = true })
	local clone = swapModel("CasinhaCao" .. save.Dog, ctx.base * cf, m, false)
	local plate = cf * CFrame.new(0, 3.3, -2.66)
	if clone then
		clone:SetAttribute("Stage", save.Dog)
		local board = labeled(clone, "Placa")[1]
		if board then -- a face lisa da tábua do modelo, virada para a frente (-Z da casinha)
			local frame = ctx.base * cf
			local at = frame:PointToObjectSpace(board.CFrame.Position)
			plate = cf * CFrame.new(at.X, at.Y, at.Z - K.PlateOut) * CFrame.Angles(0, 0, math.rad(K.PlateTilt[save.Dog + 1] or 0))
		end
	else
		local deco: Opts = { exact = true, shadow = true }
		local wood, roof = { 201, 142, 84 }, { 192, 72, 58 }
		put(ctx, m, "Wall", Vector3.new(4.2, 2.7, 4.6), cf * CFrame.new(0, 1.35, 0), wood, "SmoothPlastic", deco)
		put(ctx, m, "Roof", Vector3.new(3.3, 3.3, 5.1), cf * CFrame.new(0, 2.75, 0) * CFrame.Angles(0, 0, math.rad(45)), roof, "SmoothPlastic", deco) -- um cubo de quina: a metade de baixo fica dentro da parede
		cyl(ctx, m, "Hole", cf * CFrame.new(0, 1.35, -2.28) * ALONG_Z, 0.12, 2.1, { 52, 36, 28 }, "SmoothPlastic", deco)
	end
	kennelName(ctx, m, plate, save, clone == nil)
	m.Parent = ctx.built
end

-- O mostruário dos tesouros, dentro do muro, logo depois do portão, à esquerda (Shared/TreasureBook): o modelo do nível da casa (VitrineTesouro<n>), a Anchor (o
-- botão LEVAR), a placa fantasma Board (o texto é da tela) e as duas caixas Body que seguram o corpo. Os itens em cima são da tela (TreasureStand).
-- Sem o modelo no grupo: dois degraus e as almofadas em blocos
local function buildTreasures(ctx: Ctx, level: number)
	local L = TreasureBook.Stand[math.clamp(level, 1, #TreasureBook.Stand)]
	local cf = CFrame.new(TreasureBook.At.X, 0, TreasureBook.At.Z)
	local m = Instance.new("Model")
	m.Name = "Treasures"
	m:SetAttribute("Level", level)
	local ghost: Opts = { alpha = 1, shadow = false, exact = true }
	put(ctx, m, "Anchor", Vector3.new(0.2, 0.2, 0.2), cf * CFrame.new(0, 1.6, 3), { 255, 255, 255 }, "SmoothPlastic", ghost)
	put(ctx, m, "Board", Vector3.new(L.Sign.W, L.Sign.H, 0.05), cf * CFrame.new(L.Sign.X, L.Sign.Y, L.Sign.Z) * CFrame.Angles(math.rad(-L.Sign.Tilt), math.pi, 0), { 255, 255, 255 }, "SmoothPlastic", ghost)
	local function boxOf(k: number, b: { number }, less: number): (Vector3, CFrame) -- a partir da segunda, o fundo sobe um tico: faces no mesmo plano piscam
		local y0, y1 = 0.05 * (k - 1) + less / 4, b[3] - less
		return Vector3.new(b[2] - b[1] - less, y1 - y0, b[5] - b[4] - less), cf * CFrame.new((b[1] + b[2]) / 2, (y0 + y1) / 2, (b[4] + b[5]) / 2)
	end
	for k, b in L.Body do -- { x0, x1, altura, z0, z1 }
		local size, at = boxOf(k, b, 0)
		put(ctx, m, "Body", size, at, { 255, 255, 255 }, "SmoothPlastic", { solid = true, alpha = Config.Combat.WallModelAlpha, shadow = false, exact = true })
	end
	if not swapModel(TreasureBook.Models[level] or "", ctx.base * cf, m, false) then
		for k, b in L.Body do
			local size, at = boxOf(k, b, 0.1)
			put(ctx, m, "Step", size, at, { 156, 108, 70 }, "SmoothPlastic", { exact = true, shadow = true })
		end
	end
	m.Parent = ctx.built
end

-- (o ctx das duas funções de baixo já é o da esteira: a base dele é a âncora Treadmill, com o giro)
-- A tela do painel da esteira (parte D, Task 6): a placa ScreenBoard em cima do painel, no SignPoint, virada para quem corre
-- (+X; invisível, sem colisão, toque nem consulta) e o SurfaceGui TreadmillScreen na Console, com Adornee na placa (face
-- +X): o quadro Panel com o título Title (tier e nível) em cima e a barra Bar (o Fill enche) com a velocidade Speed dentro.
-- Os textos e o Fill são da tela de cada jogador (WorldSigns, pelos atributos Tier, Level e Bar que o Treadmill do servidor
-- publica no modelo, no idioma dele): aqui ficam vazios. Montada depois da troca pelo Esteira do Blender (o keepStructure
-- apagaria a placa, que não colide).
local function buildScreen(ctx: Ctx, m: Model, console: BasePart)
	local T = Look.Treadmill
	local S = T.Screen
	local board = box(ctx, m, "ScreenBoard", T.SignPoint[1], T.SignPoint[2], 0, S.Thick, S.H, S.W, T.Colors.Frame, "SmoothPlastic",
		{ exact = true, shadow = false, alpha = 1 })
	local function rgb(c: { number }): Color3
		return Color3.fromRGB(c[1], c[2], c[3])
	end
	local function corner(parent: Instance, radius: UDim)
		local c = Instance.new("UICorner")
		c.CornerRadius = radius
		c.Parent = parent
	end
	local function frame(parent: Instance, name: string, pos: UDim2, size: UDim2, color: { number }): Frame
		local f = Instance.new("Frame")
		f.Name = name
		f.Position = pos
		f.Size = size
		f.BackgroundColor3 = rgb(color)
		f.BorderSizePixel = 0
		f.Parent = parent
		return f
	end
	local function label(parent: Instance, name: string, pos: UDim2, size: UDim2): TextLabel
		local l = Instance.new("TextLabel")
		l.Name = name
		l.Position = pos
		l.Size = size
		l.BackgroundTransparency = 1
		l.Font = Enum.Font.FredokaOne
		l.TextScaled = true
		l.TextColor3 = Color3.new(1, 1, 1)
		l.TextStrokeTransparency = 0.35
		l.Text = ""
		l.ZIndex = 3
		l.Parent = parent
		return l
	end
	local gui = Instance.new("SurfaceGui")
	gui.Name = "TreadmillScreen"
	gui.Face = Enum.NormalId.Right
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = S.PixelsPerStud
	gui.LightInfluence = 0
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Adornee = board
	-- a face inteira da placa, com uma margem para o contorno (que fica por fora do quadro)
	local panel = frame(gui, "Panel", UDim2.fromScale(0.02, 0.04), UDim2.fromScale(0.96, 0.92), S.Back)
	corner(panel, UDim.new(0.16, 0))
	local edge = Instance.new("UIStroke")
	edge.Color = rgb(S.Edge)
	edge.Thickness = 4
	edge.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	edge.Parent = panel
	label(panel, "Title", UDim2.fromScale(0.05, 0.06), UDim2.fromScale(0.9, 0.44))
	local bar = frame(panel, "Bar", UDim2.fromScale(0.05, 0.56), UDim2.fromScale(0.9, 0.34), S.BarBack)
	corner(bar, UDim.new(0.5, 0))
	local fill = frame(bar, "Fill", UDim2.fromScale(0, 0), UDim2.fromScale(0, 1), S.Fill)
	fill.ZIndex = 2
	corner(fill, UDim.new(0.5, 0))
	label(bar, "Speed", UDim2.fromScale(0.04, 0.08), UDim2.fromScale(0.92, 0.84))
	gui.Parent = console
end

-- A esteira de velocidade (Built.Treadmill; a parte D faz funcionar), no frame da âncora Treadmill (no chão): a lona Belt
-- (onde se pisa, de X0 a X1) e o painel Console no -X colidem; o Attachment SignPoint do painel é o lugar da placa da
-- esteira, onde fica a tela (buildScreen). Enfeites: a tela de neon do painel, as faixas de neon dos lados e as alças. Com o
-- Esteira do Blender: o modelo faz o visual e a lona e o painel em blocos ficam colidindo, quase invisíveis.
-- a esteira do nível (Shared/TreadmillLook) no lugar dos blocos, com o atributo Stage no modelo; sem ela no grupo, a Esteira de sempre
local function skinTreadmill(m: Model, frame: CFrame, stage: number): Instance?
	-- a do tema ou a refeita, se já foram enviadas; senão a de sempre (se a nova ainda está carregando, a base é refeita quando ela chega)
	local clone: Instance?, used = nil, ""
	for _, name in TreadmillLook.Models(stage) do
		clone, used = swapModel(name, frame, m, false), name
		if clone then
			break
		end
	end
	if clone then
		clone:SetAttribute("Stage", stage)
		clone:SetAttribute("Model3D", used) -- a tela mexe cada peça do jeito do modelo que entrou (TreadmillFX)
		m:SetAttribute("Skin", used) -- e o nome e as cores são os dele (TreadmillLook.NameKey e Tones)
		if TreadmillLook.IsTheme(used) then
			for _, d in clone:GetDescendants() do -- o vidro do Roblox é opaco em 0: sem isto a luz de dentro não aparece
				if d:IsA("BasePart") and d.Material == Enum.Material.Glass then
					d.Transparency = Look.Treadmill.GlassAlpha
				end
			end
		end
		-- o corpo da frente que não deixa atravessar: caixas quase invisíveis, as desta esteira
		for _, child in m:GetChildren() do
			if child.Name == "Body" then
				child:Destroy()
			end
		end
		for _, b in TreadmillLook.Bodies(used, stage) do
			local p = Instance.new("Part")
			p.Name = "Body"
			p.Anchored = true
			p.CastShadow = false
			p.Transparency = Config.Combat.WallModelAlpha
			p.Size = Vector3.new(b[2] - b[1], b[3], b[4] * 2)
			p.CFrame = frame * CFrame.new((b[1] + b[2]) / 2, b[3] / 2, 0)
			p.Parent = m
		end
	end
	return clone
end

local function buildTreadmill(plot: Ctx, at: CFrame, level: number)
	local T = Look.Treadmill
	local C = T.Colors
	local ctx: Ctx = { base = plot.base * at, rng = plot.rng, built = plot.built, index = plot.index }
	local m = model(ctx.built, "Treadmill")
	local bt, half = T.Belt, T.Belt.Half
	local solid: Opts = { solid = true, exact = true, shadow = true }
	local deco: Opts = { exact = true, shadow = false }
	span(ctx, m, "Belt", bt.X0, bt.X1, SINK, bt.Top, -half, half, C.Belt, "SmoothPlastic", solid)
	local console = span(ctx, m, "Console", T.Console.X0, bt.X0, SINK, T.Console.Top, -half, half, C.Frame, "Metal", solid)
	local point = Instance.new("Attachment")
	point.Name = "SignPoint"
	point.CFrame = CFrame.new(T.SignPoint[1] - (T.Console.X0 + bt.X0) / 2, T.SignPoint[2] - (SINK + T.Console.Top) / 2, 0)
	point.Parent = console
	-- a tela do painel (para quem corre), as faixas de neon dos lados da lona e as duas alças
	local front = bt.X0
	span(ctx, m, "Screen", front + Gap, front + Gap + 0.1, T.Console.Top - 1.0, T.Console.Top - 0.3, -1.2, 1.2, C.Screen, "Neon", deco)
	for _, s in { -1, 1 } do
		span(ctx, m, "Stripe", bt.X0 + 0.1, bt.X1 - 0.1, bt.Top - 0.45, bt.Top - 0.2, s * (half + Gap), s * (half + Gap + 0.1), C.Screen, "Neon", deco)
		cyl(ctx, m, "Handle", CFrame.new(front + 1.15, bt.Top + 2.2, s * (half - 0.2)), 2.2, 0.22, C.Frame, "Metal", deco)
	end
	local clone = skinTreadmill(m, ctx.base, TreadmillLook.Stage(level))
	if clone then
		keepStructure(m, clone)
	end
	buildScreen(ctx, m, console)
end

-- a casa vaga em que mora um ladrão rival (Plots.Lodge): no palco, em vez da esteira, o canto dele, só de enfeite, com caixas invisíveis que seguram
-- quem passa. Quem desenha o dono descansando ali é a tela de cada um (Rivals)
local function buildRival(ctx: Ctx, id: string)
	local corner = RivalRules.Corner(id)
	if not corner then
		return
	end
	local m = model(ctx.built, "Den")
	local x, y, z, yaw = RivalRules.Stage()
	local frame = ctx.base * CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0)
	if swapModel(corner.Model, frame, m, false) then -- sem o canto (o modelo não veio), nada de caixa invisível no caminho
		solidBoxes(m, frame, corner.Solid, 1)
	end
end

-- >>> VIZINHOS (Game/Neighbors): a placa do portão da casa de quem está fora do jogo
-- uma tábua em pé de cantos redondos, com a frente no +Z de `cf`. As peças se cruzam com um fio de diferença na espessura: nada cintila
local function roundBoard(ctx: Ctx, m: Instance, name: string, cf: CFrame, w: number, h: number, r: number, thick: number, rgb: { number })
	put(ctx, m, name, Vector3.new(w, h - r * 2, thick), cf, rgb, "SmoothPlastic", EXACT)
	put(ctx, m, name, Vector3.new(w - r * 2, h, thick - 0.02), cf, rgb, "SmoothPlastic", EXACT)
	for _, sx in { -1, 1 } do
		for _, sy in { -1, 1 } do
			cyl(ctx, m, name, cf * CFrame.new(sx * (w / 2 - r), sy * (h / 2 - r), 0) * ALONG_Z, thick - 0.01, r * 2, rgb, "SmoothPlastic", EXACT)
		end
	end
end

-- a folha em que se escreve, na face de trás (+Z) da peça
local function sheet(part: Instance): SurfaceGui
	local gui = Instance.new("SurfaceGui")
	gui.Name = "Writing"
	gui.Face = Enum.NormalId.Back
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 60
	gui.LightInfluence = 0.7
	gui.MaxDistance = Config.Neighbors.Plate.Far
	gui.Parent = part
	return gui
end

-- x, y, w, h: de 0 a 1 da folha. key = a chave do texto, no idioma de cada tela (WorldSigns)
local function write(gui: Instance, name: string, x: number, y: number, w: number, h: number, ink: { number }, text: string, key: string?)
	local label = Instance.new("TextLabel")
	label.Name = name
	label.Position, label.Size = UDim2.fromScale(x, y), UDim2.fromScale(w, h)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.LuckiestGuy
	label.TextScaled = true
	label.TextColor3 = Color3.fromRGB(ink[1], ink[2], ink[3])
	label.Text = text
	label.ZIndex = 6
	label:SetAttribute("TextKey", key)
	label.Parent = gui
end

-- Duas toras com o telhadinho de barro, o azulejo com o retrato e o nome de quem mora ali e a plaquinha pendurada; no pé, os jornais que ele não veio
-- buscar. Fica do lado de fora do muro, igual em toda casa. who = { Name = o nome público, Id = o UserId }
local function buildPlate(ctx: Ctx, gate: Vector3, who: { Name: string, Id: number })
	local P = Config.Neighbors.Plate
	local cf = CFrame.new(gate.X + P.At[1], 0, gate.Z + P.At[2]) * CFrame.Angles(0, math.rad(P.Yaw), 0)
	local m = Instance.new("Model")
	m.Name = "Plate"
	put(ctx, m, "Body", Vector3.new(P.Body[1], P.Body[2], P.Body[3]), cf * CFrame.new(0, P.Body[2] / 2, -0.1), { 255, 255, 255 }, "SmoothPlastic", { solid = true, alpha = Config.Combat.WallModelAlpha, shadow = false, exact = true })
	local board = cf * CFrame.new(0, P.Y, 0)
	local top = P.Y + P.H / 2 + 0.55 -- a altura do telhado
	local wood, dark, clay = { 172, 112, 64 }, { 122, 76, 44 }, { { 214, 104, 66 }, { 196, 88, 54 } }
	local tag = cf * CFrame.new(P.Tag[1], P.Tag[2], 0.04) * CFrame.Angles(0, 0, math.rad(P.Tilt))
	local hang = P.Y - P.H / 2 - P.Tag[2] + 0.3
	for _, side in { -1, 1 } do
		cyl(ctx, m, "Post", cf * CFrame.new(side * (P.W / 2 - 0.75), (SINK + top) / 2, -0.32) * UP, top - SINK, 0.54, dark, "SmoothPlastic", EXACT)
		cyl(ctx, m, "Cord", cf * CFrame.new(P.Tag[1] + side * P.Tag[3] * 0.3, P.Tag[2] + hang / 2, 0.04) * UP, hang, 0.08, dark, "SmoothPlastic", EXACT)
		cyl(ctx, m, "Tag", tag * CFrame.new(side * (P.Tag[3] - P.Tag[4]) / 2, 0, 0) * ALONG_Z, 0.13, P.Tag[4], { 255, 208, 82 }, "SmoothPlastic", EXACT)
	end
	local away = put(ctx, m, "Away", Vector3.new(P.Tag[3] - P.Tag[4], P.Tag[4], 0.14), tag, { 255, 208, 82 }, "SmoothPlastic", EXACT)
	roundBoard(ctx, m, "Frame", board, P.W, P.H, 0.5, 0.36, wood)
	roundBoard(ctx, m, "Tile", board * CFrame.new(0, 0, 0.12), P.W - 0.56, P.H - 0.56, 0.32, 0.22, P.Paper)
	-- o telhadinho: as telhas de barro lado a lado, caídas para a frente, com a tabeira escondendo a metade de baixo delas
	local roof = cf * CFrame.new(0, top, 0.1) * CFrame.Angles(math.rad(15), 0, 0)
	put(ctx, m, "Roof", Vector3.new(P.W + 0.9, 0.14, 1.7), roof, dark, "SmoothPlastic", EXACT)
	put(ctx, m, "Eave", Vector3.new(P.W + 1, 0.5, 0.16), roof * CFrame.new(0, -0.12, 0.88), wood, "SmoothPlastic", EXACT)
	for i = 1, 7 do
		local pitch = (P.W + 0.9) / 7
		cyl(ctx, m, "Clay", roof * CFrame.new((i - 4) * pitch, 0.06, 0) * ALONG_Z, 1.86, pitch, clay[i % 2 + 1], "SmoothPlastic", EXACT)
	end
	-- os jornais enrolados, com o elástico: a ponta escura é o miolo do rolo
	for i, at in { { 1.7, 0.23, 0.8, 8 }, { 1.86, 0.23, 1.3, -7 }, { 1.7, 0.62, 1.06, 24 } } do
		local roll = cf * CFrame.new(at[1], at[2], at[3]) * CFrame.Angles(0, math.rad(at[4]), 0)
		cyl(ctx, m, "News", roll, 1.7, 0.46, { 222, 214, 194 }, "SmoothPlastic", EXACT)
		cyl(ctx, m, "Core", roll, 1.72, 0.26, { 96, 90, 84 }, "SmoothPlastic", EXACT)
		cyl(ctx, m, "Band", roll * CFrame.new(if i == 2 then 0.16 else -0.1, 0, 0), 0.12, 0.5, { 226, 66, 58 }, "SmoothPlastic", EXACT)
	end
	local tuft = swapModel("TufoFlores", ctx.base * cf * CFrame.new(-P.W / 2 + 0.75, 0, 0.4), m, false)
	if tuft and tuft:IsA("Model") then
		tuft:ScaleTo(0.9)
	end

	local ratio = (P.H - 0.56) / (P.W - 0.56) -- o que é redondo na folha deitada
	local name = sheet(put(ctx, m, "Name", Vector3.new(P.W - 0.56, P.H - 0.56, 0.02), board * CFrame.new(0, 0, 0.25), { 255, 255, 255 }, "SmoothPlastic", { alpha = 1, shadow = false, exact = true }))
	local function shape(kind: string, id: string, x: number, y: number, w: number, h: number, corner: number, color: { number }, line: number, z: number): any
		local item: any = Instance.new(kind)
		item.Name = id
		item.Position, item.Size = UDim2.fromScale(x, y), UDim2.fromScale(w, h)
		item.BackgroundColor3, item.BorderSizePixel, item.ZIndex = Color3.fromRGB(color[1], color[2], color[3]), 0, z
		local round = Instance.new("UICorner")
		round.CornerRadius = UDim.new(corner, 0)
		round.Parent = item
		if line > 0 then
			local stroke = Instance.new("UIStroke")
			stroke.Color, stroke.Thickness = Color3.fromRGB(P.Ink[1], P.Ink[2], P.Ink[3]), line
			stroke.Parent = item
		end
		item.Parent = name
		return item
	end
	-- o filete duplo e as florzinhas de canto dos azulejos de fachada, e o retrato na moldura redonda
	shape("Frame", "Line", 0.02, 0.055, 0.96, 0.89, 0.16, P.Paper, 5, 1)
	shape("Frame", "Line", 0.04, 0.11, 0.92, 0.78, 0.12, P.Paper, 1.5, 2)
	for _, x in { 0.04, 0.96 } do
		for _, y in { 0.11, 0.89 } do
			shape("Frame", "Bloom", x - 0.095 * ratio, y - 0.095, 0.19 * ratio, 0.19, 0.3, P.Paper, 0, 3).Rotation = 45
			shape("Frame", "Bloom", x - 0.058 * ratio, y - 0.058, 0.116 * ratio, 0.116, 0.25, P.Ink, 0, 4).Rotation = 45
		end
	end
	local face = shape("ImageLabel", "Portrait", 0.085, 0.15, 0.7 * ratio, 0.7, 0.5, { 170, 214, 248 }, 5, 5)
	face.ScaleType = Enum.ScaleType.Crop
	face.Image = `rbxthumb://type=AvatarHeadShot&id={who.Id}&w=150&h=150` -- quem está fora do jogo não tem boneco aqui para copiar
	write(name, "Of", 0.355, 0.13, 0.57, 0.27, P.Ink, "CASA DE", "NEIGHBOR_PLATE")
	write(name, "Who", 0.355, 0.38, 0.57, 0.5, P.Ink, who.Name)
	write(sheet(away), "Text", 0, 0.08, 1, 0.86, P.TagInk, "SAIU PRO ROLÊ", "NEIGHBOR_AWAY")
	m.Parent = ctx.built
end
-- <<< VIZINHOS

-- O nível subiu: troca só o modelo da esteira que já está na base (a lona e o painel que colidem e a tela ficam, então quem corre
-- nela não cai). Devolve true se trocou. Base ainda em blocos: nada (o Plots refaz tudo quando os modelos chegam)
function PlotBuilder.SkinTreadmill(built: Instance, level: number): boolean
	local m = built:FindFirstChild("Treadmill")
	local belt = m and m:FindFirstChild("Belt")
	if not (m and m:IsA("Model") and belt and belt:IsA("BasePart")) then
		return false
	end
	local old: Instance? = nil
	for _, child in m:GetChildren() do
		if child:GetAttribute("Stage") ~= nil then
			old = child
		end
	end
	local stage = TreadmillLook.Stage(level)
	if not old or old:GetAttribute("Stage") == stage then
		return false
	end
	local B = Look.Treadmill.Belt
	local clone = skinTreadmill(m, belt.CFrame * CFrame.new(-(B.X0 + B.X1) / 2, -(SINK + B.Top) / 2, 0), stage)
	if clone then
		old:Destroy()
	end
	return clone ~= nil
end

-- O modelo que a esteira `stage` vai ter quando chegar: o primeiro da lista que já está aqui ("" se nenhum). O nome na barra segue ele
function PlotBuilder.TreadmillModel(stage: number): string
	for _, name in TreadmillLook.Models(stage) do
		if templateOf(name) then
			return name
		end
	end
	return ""
end

-- A máquina de dinheiro com o visual do save, sem refazer o terreno. false: a base não tem a máquina grande (ou o modelo não veio)
function PlotBuilder.SkinMint(built: Instance, data: any): boolean
	local m = built:FindFirstChild("Mint")
	local anchor = m and m:FindFirstChild("Anchor")
	if not (m and m:IsA("Model") and anchor and anchor:IsA("BasePart")) then
		return false
	end
	local old: Instance? = nil
	for _, child in m:GetChildren() do
		if child:GetAttribute("Stage") ~= nil then
			old = child
		end
	end
	local stage = mintStage(data)
	if old and old:GetAttribute("Stage") == stage then
		return true
	end
	local clone = skinMint(m, anchor.CFrame, stage, tonumber(m:GetAttribute("Scale")) or 1)
	if clone and old then
		old:Destroy()
	end
	return clone ~= nil
end

-- Uma prateleira ficou completa (ou o troféu novo mudou o que se vê): troca só a estante, sem refazer o terreno
function PlotBuilder.SkinShelf(plot: Model, index: number, built: Instance, data: any): boolean
	local anchors = plot:FindFirstChild("Anchors")
	if not (anchors and anchors:IsA("BasePart") and built:IsA("Folder")) then
		return false
	end
	local old = built:FindFirstChild("Shelf")
	buildShelf({ base = anchors.CFrame, rng = Rng.new(index * 7919 + 17), built = built, index = index }, data)
	if old then
		old:Destroy()
	end
	return true
end

-- Cachorro novo ou nome novo: troca só a casinha, sem refazer o terreno
function PlotBuilder.SkinKennel(plot: Model, index: number, built: Instance, data: any): boolean
	local anchors = plot:FindFirstChild("Anchors")
	if not (Config.HomeGuards.On and anchors and anchors:IsA("BasePart") and built:IsA("Folder")) then
		return false
	end
	local old = built:FindFirstChild("Kennel")
	if old then
		old:Destroy()
	end
	buildKennel({ base = anchors.CFrame, rng = Rng.new(index * 7919 + 17), built = built, index = index }, data)
	return true
end

-- o Built espera o modelo `name` (ficou em blocos por falta dele, atributo WaitingModels)?
function PlotBuilder.Waits(built: Instance, name: string): boolean
	local list = built:GetAttribute("WaitingModels")
	return type(list) == "string" and string.find("," .. list .. ",", "," .. name .. ",", 1, true) ~= nil
end

-- Monta tudo e devolve a pasta Built (quem chama coloca no modelo)
function PlotBuilder.Build(plot: Model, index: number, data: any): Folder?
	table.clear(waiting)
	local anchors = plot:FindFirstChild("Anchors")
	if not anchors or not anchors:IsA("BasePart") then
		warn("[PlotBuilder] terreno " .. index .. " sem Anchors")
		return nil
	end
	local base = (anchors :: BasePart).CFrame -- centro do terreno no chão, frente = +Z
	local doorPos = anchorLocal(anchors, "Door")
	local housePos = anchorLocal(anchors, "House")
	local vaultPos = anchorLocal(anchors, "Vault")
	local farmPos = anchorLocal(anchors, "Farm")
	local gatePos = anchorLocal(anchors, "Gate")
	if not (doorPos and housePos and vaultPos and farmPos and gatePos) then
		warn("[PlotBuilder] terreno " .. index .. " sem todas as âncoras")
		return nil
	end

	local built = Instance.new("Folder")
	built.Name = "Built"
	local ctx: Ctx = { base = base, rng = Rng.new(index * 7919 + 17), built = built, index = index }
	local lv = houseLevel(data)
	local slots = Config.House[lv] and Config.House[lv].Slots or 1
	local h = houseOf(lv, doorPos)

	if LevelRules.IsTower(LevelRules.Level(data)) then -- da Pedra em diante a base é o prédio: no lugar da casa, só a portaria dele
		local stake = plot:FindFirstChild("Stake")
		ctx.stake = if stake and stake:IsA("BasePart") then stake.Color else nil
		buildPorch(ctx, h, LevelRules.Level(data))
	else
		local frame = CFrame.new(doorPos.X, 0, doorPos.Z) -- o frame da casa (HouseLayout), no espaço do terreno
		local houseModel = swapModel("Casa" .. lv, base * frame, built, false)
		local house = buildHouse(ctx, h, vaultPos)
		if houseModel then
			modelHouse(ctx, house, lv, frame, houseModel)
		end
	end
	buildDoor(ctx, h, lv)
	buildPistons(ctx, h, data, slots)
	buildVault(ctx, vaultPos)
	if not buildMint(ctx, farmPos, data) then
		buildFarm(ctx, farmPos, math.floor(tonumber(data.Farm) or 1))
	elseif Config.Home.On then
		buildCorner(ctx, farmPos, lv)
	end
	buildTower(ctx, LevelRules.Level(data))
	buildFence(ctx, gatePos, LevelRules.Level(data))
	if data.Rival then
		buildRival(ctx, data.Rival)
	else
		buildTreadmill(ctx, treadmillFrame(anchors), TreadmillRules.LevelOf(data))
		if not data.Plate then -- a de um vizinho que está fora do jogo não tem: dos troféus dele ninguém sabe
			buildShelf(ctx, data)
		end
		if Config.HomeGuards.On then
			buildKennel(ctx, data)
		end
		if TreasureBook.On and not data.Plate then
			buildTreasures(ctx, lv)
		end
	end
	if data.Plate then
		buildPlate(ctx, gatePos, data.Plate)
	end
	local names = {}
	for name in waiting do
		table.insert(names, name)
	end
	if #names > 0 then
		table.sort(names)
		built:SetAttribute("WaitingModels", table.concat(names, ","))
	end
	return built
end

return PlotBuilder
