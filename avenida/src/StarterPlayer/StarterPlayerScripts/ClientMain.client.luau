--[[
	ClientMain (LocalScript em StarterPlayer > StarterPlayerScripts)
	Liga a tela do jogador: HUD, avisos curtos (Notify), entrega do malote (Event "Delivered") e os prompts.
	A tela só mostra e pede; quem decide é sempre o servidor. Textos pelo Locale (PT/EN).
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local TextChatService = game:GetService("TextChatService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
Remotes:WaitForChild("FirstRob"):FireServer("Loaded") -- o jogo chegou inteiro: só para a conta de quanto a pessoa espera (Game/Analytics)

local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PromptFilter = require(script.Parent:WaitForChild("PromptFilter"))
local WeaponBar = require(script.Parent:WaitForChild("WeaponBar"))
local AttackInput = require(script.Parent:WaitForChild("AttackInput"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local BasePanel = require(script.Parent:WaitForChild("BasePanel"))
local JunkShop = require(script.Parent:WaitForChild("JunkShop"))
local DeliveryCard = require(script.Parent:WaitForChild("DeliveryCard"))
local EscapeBar = require(script.Parent:WaitForChild("EscapeBar"))
local SettingsPanel = require(script.Parent:WaitForChild("SettingsPanel"))
local FeedbackPanel = require(script.Parent:WaitForChild("FeedbackPanel"))
local WorldSigns = require(script.Parent:WaitForChild("WorldSigns"))
local SpeedSigns = require(script.Parent:WaitForChild("SpeedSigns"))
local RaidTip = require(script.Parent:WaitForChild("RaidTip"))
local Highlights = require(script.Parent:WaitForChild("Highlights"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))
local FX = require(script.Parent:WaitForChild("FX"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))

-- Cutscenes e TutorialUI nunca derrubam o resto: se o módulo falhar ao carregar, entra um substituto vazio
-- (o título vira "libera o personagem na hora").
local cutscenesLoaded, Cutscenes = pcall(function()
	return require(script.Parent:WaitForChild("Cutscenes"))
end)
if not cutscenesLoaded then
	warn("[ClientMain] Cutscenes falhou ao carregar:", Cutscenes)
	Cutscenes = {
		Title = function(onPlay: () -> ())
			onPlay()
		end,
		Orbit = function()
			return false
		end,
		Heist = function()
			return false
		end,
		Show = function()
			return false
		end,
		Sewer = function()
			return false
		end,
		Escaped = function()
			return false
		end,
		Busy = function()
			return false
		end,
		Face = function()
			return false
		end,
	}
end
-- O botão dos lugares (Assaltar, Pegar...) no nosso estilo: se o módulo falhar ao carregar, fica o botão do Roblox
local promptUILoaded, PromptUI = pcall(function()
	return require(script.Parent:WaitForChild("PromptUI"))
end)
if not promptUILoaded then
	warn("[ClientMain] PromptUI falhou ao carregar:", PromptUI)
	PromptUI = {
		Start = function() end,
		Dock = function() end,
		Holding = function()
			return nil
		end,
	}
end
-- Vida no mapa (Tasks 21 e 24) e luzes da noite (Task 22): puro enfeite; se o módulo falhar ao carregar, a tela segue sem ele
-- (o HUD, os avisos e os painéis vêm depois daqui e não podem depender dele)
local worldLifeLoaded, WorldLife = pcall(function()
	return require(script.Parent:WaitForChild("WorldLife"))
end)
if not worldLifeLoaded then
	warn("[ClientMain] WorldLife falhou ao carregar:", WorldLife)
	WorldLife = { Start = function() end }
end
local nightLightsLoaded, NightLights = pcall(function()
	return require(script.Parent:WaitForChild("NightLights"))
end)
if not nightLightsLoaded then
	warn("[ClientMain] NightLights falhou ao carregar:", NightLights)
	NightLights = { Start = function() end }
end
-- Pedestres (Task 34): puro enfeite; se o módulo falhar ao carregar, a tela segue sem eles
local pedestriansLoaded, Pedestrians = pcall(function()
	return require(script.Parent:WaitForChild("Pedestrians"))
end)
if not pedestriansLoaded then
	warn("[ClientMain] Pedestrians falhou ao carregar:", Pedestrians)
	Pedestrians = { Start = function() end }
end
-- Bichinhos (Task 35): pombos, caranguejos e os cachorros e gatos dos pedestres; puro enfeite: se o módulo falhar ao carregar,
-- a tela segue sem eles
local crittersLoaded, Critters = pcall(function()
	return require(script.Parent:WaitForChild("Critters"))
end)
if not crittersLoaded then
	warn("[ClientMain] Critters falhou ao carregar:", Critters)
	Critters = { Start = function() end }
end
-- Clima de cada zona (Task 30): puro enfeite; se o módulo falhar ao carregar, a tela segue sem ele
local weatherLoaded, Weather = pcall(function()
	return require(script.Parent:WaitForChild("Weather"))
end)
if not weatherLoaded then
	warn("[ClientMain] Weather falhou ao carregar:", Weather)
	Weather = { Start = function() end }
end
-- Natal: as luzes, a placa do Ladrão Noel, o aviso, o cartão do presente e a caixinha de música; só liga com o evento do servidor.
-- Se o módulo falhar ao carregar, a tela segue sem ele (o presente é do servidor)
local natalLoaded, Natal = pcall(function()
	return require(script.Parent:WaitForChild("Natal"))
end)
if not natalLoaded then
	warn("[ClientMain] Natal falhou ao carregar:", Natal)
	Natal = { Start = function() end, SetSnapshot = function() end, Gift = function() end }
end
-- O cofre da noite: o cartão "enquanto você estava fora..." (espera a vez dele, uma vez por entrada).
local nightLoaded, NightCard = pcall(function()
	return require(script.Parent:WaitForChild("NightCard"))
end)
if not nightLoaded then
	warn("[ClientMain] NightCard falhou ao carregar:", NightCard)
	NightCard = { SetSnapshot = function() end }
end
-- Missões do dia e o cartão de 7 carimbos: os avisos, os pedidos de prêmio e a hora do cartão. Se o módulo falhar ao carregar, a tela
-- segue sem elas (quem conta e guarda o prêmio é o servidor)
local missionsLoaded, Missions = pcall(function()
	return require(script.Parent:WaitForChild("Missions"))
end)
if not missionsLoaded then
	warn("[ClientMain] Missions falhou ao carregar:", Missions)
	Missions = { Start = function() end, SetSnapshot = function() end, On = function() end, Take = function() end }
end
local giftsLoaded, Gifts = pcall(function()
	return require(script.Parent:WaitForChild("Gifts"))
end)
if not giftsLoaded then
	warn("[ClientMain] Gifts falhou ao carregar:", Gifts)
	Gifts = { Start = function() end, SetSnapshot = function() end, On = function() end }
end
-- Gráficos baixos tirando os modelos 3D longe da câmera (revisão final, I3): se o módulo falhar ao carregar, a tela segue com o
-- mapa inteiro
local cullLoaded, ModelCull = pcall(function()
	return require(script.Parent:WaitForChild("ModelCull"))
end)
if not cullLoaded then
	warn("[ClientMain] ModelCull falhou ao carregar:", ModelCull)
	ModelCull = { Start = function() end }
end
-- Borda vermelha da tela no alarme da loja (parte D, Task 9): puro enfeite; se o módulo falhar ao carregar, a tela segue sem ela
local edgeLoaded, ShopAlarmEdge = pcall(function()
	return require(script.Parent:WaitForChild("ShopAlarmEdge"))
end)
if not edgeLoaded then
	warn("[ClientMain] ShopAlarmEdge falhou ao carregar:", ShopAlarmEdge)
	ShopAlarmEdge = { Start = function() end }
end
-- A perseguição da polícia: o bote, as falas e a tela tensa; puro enfeite: se falhar ao carregar, a polícia segue sem isso
local function chasePart(name: string): any
	local ok, module = pcall(function()
		return require(script.Parent:WaitForChild(name)) :: any
	end)
	if ok then
		return module
	end
	warn("[ClientMain] " .. name .. " falhou ao carregar:", module)
	return { Start = function() end, On = function() end }
end
local PoliceFX = chasePart("PoliceFX")
local ChaseScreen = chasePart("ChaseScreen")
local SpeedFeel = chasePart("SpeedFeel") -- o que se sente correndo: a câmera, o vento, a poeirinha e o empurrãozinho de cada nível
-- Segurando E com cara de filme (parte D, Task 8): braços, gaveta, notas, anel e tchaching; puro enfeite: se o módulo falhar ao
-- carregar, o roubo segue sem ele
local robberyLoaded, RobberyFX = pcall(function()
	return require(script.Parent:WaitForChild("RobberyFX"))
end)
if not robberyLoaded then
	warn("[ClientMain] RobberyFX falhou ao carregar:", RobberyFX)
	RobberyFX = {
		Start = function() end,
		Robbed = function()
			return false
		end,
	}
end
AttackInput.Shoved = RobberyFX.Shove -- quem leva um golpe que empurra voa, mesmo segurando um botão
-- Painéis do ranking na praça: se o módulo falhar ao carregar, eles ficam no "Carregando..." e a tela segue
local rankingLoaded, RankingBoards = pcall(function()
	return require(script.Parent:WaitForChild("RankingBoards"))
end)
if not rankingLoaded then
	warn("[ClientMain] RankingBoards falhou ao carregar:", RankingBoards)
	RankingBoards = { Start = function() end }
end
-- Sons do saque, da loja fechada e da esteira (parte D, Task 10b): puro enfeite; se o módulo falhar ao carregar, a tela segue sem eles
local soundFxLoaded, SoundFX = pcall(function()
	return require(script.Parent:WaitForChild("SoundFX"))
end)
if not soundFxLoaded then
	warn("[ClientMain] SoundFX falhou ao carregar:", SoundFX)
	SoundFX = { Start = function() end }
end
-- A esteira: as luzes, as setas e a festa de cada base (TreadmillFX, enfeite) e a corrida na própria (TreadmillRun). Se a corrida falhar ao
-- carregar, o nível novo vira só um aviso
local treadFxLoaded, TreadmillFX = pcall(function()
	return require(script.Parent:WaitForChild("TreadmillFX"))
end)
if not treadFxLoaded then
	warn("[ClientMain] TreadmillFX falhou ao carregar:", TreadmillFX)
	TreadmillFX = { Start = function() end }
end
local treadRunLoaded, TreadmillRun = pcall(function()
	return require(script.Parent:WaitForChild("TreadmillRun"))
end)
if not treadRunLoaded then
	warn("[ClientMain] TreadmillRun falhou ao carregar:", TreadmillRun)
	TreadmillRun = { Start = function() end, Update = function() end, Level = function()
		FX.Sound("LevelUp")
	end }
end
local treadGamesLoaded, TreadmillGames = pcall(function() -- os mini-jogos em cima dela (sem eles a TreadmillRun também não carrega)
	return require(script.Parent:WaitForChild("TreadmillGames"))
end)
if not treadGamesLoaded then
	warn("[ClientMain] TreadmillGames falhou ao carregar:", TreadmillGames)
	TreadmillGames = { Start = function() end }
end
-- A máquina de dinheiro viva (as notas voando, a placa) e o miúdo das bases de longe: puro enfeite, a renda é do servidor
local mintLoaded, MintFX = pcall(function()
	return require(script.Parent:WaitForChild("MintFX"))
end)
if not mintLoaded then
	warn("[ClientMain] MintFX falhou ao carregar:", MintFX)
	MintFX = { Start = function() end, Update = function() end }
end
local MintPanel = require(script.Parent:WaitForChild("MintPanel"))
local ShelfPanel = require(script.Parent:WaitForChild("ShelfPanel"))
local MenuPanel: any = nil -- o MENU é a porta das outras telas: se ele falhar ao carregar, o resto continua e o botão dele abre os golpes
do
	local ok, panel = pcall(function()
		return require(script.Parent:WaitForChild("MenuPanel")) :: any
	end)
	if not ok then
		warn("[ClientMain] MenuPanel falhou ao carregar:", panel)
	end
	local function none() end
	MenuPanel = if ok then panel else { Update = none, Tag = none, Close = none }
end
local RebirthPanel = require(script.Parent:WaitForChild("RebirthPanel"))
-- O ouro de quem limpou a ficha: puro enfeite, quem conta é o servidor (atributo Rebirths)
local goldLoaded, GoldLook = pcall(function()
	return require(script.Parent:WaitForChild("GoldLook"))
end)
if not goldLoaded then
	warn("[ClientMain] GoldLook falhou ao carregar:", GoldLook)
	GoldLook = { Start = function() end }
end
-- As miniaturas da estante de troféus das bases: puro enfeite, quem sabe o que cada um tem é o servidor
-- os TESOUROS da frente da base (Shared/TreasureBook): o mostruário de cada terreno, o novo que chega voando e quanto cada um rende
local Treasures = (function(): any
	local loaded, module = pcall(function()
		return require(script.Parent:WaitForChild("TreasureStand")) :: any
	end)
	if not loaded then
		warn("[ClientMain] TreasureStand falhou ao carregar:", module)
		return { Start = function() end, SetSnapshot = function() end, Delivered = function() end, On = function() end }
	end
	return module
end)()
local shelfLoaded, TrophyShelf = pcall(function()
	return require(script.Parent:WaitForChild("TrophyShelf"))
end)
if not shelfLoaded then
	warn("[ClientMain] TrophyShelf falhou ao carregar:", TrophyShelf)
	TrophyShelf = { Start = function() end }
end
-- o malote nas costas vivo: o saco balança, o corpo sente o peso e a mão segura a corda. Sem ele o malote fica parado no lugar
local bagLoaded, BagLife = pcall(function()
	return require(script.Parent:WaitForChild("BagLife"))
end)
if not bagLoaded then
	warn("[ClientMain] BagLife falhou ao carregar:", BagLife)
	BagLife = { Start = function() end }
end
-- os itens dourados e arco-íris: a roupa deles (ShineFX) e o que a rua vê (ShineStreet). Puro enfeite: sem eles o item vale o mesmo
local shineLoaded, ShineFX = pcall(function()
	return require(script.Parent:WaitForChild("ShineFX"))
end)
if not shineLoaded then
	warn("[ClientMain] ShineFX falhou ao carregar:", ShineFX)
	ShineFX = { Start = function() end }
end
local streetLoaded, ShineStreet = pcall(function()
	return require(script.Parent:WaitForChild("ShineStreet"))
end)
if not streetLoaded then
	warn("[ClientMain] ShineStreet falhou ao carregar:", ShineStreet)
	ShineStreet = { Start = function() end }
end
-- o começo de quem é novo (as notas no caminho e a fita do turbo): se falhar ao carregar, o tutorial segue com as setas
local startLoaded, StartTrail = pcall(function()
	return require(script.Parent:WaitForChild("StartTrail"))
end)
if not startLoaded then
	warn("[ClientMain] StartTrail falhou ao carregar:", StartTrail)
	StartTrail = { Start = function() end, Guiding = function()
		return false
	end }
end
-- a chuva de notas dos eventos (o carro-forte): se falhar ao carregar, o servidor paga do mesmo jeito quem passa por elas
local rainLoaded, NoteRain = pcall(function()
	return require(script.Parent:WaitForChild("NoteRain"))
end)
if not rainLoaded then
	warn("[ClientMain] NoteRain falhou ao carregar:", NoteRain)
	NoteRain = { Start = function() end }
end
-- o carro-forte: se falhar ao carregar, o servidor segue com ele (só não aparece nesta tela)
local armoredLoaded, ArmoredTruck = pcall(function()
	return require(script.Parent:WaitForChild("ArmoredTruck"))
end)
if not armoredLoaded then
	warn("[ClientMain] ArmoredTruck falhou ao carregar:", ArmoredTruck)
	ArmoredTruck = { Start = function() end, Eta = function()
		return nil
	end }
end
-- o clima maluco (apagão, neblina de pastel, chuva de dinheiro): sem ele o servidor avisa e paga do mesmo jeito, só não muda a rua
local climaLoaded, ClimaFX = pcall(function()
	return require(script.Parent:WaitForChild("ClimaFX"))
end)
if not climaLoaded then
	warn("[ClientMain] ClimaFX falhou ao carregar:", ClimaFX)
	ClimaFX = { Start = function() end }
end
local BaseNear = require(script.Parent:WaitForChild("BaseNear"))
local DoorFX = require(script.Parent:WaitForChild("DoorFX"))
-- A casa por dentro (Config.Home): o salão na tela de quem está nele e a cena de entrar e sair. Sem eles a pessoa entra igual, só sem a cena
local homeLoaded, Home = pcall(function()
	return { Inside = require(script.Parent:WaitForChild("HomeInside")).Start, Scene = require(script.Parent:WaitForChild("HomeScene")).Start } :: any
end)
if not homeLoaded then
	warn("[ClientMain] a casa por dentro falhou ao carregar:", Home)
	Home = { Inside = function() end, Scene = function() end }
end
do -- os andares de cima dela (Shared/FloorBook): o elevador, o monte de cada minério e a janela. Sem eles, a casa é só o salão
	local loaded, err = pcall(function()
		Home.Floors = require(script.Parent:WaitForChild("Floors"))
	end)
	if not loaded then
		warn("[ClientMain] os andares falharam ao carregar:", err)
		Home.Floors = { Start = function() end, SetSnapshot = function() end }
	end
end
local GateFX = require(script.Parent:WaitForChild("GateFX"))
-- Som de fundo de cada lugar (Task 23): puro enfeite; se o módulo falhar ao carregar, a tela segue sem ele (em silêncio)
local ambienceLoaded, Ambience = pcall(function()
	return require(script.Parent:WaitForChild("Ambience"))
end)
if not ambienceLoaded then
	warn("[ClientMain] Ambience falhou ao carregar:", Ambience)
	Ambience = { Start = function() end }
end
-- O desafio do Museu do Sol e a cena em quadrinhos: se um falhar ao carregar, o resto da tela segue (o golpe acaba sozinho no servidor)
local museumLoaded, MuseumGame = pcall(function()
	return require(script.Parent:WaitForChild("MuseumGame"))
end)
if not museumLoaded then
	warn("[ClientMain] MuseumGame falhou ao carregar:", MuseumGame)
	MuseumGame = { Start = function() end }
end
-- O Banco Cofrão (zona 6): o prédio se mexendo e o golpe na tela de cada um. Sem eles o golpe continua valendo no servidor
local cofraoLoaded, Cofrao = pcall(function()
	return { World = require(script.Parent:WaitForChild("CofraoWorld")).Start, Game = require(script.Parent:WaitForChild("CofraoGame")).Start }
end)
if not cofraoLoaded then
	warn("[ClientMain] o Banco Cofrão falhou ao carregar:", Cofrao)
	Cofrao = { World = function() end, Game = function() end }
end
-- A vitrine do Lendário: o desafio do hacker (HackGame) e a tranca que se vê nela (VaultLock)
local hackLoaded, HackGame = pcall(function()
	return require(script.Parent:WaitForChild("HackGame"))
end)
if not hackLoaded then
	warn("[ClientMain] HackGame falhou ao carregar:", HackGame)
	HackGame = { Start = function() end }
end
local lockLoaded, VaultLock = pcall(function()
	return require(script.Parent:WaitForChild("VaultLock"))
end)
if not lockLoaded then
	warn("[ClientMain] VaultLock falhou ao carregar:", VaultLock)
	VaultLock = { Start = function() end }
end
local comicLoaded, Comic = pcall(function()
	return require(script.Parent:WaitForChild("Comic"))
end)
if not comicLoaded then
	warn("[ClientMain] Comic falhou ao carregar:", Comic)
	Comic = { Play = function()
		return false
	end }
end
local tutorialLoaded, TutorialUI = pcall(function()
	return require(script.Parent:WaitForChild("TutorialUI"))
end)
if not tutorialLoaded then
	warn("[ClientMain] TutorialUI falhou ao carregar:", TutorialUI)
	TutorialUI = {
		Start = function() end,
		Update = function() end,
		SetStep = function() end,
		SetTop = function() end,
	}
end
-- A rota (o cartão do topo, as setas e o marco) e o celular com a lista de golpes: se um falhar ao carregar, o resto da tela segue
local routeLoaded, RouteGuide = pcall(function()
	return require(script.Parent:WaitForChild("RouteGuide"))
end)
if not routeLoaded then
	warn("[ClientMain] RouteGuide falhou ao carregar:", RouteGuide)
	RouteGuide = { Start = function() end, Update = function() end, SetTop = function() end, Suggest = function() end }
end
local phoneLoaded, PhonePanel = pcall(function()
	return require(script.Parent:WaitForChild("PhonePanel"))
end)
if not phoneLoaded then
	warn("[ClientMain] PhonePanel falhou ao carregar:", PhonePanel)
	PhonePanel = { Toggle = function() end, Show = function() end, Update = function() end }
end
-- MALAS TRANCADAS (Config.Malas): a bancada do Zé Gazua, a mala na mão, o painel e a cena de abrir
local malasLoaded, Malas = pcall(function()
	return require(script.Parent:WaitForChild("Malas"))
end)
if not malasLoaded then
	warn("[ClientMain] Malas falhou ao carregar:", Malas)
	Malas = { Start = function() end, SetSnapshot = function() end, Delivered = function() end }
end
NightCard.Extra = Malas.NightNote -- a linha da mala destrancada no cartão do cofre da noite
PhonePanel.BaseTag = Malas.Tag -- o tempo dela na foto "Minha base" do mural
-- TÚNEL DA CASA (Config.Tunnel): o alçapão do Doutor Tatu no salão, o mapa das linhas e a viagem no carrinho (uma variável só: o Luau aceita 200 aqui)
local Tunnel = (function(): any
	local loaded, module = pcall(function()
		return require(script.Parent:WaitForChild("Tunnel")) :: any
	end)
	if not loaded then
		warn("[ClientMain] Tunnel falhou ao carregar:", module)
		return { Start = function() end, SetSnapshot = function() end, On = function() end }
	end
	local bag = Malas.NightNote
	NightCard.Extra = function() -- a parada pronta e a mala destrancada dividem a linha do cartão do cofre da noite
		return module.NightNote(bag)
	end
	return module
end)()
-- >>> VIZINHOS (Config.Neighbors): quem invadiu a casa da pessoa enquanto ela estava fora, na linha do cartão da volta (uma variável só: veja o Tunnel)
local NeighborNote = (function(): any
	local loaded, module = pcall(function()
		return require(script.Parent:WaitForChild("NeighborNote")) :: any
	end)
	if not loaded then
		warn("[ClientMain] NeighborNote falhou ao carregar:", module)
		return { SetSnapshot = function() end }
	end
	local before = NightCard.Extra
	NightCard.Extra = function()
		return module.Line(before)
	end
	return module
end)()
-- <<< VIZINHOS
-- a loja de Robux e o que ela mostra na tela de todos (a festa, as danças, os rastros), a oferta na hora certa e a roda de danças
local storeLoaded, StorePanel = pcall(function()
	return require(script.Parent:WaitForChild("StorePanel"))
end)
if not storeLoaded then
	warn("[ClientMain] StorePanel falhou ao carregar:", StorePanel)
	StorePanel = { Toggle = function() end, Update = function() end }
end
local storeFxLoaded, StoreFX = pcall(function()
	return require(script.Parent:WaitForChild("StoreFX"))
end)
if not storeFxLoaded then
	warn("[ClientMain] StoreFX falhou ao carregar:", StoreFX)
	StoreFX = { Start = function() end, Dance = function() end }
end
local offerLoaded, StoreOffer = pcall(function()
	return require(script.Parent:WaitForChild("StoreOffer"))
end)
if not offerLoaded then
	warn("[ClientMain] StoreOffer falhou ao carregar:", StoreOffer)
	StoreOffer = { Start = function() end, Update = function() end, Delivered = function() end }
end
-- a NOTA RÁPIDA (Config.UI.Rate): o cartãozinho de 5 estrelas, uma vez na vida
local rateLoaded, RateCard = pcall(function()
	return require(script.Parent:WaitForChild("RateCard"))
end)
if not rateLoaded then
	warn("[ClientMain] RateCard falhou ao carregar:", RateCard)
	RateCard = { Start = function() end, Delivered = function(_: any): any end }
end
-- A COMUNIDADE E O LIKE (Config.Club): quem é do grupo do Roblox, a janela dele e os dois cartõezinhos (uma variável só: veja o Tunnel)
local Club = (function(): any
	local loaded, module = pcall(function()
		local it = require(script.Parent:WaitForChild("Club")) :: any
		it.Delivered = (require(script.Parent:WaitForChild("ClubCard")) :: any).Delivered
		return it
	end)
	if not loaded then
		warn("[ClientMain] Club falhou ao carregar:", module)
		return { Start = function() end, SetSnapshot = function() end, Delivered = function(_: any): any end }
	end
	return module
end)()
-- O AMANHÃ (Config.Tomorrow): a mala que só abre amanhã, o bilhete, e a vez de cada um quando a pessoa volta (uma variável só: veja o Tunnel)
local Tomorrow = (function(): any
	local loaded, module = pcall(function()
		local it = require(script.Parent:WaitForChild("Tomorrow")) :: any
		it.Wire({ Night = NightCard, Stamp = Missions, Mala = Malas, Noel = Natal, Board = require(script.Parent:WaitForChild("MissionBoard")) })
		return it
	end)
	if not loaded then
		warn("[ClientMain] Tomorrow falhou ao carregar:", module)
		local function no(): boolean
			return false
		end
		return { SetSnapshot = no, Delivered = no, Note = no }
	end
	return module
end)()
local wheelLoaded, DanceWheel = pcall(function()
	return require(script.Parent:WaitForChild("DanceWheel"))
end)
if not wheelLoaded then
	warn("[ClientMain] DanceWheel falhou ao carregar:", DanceWheel)
	DanceWheel = { Start = function() end, Toggle = function() end, Button = function() end }
end
local partyLoaded, PartyFX = pcall(function()
	return require(script.Parent:WaitForChild("PartyFX"))
end)
if not partyLoaded then
	warn("[ClientMain] PartyFX falhou ao carregar:", PartyFX)
	PartyFX = { Start = function() end, Pose = function() end }
end

-- As animações do corpo (F-7): o malote e o nocaute de cada jogador. Puro enfeite
local bodyAnimLoaded, BodyAnim = pcall(function()
	return require(script.Parent:WaitForChild("BodyAnim"))
end)
if not bodyAnimLoaded then
	warn("[ClientMain] BodyAnim falhou ao carregar:", BodyAnim)
	BodyAnim = { Start = function() end }
end
-- a fuga na tela (fumaça, casca, skate, esconderijo e bueiro): se falhar, o jogo segue sem os desenhos dela
local escapeFxLoaded, EscapeFX = pcall(function()
	return require(script.Parent:WaitForChild("EscapeFX"))
end)
if escapeFxLoaded then
	EscapeFX.Scenes = Cutscenes
else
	warn("[ClientMain] EscapeFX falhou ao carregar:", EscapeFX)
	EscapeFX = { Start = function() end, On = function() end }
end
-- o trem do Deserto na tela (a porta que bate, o farol que acorda, a parede que some da frente): se falhar, ele fica parado
local trainFxLoaded, TrainFX = pcall(function()
	return require(script.Parent:WaitForChild("TrainFX"))
end)
if not trainFxLoaded then
	warn("[ClientMain] TrainFX falhou ao carregar:", TrainFX)
	TrainFX = { Start = function() end, On = function() end }
end
-- as cenas curtas que reagem ao jogo (melhorou a base, foto da delegacia, câmera de segurança, o povo, o boneco vivo…): puro enfeite
local scenesLoaded, Scenes = pcall(function()
	return require(script.Parent:WaitForChild("Scenes"))
end)
if not scenesLoaded then
	warn("[ClientMain] Scenes falhou ao carregar:", Scenes)
	Scenes = { Start = function() end, On = function() end }
end

-- as armas na mão: sacar, segurar, bater e acertar, cada uma do jeito dela. Se falhar, ficam o golpe e o estouro simples
local weaponFxLoaded, WeaponFX = pcall(function()
	return require(script.Parent:WaitForChild("WeaponFX"))
end)
if weaponFxLoaded then
	AttackInput.Strike, FX.Weapon = WeaponFX.Strike, WeaponFX.On
else
	warn("[ClientMain] WeaponFX falhou ao carregar:", WeaponFX)
	WeaponFX = { Start = function() end }
end

local C = UI.Colors
local T = Config.UI.Toast

-- >>> RESETAR: o "Redefinir" do menu do Roblox não mata o boneco, pede ao servidor para voltar para a base (Game/Reset: o malote fica na rua, quem
-- está preso continua preso). O SetCore falha até o núcleo da tela carregar, então tenta de novo até dar certo.
task.spawn(function()
	local asked = Instance.new("BindableEvent")
	asked.Name, asked.Parent = "ResetAsked", script
	asked.Event:Connect(function()
		Remotes:WaitForChild("Reset"):FireServer()
	end)
	while true do
		local ok = pcall(function()
			StarterGui:SetCore("ResetButtonCallback", asked)
		end)
		if ok then
			break
		end
		task.wait(0.5)
	end
end)
-- <<< RESETAR

-- IgnoreGuiInset: o HUD calcula a margem do topo sozinho (UI.TOP_INSET)
local gui = UI.create("ScreenGui", {
	Name = "AvenidaHud",
	ResetOnSpawn = false,
	IgnoreGuiInset = true,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	Parent = playerGui,
})

-- 1) escuta o State (guarda o último, mesmo com o HUD ainda não montado); 2) libera o personagem; 3) monta o HUD.
-- Assim um erro no HUD não prende o jogador na espera do título, e o primeiro State nunca se perde.
local latestState: any = nil
local pendingOpen: { Which: string, At: number }? = nil
local requestOpen: (string) -> () = function() end
local hudReady = false
local filterReady = false
Remotes:WaitForChild("State").OnClientEvent:Connect(function(snapshot: any)
	latestState = snapshot
	-- os painéis (Base e Ferro-Velho) guardam o último State e recalculam os botões se estiverem abertos
	local ok, err = pcall(function()
		BasePanel.Update(snapshot)
		MintPanel.Update(snapshot)
		ShelfPanel.Update(snapshot)
		RebirthPanel.Update(snapshot)
		JunkShop.Update(snapshot)
	end)
	if not ok then
		warn("[ClientMain] painel falhou:", err)
	end
	pcall(SpeedSigns.Update, snapshot) -- o aro das placas de velocidade
	pcall(RaidTip.Update, snapshot)
	WorldSigns.SetSnapshot(snapshot) -- só guarda o State (o "Reabre em" lê o Cooldowns)
	pcall(Tomorrow.SetSnapshot, snapshot) -- antes dos que se abrem sozinhos: num dia novo, eles esperam a vez
	Natal.SetSnapshot(snapshot) -- também só guarda (o presente do dia)
	NeighborNote.SetSnapshot(snapshot)
	NightCard.SetSnapshot(snapshot) -- com dinheiro no cofre da noite, o cartão entra na fila
	Missions.SetSnapshot(snapshot) -- as missões do dia e o cartão de carimbos (abre sozinho quando a tela estiver livre)
	pcall(Club.SetSnapshot, snapshot) -- a comunidade: antes dos presentes, que têm a faixa dela
	pcall(Gifts.SetSnapshot, snapshot) -- os presentes por tempo de jogo e os biscoitos de ouro
	pcall(Malas.SetSnapshot, snapshot) -- quanto cada mala trancada pagaria agora
	pcall(Treasures.SetSnapshot, snapshot) -- o próximo tesouro (a sombra no lugar vago)
	pcall(Tunnel.SetSnapshot, snapshot) -- as paradas do túnel da casa, a obra e os segundos que cada uma poupa
	pcall(Home.Floors.SetSnapshot, snapshot) -- quanto o monte de cada andar da base vale para a pessoa
	pcall(MintFX.Update, snapshot) -- a placa da máquina de dinheiro e o cofre cheio
	pcall(TreadmillRun.Update, snapshot) -- a placa de melhorar o treino (preço e o "!")
	pcall(SpeedFeel.Update, snapshot) -- a cor do vento é a da esteira
	local tutorialOk, tutorialErr = pcall(TutorialUI.Update, snapshot)
	if not tutorialOk then
		warn("[ClientMain] tutorial falhou:", tutorialErr)
	end
	local routeOk, routeErr = pcall(function()
		RouteGuide.Update(snapshot)
		PhonePanel.Update(snapshot)
		EscapeBar.Update(snapshot)
		StorePanel.Update(snapshot)
		StoreOffer.Update(snapshot)
	end)
	if not routeOk then
		warn("[ClientMain] rota falhou:", routeErr)
	end
	local pending = pendingOpen
	if pending then
		pendingOpen = nil
		if os.clock() - pending.At <= Config.UI.Panel.PendingOpenWindow then
			requestOpen(pending.Which)
		end
	end
	if hudReady then
		local hudOk, hudErr = pcall(Hud.Update, snapshot)
		if not hudOk then
			warn("[ClientMain] HUD falhou:", hudErr)
		end
		pcall(WeaponBar.Update, snapshot) -- a bolsinha dos decodificadores
		pcall(MenuPanel.Update, snapshot) -- depois do HUD: as bolinhas são as contas dele
	end
	if filterReady then
		local filterOk, filterErr = pcall(PromptFilter.SetSnapshot, snapshot)
		if not filterOk then
			warn("[ClientMain] PromptFilter falhou:", filterErr)
		end
	end
end)

-- Tela de título: o personagem só nasce depois do TitleDone (o servidor também libera sozinho pelo tempo limite).
-- Qualquer falha no título cai direto no TitleDone: o jogador nunca fica preso nele.
local titleSent = false
local function sendTitleDone()
	if titleSent then
		return
	end
	titleSent = true
	player:SetAttribute("TitleStage", "Pronto") -- a tela de carregamento sai (o título já avisou; aqui é para quando ele falha)
	Remotes:WaitForChild("TitleDone"):FireServer()
end
do
	Cutscenes.Entry = function(step: string) -- o filme começou, a pessoa pulou ou já está no jogo (a mesma conta)
		Remotes:WaitForChild("FirstRob"):FireServer(step)
	end
	local titleOk, titleErr = pcall(Cutscenes.Title, sendTitleDone)
	if not titleOk then
		warn("[ClientMain] título falhou:", titleErr)
		sendTitleDone()
		Cutscenes.Entry("Over")
	end
end

-- os modelos que só aparecem mais tarde chegam aos poucos, depois da abertura
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("ModelFeed")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] ModelFeed falhou:", err)
	end
end)

