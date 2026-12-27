--[[
	Opening (ModuleScript em StarterPlayer > StarterPlayerScripts): a cena de abertura, uma vez só, para quem entra pela primeira vez
	(Config.Opening; as contas no Shared/OpeningRules; quem chama, e cuida do Pular, da legenda, do boneco de verdade e dos prazos, é o
	Cutscenes.Title). A fuga da polícia: a câmera da tela de carregamento passa por baixo do letreiro aceso e atravessa a avenida, ele sai da
	joalheria com o saco, foge, a casca de banana roda uma viatura, o helicóptero caça, ele some no bueiro, sai na frente da própria base,
	comemora, e a câmera dá a volta até virar a do jogo. É sempre no mesmo fim de tarde; a hora de verdade volta aos poucos depois do fim.
	Só na tela deste jogador: nada vai ao servidor por aqui e nada muda no save. Os atores são cópias (o avatar de quem joga, com a máscara de
	ladrão, e os policiais) guardadas numa pasta própria; o mapa é o de verdade, só com a porta da joalheria aberta enquanto dura.
	Os policiais são três pessoas diferentes (Config.Opening.Crew), dos corpos que o servidor deixa prontos (ReplicatedStorage.PoliceBodies) ou, sem eles, dos que
	estão na rua: cada um com a cara de bravo, piscando, e com a corrida dele (Shared/PoliceClips; as contas passam na frente da fila do ClipCook, antes da cena).
	O boneco que não é do Blender corre com a animação do Roblox; sem policial nenhum, um corpo de rua de farda azul e quepe faz o papel.
	  Opening.Dusk(ligado, segundos?)        o fim de tarde da cena e do título: segura a hora e as luzes acesas; desligado, as duas voltam ao
	                                         jogo, na hora ou em tantos segundos
	  local scene = Opening.Prepare(prazo, lente?)  monta tudo (espera até `prazo` s); nil = não deu, e o título segue sem ela. lente = a do jogo
	  scene.Mount(PlayerGui)                 a tela da cena e a câmera no primeiro quadro
	  scene.Play(hooks)                      toca até o fim. hooks (todos podem faltar):
	      Base()                 começou o primeiro quadro na base da pessoa
	      Caption(ligado)        a hora da legenda, e a de ela sair
	      Here() -> boolean      o boneco de verdade já está na base? Só então a nuvem de fumaça abre, em cima do ator...
	      Reveal()               ...e, atrás dela, o ator some: é a hora de o boneco aparecer
	      Eye() -> CFrame?       a câmera do jogo neste instante: os últimos Land segundos do último quadro pousam nela
	      Wait(passou) -> boolean  a cena acabou há `passou` s: ainda espera o boneco? A última imagem fica na tela
	      Done(erro?)            acabou (erro = parou no meio); avisa uma vez
	  scene.Frame(quadro, segundo)           põe tudo no lugar daquele instante (é o que o Play faz a cada quadro)
	  scene.Clear(segundos?)                 desfaz tudo; pode chamar a qualquer hora, quantas vezes for (segundos = a luz volta à hora do
	                                         jogo em tanto tempo; sem eles, na hora)
	"Menos movimento": cada quadro vira uma imagem parada, sem tremida. "Gráficos leves": um policial a menos, metade da fumaça, das
	faíscas e das notas, e sem as luzes do giroflex e do farol. O modelo que falta (o do helicóptero, até ser enviado) só não aparece.
	A música (AssetIds.som_entrada_tema, feita em art/sons/entrada.py para cair nos quadros) começa com o Play e some se a pessoa pular; no
	fim da cena o último acorde soa até acabar. Sem o ID, ou com o "Som de fundo" desligado, a cena segue só com os efeitos.
]]

