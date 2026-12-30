--[[
	Newcomer (servidor): o começo de quem é novo (Config.Start; as contas no Shared/StartRules).
	  • O turbo: do primeiro roubo até a primeira entrega ele corre a Config.Start.Speed (StartRules.Speed). Quem escreve a velocidade continua sendo o Economy.applyMovement (e o Main,
	    ao nascer), que perguntam aqui. Na primeira entrega ela volta na hora à da esteira dele, e um aviso conta como correr assim de novo: não por
	    cima da compra da máquina nem da ida ao cofre: só quando ele sai para a rua (StartRules.Tell).
	  • Ele nasce dentro da loja do tutorial, na frente do caixa (Birth): só o primeiro boneco de cada visita, e só até a primeira entrega. Quem reseta, cai do
	    mapa ou volta depois de entregar nasce em casa, como todo mundo.
	  • As notas no caminho da loja até a casa, depois do roubo: este laço confere, pela posição no servidor, por quais ele passou, e paga. Cada uma vale uma vez
	    por save (data.Trail, um bit por nota): sair e voltar não rende de novo. A tela só desenha, lendo o atributo Trail do jogador.
	  • O presente: na primeira entrega a base sobe um nível de graça (Gift). O save muda na hora; a base cresce Config.Start.Gift.Wait segundos depois, com
	    a mesma festa de quem compra.
	    A tela sabe pelos atributos do jogador: Turbo (true enquanto dura) e Trail (as notas que ele já pegou; nil = não há notas no chão).
	  Newcomer.Speed(player, base): number     - a velocidade dele (base = a da esteira)
	  Newcomer.Birth(player): boolean          - o boneco acabou de nascer: põe na loja, se for a hora (false = vai para casa)
	  Newcomer.Again(player): boolean          - o Roblox levou o que nasceu na loja para o ponto da praça (ele faz isso logo depois do CharacterAdded): volta
	                                             para a loja. false = não é ele: o Reset leva para casa
	  Newcomer.FacesStreet(player): boolean    - em casa, nasce virado para a rua? (ainda não entregou: é para lá que ele vai)
	  Newcomer.Gift(player): number?           - a primeira entrega: dá o nível e devolve qual é (nil = já tinha)
	  Newcomer.Rest(player)                    - a primeira entrega: paga as notas que ficaram no chão (uma vez por save) e devolve quanto
	  Newcomer.Step(player)                    - uma conferência deste jogador (o laço chama)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local StartRules = require(ReplicatedStorage.Shared.StartRules)
local GameFolder = script.Parent
local Registry = require(GameFolder.Registry)

local Newcomer = {}

local C = Config.Start

type State = {
	Born: boolean?, -- o primeiro boneco desta visita já nasceu
	Body: Model?, -- o que nasceu na loja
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
	return StartRules.Fresh(dataOf(player))
end

-- em pé na frente do caixa, de cara para ele
local function stand(character: Model, root: BasePart)
	local at, side = StartRules.Born()
	local place = Vector3.new(at.X, C.Born.Floor + Config.Plots.SpawnLift, at.Z)
	character:PivotTo(CFrame.lookAt(place, place + Vector3.new(0, 0, side)))
	root.AssemblyLinearVelocity = Vector3.zero
	root.AssemblyAngularVelocity = Vector3.zero
end

function Newcomer.Birth(player: Player): boolean
	local state = stateOf(player)
	local first = not state.Born
	state.Born = true
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (first and StartRules.Fresh(dataOf(player)) and character and root and root:IsA("BasePart")) then
		return false
	end
	state.Body = character
	stand(character, root)
	return true
end

function Newcomer.Again(player: Player): boolean
	local state = states[player]
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (state and character and state.Body == character and root and root:IsA("BasePart") and StartRules.Fresh(dataOf(player))) then
		return false
	end
	stand(character, root)
	return true
end

function Newcomer.Gift(player: Player): number?
	local data = dataOf(player)
	if not StartRules.Gift(data) then
		return nil
	end
	local level = Registry.Economy.Grant(player, C.Gift.Wait)
	return level
end

function Newcomer.Rest(player: Player): number
	local data = dataOf(player)
	local money = if data then StartRules.Rest(data.Trail) else 0
	if money > 0 then
		data.Trail = StartRules.Full() -- antes de pagar: nunca duas vezes
		Registry.Economy.AddWallet(player, money)
	end
	return money
end

-- as notas do terreno dele: saem do ponto em que ele nasce, na loja, e vão até a porta de casa
local function trailOf(player: Player, state: State): { StartRules.Point }?
	local plot = Registry.Plots and Registry.Plots.Of(player)
	if not plot then
		return nil
	end
	if state.Plot ~= plot or not state.Trail then
		local anchors = plot:FindFirstChild("Anchors")
		local spawn = anchors and anchors:FindFirstChild("Spawn")
		if not (spawn and spawn:IsA("Attachment")) then
			return nil
		end
		local at = spawn.WorldPosition
		state.Plot, state.Trail = plot, StartRules.Trail((StartRules.Born()), { X = at.X, Z = at.Z })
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
	if StartRules.Homeward(data) then
		if not state.Fast then -- roubou agora: a corrida para casa é no turbo
			state.Fast = true
			player:SetAttribute("Turbo", true)
			Registry.Economy.RefreshSpeed(player)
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
	-- do roubo do caixa até a entrega; daí em diante a tela recolhe o que sobrou
	local shown = if StartRules.Homeward(data) then tonumber(data.Trail) or 0 else nil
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
