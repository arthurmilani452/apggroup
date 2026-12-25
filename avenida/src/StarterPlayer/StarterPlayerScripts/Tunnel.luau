--[[
	Tunnel (ModuleScript em StarterPlayer > StarterPlayerScripts): o túnel da casa na tela (Config.Tunnel). Liga as partes (o alçapão vivo, o mapa das
	linhas e a cena da viagem), leva os pedidos ao servidor e dá os avisos. Quem cobra, cava e leva é o servidor (Game/Tunnel): aqui só se mostra.
	  Tunnel.Start(news)              news(sim): tem parada pronta que a pessoa ainda não viu (o "!" do botão Base)
	  Tunnel.SetSnapshot(snapshot)    cada State (Tunnel: as paradas, a obra, a espera do carrinho e os segundos que cada parada poupa)
	  Tunnel.On(tipo, aviso)          os avisos "TunnelRide" e "TunnelEnd" do servidor
	  Tunnel.NightNote(outra?) -> ((parent, y, altura) -> ())?   a linha da parada pronta no cartão da volta (nil = nenhuma). `outra` é a da mala
	                                  destrancada (Malas.NightNote): quando as duas chegam juntas, uma linha só conta as duas
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local NightRules = require(Shared:WaitForChild("NightRules"))
local Rules = require(Shared:WaitForChild("TunnelRules"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local TunnelHole = require(script.Parent:WaitForChild("TunnelHole"))
local TunnelMap = require(script.Parent:WaitForChild("TunnelMap"))
local TunnelRide = require(script.Parent:WaitForChild("TunnelRide"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local Tunnel = {}

local C = Config.Tunnel
local LEAVE = C.Prompt + 5 -- a esta distância do alçapão o mapa se fecha
local LATE = 1 -- a tela só chama de pronta um segundo depois: o relógio dela pode estar um tico adiantado
local player = Players.LocalPlayer
local latest: any = nil
local told: number? = nil -- a parada pronta de que a pessoa já sabe
local started = false

type Note = (Instance, number, number) -> ()

-- a parada que ficou pronta e ela ainda não foi ver. De ficha limpa ela volta para a barraca, onde não há alçapão: o aviso espera a casa de tijolo
local function news(): number?
	if (tonumber(latest and latest.House) or 0) < C.House then
		return nil
	end
	return Rules.News(Rules.Clean(latest and latest.Tunnel), Workspace:GetServerTimeNow() - LATE)
end

local function nameOf(stop: number): string
	return Locale.T("TUNNEL_STOP_" .. stop)
end

-- pede ao servidor: (deu certo?, a resposta ou o motivo)
local function ask(what: string, stop: number?): (boolean, any)
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Tunnel", 20) :: any
	local reached, ok, answer = pcall(function()
		return remote:InvokeServer(what, stop)
	end)
	return reached and ok == true, answer
end

local function deny(why: any)
	UISound.Play("UiDeny")
	local wait_ = latest and latest.Tunnel and tonumber(latest.Tunnel.Wait) or C.Rest
	PanelKit.Toast(if type(why) == "string" then why else "TUNNEL_NOT_NOW", "bad", { s = math.max(1, math.ceil(wait_)) })
end

local function dig(stop: number): boolean
	local ok, answer = ask("Dig", stop)
	if ok then
		UISound.Play("UiBuy")
		PanelKit.Toast("TUNNEL_STARTED", "good", { time = Rules.Span(C.Stops[stop].Time) })
	else
		deny(answer)
	end
	return ok
end

local function ride(stop: number)
	local ok, why = ask("Ride", stop)
	if not ok then
		TunnelRide.Forget()
		deny(why)
	end
end

function Tunnel.SetSnapshot(snapshot: any)
	latest = snapshot
	TunnelMap.Update(snapshot)
end

function Tunnel.On(kind: string, notice: any)
	if kind == "TunnelRide" then
		TunnelRide.On(notice)
	elseif kind == "TunnelEnd" then
		TunnelRide.Ended(notice)
	end
end

function Tunnel.NightNote(other: (() -> Note?)?): Note?
	local bag, stop = if other then other() else nil, news()
	if not stop then
		return bag
	end
	told = stop
	local function tatu(parent: Instance, tall: number, at: UDim2, tilt: number)
		local name = if (AssetIds.tunel or "") ~= "" then "Tunel" else "DoutorTatu" -- o ícone do túnel, quando ele for enviado
		MalaModel.Picture(parent, name, { AnchorPoint = Vector2.new(0.5, 0.5), Position = at, Size = UDim2.fromOffset(tall * 1.5, tall * 1.5), Rotation = tilt, ZIndex = 6 })
	end
	return function(parent: Instance, y: number, tall: number)
		if bag then -- a mala do Zé e o túnel na mesma volta: o Doutor Tatu entra na linha dela
			bag(parent, y, tall)
			local plate = parent:FindFirstChild("MalaNote")
			local text = plate and plate:FindFirstChild("MalaText")
			if plate and text and text:IsA("TextLabel") then
				text.Text = Locale.T("TUNNEL_READY_BOTH")
				text.Size -= UDim2.fromOffset(tall * 1.4, 0)
				tatu(plate, tall, UDim2.new(1, -tall * 0.8, 0.5, -4), 6)
				return
			end
		end
		local plate = PanelKit.Plate(parent, "TunnelNote", MalaModel.Color(Rules.Color[stop]), { Position = UDim2.fromOffset(0, y), Size = UDim2.new(1, 0, 0, tall), Radius = 16, ZIndex = 4 })
		tatu(plate, tall, UDim2.new(0, tall * 0.8, 0.5, -4), -6)
		UI.label({
			Name = "TunnelText", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, tall * 1.55, 0.5, 0), Size = UDim2.new(1, -tall * 1.55 - 16, 0, tall * 0.58), Text = Locale.T("TUNNEL_READY", { name = nameOf(stop) }), Font = UI.TitleFont,
			StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 6, Parent = plate,
		})
	end
end

-- o mapa das linhas; ele se fecha sozinho quando a pessoa sai de perto do alçapão
local function show(point: BasePart)
	if TunnelMap.Shown() then
		return
	end
	local fresh = news()
	if fresh then
		told = fresh
		task.spawn(ask, "Seen") -- inaugurada: o "!" da Base apaga no próximo State
	end
	TunnelRide.Prepare()
	TunnelMap.Open(latest, {
		Ride = ride, Dig = dig,
		Closed = function(leaving: boolean)
			if not leaving then
				TunnelRide.Forget()
			end
		end,
	}, fresh)
	task.spawn(function()
		while TunnelMap.Shown() do
			local root = PanelKit.RootPart()
			if not root or not point:IsDescendantOf(Workspace) or (root.Position - point.Position).Magnitude > LEAVE then
				TunnelMap.Close()
				return
			end
			task.wait(0.3)
		end
	end)
end

function Tunnel.Start(bell: (boolean) -> ())
	if started or not Config.Home.On then
		return
	end
	started = true
	ScreenTurn.Start()
	TunnelHole.Start()
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		local point = prompt.Parent
		if who == player and prompt:GetAttribute("ObjectKey") == "TUNNEL_HATCH" and point and point:IsA("BasePart") then
			show(point)
		end
	end)
	local lit = false
	while true do -- a obra que acaba com a pessoa no jogo ou na volta dela
		local stop = news()
		if lit ~= (stop ~= nil) then
			lit = stop ~= nil
			bell(lit)
		end
		local night = latest and latest.Night -- com o cartão do cofre da noite na fila, é ele que conta (NightNote)
		if stop and stop ~= told and not (type(night) == "table" and NightRules.Take(night) > 0) and ScreenTurn.Free() then
			told = stop
			if player:GetAttribute("HomeIn") == nil then -- dentro de casa ela vê a festa do Doutor Tatu na tampa
				PanelKit.Toast("TUNNEL_READY", "good", { name = nameOf(stop) })
			end
		end
		task.wait(1)
	end
end

return Tunnel