-- HUD e filtro de prompts separados: um que falha não congela o outro
do
	local mounted, mountErr = pcall(Hud.Mount, gui)
	if mounted then
		hudReady = true
		if latestState ~= nil then
			pcall(Hud.Update, latestState)
		end
	else
		warn("[ClientMain] HUD falhou:", mountErr)
	end
end
do
	local filterStarted, filterErr = pcall(PromptFilter.Start)
	if filterStarted then
		filterReady = true
		if latestState ~= nil then
			pcall(PromptFilter.SetSnapshot, latestState)
		end
	else
		warn("[ClientMain] PromptFilter falhou:", filterErr)
	end
end
do
	PromptUI.Seen = function(input: string) -- só para a conta de onde quem é novo para (Game/Analytics)
		Remotes:WaitForChild("FirstRob"):FireServer(input)
	end
	local promptOk, promptErr = pcall(PromptUI.Start, PromptFilter.SetStyle)
	if not promptOk then
		warn("[ClientMain] PromptUI falhou:", promptErr)
		pcall(PromptFilter.SetStyle, Enum.ProximityPromptStyle.Default)
	end
end

-- a barra das armas e o ataque (clique, ferramenta ou o botão do celular); se falharem, o resto da tela continua
do
	local barOk, barErr = pcall(function()
		WeaponBar.Start(gui)
		WeaponBar.Update(latestState)
	end)
	if not barOk then
		warn("[ClientMain] WeaponBar falhou:", barErr)
	end
