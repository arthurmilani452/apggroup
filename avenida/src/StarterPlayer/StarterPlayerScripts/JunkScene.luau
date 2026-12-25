--[[
	JunkScene (ModuleScript em StarterPlayer > StarterPlayerScripts): entrar no Ferro-Velho e o gambá que vende lá (Config.JunkShop; as contas são do
	Shared/JunkSceneRules). Só enfeite, só na tela de quem apertou E no balcão: o painel é o mesmo (JunkShop) e quem decide a compra é o servidor.
	  • a primeira vez da sessão (menos de 3 s): a câmera desce até a porta do ônibus, ela dobra, sai luz quente e uma cópia da pessoa sobe o degrau; lá
	    dentro ela passa na catraca, as lâmpadas pegam no tranco, o gambá pula de trás do balcão de óculos no rosto, empurra os óculos para a testa e abre
	    os braços num "Y"; um brilho corre pelas armas da parede. Nas outras vezes, só lá dentro, em 0,65 s. A loja (o painel) abre por cima, com o
	    cenário atrás e ele apoiado no balcão;
	  • PULAR, tocar fora, apertar E de novo ou empurrar o controle: vai direto para o painel;
	  • menos movimento: um clarão e o cenário parado. Gráficos leves: nenhuma luz a mais;
	  • perseguido, correndo a corrida, alarme, outra cena na tela, ou sem o modelo LojaSucata no jogo: o painel abre direto;
	  • fechou o painel: um clarão curto e a câmera volta; quem comprou uma arma a levanta no ar;
	  • no mapa, o gambá (Map/JunkShop/Vendor) olha para quem está perto, respira e acena para quem chega e para quem comprou; quando a pessoa vai para a
	    porta, ele abaixa os óculos e se esconde atrás do balcão, para o susto; longe, fica parado e não custa nada;
	  • no painel, ele fica encostado no canto olhando a peça escolhida: joinha quando a compra dá certo, de ombros quando falta dinheiro;
	  • na cena e no painel ele é o GambaSucataPerto (mais redondo), o GambaSucata ou um boneco de peças, o que houver (Rules.Cast); no mapa, o da âncora.
	Tudo o que a cena muda (a câmera, a lente, a luz, o corpo escondido, a porta) está na lista `undo` e volta no fim, na morte, em outra cena ou num erro.
	O efeito do dono, se existir em ReplicatedStorage/VFX/LojaEntrar, toca na porta no lugar da nossa luz.
	  JunkScene.Start()           liga o balcão, o painel e o gambá do mapa
	  JunkScene.Now() -> string?  "Film" (a cena), "Hold" (o cenário atrás do painel) ou nil
]]

