--[[
	JailScene (ModuleScript em StarterPlayer > StarterPlayerScripts): a DELEGACIA DA AVENIDA na tela de quem foi preso (Config.Jail). A cela, o Sargento
	Bigode e as ferramentas (modelo do Blender, ou as peças simples do Shared/JailLook) nascem só nesta tela, no escuro do nocaute, e somem Fold s
	depois; na rua não fica nada. O instante inteiro (corpo, cachorro, câmera, pó) é uma conta do Shared/JailActs; o desafio é o Shared/JailRules.
	O servidor (Game/Jail) decide: daqui só vão a hora de cada toque ("Tap") e o DESISTIR ("Quit"). A mesma conta roda aqui na hora, para o
	acerto aparecer no dedo; se ele não aceitar um toque ("Fix"), aquele toque sai da conta. "Out" diz como acabou e "Rise", o bueiro em que brotou.
	Uma cena de cada vez, pela hora do servidor:
	  Dark (a ficha da delegacia no escuro) -> Enter -> Dig, Saw ou Key -> OutDig, OutSaw, OutKey ou Fail -> Rise (o bueiro)
	  • JailScene.Start()            liga o ouvido
	  • JailScene.On[recado](dados)  o que chega do servidor (a conferência ao vivo também chama daqui)
	  • JailScene.Step()             um quadro
	  • JailScene.Press(sim)         apertou ou soltou o botão
	  • JailScene.Busy() -> boolean
	Qualquer fim devolve tudo: a câmera, a luz, o som, os botões e o corpo. Um vigia faz o mesmo se o servidor sumir ou o boneco mudar.
]]

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local JailActs = require(Shared:WaitForChild("JailActs"))
local JailLook = require(Shared:WaitForChild("JailLook"))
local JailRules = require(Shared:WaitForChild("JailRules"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local Ambience = require(script.Parent:WaitForChild("Ambience"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local JailScreen = require(script.Parent:WaitForChild("JailScreen"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local KnockFX = require(script.Parent:WaitForChild("KnockFX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local MugShot = require(script.Parent:WaitForChild("MugShot"))
local NightLights = require(script.Parent:WaitForChild("NightLights"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RobStage = require(script.Parent:WaitForChild("RobStage"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))
local Weather = require(script.Parent:WaitForChild("Weather"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local player = Players.LocalPlayer
local J = Config.Jail
local JailScene = { On = {} :: { [string]: (any) -> () } }

local ACTION, GIVE_UP, STEP = "AvenidaCadeia", "AvenidaCadeiaSair", "AvenidaCadeia"
local AWAY = CFrame.new(0, 4000, 0)
local KEEP = { AvenidaCinema = true, AvenidaCadeia = true, AvenidaCadeiaEscuro = true }
local JOINTS = {
	"Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist",
	"RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle",
}
local FALL, SHUT = 0.3, 0.26 -- s em que ela ainda se vê caindo na rua, e quanto leva para escurecer
local CARD = 1.15 -- s da ficha da delegacia
local READY = 0.55 -- s antes de o relógio andar em que os botões aparecem
local SILENCE = 7 -- s sem resposta depois do tempo dela: a tela desiste sozinha
local AFTER, GLIDE = 0.45, 0.5 -- no bueiro: s depois de solta e a volta da câmera
local WORD = 2.1 -- s do letreiro da fuga
local CHALK = { 240, 242, 232 }

type Actor = { character: Model, root: BasePart, humanoid: Humanoid, rig: any, limbs: { [BasePart]: boolean }, pose: { [string]: CFrame } }
type Stay = {
	id: number, kind: string, round: any, start: number, seconds: number, escapes: number, spoon: number, frame: CFrame, bag: any,
	black: number, scene: string, since: number, beat: number, built: number, over: boolean, film: boolean, own: boolean, extra: any,
	taps: { any }, holding: boolean, marks: number, wake: number, breath: number, lit: boolean,
	folder: Folder?, cell: any, labels: { [string]: { number } }, away: { [string]: boolean }, dog: any, tools: { [string]: any }, used: { [string]: CFrame }, draw: any,
	actor: Actor?, screen: any, cam: CFrame, fov: number, close: number?, word: ((number) -> ())?, links: { RBXScriptConnection }, warned: boolean,
}
local stay: Stay? = nil
local remote: RemoteEvent? = nil

JailScene.Now = function(): number
	return workspace:GetServerTimeNow()
end

function JailScene.Busy(): boolean
	return stay ~= nil
end

---------------------------------------------------------------------
-- O apagão
---------------------------------------------------------------------

local veil: Frame? = nil

-- quanto esse dinheiro do malote vale para a pessoa: o servidor manda o preço da rua (ou o dinheiro da vítima: LevelRules.Slip), e o valor é o da base de quem leva
local function worth(bag: any, amount: number): number
	local part = table.clone(bag) -- (com o resto da ficha: o dinheiro de uma base se converte pelo nível e pela renda de quem foi roubado)
	part.Amount = amount
	return LevelRules.Bag(part, LevelRules.Level({ Farm = player:GetAttribute("BaseLevel") }))
end

local function curtain(clear: number, seconds: number)
	local sheet = veil
	if not sheet then
		if clear >= 1 then
			return
		end
		local gui = UI.create("ScreenGui", {
			Name = "AvenidaCadeiaEscuro", DisplayOrder = Config.MugShot.DisplayOrder - 1, ScreenInsets = Enum.ScreenInsets.None, ResetOnSpawn = false, Parent = player:WaitForChild("PlayerGui"),
		})
		local made: Frame = UI.create("Frame", { Name = "Black", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(), BackgroundTransparency = 1, BorderSizePixel = 0, Skin = false, Parent = gui })
		sheet, veil = made, made
	end
	local black = sheet :: Frame
	if seconds <= 0 then
		black.BackgroundTransparency = clear
	else
		TweenService:Create(black, TweenInfo.new(seconds, Enum.EasingStyle.Quad), { BackgroundTransparency = clear }):Play()
	end
	if clear >= 1 then
		veil = nil
		task.delay(seconds + 0.05, function()
			(black.Parent :: Instance):Destroy()
		end)
	end
end

---------------------------------------------------------------------
-- A luz, o som e os botões do lugar
---------------------------------------------------------------------

local saved: { [Instance]: { [string]: any } } = {}
local routeGui: ScreenGui? = nil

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

local function lights(on: boolean)
	if on then
		local L = JailActs.Light
		local air, soft = MalaModel.Color(L.Air), MalaModel.Color(L.Ambient)
		ZoneLight.Rest(true)
		ZoneLight.Hold(L.Clock)
		Weather.Hush(true)
		NightLights.Hold(false)
		set(Lighting, { Ambient = soft, OutdoorAmbient = soft, Brightness = L.Brightness, ColorShift_Top = Color3.new() })
		set(Lighting:FindFirstChildWhichIsA("Atmosphere"), { Density = 0, Haze = 0, Glare = 0, Offset = 0, Color = air, Decay = air })
		set(Lighting:FindFirstChildWhichIsA("ColorCorrectionEffect"), { TintColor = MalaModel.Color(L.Tint), Saturation = L.Saturation, Contrast = L.Contrast, Brightness = L.Bright })
		set(Lighting:FindFirstChildWhichIsA("BloomEffect"), { Intensity = L.Bloom })
		Ambience.Room({ Id = "", Volume = 0, Speed = 1, Muffle = { -16, -5 } })
		Wayfinder.Indoors(true)
		local route = player:WaitForChild("PlayerGui"):FindFirstChild("AvenidaRoute")
		if route and route:IsA("ScreenGui") and route.Enabled then
			route.Enabled, routeGui = false, route
		end
		return
	end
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
	Wayfinder.Indoors(false)
	if routeGui then
		routeGui.Enabled, routeGui = true, nil
	end
end

local function inputKind(): string
	local last = UserInputService:GetLastInputType()
	if string.sub(last.Name, 1, 7) == "Gamepad" then
		return "gamepad"
	end
	return if last == Enum.UserInputType.Touch or (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled) then "touch" else "keyboard"
end

local function controls(free: boolean)
	pcall(function()
		GuiService.TouchControlsEnabled = free
	end)
	ProximityPromptService.Enabled = free
	player:SetAttribute("HandsBusy", if free then nil else true)
	if free then
		ContextActionService:UnbindAction(ACTION)
		ContextActionService:UnbindAction(GIVE_UP)
		return
	end
	local high = Enum.ContextActionPriority.High.Value + 10
	ContextActionService:BindActionAtPriority(ACTION, function(_, state)
		if state == Enum.UserInputState.Begin then
			JailScene.Press(true)
		elseif state == Enum.UserInputState.End or state == Enum.UserInputState.Cancel then
			JailScene.Press(false)
		end
		return Enum.ContextActionResult.Sink
	end, false, high, Enum.KeyCode.Space, Enum.KeyCode.E, Enum.KeyCode.ButtonA)
	ContextActionService:BindActionAtPriority(GIVE_UP, function(_, state)
		if state == Enum.UserInputState.Begin then
			JailScene.Quit()
		end
		return Enum.ContextActionResult.Sink
	end, false, high, Enum.KeyCode.ButtonB)
end

---------------------------------------------------------------------
-- O corpo
---------------------------------------------------------------------

local function actorOf(): Actor?
	local character, root, humanoid = SceneKit.Body()
	if not (character and root and humanoid and RobStage.Can(character)) then
		return nil
	end
	local limbs = {}
	for _, d in character:GetChildren() do
		if d:IsA("BasePart") and d ~= root then
			limbs[d] = d.CanCollide
		end
	end
	return {
		character = character, root = root, humanoid = humanoid, limbs = limbs, pose = {},
		rig = { Stand = humanoid.HipHeight + root.Size.Y / 2, Scale = root.Size.Y / 2, Joints = BodyAnim.Links(character, JOINTS) },
	}
end

-- a raiz fica onde o servidor a pôs; quem se mexe é o corpo desenhado
local function wear(actor: Actor, frame: CFrame, body: any)
	local pose = actor.pose
	table.clear(pose)
	for name, cf in body.Joints do
		pose[name] = cf
	end
	pose.RightWrist, pose.LeftWrist = CFrame.identity, CFrame.identity
	local C0 = actor.rig.Joints.Root.C0
	pose.Root = C0:Inverse() * actor.root.CFrame:ToObjectSpace(frame * body.Root) * C0 * body.Joints.Root
	BodyAnim.Pose(actor.character, pose, 1)
	for limb in actor.limbs do
		if limb.CanCollide then
			limb.CanCollide = false
		end
	end
end

local function letGo(s: Stay)
	local actor = s.actor
	s.actor = nil
	if actor then
		BodyAnim.Pose(actor.character, nil)
		for limb, solid in actor.limbs do
			if limb.Parent then
				limb.CanCollide = solid
			end
		end
	end
end

---------------------------------------------------------------------
-- A cela
---------------------------------------------------------------------

local function tool(s: Stay, name: string): any
	if s.tools[name] == nil then
		s.tools[name] = MalaModel.New(name, s.folder :: Folder, JailLook) or false
	end
	return s.tools[name]
end

-- um pedaço por quadro, no escuro: montar tudo de uma vez engasga o celular
local BUILD: { (Stay) -> () } = {
	function(s)
		local folder = Instance.new("Folder")
		folder.Name, folder.Parent = "CadeiaCena", workspace
		s.folder = folder
		local cell = MalaModel.New("Cela", folder, JailLook)
		s.cell = cell
		if cell then
			for i, label in cell.Labels do
				local list = s.labels[label] or {}
				s.labels[label] = list
				table.insert(list, i)
			end
			MalaModel.Put(cell, s.frame)
		end
	end,
	function(s)
		local folder = s.folder :: Folder
		s.dog = MalaModel.New("SargentoBigode", folder, JailLook)
		local list = JailActs.Chalk(s.escapes)
		for _, line in list do -- os risquinhos: uma fuga, um risco
			local part = FX.Block(folder, line.Size, CHALK)
			part.Name, part.CFrame = "Risco", s.frame * line.At
		end
		local b = JailLook.Board
		local plate = FX.Block(folder, Vector3.new(0.02, b[5], b[4]), CHALK)
		plate.Name, plate.Transparency, plate.CFrame = "Lousa", 1, s.frame * CFrame.new(b[1] - 0.005, b[2], b[3])
		JailScreen.Sign(plate, s.escapes)
	end,
	function(s)
		s.draw = MalaModel.Drawer(s.folder :: Folder, s.frame, not SceneKit.Low())
		local own = JailActs.Tool[s.kind]
		tool(s, own[s.spoon] or own[1])
	end,
}

-- só o que mexe: a parede fica onde está
local list: { BasePart }, spots: { CFrame } = {}, {}
local function furnish(s: Stay, moves: { [string]: any })
	local cell = s.cell
	if not cell then
		return
	end
	local function put(label: string, move: any)
		for _, i in s.labels[label] or {} do
			table.insert(list, cell.Parts[i])
			table.insert(spots, if move == false then AWAY elseif move then s.frame * move * cell.Rest[i] else s.frame * cell.Rest[i])
		end
	end
	for label in s.away do
		if moves[label] == nil then
			s.away[label] = nil
			put(label, nil)
		end
	end
	for label, move in moves do
		s.away[label] = true
		put(label, move)
	end
	if #list > 0 then
		workspace:BulkMoveTo(list, spots, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(list)
		table.clear(spots)
	end
end

local function sound(name: string)
	for _, one in JailActs.Sounds[name] or {} do
		FX.Sound(one[1], nil, one[2], one[3])
	end
end

local function aspect(): number
	local view = UI.viewport()
	return if view.Y > 0 then view.X / view.Y else 16 / 9
end

local function render(s: Stay, scene: string, t: number, play: any?)
	local opts: any = {
		Rig = if s.actor then s.actor.rig else nil, Aspect = aspect(), Less = SceneKit.Still(), Low = SceneKit.Low(), Spoon = s.spoon, Seconds = s.seconds,
		Play = play, Set = s.round.Set, From = s.breath, Face = (s.frame:Inverse() * s.cam).Rotation,
	}
	local wake = if play and s.round.Wakes then s.round.Wakes[s.wake] else nil
	if wake then
		opts.EarAge, opts.OpenAge = math.max(0, t - wake.Ear), math.max(0, t - wake.Open)
	end
	local state = JailActs.At(scene, t, opts)
	s.cam, s.fov = s.frame * state.Camera, state.Fov
	if s.built < #BUILD then
		return
	end
	furnish(s, state.Cell)
	if s.dog then
		MalaModel.Put(s.dog, s.frame * state.Dog, state.DogMoves)
	end
	local used: { [string]: CFrame } = {}
	for _, one in state.Tools do
		local rig = tool(s, one.Name)
		if rig then
			if s.used[one.Name] ~= one.At then -- parada, não gasta nada
				MalaModel.Put(rig, s.frame * one.At)
			end
			used[one.Name] = one.At
		end
	end
	for name in s.used do
		if not used[name] then
			MalaModel.Put(s.tools[name], AWAY)
		end
	end
	s.used = used
	for _, p in state.Draw.Parts do
		s.draw.Part(p.Shape, p.At, p.Size, p.Color, p.Material, p.Alpha)
	end
	for _, f in state.Draw.Shafts do
		s.draw.Shaft(f[1], f[2], f[3], f[4], f[5], f[6], f[7])
	end
	for _, l in state.Draw.Lamps do
		s.draw.Lamp(l[1], l[2], l[3], l[4])
	end
	s.draw.Done()
	MalaModel.Flush()
	if s.actor and state.Body then
		wear(s.actor, s.frame, state.Body)
	end
end

---------------------------------------------------------------------
-- O fim: devolve tudo, uma vez só
---------------------------------------------------------------------

-- a luz da rua de volta
local function dark(s: Stay)
	if s.lit then
		s.lit = false
		lights(false)
	end
end

local function finish(s: Stay, glide: number?)
	if s.over then
		return
	end
	s.over = true
	s.extra.out = glide -- sem isso, a câmera volta de um corte
	if stay == s then
		stay = nil
		RunService:UnbindFromRenderStep(STEP)
	end
	for _, link in s.links do
		link:Disconnect()
	end
	-- cada parte por si: uma que falhe não pode segurar as outras
	local function back(run: (...any) -> (), ...)
		local ok, err = pcall(run, ...)
		if not ok then
			warn("[JailScene] devolver:", err)
		end
	end
	back(letGo, s)
	back(dark, s)
	back(controls, true)
	back(function()
		if s.screen then
			s.screen.Drop()
		end
		if s.own then
			local camera = workspace.CurrentCamera
			camera.CameraType, camera.FieldOfView = Enum.CameraType.Custom, 70
		end
	end)
	back(curtain, 1, 0.3)
	if s.folder then
		task.delay(J.Fold, s.folder.Destroy, s.folder)
	end
end

local function begin(s: Stay, scene: string, since: number)
	s.scene, s.since, s.beat = scene, since, 1
end

---------------------------------------------------------------------
-- O dedo
---------------------------------------------------------------------

function JailScene.Press(down: boolean)
	local s = stay
	if not s then
		return
	end
	s.holding = down
	if s.scene ~= s.kind or (not down and s.kind ~= "Key") then
		return
	end
	local at = JailScene.Now() - s.start
	if JailRules.Accept(s.round, s.taps, at, down, at) and not JailRules.Play(s.round, s.taps, at).Won then
		table.insert(s.taps, { At = at, Down = down })
		if remote then
			remote:FireServer("Tap", s.id, at, down)
		end
	end
end

function JailScene.Quit()
	local s = stay
	if s and remote and (s.scene == s.kind or s.scene == "Enter") then
		remote:FireServer("Quit", s.id)
	end
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

local function shoot(s: Stay)
	if s.film or s.over then
		return
	end
	s.film = Cutscenes.Film(function(): (CFrame?, number?)
		if s.over then
			return nil, nil
		end
		return s.cam, s.fov
	end, s.extra)
	s.own = not s.film
	if s.own then -- outra cena ainda está acabando: a câmera já fica aqui
		local camera = workspace.CurrentCamera
		camera.CameraType, camera.CFrame, camera.FieldOfView = Enum.CameraType.Scriptable, s.cam, s.fov
	end
end

local function challenge(s: Stay, now: number)
	local t = math.clamp(now - s.start, 0, s.seconds)
	if s.kind == "Key" and s.holding and #s.taps == 0 then
		JailScene.Press(true) -- já estava segurando quando o relógio andou
	end
	local play = JailRules.Play(s.round, s.taps, t)
	for i = s.marks + 1, #play.Marks do
		sound(play.Marks[i].Name)
	end
	s.marks = #play.Marks
	if s.round.Wakes then
		local next = s.round.Wakes[s.wake + 1]
		if next and t >= next.Ear then
			s.wake += 1
			sound("Ear")
		end
	end
	s.breath = t
	render(s, s.kind, t, play)
	s.screen.Show(play, t, s.round)
	if now > s.start + s.seconds + SILENCE then
		finish(s)
	end
end

local function advance(s: Stay, now: number)
	local character = player.Character
	if not character or (s.actor and s.actor.character ~= character) then
		finish(s)
		return
	end
	if s.close and now >= s.close then
		finish(s, if s.scene == "Rise" and not SceneKit.Still() then GLIDE else nil)
		return
	end
	if now >= s.black and s.scene ~= "Gone" and s.scene ~= "Rise" then
		if not s.lit then -- apagou: a cela nasce no escuro
			s.lit = true
			KnockFX.Stop(character)
			local head = character:FindFirstChild("Head")
			local stars = head and head:FindFirstChild("DizzyStars")
			if stars then
				stars:Destroy()
			end
			s.actor = actorOf()
			lights(true)
		end
		if s.built < #BUILD then
			s.built += 1
			BUILD[s.built](s)
		end
	end
	if s.scene == "Dark" and now >= s.start - J.Enter then
		begin(s, "Enter", s.start - J.Enter)
		curtain(1, 0.14)
	end
	if s.scene == "Enter" and not s.screen and now >= s.start - READY then
		s.screen = JailScreen.New(player:WaitForChild("PlayerGui"), {
			Kind = s.kind, Easy = s.round.Easy, Escapes = s.escapes, Seconds = s.seconds, Prize = worth(s.bag, (JailRules.Split(tonumber(s.bag.Amount) or 0, false))), Green = s.round.Set.Green,
		}, JailScene.Press, JailScene.Quit)
		s.screen.Keys(inputKind())
		s.screen.Show(JailRules.Play(s.round, {}, 0), 0, s.round)
	end
	if s.scene == "Enter" and now >= s.start then
		begin(s, s.kind, s.start)
	end

	if s.scene == s.kind then
		challenge(s, now)
	elseif s.scene == "Dark" then
		if s.lit then
			render(s, "Enter", 0)
		end
	elseif JailActs.Length[s.scene] then
		local t = math.clamp(now - s.since, 0, JailActs.Length[s.scene])
		local beats = JailActs.Beats[s.scene]
		while beats[s.beat] and t >= beats[s.beat][1] do
			sound(beats[s.beat][2])
			s.beat += 1
		end
		render(s, s.scene, t)
	end
	if s.lit or s.scene ~= "Dark" then
		shoot(s)
	end
end

function JailScene.Step()
	local s = stay
	if s then
		local ok, err = pcall(advance, s, JailScene.Now())
		if not ok then
			if not s.warned then
				s.warned = true
				warn("[JailScene]", err)
			end
			if not s.screen and JailScene.Now() > s.start + 1 then
				finish(s) -- nem os botões ela tem: melhor devolver a rua
			end
		end
	end
end

---------------------------------------------------------------------
-- Os recados do servidor
---------------------------------------------------------------------

function JailScene.On.In(data: any)
	if type(data) ~= "table" or not table.find(J.Kinds, data.Kind) or type(data.Start) ~= "number" or typeof(data.Cell) ~= "CFrame" then
		return
	end
	if stay then
		finish(stay)
	end
	local now, escapes = JailScene.Now(), tonumber(data.Escapes) or 0
	local s: Stay = {
		id = data.Id, kind = data.Kind, round = JailRules.New(data.Kind, data.Seed, data.Easy == true, data.Seconds), start = data.Start, seconds = data.Seconds, escapes = escapes,
		spoon = (JailRules.Spoon(escapes)), frame = data.Cell, bag = if type(data.Bag) == "table" then data.Bag else {},
		black = math.min(now + FALL + SHUT, data.Start - J.Enter), scene = "Dark", since = now, beat = 1, built = 0, over = false, film = false, own = false,
		extra = { blend = 0, bare = true, keep = KEEP }, taps = {}, holding = false, marks = 0, wake = 0, breath = 0, lit = false,
		folder = nil, cell = nil, labels = {}, away = {}, dog = nil, tools = {}, used = {}, draw = nil, actor = nil, screen = nil,
		cam = data.Cell, fov = 50, close = nil, word = nil, links = {}, warned = false,
	}
	stay = s
	controls(false)
	table.insert(s.links, UserInputService.LastInputTypeChanged:Connect(function()
		if s.screen then
			s.screen.Keys(inputKind())
		end
	end))
	table.insert(s.links, UserInputService.InputEnded:Connect(function(input) -- soltou fora do botão (ou a tela perdeu o dedo)
		if s.holding and (input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1) then
			JailScene.Press(false)
		end
	end))
	task.delay(0.1, function()
		if stay == s then
			MugShot.Brief({ by = "police", bag = s.bag }, CARD)
		end
	end)
	task.delay(FALL, function()
		if stay == s and s.scene == "Dark" then
			curtain(0, SHUT)
		end
	end)
	RunService:BindToRenderStep(STEP, Enum.RenderPriority.Camera.Value - 2, JailScene.Step)
end

function JailScene.On.Fix(data: any)
	local s = stay
	if s and type(data) == "table" and s.id == data.Id then
		for i = #s.taps, 1, -1 do
			if s.taps[i].At == data.At then
				table.remove(s.taps, i)
				break
			end
		end
	end
end

function JailScene.On.Out(data: any)
	local s = stay
	if not s or type(data) ~= "table" or s.id ~= data.Id then
		return
	end
	if s.screen then
		s.screen.Leave()
	end
	local at = tonumber(data.At) or JailScene.Now()
	if data.Won ~= true and data.Quit == true then
		curtain(0, 0.12)
		s.scene, s.close = "Gone", JailScene.Now() + 0.3
		return
	end
	local scene = if data.Won then "Out" .. s.kind else "Fail"
	begin(s, scene, at - JailActs.Length[scene])
	if data.Won then
		s.escapes = tonumber(data.Escapes) or s.escapes
		s.close = at + SILENCE -- o normal é o "Rise" chegar antes
		if data.Clean then
			local wipe = JailScreen.Title(player:WaitForChild("PlayerGui"), "JAIL_CLEAN")
			task.delay(1.3, wipe, 0.3)
			sound("Won")
		end
		return
	end
	s.close = at + 0.2
	task.delay(math.max(0, at - 0.14 - JailScene.Now()), function()
		if stay == s then
			curtain(0, 0.12)
		end
	end)
end

function JailScene.On.Rise(data: any)
	local s = stay
	if not s or type(data) ~= "table" or s.id ~= data.Id or typeof(data.To) ~= "CFrame" then
		return
	end
	local gui, now = player:WaitForChild("PlayerGui"), JailScene.Now()
	local at = tonumber(data.At) or now
	begin(s, "Rise", now)
	s.close = at + AFTER
	curtain(0, 0)
	curtain(1, 0.22) -- o corte: a rua chega embaixo do escuro
	letGo(s)
	dark(s)
	-- de frente para ela, um pouco de lado; se houver parede no caminho, a câmera chega mais perto
	local to: CFrame = data.To
	local head, eye = to.Position + Vector3.new(0, 1, 0), (to * CFrame.new(-3.4, 1.7, -9.6)).Position
	local rule = RaycastParams.new()
	rule.FilterType = Enum.RaycastFilterType.Exclude
	rule.FilterDescendantsInstances = { player.Character :: any, FX.Folder() }
	local wall = workspace:Raycast(head, eye - head, rule)
	if wall then
		eye = head + (eye - head).Unit * math.max(4, wall.Distance - 0.6)
	end
	s.cam, s.fov = CFrame.lookAt(eye, to.Position + Vector3.new(0, 1.3, 0)), 54
	task.delay(math.max(0, at - now), controls, true) -- solta: já pode andar
	local _, spoon = JailRules.Spoon(s.escapes)
	local fresh = spoon.Need > 0 and spoon.Need == s.escapes
	local wipe, sheet = JailScreen.Title(gui, "JAIL_OUT", worth(s.bag, tonumber(data.Money) or 0), s.escapes)
	task.delay(WORD, wipe, 0.35)
	sound("Won")
	if fresh then
		Juice.Confetti(sheet, 60)
		task.delay(WORD, PanelKit.Toast, "JAIL_NEW_SPOON", "good", { name = Locale.T(spoon.Name) })
	end
end

function JailScene.Start()
	local event = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Jail") :: RemoteEvent
	remote = event
	event.OnClientEvent:Connect(function(kind: any, data: any)
		local run = JailScene.On[kind]
		if run then
			local ok, err = pcall(run, data)
			if not ok then
				warn("[JailScene]", kind, err)
			end
		end
	end)
end

return JailScene