end
do
	local attackOk, attackErr = pcall(AttackInput.Start, gui)
	if not attackOk then
		warn("[ClientMain] AttackInput falhou:", attackErr)
	end
end

---------------------------------------------------------------------
-- Avisos curtos no meio do topo (empilhados)
---------------------------------------------------------------------
local toastColors: { [string]: Color3 } = { good = C.Green, bad = C.Red, info = C.Blue }

-- avisos num ScreenGui próprio, acima dos painéis (senão ficam escondidos atrás do fundo escuro)
local toastGui = UI.create("ScreenGui", {
	Name = "AvenidaToasts",
	ResetOnSpawn = false,
	IgnoreGuiInset = true,
	DisplayOrder = Config.UI.Panel.ToastDisplayOrder,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	Parent = playerGui,
})

local toastHost = UI.create("Frame", {
	Name = "Toasts",
	AnchorPoint = Vector2.new(0.5, 0),
	BackgroundTransparency = 1,
	Position = UDim2.new(0.5, 0, 0, UI.TOP_INSET + T.Margin),
	Size = UDim2.fromOffset(T.Width, (T.Height + T.Gap) * T.Max),
	Parent = toastGui,
}, {
	UI.create("UIListLayout", {
		Padding = UDim.new(0, T.Gap),
		SortOrder = Enum.SortOrder.LayoutOrder,
		HorizontalAlignment = Enum.HorizontalAlignment.Center,
	}),
})
UI.autoScale(toastHost)
RateCard.Start(toastHost) -- a nota rápida espera o cartão grande da entrega sair daqui

