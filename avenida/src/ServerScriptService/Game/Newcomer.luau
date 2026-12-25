--[[
	Newcomer (servidor): o começo de quem é novo (Config.Start; as contas no Shared/StartRules).
	  • O turbo: até a primeira entrega ele corre a Config.Start.Speed. Quem escreve a velocidade continua sendo o Economy.applyMovement (e o Main,
	    ao nascer), que perguntam aqui. Na primeira entrega ela volta na hora à da esteira dele, e um aviso conta como correr assim de novo: não por
	    cima da compra da máquina nem da ida ao cofre: só quando ele sai para a rua (StartRules.Tell).
	  • As notas no caminho até a loja do tutorial: este laço confere, pela posição no servidor, por quais ele passou, e paga. Cada uma vale uma vez
	    por save (data.Trail, um bit por nota): sair e voltar não rende de novo. A tela só desenha, lendo o atributo Trail do jogador.
	  • Ele nasce virado para a rua, de frente para as notas (o Plots.TeleportHome pergunta).
	    A tela sabe pelos atributos do jogador: Turbo (true enquanto dura) e Trail (as notas que ele já pegou; nil = não há notas no chão).
	  Newcomer.Speed(player, base): number     - a velocidade dele (base = a da esteira)
	  Newcomer.FacesStreet(player): boolean    - nasce virado para a rua?
	  Newcomer.Step(player)                    - uma conferência deste jogador (o laço chama)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local HeistBook = require(ReplicatedStorage.Shared.HeistBook)
local StartRules = require(ReplicatedStorage.Shared.StartRules)
local GameFolder = script.Parent
local Registry = require(GameFolder.Registry)

local Newcomer = {}

local C = Config.Start

type State = {
	Fast: boolean?, -- está com o turbo
	Ended: number?, -- quando ele acabou (os.clock), até o aviso sair
	Last: Vector3?, -- onde estava na última conferência
	Plot: Instance?, -- o terreno das notas guardadas
	Trail: { StartRules.Point }?,
}
local states: { [Player]: State } = {}

local function dataOf(player: Player): any
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

local function stateOf(player: Player): State
	local state = states[player]
	if not state then
		state = {}
		states[player] = state
	end
	return state
end

function Newcomer.Speed(player: Player, base: number): number
	return StartRules.Speed(base, dataOf(player))
end

function Newcomer.FacesStreet(player: Player): boolean
	return StartRules.Street(dataOf(player))
end

-- as notas do terreno dele: saem do ponto em que ele nasce
local function trailOf(player: Player, state: State): { StartRules.Point }?
	local plot = Registry.Plots and Registry.Plots.Of(player)
	if not plot then
		return nil
	end
	if state.Plot ~= plot or not state.Trail then
		local anchors = plot:FindFirstChild("Anchors")
		local spawn = anchors and anchors:FindFirstChild("Spawn")
		local shop = HeistBook.Find(Config.Tutorial.TargetShop)
		if not (spawn and spawn:IsA("Attachment") and shop) then
			return nil
		end
		local at = spawn.WorldPosition
		state.Plot, state.Trail = plot, StartRules.Trail({ X = at.X, Z = at.Z }, shop.At)
	end
	return state.Trail
end

local function pick(player: Player, state: State, data: any)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (character and root and root:IsA("BasePart")) or character:GetAttribute("Knocked") == true then
		state.Last = nil
		return
	end
	local trail = trailOf(player, state)
	if not trail then
		return
	end
	local at, last = root.Position, state.Last
	state.Last = at
	if not last or (at - last).Magnitude > C.Jump then
		last = at -- nasceu agora ou foi levado de um lugar a outro: só vale onde ele está
	end
	local here, before = { X = at.X, Z = at.Z }, { X = (last :: Vector3).X, Z = (last :: Vector3).Z }
	for _, i in StartRules.Sweep(trail, data.Trail, before, here, C.Reach + C.Slack) do
		data.Trail = StartRules.Add(data.Trail, i)
		Registry.Economy.AddWallet(player, C.Value)
	end
end

function Newcomer.Step(player: Player)
	local data = dataOf(player)
	if not data then
		return
	end
	local state = stateOf(player)
	if StartRules.Fresh(data) then
		if not state.Fast then
			state.Fast = true
			player:SetAttribute("Turbo", true)
		end
	elseif state.Fast then
		-- a primeira entrega: a velocidade volta à da esteira; o aviso espera a hora dele
		state.Fast, state.Ended = false, os.clock()
		player:SetAttribute("Turbo", nil)
		Registry.Economy.RefreshSpeed(player)
	end
	local ended = state.Ended
	if ended then
		local plot = Registry.Plots and Registry.Plots.Of(player)
		if StartRules.Tell(os.clock() - ended, tonumber(data.Tutorial) or 0, plot ~= nil and not Registry.Plots.IsInside(player, plot)) then
			state.Ended = nil
			if player.Parent and Registry.Remotes then
				Registry.Remotes.NotifyPlayer(player, "START_TURBO_END", {}, "info")
			end
		end
	end
	if StartRules.Notes(data) then
		pick(player, state, data)
	end
	-- até ele roubar o caixa; daí em diante a tela recolhe o que sobrou
	local shown = if StartRules.Street(data) then tonumber(data.Trail) or 0 else nil
	if player:GetAttribute("Trail") ~= shown then
		player:SetAttribute("Trail", shown)
	end
end

function Newcomer.OnPlayerRemoving(player: Player)
	states[player] = nil
end

function Newcomer.Init()
	task.spawn(function()
		while true do
			task.wait(C.Check)
			for _, player in Players:GetPlayers() do
				local ok, err = pcall(Newcomer.Step, player)
				if not ok then
					warn("[Newcomer]", err)
				end
			end
		end
	end)
end

return Newcomer
