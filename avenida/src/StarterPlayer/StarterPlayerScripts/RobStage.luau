--[[
	RobStage (ModuleScript em StarterPlayer > StarterPlayerScripts): a cena do roubo desenhada num boneco de verdade, na tela de quem está perto.
	As contas de cada instante são o Shared/RobPose (corpo, caixa, saco, câmera) e o Shared/RobMoney (o que voa); as cenas, o Shared/RobActs (o
	caixa de cada loja) e o Shared/RobItems (os itens das vitrines, um jeito por raridade).
	Aqui é só o desenho:
	  • o corpo (BodyAnim.Pose): quem sobe no balcão é o corpo DESENHADO, pela junta da raiz. A HumanoidRootPart fica no chão, onde a pessoa
	    está de verdade: para o servidor, os seguranças e a distância do caixa nada muda. A do próprio jogador fica presa (Anchored, só na tela
	    dele) enquanto a cena dura, para o corpo fora do lugar não empurrar ninguém; solta sempre no fim (menos quando é o servidor quem a prende: Loose),
	    e um vigia solta se tudo falhar;
	  • o caixa (treme e sai do lugar), a gaveta, a ferramenta, o saco, as notas, as moedas, o confete, as faíscas, os números do aparelho e o
	    corte do maçarico; a poeira, o clarão e os sons de cada batida. No fim, tudo volta ao CFrame exato de antes;
	  • o item da vitrine: o de verdade some só nesta tela e uma cópia dele vai para a mão do ladrão (o servidor é que diz se ele levou), mais a
	    outra peça da cena, as cordas, os lasers e as notinhas do assobio. O vidro, as luzes e os raios do troféu são do RobCase.
	Os momentos fortes (a pancada, o estouro, a hora de pegar) procuram antes um efeito do VFX Studio em ReplicatedStorage/VFX (os nomes: VFX e
	ITEM_VFX lá embaixo, e a lista em docs/animacoes-do-dono.md); sem ele, tocam os nossos.
	Quem decide quando a cena começa e acaba é o RobberyFX; a câmera é do RobberyScene.
	O GESTO NO LUGAR (Spec.stay; os dados são o Shared/RobGestures e quem manda é o RobHands): o mesmo desenho, sem prender ninguém. O corpo entra como
	um clipe do BodyAnim (as pernas podem ficar com quem está andando), e a cada quadro o RobHands diz onde é a coisa e onde o corpo está (Stage.frame,
	home, legs, e o Low e o Twist do rig).
	  • RobStage.Can(character)            este boneco serve? (R15 com todas as juntas)
	  • RobStage.Play(spec) -> Stage?      começa (Spec lá embaixo)
	  • RobStage.Done(stage, now)          o segurar completou: a gaveta aberta e a volta
	  • RobStage.Leave(stage, now)         acabou antes: volta para o lugar em Config.RobberyFX.Scene.Back s
	  • RobStage.Cue(stage, parte, now)    na cena ao vivo (Act.Live, o Lendário): toca a Pop ou a Shock já e volta ao serviço
	  • RobStage.Step(stage, now) -> boolean   um quadro; false = acabou (tudo no lugar)
	  • RobStage.Flush()                   depois do último Step do quadro: leva as peças soltas ao lugar
	  • RobStage.Stop(stage)               corta e devolve tudo já
	  • RobStage.Clock(stage, now) -> (parte, segundo dentro dela, relógio da cena, depois do segurar?)
	  • RobStage.Tied(character) -> boolean   é o servidor quem prende este corpo agora (nocaute, cadeia, esconderijo, cabine da roda-gigante)
	  • RobStage.Pin(root) -> boolean      prende a raiz nesta tela (false = já estava presa: não é nossa)
	  • RobStage.Loose(root)               tira da raiz a trava desta tela; a do servidor fica
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local RobActs = require(Shared:WaitForChild("RobActs"))
local RobMoney = require(Shared:WaitForChild("RobMoney"))
local RobPose = require(Shared:WaitForChild("RobPose"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local RobCase = require(script.Parent:WaitForChild("RobCase"))
local ShineFX = require(script.Parent:WaitForChild("ShineFX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RobStage = {}

local S = Config.RobberyFX.Scene
local JOINTS = {
	"Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist",
	"RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle",
}
local AWAY = CFrame.new(0, 4000, 0) -- onde esperam as peças que não estão em uso
local BAG_TALL = 1.85 -- o Malote do Blender, em pé
local CUT_STEPS = 28 -- os pedaços da volta do corte
local EMBER = { 255, 196, 107 } -- a brasa do corte
local player = Players.LocalPlayer

export type Spec = {
	act: any,
	character: Model,
	frame: CFrame, -- o quadro do caixa no mundo: o meio da base dele, -Z para a rua
	hold: number, -- quanto falta segurar (s)
	begin: number, -- o os.clock() do instante 0
	parts: { BasePart }, -- as peças do caixa: tremem e saem do lugar com ele
	drawer: { [BasePart]: boolean }, -- destas, as da gaveta
	mine: boolean,
	item: Instance?, -- o LootItem da vitrine (as cenas do RobItems)
	stay: { home: CFrame, low: number, twist: number }?, -- um gesto no lugar: onde o corpo está no quadro da coisa, o quanto agacha e o quanto a cintura vira
}
export type Stage = {
	act: any, character: Model, root: BasePart, rig: any, frame: CFrame, hold: number, begin: number, length: number, mine: boolean,
	parts: { BasePart }, rest: { CFrame }, rel: { CFrame }, sliding: { boolean }, still: boolean, -- still = o caixa está no lugar exato
	beats: { any }, played: number, from: number, -- from = quando o corpo entrou na pose
	finished: number?, leaving: number?, leaveTime: number, over: boolean,
	last: any, pose: { [string]: CFrame }, tool: Model?, toolBox: CFrame, bag: Model?, bagBase: number, bagSize: number,
	item: Model?, itemAt: CFrame, itemSize: Vector3, itemScale: number, itemTurn: number, ghosts: { BasePart }, -- a cópia, e as peças do de verdade
	prop: Model?, propAt: CFrame, propScale: number, case: RobCase.Case?, glory: boolean, -- case = o vidro da vitrine; glory = os raios já apareceram
	disc: BasePart?, hole: BasePart?, lamp: PointLight?, key: PointLight?, limbs: { [BasePart]: boolean }, back: { [Instance]: boolean }, held: boolean, filmed: boolean,
	share: number,
	home: CFrame?, legs: number, layer: ((number?) -> ())?, -- só no gesto no lugar: o corpo no quadro da coisa, o quanto ele manda nas pernas e quem para o clipe
	bare: boolean, -- começou sem malote nas costas
	-- só na cena ao vivo: quando o serviço recomeça, a parte pedida (Cue), a que está passando e desde quando, a pose de antes e os chapéus
	again: number, cue: { phase: string, at: number }?, part: string, partFrom: number, old: any, oldAt: number, hats: { { weld: Weld, rest: CFrame } },
}

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

---------------------------------------------------------------------
-- As peças que voam: um estoque para todas as cenas; cada quadro diz quantas de cada e onde
---------------------------------------------------------------------

type Pool = { parts: { BasePart }, used: number, shown: number, size: Vector3 }
local pools: { [string]: Pool } = {}
local moved: { BasePart }, places: { CFrame } = {}, {}

local KINDS: { [string]: any } = {
	Note = { Size = Vector3.new(RobMoney.Bill[1], RobMoney.Bill[2], RobMoney.Bill[3]), Color = { 70, 201, 107 } },
	Face = { Size = Vector3.new(0.46, 0.07, 0.32), Color = { 216, 247, 200 } }, -- o miolo claro da nota
	Wad = { Size = Vector3.new(RobMoney.Bill[1], 0.1, 0.62), Color = { 70, 201, 107 } }, -- o maço na mão
	Wad2 = { Size = Vector3.new(RobMoney.Bill[1], 0.1, 0.62), Color = { 90, 214, 125 } },
	Coin = { Size = Vector3.new(RobMoney.Coin[1], RobMoney.Coin[2], RobMoney.Coin[3]), Color = { 255, 200, 61 }, Shape = Enum.PartType.Cylinder, Material = Enum.Material.Metal },
	Bit = { Size = Vector3.new(RobMoney.Bit[1], RobMoney.Bit[2], RobMoney.Bit[3]), Color = { 255, 255, 255 } },
	Spark = { Size = Vector3.one * 0.2, Color = { 255, 208, 120 }, Shape = Enum.PartType.Ball, Material = Enum.Material.Neon },
	Cut = { Size = Vector3.one * 0.17, Color = { 255, 196, 107 }, Material = Enum.Material.Neon },
	Flame = { Size = Vector3.one * 0.5, Color = { 170, 220, 255 }, Shape = Enum.PartType.Ball, Material = Enum.Material.Neon },
	Shard = { Size = Vector3.new(0.05, 0.5, 0.4), Color = { 120, 205, 246 }, Shape = Enum.PartType.Wedge, Alpha = 0.7 }, -- (o material Glass esconderia o que é transparente atrás)
	Crumb = { Size = Vector3.new(0.05, 0.2, 0.16), Color = { 226, 246, 255 }, Shape = Enum.PartType.Wedge, Alpha = 0.12 }, -- o farelo do vidro
	Glint = { Size = Vector3.new(0.6, 0.06, 0.03), Color = { 255, 255, 255 }, Material = Enum.Material.Neon }, -- a luz que pisca num caco
	Drop = { Size = Vector3.one * 0.24, Color = { 150, 222, 255 }, Shape = Enum.PartType.Ball }, -- o suor
	Bang = { Size = Vector3.new(0.24, 0.66, 0.24), Color = { 255, 206, 40 }, Material = Enum.Material.Neon }, -- o "!" do susto: o risco e o ponto
	Dot = { Size = Vector3.one * 0.27, Color = { 255, 206, 40 }, Shape = Enum.PartType.Ball, Material = Enum.Material.Neon },
	Crack = { Size = Vector3.one * 0.06, Color = { 240, 251, 255 }, Shape = Enum.PartType.Cylinder },
	Seam = { Size = Vector3.one * 0.1, Color = { 62, 104, 146 }, Alpha = 0.35 }, -- o contorno escuro da trinca
	Score = { Size = Vector3.one * 0.1, Color = { 255, 196, 107 }, Shape = Enum.PartType.Cylinder, Material = Enum.Material.Neon }, -- o risco do corte no vidro
	Star = { Size = Vector3.new(0.05, 1, 0.3), Color = { 255, 244, 196 }, Shape = Enum.PartType.Wedge, Material = Enum.Material.Neon },
	Ray = { Size = Vector3.new(0.04, 1, 0.3), Color = { 255, 230, 150 }, Shape = Enum.PartType.Wedge, Material = Enum.Material.Neon, Alpha = 0.45 },
	Rope = { Size = Vector3.one * 0.12, Color = { 214, 178, 120 }, Shape = Enum.PartType.Cylinder, Material = Enum.Material.Fabric },
	Beam = { Size = Vector3.one * 0.09, Color = { 255, 48, 64 }, Shape = Enum.PartType.Cylinder, Material = Enum.Material.Neon },
	Tune = { Size = Vector3.new(0.3, 0.22, 0.12), Color = { 255, 214, 60 } },
	Stem = { Size = Vector3.new(0.07, 0.62, 0.07), Color = { 255, 214, 60 } },
}

local function put(kind: string, scale: number, at: CFrame): BasePart
	local key = if scale == 1 then kind else kind .. scale
	local pool = pools[key]
	local def = KINDS[kind]
	if not pool then
		pool = { parts = {}, used = 0, shown = 0, size = Vector3.new(def.Size.X * scale, def.Size.Y, def.Size.Z * scale) }
		if kind == "Coin" then
			pool.size = Vector3.new(def.Size.X, def.Size.Y * scale, def.Size.Z * scale)
		end
		pools[key] = pool
	end
	pool.used += 1
	local part = pool.parts[pool.used]
	if not (part and part.Parent) then
		part = FX.Block(FX.Folder(), pool.size, def.Color, def.Shape)
		part.Name = "Rob" .. kind
		part.Material = def.Material or Enum.Material.SmoothPlastic
		part.Transparency = def.Alpha or 0
		pool.parts[pool.used] = part
	end
	table.insert(moved, part)
	table.insert(places, at)
	return part
end

-- um pedaço comprido (corda, linha, laser) de um ponto a outro
local function bar(kind: string, from: Vector3, to: Vector3, thick: number, color: { number }?)
	local far = (to - from).Magnitude
	if far < 0.02 then
		return
	end
	local part = put(kind, 1, CFrame.lookAt(from:Lerp(to, 0.5), to) * CFrame.Angles(0, math.pi / 2, 0)) -- o cilindro é comprido no X
	part.Size = Vector3.new(far, thick, thick)
	if color then
		part.Color = rgb(color)
	end
end

local hideDigits: () -> ()

function RobStage.Flush()
	hideDigits()
	for _, pool in pools do
		for i = pool.used + 1, pool.shown do -- as que sobraram do quadro de antes
			table.insert(moved, pool.parts[i])
			table.insert(places, AWAY)
		end
		pool.shown, pool.used = pool.used, 0
	end
	if #moved > 0 then
		workspace:BulkMoveTo(moved, places, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moved)
		table.clear(places)
	end
end

-- os números verdes que sobem do aparelho
local digits: { { part: Part, label: TextLabel } } = {}
local digitsUsed = 0
local function digit(at: Vector3, n: number, age: number)
	digitsUsed += 1
	local d = digits[digitsUsed]
	if not (d and d.part.Parent) then
		local part = FX.Block(FX.Folder(), Vector3.one * 0.1, { 0, 0, 0 })
		part.Name, part.Transparency = "RobKey", 1
		local gui = Instance.new("BillboardGui")
		gui.Size = UDim2.fromScale(1.1, 1.1)
		gui.LightInfluence = 0
		gui.Parent = part
		local label = UI.label({ Name = "N", Size = UDim2.fromScale(1, 1), TextScaled = true, TextColor3 = Color3.fromRGB(91, 255, 154), StrokeThickness = 2, Parent = gui })
		d = { part = part, label = label }
		digits[digitsUsed] = d
	end
	d.part.CFrame = CFrame.new(at)
	d.label.Text = tostring(n)
	d.label.TextTransparency = math.clamp(age / RobMoney.KeyTime * 1.4 - 0.4, 0, 1)
end

function hideDigits()
	for i = digitsUsed + 1, #digits do
		digits[i].part.CFrame = AWAY
	end
	digitsUsed = 0
end

---------------------------------------------------------------------
-- O que só esta cena usa: a ferramenta e o saco
---------------------------------------------------------------------

-- o modelo e onde fica o meio da caixa dele (os enviados têm o pivô no meio; a cena conta da origem do desenho)
local function toolOf(name: any): (Model?, CFrame)
	local def = name and RobActs.Tools[name]
	if not def then
		return nil, CFrame.identity
	end
	local model = FX.Prop(name)
	if not model and def.Blocks then -- sem o modelo enviado: a versão em peças, no desenho dele
		model = Instance.new("Model")
		for _, b in def.Blocks do
			local part = FX.Block(model, Vector3.new(b[2][1], b[2][2], b[2][3]), b[4], if b[6] then Enum.PartType[b[6]] else nil)
			part.Name = b[1]
			part.CFrame = CFrame.new(b[3][1], b[3][2], b[3][3]) * CFrame.Angles(0, 0, math.rad(b[5] or 0))
		end
		model.WorldPivot = CFrame.identity
		return model, CFrame.identity
	end
	if not model then -- sem o modelo enviado: um cabo liso do mesmo tamanho
		model = Instance.new("Model")
		local size = Vector3.new(math.max(0.2, def.Size[1] * 0.5), def.Size[2], math.max(0.2, def.Size[3] * 0.4))
		FX.Block(model, size, def.Color or { 150, 158, 172 }).Name = "Cabo"
	end
	local box = model:GetBoundingBox()
	return model, CFrame.new(def.Center[1], def.Center[2], def.Center[3]) * box:ToObjectSpace(model:GetPivot())
end

-- a cópia do item da vitrine: o modelo, onde fica o pivô dele contando do meio da base, e o tamanho
local function itemOf(inst: Instance): (Model?, CFrame, Vector3)
	local name = inst:GetAttribute("Model3D")
	local model = if type(name) == "string" then FX.Prop(name) else nil
	local frame = CFrame.identity
	if model then
		local pivot = model:FindFirstChild("Pivot", true) -- a origem do desenho (o Swaps faz igual)
		if pivot and pivot:IsA("BasePart") then
			frame = pivot.CFrame
			pivot:Destroy()
		end
	else -- sem o modelo enviado: o bloco que está na vitrine
		local block = inst:FindFirstChild("Item")
		if not (block and block:IsA("BasePart")) then
			return nil, CFrame.identity, Vector3.one
		end
		model = Instance.new("Model")
		local copy = FX.Block(model, block.Size, { 255, 255, 255 })
		copy.Color, copy.Material, copy.Name = block.Color, block.Material, "Item"
	end
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, d in (model :: Model):GetDescendants() do
		if d:IsA("BasePart") then
			local rel = frame:ToObjectSpace(d.CFrame)
			local x, y, z = rel.RightVector * d.Size.X / 2, rel.UpVector * d.Size.Y / 2, rel.LookVector * d.Size.Z / 2
			local half = Vector3.new(math.abs(x.X) + math.abs(y.X) + math.abs(z.X), math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y), math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z))
			low, high = low:Min(rel.Position - half), high:Max(rel.Position + half)
		end
	end
	if low.X > high.X then
		return nil, CFrame.identity, Vector3.one
	end
	local base = frame * CFrame.new((low.X + high.X) / 2, low.Y, (low.Z + high.Z) / 2)
	return model, base:ToObjectSpace((model :: Model):GetPivot()), high - low
end

local function bagModel(): (Model, number)
	local model = FX.Prop("Malote")
	if not model then
		model = Instance.new("Model")
		local size = Config.Carry.BagSize
		FX.Block(model, Vector3.new(size[1], BAG_TALL, size[3]), { 120, 84, 52 }).Name = "Saco"
	end
	return model, model:GetScale()
end

---------------------------------------------------------------------
-- Começar e acabar
---------------------------------------------------------------------

-- o corpo desenhado fora do lugar não bate em nada. O que era de bater fica guardado uma vez por boneco: o gesto e a cena se emendam (uma entra antes de
-- a outra acabar de sair), e quem devolve é a última
type Soft = { users: number, was: { [BasePart]: boolean } }
local soft: { [Model]: Soft } = {}

local function soften(character: Model, root: BasePart): { [BasePart]: boolean }
	local kept = soft[character]
	if not kept then
		kept = { users = 0, was = {} }
		soft[character] = kept
		for _, d in character:GetChildren() do
			if d:IsA("BasePart") and d ~= root then
				kept.was[d] = d.CanCollide
			end
		end
	end
	kept.users += 1
	return kept.was
end

local function harden(character: Model)
	local kept = soft[character]
	if not kept then
		return
	end
	kept.users -= 1
	if kept.users <= 0 then
		soft[character] = nil
		for limb, was in kept.was do
			limb.CanCollide = was
		end
	end
end

-- o servidor prendeu este corpo? (o nocaute, a cadeia, o esconderijo, a cabine da roda-gigante)
local TIED = { "Knocked", "Jailed", "Hidden", "Wheel" }
function RobStage.Tied(character: Model): boolean
	for _, name in TIED do
		local value = character:GetAttribute(name)
		if value ~= nil and value ~= false then
			return true
		end
	end
	return false
end

local owed: RBXScriptConnection? = nil -- a nossa trava ficou por baixo da do servidor: espera a última marca sair

local function settled()
	if owed then
		owed:Disconnect()
		owed = nil
	end
end

function RobStage.Pin(root: BasePart): boolean
	if root.Anchored then
		return false
	end
	settled() -- alguém já a soltou: a trava de agora é outra
	root.Anchored = true
	return true
end

-- tira a trava que esta tela pôs na raiz. A do servidor é a mesma propriedade, e ele não a manda de novo: se é ele quem prende agora, ela fica, e é ele quem
-- solta (sem isso, quem foi nocauteado segurando um botão andava tonto, só na tela dele). Com a última marca sai a nossa também: ninguém fica preso
function RobStage.Loose(root: BasePart)
	local character = root.Parent :: Model?
	settled()
	if character and RobStage.Tied(character) then
		owed = character.AttributeChanged:Connect(function()
			if owed and not RobStage.Tied(character) then
				settled()
				root.Anchored = false
			end
		end)
	elseif character then
		root.Anchored = false
	end
end

function RobStage.Can(character: Model): boolean
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.RigType == Enum.HumanoidRigType.R15 and humanoid.Health > 0 and BodyAnim.Links(character, JOINTS) ~= nil
end

-- o susto do choque: o chapéu e o cabelo pulam da cabeça (h de 0 a 1)
local function raise(stage: Stage, h: number)
	if h > 0.01 and #stage.hats == 0 then
		for _, d in stage.character:GetDescendants() do
			if d:IsA("Weld") and d.Name == "AccessoryWeld" and d.Part1 and d.Part1.Name == "Head" then
				table.insert(stage.hats, { weld = d, rest = d.C1 })
			end
		end
	end
	for _, hat in stage.hats do
		hat.weld.C1 = CFrame.new(0, 0.55 * h, 0) * hat.rest
	end
end

local function clearProps(stage: Stage)
	local slots = stage :: any
	raise(stage, 0)
	for _, part in stage.ghosts do -- o item de verdade volta a aparecer (se foi levado, o servidor já o escondeu)
		part.LocalTransparencyModifier = 0
	end
	table.clear(stage.ghosts)
	if stage.case then
		RobCase.Close(stage.case)
		stage.case = nil
	end
	for _, name in { "tool", "bag", "disc", "hole", "lamp", "key", "item", "prop" } do
		local thing = slots[name] :: Instance?
		if thing then
			local whole = if thing:IsA("Light") then thing.Parent else thing -- a luz mora numa pecinha só dela
			if whole then
				whole:Destroy()
			end
			slots[name] = nil
		end
	end
end

function RobStage.Play(spec: Spec): Stage?
	local act, character = spec.act, spec.character
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	local links = BodyAnim.Links(character, JOINTS)
	if not (humanoid and root and root:IsA("BasePart") and links) then
		return nil
	end
	local rig: any = { Stand = humanoid.HipHeight + root.Size.Y / 2, Scale = root.Size.Y / 2, Joints = links }
	local rest, rel, sliding = {}, {}, {}
	for i, part in spec.parts do
		rest[i], rel[i], sliding[i] = part.CFrame, spec.frame:ToObjectSpace(part.CFrame), spec.drawer[part] == true
	end
	local stay = spec.stay
	local home = if stay then stay.home else spec.frame:ToObjectSpace(root.CFrame * CFrame.new(0, -rig.Stand, 0))
	if stay then
		rig.Low, rig.Twist = stay.low, stay.twist
	end
	local now = os.clock()
	local tool, toolBox = toolOf(act.Model)
	local prop, propAt = toolOf(act.Prop)
	local item, itemAt, itemSize = nil :: Model?, CFrame.identity, Vector3.one
	local ghosts: { BasePart }, turned = {}, 0
	if spec.item then
		item, itemAt, itemSize = itemOf(spec.item)
		rig.Item = itemSize
		if item then
			ShineFX.Dress(item, spec.item:GetAttribute("Shine")) -- dourado ou arco-íris: a cópia da cena também
		end
		for _, d in spec.item:GetDescendants() do
			if d:IsA("BasePart") and d.Name ~= "Anchor" then
				table.insert(ghosts, d)
			end
		end
		-- ele gira devagar na vitrine: a cópia começa virada como ele está
		local mover = spec.item:FindFirstChild("Item", true)
		if mover and mover:IsA("PVInstance") then
			local look = spec.frame:VectorToObjectSpace(mover:GetPivot().LookVector)
			turned = math.atan2(-look.X, -look.Z)
		end
	end
	local stage: Stage = {
		act = act, character = character, root = root, rig = rig, frame = spec.frame, hold = spec.hold, begin = spec.begin, mine = spec.mine,
		length = RobPose.Length(act) + (if act.Live then act.Last.Length else 0), -- ao vivo a Last vem depois do segurar
		parts = spec.parts, rest = rest, rel = rel, sliding = sliding, still = true,
		beats = if act.Live then {} else RobMoney.Plan(act, rig, spec.hold, home), played = 0, from = now,
		finished = nil, leaving = nil, leaveTime = S.Back, over = false,
		last = nil, pose = {}, tool = tool, toolBox = toolBox, bag = nil, bagBase = 1, bagSize = 0,
		item = item, itemAt = itemAt, itemSize = itemSize, itemScale = 1, itemTurn = turned, ghosts = ghosts,
		prop = prop, propAt = propAt, propScale = 1, case = nil, glory = false,
		disc = nil, hole = nil, lamp = nil, key = nil, limbs = {}, back = {}, held = false, filmed = false,
		share = if lowGfx() then S.LowShare elseif spec.mine then 1 else S.OtherShare,
		home = stay and home, legs = 1, layer = nil, bare = character:FindFirstChild("MaloteBack") == nil,
		again = spec.begin + act.Enter.Length, cue = nil, part = "", partFrom = 0, old = nil, oldAt = 0, hats = {},
	}
	if spec.item then
		local anchor = spec.item:FindFirstChild("Anchor")
		stage.case = RobCase.Open(act, spec.frame, spec.item, if anchor and anchor:IsA("BasePart") then anchor.Position else spec.frame * Vector3.new(0, 1, 0))
	end
	-- quem chega no meio não ouve o que já passou
	for i, b in stage.beats do
		if b.t < now - spec.begin - 0.1 then
			stage.played = i
		end
	end
	if stay then
		stage.layer = BodyAnim.Play(character, "RobHands", {
			looped = true, walks = true, hands = true,
			pose = function(): { [string]: CFrame }?
				return if next(stage.pose) then stage.pose else nil
			end,
			legs = function(): number
				return stage.legs
			end,
		})
		if not stage.layer then -- caiu tonto neste instante
			clearProps(stage)
			return nil
		end
		stage.limbs = soften(character, root)
		return stage
	end
	stage.limbs = soften(character, root)
	if spec.mine and RobStage.Pin(root) then
		stage.held = true
		-- o vigia: a cena nunca prende ninguém além do tempo dela
		task.delay((if act.Live then Config.Hacker.Session else spec.hold) + stage.length + 2, function()
			if stage.held then
				RobStage.Stop(stage)
			end
		end)
	end
	return stage
end

-- a cena passa inteira para o outro lado (o RobberyScene pede, antes do primeiro quadro, quando a câmera só cabe espelhada): a foto continua a mesma
function RobStage.Mirror(stage: Stage)
	local act = RobPose.Mirror(stage.act)
	local home = stage.frame:ToObjectSpace(stage.root.CFrame * CFrame.new(0, -stage.rig.Stand, 0))
	stage.act, stage.beats = act, if act.Live then {} else RobMoney.Plan(act, stage.rig, stage.hold, home)
	if stage.case then
		stage.case.act = act
	end
end

local function free(stage: Stage)
	if stage.held then
		stage.held = false
		RobStage.Loose(stage.root)
	end
end

-- o caixa e a gaveta no CFrame exato de antes
local function settle(stage: Stage)
	if not stage.still then
		stage.still = true
		for i, part in stage.parts do
			part.CFrame = stage.rest[i]
		end
	end
end

-- o malote de verdade (o que o servidor põe nas costas) some enquanto o saco ainda está na mão
local function showBack(stage: Stage, on: boolean)
	local back = stage.character:FindFirstChild("MaloteBack")
	if on then
		for d, was in stage.back do
			if d:IsA("BasePart") then
				d.LocalTransparencyModifier = 0
			else
				(d :: any).Enabled = was
			end
		end
		if back and next(stage.back) and back:IsA("Model") then
			-- a solda dele nasceu com o corpo longe do lugar: se ficou torta, assenta de novo
			local torso = stage.character:FindFirstChild("UpperTorso")
			local body = back.PrimaryPart or back:FindFirstChildWhichIsA("BasePart")
			local weld = body and body:FindFirstChildOfClass("WeldConstraint")
			if torso and torso:IsA("BasePart") and weld and (back:GetPivot().Position - torso.Position).Magnitude > S.Loose then
				weld.Enabled = false
				back:PivotTo(torso.CFrame * CFrame.new(0, 0, Config.Carry.BagBackOffset))
				weld.Enabled = true
			end
		end
		table.clear(stage.back)
	elseif back then
		for _, d in back:GetDescendants() do
			if d:IsA("BasePart") then
				stage.back[d] = true
				d.LocalTransparencyModifier = 1
			elseif (d:IsA("ParticleEmitter") or d:IsA("Light")) and stage.back[d] == nil then
				stage.back[d] = (d :: any).Enabled;
				(d :: any).Enabled = false
			end
		end
	end
end

function RobStage.Stop(stage: Stage)
	if stage.over then
		return
	end
	stage.over = true
	free(stage)
	settle(stage)
	clearProps(stage)
	pcall(showBack, stage, true)
	if stage.layer then
		stage.layer()
	else
		pcall(BodyAnim.Pose, stage.character, nil)
	end
	harden(stage.character)
end

function RobStage.Done(stage: Stage, now: number)
	if not stage.finished and not stage.leaving then
		stage.finished = now
	end
end

function RobStage.Leave(stage: Stage, now: number, time: number?)
	if stage.leaving or stage.over then
		return
	end
	stage.leaving, stage.leaveTime = now, time or S.Back
	if stage.layer then
		stage.layer(time) -- o clipe sai sozinho
	end
	free(stage)
	settle(stage)
	clearProps(stage)
	showBack(stage, true)
end

-- a cena ao vivo: a parte de agora e quando ela começou. Enter uma vez; Work e WorkB até o fim, com a Pop e a Shock no meio; depois Last, Grab e Leave
local function live(stage: Stage, now: number): (string, number)
	local act = stage.act
	if stage.finished then
		local from = stage.finished :: number
		for _, name in { "Last", "Grab" } do
			if now < from + act[name].Length then
				return name, from
			end
			from += act[name].Length
		end
		return "Leave", from
	end
	local cue = stage.cue
	if cue and now - cue.at < act[cue.phase].Length then
		return cue.phase, cue.at
	end
	if now < stage.again then
		return "Enter", stage.begin
	end
	local round = act.Work.Length + act.WorkB.Length
	local from = stage.again + math.floor((now - stage.again) / round) * round
	return if now - from < act.Work.Length then "Work" else "WorkB", if now - from < act.Work.Length then from else from + act.Work.Length
end

function RobStage.Cue(stage: Stage, phase: string, now: number)
	if stage.act.Live and not (stage.finished or stage.leaving or stage.over) then
		stage.cue, stage.again = { phase = phase, at = now }, now + stage.act[phase].Length
	end
end

function RobStage.Clock(stage: Stage, now: number): (string, number, number, number?)
	local after = if stage.finished then now - stage.finished else nil
	if stage.act.Live then
		local phase, from = live(stage, now)
		return phase, math.max(0, now - from), now - stage.begin, after
	end
	local at = if after then stage.hold + after else math.clamp(now - stage.begin, 0, stage.hold)
	local phase, t = RobPose.At(stage.act, at, stage.hold, after)
	return phase, t, at, after
end

---------------------------------------------------------------------
-- As batidas: som, poeira, clarão e tremida
---------------------------------------------------------------------

local function lightAt(name: string, at: Vector3, color: { number }, range: number, brightness: number): PointLight
	local p = FX.Block(FX.Folder(), Vector3.one * 0.2, { 255, 255, 255 })
	p.Name, p.Transparency = name, 1
	p.CFrame = CFrame.new(at)
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness, light.Shadows = rgb(color), range, brightness, false
	light.Parent = p
	return light
end

local function flash(at: Vector3, power: number, color: { number }?)
	if lowGfx() then
		return
	end
	local light = lightAt("RobFlash", at, color or S.Flash.Color, S.Flash.Range, S.Flash.Brightness * power)
	TweenService:Create(light, TweenInfo.new(S.Flash.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Brightness = 0 }):Play()
	Debris:AddItem(light.Parent :: Instance, S.Flash.Time + 0.1)
end

-- o nome do modelo do VFX Studio (ReplicatedStorage/VFX) de cada momento forte: se ele existir, entra no lugar do nosso. Uma cena pode ter o dela
-- (Act.VFX = { Burst = "Vidro_Estouro" })
local VFX = { Hit = "Caixa_Pancada", Burst = "Caixa_Estouro", Drop = "Caixa_Dinheiro" }
local ITEM_VFX = { Hit = "Item_Pancada", Burst = "Item_Estouro", Click = "Item_Pegou" }

local function strike(stage: Stage, b: any, state: any)
	local act, frame, kind = stage.act, stage.frame, b.kind
	local icy = act.Break or act.CutGlass -- o vidro não faz poeira e brilha branco
	local at: Vector3
	local out = frame:VectorToWorldSpace(if b.from then b.from.LookVector else Vector3.new(0, 0.35, -1)) -- para onde o dinheiro sai, ou para a rua
	if kind == "Step" or kind == "Hop" then
		at = (frame * state.Mark).Position
	elseif kind == "Drop" then
		at = (frame * state.BagAt * CFrame.new(0, 1.9 * state.Bag, 0)).Position
	elseif b.at then
		at = frame * Vector3.new(b.at[1], b.at[2], b.at[3])
	elseif b.from then
		at = frame * b.from.Position
	else
		at = frame * Vector3.new(0, 1.5, -1)
	end
	for _, sound in (act.Sounds and act.Sounds[kind]) or RobActs.Sounds[kind] or {} do
		FX.Sound(sound[1], at, sound[2], sound[3])
	end
	local named = (act.VFX and act.VFX[kind]) or (if stage.item then ITEM_VFX else VFX)[kind]
	if named and FX.Template(named, CFrame.lookAt(at, at + out)) then
		if kind == "Hit" and stage.mine and not stage.filmed then
			Juice.Shake(S.Shake * b.power, 0.2)
		end
	elseif kind == "Hit" or kind == "Burst" then
		if not icy then
			FX.Puff(CFrame.lookAt(at, at + out), S.Dust, b.power * (if kind == "Burst" then 1.3 else 0.8))
		end
		if kind == "Burst" then
			local mouth = if b.from then frame * b.from.Position else at -- o clarão vem de dentro da gaveta
			FX.Puff(CFrame.lookAt(mouth, mouth + out), if icy then S.Glint else S.Shine, b.power)
			if not icy then -- (um clarão colado no vidro acende todas as folhas e tapa a cena)
				flash(mouth + out * 1.5, b.power)
			end
		end
		if stage.mine and not stage.filmed then -- com a câmera da cena, quem sacode é ela
			Juice.Shake(S.Shake * b.power, 0.2)
		end
	elseif kind == "Step" then
		FX.Puff(CFrame.lookAt(at, at + Vector3.yAxis, Vector3.xAxis), S.Dust, 0.4 * b.power)
	elseif kind == "Plug" then
		FX.Puff(CFrame.lookAt(at, at + out), S.Zap, 0.4)
	elseif kind == "Shock" then -- a vitrine deu choque
		FX.Puff(CFrame.lookAt(at, at + out), S.Zap, b.power)
		flash(at + out * 1.5, 1.4 * b.power, S.Zap.Color)
		if stage.mine and not stage.filmed then
			Juice.Shake(S.Shake * b.power, 0.3)
		end
	elseif kind == "Open" then -- a fumaça sai pelos quatro cantos do pedestal e o ouro, da boca da vitrine
		for _, x in { -1, 1 } do
			for _, z in { -1, 1 } do
				local way = frame:VectorToWorldSpace(Vector3.new(x, 0.25, z).Unit)
				local corner = frame * Vector3.new(2.2 * x, 0.1, 2.2 * z)
				FX.Puff(CFrame.lookAt(corner, corner + way), S.Steam, b.power * stage.share)
			end
		end
		FX.Puff(CFrame.lookAt(at, at + Vector3.yAxis, Vector3.xAxis), S.Shine, b.power)
	elseif kind == "Drop" or kind == "Click" then
		FX.Puff(CFrame.lookAt(at, at + Vector3.yAxis, Vector3.xAxis), S.Cash, b.power)
	end
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

-- o corpo: as juntas da cena, com a raiz levada ao lugar dela. lift = o pulinho da volta
local function wear(stage: Stage, state: any, weight: number, lift: number)
	local pose = stage.pose -- uma por cena: o BodyAnim guarda a tabela e escreve de novo no passo dele
	table.clear(pose)
	for name, cf in state.Joints do
		pose[name] = cf
	end
	pose.RightWrist, pose.LeftWrist = CFrame.identity, CFrame.identity
	local C0 = stage.rig.Joints.Root.C0
	local place = stage.frame * state.Root + Vector3.new(0, lift, 0)
	pose.Root = C0:Inverse() * stage.root.CFrame:ToObjectSpace(place) * C0 * state.Joints.Root
	if stage.home then
		BodyAnim.Again(stage.character) -- venha o nosso passo antes ou depois do dele, a mão e o que ela segura andam juntos
		if (place.Position - stage.root.Position).Magnitude < 0.3 then
			return -- no lugar dele: o corpo continua batendo nas coisas como sempre
		end
	else
		BodyAnim.Pose(stage.character, pose, weight)
	end
	for limb in stage.limbs do
		if limb.CanCollide then
			limb.CanCollide = false
		end
	end
end

local function drawRegister(stage: Stage, C: CFrame, drawer: number)
	local moving = drawer > 0.001 or not C:FuzzyEq(CFrame.identity, 1e-4)
	if not moving then
		settle(stage)
		return
	end
	stage.still = false
	local at = stage.frame * C
	local open = at * CFrame.new(0, 0, -drawer * (stage.act.Slide or 1.6))
	for i, part in stage.parts do
		table.insert(moved, part)
		table.insert(places, (if stage.sliding[i] then open else at) * stage.rel[i])
	end
end

local function drawProps(stage: Stage, state: any, phase: string)
	local tool = stage.tool
	if tool then
		if state.Tool then
			tool:PivotTo(stage.frame * state.Tool * stage.toolBox)
			tool.Parent = FX.Folder()
		else
			tool.Parent = nil
		end
	end
	local size = math.max(0, state.Bag)
	if size > 0.05 then
		if not stage.bag then
			stage.bag, stage.bagBase = bagModel()
		end
		local bag = stage.bag :: Model
		if math.abs(size - stage.bagSize) > 0.01 then
			stage.bagSize = size
			bag:ScaleTo(stage.bagBase * size)
		end
		bag:PivotTo(stage.frame * state.BagAt * CFrame.new(0, BAG_TALL / 2 * size, 0))
		bag.Parent = FX.Folder()
	elseif stage.bag then
		stage.bag.Parent = nil
	end
	if not stage.home then
		showBack(stage, phase == "Leave" or stage.finished == nil)
	elseif stage.bare and (stage.finished or (stage.act.Proof and os.clock() - stage.begin >= stage.hold)) then
		showBack(stage, stage.finished ~= nil and size <= 0.05) -- o malote novo só aparece nas costas quando o saco da mão chega lá
	end
end

-- a cópia do item, a outra peça, as cordas e os lasers: só nas cenas das vitrines (o vidro é o RobCase)
local function drawItem(stage: Stage, state: any, now: number)
	local act, frame = stage.act, stage.frame
	for _, part in stage.ghosts do
		part.LocalTransparencyModifier = 1
	end
	local item = stage.item
	if item then
		if state.Item then
			if math.abs(state.ItemScale - stage.itemScale) > 0.015 then
				stage.itemScale = state.ItemScale
				item:ScaleTo(math.max(0.02, state.ItemScale))
			end
			local turned = stage.itemTurn * (1 - smooth((os.clock() - stage.from) / 0.45))
			item:PivotTo(frame * state.Item * CFrame.Angles(0, turned, 0) * CFrame.new(stage.itemAt.Position * stage.itemScale) * stage.itemAt.Rotation)
			item.Parent = FX.Folder()
		else
			item.Parent = nil
		end
	end
	local prop = stage.prop
	if prop then
		if state.Prop then
			if math.abs(state.PropScale - stage.propScale) > 0.015 then
				stage.propScale = state.PropScale
				prop:ScaleTo(math.max(0.02, state.PropScale))
			end
			prop:PivotTo(frame * state.Prop * CFrame.new(stage.propAt.Position * stage.propScale) * stage.propAt.Rotation)
			prop.Parent = FX.Folder()
		else
			prop.Parent = nil
		end
	end
	for i, line in state.Lines do
		local def = act.Lines[i]
		local from, to = frame * line[1], frame * line[2]
		local n, last = if def.Sag then 7 else 1, from -- o fio mole (Sag) faz uma barriga
		for k = 1, n do
			local u = k / n
			local point = from:Lerp(to, u) - Vector3.yAxis * (4 * (def.Sag or 0) * u * (1 - u))
			bar("Rope", last, point, def.Thick or 0.12, def.Color or KINDS.Rope.Color)
			last = point
		end
	end
	if state.Beams > 0.02 then
		for _, beam in RobMoney.Beams(act, now) do
			bar("Beam", frame * beam[1], frame * beam[2], 0.09 * state.Beams)
		end
	end
	if state.Glory > 0.25 and state.Item and not stage.glory then -- o troféu: o brilho (ou o efeito do VFX Studio)
		stage.glory = true
		local at = frame * state.Item * CFrame.new(0, (act.Carry or 2.6) * 0.45, 0)
		if not FX.Template((act.VFX and act.VFX.Glory) or "Item_Trofeu", CFrame.new(at.Position)) then
			FX.Puff(CFrame.lookAt(at.Position, at.Position + Vector3.yAxis, Vector3.xAxis), S.Shine, 1)
		end
	end
end

local function drawMoney(stage: Stage, state: any, now: number)
	local frame = stage.frame
	local scale = (stage.act.Money or {}).Scale or 1
	local fly = RobMoney.Flying(stage.act, stage.beats, now, stage.share)
	for _, cf in fly.Bills do
		put("Note", scale, frame * cf)
		put("Face", scale, frame * cf)
	end
	for _, side in { "R", "L" } do
		if state.Holding[side] then
			for k = 0, 3 do
				put(if k % 2 == 0 then "Wad" else "Wad2", scale, frame * state.Palms[side] * CFrame.new(0.12 * (k % 2) - 0.06, -0.25 - 0.13 * k, -0.35) * CFrame.Angles(0, math.rad(14 * k - 20), 0))
			end
		end
	end
	for _, cf in fly.Coins do
		put("Coin", scale, frame * cf)
	end
	for _, bit in fly.Confetti do
		put("Bit", 1, frame * bit[1]).Color = rgb(RobMoney.Colors[bit[2]])
	end
	for _, shard in fly.Glass do
		put("Crumb", 1, frame * shard[1]).Size = Vector3.new(0.05, shard[2], shard[2] * 0.8)
	end
	for _, bead in fly.Drops do
		put("Drop", 1, CFrame.new(frame * bead[1])).Size = Vector3.one * math.max(0.03, bead[2])
	end
	for _, bang in fly.Bangs do
		local at, k = frame * bang[1], math.max(0.05, bang[2])
		put("Dot", 1, at * CFrame.new(0, 0.14 * k, 0)).Size = KINDS.Dot.Size * k
		put("Bang", 1, at * CFrame.new(0, 0.72 * k, 0)).Size = KINDS.Bang.Size * k
	end
	for _, tune in fly.Tunes do -- a cabeça, a haste e, na dupla, a outra
		local at, k = frame * tune[1], 1.6 * math.min(1, tune[2] * 8) * (1 - smooth(tune[2] * 2 - 1))
		for i = 0, if tune[3] then 1 else 0 do
			put("Tune", 1, at * CFrame.new(i * 0.42 * k, 0, 0) * CFrame.Angles(0, 0, 0.35)).Size = KINDS.Tune.Size * k
			put("Stem", 1, at * CFrame.new((0.13 + i * 0.42) * k, 0.3 * k, 0)).Size = KINDS.Stem.Size * k
		end
		if tune[3] then
			put("Stem", 1, at * CFrame.new(0.34 * k, 0.58 * k, 0) * CFrame.Angles(0, 0, math.pi / 2)).Size = Vector3.new(0.12, 0.49, 0.07) * k
		end
	end
	for _, spark in fly.Sparks do
		put("Spark", 1, CFrame.new(frame * spark[1])).Size = Vector3.one * spark[2]
	end
	for _, key in fly.Keys do
		digit(frame * key[1], key[2], key[3])
	end
end

-- a luz de cinema de uma loja escura: acende com a cena e apaga no fim da volta
local function drawLight(stage: Stage, now: number, after: number?)
	local def = stage.act.Light
	if not def or lowGfx() then
		return
	end
	local key = stage.key or lightAt("RobLight", stage.frame * Vector3.new(def[1], def[2], def[3]), { def[6], def[7], def[8] }, def[4], 0)
	stage.key = key
	local left = if after then (stage.length - after) / S.Back else 1
	key.Brightness = def[5] * smooth((now - stage.from) / S.Back) * smooth(left)
end

-- o corte: a volta que vai fechando, a chama e as faíscas na ponta e, no caixa, a tampa que cai; no vidro (Act.CutGlass), a rodela sai na ventosa
local function drawCut(stage: Stage, state: any, C: CFrame, phase: string, at: number, after: number?)
	local act, frame = stage.act, stage.frame
	local cut = act.Cut
	local done = RobPose.Progress(act, at, stage.hold, after)
	local color = rgb(act.CutColor or EMBER)
	if act.CutGlass then -- um risco só, até onde a mão está; depois que a rodela sai ele é a beirada do buraco
		local from = (frame * C * RobPose.CutAt(act, 0)).Position
		for i = 1, math.ceil(done * CUT_STEPS) do
			local to = (frame * C * RobPose.CutAt(act, math.min(done, i / CUT_STEPS))).Position
			bar("Score", from, to, 0.1, act.CutColor)
			from = to
		end
	else
		for i = 0, math.floor(done * CUT_STEPS) do
			put("Cut", 1, frame * C * RobPose.CutAt(act, i / CUT_STEPS)).Color = color
		end
	end
	if act.CutGlass then
		if after and done >= 1 and state.Prop then -- antes do estalo ela ainda é o vidro (e o rosto aparece limpo dentro do círculo)
			local disc = stage.disc or FX.Block(FX.Folder(), Vector3.new(0.08, 2 * cut[4], 2 * cut[4]), { 205, 240, 255 }, Enum.PartType.Cylinder)
			stage.disc = disc
			disc.Material, disc.Transparency = Enum.Material.SmoothPlastic, 0.68
			disc.CFrame = frame * state.Prop * CFrame.new(0, 0, act.DiscAt or 0) * CFrame.Angles(0, 0, math.pi / 2)
		elseif stage.disc then
			stage.disc.CFrame = AWAY
		end
	end
	local burning = phase == "Work" or phase == "WorkB"
	if burning then
		local tip = frame * C * RobPose.CutAt(act, done)
		put("Flame", 1, tip)
		for _, spark in RobMoney.Torch(act, at, stage.hold, C) do
			put("Spark", 1, CFrame.new(frame * spark[1])).Size = Vector3.one * spark[2]
		end
		if not lowGfx() then
			local lamp = stage.lamp or lightAt("RobTorch", tip.Position, S.Torch.Color, S.Torch.Range, 0)
			stage.lamp = lamp;
			(lamp.Parent :: BasePart).CFrame = tip
			lamp.Brightness = S.Torch.Brightness * (0.75 + 0.25 * math.noise(at * 14, 3))
		end
	elseif stage.lamp then
		(stage.lamp.Parent :: Instance):Destroy()
		stage.lamp = nil
	end
	if after and not act.CutGlass then
		if not stage.disc then
			local wide = 2 * cut[4]
			stage.disc = FX.Block(FX.Folder(), Vector3.new(0.16, wide, wide), { 224, 168, 28 }, Enum.PartType.Cylinder)
			stage.hole = FX.Block(FX.Folder(), Vector3.new(0.06, wide, wide), { 26, 20, 24 }, Enum.PartType.Cylinder)
		end
		(stage.disc :: BasePart).CFrame = frame * RobMoney.Disc(act, after);
		(stage.hole :: BasePart).CFrame = frame * C * CFrame.new(cut[1] + 0.01, cut[2], cut[3])
	end
end

-- a cena ao vivo entrou em outra parte: as batidas dela entram na fila (as que já tocaram ficam um pouco, por causa do que ainda está voando) e, no
-- que corta o serviço no meio, a pose de antes fica guardada para emendar
local function turn(stage: Stage, phase: string, now: number, home: CFrame)
	local _, from = live(stage, now)
	if stage.part == phase and stage.partFrom == from then
		return
	end
	stage.part, stage.partFrom = phase, from
	local at, start = now - stage.begin, from - stage.begin
	local beats = {}
	for i = 1, stage.played do
		if stage.beats[i].t > at - 3 then
			table.insert(beats, stage.beats[i])
		end
	end
	stage.played = #beats
	for _, b in RobMoney.Segment(stage.act, stage.rig, phase, start, home) do
		table.insert(beats, b)
		if b.t < at - 0.15 then -- quem chegou no meio não ouve o que já passou
			stage.played = #beats
		end
	end
	stage.beats = beats
	if phase == "Pop" or phase == "Shock" or phase == "Last" then
		stage.old, stage.oldAt = stage.last, now
	end
end

-- os primeiros instantes da parte nova ainda têm um pouco da pose de antes
local function meld(stage: Stage, state: any, now: number)
	local old, u = stage.old, smooth((now - stage.oldAt) / 0.14)
	if not old or u >= 1 then
		stage.old = nil
		return
	end
	state.Root = old.Root:Lerp(state.Root, u)
	for name, cf in state.Joints do
		state.Joints[name] = (old.Joints[name] or cf):Lerp(cf, u)
	end
	if old.Prop and state.Prop then
		state.Prop = old.Prop:Lerp(state.Prop, u)
	end
	for i, line in state.Lines do
		if old.Lines[i] then
			line[1] = old.Lines[i][1]:Lerp(line[1], u)
		end
	end
end

local function advance(stage: Stage, now: number): boolean
	if not stage.character:IsDescendantOf(workspace) or not stage.root.Parent then
		return false
	end
	if stage.leaving then
		local u = (now - stage.leaving) / stage.leaveTime
		if u >= 1 or not stage.last then
			return false
		elseif stage.home then
			return true
		end
		local far = (stage.frame * stage.last.Root.Position - stage.root.Position).Magnitude
		wear(stage, stage.last, 1 - smooth(u), 4 * u * (1 - u) * math.min(1.6, far * 0.25))
		return true
	end
	local phase, t, at, after = RobStage.Clock(stage, now)
	local act, rig = stage.act, stage.rig
	local home = stage.home or stage.frame:ToObjectSpace(stage.root.CFrame * CFrame.new(0, -rig.Stand, 0))
	if act.Live then
		turn(stage, phase, now, home)
	end
	local shake = RobPose.Shake(act, stage.beats, at)
	local state = RobPose.Solve(act, rig, phase, t, home, { Shake = shake, Progress = RobPose.Progress(act, at, stage.hold, after) })
	if act.Live then
		meld(stage, state, now)
		raise(stage, state.Hair)
	end
	stage.last = state
	wear(stage, state, smooth((now - stage.from) / S.In), 0)
	local C = state.Lift * shake
	drawRegister(stage, C, state.Drawer)
	drawProps(stage, state, phase)
	if stage.item or stage.prop or act.Lines then
		drawItem(stage, state, at)
	end
	if stage.case then
		RobCase.Draw(stage.case, state, stage.beats, at, phase, now - stage.from, if after then stage.length - after else 9, { put = put, bar = bar, low = lowGfx(), share = stage.share })
	end
	drawMoney(stage, state, at)
	drawLight(stage, now, after)
	if act.Cut then
		drawCut(stage, state, C, phase, at, after)
	end
	while stage.played < #stage.beats and stage.beats[stage.played + 1].t <= at do
		stage.played += 1
		strike(stage, stage.beats[stage.played], state)
	end
	if after and after >= stage.length then
		RobStage.Leave(stage, now, S.In) -- acabou, já no lugar: só devolve o corpo à animação de sempre
	end
	return true
end

function RobStage.Step(stage: Stage, now: number): boolean
	if stage.over then
		return false
	end
	local ok, on = pcall(advance, stage, now)
	if not ok then
		warn("[RobStage]", on)
	end
	if not ok or not on then
		RobStage.Stop(stage)
	end
	return ok and on == true
end

return RobStage