local toastCount = 0
-- keep = true: aviso importante (o "+$" da entrega) que só sai por último quando passa do limite
local function toast(text: string, kind: string?, keep: boolean?)
	local color = toastColors[kind or "info"] or C.Blue
	local long = game:GetService("TextService"):GetTextSize(text, T.Letter, UI.Font, Vector2.new(4000, 100)).X
	local wide, tall, stay = require(Shared:WaitForChild("HudLayout")).Toast(Hud.Screen(), long, utf8.len(text) or #text)
	-- a mesma recusa de novo (comprar sem dinheiro, várias vezes): o aviso que já está na tela pula e fica mais tempo, em vez de sair outro igual embaixo
	if kind == "bad" then
		for _, old in toastHost:GetChildren() do
			if old:GetAttribute("Refusal") == text then
				old:SetAttribute("Until", os.clock() + stay)
				UI.popIn(old :: Frame)
				return
			end
		end
	end
	toastCount += 1
	local box = UI.create("Frame", {
		Name = "Toast",
		LayoutOrder = toastCount,
		Size = UDim2.fromOffset(wide, tall),
		Parent = toastHost,
	})
	Toy.Plate(box, color, 0.5)
	if keep then
		box:SetAttribute("Keep", true)
	end
	if kind == "bad" then
		box:SetAttribute("Refusal", text)
	end
	box:SetAttribute("Until", os.clock() + stay)
	local label = UI.label({
		Size = UDim2.new(1, -T.Pad, 1, -18),
		Position = UDim2.fromOffset(T.Pad / 2, 9),
		Text = text,
		TextColor3 = C.Ink,
		StrokeThickness = 0,
		ZIndex = 2,
		Parent = box,
	})
	UI.popIn(box)
	-- passou do limite: o mais antigo sai
	local boxes = {}
	for _, child in toastHost:GetChildren() do
		if child.Name == "Toast" then
			table.insert(boxes, child)
		end
	end
	table.sort(boxes, function(a: any, b: any)
		return a.LayoutOrder < b.LayoutOrder
	end)
	-- passou do limite: sai o mais antigo que não é importante (os prêmios da entrega não apagam o "+$")
	while #boxes > T.Max do
		local victim = 1
		for i, b in boxes do
			if b:GetAttribute("Keep") ~= true then
				victim = i
				break
			end
		end
		table.remove(boxes, victim):Destroy()
	end
	local function leave()
		if not box.Parent then
			return
		end
		local left = (box:GetAttribute("Until") :: number) - os.clock()
		if left > 0.02 then
			task.delay(left, leave) -- a recusa se repetiu
			return
		end
		box:SetAttribute("Refusal", nil)
		local info = TweenInfo.new(T.Fade)
		UI.fadeOut(box, info)
		TweenService:Create(label, info, { TextTransparency = 1 }):Play()
		for _, d in label:GetChildren() do
			if d:IsA("UIStroke") then
				TweenService:Create(d, info, { Transparency = 1 }):Play()
			end
		end
		task.delay(T.Fade, function()
			box:Destroy()
		end)
	end
	task.delay(stay, leave)
end

local function moneyText(amount: number): string
	return Format.Number(amount, 0, if Locale.Language() == "pt" then "." else ",")
end

local function kmh(speed: number): string -- a velocidade de quem joga, com o nível da base
	return Format.Digits(TreadmillRules.Shown(speed, tonumber(player:GetAttribute("BaseLevel"))), if Locale.Language() == "pt" then "." else ",")
end

local lastLegendary = -1e9 -- quando o som do Lendário tocou pela última vez (os.clock)

-- Combinado dos avisos: o argumento `amount` é sempre dinheiro e chega como número; a tela formata ("12.345"); `shop` é o id de uma loja e a tela troca pelo nome
Remotes:WaitForChild("Notify").OnClientEvent:Connect(function(key: any, args: any, kind: any)
	if type(key) ~= "string" then
		return
	end
	local fields = if type(args) == "table" then table.clone(args) else nil
	if fields and type(fields.amount) == "number" then
		fields.amount = Format.Digits(math.floor(fields.amount + 0.5), if Locale.Language() == "pt" then "." else ",") -- (de um milhão em diante, curto: o aviso é uma linha só)
	end
	if fields and type(fields.shop) == "string" then
		fields.shop = Locale.T("SHOP_" .. fields.shop) -- `shop` chega como o id da loja; a tela põe o nome no idioma dela
	end
	if fields and type(fields.ore) == "string" then
		fields.ore = Locale.T("ORE_" .. fields.ore) -- e `ore`, como o minério de um andar da base
	end
	if fields and type(fields.loot) == "string" then
		fields.loot = Locale.T("ITEM_" .. fields.loot) -- e `loot`, como o nome interno do item de vitrine
	end
	if fields and type(fields.rival) == "string" then
		fields.rival = Locale.T("RIVAL_" .. fields.rival) -- e `rival`, como o Id do ladrão (Config.Rivals)
	end
	toast(Locale.T(key, fields), if type(kind) == "string" then kind else "info")
	if (key == "LOOT_LEGENDARY" or key == "LOOT_RAINBOW") and os.clock() - lastLegendary >= Config.Sounds.LegendaryGap then
		lastLegendary = os.clock() -- vários avisos juntos (uma loja cada) tocam o som uma vez só
		FX.Sound("Legendary") -- o Lendário apareceu: todos ouvem, sem posição
	end
end)

---------------------------------------------------------------------
-- Eventos: entrega do malote
---------------------------------------------------------------------

Treasures.Toast = function(text: string, kind: string)
	toast(text, kind)
end

local function toastDrops(drops: any)
	if type(drops) ~= "table" then
		return
	end
	for id, count in drops.Decoders or {} do
		toast(Locale.T("DROP_Decoder", { name = Locale.T("HUD_DEC_" .. id), count = count }), "info")
	end
	for id, count in drops.Pistons or {} do
		toast(Locale.T("DROP_Piston", { name = Locale.T("HUD_PIS_" .. id), count = count }), "info")
	end
	if type(drops.Parts) == "number" and drops.Parts > 0 then
		toast(Locale.T("DROP_Parts", { count = drops.Parts }), "info")
	end
	for id in drops.Blueprints or {} do
		toast(Locale.T("DROP_Blueprint", { name = Locale.T("WEAPON_" .. id) }), "good")
	end
end

-- o aviso do roubo: o saco com a etiqueta da loja e quanto está nele (LootTag, Config.HeistTitle), e um empurrãozinho de câmera
local heistGui: ScreenGui? = nil
local heistShop: string? = nil -- a loja do último roubo
-- (com a câmera da cena do roubo, que tem a lente dela, só o aviso)
local function showHeistTitle(filmed: boolean?)
	local H = Config.HeistTitle
	if not heistGui then
		heistGui = UI.create("ScreenGui", {
			Name = "AvenidaHeist",
			ResetOnSpawn = false,
			IgnoreGuiInset = true,
			DisplayOrder = H.DisplayOrder,
			ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
			Parent = playerGui,
		})
	end
	local character = player.Character
	local worth = if character then tonumber(character:GetAttribute("Carrying")) or 0 else 0
	local tag = (require(script.Parent:WaitForChild("LootTag")) :: any).New(heistGui, {
		Word = Locale.T("HEIST_TITLE"), Shop = heistShop, Title = if heistShop then Locale.T("SHOP_" .. heistShop) else nil, Money = if worth > 0 then worth else nil,
		Run = (require(script.Parent:WaitForChild("HaulTag")) :: any).Run(character),
	})
	task.delay(H.Hold, function()
		tag.Fade(H.Fade)
		task.delay(H.Fade + 0.05, function()
			tag.Frame:Destroy()
		end)
	end)
	if not filmed then
		Juice.Punch(H.Fov, H.FovTime)
	end
end

Remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
	Scenes.On(kind, data)
	if kind == "Delivered" and type(data) == "table" then
		local amount = tonumber(data.amount) or 0
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			Juice.MoneyPop(root, "+$" .. moneyText(amount), C.Green)
		end
		Juice.Confetti(gui)
		toastCount += 1
		-- >>> COROA (frente coroa): esta entrega trouxe a coroa da avenida. Quem ganhou vê o voo dela, e o cartão espera
		if type(data.crown) == "table" then
			DeliveryCard.HoldForOrbit()
			task.spawn(function()
				local fine, problem = pcall(function()
					(require(script.Parent:WaitForChild("CrownFX")) :: any).Won(data.crown)
				end)
				if not fine then
					warn("[ClientMain] CrownFX falhou:", problem)
				end
			end)
		end
		-- <<< COROA
		if type(data.arm) == "table" and data.arm.Won == true then -- a arma rara daquele lugar saiu: ela aparece antes (RareScene), e o cartão espera
			DeliveryCard.HoldForOrbit()
			task.spawn(function()
				local fine, problem = pcall(function()
					(require(script.Parent:WaitForChild("RareScene")) :: any).Won(data.arm)
				end)
				if not fine then
					warn("[ClientMain] RareScene falhou:", problem)
				end
			end)
		end
		local ok, err = pcall(DeliveryCard.Show, toastHost, toastCount, data, moneyText)
		if not ok then
			warn("[ClientMain] DeliveryCard falhou:", err)
			toast(Locale.T("DELIVERED_TOAST", { amount = moneyText(amount) }), "good", true)
			toastDrops(data.drops)
		end
		pcall(Malas.Delivered, data) -- a mala trancada foi para a bancada do Zé Gazua
		pcall(Treasures.Delivered, data.treasure) -- o item foi para o mostruário da frente da base
		task.delay(5, function() -- passada a festa, a rota aponta a loja do próximo tesouro
			pcall(RouteGuide.Suggest)
		end)
		-- um cartãozinho por entrega: a mala do amanhã, a nota rápida, o da comunidade (ou o de curtir), o bilhete do amanhã ou a oferta da loja
		if not Tomorrow.Delivered(data) and not RateCard.Delivered(data) and not Club.Delivered(data) and not Tomorrow.Note() then
			StoreOffer.Delivered(amount) -- uma entrega boa: daqui a pouco, "e se valesse o dobro?"
		end
	elseif kind == "TreasureTaken" or kind == "TreasureStolen" then
		pcall(Treasures.On, kind, data)
	elseif kind == "Tutorial" and type(data) == "table" then
		pcall(TutorialUI.SetStep, data.step)
	elseif kind == "NatalGift" then
		Natal.Gift(data) -- espera a vez dele e nunca derruba nada (o desenho é num pcall)
	elseif kind == "MissionDone" or kind == "MissionLate" then
		Missions.On(kind, data) -- também espera a vez
	elseif kind == "GiftLate" then
		Gifts.On(kind, data) -- os presentes de ontem: idem
	elseif kind == "FriendGift" then
		(require(script.Parent:WaitForChild("FriendSeat")) :: any).Gift(data) -- os biscoitos do amigo novo: idem
	elseif kind == "Party" or kind == "VipPose" then
		local ok, err
		if kind == "Party" then
			ok, err = pcall(PartyFX.Start, playerGui, data)
		else
			ok, err = pcall(PartyFX.Pose, data)
		end
		if not ok then
			warn("[ClientMain]", kind, "falhou:", err)
		end
	elseif kind == "Dance" then
		StoreFX.Dance(data)
	elseif kind == "TunnelRide" or kind == "TunnelEnd" then -- o túnel da casa: alguém entrou no carrinho, ou a viagem acabou
		local ok, err = pcall(Tunnel.On, kind, data)
		if not ok then
			warn("[ClientMain]", kind, "falhou:", err)
		end
	elseif kind == "EscapeAnim" then
		EscapeFX.On(data)
	elseif kind == "PoliceMove" then
		PoliceFX.On(data)
	elseif kind == "TrainSlam" then
		TrainFX.On(data)
	elseif kind == "FirstDelivery" and type(data) == "table" and data.gift then
		-- a base cresce de presente: a câmera é a da festa dela (o BaseUp), e o cartão da entrega vem depois
		DeliveryCard.HoldForOrbit(Config.Start.Gift.Wait + 1)
		toast(Locale.T("GIFT_BASE"), "good", true)
	elseif kind == "FirstDelivery" then
		DeliveryCard.HoldForOrbit()
		-- 2 s girando em volta da casa enquanto o dinheiro cai (não roda com nocaute, malote ou alarme)
		local ok, err = pcall(Cutscenes.Orbit, nil, Config.Cutscenes.Orbit.Seconds)
		if not ok then
			warn("[ClientMain] Orbit falhou:", err)
		end
	elseif kind == "Robbed" and type(data) == "table" and data.shopId == Config.Cofrao.Id then
		return -- o cofre do Banco fica aberto por poucos segundos: nada de quadrinho nem letreiro por cima (o CofraoGame mostra)
	elseif kind == "Robbed" and type(data) == "table" then
		heistShop = data.shopId
		-- golpe grande pela primeira vez: a cena em quadrinhos e, quando ela acaba, o aviso do roubo
		local big = Config.BigHeists[data.shopId] ~= nil
		if big and data.first == true then
			local okComic, played = pcall(Comic.Play, data.shopId, showHeistTitle)
			if okComic and played == true then
				return
			elseif not okComic then
				warn("[ClientMain] Comic falhou:", played)
			end
		end
		-- a cena do roubo está passando: ela põe o aviso na hora dela
		local okScene, scene = pcall(RobberyFX.Robbed, data.shopId, showHeistTitle)
		if okScene and scene == true then
			return
		elseif not okScene then
			warn("[ClientMain] a cena do roubo falhou:", scene)
		end
		-- o malote foi para a mão: o aviso e, na primeira vez nesta loja, a volta de câmera de 1,5 s
		local ok, err = pcall(showHeistTitle)
		if not ok then
			warn("[ClientMain] o aviso do roubo falhou:", err)
		end
		if data.first == true and not big then
			local okCut, errCut = pcall(Cutscenes.Heist, Config.Cutscenes.Heist.Seconds)
			if not okCut then
				warn("[ClientMain] Heist falhou:", errCut)
			end
		end
	elseif kind == "TreadmillLevel" and type(data) == "table" then
		-- nível novo da esteira: a festa na tela; no último, também o aviso da velocidade máxima
		local ok, err = pcall(TreadmillRun.Level, data)
		pcall(SpeedFeel.Level, data.stage)
		if not ok then
			warn("[ClientMain] nível da esteira falhou:", err)
		end
		local level, speed = tonumber(data.level) or 0, tonumber(data.speed) or 0
		if level >= Config.Treadmill.MaxLevel or not treadRunLoaded or not ok then
			toast(if level >= Config.Treadmill.MaxLevel
				then Locale.T("TREADMILL_LEVEL_MAX", { speed = kmh(speed) })
				else Locale.T("TREADMILL_LEVEL_UP", { per = kmh(Config.Treadmill.Per) }), "good")
		end
	elseif kind == "Unlocked" and type(data) == "table" and type(data.shopId) == "string" then
		-- estabelecimento novo: só se o jogador está na praça (a compra é no Ferro-Velho); fecha o painel antes
		local ok, started = pcall(Cutscenes.Show, data.shopId, Config.Cutscenes.Show.Seconds)
		if ok and started then
			pcall(PanelKit.CloseCurrent)
		elseif not ok then
			warn("[ClientMain] Show falhou:", started)
		end
	end
end)

