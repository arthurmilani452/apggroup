--[[
	NoteRain (servidor): a chuva de notas (Config.NoteRain; as contas no Shared/NoteRules). Cada um vê e pega as SUAS notas no chão: este laço
	confere, pela posição no servidor, por quais ele passou, e paga cada uma uma vez. Serve a qualquer evento: o carro-forte (Game/Armored) e os
	outros chamam o Drop e não precisam cuidar de mais nada.
	  NoteRain.Drop(player, spec): number?  - solta uma chuva para ele; devolve o número dela (nil = não deu). spec =
	      Points  = { { X, Z } }  onde cada uma cai, até Config.NoteRain.Most (o NoteRules.Spread espalha em volta de um ponto)
	      Values  = { number }    quanto vale cada uma, na mesma ordem (o NoteRules.Split reparte um total)
	      Kind    = "Rob" | nil   passa pelo dinheiro a mais (Game/Bonus)? A nota já cai valendo o que vai pagar
	      Gold    = number?       as últimas tantas são douradas
	      From    = Vector3?      saem voando daqui; sem ele, caem do céu
	      Seconds = number?       quanto tempo ficam no chão
	      Floor   = number?       a altura do chão, para não pagar quem está muito acima
	      Keep    = true?         entra mesmo com Config.NoteRain.Drops abertas
	      Look    = "Coin" | nil  moedas do porquinho em vez de notas (a senha do dia); só muda o desenho
	      Got     = (amount, left) -> ()?   a cada nota paga: quanto e quantas faltam
	  NoteRain.Clear(player, id?)           - recolhe uma (ou todas), sem pagar
	  NoteRain.Step(player, now)            - uma conferência deste jogador (o laço chama)
	A tela sabe por dois avisos do Event: "NotesDrop" (a chuva) e "NotesGot" { Id, Mask, Over } (as que o servidor pagou; Over = recolhida).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local NoteRules = require(ReplicatedStorage.Shared.NoteRules)
local GameFolder = script.Parent
local Registry = require(GameFolder.Registry)

local NoteRain = {}

local C = Config.NoteRain

type Drop = {
	Id: number, Points: { NoteRules.Point }, Values: { number }, Mask: number, At: number, Seconds: number, Sky: boolean, Floor: number,
	Got: ((number, number) -> ())?,
}
local drops: { [Player]: { Drop } } = {}
local lasts: { [Player]: Vector3 } = {} -- onde cada um estava na última conferência
local nextId = 0

function NoteRain.Drop(player: Player, spec: any): number?
	local list = drops[player] or {}
	local count = math.min(#spec.Points, #spec.Values, C.Most)
	if count == 0 or not player.Parent or (#list >= C.Drops and not spec.Keep) then
		return nil
	end
	nextId += 1
	local values = {}
	local profile = Registry.Data and Registry.Data.Get(player)
	local times = LevelRules.Loot(LevelRules.Level(profile and profile.Data)) -- o que vem da rua cresce com a base dele
	for i = 1, count do
		values[i] = if spec.Kind == "Rob" then math.floor(spec.Values[i] * times + 0.5) else spec.Values[i]
		values[i] = if spec.Kind and Registry.Bonus then Registry.Bonus.Pay(player, spec.Kind, values[i]) else values[i]
	end
	local drop: Drop = {
		Id = nextId, Points = table.move(spec.Points, 1, count, 1, {}), Values = values, Mask = 0, At = Workspace:GetServerTimeNow(),
		Seconds = spec.Seconds or C.Seconds, Sky = spec.From == nil, Floor = spec.Floor or 0, Got = spec.Got,
	}
	table.insert(list, drop)
	drops[player] = list
	Registry.Remotes.Event:FireClient(player, "NotesDrop", {
		Id = drop.Id, Points = drop.Points, Values = values, Gold = spec.Gold or 0, From = spec.From, At = drop.At, Seconds = drop.Seconds, Floor = drop.Floor,
		Look = spec.Look,
	})
	return drop.Id
end

function NoteRain.Clear(player: Player, id: number?)
	local list = drops[player] or {}
	for k = #list, 1, -1 do
		if id == nil or list[k].Id == id then
			Registry.Remotes.Event:FireClient(player, "NotesGot", { Id = list[k].Id, Mask = list[k].Mask, Over = true })
			table.remove(list, k)
		end
	end
	if #list == 0 then
		drops[player], lasts[player] = nil, nil
	end
end

local function pay(player: Player, drop: Drop, i: number)
	drop.Mask = NoteRules.Add(drop.Mask, i) -- a marca vem antes do dinheiro: um erro no meio nunca paga duas vezes
	local amount = drop.Values[i]
	Registry.Economy.AddWallet(player, amount)
	if Registry.Ranking then
		local ok, why = pcall(Registry.Ranking.Earned, player, amount)
		if not ok then
			warn("[NoteRain] Ranking.Earned falhou:", why)
		end
	end
	if drop.Got then
		local ok, why = pcall(drop.Got, amount, NoteRules.Left(drop.Mask, #drop.Points))
		if not ok then
			warn("[NoteRain] Got falhou:", why)
		end
	end
end

function NoteRain.Step(player: Player, now: number)
	local list = drops[player]
	if not list then
		return
	end
	for k = #list, 1, -1 do
		if now - list[k].At > list[k].Seconds + 0.5 or NoteRules.Left(list[k].Mask, #list[k].Points) == 0 then
			table.remove(list, k)
		end
	end
	if #list == 0 then
		drops[player], lasts[player] = nil, nil
		return
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (character and root and root:IsA("BasePart")) or character:GetAttribute("Knocked") == true then
		lasts[player] = nil
		return
	end
	local at, last = root.Position, lasts[player]
	lasts[player] = at
	if not last or (at - last).Magnitude > C.Jump then
		last = at -- nasceu agora ou foi levado de um lugar a outro: só vale onde ele está
	end
	local here, before = { X = at.X, Z = at.Z }, { X = (last :: Vector3).X, Z = (last :: Vector3).Z }
	for _, drop in table.clone(list) do
		if at.Y - drop.Floor > C.High then
			continue
		end
		local got = NoteRules.Sweep(drop.Points, drop.Mask, before, here, C.Reach + C.Slack, now - drop.At, drop.Sky)
		for _, i in got do
			pay(player, drop, i)
		end
		if #got > 0 then
			Registry.Remotes.Event:FireClient(player, "NotesGot", { Id = drop.Id, Mask = drop.Mask })
		end
	end
end

function NoteRain.OnPlayerRemoving(player: Player)
	drops[player], lasts[player] = nil, nil
end

function NoteRain.Init()
	task.spawn(function()
		while true do
			task.wait(C.Check)
			if next(drops) == nil then
				continue
			end
			local now = Workspace:GetServerTimeNow()
			for _, player in Players:GetPlayers() do
				local ok, err = pcall(NoteRain.Step, player, now)
				if not ok then
					warn("[NoteRain]", err)
				end
			end
		end
	end)
end

return NoteRain
