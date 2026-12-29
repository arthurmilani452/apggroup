return function(t)
	local CB = t.require("ReplicatedStorage/Shared/CombatRules")

	local function p(o)
		local b = { Id = 1, Knocked = false, ProtectedUntil = 0, InPlaza = false, Carrying = false }
		for k, v in o or {} do
			b[k] = v
		end
		return b
	end
	local a, v = p({ Id = 1 }), p({ Id = 2 })
	t.check(CB.CanHit(a, v, 10), "caso básico")
	t.check(not CB.CanHit(a, a, 10), "não bate em si")
	t.check(not CB.CanHit(a, p({ Id = 2, InPlaza = true }), 10), "praça sem malote")
	t.check(CB.CanHit(a, p({ Id = 2, InPlaza = true, Carrying = true }), 10), "praça com malote")
	-- a praça é o círculo e a vaga do Ferro-Velho, encostada do lado de fora: quem compra no balcão está protegido, e um passo depois já não
	t.check(CB.InPlaza(0, 0) and CB.InPlaza(45, 0) and CB.InPlaza(0, -44.9) and not CB.InPlaza(45.1, 0) and not CB.InPlaza(0, -45.2), "o círculo da praça")
	t.check(CB.InPlaza(-15, -48) and CB.InPlaza(-14.6, -69) and CB.InPlaza(-21.8, -70) and CB.InPlaza(-26, -62) and CB.InPlaza(-7, -69), "na frente do balcão e da porta do ônibus")
	t.check(not CB.InPlaza(-32, -56) and not CB.InPlaza(-24, -48) and not CB.InPlaza(0, -56) and not CB.InPlaza(-29, -70) and not CB.InPlaza(-17, -83.2) and not CB.InPlaza(-17, 57) and not CB.InPlaza(26, -48.5), "nos caminhos das bases dos dois lados, atrás do ônibus, do outro lado da praça e na vaga antiga")
	t.check(not CB.CanHit(a, p({ Id = 2, Knocked = true }), 10), "tonto não leva")
	t.check(not CB.CanHit(p({ Id = 1, Knocked = true }), v, 10), "tonto não ataca")
	t.check(not CB.CanHit(p({ Id = 1, Carrying = true }), v, 10), "carregando não ataca")
	t.check(not CB.CanHit(a, p({ Id = 2, ProtectedUntil = 12 }), 10), "protegido")
	t.check(CB.CanHit(a, p({ Id = 2, ProtectedUntil = 12 }), 12), "proteção acabou")
	-- a esteira fica do lado de fora do muro: quem corre na própria não leva e não bate; ela não é esconderijo de ladrão
	t.check(not CB.CanHit(a, p({ Id = 2, Training = true }), 10), "treinando não leva")
	t.check(not CB.CanHit(p({ Id = 1, Training = true }), v, 10), "treinando não bate")
	t.check(not CB.CanHit(p({ Id = 1, Training = true }), p({ Id = 2, Training = true }), 10), "dois treinando: nada")
	t.check(CB.CanHit(a, p({ Id = 2, Training = true, Carrying = true }), 10), "com o malote nas costas a esteira não protege")
	t.check(CB.CanHit(a, p({ Id = 2, Training = true, Chased = true }), 10), "visto roubando a esteira não protege")
	t.check(CB.CanHit(a, p({ Id = 2, Chased = true }), 10) and CB.CanHit(p({ Id = 1, Chased = true }), v, 10), "Chased sozinho não muda nada")
	local combat = t.readFile("avenida/src/ServerScriptService/Game/Combat.luau")
	t.check(string.find(combat, "return CombatRules.InPlaza(root.Position.X, root.Position.Z)", 1, true) ~= nil, "o servidor usa esta conta")
	t.check(string.find(combat, "Training = Registry.Treadmill ~= nil and Registry.Treadmill.Training(player)", 1, true) ~= nil
		and string.find(combat, 'Chased = player:GetAttribute("Chased") == true', 1, true) ~= nil, "o servidor diz quem treina e quem foi visto")

	-- a primeira volta da lição, da loja até a primeira entrega: com o malote nas costas o novato não pode revidar, então ninguém bate nele, e ele não bate em ninguém
	local Steps = t.require("ReplicatedStorage/Shared/Config").Start.Steps
	t.check(CB.Learning(1, nil) and CB.Learning(Steps, "shop") and CB.Learning(2, "loot"), "da loja até a primeira entrega")
	t.check(not CB.Learning(Steps + 1, "shop") and not CB.Learning(99, nil) and not CB.Learning(nil, "shop"), "entregou (ou ninguém disse o passo): vale tudo")
	t.check(not CB.Learning(2, "invasion") and not CB.Learning(2, "treasure"), "com o que é de outra pessoa nas costas ele é um ladrão como os outros")
	t.check(not CB.CanHit(a, p({ Id = 2, Learning = true, Carrying = true }), 10), "ninguém derruba o novato no primeiro malote dele")
	t.check(not CB.CanHit(p({ Id = 1, Learning = true }), v, 10), "e ele não bate em ninguém enquanto isso")
	t.check(string.find(combat, 'Learning = CombatRules.Learning(player:GetAttribute("Tutorial"), if bag then bag.Kind else nil)', 1, true) ~= nil, "o servidor diz quem está aprendendo")

	-- a espera: a mesma arma, o Cooldown dela; outra, o SwapWait desde o último golpe
	t.check(CB.Ready({}, "Pistola", 10), "quem ainda não bateu, bate")
	t.check(not CB.Ready({ Soco = 10 }, "Soco", 10.4) and CB.Ready({ Soco = 10 }, "Soco", 10.5), "a mesma arma: o intervalo dela")
	t.check(not CB.Ready({ BazucaGrana = 10 }, "EscopetaEspuma", 10.7) and CB.Ready({ BazucaGrana = 10 }, "EscopetaEspuma", 10.8), "trocou de arma: espera o golpe de antes acabar")
	t.check(CB.Ready({ LancaRede = 10 }, "TacoAluminio", 10.8) and not CB.Ready({ LancaRede = 10, TacoAluminio = 10.8 }, "LancaRede", 12), "a rede ainda serve para prender e bater com outra, e continua descansando")
	t.check(CB.Ready({ BazucaGrana = 10 }, "EscopetaEspuma", 10.7, 0.85), "com a folga da rede")
	-- os degraus de minério têm a mão mais ligeira: 3% a menos de espera em cada um depois do Ferro
	t.check(not CB.Ready({ TacoAluminio = 10 }, "TacoAluminio", 10.98, 1, 3) and CB.Ready({ TacoAluminio = 10 }, "TacoAluminio", 10.98, 1, 4) and not CB.Ready({ TacoAluminio = 10 }, "TacoAluminio", 10.84, 1, 8)
		and CB.Ready({ TacoAluminio = 10 }, "TacoAluminio", 10.86, 1, 8), "no Aço 0,97 s e no Diamante 0,85 s")
	t.check(not CB.Ready({ BazucaGrana = 10 }, "Pistola", 10.75, 1, 8), "trocar de arma não fica mais rápido")
	-- no policial, no segurança e no cachorro o golpe entra no ritmo de antes
	t.eq(CB.Land(nil, "Soco", 8, 5), 5, "o primeiro, na hora")
	t.eq(CB.Land({ Weapon = "Soco", At = 5 }, "Soco", 3, 5.3), 5.3, "até o Ferro nada muda")
	t.eq(CB.Land({ Weapon = "Soco", At = 5 }, "Soco", 8, 5.425), 5.5, "no Diamante ele espera o ritmo de antes")
	t.eq(CB.Land({ Weapon = "Soco", At = 5 }, "Soco", 8, 9), 9, "e quem parou bate na hora")
	t.eq(CB.Land({ Weapon = "Soco", At = 5 }, "Pistola", 8, 5.1), 5.1, "outra arma não espera por ele")
	-- o degrau da mão: a ferramenta, ou a luva
	local function body(id, star, fist)
		local tool = if id then { GetAttribute = function(_, k) return if k == "Star" then star else id end } else nil
		return { FindFirstChildOfClass = function() return tool end, GetAttribute = function(_, k) return if k == "Fist" then fist else nil end }
	end
	t.eq(CB.Star(body("Pistola", 6, 2), "Pistola") .. CB.Star(body(nil, nil, 7), "Soco") .. CB.Star(body("Pistola", 6, 2), "Taco") .. CB.Star(body(nil, nil, nil), "Soco"), "6711", "o degrau da arma na mão")
	t.check(string.find(combat, "if not CombatRules.Ready(times, weaponId, now, Config.Combat.CooldownSlack, star) then", 1, true) ~= nil
		and string.find(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/AttackInput.luau"), "if not CombatRules.Ready(lastSent, weaponId, now, 1, CombatRules.Star(player.Character, weaponId)) then", 1, true) ~= nil, "o servidor e a tela usam esta conta")

	t.eq(CB.Damage("PeDeCabra", 1, false, "gate"), 66)
	t.eq(CB.Damage("PeDeCabra", 1, false, "player"), 34)
	t.eq(CB.Damage("Soco", 1, false, "gate"), 5, "no portão, o soco vale o de sempre")
	local wait = t.require("ReplicatedStorage/Shared/Formulas").WeaponWait
	t.check(math.abs(CB.Damage("PeDeCabra", 8, false, "gate") / wait("PeDeCabra", 8) - CB.Damage("PeDeCabra", 3, false, "gate") / wait("PeDeCabra", 3)) < 1e-9, "e no portão, por segundo, a estrela só conta até a 3")
	t.eq(CB.Damage("Soco", 8, false, "truck"), CB.Damage("Soco", 3, false, "truck"), "nem nos chefões")
	t.check(CB.Damage("Soco", 8, false, "guard") > CB.Damage("Soco", 3, false, "guard"), "na rua ela conta inteira")
	t.eq(CB.Damage("TacoMadeira", 1, true, "player"), 13.5, "dono em casa leva metade")
	t.eq(CB.Damage("TacoMadeira", 1, true, "guard"), 27)
	t.eq(CB.Damage("TacoMadeira", 1, true, "gate"), 15, "portão não tem metade")
	t.eq(CB.Damage("TacoMadeira", 3, false, "player"), 27 * 1.3, "estrelas")

	local o = { X = 0, Y = 0, Z = 0 }
	local look = { X = 0, Y = 0, Z = -2 } -- não é unitário
	local function deg(d)
		local r = math.rad(d)
		return { X = math.sin(r) * 3, Y = 0, Z = -math.cos(r) * 3 }
	end
	t.check(CB.InCone(o, look, deg(0), 5, 70))
	t.check(CB.InCone(o, look, deg(30), 5, 70), "30 graus acerta")
	t.check(not CB.InCone(o, look, deg(40), 5, 70), "40 graus erra")
	t.check(not CB.InCone(o, look, deg(0), 2.9, 70), "fora do alcance")
	t.check(CB.InCone(o, look, deg(0), 3, 70), "alcance inclusivo")
	t.check(CB.InCone(o, look, o, 5, 70), "alvo na origem")

	-- linha de visão (Combat.castSolid): o acordo com o PlotBuilder sobre o cercado (Task 22, decisão R18)
	local C = t.require("ReplicatedStorage/Shared/Config")
	local function piece(o)
		local b = { IsPart = true, Gate = false, Transparency = 0, CanCollide = true, Character = false }
		for k, v in o or {} do
			b[k] = v
		end
		return b
	end
	t.check(CB.SeeThrough(piece({ Transparency = 1 })), "caixa invisível que colide (cerca de madeira e alambrado): passa")
	t.check(CB.SeeThrough(piece({ Transparency = C.Combat.SeeThrough })), "invisível no limite: passa")
	t.check(not CB.SeeThrough(piece()), "peça visível que colide (parede, muro de tijolo): segura")
	t.check(not CB.SeeThrough(piece({ Transparency = 0.98 })), "quase invisível ainda segura")
	t.check(CB.SeeThrough(piece({ CanCollide = false })), "enfeite sem colisão: passa")
	t.check(not CB.SeeThrough(piece({ Gate = true, Transparency = 1 })), "portão (GatePlot) invisível: sempre segura")
	t.check(not CB.SeeThrough(piece({ Gate = true, CanCollide = false })), "portão aberto ainda é alvo")
	t.check(not CB.SeeThrough(piece({ Character = true, Transparency = 1 })), "peça de personagem/segurança: segura")
	t.check(not CB.SeeThrough(piece({ IsPart = false })), "o que não é peça: segura")

	-- Hitbox (revisão final, I1): a colisão invisível de cada modelo 3D do mapa segura golpe e tiro, como o bloco de antes
	t.check(not CB.SeeThrough(piece({ Hitbox = true, Transparency = 1 })), "Hitbox invisível que colide (carro, casa, árvore): segura")
	t.check(not CB.SeeThrough(piece({ Hitbox = true })), "Hitbox visível que colide: segura")
	t.check(CB.SeeThrough(piece({ Hitbox = true, Transparency = 1, CanCollide = false })), "Hitbox que não colide: passa")
	t.check(CB.SeeThrough(piece({ Hitbox = false, Transparency = 1 })), "caixa invisível que não se chama Hitbox (cerca, alambrado): ainda passa")
	t.check(not CB.SeeThrough(piece({ Hitbox = false, Transparency = C.Combat.WallModelAlpha })), "casca das lojas e muro com modelo (WallModelAlpha): ainda segura")
	t.check(not CB.SeeThrough(piece({ Hitbox = true, Gate = true, Transparency = 1 })), "portão continua segurando")

	-- a rede: prende 2 s, e quem saiu dela fica 8 s sem poder ser preso, por mais redes que joguem
	local net = C.Weapons.LancaRede
	local first = CB.Net(nil, net, 100)
	t.check(first ~= nil and first.Until == 102 and first.Free == 110, "prende até o 102 e livra até o 110")
	for _, at in { 100.5, 102, 105, 109.9 } do
		t.eq(CB.Net(first, net, at), nil, "aos " .. at .. " não prende de novo")
	end
	t.check(CB.Net(first, net, 110) ~= nil, "passado o tempo, pode")
	t.eq(CB.Net(nil, C.Weapons.Pistola, 100), nil, "só a rede prende")
	local stuck, last = 0, nil
	for at = 0, 120, 0.1 do -- cinco pessoas jogando rede em um só, sem parar
		local got = CB.Net(last, net, at)
		if got then
			stuck += net.Root
			last = got
		end
	end
	t.check(stuck <= 120 * 0.21, "com o servidor inteiro jogando rede, ele joga 8 de cada 10 segundos: " .. stuck)

	-- o leque da espuma, visto de cima
	local foam = C.Weapons.EscopetaEspuma
	local function fan(x, y, z)
		return CB.InFan({ X = 0, Y = 0, Z = 0 }, { X = 0, Y = -0.3, Z = -1 }, { X = x, Y = y, Z = z }, foam.Range, foam.Spread)
	end
	t.check(fan(0, 0, -19) and fan(3, 0, -14) and fan(-3, 0, -14), "pega quem está na frente e dos lados")
	t.check(not fan(9, 0, -12) and not fan(0, 0, -21) and not fan(0, 0, 6), "e não quem está de lado, longe ou atrás")
	t.check(fan(2, -2, -2) and not fan(0, 0, 3), "colado, pega de qualquer lado da frente")
	t.check(not fan(0, 12, -10), "no andar de cima não")

	---------------------------------------------------------------- a mira da tela (AttackInput) atravessa o que o tiro atravessa, e nunca aponta para trás de quem atira
	local roblox = require("@lune/roblox")
	local V3 = roblox.Vector3
	local w = require("@lune/luau").load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()(t.readFile, { lang = "pt" })
	for name, fake in { BodyAnim = { Play = function() end }, WeaponBar = { Struck = function() end, OnChange = function() end }, ArmPhoto = { Set = function() end }, Hud = {} } do
		w.fakes[name] = fake
	end
	local function solid(name: string, z: number, alpha: number, parent: any?): any
		local part = w.make("Part", parent or w.space)
		part.Name, part.Z, part.Transparency, part.CanCollide = name, z, alpha, true
		return part
	end
	local walls: { any } = {}
	w.space.Raycast = function(_, from, way, params)
		local best, at = nil, 1
		for _, wall in walls do -- cada parede é o plano z = Z
			local k = (wall.Z - from.Z) / way.Z
			if k > 0 and k < at and not table.find(params.FilterDescendantsInstances, wall) then
				best, at = wall, k
			end
		end
		return if best then { Instance = best, Position = from + way * at } else nil
	end
	local me = w.make("Model", w.space)
	local root = w.make("Part", me)
	root.Name, root.Position = "HumanoidRootPart", V3.new(0, 3, 0)
	w.services.Players.LocalPlayer.Character = me
	local eye, enemy = V3.new(0, 10, -14), V3.new(0, 3, 20) -- a câmera atrás dele, e quem ele quer acertar
	w.services.UserInputService.TouchEnabled = false
	w.services.UserInputService.GetMouseLocation = function() return roblox.Vector2.new(0, 0) end
	w.services.Workspace.CurrentCamera.ViewportPointToRay = function() return { Origin = eye, Direction = (enemy - eye).Unit } end
	local rival = w.make("Model", w.space)
	w.make("Humanoid", rival)
	w.client("AttackInput").Start(w.make("ScreenGui", w.gui))
	local function aim(list: { any }): number
		walls = list
		w.run(5)
		table.clear(w.calls)
		w.services.UserInputService.InputBegan:Fire({ KeyCode = "Unknown", UserInputType = roblox.Enum.UserInputType.MouseButton1 }, false)
		for _, call in w.calls do
			if call[1] == "Attack" then
				return math.floor(call[3].Z + 0.5)
			end
		end
		return -999
	end
	local body, sky, back = solid("UpperTorso", 20, 0, rival), solid("SkyFrontL", 3, 1), solid("FenceBack", -6, 0)
	t.eq(aim({ body }), 20, "sem nada no meio, a mira é o rival")
	t.eq(aim({ body, sky }), 20, "a parede invisível em cima do muro não segura a mira")
	t.eq(aim({ body, sky, back }), 20, "nem o muro que ficou entre a câmera e quem atira")
	t.eq(aim({ solid("Wall", 9, 0), body }), 9, "uma parede de verdade na frente dele, sim")
	t.eq(aim({ solid("Arm", -4, 0, rival), body }), -4, "gente atrás dele continua sendo alvo")
	t.eq(table.concat(w.warns, " | "), "", "nenhum erro na mira")
end