---------------------------------------------------------------------
-- Painéis: o MENU, com um ladrilho para cada um, a LOJA e o balcão do Ferro-Velho (ProximityPrompt)
---------------------------------------------------------------------
-- abrir painel antes do primeiro State: avisa "Carregando…" e abre quando o State chegar (se foi há pouco)

requestOpen = function(which: string)
	if latestState == nil then
		-- um "Carregando…" só, mesmo apertando várias vezes
		if not (pendingOpen and os.clock() - pendingOpen.At <= Config.UI.Panel.PendingOpenWindow) then
			toast(Locale.T("LOADING"), "info")
		end
		pendingOpen = { Which = which, At = os.clock() }
		return
	end
	if which == "Base" then
		BasePanel.Open(latestState)
	else
		JunkShop.Open(latestState)
	end
end

local panelsOk, panelsErr = pcall(function()
	PanelKit.Init(playerGui, toast)
	BasePanel.Update(latestState)
	JunkShop.Update(latestState)
	PhonePanel.OnTake = Missions.Take
	SettingsPanel.OnFeedback = FeedbackPanel.Open
	Hud.OnStore = StorePanel.Toggle
	-- o que cada ladrilho do MENU abre (o dos presentes é do Gifts, o dos amigos do FriendSeat e o da quadrilha do GangPanel: cada um liga o seu)
	local on = Hud.On
	on.Base = function() -- em casa (ou na esteira), as melhorias; na rua, as setas levam até lá
		local index = if type(latestState) == "table" then latestState.PlotIndex else nil
		if not RouteGuide.Playing() or player:GetAttribute("Treading") == true or require(script.Parent:WaitForChild("Wayfinder")).Home(index) then
			requestOpen("Base")
		else
			RouteGuide.Mark("Base")
			toast(Locale.T("MENU_HOME"), "info")
		end
	end
	for _, tab in { "Heists", "Missions", "Card" } do
		on[tab] = function()
			PhonePanel.Show(tab)
		end
	end
	on.Album = function()
		ShelfPanel.Open(latestState)
	end
	on.Dance = DanceWheel.Toggle
	on.Settings = SettingsPanel.Open
	Hud.OnMenu = PhonePanel.Toggle
	if MenuPanel.Start then
		MenuPanel.Start() -- o botão passa a abrir o MENU
		MenuPanel.Update(latestState)
	end
	JunkShop.Start(function()
		requestOpen("Shop")
	end)
end)
if not panelsOk then
	warn("[ClientMain] painéis falharam:", panelsErr)