local CollectionService = game:GetService("CollectionService")
local ContentProvider = game:GetService("ContentProvider")
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local Crew = require(Shared:WaitForChild("Crew"))
local PoliceClips = require(Shared:WaitForChild("PoliceClips"))
local Rules = require(Shared:WaitForChild("OpeningRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local ClipCook = require(script.Parent:WaitForChild("ClipCook"))
local CopLights = require(script.Parent:WaitForChild("CopLights"))
local FX = require(script.Parent:WaitForChild("FX"))
local NightLights = require(script.Parent:WaitForChild("NightLights"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local Opening = {}

local O = Config.Opening
local player = Players.LocalPlayer
local AWAY = CFrame.new(0, 2600, 0) -- quem não está no quadro espera bem alto (lá embaixo o Roblox apaga as peças)
local DISC = CFrame.Angles(0, 0, math.rad(90)) -- o cilindro deitado, como uma moeda no chão
local INK, WHITE = Color3.fromRGB(14, 16, 39), Color3.new(1, 1, 1)
local RED, BLUE = Color3.fromRGB(255, 40, 40), Color3.fromRGB(40, 90, 255)
local CLOUD, SPARK, LIGHT = Color3.fromRGB(242, 239, 234), Color3.fromRGB(255, 194, 70), Color3.fromRGB(255, 243, 200)
local STRIP = { "LuaSourceContainer", "Sound", "BillboardGui", "Highlight", "Tool", "ProximityPrompt", "ParticleEmitter", "Trail", "ForceField" }

-- a corrida de um policial do Blender: o clipe, o segundo dele (o BodyAnim lê a cada passo), as passadas por stud, se as contas estavam prontas no corte e o que para
type Own = { run: string, walk: { at: number, walks: boolean }, per: number, on: boolean, halt: (() -> ())? }
type Actor = {
	model: Model, root: BasePart, head: BasePart, torso: BasePart, lift: number,
	run: AnimationTrack?, idle: AnimationTrack?, playing: AnimationTrack?,
	clips: { [number]: boolean }, stops: { () -> () },
	own: Own?, eyes: { [BasePart]: Vector3 }, shut: boolean, -- os olhos e o tamanho deles abertos; se está piscando agora
	lights: CopLights.Lights?, -- (tropa nova) o olho, a viseira e a sirene, acesos a cena inteira
}
type Cop = { model: Model, person: any? }
-- um modelo da cena: as peças do giroflex (e a luz de cada uma) e as que giram (a hélice), já no lugar delas em volta do eixo
type Prop = {
	model: Model,
	lamps: { { part: BasePart, red: boolean, light: PointLight? } },
	spin: { { part: BasePart, point: CFrame, rel: CFrame, axis: string, rate: number } },
}
type Stock = { parts: { BasePart }, used: number }
type Hooks = {
	Base: (() -> ())?, Caption: ((boolean) -> ())?, Here: (() -> boolean)?, Reveal: (() -> ())?, Eye: (() -> CFrame?)?,
	Wait: ((number) -> boolean)?, Done: ((string?) -> ())?,
}

local function v3(p: { number }): Vector3
	return Vector3.new(p[1], p[2], p[3])
end

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

-- uma peça só de enfeite, parada longe até alguém a pôr no lugar
local function piece(parent: Instance, name: string, size: Vector3, color: Color3, material: Enum.Material?, shape: Enum.PartType?): Part
	return UI.create("Part", {
		Name = name, Shape = shape or Enum.PartType.Block, Size = size, CFrame = AWAY, Color = color, Material = material or Enum.Material.SmoothPlastic,
		Anchored = true, CanCollide = false, CanTouch = false, CanQuery = false, CastShadow = false, Parent = parent,
	})
end

---------------------------------------------------------------------
-- Os corpos
---------------------------------------------------------------------

-- só enfeite: sem scripts, etiquetas, colisão nem física; a raiz ancorada leva o resto
local function clean(model: Model)
	for _, d in model:GetDescendants() do
		for _, class in STRIP do
			if d:IsA(class) then
				d:Destroy()
				break
			end
		end
	end
	for _, d in { model :: Instance, table.unpack(model:GetDescendants()) } do
		for _, tag in CollectionService:GetTags(d) do
			CollectionService:RemoveTag(d, tag)
		end
		if d:IsA("BasePart") then
			d.CanCollide, d.CanTouch, d.CanQuery, d.Massless = false, false, false, true
			d.Anchored = d.Name == "HumanoidRootPart"
		end
	end
	for key in model:GetAttributes() do
		if key ~= "HipHeight" then
			model:SetAttribute(key, nil)
		end
	end
end

local function track(animator: Animator, id: string): AnimationTrack?
	local animation = UI.create("Animation", { AnimationId = id, Parent = animator }) -- dentro do ator: baixa junto com ele
	local ok, made = pcall(animator.LoadAnimation, animator, animation)
	if ok and made then
		made.Looped = true
		return made
	end
	return nil
end

-- o rosto de quem persegue: bravo, de olho aberto e sem gritar, esteja como estiver o boneco copiado (piscando, assustado, de sobrancelha calma). Devolve os olhos
local function grim(model: Model, person: any): { [BasePart]: Vector3 }
	local eyes = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local tall = tonumber(d:GetAttribute("Tall")) -- a altura de sempre da peça: a tela a guarda antes de mexer (Pedestrians)
			if tall then
				d.Size = Vector3.new(d.Size.X, tall, d.Size.Z)
			end
			if d.Parent and d.Parent.Name == "Wear" then
				d.Transparency = Rules.Face(person, d.Name) or d.Transparency
			end
			if d.Name == "HeadOlho" or d.Name == "HeadIris" or d.Name == "HeadPupila" or d.Name == "Olho" or d.Name == "Pupila" then
				eyes[d] = d.Size
			end
		end
	end
	return eyes
end

-- a corrida que é só dele, ou nil (quem não é do Blender)
local function ownRun(person: any): Own?
	local name = PoliceClips.Name(person.Id, "Run")
	if not BodyClips.Get(name) then
		return nil
	end
	return { run = name, walk = { at = 1, walks = true }, per = PoliceClips.Rate(person, "Run", 20) / 20, on = false }
end

-- um modelo vira ator (ou nil, se faltar parte do corpo). person = a ficha de quem é, para o policial
local function actorOf(model: Model, parent: Instance, person: any?): Actor?
	local root, head = model:FindFirstChild("HumanoidRootPart"), model:FindFirstChild("Head")
	local torso = model:FindFirstChild("UpperTorso")
	if not (root and root:IsA("BasePart") and head and head:IsA("BasePart") and torso and torso:IsA("BasePart")) then
		model:Destroy()
		return nil
	end
	local lights = CopLights.Of(model) -- (antes da limpeza, que tira os atributos)
	clean(model)
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local hip = if humanoid then humanoid.HipHeight else tonumber(model:GetAttribute("HipHeight")) or 2
	local holder: Instance? = humanoid or model:FindFirstChildOfClass("AnimationController")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
		humanoid.EvaluateStateMachine = false
	end
	model.PrimaryPart = root
	model.Parent = parent
	for _, d in model:GetChildren() do -- o Humanoid liga a colisão do tronco ao entrar no mapa
		if d:IsA("BasePart") then
			d.CanCollide = false
		end
	end
	root.CFrame = AWAY
	local actor: Actor = {
		model = model, root = root, head = head, torso = torso, lift = hip + root.Size.Y / 2, clips = {}, stops = {},
		own = if person then ownRun(person) else nil, eyes = if person then grim(model, person) else {}, shut = false, lights = lights,
	}
	local animator = holder and (holder:FindFirstChildOfClass("Animator") or UI.create("Animator", { Parent = holder }))
	if animator then
		actor.run, actor.idle = track(animator, Config.Animations.Guard.Run), track(animator, Config.Animations.Guard.Idle)
	end
	return actor
end

-- prende um enfeite num membro
local function wear(prop: Model, limb: BasePart, at: CFrame)
	prop:PivotTo(limb.CFrame * at)
	for _, d in prop:GetDescendants() do
		if d:IsA("BasePart") then
			UI.create("Weld", { Part0 = limb, Part1 = d, C0 = limb.CFrame:ToObjectSpace(d.CFrame), Parent = d })
			d.Massless = true
			d.Anchored = false
		end
	end
end

-- um modelo do Blender com a origem dele no lugar: a peça Pivot ou, sem ela, o centro de baixo (a regra do Swaps)
local function prop(name: string): Model?
	local model = FX.Prop(name)
	if not model then
		return nil
	end
	local origin = model:FindFirstChild("Pivot", true)
	model.PrimaryPart = nil
	if origin and origin:IsA("BasePart") then
		model.WorldPivot = origin.CFrame
		origin:Destroy()
	else
		local cf, size = model:GetBoundingBox()
		model.WorldPivot = cf * CFrame.new(0, -size.Y / 2, 0)
	end
	if O.Scale[name] then
		model:ScaleTo(model:GetScale() * O.Scale[name])
	end
	return model
end

-- um corpo de rua do servidor (PedestrianBodies) para fazer um papel, e a ficha de quem é: o de tamanho mais perto do normal entre os que ainda não estão na cena
-- (`taken`). Vai sem a tralha da pessoa: da pasta Wear só fica o que é do rosto (os olhos e a boca de quem tem Eyes na ficha são dela)
local function streetBody(taken: { [Instance]: boolean }): (Model?, any)
	local list = ReplicatedStorage:FindFirstChild("PedestrianBodies")
	local best: Model?, who: any, least = nil, nil, math.huge
	for _, body in if list then list:GetChildren() else {} do
		local look = Config.PedestrianLook.People[tonumber(body:GetAttribute("Outfit")) or 0]
		local far = if look then math.abs(look.Scale[1] - 1) + math.abs(look.Scale[2] - 1) else math.huge
		if taken[body] then
			far += 10 -- só se repete quando não há mais ninguém
		end
		if body:IsA("Model") and far < least then
			best, who, least = body, look, far
		end
	end
	if not best then
		return nil, nil
	end
	taken[best] = true
	local copy = best:Clone()
	local things = copy:FindFirstChild("Wear")
	for _, d in if things then things:GetChildren() else {} do
		if not Rules.Keeps(who, d.Name) then
			d:Destroy()
		end
	end
	return copy, who
end

-- o avatar de quem joga, no tamanho normal do Roblox e sem o que taparia a máscara e o saco
local function avatar(): Model?
	local ok, model = pcall(function()
		local desc = Players:GetHumanoidDescriptionFromUserId(player.UserId)
		desc.HeightScale, desc.WidthScale, desc.DepthScale, desc.HeadScale, desc.BodyTypeScale, desc.ProportionScale = 1, 1, 1, 1, 0, 0
		desc.HatAccessory, desc.FaceAccessory, desc.BackAccessory, desc.FrontAccessory = "", "", "", ""
		return Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)
	end)
	return if ok and typeof(model) == "Instance" and model:IsA("Model") then model else nil
end

-- a máscara de ladrão: a faixa preta com os olhos brancos. No corpo de rua (a reserva), que tem a cabeça redonda e os olhos de verdade, ela é um anel que passa por
-- trás dos olhos dele
local function mask(actor: Actor)
	local H = actor.head.Size
	local group = Instance.new("Model")
	local function bit(size: Vector3, at: Vector3, color: Color3)
		piece(group, "Mascara", size, color).CFrame = CFrame.new(at)
	end
	if actor.model:FindFirstChild("Olho") or actor.model:FindFirstChild("HeadOlho", true) then
		piece(group, "Mascara", Vector3.new(H.Y * 0.32, H.X * 0.97, H.X * 0.97), INK, nil, Enum.PartType.Cylinder).CFrame = CFrame.new(0, 0, H.Z * 0.06) * DISC
		for _, name in { "Olho", "Pupila" } do -- os do corpo de todo mundo são rasos: saltam um pouco, para ficarem inteiros por cima do anel
			local eye = actor.model:FindFirstChild(name)
			local weld = eye and eye:FindFirstChildOfClass("Weld")
			if weld then
				weld.C0 = CFrame.new(0, 0, -H.Z * 0.045) * weld.C0
			end
		end
	else
		bit(Vector3.new(H.X * 1.03, H.Y * 0.32, H.Z * 1.03), Vector3.zero, INK)
		for _, side in { -1, 1 } do
			bit(Vector3.new(H.X * 0.23, H.Y * 0.2, 0.05), Vector3.new(side * H.X * 0.2, 0, -H.Z * 0.525), WHITE)
			bit(Vector3.new(H.X * 0.1, H.Y * 0.13, 0.05), Vector3.new(side * H.X * 0.18, -H.Y * 0.01, -H.Z * 0.55), INK)
		end
	end
	group.WorldPivot = CFrame.identity
	group.Name, group.Parent = "Mascara", actor.model
	wear(group, actor.head, CFrame.new(0, H.Y * 0.1, 0))
end

-- os policiais da cena (Config.Opening.Crew), gente diferente: os corpos que o servidor deixa prontos, que estão limpos; no papel de quem faltar, um dos que estão na
-- rua agora; e sem mais nenhum, um corpo de rua de farda azul e quepe
local function officers(count: number, taken: { [Instance]: boolean }): { Cop }
	local found: { Model }, ids: { any } = {}, {}
	local ready, street = ReplicatedStorage:FindFirstChild("PoliceBodies"), Workspace:FindFirstChild("Police")
	for _, m in if ready then ready:GetChildren() else {} do
		if m:IsA("Model") and m:FindFirstChild("UpperTorso") then
			table.insert(found, m)
			table.insert(ids, m:GetAttribute("Person") or false)
		end
	end
	for _, m in if street then street:GetChildren() else {} do
		if m:IsA("Model") and string.sub(m.Name, 1, 8) == "Officer_" and m:FindFirstChildOfClass("Humanoid") and m:FindFirstChild("UpperTorso") then
			table.insert(found, m)
			table.insert(ids, m:GetAttribute("Body") or false)
		end
	end
	local out: { Cop } = {}
	for _, i in Rules.Crew(O.Crew, ids, count) do
		local m, person = found[i], Crew.Find(Config, ids[i])
		local archivable = m.Archivable
		m.Archivable = true
		table.insert(out, { model = m:Clone(), person = person })
		m.Archivable = archivable
	end
	while #out < count do
		local body, who = streetBody(taken)
		if not body then
			break
		end
		for _, d in body:GetChildren() do
			if d:IsA("BasePart") and (string.find(d.Name, "Arm") or string.find(d.Name, "Torso")) then
				d.Color = Color3.fromRGB(46, 99, 200)
			elseif d:IsA("BasePart") and string.find(d.Name, "Leg") then
				d.Color = Color3.fromRGB(30, 42, 85)
			end
		end
		local head, cap = body:FindFirstChild("Head"), prop("Quepe")
		if cap and head and head:IsA("BasePart") then
			cap.Parent = body
			wear(cap, head, CFrame.new(0, head.Size.Y * 0.56, head.Size.Z * 0.04)) -- a aba em cima dos olhos, sem os tapar
		end
		table.insert(out, { model = body, person = who })
	end
	return out
end

---------------------------------------------------------------------
-- Prepare
---------------------------------------------------------------------

-- a porta da loja: as folhas giradas para dentro, só nesta tela; devolve a função que as põe como estavam
local function openDoor(shop: Instance?): () -> ()
	local door = shop and shop:FindFirstChild("FrontDoor")
	local center = door and door:FindFirstChild("Center")
	local moved: { [BasePart]: { CFrame } } = {} -- { como estava, como ficou }
	local prompt = center and center:FindFirstChildWhichIsA("ProximityPrompt", true)
	if door and center and center:IsA("BasePart") and not (prompt and prompt:GetAttribute("ActionKey") == "PROMPT_DOOR_CLOSE") then
		for _, name in { "Leaf1", "Leaf2" } do
			local leaf = door:FindFirstChild(name)
			local hinge, panel = leaf and leaf:FindFirstChild("Hinge", true), leaf and leaf:FindFirstChild("Panel", true)
			if leaf and hinge and panel and hinge:IsA("BasePart") and panel:IsA("BasePart") then
				local out, tip = center.CFrame.LookVector, panel.Position - hinge.Position
				local inward = if -tip.Z * out.X + tip.X * out.Z >= 0 then 1 else -1
				local from = CFrame.new(hinge.Position) * hinge.CFrame.Rotation
				local to = CFrame.new(hinge.Position) * CFrame.Angles(0, math.rad(Config.ShopDoors.Angle) * inward, 0) * hinge.CFrame.Rotation
				for _, d in leaf:GetDescendants() do
					if d:IsA("BasePart") then
						local was = d.CFrame
						d.CFrame = to * from:ToObjectSpace(was)
						moved[d] = { was, d.CFrame }
					end
				end
			end
		end
	end
	return function()
		for part, cf in moved do
			if (part.CFrame.Position - cf[2].Position).Magnitude < 0.05 then -- se o servidor mexeu na porta nesse meio tempo, vale a dele
				part.CFrame = cf[1]
			end
		end
	end
end

-- o terreno da pessoa (a peça Anchors: o +Z dela é a frente); se ele ainda não foi dado, um que esteja livre
local function plotFrame(): CFrame?
	local plots = Workspace:FindFirstChild("Plots")
	local function frame(plot: Instance?): CFrame?
		local anchors = plot and plot:FindFirstChild("Anchors")
		return if anchors and anchors:IsA("BasePart") then anchors.CFrame else nil
	end
	local mine = plots and frame(plots:FindFirstChild("Plot" .. tostring(player:GetAttribute("Plot"))))
	if mine or not plots then
		return mine
	end
	for i = 1, #plots:GetChildren() do
		local plot = plots:FindFirstChild("Plot" .. i)
		if plot and (tonumber(plot:GetAttribute("Owner")) or 0) <= 0 and plot:GetAttribute("Rival") == nil and frame(plot) then
			return frame(plot)
		end
	end
	return nil
end

-- as plaquinhas que flutuam no mundo (o cofre, o nome da esteira, "reabre em"...) não entram no filme: só o nome do dono, em cima da base
local function hushSigns(): () -> ()
	local quiet: { BillboardGui } = {}
	local function hush(d: Instance)
		if d:IsA("BillboardGui") and d.Name ~= "OwnerSign" and d.PlayerToHideFrom == nil then
			d.PlayerToHideFrom = player
			table.insert(quiet, d)
		end
	end
	for _, d in Workspace:GetDescendants() do
		hush(d)
	end
	local added = Workspace.DescendantAdded:Connect(hush)
	return function()
		added:Disconnect()
		for _, gui in quiet do
			gui.PlayerToHideFrom = nil
		end
	end
end

-- a tampa do bueiro (aro claro, miolo escuro e as barras) e o buraco que fica embaixo dela
local function sewer(parent: Instance): (Model, Model)
	local lid, hole = Instance.new("Model"), Instance.new("Model")
	lid.Name, hole.Name = "Tampa", "Buraco"
	local function disc(model: Model, thick: number, wide: number, y: number, color: Color3, material: Enum.Material?)
		piece(model, "Disco", Vector3.new(thick, wide, wide), color, material, Enum.PartType.Cylinder).CFrame = CFrame.new(0, y, 0) * DISC
	end
	disc(lid, 0.26, 2.9, 0, Color3.fromRGB(162, 164, 172))
	disc(lid, 0.3, 2.4, 0, Color3.fromRGB(58, 60, 70))
	for _, x in { -0.84, -0.42, 0, 0.42, 0.84 } do
		piece(lid, "Barra", Vector3.new(0.2, 0.36, 2 * math.sqrt(1.12 ^ 2 - x * x)), Color3.fromRGB(128, 130, 143)).CFrame = CFrame.new(x, 0, 0)
	end
	disc(hole, 0.2, 3.5, -0.1, Color3.fromRGB(143, 138, 130), Enum.Material.Concrete)
	disc(hole, 0.2, 2.75, -0.02, Color3.fromRGB(10, 11, 18))
	for _, model in { lid, hole } do
		model.WorldPivot = CFrame.identity
		model.Parent = parent
		model:PivotTo(AWAY)
	end
	return lid, hole
end

-- o farol do helicóptero: o facho, o círculo claro no chão e a luz que cai nele. Devolve a função que o aponta (sem nada: apaga)
local function searchlight(parent: Instance, lowGfx: boolean): (Vector3?, Vector3?, number?) -> ()
	local head = piece(parent, "Farol", Vector3.one * 0.2, LIGHT)
	head.Transparency = 1
	local circle = piece(parent, "Circulo", Vector3.new(0.06, 1, 1), LIGHT, Enum.Material.Neon, Enum.PartType.Cylinder)
	circle.Transparency = 0.86
	local from, foot = UI.create("Attachment", { Parent = head }), UI.create("Attachment", { Parent = circle })
	local beams: { [number]: Beam } = {} -- três fachos, um dentro do outro: mais claro no meio e com a beirada macia
	for _, part in { 1, 0.74, 0.46 } do
		beams[part] = UI.create("Beam", {
			Attachment0 = from, Attachment1 = foot, FaceCamera = true, Segments = 1, Width0 = 1.4 * part, LightEmission = 1, LightInfluence = 0,
			Color = ColorSequence.new(LIGHT), Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.84), NumberSequenceKeypoint.new(1, 0.955) }), Parent = head,
		})
	end
	local lamp = if lowGfx then nil else UI.create("SpotLight", { Face = Enum.NormalId.Front, Color = LIGHT, Range = 60, Brightness = 5, Parent = head })
	return function(at: Vector3?, to: Vector3?, wide: number?)
		if not (at and to and wide) then
			head.CFrame, circle.CFrame, from.Position = AWAY, AWAY, Vector3.zero
			return
		end
		local near = to + (at - to).Unit * math.min(45, (at - to).Magnitude) -- a luz do Roblox não passa de 60 studs
		head.CFrame = CFrame.lookAt(near, to)
		from.WorldPosition = at
		circle.Size = Vector3.new(0.06, wide * 2, wide * 2)
		circle.CFrame = CFrame.new(to + Vector3.new(0, 0.05, 0)) * DISC
		for part, beam in beams do
			beam.Width1 = wide * 2 * part
		end
		if lamp then
			lamp.Angle = 2.1 * math.deg(math.atan(wide / (near - to).Magnitude))
		end
	end
