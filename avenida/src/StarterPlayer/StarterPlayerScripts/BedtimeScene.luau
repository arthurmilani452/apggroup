--[[
	BedtimeScene (ModuleScript em StarterPlayer > StarterPlayerScripts): a cena do BOA NOITE, LADRÃO, só na tela de quem pediu (as contas no Shared/BedtimeActs; os números
	no Shared/BedtimeBook). No salão da casa dela, com o cofre atrás, a noite cai: o ladrão dela (o avatar de verdade, numa cópia), de touca listrada e tapa-olho, se
	espreguiça num monte de dinheiro do tamanho do dia, cai para trás e ronca, com uma nota subindo a cada respirada. O travesseiro é o saco.
	  BedtimeScene.Play(base, tamanho, { Card, Done }) -> bool
	    Card(sem cena?)   a cena acabou, ou a pessoa pulou: é a hora do cartão (ele fica por cima, com o ladrão dormindo atrás)
	    Done()            acabou tudo e a câmera é dela de novo (chamada uma vez, mesmo com erro)
	  BedtimeScene.Close()   fechou o cartão
	A câmera, as faixas e o PULAR são do Cutscenes.Film. Com "menos movimento" não tem cena: o quarto parado e o cartão. O corpo de verdade fica onde estava, sem andar, e
	não ganha proteção nenhuma: começou perseguição, briga, invasão ou dano, a cena e o cartão somem na hora.
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Acts = require(Shared:WaitForChild("BedtimeActs"))
local Book = require(Shared:WaitForChild("BedtimeBook"))
local Config = require(Shared:WaitForChild("Config"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))
local BedtimeCard = require(script.Parent:WaitForChild("BedtimeCard"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local BedtimeScene = {}

type Hooks = { Card: (alone: boolean?) -> (), Done: () -> () }
type Stage = {
	Folder: Folder, Bed: CFrame, Scale: number, Statue: any, Stand: number, Tall: number, Head: number, Wear: { [string]: Model }, Cover: Model, Bill: { BasePart },
	Moon: PointLight, Warm: PointLight, Last: number, Fell: boolean,
}

local KEEP = { [BedtimeCard.Name] = true }
local HAIR = 1.5 -- a largura de um cabelo comum: o maior que isto alarga a touca
local BILL = { Size = { 0.92, 0.05, 0.46 }, Color = { 70, 201, 107 }, Face = { 216, 247, 200 } }
local player = Players.LocalPlayer

local running = false
local closing = false

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

-- sem o modelo do Blender (ainda sem ID): peças simples. { forma, tamanho, lugar, cor, giro em Z }
local BLUE, CREAM, DARK, GREEN, LEAF, GOLD = { 46, 73, 200 }, { 255, 247, 228 }, { 35, 42, 94 }, { 60, 158, 92 }, { 99, 210, 124 }, { 255, 201, 63 }
local PLAIN: { [string]: { any } } = {
	CamaGrana = {
		{ "Cylinder", { 0.5, 8, 8 }, { 0, 0.25, 0 }, GREEN, 90 }, { "Cylinder", { 0.4, 6.8, 6.8 }, { 0, 0.6, 0 }, LEAF, 90 }, { "Cylinder", { 0.3, 5.8, 5.8 }, { 0, 0.87, 0 }, GREEN, 90 },
		{ "Block", { 1.3, 0.34, 0.7 }, { 1.2, 0.4, 3.7 }, LEAF, 0 }, { "Block", { 0.4, 0.38, 0.74 }, { 1.2, 0.4, 3.7 }, CREAM, 0 }, { "Block", { 1.3, 0.34, 0.7 }, { -1.6, 0.4, 3.6 }, LEAF, 0 },
		{ "Block", { 0.4, 0.38, 0.74 }, { -1.6, 0.4, 3.6 }, CREAM, 0 }, { "Block", { 1.2, 0.4, 0.6 }, { 2.9, 0.3, 3.2 }, GOLD, 0 },
	},
	CobertaLadrao = {
		{ "Block", { 0.85, 0.9, 3.2 }, { 0.42, 0.45, 0 }, BLUE, 0 }, { "Block", { 0.85, 0.96, 3.24 }, { 1.27, 0.46, 0 }, CREAM, 0 }, { "Block", { 0.85, 0.9, 3.2 }, { 2.12, 0.45, 0 }, BLUE, 0 },
		{ "Block", { 0.8, 0.96, 3.24 }, { 2.94, 0.46, 0 }, CREAM, 0 },
	},
	ToucaDormir = {
		{ "Cylinder", { 0.3, 1.5, 1.5 }, { 0, -0.12, 0 }, CREAM, 90 }, { "Ball", { 1.3, 1.3, 1.3 }, { 0, 0.05, 0 }, BLUE, 0 }, { "Ball", { 0.8, 0.8, 0.8 }, { 0.55, 0.5, 0 }, CREAM, 0 },
		{ "Ball", { 0.55, 0.55, 0.55 }, { 0.98, 0.5, 0 }, BLUE, 0 }, { "Ball", { 0.42, 0.42, 0.42 }, { 1.3, 0.28, 0 }, CREAM, 0 },
	},
	TapaOlho = {
		{ "Block", { 1.24, 0.38, 0.1 }, { 0, 0, 0.02 }, DARK, 0 }, { "Block", { 0.3, 0.06, 0.06 }, { 0.28, -0.03, -0.05 }, GOLD, 0 }, { "Block", { 0.3, 0.06, 0.06 }, { -0.28, -0.03, -0.05 }, GOLD, 0 },
	},
}

local function made(name: string, parent: Instance): Model?
	local model = FX.Made(name)
	if not model and PLAIN[name] then
		local plain = Instance.new("Model")
		for _, p in PLAIN[name] do
			local block = FX.Block(plain, Vector3.new(p[2][1], p[2][2], p[2][3]), p[4], (Enum.PartType :: any)[p[1]])
			block.CFrame = CFrame.new(p[3][1], p[3][2], p[3][3]) * CFrame.Angles(0, 0, math.rad(p[5]))
		end
		plain.WorldPivot = CFrame.identity
		model = plain
	end
	if model then
		model.Name = name
		model.Parent = parent
	end
	return model
end

local function lamp(parent: Instance, bed: CFrame, spec: any): PointLight
	local part = FX.Block(parent, Vector3.one * 0.2, { 255, 255, 255 })
	part.Transparency, part.CFrame = 1, bed * CFrame.new(spec[1], spec[2], spec[3])
	local light = Instance.new("PointLight")
	light.Range, light.Brightness, light.Color, light.Shadows, light.Parent = spec[4], 0, SceneKit.Color(spec[6]), false, part
	return light
end

local function build(index: number, size: number): Stage?
	local frame, character = HomeInside.Frame(index), player.Character
	if not (frame and character) then
		return nil
	end
	local folder = Instance.new("Folder")
	folder.Name = "BedtimeRig"
	folder.Parent = FX.Folder()
	local ok, stage = pcall(function(): Stage?
		local bed, scale = frame * CFrame.new(Book.Bed.X, 0, Book.Bed.Z), Book.Scales[size]
		local statue: any = SceneKit.Statue(character, folder)
		if not statue then
			return nil
		end
		-- a touca entra no lugar do chapéu; em cima de um cabelo grande, ela alarga
		local hair = 0
		for _, one in statue.Model:GetChildren() do
			if one:IsA("Accessory") then
				local handle = one:FindFirstChild("Handle")
				if one.AccessoryType == Enum.AccessoryType.Hat then
					one:Destroy()
				elseif one.AccessoryType == Enum.AccessoryType.Hair and handle and handle:IsA("BasePart") then
					hair = math.max(hair, handle.Size.X)
				end
			end
		end
		local head = (statue.Size.Head or Vector3.one * 1.2).X / 1.2
		local mattress = made("CamaGrana", folder) :: Model
		mattress:ScaleTo(scale)
		mattress:PivotTo(bed)
		for _, p in if SceneKit.Low() then {} else Book.Piles do
			local pile = if size >= p[5] then made("PilhaGrana" .. p[3], folder) else nil
			if pile then
				pile:PivotTo(bed * CFrame.new(p[1], 0, p[2]) * CFrame.Angles(0, math.rad(p[4]), 0))
			end
		end
		local sack = made("Malote", folder)
		if sack then
			sack:ScaleTo(Acts.Pillow)
			sack:PivotTo(bed * Acts.Sack(scale))
		end
		local wear = {}
		for _, name in { "ToucaDormir", "TapaOlho" } do
			local one = made(name, folder) :: Model
			one:ScaleTo(head * (if name == "ToucaDormir" then math.clamp(hair / HAIR / head, 1, 1.35) else 1))
			wear[name] = one
		end
		local bill = {}
		for i, color in { BILL.Color, BILL.Face } do
			local s = BILL.Size
			local part = FX.Block(folder, if i == 1 then Vector3.new(s[1], s[2], s[3]) else Vector3.new(s[1] * 0.42, s[2] * 1.4, s[3] * 0.5), color)
			part.Transparency = 1
			table.insert(bill, part)
		end
		local root = statue.Root.Size.Y / 2
		return {
			Folder = folder, Bed = bed, Scale = scale, Statue = statue, Stand = (statue.At.HumanoidRootPart :: CFrame).Y, Tall = root, Head = head, Wear = wear, Cover = made("CobertaLadrao", folder) :: Model,
			Bill = bill, Moon = lamp(folder, bed, Book.Moon), Warm = lamp(folder, bed, Book.Warm), Last = 0, Fell = false,
		}
	end)
	if ok and stage then
		return stage
	elseif not ok then
		warn("[BedtimeScene]", stage)
	end
	folder:Destroy()
	return nil
end

-- o instante t da cena
local function pose(s: Stage, t: number, still: boolean)
	local root, joints = Acts.Body(t, s.Scale, s.Tall)
	s.Statue.Place(s.Bed * root * CFrame.new(0, -s.Stand, 0), SceneKit.Rad(joints :: any))
	local head: CFrame = s.Statue.At.Head
	for name, model in s.Wear do
		local at = Acts.Wear(name, t)
		model:PivotTo(head * (at.Rotation + at.Position * s.Head))
	end
	s.Cover:PivotTo(s.Bed * Acts.Cover(t, s.Scale))
	local dark = Acts.Dim(t)
	HomeInside.Dim(Book.Dim * dark)
	s.Moon.Brightness, s.Warm.Brightness = Book.Moon[5] * dark, Book.Warm[5] * dark
	-- a nota em cima da boca
	local lift, tilt = Acts.Bill(t)
	local mouth = head * (Acts.Mouth.Rotation + Acts.Mouth.Position * s.Head)
	for _, part in s.Bill do
		part.Transparency = if t > Acts.Down + 0.6 then 0 else 1
		part.CFrame = CFrame.new(mouth.Position + Vector3.new(0, if still then 0 else lift, 0)) * s.Bed.Rotation * CFrame.Angles(0, math.rad(24), math.rad(if still then 0 else tilt))
	end
	if still then
		return
	end
	if not s.Fell and t >= Acts.Down then -- bateu na cama: as notas voam
		s.Fell = true
		FX.Sound(Book.Flop[1] :: string, head.Position, Book.Flop[2] :: number, Book.Flop[3] :: number)
		SceneKit.Notes((s.Bed * CFrame.new(0, 1.6, 0)).Position, s.Bed.Y + 0.1, 12, Config.BaseUp.Note)
	end
	if Acts.Snores(s.Last, t) then
		SceneKit.Bubble(head.Position + Vector3.new(0, 1.1, 0), "cao_zzz", 0.9, 1)
		if t < Acts.Total + Book.Quiet then
			FX.Sound(Book.Snore[1] :: string, head.Position, Book.Snore[2] :: number, Book.Snore[3] :: number)
		end
	end
	s.Last = t
end

---------------------------------------------------------------------
-- A pessoa de verdade
---------------------------------------------------------------------

-- parada enquanto dorme: sem andar nem apertar botão do mundo (as mesmas teclas do RideScene)
local function controls(free: boolean)
	pcall(function()
		GuiService.TouchControlsEnabled = free
	end)
	pcall(function()
		ProximityPromptService.Enabled = free
	end)
	pcall(function()
		local scripts = player:FindFirstChild("PlayerScripts")
		local module = scripts and scripts:FindFirstChild("PlayerModule")
		local keys = module and (require(module) :: any):GetControls()
		if keys then
			(if free then keys.Enable else keys.Disable)(keys)
		end
	end)
end

-- as pálpebras: fecham na rua e abrem no quarto. lids("shut" | "open" | "drop")
local function eyelids(): (string) -> ()
	local gui = UI.create("ScreenGui", { Name = "BedtimeLids", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.Cutscenes.DisplayOrder + 3, Parent = player:WaitForChild("PlayerGui") })
	local lids = {}
	for _, y in { 0, 1 } do
		table.insert(lids, UI.create("Frame", {
			Name = "Lid", AnchorPoint = Vector2.new(0, y), Position = UDim2.fromScale(0, y), Size = UDim2.fromScale(1, 0), BackgroundColor3 = Color3.fromHex("#0A0E2E"), BorderSizePixel = 0, Parent = gui,
		}))
	end
	return function(what: string)
		if what == "drop" then
			gui:Destroy()
			return
		end
		for _, lid in lids do
			TweenService:Create(lid, TweenInfo.new(Book.Cut, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut), { Size = UDim2.fromScale(1, if what == "shut" then 0.51 else 0) }):Play()
		end
	end
end

-- algo que não espera: quem vê a cena não fica parado apanhando
local function watch(): () -> boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local health, home, floor = if humanoid then humanoid.Health else 0, player:GetAttribute("HomeIn"), player:GetAttribute("HomeFloor")
	return function(): boolean
		if not (character and humanoid) or player.Character ~= character or humanoid.Health < health - 0.5 or humanoid.Health <= 0 then
			return false
		end
		health = humanoid.Health
		return player:GetAttribute("Chased") ~= true and character:GetAttribute("Knocked") ~= true and character:GetAttribute("Jailed") ~= true and not Alarm.IsActive()
			and (tonumber(character:GetAttribute("Carrying")) or 0) <= 0 and player:GetAttribute("Racing") ~= true and player:GetAttribute("HomeIn") == home and player:GetAttribute("HomeFloor") == floor
	end
end

---------------------------------------------------------------------
-- A cena
---------------------------------------------------------------------

function BedtimeScene.Busy(): boolean
	return running
end

function BedtimeScene.Close()
	closing = true
end

function BedtimeScene.Play(index: number, size: number, hooks: Hooks): boolean
	local camera = Workspace.CurrentCamera
	if running or not camera or not Cutscenes.Calm() then
		return false
	end
	running, closing = true, false
	local still = UI.lessMotion()
	local street, lens, safe = camera.CFrame, camera.FieldOfView, watch()
	local stage: Stage? = nil
	local lids: ((string) -> ())? = nil
	local body: { BasePart | Decal } = {}
	local shown, over = false, false

	local function veil(hidden: boolean) -- dentro de casa, o corpo de verdade está no salão: só o que dorme aparece
		for _, d in body do
			(d :: any).LocalTransparencyModifier = if hidden then 1 else 0
		end
	end
	local function finish()
		if over then
			return
		end
		over = true
		pcall(function()
			veil(false)
			HomeInside.Dim(0)
			HomeInside.Hide()
			if stage then
				stage.Folder:Destroy()
			end
		end)
		controls(true)
		local now = Workspace.CurrentCamera
		if now and shown then
			now.CFrame, now.FieldOfView = street, lens -- a câmera do Roblox continua para onde esta olha
		end
		if lids then
			lids("open")
			task.delay(Book.Cut + 0.1, lids, "drop")
		end
		running = false
		hooks.Done()
	end
	-- põe o quarto na tela, no escuro
	local function enter(): boolean
		if not HomeInside.Show(index) then
			return false
		end
		stage = build(index, size)
		if stage and player:GetAttribute("HomeIn") ~= nil and player.Character then
			for _, d in player.Character:GetDescendants() do
				if d:IsA("BasePart") or d:IsA("Decal") then
					table.insert(body, d)
				end
			end
		end
		shown = stage ~= nil
		return shown
	end
	local function eye(t: number): (CFrame, number)
		local s = stage :: Stage
		local view = (Workspace.CurrentCamera :: Camera).ViewportSize
		pose(s, t, still)
		veil(true)
		local at, fov = Acts.Camera(t, view.X / math.max(1, view.Y), still)
		return s.Bed * at, fov
	end

	-- o descanso: ele dormindo atrás do cartão, até a pessoa fechar
	local t0, kept, leaving = os.clock(), os.clock(), nil :: number?
	local function rest()
		if over then
			return
		end
		local carded, err = false, nil :: any
		if safe() then
			carded, err = pcall(hooks.Card)
		end
		if not carded then
			if err then
				warn("[BedtimeScene] o cartão falhou:", err)
			end
			finish()
			return
		end
		local since = if still then Acts.Total else math.max(Acts.Total, os.clock() - t0)
		local from = os.clock()
		local filmed = Cutscenes.Film(function(): (CFrame?, number?)
			local now = os.clock()
			if now - kept > 5 then
				kept = now
				HomeInside.Keep()
			end
			if closing and not leaving then
				leaving = now
				if lids then
					lids("shut")
				end
			end
			if not safe() or (leaving and now - leaving > (if lids then Book.Cut else 0)) then
				return nil, nil
			end
			return eye(if still then Acts.Total + 1 else since + now - from)
		end, { bare = true, blend = 0, keep = KEEP, done = finish })
		if not filmed then
			finish()
		end
	end

	controls(false)
	if still then
		if enter() then
			rest()
			return true
		end
	else
		local cut = false
		local filmed = Cutscenes.Film(function(): (CFrame?, number?)
			local t = os.clock() - t0
			if not cut then
				if t < Book.Cut then
					return if safe() then street else nil, nil
				end
				cut = true
				if not enter() then
					return nil, nil
				end
				t0 = os.clock()
				if lids then
					lids("open")
				end
				t = 0
			end
			if t >= Acts.Total or not safe() then
				return nil, nil
			end
			return eye(t)
		end, {
			blend = 0, keep = KEEP,
			setup = function()
				lids = eyelids()
				;(lids :: any)("shut")
			end,
			done = function()
				if not cut and safe() then -- pulou antes de o quarto aparecer
					enter()
					if lids then
						lids("open")
					end
				end
				if shown then
					t0 = math.min(t0, os.clock() - Acts.Total) -- pulou: ele já está dormindo
					local s = stage :: Stage
					s.Fell, s.Last = true, os.clock() - t0
					rest()
				else
					local calm = safe()
					finish()
					if calm then
						hooks.Card(true) -- o salão não apareceu (ela está noutro andar): só o cartão
					end
				end
			end,
		})
		if filmed then
			return true
		end
	end
	finish()
	hooks.Card(true)
	return true
end

return BedtimeScene