end
-- os ladrilhos das telas que outro módulo pode não trazer: sem o módulo, o ladrilho nem aparece
for tile, name in { Dispute = "DisputePanel", Garage = "RidePanel" } do
	task.spawn(function()
		local module = script.Parent:FindFirstChild(name)
		local ok, open = pcall(function()
			return if module then (require(module :: ModuleScript) :: any).Open else nil
		end)
		if not ok then
			warn("[ClientMain] " .. name .. " falhou:", open)
		elseif open then
			Hud.On[tile] = open
		end
	end)
end
if GuiService:IsTenFootInterface() then -- na TV, sem a janela do chat (a regra do Roblox para consoles)
	pcall(function()
		(game:GetService("TextChatService"):WaitForChild("ChatWindowConfiguration", 10) :: any).Enabled = false
	end)
end
-- o MENU também abre na tecla M e, no controle, no gatilho da esquerda; os golpes, na tecla P e na seta para baixo (não enquanto se escreve nem
-- quando a seta anda pelos botões; a seta para cima é dos gestos do Roblox, e as dos lados são da fuga)
UserInputService.InputBegan:Connect(function(input, taken)
	local key, free = input.KeyCode, GuiService.SelectedObject == nil
	if taken then
		return
	elseif table.find(Config.UI.Menu.Keys, key.Name) then
		if Hud.OnMenu then
			Hud.OnMenu()
		end
	elseif key == Enum.KeyCode.P or (key == Enum.KeyCode.DPadDown and free) then
		PhonePanel.Toggle()
	elseif key == DanceWheel.Button() then
		DanceWheel.Toggle()
	end
end)

