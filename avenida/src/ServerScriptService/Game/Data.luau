--[[
	Data: salva e carrega o progresso (base segura de save):
	  • UpdateAsync com trava de sessão (dois servidores nunca mexem nos dados do mesmo jogador)
	  • várias tentativas quando o Roblox falha
	  • salva ao sair, a cada 60 s e quando o servidor fecha
	  • se o carregamento falhar, NÃO salva por cima (o progresso antigo fica seguro)
]]

local DataStoreService = game:GetService("DataStoreService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Locale = require(ReplicatedStorage.Shared.Locale)
local TreadmillPlay = require(ReplicatedStorage.Shared.TreadmillPlay)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)

local Data = {}

export type Profile = {
	Data: any,
	CanSave: boolean,
	Saving: boolean,
	Final: boolean,
	SessionMark: number, -- os.time() do último save (ou da entrada): o tempo desde então vai para o PlayTime
}

local SESSION_TIMEOUT = 150

local profiles: { [Player]: Profile } = {}
local finalSaving: { [number]: boolean } = {}
local activeSaves = 0

local store: DataStore? = nil
do
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(Config.DataStoreName)
	end)
	if ok then
		store = result
	else
		warn("[Data] DataStore indisponível:", result)
	end
end

local function defaultData()
	return {
		Wallet = 0,
		Vault = 0,
		LastSeen = 0,
		House = 1,
		Fence = 0,
		Farm = 1,
		MintLook = 0, -- o visual escolhido da máquina de dinheiro (Shared/MintLook; 0 = o do nível)
		Treadmill = { Tier = 1, Level = 0, Bar = 0 }, -- esteira de velocidade (parte D; substitui o antigo Speed, D-1)
		Stamina = 0,
		Pistons = { Ferro = 0, Aco = 0, Blindado = 0 },
		Decoders = { Comum = 0, Raro = 0, Epico = 0 },
		Parts = 0,
		Blueprints = {},
		Weapons = { Soco = 1 },
		Escape = { Smoke = 0, Banana = 0, Skate = false }, -- as ferramentas de fuga (aba "Fuga" do ferro-velho)
		PlayTime = 0,
		ProtectedUntil = 0, -- proteção pós-roubo (segundos Unix do servidor)
		ShieldUntil = 0, -- fim do escudo de novato visto pela placa (0 = sem escudo)
		Tutorial = 0,
		Trail = 0, -- o começo: as notas do caminho que ele já pegou, um bit por nota (Shared/StartRules)
		Stats = { Robberies = 0, Invasions = 0, Loot = 0, Delivered = 0, InvasionTries = 0, FirstHeistLogged = false, FirstInvasionLogged = false, ShopsRobbed = {} },
		SaveSeq = 0,
		Levels = 0, -- os 30 níveis da base (LevelRules.Migrate): 1 = o que ele tinha comprado separado já virou nível
		Week = { Key = "", Earned = 0, Heists = 0 }, -- ranking: o que ganhou e quantos roubos entregou na semana Key (RankingRules zera os dois na semana nova)
		-- a loja de Robux: o skate escolhido, festas pagas a dar, os recibos, o turbo que resta (s), se o turbo do kit já entrou, a roupa e o rastro
		-- escolhidos e o dia em que pediu para não ver mais ofertas (StoreRules). Seen = o valor que a cartela de uma mala de dinheiro mostrou quando a compra
		-- abriu; Bag = os presentes que ele pagou e ainda não chegaram em ninguém; Got = os que ele recebeu: os passes (Own) e os números das compras (Ids)
		Store = { Style = "Classico", Owed = 0, Receipts = {}, Turbo = 0, Kit = false, Outfit = "", Trail = "", Quiet = 0, Seen = {}, Bag = {}, Got = { Own = {}, Ids = {} } },
		Natal = { Day = 0, Count = 0 }, -- Natal: o dia do último presente (NatalRules.Day) e quantos já pegou
		-- Praça do mês (PlazaMonthRules): o tema da conta, o dia do último presente, quantos dias diferentes e os prêmios ganhos (para sempre)
		Plaza = { Theme = "", Day = 0, Count = 0, Own = {} },
		Trophies = { Items = {}, Paid = {} }, -- estante: cada item já entregue e o acabamento dele, e as zonas ("1" a "5") que já pagaram o prêmio
		-- os tesouros do mostruário da frente da base (TreasureRules): List = { { Item, Finish } }, e se ele já estreou
		Treasures = { List = {}, Given = false },
		Album = { Took = {} }, -- álbum de figurinhas (AlbumRules): as lojas que já deram o prêmio da página. As figurinhas são os Trophies.Items
		Night = { Money = 0, Away = 0 }, -- cofre da noite: o que espera o botão do cartão e os segundos que contaram (NightRules)
		Rebirth = { Count = 0, Left = 0 }, -- ficha limpa (RebirthRules): quantas vezes e o dinheiro que ficou para trás (o ranking continua contando)
		Missions = { Day = 0, List = {}, Kit = false }, -- as missões do dia: List = { { Kind, Goal, Have, Paid } } (Shared/MissionRules)
		Card = { Day = 0, Stamp = 0 }, -- o cartão de 7 carimbos: o dia do último e quantos já tem
		-- malas trancadas (MalaRules): List = { { Slot, Kind, Ready } } na bancada (Ready = o segundo Unix em que abre), as entregas seguidas sem
		-- mala, quantas das duas do começo já ganhou e os achados
		Malas = { List = {}, Dry = 0, Given = 0, Found = {} },
		Tunnel = { Level = 0, Digging = 0 }, -- o túnel da casa (TunnelRules): as paradas inauguradas e o segundo Unix em que fica pronta a próxima (0 = parado)
		Race = { Day = 0, Runs = 0, Best = 0 }, -- a corrida da avenida (RaceRules): quantas ele já correu no dia Day e o melhor tempo dele (0 = nenhum)
		-- a vingança (RevengeRules): quem levou dinheiro do cofre dele e até quando está marcado (List = { { Id, Name, Took, Until } }), quem já pagou
		-- e até quando não paga de novo (Paid["id"]), quantas vinganças na vida e quantas pagas no dia Day
		Revenge = { List = {}, Paid = {}, Count = 0, Day = 0, Today = 0 },
		Rated = 0, -- a nota rápida (RateRules): 0 = nunca viu o cartãozinho; 1 = viu e não respondeu; 2 = respondeu ou viu duas vezes
		Jail = { Escapes = 0, Tries = 0, Last = "" }, -- a cadeia (JailRules): fugas e prisões da vida toda, e o último desafio que caiu
		Robo = { Parts = 0, Day = 0 }, -- o DELEGADO ROBÔ (RoboRules): quantas peças do MINI DELEGADO ele já tem e o dia da última vitória com peça
		-- a senha do dia (CodeRules): Tries = os palpites do dia Day ("1352"), se abriu, quantos cofres já abriu na vida e quantos marcos já recebeu
		Code = { Day = 0, Tries = {}, Won = false, Total = 0, Marks = 0 },
		-- o cartão do ladrão (CardRules): o desenho que ele usa, os que já ganhou, os contadores dos feitos, e os prêmios de zona do dia Day (um lugar por zona)
		Mark = { Style = "Pombo", Own = {}, Counts = {}, Day = 0, Zones = 0 },
		-- a quadrilha (GangRules): o bando, a semana dos Points (o que ela fez por ele), até que baú já recebeu nela e se desligou os convites
		Gang = { Id = "", Week = "", Points = 0, Took = 0, NoInvite = false },
		-- o amanhã (TomorrowRules): se já ganhou a mala do amanhã, em quantos dias diferentes já jogou (faltar não zera) e o último deles
		Tomorrow = { Mala = false, Days = 0, Last = 0 },
		-- a entrega premiada (HaulRules): a última marca que já passou, o dia em que o dobro já saiu e o descanso do fogo (o dia, quantos sacos e desde quando)
		Haul = { Mark = 0, Twice = 0, Day = 0, Used = 0, From = 0 },
		-- o boa noite (BedtimeRules): quanto valiam as contas da vida e da semana quando o dia Day começou, se o convite de hoje já apareceu e se ele deu boa noite
		Today = { Day = 0, Key = "", Earned = 0, Delivered = 0, Level = 1, Asked = false, Slept = false },
		-- os guardas da casa (HomeGuardRules): o nível do cachorro e o do segurança (0 = não tem), o nome do cachorro e quantos ladrões eles puseram para correr
		Guards = { Dog = 0, Guard = 0, Name = 0, Out = 0 },
		-- os presentes por tempo de jogo (GiftRules): o dia, o PlayTime que ele tinha quando o dia começou, um bit por presente pego e quantos já ganhou na vida
		Gifts = { Day = 0, Base = 0, Got = 0, Count = 0 },
		Looks = { Cookies = 0, Own = {}, On = "" }, -- os visuais raros do cachorro (LookRules): os biscoitos de ouro, os que já são dele e o que está usando
		Arms = { Own = {}, On = {}, Miss = {} }, -- as armas raras (ArmRules): as que já são dele, a que cada arma está usando e as entregas seguidas sem ela
		-- o chamar amigo (FriendRules): quem o chamou para o jogo, se o prêmio dele já saiu, se falta o de quem chamou; e os amigos que ELE trouxe: no dia Day e na vida
		Friends = { By = 0, Paid = false, Owe = false, Day = 0, N = 0, Total = 0 },
		-- os gráficos leves (GfxRules): o aparelho que precisou, o degrau (0 = desligados à mão), em quantas visitas engasgou e se foi a pessoa que escolheu
		Gfx = { Key = "", Level = 0, Times = 0, Hand = false },
		-- os veículos da corrida (RideRules): as taças ganhas (o que abriu sai delas), qual ele usa ("" = nunca escolheu; "Skate") e quais já viu na garagem
		Rides = { Cups = 0, Using = "", Seen = {} },
		-- os seis mini-jogos da esteira (TreadmillPlay): o recorde de cada um (Best[jogo]) e os ouros que já deram o prêmio, uma vez na vida (Gold[jogo] = 1;
		-- Gold.All = o dos seis). Não estão aqui os que ele ainda não jogou; o TreadmillPlay.Clean conserta o que vier estragado
		Toys = { Best = {}, Gold = {} },
		-- a coroa da avenida (CrownRules): quantas vezes ele a tomou, quantos segundos ficou com ela e quando começaram as últimas notas de ouro
		Crown = { Took = 0, Seconds = 0, Gold = 0 },
		-- o gato da máquina (TapRules): quantos ele já pôs, quanto trouxeram e desde quando dá para pôr outro
		Tap = { Put = 0, Brought = 0, Ready = 0 },
		-- os vizinhos (NeighborRules): as casas de quem está fora do jogo que ele já invadiu no dia Day (os ids)
		Neighbors = { Day = 0, Done = {} },
		-- a comunidade e o like (ClubRules): se já recebeu os biscoitos de quem é do grupo, e quantas vezes viu o convite e o lembrete de curtir
		Club = { Paid = false, Asked = 0, Liked = 0 },
		-- os andares por dentro da base (FloorRules): desde quando (segundos Unix) o monte de cada um enche, do de Pedra em diante; o que não está aqui começa vazio
		Floors = { Since = {} },
	}
