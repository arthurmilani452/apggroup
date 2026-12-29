--[[
	PoliceActs (ModuleScript em ServerScriptService > Game): o que dá vida à perseguição da Police: o bote, o cerco, a cara e o bufar de
	quem desiste. A Police continua dona dos policiais, da escolha do alvo, do cassetete, do nocaute e do Chased, e chama este módulo em
	poucos pontos. As contas são do Shared/PoliceMoves e os números, do Config.Police. Nada aqui tira fôlego nem malote.
	- O bote (Dive): só depois de Start s de perseguição, de longe (fora do alcance do cassetete), com o caminho livre, um por vez em cada
	  pessoa. Avisa por Warn s (Act "Ready"), voa em linha reta (Act "Fly") para onde ela estaria seguindo em frente e cai de cara
	  (Act "Down", caído como na casca de banana: Slip). Pegou: a pessoa tropeça (Pace). Passou raspando: "QUASE!" e um arranque.
	- O cerco (Cut): com dois atrás da mesma pessoa, o mais perto persegue e o outro corta o caminho; perto dela, para de braços abertos
	  (Act "Brace"). No alarme de uma loja sem ninguém à vista, um vai à porta e o outro espera na rua, do lado da praça.
	- Desistiu (Quit): mãos no joelho, bufando (Act "Pant"), até alguém aparecer.
	- A cara dele: Event "PoliceMove" { Move = "Mood", Model, Kind, Sure? }: a tela põe um desenhinho em cima da cabeça (Mood; Sure = passa na frente do
	  que está lá). Ninguém da rua fala com texto.
	A tela lê os atributos do policial (StarterPlayerScripts/PoliceFX e ChaseScreen): Target (UserId de quem ele persegue), Act, ActFor
	(UserId), ActTime (s) e ActAt (relógio do servidor, escrito por último: é a mudança dele que a tela ouve). Quem levou o bote ou escapou recebe Event "PoliceMove" { Move = "Trip" | "Almost" }.
	  PoliceActs.Init(kit)                  as peças da Police: Clear, Stand, Slip, ToServer
	  PoliceActs.Measure(people, now)       no começo de cada passo da IA: a velocidade de cada pessoa
	  PoliceActs.Roles(officers, now)       quem persegue de perto e quem corta
	  PoliceActs.Goal(o, player, root, now) para onde ele corre agora (nil = já está ocupado: começou um bote ou espera de braços abertos)
	  PoliceActs.Truce(userId, now)         um se jogou nela agora: o cassetete dos outros espera (PoliceMoves.Truce)
	  PoliceActs.Lost(o, ask)               perdeu a pessoa de vista no labirinto (Maze): larga o cerco; ask = sai o "?" agora
	  PoliceActs.AlarmSpot(o, officers, shopId, spot) para onde corre no alarme
	  PoliceActs.Quit(o, now), PoliceActs.Resting(o, now), PoliceActs.Stop(o), PoliceActs.Forget(userId)
	  PoliceActs.Say(o, moment), PoliceActs.Track(userId)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local PoliceMoves = require(ReplicatedStorage.Shared.PoliceMoves)
local PoliceRules = require(ReplicatedStorage.Shared.PoliceRules)
local Pace = require(script.Parent.Pace)
local Registry = require(script.Parent.Registry)

local PoliceActs = {}

local P = Config.Police
local D, C = P.Dive, P.Cut
local TOP = 180 -- (studs/s) mais que isto entre dois passos é teleporte, não corrida (no máximo da esteira, com o turbo pago, são 144)
local LEVEL = 3 -- (studs) só se joga em quem está no mesmo chão

type Track = { X: number, Z: number, VX: number, VZ: number, At: number }

local kit: any = nil
local rng = Random.new()
local tracks: { [number]: Track } = {}
local leads: { [any]: { Id: string, At: number } } = {} -- UserId (perseguição) ou id da loja (alarme) -> quem fica com a parte de perto
local breath: { [number]: number } = {} -- UserId -> até quando ninguém mais se joga nela
local thrown: { [number]: { At: number, Fly: number } } = {} -- UserId -> o último bote em cima dela: quando foi avisado e quanto ele voa

function PoliceActs.Init(parts: any)
	kit = parts
end

---------------------------------------------------------------------
-- O que a tela vê
---------------------------------------------------------------------

local function act(o: any, name: string?, id: number?, seconds: number?)
	if o.act == name then
		return
	end
	o.act = name
	local model: Model = o.model
	model:SetAttribute("Act", name)
	model:SetAttribute("ActFor", id)
	model:SetAttribute("ActTime", seconds)
	model:SetAttribute("ActAt", Workspace:GetServerTimeNow())
end

-- o desenhinho em cima da cabeça dele (Mood, na tela de cada um): nada de texto na rua
function PoliceActs.Say(o: any, moment: string, sure: boolean?)
	local now = os.clock()
	if now < (o.nextSay or 0) and not sure then
		return
	end
	local kind = P.Moods[moment]
	if kind and Registry.Remotes then
		o.nextSay = now + P.MoodGap
		Registry.Remotes.Event:FireAllClients("PoliceMove", { Move = "Mood", Model = o.model, Kind = kind, Sure = sure })
	end
end

-- só um Player de verdade recebe aviso (o jogador das conferências é uma tabela)
local function tell(player: any, move: string, model: Model)
	if typeof(player) == "Instance" and player.Parent and Registry.Remotes then
		Registry.Remotes.Event:FireClient(player, "PoliceMove", { Move = move, Model = model })
	end
end

---------------------------------------------------------------------
-- As pessoas e os papéis
---------------------------------------------------------------------

function PoliceActs.Measure(people: { PoliceRules.Person }, now: number)
	local seen = {}
	for _, person in people do
		seen[person.Id] = true
		local t = tracks[person.Id]
		if t == nil or now - t.At > 1 then
			tracks[person.Id] = { X = person.X, Z = person.Z, VX = 0, VZ = 0, At = now }
		elseif now - t.At > 0.05 then
			local dt = now - t.At
			local vx, vz = (person.X - t.X) / dt, (person.Z - t.Z) / dt
			if vx * vx + vz * vz > TOP * TOP then
				vx, vz = 0, 0
			end
			t.X, t.Z, t.VX, t.VZ, t.At = person.X, person.Z, vx, vz, now
		end
	end
	for id in tracks do
		if not seen[id] then
			tracks[id] = nil
			leads[id] = nil
			breath[id] = nil
			thrown[id] = nil
		end
	end
end

-- um golpe por vez: com um policial no ar, ninguém mais bate nela até ela se recompor
function PoliceActs.Truce(id: number, now: number): boolean
	local one = thrown[id]
	return one ~= nil and PoliceMoves.Truce(now, one.At, one.Fly)
end

-- onde a pessoa está e para onde vai, da última medida (a viatura usa: PoliceCar)
function PoliceActs.Track(id: number): Track?
	return tracks[id]
end

-- quem fica com a parte de perto de `key`: quem já estava só troca depois de Keep s, ou se saiu da lista
local function chooseLead(key: any, list: { { Id: string, Dist: number } }, now: number)
	local lead = leads[key]
	local still = false
	for _, item in list do
		still = still or (lead ~= nil and item.Id == lead.Id)
	end
	local best = PoliceMoves.Lead(list, if lead then lead.Id else nil)
	if best and (lead == nil or not still or (best ~= lead.Id and now - lead.At >= C.Keep)) then
		leads[key] = { Id = best, At = now }
	end
end

function PoliceActs.Roles(officers: { [any]: any }, now: number)
	local byTarget: { [number]: { { Id: string, Dist: number } } } = {}
	for _, o in officers do
		if o.shown ~= o.targetId then
			o.shown = o.targetId
			o.model:SetAttribute("Target", o.targetId) -- a tela de quem é perseguido sabe quem vem (ChaseScreen)
		end
		local t = if o.targetId then tracks[o.targetId] else nil
		if t and not o.knocked and not o.slipUntil then
			local list = byTarget[o.targetId]
			if not list then
				list = {}
				byTarget[o.targetId] = list
			end
			local p = o.root.Position
			table.insert(list, { Id = o.id, Dist = math.sqrt((p.X - t.X) ^ 2 + (p.Z - t.Z) ^ 2) })
		end
	end
	for key in leads do
		if type(key) == "number" and not byTarget[key] then
			leads[key] = nil
		end
	end
	for id, list in byTarget do
		chooseLead(id, list, now)
	end
end

---------------------------------------------------------------------
-- O bote
---------------------------------------------------------------------

local function rootOf(player: any): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- ainda dá para pegar? (de pé, sem proteção, à vista e fora de lugar seguro)
local function catchable(player: any): boolean
	local character = player.Character
	local root = rootOf(player)
	if not root or not character.Parent or character:GetAttribute("Knocked") == true then
		return false
	end
	local protected = character:GetAttribute("ProtectedUntil")
	if type(protected) == "number" and Workspace:GetServerTimeNow() < protected then
		return false
	end
	local escape = Registry.Escape
	if escape and (escape.IsHidden(player) or (escape.StateOf(player)) == true) then
		return false
	end
	return not PoliceRules.Safe(root.Position.X, root.Position.Z)
end

local function live(o: any, dive: any): boolean
	return o.dive == dive and not o.knocked and not o.slipUntil and o.model.Parent ~= nil and o.root.Parent ~= nil
end

local function runDive(o: any, dive: any)
	-- o aviso: segue correndo para ela (ou parado, se esperava de braços abertos)
	if dive.still then
		kit.Stand(o)
	end
	local at = os.clock() + D.Warn
	while os.clock() < at do
		if not live(o, dive) then
			return
		end
		local root = rootOf(dive.player)
		if root and not dive.still then
			o.humanoid:MoveTo(root.Position)
		end
		task.wait(0.05)
	end
	if not live(o, dive) or not catchable(dive.player) then
		return -- ela já sumiu, caiu ou chegou: ele nem se joga
	end
	-- o voo: em linha reta para onde ela estaria seguindo em frente desde o aviso
	local from = o.root.Position
	local dx, dz, seconds = PoliceMoves.Launch(from.X, from.Z, dive.aim, os.clock())
	local dir = Vector3.new(dx, 0, dz)
	act(o, "Fly", dive.id, seconds)
	o.humanoid.WalkSpeed = D.Speed
	o.root.CFrame = CFrame.lookAt(from, from + dir)
	if not o.root.Anchored then
		o.root.AssemblyLinearVelocity = dir * D.Speed
	end
	o.humanoid:MoveTo(from + dir * D.Speed * (seconds + 1))
	local close, caught = false, false
	local untilAt = os.clock() + seconds
	repeat
		task.wait()
		if not live(o, dive) then
			return
		end
		local root = rootOf(dive.player)
		if root and catchable(dive.player) then
			local here = o.root.Position
			local miss = PoliceMoves.Miss(here.X, here.Z, dx, dz, root.Position.X, root.Position.Z)
			local what = PoliceMoves.Landed(miss, root.Position.Y - dive.y)
			caught = what == "caught"
			close = close or what == "almost"
		end
	until caught or os.clock() >= untilAt
	-- caiu: em cima dela (levanta logo) ou de cara no chão
	o.dive = nil
	o.fell = dive.id
	local down = if caught then D.Up else D.Down
	act(o, "Down", dive.id, down)
	kit.Slip(o, down)
	if caught then
		Pace.Set(dive.player, D.Trip.Mult, D.Trip.Time)
		tell(dive.player, "Trip", o.model)
		PoliceActs.Say(o, "Caught")
	else
		if close then
			Pace.Set(dive.player, D.Boost.Mult, D.Boost.Time)
			tell(dive.player, "Almost", o.model)
		end
		PoliceActs.Say(o, "Miss")
	end
end

local function tryDive(o: any, player: any, targetRoot: BasePart, t: Track, still: boolean, now: number): boolean
	local id = player.UserId
	local pos = o.root.Position
	if math.abs(targetRoot.Position.Y - pos.Y) > LEVEL then
		return false
	end
	local fly = PoliceMoves.FlyTime(pos.X, pos.Z, if still then 0 else (o.pace or PoliceRules.Speed(o.zone)), t)
	if not PoliceMoves.CanDive(now, o.chaseSince or now, o.diveRest or 0, breath[id] or 0, fly) or not catchable(player) then
		return false
	end
	local ahead = D.Warn + (fly :: number)
	if not kit.Clear(pos, Vector3.new(t.X + t.VX * ahead, pos.Y, t.Z + t.VZ * ahead)) then
		return false -- tem carro, muro ou banca no caminho
	end
	local dive = { player = player, id = id, aim = table.clone(t), y = targetRoot.Position.Y, still = still }
	o.dive = dive
	o.diveRest = now + rng:NextNumber(D.Rest[1], D.Rest[2])
	breath[id] = now + ahead + D.Breath
	thrown[id] = { At = now, Fly = fly :: number }
	act(o, "Ready", id, D.Warn)
	task.spawn(function()
		local ok, err = pcall(runDive, o, dive)
		if not ok then
			warn("[Police] erro no bote de " .. o.id .. ":", err)
		end
		if o.dive == dive then
			o.dive = nil
		end
		if o.dive == nil and (o.act == "Ready" or o.act == "Fly") then
			act(o, nil) -- parou no meio (ela sumiu ou chegou)
		end
	end)
	return true
end

---------------------------------------------------------------------
-- Para onde ele corre
---------------------------------------------------------------------

-- parado, o corpo não vira sozinho: de frente para quem vem
local function face(o: any, at: Vector3)
	local pos = o.root.Position
	local flat = Vector3.new(at.X - pos.X, 0, at.Z - pos.Z)
	if flat.Magnitude > 0.5 and o.root.CFrame.LookVector:Dot(flat.Unit) < 0.94 then
		o.root.CFrame = CFrame.lookAt(pos, pos + flat)
	end
end

function PoliceActs.Goal(o: any, player: any, targetRoot: BasePart, now: number): Vector3?
	local id = player.UserId
	local t = tracks[id]
	if not t then
		return targetRoot.Position
	end
	local pos = o.root.Position
	local lead = leads[id]
	local x, z, how = t.X, t.Z, "direct"
	local maze = Registry.Maze
	if lead and lead.Id ~= o.id and not (maze and maze.Inside(targetRoot.Position)) then -- nos corredores do labirinto não há cerco: os dois correm atrás
		x, z, how = PoliceMoves.Cut(pos.X, pos.Z, t, (o.pace or PoliceRules.Speed(o.zone)), o.zone, if o.n % 2 == 0 then 1 else -1)
	end
	if tryDive(o, player, targetRoot, t, how == "brace", now) then
		return nil
	end
	if how == "brace" then
		act(o, "Brace", id)
		kit.Stand(o)
		face(o, targetRoot.Position)
		PoliceActs.Say(o, "Cut")
		return nil
	end
	act(o, nil)
	PoliceActs.Say(o, if how == "front" then "Cut" else "Chase")
	return if how == "direct" then targetRoot.Position else Vector3.new(x, pos.Y, z)
end

function PoliceActs.Lost(o: any, ask: boolean)
	act(o, nil)
	if ask then
		PoliceActs.Say(o, "Lost", true)
	end
end

function PoliceActs.AlarmSpot(o: any, officers: { [any]: any }, shopId: string, spot: Vector3): Vector3
	local list = {}
	for _, other in officers do
		if other.alarmShop == shopId and not other.knocked and other.targetId == nil then
			table.insert(list, { Id = other.id, Dist = (other.root.Position - spot).Magnitude })
		end
	end
	if #list < 2 then
		leads[shopId] = nil
		return spot
	end
	chooseLead(shopId, list, os.clock())
	local lead = leads[shopId]
	if lead == nil or lead.Id == o.id then
		return spot
	end
	local x, z = PoliceMoves.Wait(spot.X, spot.Z, PoliceRules.ZoneAt(spot.X, spot.Z))
	return Vector3.new(x, spot.Y, z)
end

---------------------------------------------------------------------
-- Desistir, parar e esquecer
---------------------------------------------------------------------

function PoliceActs.Quit(o: any, now: number)
	o.pantUntil = now + P.Pant
	act(o, "Pant", nil, P.Pant)
	o.nextSay = 0
	PoliceActs.Say(o, "Quit")
end

-- ainda bufando? (parado)
function PoliceActs.Resting(o: any, now: number): boolean
	if o.pantUntil == nil then
		return false
	end
	if now < o.pantUntil then
		kit.Stand(o)
		return true
	end
	o.pantUntil = nil
	act(o, nil)
	return false
end

-- larga o que estava fazendo (nocaute, casca de banana, volta ao posto, perdeu o alvo)
function PoliceActs.Stop(o: any)
	o.dive = nil
	o.fell = nil
	o.pantUntil = nil
	act(o, nil)
end

-- a pessoa sumiu (a fumaça, o bueiro) ou saiu do jogo
function PoliceActs.Forget(id: number)
	tracks[id] = nil
	leads[id] = nil
	thrown[id] = nil
end

return PoliceActs
