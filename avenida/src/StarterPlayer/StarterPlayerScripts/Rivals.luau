--[[
	Rivals (ModuleScript em StarterPlayer > StarterPlayerScripts): os LADRÕES RIVAIS na tela (Config.Rivals; o corpo de cada um no Config.RivalLook e o jeito dele no
	Shared/RivalClips). O servidor (Game/Rivals) só diz em que rota, em que ponto dela, a que horas e a que velocidade cada um está (o atributo Leg de
	Workspace.Rivals.Rival_<Id>, uma caixa invisível em que se bate): aqui a mesma conta (Shared/RivalRules) põe o corpo no lugar a cada quadro, liso.
	- O servidor mudou de ideia no meio do passo (apanhou, viu alguém): o corpo escorrega até o lugar novo em vez de pular (Show.Slide).
	- Ninguém aparece do nada: cada um sai do bueiro da primeira quadra do seu jeito (o Rise), com a tampa de verdade se mexendo (só nesta tela), e a casa dele cai do céu
	  quando ele chega ao terreno (BaseUp.Guest). Na hora de ir embora, a casa some numa nuvem e ele mergulha no bueiro (o Dive).
	- Ninguém tem texto em cima: só a figurinha do saco, pequena, em quem está carregando, e o contorno dourado de todo mundo que carrega (Highlights).
	- Com "menos movimento", o andar é o do Roblox e nada voa; com gráficos baixos, menos longe e sem notas.
	  Rivals.Start()          liga (o ClientMain chama)
	  Rivals.Step(dt)         um quadro (a conferência ao vivo chama daqui)
	  Rivals.Body(user)       o corpo desenhado do ladrão de número `user` (o User dele, negativo; é o que o cachorro morde), ou nil se ele não está à vista
	  Rivals.Bodies()         os corpos à vista, para o contorno
	  Rivals.Views            (a conferência ao vivo) o que esta tela sabe de cada um
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: any
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local HomeLayout = require(Shared:WaitForChild("HomeLayout"))
local MoodRules = require(Shared:WaitForChild("MoodRules"))
local PedRig = require(Shared:WaitForChild("PedRig"))
local RivalClips = require(Shared:WaitForChild("RivalClips"))
local Rules = require(Shared:WaitForChild("RivalRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local ClipCook = require(script.Parent:WaitForChild("ClipCook"))
local DoorFX = require(script.Parent:WaitForChild("DoorFX"))
local FX = require(script.Parent:WaitForChild("FX"))
local Mood = require(script.Parent:WaitForChild("Mood"))
local Pedestrians = require(script.Parent:WaitForChild("Pedestrians"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local Rivals = {}

local C = Config.Rivals
local S = C.Show
local LOOK = Config.RivalLook
local BLINK = Config.PedestrianLook.Blink
local AWAY = CFrame.new(0, 4000, 0)
local GRIP = { jog = "Empty", sneak = "Empty", grab = "Floor", haul = "Hand", won = "Floor", rise = "Empty", come = "Empty", gone = "Empty", dive = "Empty" } -- como vai o saco em cada jeito
local SEWER = { rise = "Rise", dive = "Dive" } -- saindo do bueiro e entrando nele
local HOLD = 3 -- depois de mergulhar ele fica lá embaixo até o servidor o tirar (s)
local UP = Vector3.new(0, 1, 0)
local player = Players.LocalPlayer

type View = {
	Box: Model, Who: any, Person: any, Body: Model, Rest: Model, Root: BasePart, Lift: number, -- Rest = o corpo parado que o servidor montou
	Text: string, Leg: Rules.Leg?, Route: Rules.Route?, Since: number, Was: string,
	At: Vector3, Yaw: number, Slide: Vector3, Fell: Vector3?, Shown: boolean, Hall: boolean, -- Fell = de onde ele despenca, derrubado no alto; Hall = está no salão, na frente da dona
	Base: string?, Rate: number, Halt: (() -> ())?, Walk: any?, -- Base = o clipe do corpo; Walk = o andar do Roblox ("menos movimento")
	Sack: Model?, Grip: string?, Tool: Model?, Toy: Model?, Scared: boolean, Steps: Sound?, Mark: { Point: Attachment, Gui: BillboardGui, Picture: ImageLabel }?,
	Heap: Model?, Pile: number, Health: number, Cues: { { any } }, Blink: number, Peek: string?, -- Tool = o pé de cabra; Toy = o que ele tem na mão no canto dele
	Lodge: string?, House: (() -> ())?, -- a casa dele: "here" = já mora, "come" = vai cair do céu, "gone" = vai sumir; House = larga o efeito dela
}
type Hole = { View: View, At: Vector3, Lid: Model, Pit: Model, Real: { [BasePart]: number } } -- Real = a tampa do mapa, escondida, e como ela estava

local views: { [Model]: View } = {}
Rivals.Views = views
local bodies: { [number]: Model } = {} -- os que o servidor montou, pelo número da pessoa
local lines: { [string]: any }? = nil
local started, warned = false, false
local ready = false -- os clipes já estão prontos?
local hole: Hole? = nil -- o bueiro, enquanto alguém passa por ele (o servidor deixa um de cada vez)

---------------------------------------------------------------------
-- O mundo
---------------------------------------------------------------------

-- o efeito da casa mora no BaseUp, que só é carregado na hora (a entrada do jogo não espera por ele); a conferência troca
function Rivals.House(plot: Instance, coming: boolean, with: Instance?): () -> ()
	return (require(script.Parent:WaitForChild("BaseUp")) :: any).Guest(plot, coming, with)
end

local function plotOf(index: number): (Instance?, CFrame?)
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	local anchors = plot and plot:FindFirstChild("Anchors")
	return plot, if anchors and anchors:IsA("BasePart") then anchors.CFrame else nil
end

local function routeOf(key: string, who: any): Rules.Route?
	if not lines then
		local map = Workspace:FindFirstChild("Map")
		local value = map and map:FindFirstChild("Trilhas")
		if not (value and value:IsA("StringValue")) then
			return nil
		end
		lines = Rules.Read(value.Value)
	end
	local plots, home = {}, 0
	for n in string.gmatch(key, ":(%d+)") do -- as casas da rota: a dele e, quando é o caso, a da pessoa
		local index = tonumber(n) or 0
		home = if home == 0 then index else home
		local _, frame = plotOf(index)
		if frame then
			plots[index] = Rules.Plot(frame)
		end
	end
	return Rules.Route({ Lines = lines :: any, Plots = plots, People = { [home] = who } }, key)
end

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function localRoot(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function yawOf(x: number, z: number): number
	return math.atan2(-x, -z)
end

---------------------------------------------------------------------
-- O corpo
---------------------------------------------------------------------

-- prende um modelo solto no corpo, no lugar que a ficha diz para o corpo em pé (view.Rest: o corpo como o servidor o montou, parado): num membro (at como as peças do
-- modelo dele), ou, sem membro, em pé no chão do lado dele (at a partir do pé). O modelo fica guardado fora do mundo até alguém pôr
local function pin(view: View, model: Model, limb: string?, at: { number }, turn: { number }?, size: number?)
	model.Parent = nil
	for _, d in model:GetDescendants() do
		if d.Name == "Grip" then
			d:Destroy()
		end
	end
	local name = if limb then PedRig.Limb(limb .. "X") else "HumanoidRootPart"
	local hold, still = view.Body:FindFirstChild(name or ""), view.Rest:FindFirstChild(name or "")
	local root = view.Rest:FindFirstChild("HumanoidRootPart")
	if not (hold and hold:IsA("BasePart") and still and still:IsA("BasePart") and root and root:IsA("BasePart")) then
		return
	end
	model:ScaleTo(size or 1)
	local x, y, z = at[1], at[2], at[3]
	if limb then
		x, y, z = PedRig.Place(LOOK, view.Person, name :: string, at)
	end
	local a = turn or { 0, 0, 0 }
	local spot = root.CFrame * CFrame.new(x, y - view.Lift, z) * CFrame.Angles(math.rad(a[1]), math.rad(a[2]), math.rad(a[3]))
	model:PivotTo(hold.CFrame * still.CFrame:ToObjectSpace(spot))
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local weld = Instance.new("Weld")
			weld.Name = "Grip"
			weld.Part0, weld.Part1, weld.C0 = hold, part, hold.CFrame:ToObjectSpace(part.CFrame)
			weld.Parent = part
			part.Anchored, part.Massless = false, true
		end
	end
end

-- o saco: "Hand" = cheio, no ombro; "Empty" = vazio, indo roubar; "Floor" = em pé no chão, do lado dele; nil = guardado
local function grip(view: View, how: string?)
	local sack, bag = view.Sack, view.Person.Bag
	if not sack or view.Grip == how then
		return
	end
	view.Grip = how
	if how == "Hand" then
		pin(view, sack, "HandR", bag.At, bag.Turn)
	elseif how == "Empty" then
		pin(view, sack, bag.Empty.Limb, bag.Empty.At, bag.Empty.Turn, bag.Empty.Scale)
	elseif how == "Floor" then
		pin(view, sack, nil, bag.Floor)
	end
	sack.Parent = if how then view.Body else nil
end

-- o olho fechado de quem levou uma (as peças do Wink da ficha, por cima do olho)
local function wince(view: View, on: boolean)
	local wear = view.Body:FindFirstChild("Wear")
	for _, part in if wear then wear:GetChildren() else {} do
		if part:IsA("BasePart") and table.find(view.Person.Wink, part.Name) then
			part.Transparency = if on then 0 else 1
		end
	end
end

-- o susto: os olhos arregalados e a boca aberta
local function scare(view: View, on: boolean)
	if view.Scared ~= on then
		view.Scared = on
		Pedestrians.Face(view.Body, on, LOOK)
	end
end

local function make(box: Model): View?
	local who = Rules.Find(box:GetAttribute("Rival"))
	local number = if who then table.find(C.People, who) else nil
	local source = if number then bodies[number] else nil
	local from = source and source:FindFirstChild("HumanoidRootPart")
	if not (who and number and source and from and from:IsA("BasePart")) then
		return nil
	end
	local lift = (tonumber(source:GetAttribute("HipHeight")) or 2) + from.Size.Y / 2
	local body = source:Clone()
	body.Name = who.Id
	local root = body:FindFirstChild("HumanoidRootPart") :: BasePart
	root.CFrame = AWAY
	body.Parent = FX.Folder()
	local view: View = {
		Box = box, Who = who, Person = LOOK.People[number], Body = body, Rest = source, Root = root, Lift = lift,
		Text = "", Leg = nil, Route = nil, Since = os.clock(), Was = "", At = Vector3.zero, Yaw = 0, Slide = Vector3.zero, Fell = nil, Shown = false, Hall = false,
		Base = nil, Rate = 1, Halt = nil, Walk = nil, Sack = nil, Grip = nil, Tool = nil, Toy = nil, Scared = false, Steps = nil, Mark = nil, Heap = nil, Pile = 0,
		Health = tonumber(box:GetAttribute("Health")) or 0, Cues = {}, Blink = 0, Peek = nil, Lodge = nil, House = nil,
	}
	local tool, toy = view.Person.Tool, view.Person.Corner.Hold
	view.Sack, view.Tool, view.Toy = FX.Made(view.Person.Bag.Model), FX.Made(tool.Model), FX.Made(toy.Model)
	if view.Tool then
		pin(view, view.Tool, "HandR", tool.At, tool.Turn)
	end
	if view.Toy then
		pin(view, view.Toy, toy.Limb, toy.At, toy.Turn)
	end
	wince(view, false)
	views[box] = view
	return view
end

local function hush(view: View)
	if view.Steps then
		view.Steps:Destroy()
		view.Steps = nil
	end
end

local function still(view: View)
	if view.Halt then
		view.Halt()
	end
	view.Base, view.Halt = nil, nil
	hush(view)
end

-- a risada de cada um: a ordem das pessoas
local function laugh(view: View): string
	local n = table.find(C.People, view.Who) or 1
	return "RivalRi" .. n
end

local function ground(view: View): CFrame
	return CFrame.new(view.At + UP * 0.2) * CFrame.Angles(math.pi / 2, 0, 0) -- (o jato do Puff sai para a frente: aqui, para cima)
end

---------------------------------------------------------------------
-- O bueiro: a tampa do mapa some só nesta tela, e uma igual faz o que o jeito de cada um manda (RivalClips.Lid)
---------------------------------------------------------------------

local function lidAt(at: Vector3): Instance?
	local map = Workspace:FindFirstChild("Map")
	local decor = map and map:FindFirstChild("AvenueDecor")
	for _, model in if decor then decor:GetChildren() else {} do
		local rim = if model.Name == "RoadManhole" then model:FindFirstChild("Manhole") else nil
		if rim and rim:IsA("BasePart") and (rim.Position - at).Magnitude < 1 then
			return model
		end
	end
	return nil
end

-- fecha: a tampa do mapa volta a aparecer
local function shut(view: View)
	local h = hole
	if h and h.View == view then
		hole = nil
		h.Lid:Destroy()
		h.Pit:Destroy()
		for part, was in h.Real do
			part.LocalTransparencyModifier = was
		end
	end
end

local function open(view: View, at: Vector3): Hole
	if hole then
		shut((hole :: Hole).View)
	end
	local real = lidAt(at)
	local lid, pit = Instance.new("Model"), Instance.new("Model")
	local h: Hole = { View = view, At = at, Lid = lid, Pit = pit, Real = {} }
	lid.Name, pit.Name = "RivalLid", "RivalPit"
	for _, part in if real then real:GetDescendants() else {} do
		if part:IsA("BasePart") and part.Transparency < 1 then
			local copy = part:Clone()
			copy.Anchored, copy.CanCollide, copy.CanTouch, copy.CanQuery = true, false, false, false
			copy.LocalTransparencyModifier = 0
			copy.Parent = lid
			h.Real[part] = part.LocalTransparencyModifier
		end
	end
	if not next(h.Real) then -- o mapa sem a tampa (não acontece): um disco de ferro no lugar
		FX.Block(lid, Vector3.new(0.16, 2.8, 2.8), { 78, 88, 112 }, Enum.PartType.Cylinder).CFrame = CFrame.new(at + UP * 0.08) * CFrame.Angles(0, 0, math.pi / 2)
	end
	lid.WorldPivot = CFrame.new(at)
	for _, disc in S.Sewer.Pit do
		FX.Block(pit, Vector3.new(0.06, disc[1], disc[1]), disc[3], Enum.PartType.Cylinder).CFrame = CFrame.new(at + UP * (disc[2] - 0.03)) * CFrame.Angles(0, 0, math.pi / 2)
	end
	lid.Parent = FX.Folder()
	return h
end

-- v = onde a tampa está, no quadro do corpo dele: { x, y, z, giro x, y, z }
local function sewer(view: View, route: Rules.Route, v: { number })
	local h = hole
	if not h or h.View ~= view then
		h = open(view, Vector3.new(Rules.Hole(route)))
		hole = h
	end
	local this = h :: Hole
	for part in this.Real do
		part.LocalTransparencyModifier = 1
	end
	local turn = CFrame.Angles(0, view.Yaw, 0)
	this.Lid:PivotTo(CFrame.new(this.At) * turn * CFrame.new(v[1], v[2], v[3]) * CFrame.Angles(math.rad(v[4]), math.rad(v[5]), math.rad(v[6])) * turn:Inverse())
	this.Pit.Parent = if math.abs(v[1]) + math.abs(v[2]) + math.abs(v[3]) > S.Sewer.Moved then FX.Folder() else nil
end

-- o que se ouve e a poeira de cada batida (RivalClips.Beats)
local function thump(view: View, what: string)
	local h = hole
	local at = if h and h.View == view then h.At else view.At
	if what == "laugh" then
		FX.Sound(laugh(view), at + UP * 4, 0.8)
		return
	elseif what == "smoke" then
		local cloud = S.Sewer.Cloud
		FX.Play("Smoke", at, { seconds = cloud.Seconds, radius = cloud.Radius, colors = S.Cloud.Colors, sound = "RivalFumaca" })
		return
	end
	local row = S.Sewer.Beats[what]
	if row[4] == "foot" then
		at = view.At
	end
	FX.Sound(row[1], at + UP, row[2], row[3])
	if row[5] > 0 and not SceneKit.Still() then
		FX.Puff(CFrame.new(at + UP * 0.2) * CFrame.Angles(math.pi / 2, 0, 0), S.Dust, row[5])
	end
end

---------------------------------------------------------------------
-- A casa dele: cai do céu quando ele chega ao terreno, e some numa nuvem quando ele já vai longe (BaseUp.Guest)
---------------------------------------------------------------------

local function lodge(view: View, leg: Rules.Leg)
	local going = leg.Kind == "gone" or leg.Kind == "dive"
	if view.Lodge == "gone" or (view.Lodge ~= nil and not going) then
		return
	end
	local plot = plotOf(tonumber(view.Box:GetAttribute("Home")) or 0)
	if not plot then
		return
	end
	local built = plot:GetAttribute("Rival") == view.Who.Id
	if view.House then
		view.House()
		view.House = nil
	end
	if going then
		view.Lodge = "gone"
		view.House = if built then Rivals.House(plot, false, view.Heap) else nil
	else
		view.Lodge = if built then "here" else "come"
		view.House = if built then nil else Rivals.House(plot, true)
	end
end

local function drop(view: View)
	views[view.Box] = nil
	still(view)
	shut(view)
	if view.House and view.Lodge == "come" then
		view.House() -- (indo embora, a casa acaba de sumir sozinha)
	end
	if view.Shown and not (view.Leg and view.Leg.Kind == "dive") and not SceneKit.Still() then -- tirado no meio do caminho: some numa nuvem
		FX.Puff(ground(view), S.Dust, 1.5)
	end
	for _, thing in { view.Sack or false, view.Tool or false, view.Toy or false, view.Heap or false, view.Body } do
		if thing then
			thing:Destroy()
		end
	end
end

---------------------------------------------------------------------
-- O jeito dele
---------------------------------------------------------------------

-- o clipe do corpo, no passo certo para o pé não patinar
local function play(view: View, clip: string?, speed: number, seconds: number?, from: number?)
	if not clip then
		still(view)
		return
	end
	local rate = if seconds then 1 else RivalClips.Rate(view.Person, clip, speed)
	if view.Base == clip and math.abs(rate - view.Rate) <= view.Rate * 0.1 then
		return
	end
	if view.Halt then
		view.Halt()
	end
	Pedestrians.Stride(view.Walk, nil)
	view.Base, view.Rate = clip, rate
	view.Halt = BodyAnim.Play(view.Body, RivalClips.Name(view.Who.Id, clip), if seconds then { seconds = seconds, from = from } else { speed = rate })
end

local function over(view: View, clip: string)
	BodyAnim.Play(view.Body, RivalClips.Name(view.Who.Id, clip))
end

-- "menos movimento": o andar do Roblox, como o povo da rua
local function plain(view: View, speed: number)
	if view.Base then
		still(view)
	end
	view.Walk = view.Walk or Pedestrians.Tracks(view.Body)
	Pedestrians.Stride(view.Walk, speed)
end

local function head(view: View): () -> Vector3?
	local part = view.Body:FindFirstChild("Head")
	return function(): Vector3?
		return if view.Shown and part and part:IsA("BasePart") and part.Parent then part.Position else nil
	end
end

local function cloud(view: View, size: number)
	FX.Play("Smoke", view.At, { seconds = S.Cloud.Seconds * size, radius = S.Cloud.Radius * size, colors = S.Cloud.Colors, sound = "RivalFumaca" })
end

local function flash(view: View)
	local light = Instance.new("Highlight")
	light.Name = "RivalFlash"
	light.DepthMode = Enum.HighlightDepthMode.Occluded
	light.FillColor, light.FillTransparency, light.OutlineTransparency = Color3.fromRGB(255, 252, 240), 0.25, 1
	light.Adornee = view.Body
	light.Parent = FX.Folder()
	task.delay(0.09, function()
		light:Destroy()
	end)
end

local function door(key: string)
	local index = tonumber(string.match(key, "^casa:%d+:(%d+)")) or 0
	local plot = plotOf(index)
	if plot then
		DoorFX.Pass(plot, S.Door.Way, S.Door.Seconds)
	end
end

-- o que acontece na hora em que ele muda de jeito. fresh = mudou agora, e não antes de ele aparecer nesta tela
local function changed(view: View, leg: Rules.Leg, was: Rules.Leg?, fresh: boolean)
	local kind, before = leg.Kind, if was then was.Kind else ""
	local at = view.At + UP * 2.5
	table.clear(view.Cues)
	view.Peek = nil
	hush(view)
	if kind == "sneak" and fresh then
		view.Steps = FX.Loop("RivalPassos", view.Root)
	end
	if not fresh then
		return
	end
	local function cue(after: number, fn: () -> ())
		table.insert(view.Cues, { after, fn })
	end
	local pass = SEWER[kind]
	if pass then
		local gone = Workspace:GetServerTimeNow() - leg.T
		for _, beat in if SceneKit.Still() then S.Sewer.Calm[pass] else RivalClips.Beats(view.Who.Id, pass) do
			local after = beat[1] * C.Arrive[pass] - gone
			if after > -S.Sewer.Late then
				cue(after, function()
					thump(view, beat[2])
				end)
			end
		end
	elseif kind == "haul" and before == "grab" then
		FX.Sound(laugh(view), at, 0.7, 1.06)
	elseif kind == "haul" and before == "smoke" then
		cloud(view, 0.6)
	elseif kind == "smoke" then
		cloud(view, 1)
	elseif kind == "hit" then
		FX.Sound("RivalUi", at, 0.9, 0.95 + 0.1 * math.random())
	elseif kind == "down" then
		local had = was ~= nil and was.Bag ~= ""
		cue(if before == "thrown" then 0 else S.Land, function()
			FX.Sound("RivalCai", view.At, 1)
			FX.Puff(ground(view), S.Dust)
			if had and not SceneKit.Still() then
				SceneKit.Notes(view.At + UP * 2, view.At.Y, S.Notes, Config.BaseUp.Note)
			end
			FX.Play("Dizzy", view.Body, { seconds = C.Down - S.Land - 0.3, body = false })
		end)
	elseif kind == "angry" then
		Mood.Pop("Bravo", head(view), 1.3)
	elseif kind == "won" then
		FX.Sound(laugh(view), at, 0.9)
	elseif kind == "inside" then
		door(leg.Key)
	elseif before == "inside" then -- saiu da casa: com o saco, assustado ou voando
		door(leg.Key)
		if kind == "scare" then
			Mood.Pop("Susto", head(view), 1.3)
		elseif kind == "thrown" then
			FX.Sound("Throw", at, 0.8, 0.62)
			FX.Sound("TossFly", at, 0.5, 1.1)
			FX.Puff(ground(view), S.Dust)
		end
	end
end

local function apply(view: View, leg: Rules.Leg, was: Rules.Leg?)
	local base, top = Rules.Act(leg.Kind, leg.Bag ~= "", if was then was.Kind else nil)
	if leg.Kind ~= "hit" then
		grip(view, GRIP[leg.Kind])
	end
	if view.Tool then
		view.Tool.Parent = if leg.Kind == "pry" then view.Body else nil
	end
	if view.Toy then
		view.Toy.Parent = if leg.Kind == "rest" then view.Body else nil
	end
	wince(view, leg.Kind == "hit" or leg.Kind == "down")
	scare(view, leg.Kind == "scare" or leg.Kind == "thrown" or leg.Kind == "bitten")
	view.Body:SetAttribute("Carrying", if leg.Bag ~= "" then 1 else nil) -- o contorno dourado
	view.Body:SetAttribute("Hidden", if base then nil else true)
	if not SceneKit.Still() or leg.Kind == "rest" then -- (sentado no canto dele, ele só respira: vale também com "menos movimento")
		local pass = SEWER[leg.Kind]
		if pass then
			play(view, base, 0, C.Arrive[pass] + (if pass == "Dive" then HOLD else 0), math.max(0, Workspace:GetServerTimeNow() - leg.T))
		else
			play(view, base, math.abs(leg.V), if leg.Kind == "down" and base == "Fall" then C.Down elseif leg.Kind == "up" then C.Up else nil)
		end
		if top and was then
			over(view, top)
		end
	end
end

---------------------------------------------------------------------
-- A figurinha de quem carrega, e o monte de sacos do quintal
---------------------------------------------------------------------

local function mark(view: View, now: number, far: number)
	local leg = view.Leg
	local M = S.Mark
	local on = view.Shown and leg ~= nil and leg.Bag ~= "" and far <= M.Far and not SceneKit.Busy()
	local sign = view.Mark
	if not on then
		if sign then
			sign.Gui.Enabled = false
		end
		return
	end
	if not sign then
		local image = AssetIds.rival_saco
		if type(image) ~= "string" or image == "" then
			return
		end
		local point = Instance.new("Attachment")
		point.Name = "SackMark"
		point.Parent = view.Root
		local gui = UI.create("BillboardGui", { Name = "SackMark", Adornee = point, LightInfluence = 0, MaxDistance = M.Far * 1.3, Parent = point }) :: BillboardGui
		local picture = UI.create("ImageLabel", {
			AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), BackgroundTransparency = 1, Image = image, ScaleType = Enum.ScaleType.Fit, Parent = gui,
		}) :: ImageLabel
		sign = { Point = point, Gui = gui, Picture = picture }
		view.Mark = sign
	end
	local this = sign :: any
	local side = MoodRules.Pixels(UI.currentScale(), M)
	local beat = if SceneKit.Still() then 1 else 1 + M.Pulse * math.sin(now * 5)
	this.Point.Position = Vector3.new(0, view.Person.Scale[1] * 5 - view.Lift + M.High, 0)
	this.Gui.Size = UDim2.fromOffset(side * 1.3, side * 1.3)
	this.Picture.Size = UDim2.fromOffset(side * beat, side * beat)
	this.Gui.AlwaysOnTop = string.match((leg :: Rules.Leg).Key, "^casa:%d+:(%d+)") ~= nil and Rivals.Mine(view) -- o saco é da casa desta pessoa: dá para ver atrás das coisas
	this.Gui.Enabled = true
end

-- ele leva o que é desta pessoa?
function Rivals.Mine(view: View): boolean
	local leg = view.Leg
	local plot = leg and plotOf(tonumber(string.match(leg.Key, "^casa:%d+:(%d+)")) or 0)
	return plot ~= nil and plot:GetAttribute("Owner") == player.UserId
end

local function heap(view: View)
	local plot = plotOf(tonumber(view.Box:GetAttribute("Home")) or 0)
	local n = if plot and plot:GetAttribute("Rival") == view.Who.Id then tonumber(view.Box:GetAttribute("Pile")) or 0 else 0 -- (o monte vai embora com a casa)
	if n == view.Pile then
		return
	end
	local grew = n > view.Pile
	view.Pile = n
	if n <= 0 then
		if view.Heap then
			view.Heap:Destroy()
			view.Heap = nil
		end
		return
	end
	local model = view.Heap or FX.Made("MonteSacos")
	local _, frame = plotOf(tonumber(view.Box:GetAttribute("Home")) or 0)
	if not (model and frame) then
		return
	end
	view.Heap = model
	local x, y, z, yaw = Rules.Stage()
	local at = S.Heap
	model:PivotTo(frame * CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0) * CFrame.new(at[1], at[2], at[3]) * CFrame.Angles(0, math.rad(at[4]), 0))
	for _, part in model:GetDescendants() do
		local step = tonumber(string.match(part.Name, "^Monte(%d)"))
		if step and part:IsA("BasePart") then
			part.Transparency = if step <= n then 0 else 1
			part.CastShadow = step <= n
		end
	end
	model.Parent = FX.Folder()
	if grew and view.Shown and not SceneKit.Still() then
		FX.Puff(CFrame.new(model:GetPivot().Position + UP * 0.2) * CFrame.Angles(math.pi / 2, 0, 0), S.Dust, 0.6)
	end
end

---------------------------------------------------------------------
-- Onde ele está agora
---------------------------------------------------------------------

-- o dono está no salão quando ele entra: aparece na porta, dá de cara com a pessoa e volta correndo. Só na tela do dono
local function peek(view: View, leg: Rules.Leg, t: number): (Vector3?, number, number)
	local index = tonumber(string.match(leg.Key, "^casa:%d+:(%d+)")) or 0
	local plot, frame = plotOf(index)
	if not (plot and frame) or player:GetAttribute("HomeIn") ~= index or plot:GetAttribute("Owner") ~= player.UserId then
		return nil, 0, 0
	end
	local P = S.Peek
	local z, speed, step = P.From, 0, "in"
	local long = math.abs(P.To - P.From)
	if t < P.Walk then
		z, speed = P.From + (P.To - P.From) * t / P.Walk, long / P.Walk
	elseif t < P.Walk + P.Stand then
		z, step = P.To, "see"
	elseif t < P.Walk + P.Stand + P.Back then
		z, speed, step = P.To + (P.From - P.To) * (t - P.Walk - P.Stand) / P.Back, long / P.Back, "out"
	else
		return nil, 0, 0
	end
	if view.Peek ~= step then
		view.Peek = step
		if not SceneKit.Still() then
			play(view, if step == "in" then "Sneak" else "Run", speed)
			if step == "see" then
				over(view, "Scare")
			end
		end
		if step == "see" then
			scare(view, true)
			FX.Sound("RivalUi", view.At + UP * 2, 0.8, 1.15)
			Mood.Pop("Susto", head(view), 1.3, true, true)
		end
	end
	local at = (frame * CFrame.new(0, HomeLayout.Up, HomeLayout.DoorZ + z)).Position
	local look = frame.LookVector * (if step == "out" then -1 else 1)
	return at, yawOf(look.X, look.Z), speed
end

local function place(view: View, leg: Rules.Leg, route: Rules.Route, now: number): (Vector3, number?)
	local t = now - leg.T
	if leg.Kind == "thrown" then
		t = math.min(t, C.Raid.Thrown) -- bateu no chão: espera ali o servidor dizer que caiu
	end
	local s = Rules.Where(route, leg.S, leg.V, t)
	local x, y, z, dx, dz = Rules.At(route, s)
	local yaw: number? = nil
	if leg.V ~= 0 then
		local side = if leg.V < 0 then -1 else 1
		yaw = yawOf(dx * side, dz * side)
	elseif leg.Kind == "grab" or leg.Kind == "pry" or leg.Kind == "dive" then
		yaw = yawOf(dx, dz) -- de frente para o balcão, para a porta ou para o bueiro
	elseif leg.Kind == "rise" then
		yaw = yawOf(-dx, -dz) -- de costas para o bueiro de onde saiu, já virado para casa
	elseif leg.Kind == "rest" or leg.Kind == "won" then
		local _, frame = plotOf(tonumber(string.match(leg.Key, "^%a+:(%d+)")) or 0)
		local _, _, _, turn = Rules.Spot(view.Who)
		if frame then
			local look = frame:VectorToWorldSpace(Vector3.new(-math.sin(turn), 0, -math.cos(turn)))
			yaw = yawOf(look.X, look.Z)
		end
	elseif leg.Kind == "angry" then
		local root = localRoot()
		if root and (root.Position - Vector3.new(x, y, z)).Magnitude <= S.Glare then
			yaw = yawOf(root.Position.X - x, root.Position.Z - z)
		end
	end
	if leg.Kind == "thrown" then
		local u = math.clamp(t / C.Raid.Thrown, 0, 1)
		y += 4 * S.Flight * u * (1 - u)
	end
	return Vector3.new(x, y, z), yaw
end

local function blink(view: View, now: number)
	if now < view.Blink then
		return
	end
	if view.Blink > 0 and not view.Scared then
		Pedestrians.Eyes(view.Body, 0.12)
		task.delay(BLINK.Time, function()
			if view.Body.Parent then
				Pedestrians.Eyes(view.Body, 1)
			end
		end)
	end
	view.Blink = now + BLINK.Every[1] + (BLINK.Every[2] - BLINK.Every[1]) * math.random()
end

local function step(view: View, dt: number, eye: Vector3)
	local now, clock = Workspace:GetServerTimeNow(), os.clock()
	local text = view.Box:GetAttribute("Leg")
	local moved = type(text) == "string" and text ~= view.Text
	local was = view.Leg
	if moved then
		view.Text = text
		local leg = Rules.Leg(text)
		if leg and (not view.Route or not was or was.Key ~= leg.Key) then
			view.Route = routeOf(leg.Key, view.Who)
		end
		view.Leg = leg
	end
	local leg, route = view.Leg, view.Route
	if leg then
		lodge(view, leg)
	end
	heap(view)
	if not (leg and route) then
		view.Root.CFrame = AWAY
		view.Shown = false
		return
	end
	local new = moved and (not was or was.Kind ~= leg.Kind)
	if new then
		view.Since = clock
	end
	local at: Vector3?, yaw: number?, speed = nil, nil, math.abs(leg.V)
	if Rules.Act(leg.Kind, leg.Bag ~= "", if was then was.Kind else nil) then
		at, yaw = place(view, leg, route, now)
	end
	if moved then -- antes de o corpo sair do lugar: a nuvem e a queda são onde ele estava
		if at and view.Shown and not view.Hall then
			local gap = view.At - at
			view.Slide = if gap.Magnitude <= S.Leap then gap else Vector3.zero
			view.Fell = if leg.Kind == "down" and gap.Y > 1 and gap.Magnitude <= S.Leap * 3 then gap else nil -- no meio do salto por cima do portão
		else
			view.Slide, view.Fell = Vector3.zero, nil
		end
		if at and (view.Hall or not view.Shown) then
			view.At = at
			view.Yaw = yaw or view.Yaw
		end
		if new then
			changed(view, leg, was, was ~= nil or (leg.Kind == "rise" and now - leg.T < 1)) -- (saindo do bueiro ele acabou mesmo de aparecer)
		end
		apply(view, leg, was)
	end
	local hall = false
	if leg.Kind == "inside" then
		at, yaw, speed = peek(view, leg, clock - view.Since)
		hall = at ~= nil
		view.Body:SetAttribute("Hidden", if hall then nil else true)
		view.Yaw = if hall and not view.Hall then yaw :: number else view.Yaw
	end
	view.Hall = hall
	if not at then
		view.Root.CFrame = AWAY
		view.Shown = false
		mark(view, clock, math.huge)
		return
	end
	if view.Fell then
		local u = math.min((clock - view.Since) / S.Land, 1)
		view.Slide = view.Fell * (1 - u * u)
		view.Fell = if u < 1 then view.Fell else nil
	else
		view.Slide *= math.exp(-dt / S.Slide)
	end
	view.At = at + view.Slide
	if yaw then
		local gap = math.atan2(math.sin(yaw - view.Yaw), math.cos(yaw - view.Yaw))
		view.Yaw += math.clamp(gap, -S.Turn * dt, S.Turn * dt)
	end
	local far = (view.At - eye).Magnitude
	local lift, ahead = 0, 0
	local pass = SEWER[leg.Kind]
	local calm = pass ~= nil and (SceneKit.Still() or not ready or far > (if low() then Config.BodyAnim.FarLow else Config.BodyAnim.Far) - 5) -- sem clipe: o corpo parado sobe e desce
	if pass then
		local u = math.clamp((now - leg.T) / C.Arrive[pass], 0, 1)
		local lid: { number }
		if calm then
			lift, ahead, lid = RivalClips.Calm(pass, u)
		else
			lid = RivalClips.Lid(view.Who.Id, pass, u)
		end
		sewer(view, route, lid)
	else
		shut(view)
	end
	view.Root.CFrame = CFrame.new(view.At + UP * (view.Lift + lift)) * CFrame.Angles(0, view.Yaw, 0) * CFrame.new(0, 0, ahead)
	view.Shown = true
	if far <= (if low() then S.Low else S.Far) then
		if calm then
			plain(view, 0)
		elseif SceneKit.Still() and leg.Kind ~= "rest" then
			plain(view, speed)
		elseif not view.Base and not hall then
			apply(view, leg, nil) -- chegou perto (ou o "menos movimento" foi desligado): volta ao jeito de agora
		end
		blink(view, clock)
	elseif view.Base then
		still(view)
	end
	while view.Cues[1] and clock - view.Since >= view.Cues[1][1] do
		table.remove(view.Cues, 1)[2]()
	end
	local health = tonumber(view.Box:GetAttribute("Health")) or 0
	if health < view.Health then
		flash(view)
	end
	view.Health = health
	mark(view, clock, far)
end

---------------------------------------------------------------------

function Rivals.Body(user: number): Model?
	for _, view in views do
		if view.Who.User == user and view.Shown then
			return view.Body
		end
	end
	return nil
end

function Rivals.Bodies(): { Model }
	local list = {}
	for _, view in views do
		if view.Shown then
			table.insert(list, view.Body)
		end
	end
	return list
end

function Rivals.Step(dt: number)
	local folder = Workspace:FindFirstChild("Rivals")
	local camera = Workspace.CurrentCamera
	if not (folder and camera) then
		return
	end
	for box, view in views do
		if box.Parent ~= folder then
			drop(view)
		end
	end
	for _, box in folder:GetChildren() do
		if box:IsA("Model") then
			local view = views[box] or make(box)
			if view then
				local ok, err = pcall(step, view, dt, camera.CFrame.Position)
				if not ok and not warned then
					warned = true
					warn("[Rivals]", err)
				end
			end
		end
	end
end

function Rivals.Start()
	if started or not C.On then
		return
	end
	started = true
	local source = ReplicatedStorage:WaitForChild("RivalBodies", S.Wait)
	if not source then
		return -- sem corpos: os golpes na caixa continuam valendo, mas ninguém aparece (não acontece: há a reserva do servidor)
	end
	local function take(body: Instance)
		local number = body:GetAttribute("Outfit")
		if body:IsA("Model") and type(number) == "number" then
			BodyAnim.Arrived(body) -- quem aparece na rua é uma cópia deste: ele tem de estar inteiro
			bodies[number] = body
		end
	end
	source.ChildAdded:Connect(take)
	for _, body in source:GetChildren() do
		task.spawn(take, body)
	end
	RunService.PreRender:Connect(Rivals.Step)
	-- os clipes deles são muitas contas: vão para a fila (com pressa só se há algum deles na praça). Quem aparecer antes disso anda sem clipe
	RivalClips.Register(BodyClips.Clips, LOOK)
	local list, at = {}, 1
	for kind in RivalClips.Kinds do
		for _, person in LOOK.People do
			table.insert(list, BodyClips.Get(RivalClips.Name(person.Id, kind)))
		end
	end
	ClipCook.Add(function(): (any, number?)
		local left = ClipCook.Next(list, at)
		if left then
			at = left
			return list[left], if next(views) then S.Hurry else Config.BodyAnim.Gone
		end
		ready = true
		for _, view in views do
			view.Base = nil -- agora há clipe: o próximo quadro toca o de cada um
		end
		return nil
	end)
end

return Rivals
