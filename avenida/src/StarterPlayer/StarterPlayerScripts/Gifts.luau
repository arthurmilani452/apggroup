--[[
	Gifts (ModuleScript em StarterPlayer > StarterPlayerScripts): os doze presentes por tempo de jogo na tela de quem joga. O servidor (Game/Gifts) manda
	a hora em que o dia dele começou; daí em diante o tempo anda aqui: o botão da lateral conta o próximo e pula quando um fica pronto. Tocou no PEGAR: o
	pedido vai ao servidor, que confere e paga; o painel sai da frente e o pombo-correio traz a embalagem (GiftScene). Sem lugar ou sem calma para a
	cena, a embalagem estoura no próprio painel. Conta também, uma vez, que os presentes existem, e o que ficou de ontem.
	  Gifts.Start({ Host, Order, Gallery })   Host = a coluna dos avisos; Order() = o próximo lugar nela; Gallery() abre os visuais do cachorro
	  Gifts.SetSnapshot(snapshot)             guarda State.Gifts (só existe depois do tutorial) e State.Looks
	  Gifts.On("GiftLate", { items })         o que ficou pronto ontem e entrou sozinho
	  Gifts.Open()                            a tela dos presentes (o botão da lateral)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Locale = require(Shared:WaitForChild("Locale"))
local NatalScreenRules = require(Shared:WaitForChild("NatalScreenRules"))
local Rules = require(Shared:WaitForChild("GiftScreenRules"))
local GiftPanel = require(script.Parent:WaitForChild("GiftPanel"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local MissionBoard = require(script.Parent:WaitForChild("MissionBoard"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local UISound = require(script.Parent:WaitForChild("UISound"))
-- a cena do pombo é enfeite: se ela falhar ao carregar, os presentes seguem, todos abrindo ali mesmo no armário
local sceneLoaded, GiftScene = pcall(function()
	return require(script.Parent:WaitForChild("GiftScene", 5)) :: any
end)
if not sceneLoaded then
	warn("[Gifts] GiftScene falhou ao carregar:", GiftScene)
	GiftScene = { Play = function()
		return false
	end }
end

local Gifts = {}

local TICK = 0.25 -- (s) entre as voltas do relógio
local CONFETTI = 45

local options: any = nil
local state: any = nil -- State.Gifts
local looks: any = nil -- State.Looks
local ready = -1 -- quantos esperavam na volta anterior; -1 = ainda não olhou
local queue: { any } = {} -- os avisos esperando a vez: { Kind, Data }
local asking: number? = nil -- o presente do pedido que está no ar
local line: { number } = {} -- os que a pessoa tocou enquanto isso: vão em seguida, na ordem

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function party()
	UISound.Play("UiBuy")
	local gui = options and options.Host:FindFirstAncestorOfClass("ScreenGui")
	if gui then
		Juice.Confetti(gui, CONFETTI)
	end
end

local function notice(entry: any)
	local card: any
	if entry.Kind == "GiftLate" then
		card = { Icon = "pombo_correio", Title = Locale.T("GIFTS_LATE"), Text = Locale.T("GIFTS_LATE_SUB"), Items = NatalScreenRules.Items(entry.Data.items), Press = Gifts.Open }
		party()
	else
		card = { Icon = "pombo_correio", Title = Locale.T("GIFTS_NEWS"), Text = Locale.T("GIFTS_NEWS_SUB"), Press = Gifts.Open }
		UISound.Play("GiftPru")
	end
	MissionBoard.Notice(options.Host, options.Order(), card)
end

-- uma volta do relógio: o botão, a tela aberta e os avisos (um por vez, com a tela livre)
local function tick()
	local button = Rules.Button(state, now())
	Hud.Gifts(button)
	if button then
		if ready >= 0 and button.Ready > ready then
			UISound.Play("GiftPru") -- o pombo chama: ficou pronto agora
		end
		ready = button.Ready
	end
	GiftPanel.Tick()
	if #queue > 0 and ScreenTurn.Free(options.Host) then
		notice(table.remove(queue, 1))
	end
end

function Gifts.SetSnapshot(snapshot: any)
	local before = state
	state = if type(snapshot) == "table" then snapshot.Gifts else nil
	looks = if type(snapshot) == "table" then snapshot.Looks else nil
	if Rules.First(before, state) then
		table.insert(queue, { Kind = "GiftNews" })
	end
	if state then
		GiftPanel.Update(state, looks)
	end
end

function Gifts.On(kind: string, data: any)
	if type(data) == "table" then
		table.insert(queue, { Kind = kind, Data = data })
	end
end

-- o pedido. Um por vez: o segundo toque no mesmo PEGAR não vai ao servidor, e o toque em outro espera a vez dele
local function take(k: number)
	if asking then
		if k ~= asking and not table.find(line, k) then
			table.insert(line, k)
		end
		return
	end
	asking = k
	task.spawn(function()
		local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Gifts", 20) :: any
		local called, ok, got = pcall(function()
			return remote:InvokeServer(k)
		end)
		asking = nil
		if not called or ok ~= true or type(got) ~= "table" then
			table.clear(line)
			if got ~= "LATE" then -- (virou o dia: ele já entrou sozinho, e o pombo avisa)
				PanelKit.Toast("MISSION_LATER", "bad")
			end
			return
		end
		if state then
			state.Got = bit32.bor(state.Got, bit32.lshift(1, k - 1)) -- o State confirma logo depois
		end
		local items = NatalScreenRules.Items(got.items)
		local function told()
			PanelKit.Toast("MISSION_GOT", "good", { what = PrizeWords.Line(items) })
		end
		local shown = false
		if Rules.Flies(state, k, now()) then
			local played, answer = pcall(GiftScene.Play, k, got.items, told)
			if not played then
				warn("[Gifts] a cena falhou:", answer)
			end
			shown = played and answer == true
		end
		if shown then
			table.clear(line) -- o pombo está chegando: a tela sai da frente, e os outros esperam no armário
			GiftPanel.Close()
			return
		end
		GiftPanel.Opened(k, items)
		party()
		told()
		if #line > 0 then
			take(table.remove(line, 1) :: number)
		end
	end)
end

function Gifts.Open()
	if state then
		GiftPanel.Open({ State = state, Looks = looks, Take = take, Gallery = options.Gallery })
	end
end

function Gifts.Start(opts: any)
	options = opts
	Hud.OnGifts = Gifts.Open
	task.spawn(function()
		while true do
			local ok, err = pcall(tick)
			if not ok then
				warn("[Gifts]", err)
			end
			task.wait(TICK)
		end
	end)
end

return Gifts