end

local TURN: { [string]: (number) -> CFrame } = {
	x = function(a)
		return CFrame.Angles(a, 0, 0)
	end,
	y = function(a)
		return CFrame.Angles(0, a, 0)
	end,
	z = function(a)
		return CFrame.Angles(0, 0, a)
	end,
}

-- os refletores do letreiro, só neste aparelho e só enquanto dura o fim de tarde da entrada: o sol se põe atrás dele, e sem eles a frente das
-- tábuas e da placa ficaria na sombra (na foto do carregamento ela está iluminada)
local floods: Folder? = nil

local function flood(on: boolean)
	if floods and not on then
		floods:Destroy()
		floods = nil
	elseif on and not floods then
		local F = O.Flood
		local folder = Instance.new("Folder")
		folder.Name = "LuzDoLetreiro"
		for _, at in F.At do
			local lamp = piece(folder, "Luz", Vector3.one * 0.2, rgb(F.Color))
			lamp.Transparency, lamp.CFrame = 1, CFrame.new(v3(at))
			UI.create("PointLight", { Color = rgb(F.Color), Range = F.Range, Brightness = F.Brightness, Parent = lamp })
		end
		folder.Parent = Workspace
		floods = folder
	end
end

function Opening.Dusk(on: boolean, seconds: number?)
	pcall(ZoneLight.Hold, if on then O.Clock else nil, seconds)
	pcall(NightLights.Hold, if on then true else nil, if on then nil else (seconds or 0) / 2)
	pcall(flood, on)