end

-- o save de quem entra pela primeira vez (a ficha limpa volta a ele); sempre uma tabela nova
Data.Default = defaultData

-- Completa o que faltar (inclusive dentro das subtabelas) sem mexer no que já existe
local function fill(data: any, defaults: any)
	for key, value in defaults do
		if data[key] == nil then
			data[key] = value
		elseif type(value) == "table" and type(data[key]) == "table" then
			fill(data[key], value)
		end
	end
end

local function reconcile(data: any)
	fill(data, defaultData())
	data.Toys = TreadmillPlay.Clean(data.Toys)
	TreadmillRules.Migrate(data) -- D-1: o Speed antigo vira níveis da esteira (só com Speed > 0; rodar de novo não muda nada)
	LevelRules.Migrate(data) -- casa, cercado, máquina e esteira compradas uma por uma viram o nível da base (uma vez na vida)
	LevelRules.Raise(data)
	return data
end

local function keyFor(player: Player): string
	return "u_" .. player.UserId
end

local function lockedByOther(value: any): boolean
	if type(value) ~= "table" or type(value.Session) ~= "table" then
		return false
	end
	local session = value.Session
	return session.JobId ~= game.JobId and os.time() - (tonumber(session.Time) or 0) < SESSION_TIMEOUT
end

-- Cópia funda (subtabelas também). O UpdateAsync roda a função depois de um yield: com uma cópia rasa,
-- Pistons/Weapons/Decoders... ainda apontariam para os dados vivos e poderiam ir no save mais novos que a
-- Wallet (ex.: "item comprado, dinheiro não gasto" se o servidor cair antes do próximo save).
local function deepCopy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for k, v in value do
		out[k] = deepCopy(v)
	end
	return out
