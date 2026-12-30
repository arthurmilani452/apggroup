-- Remotes: canais entre servidor e jogadores (todos criados aqui).
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = {}

local folder = Instance.new("Folder")
folder.Name = "Remotes"

local function make(className: string, name: string): any
	local r = Instance.new(className)
	r.Name = name
	r.Parent = folder
	return r
end

Remotes.State = make("RemoteEvent", "State") -- servidor -> jogador: (snapshot) estado completo do jogador
Remotes.Buy = make("RemoteFunction", "Buy") -- jogador -> servidor: (kind, id?) -> (ok, reasonKey?)
Remotes.Attack = make("RemoteEvent", "Attack") -- jogador -> servidor: (weaponId, aimPoint?)
Remotes.Effect = make("UnreliableRemoteEvent", "Effect") -- servidor -> jogadores: (name, at, extra?) pode perder um, tanto faz
Remotes.Event = make("RemoteEvent", "Event") -- servidor -> jogador: (kind, data) não pode se perder
Remotes.Notify = make("RemoteEvent", "Notify") -- servidor -> jogador(es): (chave do texto, args, "info"|"good"|"bad")
Remotes.Alarm = make("RemoteEvent", "Alarm") -- servidor -> dono: (active, invaderName?, plotIndex?, { Id, Horn }?) o último: estão roubando a casa (Config.HomeAlarm)
Remotes.TitleDone = make("RemoteEvent", "TitleDone") -- jogador -> servidor: () saiu da tela de título
Remotes.HeistKey = make("RemoteEvent", "HeistKey") -- jogador -> servidor: (step, key) o símbolo apertado no Museu do Sol
Remotes.HackKey = make("RemoteEvent", "HackKey") -- jogador -> servidor: (id, step, a, b?) o aparelho que abre a vitrine do Lendário; step "stop" = fechou
Remotes.SendFeedback = make("RemoteFunction", "SendFeedback") -- jogador -> servidor: (stars, text) -> (ok, reasonKey?) botão de opinião

