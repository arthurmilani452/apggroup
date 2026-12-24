--[[
	DoorFX (ModuleScript em StarterPlayer > StarterPlayerScripts): a porta da casa e as travas (os pistões) de cada base, animadas na tela.
	Puro enfeite: quem abre é o servidor (Invasion), que escreve no Built de cada base:
	  LocksOut   quantas travas já soltaram (de cima para baixo), contando o que o decodificador já trabalhou
	  LocksBusy  tem decodificador trabalhando agora
	  DoorOpen   a porta está aberta
	A colisão é a peça Door do servidor. Aqui, com os modelos Porta e Trava<Id> do PlotBuilder:
	  • trabalhando: a próxima trava treme, o volante gira, a luz pisca amarela e sai faísca;
	  • soltou: a haste dá um tranco para a frente e recolhe no tambor, com vapor, faísca, som e a luz vermelha; várias de uma vez saem em fila;
	  • todas fora: a porta escancara, bate e volta um pouco, com poeira;
	  • fechou: a porta bate e as travas entram uma a uma.
	"Menos movimento" e base longe: vai direto para o fim. Gráficos leves: menos partículas.
	Com a casa por dentro (Config.Home) a porta do servidor nunca abre: quem passa por ela é levado para o salão. O Pass desenha essa passagem.
	  DoorFX.Pass(terreno, def, segundos) -> bool   alguém vai entrar ou sair daqui a `segundos`: as travas soltam em fila, a porta abre no tempo do
	                    `def` (Config.Home.Scene.Own, Raid ou Leave), e depois que a pessoa passou ela bate e as travas voltam
	  DoorFX.Start()
	  DoorFX.Scan()     procura as bases agora (o laço chama; as conferências também)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local SceneRules = require(Shared:WaitForChild("HomeSceneRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local DoorFX = {}

local S = Config.FX.Door
local PULL = Config.PlotLook.Piston.Pull -- quanto a haste recolhe
local MOUTH = Vector3.new(-Config.PlotLook.Door.Width / 2, 0, 0) -- a boca do tambor, no frame da trava
local CATCH = Vector3.new(Config.PlotLook.Door.Width / 2 + 0.2, 0, 0)
local player = Players.LocalPlayer

type Piece = { part: BasePart, rel: CFrame }
type Move = { from: number, to: number, at: number, time: number, fired: boolean?, def: any? } -- fired: o vapor e o som da saída já foram; def: a passagem
type Lock = {
	slot: number, frame: CFrame, rod: { Piece }, wheel: { Piece }, axis: CFrame, lights: { BasePart },
	out: number, -- 0 = trancada, 1 = recolhida
	move: Move?, turn: number, spin: number, busy: boolean, spark: number, shifted: boolean,
}
type View = {
	built: Instance, door: { Piece }, frame: CFrame, locks: { Lock }, -- locks em ordem de soltar (a de cima primeiro)
	swing: number, move: Move?, open: boolean, out: number, busy: boolean, count: number, links: { RBXScriptConnection },
	pass: number, -- até quando alguém está passando (os.clock); 0 = ninguém
}

local views: { [Instance]: View } = {} -- o terreno -> a porta dele
local started = false

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local LOCKED, BUSY, FREE = color(S.Locked), color(S.Busy), color(S.Free)

local function starts(text: string, prefix: string): boolean
	return string.sub(text, 1, #prefix) == prefix
end

---------------------------------------------------------------------
-- Vapor, faísca, poeira e som
---------------------------------------------------------------------

local puff = FX.Puff

local function sound(def: any, at: Vector3, pitch: number?)
	FX.Sound(def.Name, at, def.Volume, def.Speed * (pitch or 1))
end

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

local function pieces(skin: Instance, frame: CFrame, prefix: string): { Piece }
	local list = {}
	for _, part in skin:GetDescendants() do
		if part:IsA("BasePart") and starts(part.Name, prefix) then
			table.insert(list, { part = part, rel = frame:ToObjectSpace(part.CFrame) })
		end
	end
	return list
end

local function place(list: { Piece }, frame: CFrame, parts: { BasePart }, frames: { CFrame })
	for _, piece in list do
		table.insert(parts, piece.part)
		table.insert(frames, frame * piece.rel)
	end
end

local function light(lock: Lock, tone: Color3, on: boolean)
	for _, part in lock.lights do
		part.Color = tone
		part.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
	end
end

local function newLock(skin: Model): Lock
	local frame = skin.WorldPivot
	local wheel = pieces(skin, frame, "Valvula_")
	-- o volante gira de frente (o eixo Z da trava) no ponto dele
	local point = Config.PlotLook.Piston.Wheels[tostring(skin:GetAttribute("PistonId"))] or { 0, 0, 0 }
	local lights = {}
	for _, piece in pieces(skin, frame, "Luz_") do
		table.insert(lights, piece.part)
	end
	return {
		slot = tonumber(skin:GetAttribute("Slot")) or 1, frame = frame, rod = pieces(skin, frame, "Haste_"), wheel = wheel,
		axis = CFrame.new(point[1], point[2], point[3]), lights = lights, out = 0, move = nil, turn = 0, spin = 0, busy = false, spark = 0, shifted = false,
	}
end

-- a haste e o volante no lugar de agora (shake = a trava forçada pelo decodificador)
local function poseLock(lock: Lock, shake: number, parts: { BasePart }, frames: { CFrame })
	local jolt = if shake > 0 then CFrame.new((math.random() - 0.5) * shake * 2, (math.random() - 0.5) * shake, 0) else CFrame.identity
	place(lock.rod, lock.frame * jolt * CFrame.new(-lock.out * PULL, 0, 0), parts, frames)
	place(lock.wheel, lock.frame * lock.axis * CFrame.Angles(0, 0, lock.turn) * lock.axis:Inverse(), parts, frames)
	lock.shifted = shake > 0
end

local function poseDoor(view: View, parts: { BasePart }, frames: { CFrame })
	local half = Config.PlotLook.Door.Width / 2
	local hinge = CFrame.new(-half, 0, 0) * CFrame.Angles(0, math.rad(Config.Invasion.DoorSwing) * view.swing, 0) * CFrame.new(half, 0, 0)
	place(view.door, view.frame * hinge, parts, frames)
end

local function send(parts: { BasePart }, frames: { CFrame })
	if #parts > 0 then
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

---------------------------------------------------------------------
-- O que o servidor pediu
---------------------------------------------------------------------

local function near(view: View): boolean
	local camera = workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - view.frame.Position).Magnitude <= (if lowGfx() then S.LowFar else S.Far)
end

local function read(view: View)
	local built = view.built
	view.open = built:GetAttribute("DoorOpen") == true
	view.out = if view.open then #view.locks else math.clamp(tonumber(built:GetAttribute("LocksOut")) or 0, 0, #view.locks)
	view.busy = built:GetAttribute("LocksBusy") == true and not view.open
end

local function paint(view: View)
	for k, lock in view.locks do
		local busy = view.busy and k == view.out + 1
		if lock.busy ~= busy then
			lock.busy = busy
			lock.spark = 0
		end
		if not busy then
			light(lock, if k <= view.out then FREE else LOCKED, true)
		end
	end
end

-- direto para o fim, sem movimento
local function snap(view: View)
	local parts, frames = {}, {}
	for k, lock in view.locks do
		lock.out, lock.move, lock.spin = if k <= view.out then 1 else 0, nil, 0
		poseLock(lock, 0, parts, frames)
	end
	view.swing, view.move = if view.open then 1 else 0, nil
	poseDoor(view, parts, frames)
	send(parts, frames)
	paint(view)
end

local function sync(view: View)
	if view.pass > os.clock() then
		return -- no fim da passagem ela confere de novo
	end
	local wasOpen = view.open
	read(view)
	if UI.lessMotion() or not near(view) then
		snap(view)
		return
	end
	local now = os.clock()
	if wasOpen and not view.open then
		view.move = { from = view.swing, to = 0, at = now, time = S.Shut }
	end
	-- em fila, uma depois da outra; voltando, só depois que a porta bateu
	local shutting = view.move
	local last = if shutting and shutting.to == 0 then math.max(now, shutting.at + shutting.time) else now
	local function queue(lock: Lock, goal: number, time: number)
		if (if lock.move then lock.move.to else lock.out) == goal then
			return
		end
		lock.move = { from = lock.out, to = goal, at = last, time = time }
		last += S.Gap
	end
	local count = #view.locks
	for k = 1, view.out do -- soltam de cima para baixo
		queue(view.locks[k], 1, S.Slide)
	end
	for k = count, view.out + 1, -1 do -- e voltam de baixo para cima
		queue(view.locks[k], 0, S.Slam)
	end
	if view.open and not wasOpen then
		local wait = 0
		for _, lock in view.locks do
			if lock.move then
				wait = math.max(wait, lock.move.at + lock.move.time * S.Clear - now)
			end
		end
		view.move = { from = view.swing, to = 1, at = now + wait, time = S.Swing }
	end
	paint(view)
end

function DoorFX.Pass(plot: Instance, def: any, seconds: number): boolean
	local view = views[plot]
	if not view or view.open or UI.lessMotion() or not near(view) then
		return false
	end
	local now = os.clock()
	if def.Locks then
		local first, long = def.Locks[1] * seconds, (def.Locks[2] - def.Locks[1]) * seconds
		for k, lock in view.locks do
			if lock.out < 1 or lock.move then
				local gap = (1 - def.LockFor) * long * (k - 1) / math.max(#view.locks - 1, 1)
				lock.move = { from = math.clamp(lock.out, 0, 1), to = 1, at = now + first + gap, time = def.LockFor * long }
			end
		end
	end
	local shutting = view.move ~= nil and (view.move :: Move).to == 0
	if view.swing < 0.05 or shutting then
		view.move = {
			from = view.swing, to = def.Open, at = now + def.Door[1] * seconds, time = (def.Door[2] - def.Door[1]) * seconds,
			def = if shutting then nil else { Door = { 0, 1 }, Open = def.Open, Creak = def.Creak },
		}
	end
	view.pass = now + seconds + Config.Home.Scene.Shut
	task.delay(seconds + Config.Home.Scene.Shut + 0.02, function()
		if views[plot] == view and view.pass > 0 and view.pass <= os.clock() then -- senão outra pessoa já vem atrás
			view.pass = 0
			view.open = true -- estava aberta só na tela: volta ao que o servidor diz
			sync(view)
		end
	end)
	return true
end

---------------------------------------------------------------------
-- A cada quadro
---------------------------------------------------------------------

-- a haste: um tranco para a frente (Kick) e recolhe acelerando; voltando, entra de uma vez
local function rodAt(move: Move, t: number): number
	if move.to < move.from then
		return move.from + (move.to - move.from) * t ^ 2
	elseif t < S.KickFor then
		return move.from - S.Kick * math.sin(math.pi * t / S.KickFor)
	end
	local u = (t - S.KickFor) / (1 - S.KickFor)
	return move.from + (move.to - move.from) * (1 - (1 - u) ^ 3)
end

-- a porta: escancara passando do ponto e volta; fechando, bate de uma vez
local function doorAt(move: Move, t: number): number
	if move.to < move.from then
		return move.from + (move.to - move.from) * t ^ 3
	end
	local k = t - 1
	return move.from + (move.to - move.from) * (1 + (1 + S.Over) * k ^ 3 + S.Over * k ^ 2)
end

local function facing(frame: CFrame, at: Vector3, to: Vector3): CFrame
	local p = frame * at
	return CFrame.lookAt(p, p + frame:VectorToWorldSpace(to))
end

local function stepLock(view: View, lock: Lock, k: number, now: number, dt: number, parts: { BasePart }, frames: { CFrame })
	local move = lock.move
	local shake = 0
	if move and now >= move.at then
		local t = math.clamp((now - move.at) / move.time, 0, 1)
		if move.to > move.from and not move.fired then -- soltou agora
			move.fired = true
			lock.spin = S.Release
			puff(facing(lock.frame, MOUTH, Vector3.new(0.35, 0.5, 0.8)), S.Steam)
			puff(facing(lock.frame, CATCH, Vector3.new(-0.4, 0.4, 1)), S.Spark)
			sound(S.Out, lock.frame.Position, 1 + S.Pitch * (k - 1))
		end
		lock.out = rodAt(move, t)
		if t >= 1 then
			lock.out, lock.move = move.to, nil
			if move.to < move.from then -- entrou no encaixe
				puff(facing(lock.frame, CATCH, Vector3.new(-0.2, 0.5, 1)), S.Spark, 0.6)
				sound(S.In, lock.frame * CATCH, 1 + S.Pitch * (#view.locks - k))
			end
		end
	elseif lock.busy and not move then
		shake = S.Shake
		lock.spin = 0
		lock.turn += dt * math.rad(S.Spin)
		lock.spark += dt
		if lock.spark >= S.SparkEvery then
			lock.spark = 0
			puff(facing(lock.frame, CATCH, Vector3.new(-0.3, 0.5, 1)), S.Spark, 0.3)
		end
		light(lock, BUSY, math.floor(now * S.Blink) % 2 == 0)
	end
	if lock.spin > 0 and not lock.busy then
		lock.turn += dt * math.rad(S.Spin) * 2 * lock.spin / S.Release
		lock.spin = math.max(0, lock.spin - dt)
	end
	if move or shake > 0 or lock.spin > 0 or lock.shifted then
		poseLock(lock, shake, parts, frames)
	end
end

local function step(dt: number)
	local now = os.clock()
	local parts, frames = {}, {}
	for _, view in views do
		if not view.built.Parent then
			continue
		end
		for k, lock in view.locks do
			stepLock(view, lock, k, now, dt, parts, frames)
		end
		local move = view.move
		if move and now >= move.at then
			local t = math.clamp((now - move.at) / move.time, 0, 1)
			if move.to > move.from and not move.fired then
				move.fired = true
				if not (move.def and move.def.Creak) then -- a que range tem o som da cena (HomeScene)
					sound(S.Open, view.frame.Position)
				end
				puff(facing(view.frame, Vector3.new(0, -2.7, 0.3), Vector3.new(0, 0.35, 1)), S.Dust)
			end
			view.swing = if move.def then SceneRules.Door(move.def, t) else doorAt(move, t)
			if t >= 1 then
				view.swing, view.move = move.to, nil
				if move.to < move.from then
					sound(S.Close, view.frame.Position)
					puff(facing(view.frame, Vector3.new(0, -2.7, 0.3), Vector3.new(0, 0.35, 1)), S.Dust, 0.6)
				end
			end
			poseDoor(view, parts, frames)
		end
	end
	send(parts, frames)
end

---------------------------------------------------------------------
-- As bases
---------------------------------------------------------------------

local function drop(plot: Instance)
	local view = views[plot]
	if view then
		views[plot] = nil
		for _, link in view.links do
			link:Disconnect()
		end
		-- as peças voltam ao lugar do desenho (trancada): da próxima vez as contas não saem do meio de um movimento
		local parts, frames = {}, {}
		for _, lock in view.locks do
			lock.out, lock.turn = 0, 0
			poseLock(lock, 0, parts, frames)
		end
		view.swing = 0
		poseDoor(view, parts, frames)
		send(parts, frames)
	end
end

local function skins(built: Instance): (Model?, { Model })
	local door, locks = nil :: Model?, {}
	for _, child in built:GetChildren() do
		if child:IsA("Model") and child.Name == "Porta" then
			door = child
		elseif child:IsA("Model") and child:GetAttribute("Slot") ~= nil then
			table.insert(locks, child)
		end
	end
	return door, locks
end

function DoorFX.Scan()
	local plots = workspace:FindFirstChild("Plots")
	for plot, view in views do
		if view.built.Parent ~= plot or not plot:IsDescendantOf(workspace) then
			drop(plot)
		end
	end
	for _, plot in if plots then plots:GetChildren() else {} do
		local built = plot:FindFirstChild("Built")
		local door, locks = nil, {}
		if built then
			door, locks = skins(built)
		end
		local count = if door then #door:GetDescendants() else 0
		for _, skin in locks do
			count += #skin:GetDescendants()
		end
		local view = views[plot]
		if view and view.count == count then
			continue
		end
		drop(plot)
		if built and door then
			local frame = door.WorldPivot
			local fresh: View = {
				built = built, door = pieces(door, frame, ""), frame = frame, locks = {}, swing = 0, move = nil, open = false, out = 0, busy = false, count = count, links = {},
				pass = 0,
			}
			for _, skin in locks do
				table.insert(fresh.locks, newLock(skin))
			end
			table.sort(fresh.locks, function(a, b)
				return a.slot > b.slot -- solta de cima para baixo
			end)
			views[plot] = fresh
			read(fresh)
			snap(fresh)
			for _, name in { "LocksOut", "LocksBusy", "DoorOpen" } do
				table.insert(fresh.links, built:GetAttributeChangedSignal(name):Connect(function()
					sync(fresh)
				end))
			end
		end
	end
end

function DoorFX.Start()
	if started then
		return
	end
	started = true
	RunService.PreRender:Connect(function(dt)
		local ok, err = pcall(step, dt)
		if not ok then
			warn("[DoorFX]", err)
		end
	end)
	while true do
		local ok, err = pcall(DoorFX.Scan)
		if not ok then
			warn("[DoorFX]", err)
		end
		task.wait(S.Scan)
	end
end

return DoorFX