end

function Data.Load(player: Player): Profile
	-- quem saiu e voltou no MESMO servidor espera o save da saída terminar
	local waited = 0
	while finalSaving[player.UserId] and waited < 40 and player.Parent do
		waited += task.wait(0.25)
	end
	local loaded, result = false, nil
	if store then
		local attempts = 6
		for attempt = 1, attempts do
			if not player.Parent then
				break
			end
			local locked = false
			local ok, err = pcall(function()
				(store :: DataStore):UpdateAsync(keyFor(player), function(old)
					if lockedByOther(old) and attempt < attempts then
						locked = true
						return nil
					end
					locked = false
					local data = reconcile(if type(old) == "table" then old else defaultData())
					data.Session = { JobId = game.JobId, Time = os.time() }
					result = data
					return data, { player.UserId }
				end)
			end)
			if ok and not locked then
				loaded = true
				break
			end
			if not ok then
				warn(("[Data] Falha ao carregar %s (tentativa %d): %s"):format(player.Name, attempt, tostring(err)))
				if RunService:IsStudio() then
					break
				end
			end
			task.wait(if locked then 3 else 2)
		end
	end
	local profile: Profile = {
		Data = if loaded and result then result else defaultData(),
		CanSave = loaded,
		Saving = false,
		Final = false,
		SessionMark = os.time(),
	}
	profiles[player] = profile
	if not loaded then
		warn("[Data] O progresso de " .. player.Name .. " NÃO será salvo nesta sessão.")
	end
	return profile