---------------------------------------------------------------------
-- Mundo na tela: placas, contornos, luz por zona, efeitos, Vida no mapa, pedestres, bichinhos, clima, Natal, missões, som de fundo, o corte dos
-- modelos longe com gráficos baixos, a borda vermelha do alarme da loja, o segurar E com cara de filme e alarme (cada um sozinho:
-- um que falha não derruba os outros)
---------------------------------------------------------------------
for name, start in
	{
		WorldSigns = WorldSigns.Start,
		SpeedSigns = SpeedSigns.Start,
		RaidTip = function()
			RaidTip.Start()
		end,
		Highlights = Highlights.Start,
		ZoneLight = ZoneLight.Start,
		FX = FX.Start,
		WorldLife = WorldLife.Start,
		TrainFX = TrainFX.Start,
		NightLights = NightLights.Start,
		Pedestrians = Pedestrians.Start,
		Critters = function()
			Critters.Start(Pedestrians) -- os bichos dos pedestres leem o Pedestrians.Each
		end,
		Weather = Weather.Start,
		Natal = function()
			Natal.Start({ Host = toastHost, Order = function()
				toastCount += 1
				return toastCount
			end })
		end,
		Missions = function()
			Missions.Start({
				Host = toastHost,
				Order = function()
					toastCount += 1
					return toastCount
				end,
				Open = function()
					PhonePanel.Show("Missions")
				end,
			})
		end,
		Gifts = function() -- o botão dos presentes, o armário e o pombo-correio
			Gifts.Start({
				Host = toastHost,
				Order = function()
					toastCount += 1
					return toastCount
				end,
				Gallery = function()
					require(script.Parent:WaitForChild("GuardPanel")).Open(latestState, "Looks")
				end,
			})
		end,
		Club = function() -- a comunidade: a tela olha se a pessoa é do grupo e conta ao servidor
			Club.Start({ Host = toastHost })
		end,
		FriendSeat = function() -- o amigo: o ladrilho dele no MENU, a telinha do convite e os avisos
			(require(script.Parent:WaitForChild("FriendSeat")) :: any).Start({
				Host = toastHost, State = latestState,
				Order = function()
					toastCount += 1
					return toastCount
				end,
				Gallery = function()
					require(script.Parent:WaitForChild("GuardPanel")).Open(latestState, "Looks")
				end,
				Tag = function(text: string?)
					MenuPanel.Tag("Friends", text)
				end,
			})
		end,
		Ambience = Ambience.Start,
		ModelCull = ModelCull.Start,
		AutoGfx = function() -- mede se o aparelho está engasgando e, aí sim, liga os gráficos leves sozinho
			(require(script.Parent:WaitForChild("AutoGfx")) :: any).Start()
		end,
		ShopAlarmEdge = ShopAlarmEdge.Start,
		BodyAnim = BodyAnim.Start,
		WeaponFX = WeaponFX.Start,
		BagLife = BagLife.Start,
		EscapeFX = EscapeFX.Start,
		PoliceFX = PoliceFX.Start,
		ChaseScreen = ChaseScreen.Start,
		SpeedFeel = SpeedFeel.Start,
		RobberyFX = RobberyFX.Start,
		SoundFX = SoundFX.Start,
		TreadmillFX = TreadmillFX.Start,
		MintFX = MintFX.Start,
		BaseNear = BaseNear.Start,
		TrophyShelf = TrophyShelf.Start,
		Treasures = Treasures.Start,
		Malas = function()
			Malas.Start(Hud.News)
		end,
		Tunnel = function()
			Tunnel.Start(function(on)
				Hud.News(on, "Tunnel")
			end)
		end,
		GoldLook = GoldLook.Start,
		NameLift = function() -- o nome e o cargo por cima do cabelo, do chapéu e da coroa
			(require(script.Parent:WaitForChild("NameLift")) :: any).Start()
		end,
		DoorFX = DoorFX.Start,
		HomeInside = Home.Inside,
		HomeScene = Home.Scene,
		Floors = Home.Floors.Start,
		ScaffoldFX = function() -- a obra do próximo nível no alto de cada base, e o palete do lado da porta do dono
			require(script.Parent:WaitForChild("ScaffoldFX")).Start()
		end,
		HomeDogs = function() -- o cachorro de cada base; a casinha vazia abre o painel dos guardas
			local dogs, guards = require(script.Parent:WaitForChild("HomeDogs")), require(script.Parent:WaitForChild("GuardPanel"))
			guards.Stage = dogs.Stage -- trocou o visual: dá para filmar ele se transformando agora?
			dogs.Start(function()
				guards.Open(latestState)
			end)
		end,
		Rivals = function() -- os ladrões rivais (servidor com pouca gente)
			require(script.Parent:WaitForChild("Rivals")).Start()
		end,
		HomeKeeper = function() -- o segurança do salão: cada um com o seu jeito
			require(script.Parent:WaitForChild("HomeKeeper")).Start()
		end,
		GuardLife = function() -- os policiais e os seguranças das lojas, cada um do seu jeito
			require(script.Parent:WaitForChild("GuardLife")).Start()
		end,
		Clerks = function() -- o atendente de cada balcão, o pedreiro e o Ladrão Noel
			local clerks = require(script.Parent:WaitForChild("Clerks"))
			clerks.Start()
			Natal.Hand = function()
				return clerks.Act("Noel", "Give")
			end
		end,
		HomeToss = function() -- o ladrão voando pela porta
			require(script.Parent:WaitForChild("HomeToss")).Start()
		end,
		GateFX = GateFX.Start,
		TreadmillRun = function()
			TreadmillRun.Start(gui)
		end,
		TreadmillGames = function()
			TreadmillGames.Start(gui)
		end,
		TreadmillPicker = function() -- o quadro dos jogos, do lado da esteira
			require(script.Parent:WaitForChild("TreadmillPicker")).Start()
		end,
		MuseumGame = MuseumGame.Start,
		CofraoWorld = Cofrao.World,
		CofraoGame = function()
			Cofrao.Game(toast)
		end,
		HackGame = HackGame.Start,
		VaultLock = VaultLock.Start,
		EscapeBar = function()
			EscapeBar.Start(gui)
		end,
		RankingBoards = RankingBoards.Start,
		StartTrail = StartTrail.Start,
		StoreFX = StoreFX.Start,
		DanceWheel = function()
			DanceWheel.Start(playerGui)
		end,
		StoreOffer = StoreOffer.Start,
		NoteRain = NoteRain.Start,
		ArmoredTruck = ArmoredTruck.Start,
		ShineFX = ShineFX.Start,
		ShineStreet = ShineStreet.Start,
		ClimaFX = function()
			Hud.Clima = ClimaFX.Eta
			ClimaFX.Start()
		end,
		Scenes = Scenes.Start,
	}
do
	task.spawn(function()
		local ok, err = pcall(start)
		if not ok then
			warn("[ClientMain] " .. name .. " falhou:", err)
		end
	end)
end

-- o topo do meio, de cima para baixo: faixa do alarme, pílula do tutorial ou cartão da rota (nunca os dois), avisos (cada um desce o seguinte)
local alarmShift = 0
local tutorialShift = 0
local routeHeight = 0 -- antes da escala: virar o celular muda a escala
local raceBottom = 0 -- até onde desce o cronômetro da corrida (px)
local roboBottom = 0 -- e a vida do DELEGADO ROBÔ (nunca os dois juntos)
local function layoutTop()
	local top = UI.TOP_INSET + T.Margin
	local under = math.max(top, raceBottom, roboBottom) -- a faixa do alarme também aparece na corrida: embaixo do cronômetro
	pcall(Alarm.SetTop, under)
	local base = math.max(Hud.CenterTop(), if alarmShift > 0 then under + alarmShift else top)
	pcall(TutorialUI.SetTop, base)
	pcall(RouteGuide.SetTop, base)
	toastHost.Position = UDim2.new(0.5, 0, 0, math.max(base + math.max(tutorialShift, routeHeight * UI.currentScale()), raceBottom, roboBottom))
end
gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(layoutTop) -- virou o celular

TutorialUI.Notes = StartTrail.Guiding -- enquanto as notas mostram o caminho, as setas do chão somem
-- na lição a câmera olha para o próximo lugar, a seta vai até o botão de comprar, e a loja fecha sozinha depois da primeira arma
TutorialUI.Eye = {
	Busy = function()
		return Cutscenes.Busy() or PanelKit.IsOpen()
	end,
	Face = Cutscenes.Face, After = RouteGuide.Target, Buy = JunkShop.BuyRect,
}
Cutscenes.Toward = TutorialUI.Toward
JunkShop.Lesson = TutorialUI.Buying
do
	local tutorialStarted, tutorialStartErr = pcall(TutorialUI.Start, function(visible: boolean, height: number)
		tutorialShift = if visible then height * UI.currentScale() else 0
		layoutTop()
	end)
	if not tutorialStarted then
		warn("[ClientMain] TutorialUI falhou:", tutorialStartErr)
	end
end
if latestState ~= nil then
	pcall(TutorialUI.Update, latestState)
end

Hud.Truck = ArmoredTruck.Eta -- no último minuto, o relógio das lojas vira o do carro-forte
RouteGuide.OnCarry = Hud.SetStockHidden -- com o malote na mão, o relógio das lojas some
do
	local routeStarted, routeStartErr = pcall(RouteGuide.Start, function(visible: boolean, height: number)
		routeHeight = if visible then height else 0
		layoutTop()
	end)
	if not routeStarted then
		warn("[ClientMain] RouteGuide falhou:", routeStartErr)
	end
end

-- o nome dourado do VIP no bate-papo, e o do dono do jogo com o selo na frente (o resto da mensagem fica como o Roblox mandou)
TextChatService.OnIncomingMessage = function(message: TextChatMessage)
	local source = message.TextSource
	local from = source and Players:GetPlayerByUserId(source.UserId)
	local owner = from ~= nil and from:GetAttribute("OwnerSeal") == true
	if not from or not owner and from:GetAttribute("Vip") ~= true then
		return nil
	end
	local gold = Instance.new("TextChatMessageProperties")
	gold.PrefixText = `<font color="{Config.Store.Vip.Gold}">{if owner then "<b>[" .. Locale.T("ADM_SEAL") .. "]</b> " else ""}{message.PrefixText}</font>`
	return gold
end