Remotes.Store = make("RemoteFunction", "Store") -- jogador -> servidor: ("Buy" | "Style" | "Pose" | "Dance" | "Wear" | "Quiet", id?) -> (ok, reasonKey?) | ("Who", item) -> (ok, reasonKey?, lista) | ("Gift" | "Hand", item, para quem) a loja de Robux
Remotes.TreadmillRun = make("RemoteEvent", "TreadmillRun") -- jogador -> servidor: (running) está correndo na esteira (o servidor confere onde ele está)
Remotes.Rebirth = make("RemoteFunction", "Rebirth") -- jogador -> servidor: ("Start" | "Stamp") -> (ok, reasonKey?, quantas?) a ficha limpa
Remotes.NightVault = make("RemoteFunction", "NightVault") -- jogador -> servidor: () -> (ok, quanto?) pegar o cofre da noite
Remotes.TreadmillPlay = make("RemoteEvent", "TreadmillPlay") -- jogador -> servidor: (número do jogo, hora do toque, valor) um toque no mini-jogo da esteira (o TreadmillReferee confere)
Remotes.TreadmillPick = make("RemoteEvent", "TreadmillPick") -- jogador -> servidor: (jogo) um botão do quadro dos jogos, do lado da esteira dele (Treadmill.OnPick)
Remotes.Escape = make("RemoteFunction", "Escape") -- jogador -> servidor: ("Smoke" | "Banana" | "Skate" | "Leave") -> (ok, reasonKey?) a fuga
Remotes.Malas = make("RemoteFunction", "Malas") -- jogador -> servidor: (lugar na bancada) -> (ok, prêmio | reasonKey?) abrir uma mala trancada
Remotes.Tunnel = make("RemoteFunction", "Tunnel") -- jogador -> servidor: ("Dig" | "Ride", parada) -> (ok, { Stop, ... } | reasonKey?) cavar ou viajar | ("Seen") -> (ok, parada inaugurada?)
Remotes.Floors = make("RemoteFunction", "Floors") -- jogador -> servidor: ("Ride", andar; 1 = o salão) -> (ok, reasonKey?, segundos?) o elevador dos andares de cima
Remotes.Missions = make("RemoteFunction", "Missions") -- jogador -> servidor: (1 a 3 | "Kit" | "Card") -> (ok, { items, stamp? }?) o prêmio das missões
Remotes.Cofrao = make("RemoteEvent", "Cofrao") -- jogador -> servidor: ("Cool") esfriar a furadeira | ("Grab", i) passou por uma pilha do Banco Cofrão
Remotes.Race = make("RemoteEvent", "Race") -- jogador -> servidor: ("Join") quero correr | ("Leave") desisti | ("Dash", hora do toque) a arrancada
Remotes.DailyCode = make("RemoteFunction", "DailyCode") -- jogador -> servidor: (dia, { 4 desenhos }) -> { Ok, Why?, Result?, Money?, State } um palpite na senha do dia
Remotes.Wheel = make("RemoteEvent", "Wheel") -- jogador -> servidor: ("Jump") pular da roda-gigante lá do alto, de guarda-sol
Remotes.Rate = make("RemoteEvent", "Rate") -- jogador -> servidor: ("Seen") o cartãozinho das estrelas apareceu | ("Stars", 1 a 5) a nota (Game/Feedback)
Remotes.Jail = make("RemoteEvent", "Jail") -- a cadeia: jogador -> servidor ("Tap", número, hora, apertou) | ("Quit", número); servidor -> jogador ("In" | "Fix" | "Out" | "Rise", dados)
Remotes.Mark = make("RemoteFunction", "Mark") -- jogador -> servidor: ("Style", desenho) -> (ok, reasonKey?) o desenho do cartão do ladrão
Remotes.HomeGuards = make("RemoteFunction", "HomeGuards") -- jogador -> servidor: ("Pet") carinho no cachorro | ("Name", número do nome) | ("Look", visual raro) -> (ok, reasonKey?)
Remotes.Arms = make("RemoteFunction", "Arms") -- jogador -> servidor: (arma, visual raro | "") -> (ok) veste um visual que já é dele; (arma, degrau) -> (existe?) manda o modelo daquele degrau para as telas
Remotes.Bedtime = make("RemoteFunction", "Bedtime") -- jogador -> servidor: ("Open") -> o cartão do boa noite, ou nil | ("Ask") -> o convite pode aparecer? (Game/Bedtime)
Remotes.Gfx = make("RemoteEvent", "Gfx") -- jogador -> servidor: (aparelho, degrau 0 a 2, à mão?) os gráficos leves que ligaram, para lembrar na próxima visita
Remotes.FirstRob = make("RemoteEvent", "FirstRob") -- jogador -> servidor: ("Touch" | "Gamepad" | "Keyboard") o botão do primeiro roubo apareceu na tela dele; ("Loaded" | "Film" | "Skip") a entrada (Game/Analytics)
Remotes.ModelFeed = make("RemoteEvent", "ModelFeed") -- jogador -> servidor: (n) já guardei a caixa n de modelos, manda outra; 0 = pode começar (Game/ModelFeed)
Remotes.Reset = make("RemoteEvent", "Reset") -- jogador -> servidor: () o "Redefinir" do menu do Roblox: voltar para a base (Game/Reset)
Remotes.Gifts = make("RemoteFunction", "Gifts") -- jogador -> servidor: (número do presente) -> (ok, { items, k }?) os presentes por tempo de jogo
-- jogador -> servidor: ("State" | "Create" | "Invite" | "Answer" | "Leave" | "Kick" | "NoInvite", ...) -> (ok, reasonKey?, args?, estado) a quadrilha
Remotes.Gangs = make("RemoteFunction", "Gangs")
Remotes.Album = make("RemoteFunction", "Album") -- jogador -> servidor: (loja) -> (ok, { prize } | reasonKey?) o prêmio de uma página fechada do álbum

-- jogador -> servidor: ("Out" | "Member") o que a tela soube do grupo | ("Take", entrou agora?) -> (ok, { cookies } | reasonKey?) | ("Seen", cartão) a comunidade
Remotes.Club = make("RemoteFunction", "Club")
Remotes.Rides = make("RemoteFunction", "Rides") -- jogador -> servidor: ("Use", veículo | "Skate") | ("Go") pulou a cena | ("Seen") abriu a garagem -> (ok, reasonKey?)
-- o painel do dono (Game/Admin): só o dono do jogo recebe resposta. Ele -> servidor: ("Look" | "Say" | "Find" | "Vip" | "Kick" | "Ban" | "Unban" | "Seal", ...);
-- servidor -> ele: ("State", estado) | ("Person", pessoa) | ("Done", ok, chave do aviso?, args?)
Remotes.Admin = make("RemoteEvent", "Admin")

folder.Parent = ReplicatedStorage

function Remotes.NotifyPlayer(player: Player, key: string, args: { [string]: any }?, kind: string?)
	Remotes.Notify:FireClient(player, key, args or {}, kind or "info")
end

function Remotes.NotifyAll(key: string, args: { [string]: any }?, kind: string?)
	Remotes.Notify:FireAllClients(key, args or {}, kind or "info")
end

return Remotes