local ContentProvider = game:GetService("ContentProvider")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Rules = require(Shared:WaitForChild("JunkSceneRules"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))
local Cheer = require(script.Parent:WaitForChild("Cheer"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local JunkShop = require(script.Parent:WaitForChild("JunkShop"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Weather = require(script.Parent:WaitForChild("Weather"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local JunkScene = {}

local C = Config.JunkShop
local L = C.Light
local ROOM, GLARE = "LojaSucata", MalaModel.Color(L.Glare)
local KEEP = { AvenidaCinema = true }
local HOLD = "AvenidaSucata"
local BACK = CFrame.Angles(0, math.pi, 0) -- a frente do gambá é -Z; na loja ele olha para +Z
local GONE = CFrame.new(0, 4000, 0) -- fora do quadro
local player = Players.LocalPlayer

type Rig = MalaModel.Rig
-- a loja por dentro, montada uma vez e guardada fora do mundo
type Stage = { Folder: Folder, Frame: CFrame, Loose: Rig, Seller: Rig, Joints: Rules.Joints, Draw: MalaModel.Drawer, Lamps: { { part: BasePart, color: Color3 } }, Spins: { [string]: Vector3 }, Arms: { Vector3 }, Gate: Vector3 }
type Door = { Rig: Rig, Hinge: { [string]: Vector3 }, X: number, Z: number, Step: number, Tall: number, Wide: number }
type Run = {
	Kind: string, Phase: string, T0: number, Stage: Stage, Bus: CFrame, Door: Door?, Where: Rules.Where, Statue: SceneKit.Statue, Character: Model, Root: BasePart, Humanoid: Humanoid, From: Vector3,
	Before: CFrame, undo: { () -> () }, street: { () -> () }, Skip: boolean, Free: boolean, Push: number?, Dead: boolean, Beat: number, Puffs: number, Theirs: boolean, Lit: boolean, Screen: ScreenGui?, Shade: Frame?, Shop: any, Weapon: string?,
}

local stage: Stage? = nil
local run: Run? = nil
local seen = false -- a cena comprida já passou nesta sessão

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function hex(n: number): Color3
	return MalaModel.Color(n)
end

---------------------------------------------------------------------
-- Os modelos: os do mapa (mexidos no lugar) e a loja por dentro
---------------------------------------------------------------------

local function shopAnchor(): (Instance?, CFrame?)
	local map = Workspace:FindFirstChild("Map")
	local shop = map and map:FindFirstChild("JunkShop")
	local spot = shop and shop:FindFirstChild("Anchor")
	return shop, if spot and spot:IsA("BasePart") then spot.CFrame else nil
end

local function has(name: string): boolean
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local model = models and models:FindFirstChild(name)
	return model ~= nil and model:IsA("Model")
end

-- quem faz o gambá de perto: um dos dois modelos ou, sem nenhum, o boneco de peças
local function cast(): string
	return Rules.Cast(has) or Rules.Doll
end

-- um boneco feito de peças que já estão no mapa, no quadro da âncora delas (o mesmo formato do MalaModel: Put e Area valem)
local function adopt(model: Instance, frame: CFrame, only: { [string]: boolean }?): Rig?
	local rig: any = { Name = model.Name, Model = model, Made = true, Parts = {}, Labels = {}, Rest = {}, Sizes = {}, Colors = {}, Size = Vector3.one, Middle = Vector3.zero, Scale = 1 }
	for _, d in model:GetDescendants() do
		local label = d:IsA("BasePart") and string.match(d.Name, "^[^_]+")
		if label and (not only or only[label]) then
			table.insert(rig.Parts, d)
			table.insert(rig.Labels, label)
			table.insert(rig.Rest, frame:ToObjectSpace((d :: BasePart).CFrame))
			table.insert(rig.Sizes, (d :: BasePart).Size)
			table.insert(rig.Colors, (d :: BasePart).Color)
		end
	end
	return if #rig.Parts > 0 then rig else nil
end

-- só as peças destes rótulos: as que se mexem, para não carregar a loja inteira a cada quadro
local function pick(rig: Rig, only: { [string]: boolean }): Rig
	local out: any = table.clone(rig :: any)
	for _, key in { "Parts", "Labels", "Rest", "Sizes", "Colors" } do
		out[key] = {}
		for i, value in (rig :: any)[key] do
			if only[rig.Labels[i]] then
				table.insert(out[key], value)
			end
		end
	end
	return out
end

local function around(at: Vector3, spin: CFrame): CFrame
	return CFrame.new(at) * spin * CFrame.new(-at)
end

-- a porta sanfonada do ônibus no mapa: as duas folhas, as dobradiças e o vão, medidos nela
local function findDoor(): Door?
	local shop, frame = shopAnchor()
	local model = shop and shop:FindFirstChild("Model3D")
	local rig = if model and frame then adopt(model, frame, { PortaA = true, PortaB = true }) else nil
	if not rig then
		return nil
	end
	local sizeA, a = MalaModel.Area(rig, "PortaA")
	local sizeB, b = MalaModel.Area(rig, "PortaB")
	if not (sizeA and a and sizeB and b) then
		return nil
	end
	local leftA, rightB = a.X - sizeA.X / 2, b.X + sizeB.X / 2
	local hinge = { PortaA = Vector3.new(leftA, 0, a.Z), PortaB = Vector3.new(rightB, 0, b.Z) }
	for name, p in C.Hinges or {} do
		hinge[name] = Vector3.new(p[1], p[2], p[3])
	end
	return { Rig = rig, Hinge = hinge, X = (leftA + rightB) / 2, Z = math.max(a.Z + sizeA.Z / 2, b.Z + sizeB.Z / 2), Step = math.clamp(a.Y - sizeA.Y / 2, 0, 2), Tall = sizeA.Y, Wide = rightB - leftA }
end

local function fold(r: Run, u: number)
	local door = r.Door
	if door then
		MalaModel.Put(door.Rig, r.Bus, {
			PortaA = around(door.Hinge.PortaA, CFrame.Angles(0, math.rad(Rules.Fold(u, -1)), 0)), PortaB = around(door.Hinge.PortaB, CFrame.Angles(0, math.rad(Rules.Fold(u, 1)), 0)),
		})
	end
end

local function scrap()
	local old = stage
	stage = nil
	if old then
		old.Draw.Drop()
		old.Folder:Destroy()
	end
end

-- monta a loja por dentro, fora do mundo. Nada espera: as malhas vão carregando
local function prepare(): Stage?
	local _, frame = shopAnchor()
	if stage and not run and stage.Seller.Name ~= cast() then -- o modelo melhor chegou depois
		scrap()
	end
	if stage or not (frame and has(ROOM)) then
		return stage
	end
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaSucata"
	local room, seller = MalaModel.New(ROOM, folder), MalaModel.New(cast(), folder, Rules.Look)
	if not (room and seller) then
		folder:Destroy()
		return nil
	end
	local home = frame * CFrame.new(0, C.Up, 0)
	MalaModel.Put(room, home)
	MalaModel.Flush()
	local spins: { [string]: Vector3 }, arms: { Vector3 }, moving = {}, {}, { Catraca = true, PegaMao = true }
	local gate = Vector3.new(C.Gate[1], 0, C.Gate[2]) -- o eixo é o do desenho: a caixa de três braços não fica em volta dele
	spins.Catraca = gate
	local strapSize, strap = MalaModel.Area(room, "PegaMao")
	spins.PegaMao = if strapSize and strap then strap + Vector3.new(0, strapSize.Y / 2, 0) else Vector3.new(0, 8, 0)
	for i = 1, 6 do
		local name = "Arma" .. i
		local wide, middle = MalaModel.Area(room, name)
		if wide and middle then -- balança pendurada no alto; o brilho nasce na frente dela
			spins[name], arms[i], moving[name] = middle + Vector3.new(0, wide.Y / 2, 0), middle + Vector3.new(0, 0, wide.Z / 2 + 0.25), true
		end
	end
	local lamps = {}
	for i, part in room.Parts do
		if room.Labels[i] == "Lampadas" then
			table.insert(lamps, { part = part, color = room.Colors[i] })
		end
	end
	for i, d in Rules.Dark do -- o escuro em volta: nenhuma tela vê o céu, e o sol não entra
		local slab = FX.Block(folder, d[2], { 22, 16, 20 })
		slab.Name, slab.CFrame, slab.CastShadow = "Dark" .. i, home * CFrame.new(d[1]), true
	end
	local fresh: Stage = {
		Folder = folder, Frame = home, Loose = pick(room, moving), Seller = seller, Joints = Rules.Joints(function(label: string)
			return MalaModel.Area(seller, label)
		end, C.Joints), Draw = MalaModel.Drawer(folder, home, false), Lamps = lamps, Spins = spins, Arms = arms, Gate = gate,
	}
	stage = fresh
	task.spawn(function()
		pcall(ContentProvider.PreloadAsync, ContentProvider, { folder })
	end)
	return fresh
end

---------------------------------------------------------------------
-- A luz lá dentro
---------------------------------------------------------------------

local saved: { [Instance]: { [string]: any } } = {}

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

local function light(r: Run)
	if r.Lit then
		return
	end
	r.Lit = true
	table.insert(r.undo, function()
		for instance, old in saved do
			for key, value in old do
				(instance :: any)[key] = value
			end
		end
		table.clear(saved)
		ZoneLight.Rest(false)
		Weather.Hush(false)
	end)
	ZoneLight.Rest(true)
	Weather.Hush(true)
	local air = hex(L.Air)
	set(Lighting, { Brightness = 0.7, ColorShift_Top = Color3.new() })
	set(Lighting:FindFirstChildWhichIsA("Atmosphere"), { Density = 0, Haze = 0, Glare = 0, Offset = 0, Color = air, Decay = air })
	set(Lighting:FindFirstChildWhichIsA("ColorCorrectionEffect"), { TintColor = hex(L.Tint), Saturation = 0.12, Contrast = 0.08, Brightness = 0.01 })
	set(Lighting:FindFirstChildWhichIsA("BloomEffect"), { Intensity = 0.4 })
end

---------------------------------------------------------------------
-- O corpo de verdade some só nesta tela enquanto a cópia dele sobe no ônibus
---------------------------------------------------------------------

local function veil(r: Run): () -> ()
	local list: { any }, shades: { BasePart } = {}, {}
	for _, d in r.Character:GetDescendants() do
		if d:IsA("BasePart") or d:IsA("Decal") then
			table.insert(list, d)
			if d:IsA("BasePart") and d.CastShadow then
				table.insert(shades, d)
				d.CastShadow = false
			end
		end
	end
	table.insert(r.street, function()
		for _, d in list do
			d.LocalTransparencyModifier = 0
		end
		for _, part in shades do
			part.CastShadow = true
		end
	end)
	return function() -- a câmera do Roblox escreve isto a cada quadro: a cena também
		for _, d in list do
			d.LocalTransparencyModifier = 1
		end
	end
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

local function street(r: Run, f: Rules.Frame)
	local draw, door = r.Stage.Draw, r.Door
	fold(r, f.Door)
	r.Statue.Place(r.Bus * f.Floor, SceneKit.Rad(f.Body))
	if door and not r.Theirs and f.Door > 0.02 then
		draw.Move(r.Bus)
		-- o vão aceso: quem entra some na luz
		draw.Part("Block", CFrame.new(door.X, door.Step + door.Tall / 2, door.Z - 0.55), Vector3.new(door.Wide - 0.1, door.Tall - 0.1, 0.08), L.Glare, "Neon", 0.75 - 0.7 * f.Door)
		if not low() then
			draw.Shaft(Vector3.new(door.X, door.Step + door.Tall * 0.5, door.Z), Vector3.new(door.X - 0.4, 0.3, door.Z + 5.5), door.Wide, door.Wide * 1.9, L.Lamp, 1 - 0.4 * f.Door, 1)
			draw.Lamp(Vector3.new(door.X, door.Step + 3, door.Z + 1.4), L.Lamp, 16, 2.2 * f.Door)
		end
	end
	if r.Puffs == 0 and f.Door > 0.1 and door then -- psss
		r.Puffs = 1
		for side = -1, 1, 2 do
			FX.Puff(r.Bus * CFrame.new(door.X + side * door.Wide / 2, door.Step + 0.3, door.Z + 0.2) * CFrame.Angles(0, math.rad(180 - side * 40), 0), C.Puff)
		end
	end
	draw.Done()
	MalaModel.Flush()
end

-- um brilho de quatro pontas na frente de uma arma
local function sparkle(draw: MalaModel.Drawer, at: Vector3, g: number)
	for i = 0, 1 do
		draw.Part("Ball", CFrame.new(at) * CFrame.Angles(0, 0, math.rad(20 + 90 * i)), Vector3.new(0.16 * g, 1.7 * g, 0.05), 0xFFFBEA, "Neon", 0.15)
	end
end

-- o gambá atrás do balcão
local function stand(s: Stage, pose: Rules.Pose)
	MalaModel.Put(s.Seller, s.Frame * CFrame.new(Rules.Seller) * BACK, Rules.Frames(pose, s.Joints))
end

local function room(r: Run, f: Rules.Frame)
	local s = r.Stage
	local draw = s.Draw
	light(r)
	draw.Move(s.Frame)
	local moves: { [string]: any } = { Catraca = around(s.Spins.Catraca, CFrame.Angles(0, math.rad(f.Gate), 0)), PegaMao = around(s.Spins.PegaMao, CFrame.Angles(0, 0, math.rad(f.Strap))) }
	for i, g in f.Glint do
		if s.Arms[i] then
			moves["Arma" .. i] = around(s.Spins["Arma" .. i], CFrame.Angles(0, 0, math.rad(7 * g * (if i % 2 == 0 then 1 else -1))))
			if g > 0.03 then
				sparkle(draw, s.Arms[i], g)
			end
		end
	end
	MalaModel.Put(s.Loose, s.Frame, moves)
	r.Statue.Place(s.Frame * f.Floor, SceneKit.Rad(f.Body))
	stand(s, f.Seller)
	local warm = hex(L.Dark):Lerp(hex(L.Warm), f.Lamps)
	set(Lighting, { Ambient = warm, OutdoorAmbient = warm })
	for _, lamp in s.Lamps do
		lamp.part.Color = lamp.color:Lerp(hex(L.Dark), 1 - f.Lamps)
	end
	if not low() then
		draw.Lamp(Vector3.new(-3.6, 7, 0.6), L.Lamp, L.Range, L.Power * f.Lamps)
		draw.Lamp(Vector3.new(3.2, 7, 0.4), L.Lamp, L.Range, L.Power * 1.15 * f.Lamps)
	end
	if r.Puffs < 2 and f.Seller.Y > -2.2 then -- a poeira do balcão, quando ele pula
		r.Puffs = 2
		if r.Kind == "First" then
			FX.Puff(s.Frame * CFrame.new(Rules.Seller.X, 3.2, Rules.Seller.Z + 0.6) * CFrame.Angles(math.rad(70), 0, 0), C.Puff)
		end
	end
	draw.Done()
	MalaModel.Flush()
end

---------------------------------------------------------------------
-- O clarão da volta e a arma nova no alto
---------------------------------------------------------------------

local function flash(strong: number, seconds: number)
	local host = UI.create("ScreenGui", { Name = "AvenidaSucataClarao", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.Cutscenes.DisplayOrder, Parent = player:WaitForChild("PlayerGui") })
	local sheet = UI.create("Frame", { Name = "Glare", Size = UDim2.fromScale(1, 1), BackgroundColor3 = GLARE, BackgroundTransparency = 1 - strong, BorderSizePixel = 0, Skin = false, Parent = host })
	TweenService:Create(sheet, TweenInfo.new(seconds, Enum.EasingStyle.Quad), { BackgroundTransparency = 1 }):Play()
	task.delay(seconds + 0.05, function()
		host:Destroy()
	end)
end

local function raise(id: string)
	local character, _, humanoid = SceneKit.Body()
	if not (character and humanoid) or SceneKit.Still() or not SceneKit.Calm() or humanoid.MoveDirection.Magnitude > 0.1 then
		return
	end
	for _, bag in { character :: Instance, player:FindFirstChildOfClass("Backpack") :: any } do
		for _, tool in bag:GetChildren() do
			if tool:IsA("Tool") and tool:GetAttribute("WeaponId") == id then
				if tool.Parent ~= character then
					humanoid:EquipTool(tool)
				end
				Cheer.Play(1)
				return
			end
		end
	end
end

---------------------------------------------------------------------
-- Sair: tudo volta, sempre
---------------------------------------------------------------------

local function restore(list: { () -> () })
	while #list > 0 do
		local ok, err = pcall(table.remove(list) :: () -> ())
		if not ok then
			warn("[JunkScene] não voltou:", err)
		end
	end
end

local function leave(r: Run, shine: boolean?)
	if run ~= r then
		return
	end
	run = nil
	restore(r.street)
	restore(r.undo)
	if shine then
		pcall(flash, if UI.lessMotion() then 0.5 else 0.9, 0.24)
	end
	if r.Weapon and not r.Dead then
		local id = r.Weapon
		task.delay(0.12, function()
			pcall(raise, id)
		end)
	end
end

-- o painel está aberto: a câmera do Roblox continua a conta dela e a tela mostra a loja parada
local function hold(r: Run, shot: CFrame, lens: number, busy: boolean)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local own, before = r.Before, camera.FieldOfView
	local opened, length = os.clock(), Rules.Length(r.Kind, r.Door ~= nil)
	table.insert(r.undo, function()
		RunService:UnbindFromRenderStep(HOLD .. "1")
		RunService:UnbindFromRenderStep(HOLD .. "2")
		local eye = Workspace.CurrentCamera
		if eye and not Cutscenes.Busy() then
			eye.CFrame, eye.FieldOfView = own, before
			return
		end
		-- outra cena tomou a câmera, e guardou a nossa lente como se fosse a do jogo: quando ela acabar, a de sempre volta
		task.spawn(function()
			local since = os.clock()
			while os.clock() - since < 1.5 do
				RunService.RenderStepped:Wait()
				local now = Workspace.CurrentCamera
				if Cutscenes.Busy() then
					since = os.clock()
				elseif now and not run and math.abs(now.FieldOfView - lens) < 0.01 then
					now.FieldOfView = before
				end
			end
		end)
	end)
	RunService:BindToRenderStep(HOLD .. "1", Enum.RenderPriority.Camera.Value - 1, function()
		local eye = Workspace.CurrentCamera
		if eye and not Cutscenes.Busy() then
			eye.CFrame = own
		end
	end)
	RunService:BindToRenderStep(HOLD .. "2", Enum.RenderPriority.Camera.Value + 2, function()
		local eye = Workspace.CurrentCamera
		if not eye or Cutscenes.Busy() or r.Humanoid.Health <= 0 or not r.Root.Parent then
			leave(r)
			return
		end
		if player:GetAttribute("Chased") == true or r.Character:GetAttribute("Knocked") == true or Alarm.IsActive() then
			leave(r, true) -- a pessoa precisa ver a rua; o painel continua como sempre
			return
		end
		own = eye.CFrame
		eye.CFrame, eye.FieldOfView = shot, lens
		if busy then -- o cenário já está parado; só o gambá ainda baixa os braços e se apoia no balcão
			local late = os.clock() - opened
			busy = late < Rules.Times.Settle
			stand(r.Stage, Rules.Frame(r.Kind, length + late, r.Where).Seller)
			MalaModel.Flush()
		end
	end)
	camera.CFrame, camera.FieldOfView = shot, lens
	local prompts = player:WaitForChild("PlayerGui"):FindFirstChild("AvenidaPrompts")
	if prompts and prompts:IsA("ScreenGui") and prompts.Enabled then
		prompts.Enabled = false -- com a câmera longe do balcão, o botão de apertar E iria parar na beira da tela
		table.insert(r.undo, function()
			prompts.Enabled = true
		end)
	end
end

---------------------------------------------------------------------
-- A cena
---------------------------------------------------------------------

-- continua dando para ver a cena? E a pessoa quer ver?
local function watch(r: Run, now: number)
	if r.Humanoid.Health <= 0 or not r.Root.Parent then
		r.Dead = true
	end
	local push = r.Humanoid.MoveDirection.Magnitude > 0.3
	if not push then
		r.Free, r.Push = true, nil -- soltou o controle: empurrar de novo é querer sair
	elseif r.Free then
		r.Push = r.Push or now
	end
	if r.Dead or (r.Push and now - r.Push > 0.2) or ((r.Root.Position - r.From) * Vector3.new(1, 0, 1)).Magnitude > C.Walk then
		r.Skip = true
	end
end

local function troubled(r: Run): boolean
	return r.Dead or player:GetAttribute("Chased") == true or r.Character:GetAttribute("Knocked") == true or Alarm.IsActive()
end

-- a tela da cena ainda fica um instante (as tarjas saindo): o PULAR e o toque já não podem ficar por cima do painel, e o clarão apaga devagar
local function clearScreen(r: Run)
	for _, d in if r.Screen then r.Screen:GetChildren() else {} do
		if d:IsA("GuiButton") then
			d.Visible = false
		end
	end
	local shade = r.Shade
	if shade then
		if r.Skip and r.Kind ~= "Still" then
			shade.BackgroundTransparency = math.min(shade.BackgroundTransparency, 0.35) -- pulou: o corte passa atrás de um clarão
		end
		TweenService:Create(shade, TweenInfo.new(0.22, Enum.EasingStyle.Quad), { BackgroundTransparency = 1 }):Play()
	end
end

-- a câmera voltou para a pessoa: segura o cenário e abre a loja por cima
local function arrive(r: Run, go: () -> ())
	clearScreen(r)
	if run ~= r then
		return
	end
	if troubled(r) then
		leave(r)
	else
		local ok, err = pcall(function()
			local busy = r.Kind == "First" and not r.Skip -- acabou a cena inteira: ele ainda está de braços abertos
			local f = Rules.Frame(r.Kind, if busy then Rules.Length(r.Kind, r.Door ~= nil) else math.huge, r.Where)
			restore(r.street) -- pulou ainda na rua
			room(r, f)
			hold(r, r.Stage.Frame * f.Camera, f.Fov, busy)
			r.Phase = "Hold"
		end)
		if not ok then
			warn("[JunkScene] o cenário caiu:", err)
			leave(r)
		end
	end
	if r.Dead then
		return
	end
	go()
	if run == r and not r.Shop then
		leave(r) -- o painel não abriu (os dados ainda não chegaram): não fica preso no cenário
	end
end

local function film(kind: string, go: () -> ()): boolean
	local character, root, humanoid = SceneKit.Body()
	local camera, s = Workspace.CurrentCamera, prepare()
	local _, bus = shopAnchor()
	if not (character and root and humanoid and camera and s and bus) then
		return false
	end
	local statue = SceneKit.Statue(character, s.Folder)
	if not statue then
		return false
	end
	local door = if kind == "First" then findDoor() else nil
	local here = bus:PointToObjectSpace(root.Position)
	local view = UI.viewport()
	local r: Run = {
		Kind = kind, Phase = "Film", T0 = os.clock(), Stage = s, Bus = bus, Door = door, Statue = statue, Character = character, Root = root, Humanoid = humanoid, From = root.Position, Before = camera.CFrame,
		Where = {
			Aspect = if view.Y > 0 then view.X / view.Y else 16 / 9, From = Vector3.new(here.X, 0, here.Z), Door = if door then { X = door.X, Z = door.Z, Step = door.Step } else nil, Gate = { X = s.Gate.X, Z = s.Gate.Z },
		},
		undo = {}, street = {}, Skip = false, Free = false, Push = nil, Dead = false, Beat = 0, Puffs = 0, Theirs = false, Lit = false, Screen = nil, Shade = nil, Shop = nil, Weapon = nil,
	}
	run = r
	seen = seen or kind == "First"
	table.insert(r.undo, function()
		s.Folder.Parent = nil
		statue.Model:Destroy()
	end)
	local hide = if door then veil(r) else nil
	if door then
		table.insert(r.street, function()
			fold(r, 0)
			MalaModel.Flush()
		end)
	end
	s.Folder.Parent = Workspace
	local gate = bus * (if door then CFrame.new(door.X, door.Step + 3, door.Z) else CFrame.new(0, 3, 2))
	local vfx = ReplicatedStorage:FindFirstChild("VFX")
	r.Theirs = vfx ~= nil and vfx:FindFirstChild("LojaEntrar") ~= nil
	FX.Play("LojaEntrar", gate.Position, { kind = kind })
	local length, beats = Rules.Length(kind, door ~= nil), Rules.Beats[kind]
	local early = if kind == "First" and not door then Rules.Times.Out else 0 -- sem a rua, os sons começam lá dentro
	local function done()
		local ok, err = pcall(arrive, r, go)
		if not ok then
			warn("[JunkScene] a loja não abriu:", err)
			leave(r)
		end
	end
	local on = Cutscenes.Film(function(): (CFrame?, number?)
		local t = os.clock() - r.T0
		watch(r, t)
		if r.Skip or t >= length or troubled(r) then
			return nil, nil
		end
		while r.Beat < #beats and t + early >= beats[r.Beat + 1][1] do
			r.Beat += 1
			local b = beats[r.Beat]
			if b[1] >= early then
				FX.Sound(b[2], nil, b[3], b[4])
			end
		end
		local f = Rules.Frame(kind, t, r.Where)
		if r.Shade then
			r.Shade.BackgroundTransparency = 1 - f.Flash
		end
		if f.Phase == "Out" then
			if hide then
				hide()
			end
			street(r, f)
			return r.Bus * f.Camera, f.Fov
		end
		if hide then -- já entrou: o corpo e a porta voltam, atrás do clarão
			hide = nil
			restore(r.street)
		end
		room(r, f)
		return s.Frame * f.Camera, f.Fov
	end, {
		blend = if door then 0.28 else 0, keep = KEEP,
		setup = function(screen: ScreenGui)
			r.Screen = screen
			r.Shade = UI.create("Frame", { Name = "Glare", Size = UDim2.fromScale(1, 1), BackgroundColor3 = GLARE, BackgroundTransparency = 1, BorderSizePixel = 0, Skin = false, ZIndex = 0, Parent = screen })
			-- tocar em qualquer lugar também pula
			local tap = UI.create("TextButton", { Name = "Tap", Text = "", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, AutoButtonColor = false, Selectable = false, Skin = false, ZIndex = 2, Parent = screen })
			tap:SetAttribute("PressSound", "")
			tap.Activated:Connect(function()
				r.Skip = true
			end)
		end,
		skip = function()
			r.Skip = true
		end,
		done = done,
	})
	if not on then
		leave(r)
	end
	return on
end

local function free(): boolean
	local character = SceneKit.Body()
	return character ~= nil and SceneKit.Calm() and not character:GetAttribute("Skate") and not character:GetAttribute("Hidden")
end

local function enter(go: () -> ())
	local r = run
	if r then
		r.Skip = true -- apertou E de novo no meio da cena: pula (com o painel já aberto, nada muda)
		return
	end
	local kind = Rules.Kind({ Calm = free(), Ready = has(ROOM), Still = UI.lessMotion(), Seen = seen })
	local ok, on = true, false
	if kind then
		ok, on = pcall(film, kind, go)
		if not ok then
			warn("[JunkScene] a cena falhou:", on)
			local mine = run
			if mine then
				leave(mine)
			end
		end
	end
	if not (ok and on) then
		go()
	end
end

---------------------------------------------------------------------
-- O gambá no canto do painel
---------------------------------------------------------------------

type Figure = { Shop: any, View: ViewportFrame, Rig: Rig, Fist: Rig?, Glove: BasePart?, Joints: Rules.Joints, Mood: string, Since: number, Yaw: number, Pitch: number, Drawn: number, Link: RBXScriptConnection?, Fit: RBXScriptConnection? }
local figure: Figure? = nil

local function dropFigure()
	local f = figure
	figure = nil
	if f then
		for _, link in { f.Link, f.Fit } do
			if link then
				link:Disconnect()
			end
		end
	end
end

-- para onde ele olha: a peça escolhida, na parede do painel
local function aim(f: Figure): (number, number)
	local entry = f.Shop.Entries and f.Shop.Entries[f.Shop.Id]
	local button = entry and entry.Button
	if not button then
		return 30, 4
	end
	local from = f.View.AbsolutePosition + f.View.AbsoluteSize * Vector2.new(0.42, 0.28)
	local to = button.AbsolutePosition + button.AbsoluteSize / 2 - from
	local deep = math.max(40, f.View.AbsoluteSize.Y)
	return math.clamp(math.deg(math.atan2(to.X, deep)), 6, 56), math.clamp(math.deg(math.atan2(-to.Y, deep * 1.3)), -20, 26)
end

local function drawFigure(f: Figure, dt: number)
	local still, clock = UI.lessMotion(), os.clock()
	local since = clock - f.Since
	if since > (Rules.Moods[f.Mood] or 0) then
		f.Mood, since = "Idle", 0
		f.Since = clock
	end
	local yaw, pitch = aim(f)
	f.Yaw = if still then yaw else Rules.Chase(f.Yaw, yaw, dt, 9)
	f.Pitch = if still then pitch else Rules.Chase(f.Pitch, pitch, dt, 9)
	local pose = Rules.Figure(clock, f.Mood, since, f.Yaw, f.Pitch, still)
	local moves = Rules.Frames(pose, f.Joints)
	for i, part in f.Rig.Parts do
		part.CFrame = (moves[f.Rig.Labels[i]] or moves.Corpo) * f.Rig.Rest[i]
	end
	-- a joinha: o punho fechado no lugar da luva aberta
	local fist, glove, up = f.Fist, f.Glove, (pose.Fist or 0) > 0.5
	if fist and glove and up ~= (glove.Transparency > 0.5) then
		glove.Transparency = if up then 1 else 0
	end
	for i, part in if fist then fist.Parts else {} do
		part.CFrame = if up then moves.Punho * (fist :: Rig).Rest[i] else GONE
	end
end

local function mood(name: string)
	local f = figure
	if f then
		f.Mood, f.Since = name, os.clock()
	end
end

local function newFigure(s: any)
	dropFigure()
	local panel = s.Shell.Panel
	-- encostado na borda, do lado de fora: a tela dele recebe o toque para ninguém fechar a loja sem querer
	local view: ViewportFrame = UI.create("ViewportFrame", {
		Name = "Seller", AnchorPoint = Vector2.new(1, 1), BackgroundTransparency = 1, Active = true, ZIndex = 8, Ambient = Color3.fromRGB(176, 168, 176), LightColor = Color3.fromRGB(255, 246, 228), LightDirection = Vector3.new(0.5, -0.9, 1), Parent = panel,
	})
	local rig = MalaModel.New(cast(), view, Rules.Look)
	if not rig then
		view:Destroy()
		return
	end
	local function box(label: string)
		return MalaModel.Area(rig, label)
	end
	local joints = Rules.Joints(box, C.Joints)
	local eye, lens = Rules.Lens(box, joints, rig.Size)
	view.CurrentCamera = UI.create("Camera", { FieldOfView = lens, CFrame = eye, Parent = view })
	-- a luva do lado +X (a peça mais baixa do braço) e o punho da joinha, da mesma cor
	local glove: BasePart?, lowest = nil, math.huge
	for i, part in rig.Parts do
		if joints.Side[rig.Labels[i]] == 1 and rig.Rest[i].Position.Y < lowest then
			glove, lowest = part, rig.Rest[i].Position.Y
		end
	end
	local fist = MalaModel.New(Rules.Fist, view, Rules.Look)
	for _, part in if fist and glove then fist.Parts else {} do
		part.Color = (glove :: BasePart).Color
	end
	local f: Figure = { Shop = s, View = view, Rig = rig, Fist = fist, Glove = glove, Joints = joints, Mood = "Idle", Since = os.clock(), Yaw = 30, Pitch = 4, Drawn = 0, Link = nil, Fit = nil }
	figure = f
	local function fit()
		local size, scale = UI.viewport(), UI.currentScale()
		local spot = Rules.Corner(size.X / scale, size.Y / scale, panel.Size.X.Offset, panel.Size.Y.Offset, scale)
		view.Visible = spot ~= nil
		if spot then
			view.Position, view.Size = UDim2.new(0, spot.X, 1, -spot.Y), UDim2.fromOffset(spot.W, spot.H)
		end
	end
	fit()
	f.Fit = s.Shell.Fitted.Event:Connect(fit)
	drawFigure(f, 1)
	f.Link = RunService.RenderStepped:Connect(function(dt: number)
		if figure ~= f or not view.Parent then
			dropFigure()
			return
		end
		f.Drawn += dt
		if view.Visible and f.Drawn >= (if low() then 1 / C.Corner.LowFps else 1 / 40) then
			drawFigure(f, f.Drawn)
			f.Drawn = 0
		end
	end)
end

type Vendor = { Anchor: Instance, Rig: Rig, Frame: CFrame, Joints: Rules.Joints, Head: Vector3, Yaw: number, Pitch: number, Hello: number?, Inside: boolean, Odd: boolean, Link: RBXScriptConnection? }
local vendor: Vendor? = nil
local sold = false -- comprou alguma coisa nesta visita: na saída ele dá tchau

-- o que acontece na loja (JunkShop.Watch). Em "Open", true = a cena já fez a vez da porta de aço
local function shop(what: string, s: any, id: string?): boolean?
	local r = run
	if what == "Open" then
		local played = r ~= nil and r.Phase == "Hold"
		if r and played then
			r.Shop = s
		end
		local ok, err = pcall(newFigure, s)
		if not ok then
			warn("[JunkScene] o gambá do painel falhou:", err)
			dropFigure()
		end
		return played
	elseif what == "Closed" then
		dropFigure()
		if sold and vendor then
			vendor.Hello = os.clock() + 0.15
		end
		sold = false
		if r and r.Shop == s then
			leave(r, true)
		end
	elseif what == "Bought" then
		sold = true
		mood("Bought")
		if r and r.Shop == s and id and Config.Weapons[id] then
			r.Weapon = id
		end
	elseif what == "Short" or what == "Pick" then
		mood(what)
	end
	return nil
end

---------------------------------------------------------------------
-- O gambá do mapa
---------------------------------------------------------------------

local function calmVendor()
	local v = vendor
	vendor = nil
	if v then
		if v.Link then
			v.Link:Disconnect()
		end
		if v.Rig.Model.Parent then
			MalaModel.Put(v.Rig, v.Frame)
			MalaModel.Flush()
		end
	end
end

local function wakeVendor(shop_: Instance)
	local anchor = shop_:FindFirstChild("Vendor")
	local spot, model = anchor and anchor:FindFirstChild("Anchor"), anchor and anchor:FindFirstChild("Model3D")
	if not (anchor and spot and spot:IsA("BasePart") and model) then
		return
	end
	local rig = adopt(model, spot.CFrame)
	if not rig then
		return
	end
	local _, face = MalaModel.Area(rig, "Cabeca")
	if not face then
		return
	end
	local v: Vendor = {
		Anchor = anchor, Rig = rig, Frame = spot.CFrame, Joints = Rules.Joints(function(label: string)
			return MalaModel.Area(rig, label)
		end, C.Joints), Head = face, Yaw = 0, Pitch = 0, Hello = nil, Inside = true, Odd = false, Link = nil,
	}
	vendor = v
	v.Link = RunService.RenderStepped:Connect(function(dt: number)
		local _, root = SceneKit.Body()
		if vendor ~= v or v.Rig.Model.Parent ~= v.Anchor then
			calmVendor()
			return
		end
		v.Odd = not v.Odd
		if not root or (v.Odd and low()) then
			return
		end
		local yaw, pitch = Rules.Gaze(v.Frame:PointToObjectSpace(root.Position + Vector3.new(0, 1.5, 0)), v.Head)
		v.Yaw, v.Pitch = Rules.Chase(v.Yaw, yaw, dt, C.Vendor.Rate), Rules.Chase(v.Pitch, pitch, dt, C.Vendor.Rate)
		local clock, r = os.clock(), run
		local coming = if r and r.Kind == "First" and r.Phase == "Film" then clock - r.T0 else nil -- a pessoa vai entrar: ele se esconde
		MalaModel.Put(v.Rig, v.Frame, Rules.Frames(Rules.Vendor(clock, v.Yaw, v.Pitch, if v.Hello then clock - v.Hello else nil, coming), v.Joints))
		MalaModel.Flush()
	end)
end

-- quem está perto, quatro vezes por segundo
local function near()
	local _, root = SceneKit.Body()
	local shop_, frame = shopAnchor()
	if not (shop_ and frame) then
		return
	end
	local far = if root then ((root.Position - frame.Position) * Vector3.new(1, 0, 1)).Magnitude else math.huge
	if far <= C.Near then
		prepare()
	elseif far > C.Far and not run then
		scrap()
	end
	if far > C.Vendor.Range or UI.lessMotion() then
		calmVendor()
	elseif not vendor then
		wakeVendor(shop_)
	end
	local v = vendor
	if v then
		local close = far <= C.Vendor.Hello
		if close and not v.Inside and (not v.Hello or os.clock() - v.Hello > 8) then
			v.Hello = os.clock() -- chegou alguém: acena
		end
		if close or far > C.Vendor.Hello + 4 then
			v.Inside = close
		end
	end
end

---------------------------------------------------------------------

function JunkScene.Now(): string?
	return if run then run.Phase else nil
end

function JunkScene.Start()
	JunkShop.Entrance, JunkShop.Watch = enter, shop
	player.CharacterRemoving:Connect(function()
		local r = run
		if r then
			r.Dead = true
			if r.Phase == "Hold" then
				leave(r)
			end
		end
	end)
	task.spawn(function()
		local told = false
		while true do
			local ok, err = pcall(near)
			if not ok and not told then
				told = true
				warn("[JunkScene] o gambá do mapa falhou:", err)
			end
			task.wait(0.25)
		end
	end)
end

return JunkScene