end

function Data.Get(player: Player): Profile?
	return profiles[player]
end

-- O save de quem não está neste servidor, só para olhar (nunca grava): (deu para ler?, os dados ou nil para quem nunca jogou)
function Data.Peek(userId: number): (boolean, any)
	if not store then
		return false, nil
	end
	return pcall(function()
		return (store :: DataStore):GetAsync("u_" .. userId)
	end)
end

-- Tempo de jogo somado até agora: o salvo mais o desta sessão desde o último save (escudo de novato)
function Data.PlayTimeNow(player: Player): number
	local profile = profiles[player]
	if not profile then
		return 0
	end
	return (tonumber(profile.Data.PlayTime) or 0) + math.max(0, os.time() - profile.SessionMark)
end

function Data.ActiveSaves(): number
	return activeSaves
end

function Data.Save(player: Player, isFinal: boolean?): boolean
	local profile = profiles[player]
	if not profile or not profile.CanSave or not store then
		return false
	end
	activeSaves += 1
	if isFinal then
		finalSaving[player.UserId] = true
	end
	local waited = 0
	local limit = if isFinal then 30 else 15
	while profile.Saving and waited < limit do
		waited += task.wait(0.1)
	end
	if profile.Final or not profile.CanSave or (profile.Saving and not isFinal) then
		if isFinal and not profile.Saving then
			finalSaving[player.UserId] = nil
		end
		activeSaves -= 1
		return false
	end
	profile.Saving = true
	if isFinal then
		profile.Final = true
	end
	local now = os.time()
	profile.Data.PlayTime = (tonumber(profile.Data.PlayTime) or 0) + math.max(0, now - profile.SessionMark)
	profile.SessionMark = now
	profile.Data.LastSeen = now
	profile.Data.SaveSeq = (tonumber(profile.Data.SaveSeq) or 0) + 1
	local snapshot = deepCopy(profile.Data) -- foto inteira agora, antes de qualquer yield

	local success, lostLock = false, false
	for attempt = 1, if isFinal then 5 else 3 do
		local ok, err = pcall(function()
			(store :: DataStore):UpdateAsync(keyFor(player), function(old)
				if lockedByOther(old) then
					lostLock = true
					return nil
				end
				lostLock = false
				if type(old) == "table" and (tonumber(old.SaveSeq) or 0) > snapshot.SaveSeq then
					return nil
				end
				snapshot.Session = if isFinal then nil else { JobId = game.JobId, Time = os.time() }
				return snapshot, { player.UserId }
			end)
		end)
		if ok then
			success = not lostLock
			break
		end
		warn(("[Data] Falha ao salvar %s (tentativa %d): %s"):format(player.Name, attempt, tostring(err)))
		task.wait(1)
	end
	if lostLock then
		profile.CanSave = false
		if player.Parent and not isFinal then
			player:Kick(Locale.For(player, "SAVE_OTHER_SERVER_KICK"))
		end
	end
	profile.Saving = false
	if isFinal then
		finalSaving[player.UserId] = nil
	end
	activeSaves -= 1
	return success
end

function Data.Remove(player: Player)
	profiles[player] = nil
end

return Data