-- na tela dos avisos: a do jogo fica atrás de qualquer janela aberta, e a pessoa ouviria a buzina sem ver o que é
do
	local alarmOk, alarmErr = pcall(Alarm.Start, toastGui, function(visible: boolean, height: number)
		alarmShift = if visible then height * UI.currentScale() else 0
		layoutTop()
	end)
	if not alarmOk then
		warn("[ClientMain] Alarm falhou:", alarmErr)
	end
end

-- as poças da Cidade Neon: o espirro de quem corre, o tombo do policial e a poça que enche de novo; puro enfeite (ele mesmo ouve o Event)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("PuddleFX")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] PuddleFX falhou:", err)
	end
end)

-- a corrida da avenida: as contagens na tela, os pórticos e a placa da praça (eles mesmos ouvem o Event; quem decide é o Game/Race)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RaceScreen")) :: any).Start(function(bottom: number)
			raceBottom = bottom
			layoutTop()
		end)
	end)
	if not ok then
		warn("[ClientMain] RaceScreen falhou:", err)
	end
end)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RaceFX")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] RaceFX falhou:", err)
	end
end)
-- as cenas dela (a largada, a chegada e o pódio): se falharem, a corrida continua igual, sem elas
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RaceScene")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] RaceScene falhou:", err)
	end
end)
-- >>> os VEÍCULOS que ela abre (Config.Rides): quem anda, sobe, desce e cai deles
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RideFX")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] RideFX falhou:", err)
	end
end)
-- a caixa que cai do céu com o veículo novo e o recado das taças, na coluna dos avisos do alto
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RideScene")) :: any).Start({ Host = toastHost, Order = function()
			toastCount += 1
			return toastCount
		end })
	end)
	if not ok then
		warn("[ClientMain] RideScene falhou:", err)
	end
end)
-- a garagem: quem abre é o ladrilho dela no MENU (RidePanel.Open) e o recado das taças
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RidePanel")) :: any).Start(latestState)
	end)
	if not ok then
		warn("[ClientMain] RidePanel falhou:", err)
	end
end)
-- <<<
-- o DELEGADO ROBÔ (sábado): o robô, os avisos no chão e a vida dele no alto da tela; depois, as cenas (sem elas, a briga continua igual)
task.spawn(function()
	local ok, err = pcall(function()
		local fight = require(script.Parent:WaitForChild("RoboFight")) :: any
		Hud.Robo, fight.Shoved = fight.Eta, RobberyFX.Shove
		fight.Start(function(bottom: number)
			roboBottom = bottom
			layoutTop()
		end)
	end)
	if not ok then
		warn("[ClientMain] RoboFight falhou:", err)
	end
end)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RoboScene")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] RoboScene falhou:", err)
	end
end)
task.spawn(function() -- e o MINI DELEGADO, no salão da casa
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RoboMini")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] RoboMini falhou:", err)
	end
end)
-- a Roda das Frutas: o giro, quem está nela, a cena do alto, o PULA! e o voo de guarda-sol (sem ela, a roda-gigante fica parada)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("WheelRide")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] WheelRide falhou:", err)
	end
end)
-- o labirinto do Bairro Nobre: a cerca falsa que sacode e a cerca que não tapa a câmera (sem ele no mapa, nada roda)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("MazeFX")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] MazeFX falhou:", err)
	end
end)

-- o bilhete do próximo prêmio, dentro do MENU; ele mesmo ouve o State e as entregas
task.spawn(function()
	local ok, err = pcall(function()
		local NextPrize = require(script.Parent:WaitForChild("NextPrize")) :: any
		NextPrize.Start({ Open = requestOpen, Close = MenuPanel.Close })
		NextPrize.Update(latestState);
		(require(script.Parent:WaitForChild("NextSources")) :: any).Start(NextPrize) -- o cartão, a senha do dia e o túnel
		Remotes:WaitForChild("State").OnClientEvent:Connect(NextPrize.Update)
		Remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
			if kind == "Delivered" then
				NextPrize.Delivered(data)
			end
		end)
	end)
	if not ok then
		warn("[ClientMain] NextPrize falhou:", err)
	end
end)
-- a VINGANÇA: o cartaz de PROCURADO, o do portão do marcado, o carimbo no malote e a foto no mural (sem ela, o extra continua valendo)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("RevengeFX")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] RevengeFX falhou:", err)
	end
end)
-- a DELEGACIA DA AVENIDA: a cela, o desafio e as cenas de quem a polícia derrubou com malote (sem ela, o servidor decide igual)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("JailScene")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] JailScene falhou:", err)
	end
end)
-- a SENHA DO DIA do Barão Toucinho: o porco vivo da praça e a tela dele (sem ela, o porco fica parado e o botão dele não abre nada)
task.spawn(function()
	local ok, err = pcall(function()
		local code = require(script.Parent:WaitForChild("CodeGame")) :: any
		Remotes:WaitForChild("State").OnClientEvent:Connect(function(snapshot: any)
			code.SetSnapshot(if type(snapshot) == "table" then snapshot.Code else nil)
		end)
		code.SetSnapshot(if type(latestState) == "table" then latestState.Code else nil)
		code.Start(toast)
	end)
	if not ok then
		warn("[ClientMain] CodeGame falhou:", err)
	end
end)
task.spawn(function() -- os porquinhos que ela ganhou, em cima do cofre da casa
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("CodeHome")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] CodeHome falhou:", err)
	end
end)
-- o cartão do ladrão: a plaquinha das 18 portas, o arremesso na saída do roubo e os avisos (quem decide de quem é a porta é o Game/Cards)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("CardFX")) :: any).Start({
			Host = toastHost,
			Order = function()
				toastCount += 1
				return toastCount
			end,
			Open = function(style: string?)
				PhonePanel.Show("Card", style)
			end,
		})
	end)
	if not ok then
		warn("[ClientMain] CardFX falhou:", err)
	end
end)
-- a quadrilha: a aba dela no mural dos golpes, o cartão de convite e os avisos (quem decide é o Game/Gangs)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("GangPanel")) :: any).Start({
			Host = toastHost,
			Order = function()
				toastCount += 1
				return toastCount
			end,
		})
		Hud.On.Gang = function()
			PhonePanel.Show("Gang")
		end
	end)
	if not ok then
		warn("[ClientMain] GangPanel falhou:", err)
	end
end)
-- a marca dela no mundo: o remendo no malote, a bandeira no portão e o emblema na placa da base
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("GangMarks")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] GangMarks falhou:", err)
	end
end)
-- e as duas cenas dela: o toque no alto quando alguém entra, e o baú da semana abrindo
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("GangFX")) :: any).Start({ Host = toastHost })
	end)
	if not ok then
		warn("[ClientMain] GangFX falhou:", err)
	end
end)
-- o recado do dono do jogo, no alto da tela de todos; e o painel dele, que só abre para quem o servidor marcou
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("AdminNote")) :: any).Start({ Host = toastHost, Order = function()
			toastCount += 1
			return toastCount
		end })
		local panel = require(script.Parent:WaitForChild("AdminPanel")) :: any
		panel.Start()
		Hud.On.Owner = panel.Open
	end)
	if not ok then
		warn("[ClientMain] o painel do dono falhou:", err)
	end
end)
-- o boa noite, ladrão: a plaquinha do MENU, a cena de dormir no dinheiro, o cartão de HOJE e AMANHÃ, e o convite do canto
task.spawn(function()
	local ok, err = pcall(function()
		local bed = require(script.Parent:WaitForChild("Bedtime")) :: any
		bed.Start()
		Hud.On.Night = if (require(Shared:WaitForChild("BedtimeBook")) :: any).On then bed.Open else nil
	end)
	if not ok then
		warn("[ClientMain] o boa noite falhou:", err)
	end
end)
-- alguém deu um item da LOJA para esta pessoa: a caixa abre no alto, com o nome de quem deu
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("StoreGift")) :: any).Start({ Host = toastHost, Order = function()
			toastCount += 1
			return toastCount
		end })
	end)
	if not ok then
		warn("[ClientMain] StoreGift falhou:", err)
	end
end)
-- entrar no Ferro-Velho: a cena antes do painel e o gambá que vende lá (no mapa e no canto do painel)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("JunkScene")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] JunkScene falhou:", err)
	end
end)
-- o passo de quem corre: as pernas que não viram ventilador e o efeito do pé de cada 10 níveis da esteira (sem ele, as pernas são as do Roblox)
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("Stride")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] Stride falhou:", err)
	end
end)
-- o álbum de figurinhas: a figurinha colando no canto a cada item novo entregue, e a festa da página fechada
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("AlbumFX")) :: any).Start({
			Host = toastHost,
			Order = function()
				toastCount += 1
				return toastCount
			end,
		})
	end)
	if not ok then
		warn("[ClientMain] AlbumFX falhou:", err)
	end
end)
-- >>> COROA (frente coroa): a coroa da avenida em cima do telhado de quem está com ela, o voo de uma casa à outra e a coroinha na cabeça
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("CrownFX")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] CrownFX falhou:", err)
	end
end)
-- o gato da máquina: a caixinha na parede, o fio na praça e o gatinho mecânico; ele ouve o aviso de que um gato acabou, e por quê
task.spawn(function()
	local ok, err = pcall(function()
		local TapFX = require(script.Parent:WaitForChild("TapFX")) :: any
		Remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
			if kind == "TapEnd" then
				TapFX.Ended(data)
			end
		end)
		TapFX.Start()
	end)
	if not ok then
		warn("[ClientMain] TapFX falhou:", err)
	end
end)
-- o tênis de ouro em cima da esteira de quem corre mais, e as pegadas douradas dele
task.spawn(function()
	local ok, err = pcall(function()
		(require(script.Parent:WaitForChild("ShoeFX")) :: any).Start()
	end)
	if not ok then
		warn("[ClientMain] ShoeFX falhou:", err)
	end
end)
-- <<< COROA
