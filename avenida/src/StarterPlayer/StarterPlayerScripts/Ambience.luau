--[[
	Ambience (ModuleScript em StarterPlayer > StarterPlayerScripts): o som de fundo de cada lugar (Task 23), só na tela de cada jogador:
	chafariz na praça, rua tranquila no Bairro, mar e gaivotas na Praia, vento no Deserto, música eletrônica baixa na Cidade Neon e
	passarinhos no Bairro Nobre (no Natal, a praça toca o som do Bairro: a árvore está no lugar do chafariz). Puro enfeite: o servidor nem sabe.
	  • Ambience.Start()   liga o laço (o ClientMain chama, num pcall)
	  • Ambience.Room(casa?)  dentro de casa (HomeInside): { Id, Volume (vezes o de sempre), Speed, Muffle = { agudos, médios } em dB } toca no lugar
	                          do som da zona, abafado pela parede; nil devolve o da zona, limpo
	Como funciona:
	  - a zona vem do ZoneLight.Current() (olhada a cada Config.Lighting.ZoneCheck s); a conta zona -> som é do Shared/AmbienceRules
	    (Config.Ambience.Zones e o ID som_<nome> do Shared/AssetIds). Zona sem som (em obra) ou som ainda sem ID = silêncio;
	  - dois Sound em laço (Looped) no SoundService, sem posição (tocam igual em todo canto da zona): na troca, o som novo sobe de 0 a
	    Config.Ambience.Volume em Config.Ambience.Fade s enquanto o velho desce a 0 e para. Se o jogador volta antes do fim da troca, o
	    som que estava sumindo sobe de novo de onde estava (não recomeça);
	  - o botão "Som de fundo" dos Ajustes (atributo AmbienceOff do jogador, só na sessão, como o LowGfx) desce tudo a 0 em Fade s e para;
	    religado, o som da zona volta em Fade s. Os efeitos (FX.Sound, o Boing do trampolim) não passam por aqui: o botão não mexe neles;
	  - um erro no laço avisa uma vez por sequência e tenta de novo na volta seguinte; se alguém apagar os Sound, eles nascem de novo.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local AmbienceRules = require(Shared:WaitForChild("AmbienceRules"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local Ambience = {}

local A = Config.Ambience
local player = Players.LocalPlayer
local CHECK_EVERY = Config.Lighting.ZoneCheck -- de quanto em quanto tempo olha a zona (s)

type Slot = { Sound: Sound?, Tween: Tween?, Name: string }
local slots: { Slot } = { { Name = "AmbienceA" }, { Name = "AmbienceB" } }
local started = false
type Room = { Id: string, Volume: number, Speed: number, Muffle: { number } }
local room: Room? = nil
local lastId: string? = nil -- o som que o último apply pediu ("" = silêncio)
local lastVolume: number? = nil

local function isOff(): boolean
	return player:GetAttribute("AmbienceOff") == true
end

-- o Sound do lugar (nasce de novo se alguém apagou)
local function soundOf(slot: Slot): Sound
	local s = slot.Sound
	if s and s.Parent == SoundService then
		return s
	end
	if s then
		s:Destroy()
	end
	s = Instance.new("Sound")
	s.Name = slot.Name
	s.Looped = true
	s.Volume = 0
	s.Parent = SoundService
	slot.Sound = s
	slot.Tween = nil
	return s
end

-- leva o volume do lugar a `volume` em Fade s; chegando a 0, para
local function fadeTo(slot: Slot, volume: number)
	local s = soundOf(slot)
	if slot.Tween then
		slot.Tween:Cancel()
		slot.Tween = nil
	end
	if volume <= 0 and not s.IsPlaying then
		s.Volume = 0
		return
	end
	local tw = TweenService:Create(s, TweenInfo.new(A.Fade, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Volume = volume })
	slot.Tween = tw
	tw.Completed:Connect(function(state: Enum.PlaybackState)
		if state == Enum.PlaybackState.Completed and slot.Tween == tw then
			slot.Tween = nil
			if volume <= 0 then
				s:Stop()
			end
		end
	end)
	tw:Play()
end

-- toca `id` a `volume` (o outro lugar some); "" ou volume 0 = silêncio
local function apply(id: string, volume: number)
	if id == "" or volume <= 0 then
		for _, slot in slots do
			fadeTo(slot, 0)
		end
		return
	end
	-- o som já está num dos lugares (tocando ou sumindo): sobe de novo de onde está
	local keep: Slot? = nil
	for _, slot in slots do
		if soundOf(slot).SoundId == id then
			keep = slot
		end
	end
	if not keep then
		-- o lugar mais baixo (o que está sumindo, ou parado) recebe o som novo, do começo
		local a, b = soundOf(slots[1]), soundOf(slots[2])
		local slot = if a.Volume <= b.Volume then slots[1] else slots[2]
		local s = soundOf(slot)
		if slot.Tween then
			slot.Tween:Cancel()
			slot.Tween = nil
		end
		s:Stop()
		s.Volume = 0
		s.SoundId = id
		s.PlaybackSpeed = 1
		keep = slot
	end
	local chosen = keep :: Slot
	local s = soundOf(chosen)
	if not s.IsPlaying then
		s:Play()
	end
	fadeTo(chosen, volume)
	for _, slot in slots do
		if slot ~= chosen then
			fadeTo(slot, 0)
		end
	end
end

-- a parede come os agudos: um equalizador em cada som de fundo enquanto a pessoa está em casa
local function muffle()
	for _, slot in slots do
		local s = slot.Sound
		if s and s.Parent then
			local wall = s:FindFirstChild("Wall") :: EqualizerSoundEffect?
			if room then
				if not wall then
					wall = Instance.new("EqualizerSoundEffect")
					wall.Name = "Wall"
					wall.LowGain = 0
					wall.Parent = s
				end
				wall.HighGain, wall.MidGain = room.Muffle[1], room.Muffle[2]
				s.PlaybackSpeed = if s.SoundId == room.Id then room.Speed else 1
			else
				if wall then
					wall:Destroy()
				end
				s.PlaybackSpeed = 1
			end
		end
	end
end

-- confere a zona e o botão; só mexe quando um dos dois muda
local function step()
	local id = if room then room.Id else AmbienceRules.SoundId(Config, AssetIds, ZoneLight.Current(), Workspace:GetAttribute("Natal") == true, Workspace:GetAttribute("Plaza"))
	local volume = AmbienceRules.Volume(Config, isOff()) * (if room then room.Volume else 1)
	for _, slot in slots do
		local s = slot.Sound
		if not (s and s.Parent == SoundService) then
			lastId = nil -- ainda não montou, ou alguém apagou o Sound: o apply monta de novo e toca o som da zona
		end
	end
	if id == lastId and volume == lastVolume then
		return
	end
	lastId, lastVolume = id, volume
	apply(id, volume)
	muffle()
end

function Ambience.Room(at: Room?)
	room = at
	if started then
		local ok, err = pcall(function()
			step()
			muffle() -- o mesmo som da zona, agora abafado (ou o contrário)
		end)
		if not ok then
			warn("[Ambience]", err)
		end
	end
end

function Ambience.Start()
	if started then
		return
	end
	started = true
	player:GetAttributeChangedSignal("AmbienceOff"):Connect(function()
		local ok, err = pcall(step)
		if not ok then
			warn("[Ambience]", err)
		end
	end)
	task.spawn(function()
		local failing = false
		while true do
			local ok, err = pcall(step)
			if not ok then
				if not failing then
					warn("[Ambience]", err)
				end
				lastId, lastVolume = nil, nil -- tenta tudo de novo na próxima volta
			end
			failing = not ok
			task.wait(CHECK_EVERY)
		end
	end)
end

return Ambience