end

function Opening.Prepare(budget: number, lens: number?): any?
	local deadline = os.clock() + budget
	local lowGfx = player:GetAttribute("LowGfx") == true
	local still = UI.lessMotion()
	local folder = Instance.new("Folder")
	folder.Name = "OpeningScene"
	folder.Parent = Workspace

	-- a corrida de cada policial são contas (PoliceClips): elas passam na frente de tudo na fila (ClipCook) e ficam prontas enquanto o resto baixa
	local cops = if lowGfx then O.Cops - 1 else O.Cops
	local runs: { string } = {}
	local function raw(): any -- o próximo clipe dos policiais que ainda está sem as contas
		for _, name in runs do
			local clip = BodyClips.Get(name) :: any
			if clip and clip.Make then
				return clip
			end
		end
		return nil
	end
	local function hurry(names: { string })
		runs = names
		ClipCook.Add(function(): (any, number?)
			return raw(), -1
		end)
	end
	PoliceClips.Register(BodyClips.Clips, Config.PoliceLook)
	local real, crew = Config.GuardLook.Crafted, {} -- real = os três têm modelo no Roblox: o servidor os põe em PoliceBodies
	for i = 1, cops do
		local person = Crew.Find(Config, O.Crew[i])
		real = real and person ~= nil and (Config.Models[person.Model] or 0) ~= 0
		crew[i] = PoliceClips.Name(O.Crew[i], "Run")
	end
	if real then
		hurry(crew)
	end
	-- num servidor que acabou de nascer eles ainda podem estar chegando, e na rua não haver polícia que baste
	local function coming(): boolean
		local ready, street = ReplicatedStorage:FindFirstChild("PoliceBodies"), Workspace:FindFirstChild("Police")
		return real and not (ready and ready:GetAttribute("Ready")) and #(if street then street:GetChildren() else {}) < cops
	end

	-- o avatar vem do Roblox: espera por ele (e pelos policiais) até o prazo, com folga para o resto
	local body: Model?, answered = nil, false
	task.spawn(function()
		local got = avatar()
		if answered then
			if got then
				got:Destroy() -- chegou tarde: a cena já começou com outro corpo
			end
			return
		end
		body, answered = got, true
	end)
	while (not answered or coming()) and os.clock() < deadline - budget * 0.25 do
		task.wait()
	end
	answered = true
	local actors: { [string]: Actor } = {}
	local taken: { [Instance]: boolean } = {} -- os corpos de rua que já fazem um papel
	local source = body or streetBody(taken)
	local robber = source and actorOf(source, folder)
	if not robber then
		folder:Destroy()
		return nil
	end
	actors.Robber = robber
	mask(robber)
	local bag = prop("Malote")
	if bag then
		bag.Name = "Saco"
		bag:ScaleTo(bag:GetScale() * O.Bag.Scale)
		bag.Parent = robber.model
		wear(bag, robber.torso, CFrame.new(v3(O.Bag.At)))
	end
	local names = {}
	for i, cop in officers(cops, taken) do
		local actor = actorOf(cop.model, folder, cop.person)
		actors["Cop" .. i] = actor :: any
		if actor and actor.own then
			table.insert(names, actor.own.run)
		end
	end
	hurry(names)

	-- os modelos, um de cada chave
	local props: { [string]: Prop } = {}
	local function bring(p: any)
		local key = p.Id or p.Model
		local model = if props[key] then nil else prop(p.Model)
		if not model then
			return
		end
		local made: Prop = { model = model, lamps = {}, spin = {} }
		local pivot = model:GetPivot()
		for _, d in model:GetDescendants() do
			if not d:IsA("BasePart") then
				continue
			end
			d.CastShadow = not lowGfx -- a sombra é o que prende a viatura no chão
			if p.Siren and string.sub(d.Name, 1, 9) == "Giroflex_" then
				local red = string.find(d.Name, "FF2828") ~= nil
				local light = if lowGfx then nil else UI.create("PointLight", { Color = if red then RED else BLUE, Range = O.Glow.Range, Brightness = O.Glow.Brightness, Enabled = false, Parent = d })
				table.insert(made.lamps, { part = d, red = red, light = light })
			end
			for _, s in p.Spin or {} do
				if string.sub(d.Name, 1, #s[1] + 1) == s[1] .. "_" then
					local point = CFrame.new(v3(s[2]))
					table.insert(made.spin, { part = d, point = point, rel = point:Inverse() * pivot:ToObjectSpace(d.CFrame), axis = s[3], rate = s[4] })
				end
			end
		end
		model:PivotTo(AWAY)
		model.Parent = folder
		props[key] = made
	end

	-- as luzes: a que anda com ele, e as do alarme na porta da loja
	local function lamp(color: Color3, range: number, brightness: number): (Part, PointLight)
		local at = piece(folder, "Luz", Vector3.one * 0.2, color)
		at.Transparency = 1
		return at, UI.create("PointLight", { Color = color, Range = range, Brightness = brightness, Parent = at })
	end
	local fill = lamp(rgb(O.Fill.Color), O.Fill.Range, O.Fill.Brightness)
	local alarms: { PointLight } = {}
	for _, shot in O.Shots do
		for _, p in shot.Props or {} do
			bring(p)
		end
		for i, spot in shot.Lamps or {} do
			if i == 1 or not lowGfx then
				local at, light = lamp(RED, 40, 0)
				at.CFrame = CFrame.new(v3(spot))
				table.insert(alarms, light)
			end
		end
	end

	-- as nuvens, as faíscas e as notas (o papel e a face mais clara), guardadas para usar de novo
	local function stock(count: number, name: string, size: Vector3, color: Color3, material: Enum.Material?, mold: BasePart?): Stock
		local parts = {}
		for i = 1, if lowGfx then count // 2 else count do
			local copy = mold and mold:Clone()
			if copy then
				copy.Name, copy.CFrame, copy.Color, copy.Parent = name, AWAY, color, folder
			end
			parts[i] = copy or piece(folder, name, size, color, material)
		end
		return { parts = parts, used = 0 }
	end
	local w, h, d = O.Note[1], O.Note[2], O.Note[3]
	local puff = prop("Fumacinha") -- o rolo de fumaça do Blender, uma peça só de 1 stud; sem ele, a bola
	local clouds = stock(O.Pool.Puffs, "Nuvem", Vector3.one, CLOUD, nil, puff and puff:FindFirstChildWhichIsA("BasePart", true) or piece(folder, "Bola", Vector3.one, CLOUD, nil, Enum.PartType.Ball))
	local sparks = stock(O.Pool.Sparks, "Faisca", Vector3.one, SPARK, Enum.Material.Neon)
	local notes = stock(O.Pool.Cash, "Nota", Vector3.new(w, h, d), Color3.fromRGB(70, 201, 107))
	local faces = stock(O.Pool.Cash, "NotaFace", Vector3.new(w * 0.62, h * 1.5, d * 0.62), Color3.fromRGB(216, 247, 200))
	local lid, hole = sewer(folder)
	local aim = searchlight(folder, lowGfx)
	-- a música fica fora da pasta da cena: o último acorde passa um pouco do fim dela
	local theme: Sound?, sung = nil, false
	if AssetIds.som_entrada_tema and player:GetAttribute("AmbienceOff") ~= true then
		theme = UI.create("Sound", { Name = "OpeningTheme", SoundId = AssetIds.som_entrada_tema, Volume = O.Theme.Volume, Parent = SoundService })
	end

	-- o que ainda está baixando (e as contas que faltam) chega antes da primeira imagem, se der tempo
	local loaded = false
	task.spawn(function()
		pcall(ContentProvider.PreloadAsync, ContentProvider, { folder :: Instance, theme :: any })
		loaded = true
	end)
	while (not loaded or raw()) and os.clock() < deadline do
		task.wait()
	end

	-----------------------------------------------------------------
	-- A cena montada
	-----------------------------------------------------------------
	local scene: any = { Folder = folder, Actors = actors, Props = props }
	local hooks: Hooks = {}
	local home: CFrame? = nil -- o terreno, a partir do primeiro quadro na base
	local gui: ScreenGui?, alarm: Frame? = nil, nil
	local current, cleared = 0, false
	local undo: { () -> () } = {}
	local siren: Sound?, loud = nil, 0
	local played: { [number]: boolean } = {}
	local camera = Workspace.CurrentCamera
	local oldFov = lens or (if camera then camera.FieldOfView else 70)
	local connection: RBXScriptConnection? = nil
	local late: number? = nil -- quanto a troca atrasou, à espera do boneco de verdade (nil = ainda não foi)
	local revealed, captionOn = false, false

	-- correndo ou parado, na velocidade do passo dele. A corrida do policial do Blender (at = o segundo do clipe dela) vai por cima da do Roblox: é a de baixo que se vê
	-- em quem ainda não tem as contas prontas
	local function pose(actor: Actor, speed: number, at: number)
		local want = if speed > 1 then actor.run else actor.idle
		if want ~= actor.playing then
			if actor.playing then
				actor.playing:Stop(0.12)
			end
			if want then
				want:Play(if still then 0 else 0.12)
			end
			actor.playing = want
		end
		if want and still then
			want:AdjustSpeed(0)
			want.TimePosition = want.Length * 0.25 -- no meio da passada, de pernas abertas
		elseif want and want == actor.run then
			want:AdjustSpeed(math.clamp(speed / Config.Animations.Guard.RunRef, 0.8, 1.7))
		end
		local own = actor.own
		if own then
			own.walk.at = at
			if speed > 1 and own.on then
				own.halt = own.halt or BodyAnim.Play(actor.model, own.run, own.walk)
			elseif own.halt then
				own.halt()
				own.halt = nil
			end
		end
	end

	local function blink(actor: Actor, shut: boolean)
		if shut ~= actor.shut then
			actor.shut = shut
			for eye, size in actor.eyes do
				eye.Size = if shut then Vector3.new(size.X, size.Y * 0.12, size.Z) else size
			end
		end
	end

	local function clips(actor: Actor, list: { any }?, at: number)
		for i, clip in list or {} do
			local age = at - clip.T
			if not actor.clips[i] and (still or age >= 0) then
				actor.clips[i] = true
				if not still or (age >= 0 and age < clip.Seconds) then
					local stop = BodyAnim.Play(actor.model, clip.Name, { seconds = clip.Seconds, at = if still then age else nil })
					if stop then
						table.insert(actor.stops, stop)
					end
				end
			end
		end
	end

	-- põe no lugar `n` peças e manda embora as que sobraram do instante anterior
	local function lay(stocked: Stock, rows: { any }, put: (BasePart, any) -> ())
		local n = 0
		for _, row in rows do
			local part = stocked.parts[n + 1]
			if part then
				n += 1
				put(part, row)
			end
		end
		for i = n + 1, stocked.used do
			stocked.parts[i].CFrame = AWAY
		end
		stocked.used = n
	end

	local function wail(level: number, pitch: number)
		if level > 0.01 and not siren then
			siren = FX.Loop("Siren", SoundService)
			loud = if siren then siren.Volume else 0
		end
		if siren then
			if level > 0.01 then
				siren.Volume, siren.PlaybackSpeed = loud * level, pitch
			else
				siren:Destroy()
				siren = nil
			end
		end
	end

	-- a música entra no segundo em que a cena está: se ainda estava baixando, começa atrasada, mas no lugar certo
	local function sing(now: number)
		if theme and not sung and theme.IsLoaded then
			sung = true
			if now < theme.TimeLength then
				theme.TimePosition = now
				theme:Play()
			end
		end
	end

	-- a cena acabou (o último acorde soa até o fim) ou a pessoa pulou (a música some)
	local function hush(over: boolean)
		if theme then
			if not over then
				TweenService:Create(theme, TweenInfo.new(O.Theme.Fade), { Volume = 0 }):Play()
			end
			Debris:AddItem(theme, if over then O.Theme.Ring else O.Theme.Fade)
			theme = nil
		end
	end

	-- troca de quadro: quem não aparece neste espera lá em cima e os clipes do anterior param
	local function enter(index: number)
		local shot = O.Shots[index]
		if shot.Base and not home then
			home = plotFrame()
			if not home then
				error("ainda sem terreno para mostrar", 0)
			end
			if hooks.Base then
				hooks.Base()
			end
		end
		current = index
		table.clear(played)
		for _, actor in actors do
			for _, stop in actor.stops do
				stop()
			end
			table.clear(actor.stops)
			table.clear(actor.clips)
			actor.root.CFrame = AWAY
			if actor.own then
				actor.own.on = not (BodyClips.Get(actor.own.run) :: any).Make -- (só troca de corrida no corte: no meio do quadro, seria um pulo)
			end
		end
		for _, made in props do
			made.model:PivotTo(AWAY)
		end
		lid:PivotTo(AWAY)
		hole:PivotTo(AWAY)
		fill.CFrame = AWAY
		aim()
	end

	-- a hora em que o ator dá lugar ao boneco de verdade: a nuvem espera ele chegar. Devolve o segundo da fumaça
	local function swap(shot: any, t: number): number
		if not late and t >= shot.Swap and (not hooks.Here or hooks.Here()) then
			late = t - shot.Swap
		end
		if not late then
			return math.min(t, shot.Swap - 0.01)
		end
		if not revealed and t - late >= shot.Swap + O.Cover then
			revealed = true
			if hooks.Reveal then
				hooks.Reveal()
			end
		end
		return t - late
	end

	local function drawProps(shot: any, at: number, clock: number, base: CFrame): { [string]: CFrame }
		local where = {}
		local first = still or math.floor(clock / O.Siren) % 2 == 0
		for _, p in shot.Props or {} do
			local pos, yaw = Rules.Walk(p.Path, at)
			local bank = p.Tilt or { 0, 0 }
			local cf = base
				* CFrame.new(v3(pos))
				* CFrame.Angles(0, math.rad(yaw), 0)
				* CFrame.Angles(math.rad(bank[1]), 0, math.rad(bank[2]))
				* CFrame.Angles(0, math.rad(p.Turn or 0), 0)
			local made = props[p.Id or p.Model]
			where[p.Id or p.Model] = cf
			if not made then
				continue
			end
			made.model:PivotTo(cf)
			for _, s in made.spin do
				s.part.CFrame = cf * s.point * TURN[s.axis](at * s.rate * math.pi * 2) * s.rel
			end
			for _, l in made.lamps do -- o giroflex: um lado aceso e o outro apagado
				local lit = l.red == first
				l.part.Material = if lit then Enum.Material.Neon else Enum.Material.SmoothPlastic
				l.part.Color = if l.red then RED else BLUE
				if l.light then
					l.light.Enabled = lit
				end
			end
		end
		return where
	end

	-- o instante `t` (segundos) do quadro `index`; `now` é o relógio da cena
	function scene.Frame(index: number, t: number, now: number?)
		local shot = O.Shots[index]
		local clock = now or t
		if index ~= current then
			enter(index)
		end
		local at = if still then shot.Still else t
		local base = if shot.Base and home then home else CFrame.identity
		local cloud = if shot.Swap and not still then swap(shot, t) else at

		for _, look in shot.Actors do
			local actor = actors[look.Who]
			local pos, yaw, speed = Rules.Place(shot, look.Who, at)
			if actor and pos then
				actor.root.CFrame = if shot.Swap and revealed
					then AWAY
					else base * CFrame.new(v3(pos) + Vector3.new(0, actor.lift, 0)) * CFrame.Angles(0, math.rad(yaw), 0)
				pose(actor, speed, if actor.own then Rules.Beat(shot, look.Who, at, actor.own.per, still) else 0)
				blink(actor, not still and next(actor.eyes) ~= nil and Rules.Blink(look.Who, at))
				if actor.lights then
					CopLights.Set(actor.lights, true, if still then nil else CopLights.Beat(at))
				end
				clips(actor, look.Clips, at)
			end
		end
		local where = drawProps(shot, at, clock, base)

		lay(clouds, Rules.Puffs(shot, cloud, lowGfx), function(part, p)
			part.Size = Vector3.one * math.max(0.05, p[4])
			part.CFrame = base * CFrame.new(p[1], p[2], p[3]) * CFrame.Angles(0, math.rad(p[5]), math.rad(p[6]))
			part.Color = if p[7] then rgb(p[7]) else CLOUD
		end)
		lay(sparks, Rules.Sparks(shot, at, lowGfx), function(part, p)
			local from = Vector3.new(p[1], p[2], p[3])
			part.Size = Vector3.new(0.16, 0.16, 1.5) * p[7]
			part.CFrame = base * CFrame.lookAt(from, from + Vector3.new(p[4], p[5], p[6]))
		end)
		local bills = Rules.Cash(shot, if shot.Swap then cloud else at, lowGfx) -- as da troca esperam o boneco junto com a nuvem
		local function bill(part: BasePart, p: any)
			part.CFrame = base * CFrame.new(p[1], p[2], p[3]) * CFrame.Angles(0, math.rad(p[5]), 0) * CFrame.Angles(math.rad(p[4]), 0, math.rad(p[6]))
		end
		lay(notes, bills, bill)
		lay(faces, bills, bill)

		if shot.Lid then
			local spot, rx, ry, rz = Rules.Lid(shot.Lid, at)
			hole:PivotTo(base * CFrame.new(v3(shot.Lid.At)))
			lid:PivotTo(base * CFrame.new(v3(spot)) * CFrame.Angles(0, math.rad(ry), 0) * CFrame.Angles(math.rad(rx), 0, math.rad(rz)))
		end
		local B = shot.Beam
		if B then
			local to = v3(Rules.Curve(B.Path, at, 3))
			local from = (where[B.Who] * CFrame.new(v3(B.At))).Position
			-- sem o modelo do helicóptero, o facho vem de bem mais alto: ninguém o vê começar no meio do ar
			aim(if props[B.Who] then from else to + (from - to) * 3, to, B.Wide)
		end

		for i, sound in shot.Sounds or {} do
			if t >= sound[1] and not played[i] then
				played[i] = true
				FX.Sound(sound[2])
			end
		end
		local call = if type(shot.Wail) == "table" then Rules.Curve(shot.Wail, t, 2) else { shot.Wail or 0, 1 } -- volume e tom
		wail(call[1], call[2])
		local caption = shot.Caption ~= nil and (still or (t >= shot.Caption[1] and t < shot.Caption[2]))
		if caption ~= captionOn then
			captionOn = caption
			if hooks.Caption then
				hooks.Caption(caption)
			end
		end

		-- o alarme: a borda vermelha e a luz pulsam devagar (menos de 2 vezes por segundo); parado, ficam acesas
		local ringing = shot.Alarm ~= nil and at >= shot.Alarm
		local glow = if not ringing then 0 elseif still then 0.6 else 0.5 + 0.5 * math.sin(clock * math.pi * 2 * 1.5)
		for _, light in alarms do
			light.Brightness = 3 * glow
		end
		if alarm then
			alarm.Visible = ringing
			for _, edge in alarm:GetChildren() do
				(edge :: Frame).BackgroundTransparency = 1 - 0.75 * glow
			end
		end

		local eye = Workspace.CurrentCamera
		if eye then
			local from, to, fov, roll = Rules.Camera(shot, t, still)
			local view = UI.viewport()
			local aspect = if view.Y > 0 then view.X / view.Y else 16 / 9
			fov = Rules.Fov(fov, aspect)
			if shot.Star then
				to = Rules.Aim(from, to, shot.Star, fov, aspect)
			end
			local star = Rules.Place(shot, shot.Light or "Robber", at)
			if star and not shot.Base then
				fill.CFrame = CFrame.new(v3(Rules.Fill(star, from)))
			end
			local cf = base * CFrame.lookAt(v3(from), v3(to)) * CFrame.Angles(0, 0, math.rad(roll))
			if shot.Shake and not still then
				cf *= CFrame.new(math.noise(clock * 9, 1) * shot.Shake * 2, math.noise(clock * 11, 2) * shot.Shake * 2, 0)
			end
			local land = if shot.Land and not still then Rules.Land(t, shot.Time, shot.Land) else 0
			if land > 0 then -- os últimos segundos: a câmera vai virando a do jogo
				local goal = hooks.Eye and hooks.Eye()
				cf = if goal then cf:Lerp(goal, land) else cf
				fov += (oldFov - fov) * land
			end
			eye.CameraType = Enum.CameraType.Scriptable
			eye.CFrame = cf
			eye.FieldOfView = fov
		end
	end

	function scene.Mount(parent: Instance)
		local screen = UI.create("ScreenGui", { Name = "EntradaCena", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = O.DisplayOrder, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = parent })
		gui = screen
		local edges = UI.create("Frame", { Name = "Alarme", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, Parent = screen })
		for i, side in { { 0, 0, 0.16, 1, 0 }, { 0.84, 0, 0.16, 1, 180 }, { 0, 0, 1, 0.22, 90 }, { 0, 0.78, 1, 0.22, 270 } } do
			UI.create("Frame", { Name = "Borda" .. i, Position = UDim2.fromScale(side[1], side[2]), Size = UDim2.fromScale(side[3], side[4]), BackgroundColor3 = RED, BorderSizePixel = 0, Parent = edges }, {
				UI.create("UIGradient", { Rotation = side[5], Transparency = NumberSequence.new(0, 1) }),
			})
		end
		alarm = edges
		local shops = Workspace:FindFirstChild("Shops")
		for _, shot in O.Shots do
			if shot.Shop then
				table.insert(undo, openDoor(shops and shops:FindFirstChild(shot.Shop)))
			end
		end
		table.insert(undo, hushSigns())
		Opening.Dusk(true)
		scene.Frame(1, 0)
	end

	function scene.Play(list: Hooks?)
		hooks = list or {}
		local started, over = os.clock(), false
		local total, last = Rules.Total(O.Shots), #O.Shots
		local final = O.Shots[last]
		local clear = 0 -- o segundo do último quadro em que a nuvem da troca já sumiu
		for _, smoke in final.Smoke or {} do
			clear = math.max(clear, smoke.To + smoke.Life)
		end
		local function stop(failed: string?)
			over = true
			if hooks.Done then
				hooks.Done(failed)
			end
		end
		connection = RunService.RenderStepped:Connect(function()
			if over or cleared then
				return
			end
			local now = os.clock() - started
			sing(now)
			local index, t = Rules.At(O.Shots, now)
			if not index then
				index, t = last, final.Time + now - total -- acabou: a última imagem fica
			end
			local ok, err = pcall(scene.Frame, index, t, now)
			if not ok then
				stop(tostring(err))
			elseif now >= total and not (hooks.Wait and hooks.Wait(now - total)) and (not late or t - late >= clear) then
				stop(nil)
			end
		end)
	end

	function scene.Clear(seconds: number?)
		if cleared then
			return
		end
		cleared = true
		if connection then
			connection:Disconnect()
		end
		wail(0, 1)
		hush(seconds ~= nil)
		for _, back in undo do
			pcall(back)
		end
		Opening.Dusk(false, seconds)
		for _, actor in actors do
			for _, stop in actor.stops do
				pcall(stop)
			end
			if actor.own and actor.own.halt then
				pcall(actor.own.halt)
			end
		end
		local eye = Workspace.CurrentCamera
		if eye then
			eye.FieldOfView = oldFov
		end
		if gui then
			gui:Destroy()
		end
		folder:Destroy()
	end
	return scene
end

return Opening
