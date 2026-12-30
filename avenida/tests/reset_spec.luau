--[[
	Resetar volta para casa (Game/Reset): o "Redefinir" do menu do Roblox. Reset.Make com relógio, corpos e sistemas falsos: quem decide é o servidor,
	o que a pessoa fazia é desfeito com o corpo antigo ainda no lugar, o malote fica na rua, quem está preso continua preso, e a base ganha do ponto de
	nascer da praça. E na tela: o botão ligado (ClientMain) e a cena que acaba quando o corpo dela some (Cutscenes).
]]
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Reset = t.require("ServerScriptService/Game/Reset")
	local C = Config.Reset

	-- o servidor de mentira: cada pessoa tem um corpo (um número novo a cada LoadCharacter), um lugar ("casa", "praça", "rua"...) e o que está fazendo
	local function world()
		local w = { now = 1000, log = {}, notes = {}, bodies = 0, put = {}, waits = 0 }
		local function say(p, what)
			table.insert(w.log, p.name .. " " .. what .. " @" .. tostring(p.at))
		end
		w.sys = Reset.Make({
			Now = function() return w.now end,
			Body = function(p) return p.body end,
			Jailed = function(p) return p.jailed == true end,
			Undo = {
				{ "Escape", function(p)
					if p.hidden then
						p.hidden, p.at = nil, "calçada"
					end
					say(p, "solta")
				end },
				{ "Race", function(p)
					if w.broken then
						error("de propósito")
					end
					p.racing = nil
					say(p, "sai da corrida")
				end },
			},
			Bag = function(p)
				if not p.bag then
					return false
				end
				p.bag, p.bagAt = nil, p.at
				say(p, "larga o malote")
				return true
			end,
			Outside = function(p) p.inside = nil; say(p, "fora da casa") end,
			Load = function(p)
				w.bodies += 1
				p.body = w.bodies
				p.at = "praça" -- o Roblox põe no ponto de nascer
				say(p, "corpo novo")
				if w.during then
					w.during(p)
				end
			end,
			Home = function(p)
				p.at, p.homes = "casa", (p.homes or 0) + 1
				return true
			end,
			Shop = function(p)
				if p.new ~= p.body then
					return false
				end
				p.at, p.shops = "loja", (p.shops or 0) + 1
				return true
			end,
			Inside = function(p) return p.at == "casa" end,
			Astray = function(p) return p.at == "praça" end,
			Notify = function(p, key, args) table.insert(w.notes, { p.name, key, args }) end,
			Wait = function(s)
				w.now += s
				w.waits += 1
				local f = w.put[w.waits]
				if f then
					f()
				end
			end,
		})
		function w.join(name)
			w.bodies += 1
			return { name = name, body = w.bodies, at = "loja" }
		end
		function w.keys()
			local out = {}
			for i, n in w.notes do
				out[i] = n[2]
			end
			return table.concat(out, " ")
		end
		return w
	end

	-------------------------------------------------------------------
	-- o caso simples: um corpo novo, em casa, sem aviso nenhum
	-------------------------------------------------------------------
	local w = world()
	local ana = w.join("Ana")
	local old = ana.body
	t.check(w.sys.Ask(ana) == true, "o pedido vale")
	t.check(ana.body ~= old and ana.at == "casa", "corpo novo, dentro da base, mesmo com o Roblox pondo na praça")
	t.eq(#w.notes, 0, "sem malote, nenhum aviso")
	t.eq(table.concat(w.log, ", "), "Ana solta @loja, Ana sai da corrida @loja, Ana fora da casa @loja, Ana corpo novo @praça", "desfaz tudo antes de trocar o corpo")

	-------------------------------------------------------------------
	-- o respiro, e a conta dele no aviso
	-------------------------------------------------------------------
	local body = ana.body
	w.now += 3
	local ok, why = w.sys.Ask(ana)
	t.check(ok == false and why == "RESET_WAIT" and ana.body == body, "de novo logo depois: não")
	t.eq(w.notes[#w.notes][2], "RESET_WAIT")
	t.eq(w.notes[#w.notes][3].n, C.Rest - 3, "e o aviso diz quanto falta")
	w.now += C.Rest
	t.check(w.sys.Ask(ana) == true and ana.body ~= body, "depois do respiro, sim")
	local bia = w.join("Bia")
	t.check(w.sys.Ask(bia) == true, "o respiro é de cada um")
	w.sys.Forget(ana)
	t.check(w.sys.Ask(ana) == true, "quem sai e volta começa do zero")

	-------------------------------------------------------------------
	-- com o malote: fica na rua, onde ela estava, e um aviso só
	-------------------------------------------------------------------
	w = world()
	local caio = w.join("Caio")
	caio.bag = true
	t.check(w.sys.Ask(caio) == true)
	t.check(caio.bag == nil and caio.bagAt == "loja" and caio.at == "casa", "o malote cai na loja, e não em casa")
	t.eq(w.keys(), "RESET_BAG")
	-- escondido com o malote: primeiro sai do esconderijo, e o saco cai na calçada (dentro da caçamba ninguém pega)
	w.now += C.Rest
	caio.bag, caio.hidden, caio.at = true, true, "caçamba"
	t.check(w.sys.Ask(caio) == true and caio.bagAt == "calçada" and caio.hidden == nil, "o malote de quem estava escondido cai do lado de fora")

	-------------------------------------------------------------------
	-- preso continua preso; sem corpo (a tela de título) nada acontece
	-------------------------------------------------------------------
	local dora = w.join("Dora")
	dora.jailed, dora.at = true, "cela"
	local notes, log = #w.notes, #w.log
	ok, why = w.sys.Ask(dora)
	t.check(ok == false and why == "RESET_JAILED" and dora.at == "cela" and #w.log == log, "da cadeia não se sai resetando, e nada é desfeito")
	t.eq(w.notes[notes + 1][2], "RESET_JAILED")
	dora.jailed = nil
	t.check(w.sys.Ask(dora) == true, "o pedido recusado não gasta o respiro")
	local edu = w.join("Edu")
	edu.body = nil
	notes = #w.notes
	ok, why = w.sys.Ask(edu)
	t.check(ok == false and why == nil and #w.notes == notes, "sem corpo ainda: nada, e nenhum aviso")

	-------------------------------------------------------------------
	-- um erro num sistema não segura os outros; dois pedidos juntos dão um corpo só
	-------------------------------------------------------------------
	w = world()
	w.broken = true
	local fabi = w.join("Fabi")
	fabi.bag = true
	local printed = t.env.warn
	t.env.warn = function() end
	t.check(w.sys.Ask(fabi) == true and fabi.at == "casa" and fabi.bag == nil, "um passo que falha não prende ninguém")
	t.env.warn = printed
	w = world()
	local gil = w.join("Gil")
	local second
	w.during = function(p)
		w.during = nil
		second = { w.sys.Ask(p) } -- o LoadCharacter espera: outro pedido chega no meio
	end
	local before = w.bodies
	t.check(w.sys.Ask(gil) == true and second[1] == false and w.bodies == before + 1, "um corpo só")

	-------------------------------------------------------------------
	-- quem é novo nasce na frente do caixa do primeiro roubo, e o Roblox também leva o corpo dele para a praça: volta para a loja, não para casa
	do
		local w = world()
		local nova = { name = "Nova", body = 7, new = 7, at = "loja" }
		w.put[1] = function() nova.at = "praça" end
		w.sys.Born(nova, 7)
		t.check(nova.at == "loja" and nova.shops == 1 and nova.homes == nil, "o novato fica na loja em que nasceu")
		nova.body, nova.at = 8, "praça" -- o segundo corpo da visita
		w.sys.Born(nova, 8)
		t.check(nova.at == "casa" and nova.shops == 1, "e o corpo seguinte vai para casa, como o de todos")
		local source = t.readFile("avenida/src/ServerScriptService/Game/Reset.luau")
		t.check(string.find(source, "Registry.Newcomer ~= nil and Registry.Newcomer.Again(player)", 1, true) ~= nil, "no jogo de verdade quem responde é o Newcomer")
	end
	-- a base ganha: o Roblox leva o corpo para a praça depois do CharacterAdded, até duas vezes
	-------------------------------------------------------------------
	w = world()
	local hugo = w.join("Hugo")
	hugo.at = "casa"
	w.put[2] = function() hugo.at = "praça" end
	w.put[5] = function() hugo.at = "praça" end
	w.sys.Born(hugo, hugo.body)
	t.eq(hugo.at, "casa", "volta para casa")
	t.eq(hugo.homes, 2, "cada vez que ele foi levado")
	t.check(w.now - 1000 >= C.Hold and w.now - 1000 < C.Hold + 2 * C.Check, "e a vigia acaba")
	-- quem saiu andando não é puxado de volta
	w = world()
	local iris = w.join("Iris")
	iris.at = "casa"
	w.put[3] = function() iris.at = "rua" end
	w.sys.Born(iris, iris.body)
	t.check(iris.at == "rua" and iris.homes == nil, "quem saiu pelo portão segue a vida")
	-- outro corpo no meio: a vigia do antigo para
	w = world()
	local joao = w.join("Joao")
	joao.at = "casa"
	w.put[1] = function() joao.body, joao.at = 99, "praça" end
	w.sys.Born(joao, 1)
	t.check(w.waits == 1 and joao.homes == nil, "a vigia é de um corpo só")

	-------------------------------------------------------------------
	-- inscrita na corrida, esperando a perua: a inscrição cai, e o aviso diz isso e como voltar (o Reset.Init de verdade, com os outros sistemas de mentira)
	-------------------------------------------------------------------
	local function reset(marks: { [string]: any }): (string, any)
		local notes, asked = {}, nil
		local quiet = function() end
		local person: any = { marks = marks, GetAttribute = function(self, key) return self.marks[key] end }
		local function body(): any return { FindFirstChild = function() return nil end } end
		person.Character = body()
		function person:LoadCharacter() self.Character = body() end
		local Registry = {
			Remotes = { Reset = { OnServerEvent = { Connect = function(_, f) asked = f end } }, NotifyPlayer = function(who, key, _, tone)
				t.check(who == person and tone == "bad", "o aviso é de quem resetou")
				table.insert(notes, key)
			end },
			RateLimit = { Allow = function() return true end }, Escape = { Settle = quiet }, Wheel = { OnPlayerRemoving = quiet }, Zipline = { Stop = quiet },
			Race = { IsRacing = function(who) return who.marks.Racing == true end, Leave = function(who) who.marks.Racing, who.marks.RaceIn, who.left = nil, nil, true end },
			Carry = { IsCarrying = function(who) return who.marks.Bag == true end, Drop = function(who) who.marks.Bag = nil end },
			Plots = { Of = quiet, TeleportHome = quiet },
		}
		local Real = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Reset.luau"), {
			debugName = "Reset (de verdade)",
			environment = setmetatable({
				script = { Parent = { Registry = "Registry" } },
				game = { GetService = function(_, name)
					return if name == "Players" then { PlayerAdded = { Connect = quiet }, GetPlayers = function() return {} end } else { Shared = { Config = "Config" } }
				end },
				require = function(what) return if what == "Config" then Config else Registry end,
				workspace = { FindFirstChild = quiet },
				task = { wait = quiet },
				warn = function(...) error(table.concat({ ... } :: any, " ")) end,
			}, { __index = getfenv() }) :: any,
		})() :: any
		Real.Init()
		asked(person)
		return table.concat(notes, " "), person
	end
	local told, who = reset({ RaceIn = 5000 })
	t.eq(told, "RESET_RACE", "inscrita: o aviso")
	t.check(who.left and who.marks.RaceIn == nil, "e a inscrição cai mesmo")
	told, who = reset({ Racing = true })
	t.check(told == "" and who.left, "correndo: sai da corrida, que ela estava vendo")
	told, who = reset({})
	t.eq(told, "", "sem corrida: nada")
	told, who = reset({ RaceIn = 5000, Bag = true })
	t.eq(told, "RESET_RACE RESET_BAG", "inscrita e com malote: os dois avisos")
	for _, lang in { "pt", "en" } do
		local text = Strings[lang]
		t.check(string.find(text.RESET_RACE or "", text.RACE_JOIN, 1, true) ~= nil, lang .. ": o aviso diz o botão do cartão (" .. text.RACE_JOIN .. ")")
	end

	t.check(C.Rest >= 5 and C.Rest <= 15, "um respiro entre um reset e outro")
	for _, key in { "RESET_BAG", "RESET_JAILED", "RESET_WAIT", "RESET_RACE" } do
		for _, lang in { "pt", "en" } do
			t.check(#(Strings[lang][key] or "") > 0, lang .. "." .. key)
		end
	end
	-- o malote cai onde ela estava: na rua, na loja ou no salão da casa dos outros. O aviso não manda procurar na rua
	t.check(not string.find(string.lower(Strings.pt.RESET_BAG), "rua", 1, true) and not string.find(string.lower(Strings.en.RESET_BAG), "street", 1, true), "o aviso diz onde o malote ficou de verdade")
	t.check(string.find(Strings.pt.RESET_BAG, "onde você estava", 1, true) ~= nil and string.find(Strings.en.RESET_BAG, "where you were", 1, true) ~= nil, "onde ela estava")
	t.check(string.find(Strings.pt.RESET_WAIT, "{n}", 1, true) and string.find(Strings.en.RESET_WAIT, "{n}", 1, true), "o aviso diz os segundos")

	-------------------------------------------------------------------
	-- a tela: o botão do menu está ligado e manda o pedido
	-------------------------------------------------------------------
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(not string.find(main, '"ResetButtonCallback", false', 1, true), "o botão não fica mais desligado")
	local from = string.find(main, "-- >>> RESETAR", 1, true)
	local upTo = select(2, string.find(main, "-- <<< RESETAR", 1, true))
	t.check(from ~= nil and upTo ~= nil, "o bloco do ClientMain")
	local core, fired, tries, listeners = {}, 0, 0, {}
	luau.load(string.sub(main, from :: number, upTo :: number), {
		debugName = "ClientMain (resetar)",
		environment = setmetatable({
			script = {},
			task = { spawn = function(f) f() end, wait = function() end },
			Instance = { new = function(class)
				t.eq(class, "BindableEvent")
				return { Event = { Connect = function(_, f) table.insert(listeners, f) end } }
			end },
			StarterGui = { SetCore = function(_, name, value)
				tries += 1
				if tries < 3 then
					error("o núcleo ainda não carregou")
				end
				core[name] = value
			end },
			Remotes = { WaitForChild = function(_, name)
				t.eq(name, "Reset")
				return { FireServer = function() fired += 1 end }
			end },
		}, { __index = getfenv() }) :: any,
	})()
	t.check(tries == 3 and type(core.ResetButtonCallback) == "table", "tenta até o núcleo da tela aceitar")
	t.eq(#listeners, 1)
	listeners[1]()
	t.eq(fired, 1, "cada clique é um pedido ao servidor")

	-------------------------------------------------------------------
	-- a cena da pessoa acaba quando o corpo dela é trocado, e a câmera volta
	-------------------------------------------------------------------
	local film = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Cutscenes.luau")
	from = string.find(film, "local function runCinema", 1, true)
	upTo = string.find(film, "\n-- a cena de outro módulo", 1, true)
	t.check(from ~= nil and upTo ~= nil, "o runCinema")
	local player = { Character = { Name = "antigo" } }
	local camera = { CFrame = { Lerp = function(self) return self end }, FieldOfView = 70 }
	local frames, freed, ended = 0, 0, 0
	local run = luau.load("local cinemaActive = false\n" .. string.sub(film, from :: number, (upTo :: number) - 1) .. "\nreturn runCinema", {
		debugName = "Cutscenes (corpo novo)",
		environment = setmetatable({
			player = player,
			workspace = { CurrentCamera = camera },
			Enum = setmetatable({}, { __index = function() return setmetatable({}, { __index = function(_, k) return k end }) end }),
			UI = { create = function() return { Destroy = function() end } end },
			CC = { DisplayOrder = 1, Blend = 0, BarTime = 0 },
			playerGui = function() return nil end,
			calm = function() return true end,
			hold = function() end,
			restoreCamera = function() freed += 1 end,
			task = { delay = function(_, f) f() end },
			RunService = { RenderStepped = { Wait = function()
				frames += 1
				if frames == 4 then
					player.Character = { Name = "novo" } -- resetou no meio da cena
				end
				assert(frames < 50, "a cena não acabou com o corpo novo")
			end } },
			warn = function(_, err) error(err) end,
		}, { __index = getfenv() }) :: any,
	})()
	run(1, function() return camera.CFrame, nil end, nil, function() return true end, { bare = true, clock = function() return 0 end, done = function() ended += 1 end } :: any)
	t.check(frames == 4 and freed == 1 and ended == 1, "a cena acaba na hora, a câmera volta e quem a pediu é avisado")
end
