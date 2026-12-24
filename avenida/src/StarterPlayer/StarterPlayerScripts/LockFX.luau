--[[
	LockFX (ModuleScript em StarterPlayer > StarterPlayerScripts): as portas trancadas (o DoorLock das lojas do Config.Hacker) na tela. Quem manda é o
	servidor (Game/Hacker), que escreve na loja Lock (um sinal por pistão: "0" em pé, "1" alguém mexendo, "2" no chão) e LockOpen (até quando fica
	aberta, no relógio do servidor; 0 = trancada), e no personagem Hacking (a loja em que ele está mexendo). Aqui:
	  • o pistão da vez treme, a luz dele pisca amarela e sai faísca; venceu, dá um tranco para cima e some no chão com vapor, faísca e som; na
	    última batida as luzes piscam verde. Trancou de novo: sobem em fila e batem. Os dez últimos segundos piscam;
	  • a placa de papelão muda o recado e balança: trancado, alguém mexendo, liberou (com a contagem) e corre. Com a loja FECHADA ela some;
	  • quem está do lado de fora de uma porta trancada não passa entre os pistões: uma parede invisível só na tela dele (o servidor confere de
	    novo). O atributo local LockedForMe da loja avisa o PromptFilter (o E da porta vira "Fazer gambiarra"; o caixa e as vitrines somem) e a rota;
	  • quem está mexendo aparece com a gambiarra na mão (o corpo é o clipe Hack do BodyAnim).
	"Menos movimento" e loja longe: vai direto para o fim. Gráficos leves: menos partículas (FX.Puff).
	  LockFX.Start()
	  LockFX.Scan()          procura as trancas agora (o laço chama; as conferências também)
	  LockFX.Step(dt)        um quadro (idem)
	  LockFX.Views()         loja -> o que está na tela (para as conferências)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HackRules = require(Shared:WaitForChild("HackRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local FX = require(script.Parent:WaitForChild("FX"))
local PromptFilter = require(script.Parent:WaitForChild("PromptFilter"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local LockFX = {}

local H = Config.Hacker
local S = H.FX
local DOOR = Config.FX.Door -- o vapor, a faísca, a poeira e os sons são os dos pistões da casa
local TRAVEL = H.Look.Travel
local player = Players.LocalPlayer

type Piece = { part: BasePart, rest: CFrame }
type Move = { from: number, to: number, at: number, time: number, fired: boolean? }
type Piston = { k: number, foot: Vector3, pieces: { Piece }, lights: { BasePart }, down: number, move: Move?, busy: boolean, spark: number, shifted: boolean, tone: string }
type View = {
	id: string, def: any, shop: Model, look: Instance, count: number, center: BasePart, out: Vector3, side: Vector3, pistons: { Piston },
	state: string, open: number, cheer: number, -- quando as luzes comemoram
	card: { Piece }, big: TextLabel?, small: TextLabel?, gui: SurfaceGui?, hook: Vector3, text: string, key: string, sway: number, hidden: boolean,
	wall: BasePart, inside: boolean, locked: boolean, links: { RBXScriptConnection },
}

local views: { [string]: View } = {}
local gadgets: { [Model]: BasePart } = {} -- personagem -> o aparelho na mão dele
local started = false

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local LOCKED, BUSY, FREE = color(S.Locked), color(S.Busy), color(S.Free)

local function clock(): number
	return Workspace:GetServerTimeNow()
end

local function sound(def: any, at: Vector3, pitch: number?)
	FX.Sound(def.Name, at, def.Volume, def.Speed * (pitch or 1))
end

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

local function pieces(from: Instance, prefix: string): { Piece }
	local list = {}
	for _, part in from:GetDescendants() do
		if part:IsA("BasePart") and string.sub(part.Name, 1, #prefix) == prefix then
			table.insert(list, { part = part, rest = part.CFrame })
		end
	end
	return list
end

local function send(parts: { BasePart }, frames: { CFrame })
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

local function pose(piston: Piston, shake: number, parts: { BasePart }, frames: { CFrame })
	local jolt = if shake > 0 then Vector3.new((math.random() - 0.5) * shake * 2, 0, (math.random() - 0.5) * shake * 2) else Vector3.zero
	local offset = Vector3.new(0, -TRAVEL * piston.down, 0) + jolt
	for _, piece in piston.pieces do
		table.insert(parts, piece.part)
		table.insert(frames, piece.rest + offset)
	end
	piston.shifted = shake > 0
end

local function light(piston: Piston, tone: Color3, on: boolean, name: string)
	local key = name .. tostring(on)
	if piston.tone == key then
		return
	end
	piston.tone = key
	for _, part in piston.lights do
		part.Color = if on then tone else tone:Lerp(Color3.new(0, 0, 0), 0.55)
		part.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
	end
end

---------------------------------------------------------------------
-- O que o servidor pediu
---------------------------------------------------------------------

local function near(view: View): boolean
	local camera = Workspace.CurrentCamera
	local far = if player and player:GetAttribute("LowGfx") == true then S.LowFar else S.Far
	return camera ~= nil and (camera.CFrame.Position - view.center.Position).Magnitude <= far
end

local function goalOf(view: View, k: number): number
	return if view.open > 0 or string.sub(view.state, k, k) == "2" then 1 else 0
end

local function read(view: View)
	local state = view.shop:GetAttribute("Lock")
	view.state = if type(state) == "string" and #state == #view.pistons then state else string.rep("0", #view.pistons)
	view.open = tonumber(view.shop:GetAttribute("LockOpen")) or 0
	for k, piston in view.pistons do
		piston.busy = view.open <= 0 and string.sub(view.state, k, k) == "1"
	end
end

-- direto para o fim, sem movimento
local function snap(view: View)
	local parts, frames = {}, {}
	for k, piston in view.pistons do
		piston.down, piston.move = goalOf(view, k), nil
		pose(piston, 0, parts, frames)
	end
	send(parts, frames)
end

local function sync(view: View)
	local wasOpen = view.open > 0
	local before = view.state
	read(view)
	if UI.lessMotion() or not near(view) then
		snap(view)
		return
	end
	local now = os.clock()
	local last = now
	for k, piston in view.pistons do
		local goal = goalOf(view, k)
		if (if piston.move then piston.move.to else piston.down) ~= goal then
			piston.move = { from = piston.down, to = goal, at = last, time = if goal > 0 then S.Drop else S.Rise }
			last += S.Gap
		elseif string.sub(before, k, k) == "1" and string.sub(view.state, k, k) == "0" then
			FX.Puff(CFrame.lookAt(piston.foot + Vector3.new(0, 5, 0), piston.foot + Vector3.new(0, 8, 0) + view.out), DOOR.Spark, 0.7) -- errou ou desistiu
		end
	end
	if view.open > 0 and not wasOpen then
		view.cheer = last + S.Drop
	end
end

---------------------------------------------------------------------
-- A placa de papelão
---------------------------------------------------------------------

local function cardText(view: View, now: number): (string, string)
	if view.open > 0 then
		local left = math.max(0, math.ceil(view.open - now))
		local key = if left <= H.Warn then "LOCK_WARN" else "LOCK_OPEN"
		return key, Locale.T(key, { time = string.format("%d:%02d", left // 60, left % 60) })
	end
	local key = if string.find(view.state, "1", 1, true) then "LOCK_BUSY" else "LOCK_" .. view.id
	return key, Locale.T(key)
end

-- pendurada na viga pelos barbantes, sempre um pouco torta (CardTilt), mais o balanço
local function hang(view: View, swing: number, parts: { BasePart }, frames: { CFrame })
	local hook = CFrame.lookAt(view.hook, view.hook + view.out)
	local turn = CFrame.Angles(0, 0, math.rad(S.CardTilt) + swing)
	for _, piece in view.card do
		table.insert(parts, piece.part)
		table.insert(frames, hook * turn * hook:ToObjectSpace(piece.rest))
	end
end

local function stepCard(view: View, now: number, parts: { BasePart }, frames: { CFrame })
	local hidden = view.shop:GetAttribute("Closed") == true
	if hidden ~= view.hidden then
		view.hidden = hidden
		for _, piece in view.card do
			piece.part.Transparency = if hidden then 1 else 0
		end
		if view.gui then
			view.gui.Enabled = not hidden
		end
	end
	if hidden or not view.big or not view.small then
		return
	end
	local key, text = cardText(view, clock())
	if text ~= view.text then
		view.text = text
		local lines = string.split(text, "\n")
		view.big.Text, view.small.Text = lines[1], lines[2] or ""
	end
	if key ~= view.key then
		if view.key ~= "" and not UI.lessMotion() then
			view.sway = now
		end
		view.key = key
	end
	local t = (now - view.sway) / S.CardFor
	if t < 1.1 then
		local fade = math.clamp(1 - t, 0, 1)
		hang(view, math.rad(S.Card) * fade * fade * math.sin(t * math.pi * 5), parts, frames)
	end
end

---------------------------------------------------------------------
-- Quem pode passar, só na tela deste jogador
---------------------------------------------------------------------

local function stepWall(view: View)
	local character = player and player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local zone = "out"
	if root then
		local d = root.Position - view.center.Position
		zone = HackRules.Zone(d:Dot(view.side), d.Y, d:Dot(view.out))
	end
	view.inside = HackRules.Pass(view.inside, zone, view.open > 0)
	local locked = view.open <= 0 and not view.inside
	if locked ~= view.locked then
		view.locked = locked
		view.wall.CanCollide = locked
		view.shop:SetAttribute("LockedForMe", if locked then true else nil)
		PromptFilter.Refresh()
	end
end

---------------------------------------------------------------------
-- A cada quadro
---------------------------------------------------------------------

-- descendo: o tranco para cima (Kick), e solta de uma vez; subindo, acelera e bate
local function downAt(move: Move, t: number): number
	if move.to < move.from then
		return move.from + (move.to - move.from) * t ^ 2
	elseif t < S.KickFor then
		return move.from - S.Kick * math.sin(math.pi * t / S.KickFor)
	end
	local u = (t - S.KickFor) / (1 - S.KickFor)
	return move.from + (move.to - move.from) * (1 - (1 - u) ^ 2.4)
end

local function puffAt(view: View, piston: Piston, height: number, lean: number, kind: any, share: number?)
	local at = piston.foot + Vector3.new(0, height, 0) + view.out * 0.6
	FX.Puff(CFrame.lookAt(at, at + view.out + Vector3.new(0, 0.7, 0) + view.side * lean), kind, share)
end

local function stepPiston(view: View, piston: Piston, now: number, dt: number, parts: { BasePart }, frames: { CFrame })
	local move = piston.move
	local shake = 0
	if move and now >= move.at then
		local t = math.clamp((now - move.at) / move.time, 0, 1)
		if move.to > move.from and not move.fired then -- soltou agora
			move.fired = true
			puffAt(view, piston, 0.4, 1, DOOR.Steam)
			puffAt(view, piston, 0.4, -1, DOOR.Steam)
			puffAt(view, piston, 6.5, 0, DOOR.Spark)
			sound(DOOR.Out, piston.foot, 1 + DOOR.Pitch * (piston.k - 1))
		end
		piston.down = downAt(move, t)
		if t >= 1 then
			piston.down, piston.move = move.to, nil
			puffAt(view, piston, 0.3, 0, DOOR.Dust, 0.7)
			sound(DOOR.In, piston.foot, if move.to > move.from then 0.8 else 1.1)
		end
	elseif piston.busy and not move then
		shake = S.Shake
		piston.spark += dt
		if piston.spark >= S.SparkEvery then
			piston.spark = 0
			puffAt(view, piston, 0.6, if math.random() < 0.5 then -1 else 1, DOOR.Spark, 0.35)
		end
	end
	if move or shake > 0 or piston.shifted then
		pose(piston, if UI.lessMotion() then 0 else shake, parts, frames)
	end
	-- a luz: vermelha trancada, amarela piscando com alguém mexendo, verde no chão (pisca quando abre e quando vai trancar)
	local left = if view.open > 0 then view.open - clock() else 0
	local on = math.floor(now * S.Blink) % 2 == 0
	if piston.busy then
		light(piston, BUSY, on, "busy")
	elseif goalOf(view, piston.k) > 0 then
		local cheering = now >= view.cheer and now < view.cheer + 1.2
		if view.open > 0 and left <= H.Warn then
			light(piston, BUSY, on, "warn")
		else
			light(piston, FREE, not cheering or on, "free")
		end
	else
		light(piston, LOCKED, true, "locked")
	end
end

function LockFX.Step(dt: number)
	local now = os.clock()
	local parts, frames = {}, {}
	for _, view in views do
		if view.look.Parent then
			for _, piston in view.pistons do
				stepPiston(view, piston, now, dt, parts, frames)
			end
			stepCard(view, now, parts, frames)
			stepWall(view)
		end
	end
	send(parts, frames)
end

---------------------------------------------------------------------
-- A gambiarra na mão
---------------------------------------------------------------------

local function gadget(hand: BasePart): BasePart
	local base = FX.Block(hand, Vector3.new(1.05, 1.45, 0.2), { 238, 222, 184 })
	base.Name = "Gambiarra"
	local function add(size: Vector3, at: CFrame, tone: { number }, shape: Enum.PartType?)
		local part = FX.Block(base, size, tone, shape)
		part.CFrame = base.CFrame * at
		local weld = Instance.new("Weld")
		weld.Part0, weld.Part1, weld.C0, weld.Parent = base, part, at, part
		return part
	end
	add(Vector3.new(0.8, 0.34, 0.05), CFrame.new(0, 0.42, -0.11), { 203, 206, 176 })
	for i = 0, 5 do
		add(Vector3.new(0.2, 0.2, 0.1), CFrame.new(-0.27 + 0.27 * (i % 3), 0.02 - 0.28 * (i // 3), -0.12), if i == 5 then { 240, 66, 58 } else { 70, 74, 92 })
	end
	add(Vector3.new(1.12, 0.2, 0.24), CFrame.new(0, -0.58, 0) * CFrame.Angles(0, 0, math.rad(9)), { 38, 38, 46 }) -- a fita isolante
	add(Vector3.new(1.1, 0.08, 0.08), CFrame.new(0.38, 1.2, 0.04) * CFrame.Angles(0, 0, math.rad(78)), { 150, 156, 170 }, Enum.PartType.Cylinder) -- a antena
	add(Vector3.new(0.46, 0.46, 0.46), CFrame.new(0.5, 1.78, 0.04), { 128, 134, 150 }, Enum.PartType.Ball) -- a palha de aço
	for _, part in base:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored, part.Massless = false, true
		end
	end
	local weld = Instance.new("Weld")
	-- em cima da palma da mão esquerda, o visor virado para o rosto (as contas são as da pose Hack do BodyClips)
	weld.Part0, weld.Part1, weld.C0, weld.Parent = hand, base, CFrame.new(0.25, -0.4, -0.35) * CFrame.Angles(math.rad(-166), 0, 0) * CFrame.Angles(0, math.pi, 0), base
	base.Anchored, base.Massless = false, true
	return base
end

local function hold(character: Model)
	local old = gadgets[character]
	local hand = character:FindFirstChild("LeftHand")
	local want = character:GetAttribute("Hacking") ~= nil and hand ~= nil and hand:IsA("BasePart")
	if old and (not want or not old.Parent) then
		gadgets[character] = nil
		old:Destroy()
	end
	if want and not gadgets[character] then
		gadgets[character] = gadget(hand :: BasePart)
	end
end

local function watch(who: Player)
	local function character(body: Model)
		body:GetAttributeChangedSignal("Hacking"):Connect(function()
			hold(body)
		end)
		body.Destroying:Connect(function()
			gadgets[body] = nil
		end)
		hold(body)
	end
	who.CharacterAdded:Connect(character)
	if who.Character then
		character(who.Character)
	end
end

---------------------------------------------------------------------
-- As lojas
---------------------------------------------------------------------

local function drop(id: string)
	local view = views[id]
	if not view then
		return
	end
	views[id] = nil
	for _, link in view.links do
		link:Disconnect()
	end
	view.wall:Destroy()
	if view.locked then
		view.shop:SetAttribute("LockedForMe", nil) -- a vista nova escreve de novo, se for o caso
		PromptFilter.Refresh()
	end
	-- as peças voltam ao lugar do desenho: da próxima vez as contas não saem do meio de um movimento
	local parts, frames = {}, {}
	for _, piece in view.card do
		table.insert(parts, piece.part)
		table.insert(frames, piece.rest)
	end
	for _, piston in view.pistons do
		piston.down = 0
		pose(piston, 0, parts, frames)
	end
	send(parts, frames)
end

local function build(id: string, def: any, shop: Model, look: Instance, center: BasePart, count: number): View
	local lock = look.Parent :: Instance
	local pivot = look:FindFirstChild("Anchor") :: BasePart
	local side, out = center.CFrame.RightVector, center.CFrame.LookVector
	local list = {}
	for k = 1, def.Pistons do
		local own = pieces(look, "P" .. k .. "_")
		local lamps = pieces(look, "L" .. k .. "_")
		local lights = {}
		for _, piece in lamps do
			table.insert(lights, piece.part)
			table.insert(own, piece)
		end
		-- o pé do pistão: o meio da luz dele, no chão
		local at = if lamps[1] then lamps[1].rest.Position else pivot.Position
		list[k] = { k = k, foot = Vector3.new(at.X, pivot.Position.Y, at.Z), pieces = own, lights = lights, down = 0, move = nil, busy = false, spark = 0, shifted = false, tone = "" }
	end
	local card = lock:FindFirstChild("Card")
	local hung = pieces(lock, "String")
	local gui = card and card:FindFirstChildOfClass("SurfaceGui")
	if card and card:IsA("BasePart") then
		table.insert(hung, { part = card, rest = card.CFrame })
	end
	local W = H.Wall
	local wall = Instance.new("Part")
	wall.Name = "HackWall"
	wall.Anchored, wall.CanCollide, wall.CanTouch, wall.CanQuery, wall.CastShadow, wall.Transparency = true, false, false, false, false, 1
	wall.Size = Vector3.new(2 * W.U, W.H, W.W[2] - W.W[1])
	wall.CFrame = center.CFrame.Rotation + center.Position + out * ((W.W[1] + W.W[2]) / 2) + Vector3.new(0, pivot.Position.Y + W.H / 2 - center.Position.Y, 0)
	wall.Parent = FX.Folder()
	return {
		id = id, def = def, shop = shop, look = look, count = count, center = center, out = out, side = side, pistons = list, state = "", open = 0, cheer = 0,
		card = hung, big = gui and gui:FindFirstChild("Big") :: TextLabel?, small = gui and gui:FindFirstChild("Small") :: TextLabel?, gui = gui,
		hook = Vector3.new(center.Position.X, pivot.Position.Y + 12.3, (if card then (card :: BasePart).Position.Z else center.Position.Z)), text = "", key = "", sway = -10, hidden = false,
		wall = wall, inside = false, locked = false, links = {},
	}
end

function LockFX.Scan()
	local shops = Workspace:FindFirstChild("Shops")
	for id, def in H.Shops do
		local shop = shops and shops:FindFirstChild(id)
		local lock = shop and shop:FindFirstChild("DoorLock")
		local look = lock and lock:FindFirstChild("Look")
		local front = shop and shop:FindFirstChild("FrontDoor")
		local center = front and front:FindFirstChild("Center")
		local count = if look then #look:GetDescendants() else 0
		local view = views[id]
		local inside = false
		if view and (view.look ~= look or view.count ~= count) then
			inside = view.inside -- o desenho trocou (chegou o modelo): quem estava lá dentro continua podendo sair
			drop(id)
			view = nil
		end
		if view or not look or not look:FindFirstChild("Anchor") or not center then
			continue
		end
		local fresh = build(id, def, shop :: Model, look, center :: BasePart, count)
		views[id] = fresh
		fresh.inside = inside
		read(fresh)
		snap(fresh)
		local parts, frames = {}, {}
		hang(fresh, 0, parts, frames)
		send(parts, frames)
		for _, name in { "Lock", "LockOpen" } do
			table.insert(fresh.links, fresh.shop:GetAttributeChangedSignal(name):Connect(function()
				sync(fresh)
			end))
		end
	end
end

function LockFX.Views(): { [string]: View }
	return views
end

function LockFX.Start()
	if started then
		return
	end
	started = true
	for _, who in Players:GetPlayers() do
		watch(who)
	end
	Players.PlayerAdded:Connect(watch)
	RunService.PreRender:Connect(function(dt)
		local ok, err = pcall(LockFX.Step, dt)
		if not ok then
			warn("[LockFX]", err)
		end
	end)
	while true do
		local ok, err = pcall(LockFX.Scan)
		if not ok then
			warn("[LockFX]", err)
		end
		task.wait(S.Scan)
	end
end

return LockFX
