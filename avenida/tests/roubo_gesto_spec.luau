--[[
	roubo_gesto_spec: TODO botão que se segura no jogo tem o gesto dele. O teste lê o código (avenida/src e avenida/builder), acha cada ProximityPrompt que
	alguém cria e cobra: ou ele é de apertar (HoldDuration 0), ou está na lista LUGARES aqui embaixo, com um gesto próprio no Shared/RobGestures.
	BOTÃO NOVO? Se este teste falhou por causa dele: escolha o gesto (RobGestures.Keys) e ponha o lugar na lista. Sem isso o jogo não quebra: ele ganha o gesto
	de sempre (Mexe), que também é conferido aqui.
	E, em cada lugar, com o código do jogo rodando no mundo de mentira (tools/preview/telamaos):
	  - começa em até 0,1 s e para em até 0,15 s depois de soltar, em qualquer instante, de perto, de longe, de lado e de costas, na tela de quem segura e na dos outros;
	  - as mãos encostam na coisa e não dão salto, em boneco pequeno, normal e grande;
	  - quem não levou nada não comemora; o cofre não comemora (a porta abre), a roda dele gira com a mão e volta ao lugar exato;
	  - o soco e o skate não tiram as mãos do serviço; o tonto e a queda tiram;
	  - toda loja e toda vitrine: segurou, faz; soltou, para;
	  - a cena do caixa da Pastelaria, que o dono aprovou, continua a mesma (os números são do dia em que ele a viu).
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t)
	for _, name in { "CFrame", "Vector3" } do
		t.env[name] = (roblox :: any)[name]
	end
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local SHARED = "ReplicatedStorage/Shared/"
	local Config, Gestures, RobPose = t.require(SHARED .. "Config"), t.require(SHARED .. "RobGestures"), t.require(SHARED .. "RobPose")
	local RobActs = t.require(SHARED .. "RobActs")
	local make = luau.load(t.readFile("avenida/tools/preview/telamaos.luau"), { debugName = "telamaos" })()
	local function World(spec: any?): any
		return make(t.readFile, fs.isFile, function(name) return t.require(SHARED .. name) end, spec or {})
	end
	local START, STOP, SEEN = 0.1, 0.15, 0.45
	local v, c = Vector3.new, CFrame.new

	-------------------------------------------------------------------
	-- 1) os botões do jogo, lidos do código
	-------------------------------------------------------------------
	-- LUGARES[arquivo] = { segura = { [o que está escrito no HoldDuration] = quantas vezes }, botões = { [ActionKey] = lugar, ou o motivo de não ter gesto } }
	-- lugar = { segundos, tamanho da peça do botão, onde ela fica (a pessoa está do lado do +Z, no chão), solto (mora num Attachment)?, coisa = { tamanho, onde } se a coisa não é a
	-- peça do botão, toca = false (e por que) se não há em que encostar, sempre = true se ele fica mesmo com o gesto de sempre (Mexe) }
	-- chega = o arquivo é de outra frente do mesmo pacote: só conta quando ele estiver aqui
	local TAP = "é de apertar: estoura na hora"
	local LUGARES: { [string]: any } = {
		["src/ServerScriptService/Game/Shops.luau"] = { segura = { ["shop.Hold"] = 1 }, botoes = { PROMPT_ROB = { 3, v(4, 3, 2), c(0, 1.5, -1) } } },
		["src/ServerScriptService/Game/Loot.luau"] = { segura = { ["if hacked then 0 else LootRules.Hold(rarity)"] = 1 }, botoes = {
			PROMPT_GRAB = { 1.5, Vector3.one, c(0, 4, -1.9), coisa = { v(3.8, 3, 3.8), c(0, 4, -1.9) } }, -- por raridade: conferido mais embaixo
			PROMPT_HACK = "o Lendário é de apertar; quem está no desafio trabalha pelo HeldBy (conferido mais embaixo)",
		} },
		["src/ServerScriptService/Game/Invasion.luau"] = { segura = { hold = 1 }, botoes = {
			PROMPT_STEAL = { Config.Invasion.StealHold, v(6.72, 6.3, 5.04), c(0, 3.885, -2.52) },
			PROMPT_DECODER = { Config.Invasion.HoldDoor, v(4, 6, 0.4), c(0, 3.4, -0.2) },
			FLOOR_STEAL = { 3.6, v(5, 2.2, 5), c(0, 2.4, -2.5), sempre = true }, -- o monte de um andar de cima (Game/Floors), no pedestal: ele cata do monte
		} },
		["src/ServerScriptService/Game/Economy.luau"] = { segura = { ["Config.Economy.CollectHold"] = 1 }, botoes = {
			PROMPT_COLLECT = { Config.Economy.CollectHold, v(6.72, 6.3, 5.04), c(0, 3.885, -2.52) },
			PROMPT_SHOP = TAP,
		} },
		["src/ServerScriptService/Game/Carry.luau"] = { segura = { ["Config.Carry.PickHold"] = 1 }, botoes = { PROMPT_PICKUP = { Config.Carry.PickHold, v(1.4, 1.7, 0.9), c(0, 0.95, 0) } } },
		["src/ServerScriptService/Game/Museum.luau"] = { segura = { ["H.Hold"] = 1 }, botoes = { PROMPT_MUSEUM = { Config.BigHeists.MuseuSol.Hold, v(3.6, 5.3, 3.6), c(0, 2.65, -1.8) } } },
		["src/ServerScriptService/Game/Cofrao.luau"] = { segura = { ["B.Hold"] = 1 }, botoes = {
			PROMPT_COFRAO = { Config.BigHeists[Config.Cofrao.Id].Hold, Vector3.one, c(0, 3.6, 2.4) * CFrame.Angles(0, math.pi, 0), pessoa = 4.6, toca = false }, -- quem encosta é o bico do maçarico
		} },
		["src/ServerScriptService/Game/Natal.luau"] = { segura = { ["C.Hold"] = 1 }, botoes = { NATAL_PROMPT = { Config.Natal.Hold, Vector3.one, c(0, 3, -0.5), solto = true } } },
		["src/ServerScriptService/Game/PlazaMonth.luau"] = { segura = { ["C.Hold"] = 1 }, botoes = { PLAZA_PROMPT = { Config.PlazaMonth.Hold, Vector3.one, c(0, 1.6, -0.5), solto = true } } },
		["src/ServerScriptService/Game/DailyCode.luau"] = { segura = { ["C.Hold"] = 1 }, botoes = { PROMPT_CODE = { Config.DailyCode.Hold, Vector3.one, c(0, 3.4, -0.5), solto = true } } },
		["src/ServerScriptService/Game/Tap.luau"] = { chega = true, segura = { hold = 1 }, botoes = { -- o gato na máquina de dinheiro
			PROMPT_TAP = { 2, Vector3.one, c(0, 3, -0.5), solto = true, sempre = true },
			PROMPT_TAP_CUT = { 1, v(2.3, 2.4, 0.9), c(0, 4.4, -0.45), sempre = true },
		} },
		["builder/fruit_wheel.py"] = { segura = { ["0.35"] = 1 }, botoes = { PROMPT_WHEEL = { 0.35, Vector3.one, c(0, 2.5, -0.5), toca = false } } }, -- não há em que encostar: ele chama a cabine
	}
	local places: { [string]: any } = {}
	for _, file in LUGARES do
		for key, place in file.botoes do
			if type(place) == "table" then
				places[key] = place
			end
		end
	end

	local function files(dir: string, ending: string, out: { string }): { string }
		for _, entry in fs.readDir(dir) do
			local full = dir .. "/" .. entry
			if fs.isDir(full) then
				files(full, ending, out)
			elseif string.sub(entry, -#ending) == ending then
				table.insert(out, full)
			end
		end
		return out
	end
	local seen = {}
	for _, path in files("avenida/builder", ".py", files("avenida/src", ".luau", {})) do
		local text = t.readFile(path)
		local name = string.sub(path, #"avenida/" + 1)
		if not (string.find(text, 'Instance%.new%("ProximityPrompt"') or string.find(text, 'Inst%("ProximityPrompt"')) then
			continue
		end
		seen[name] = true
		local file = LUGARES[name] or { segura = {}, botoes = {} }
		local holds: { [string]: number } = {}
		for line in string.gmatch(text, "[^\n]+") do
			local said = if string.sub(name, -3) == ".py" then string.match(line, "HoldDuration=([%w_%.]+)") else string.match(line, "^%s*[%w_%.]+%.HoldDuration%s*=%s*(.+)$")
			if said then
				said = string.gsub(string.gsub(said, "%s*%-%-.*$", ""), "%s+$", "") -- (sem o comentário do fim da linha)
				if tonumber(said) ~= 0 then
					holds[said] = (holds[said] or 0) + 1
				end
			end
		end
		for said, count in holds do
			t.eq(count, file.segura[said] or 0, ("%s: um botão se segura (HoldDuration = %s) e não está na lista deste teste: dê um gesto a ele em RobGestures.Keys e ponha aqui"):format(name, said))
		end
		for said in file.segura do
			t.check(holds[said] ~= nil, ("%s: não há mais um botão com HoldDuration = %s: tire da lista deste teste"):format(name, said))
		end
		if next(holds) then -- os textos dele: cada um é um lugar da lista, ou é de apertar
			local keys = {}
			for line in string.gmatch(text, "[^\n]+") do
				if string.find(line, 'ActionKey"') or string.find(line, "= makePrompt%(") then
					local first = string.match(line, '= makePrompt%([^"]*"%w+"[^"]*"([A-Z_]+)"') or string.match(line, '= makePrompt%([^"]*"([A-Z_]+)"')
					if first then
						keys[first] = true
					else
						for key in string.gmatch(string.match(line, 'ActionKey"[^}]*') or "", '"([A-Z][A-Z_]+)"') do
							keys[key] = true
						end
					end
				end
			end
			if not next(keys) then -- (o texto vem numa lista: { "ActionKey", "ObjectKey" })
				for key in string.gmatch(text, '{ "([A-Z][A-Z_]+)", "[A-Z][A-Z_]+" }') do
					keys[key] = true
				end
			end
			t.check(next(keys) ~= nil, name .. ": achei o texto do botão")
			for key in keys do
				if not string.find(key, "_NAME$") then
					t.check(file.botoes[key] ~= nil, ("%s: o botão %s não está na lista deste teste"):format(name, key))
				end
			end
			for key in file.botoes do
				t.check(keys[key] == true, ("%s: o botão %s não existe mais: tire da lista deste teste"):format(name, key))
			end
		end
	end
	for name, file in LUGARES do
		t.check(seen[name] == true or file.chega == true, name .. ": não cria mais botão nenhum: tire da lista deste teste")
	end

	-- e cada um tem o gesto DELE: o de sempre é só para o que ninguém previu
	local count = 0
	for key, place in places do
		for _, rarity in if key == "PROMPT_GRAB" then { "Comum", "Raro", "Epico", "Lendario" } else { "" } do
			local act = Gestures.For(key, rarity)
			count += 1
			t.check((act == Gestures.Acts.Mexe) == (place.sempre == true), ("%s %s: tem um gesto só dele"):format(key, rarity))
		end
	end
	t.check(count >= 14, "todos os lugares conferidos")
	t.check(Gestures.For("PROMPT_HACK", "Lendario") == Gestures.Acts.VidroLendario, "quem está no desafio do Lendário faz o gesto da vitrine")
	t.check(Gestures.For("NUNCA_VISTO") == Gestures.Acts.Mexe and Gestures.For(nil, nil) == Gestures.Acts.Mexe and Gestures.For("PROMPT_GRAB", "Nova") == Gestures.Acts.Mexe, "um lugar novo faz o gesto de sempre")
	for key, name in Gestures.Keys do
		t.check(places[key] ~= nil and Gestures.Acts[name] ~= nil, key .. ": o gesto existe e o botão também")
	end

	-------------------------------------------------------------------
	-- 2) o gesto, nos dados: os quadros em ordem, as batidas com som, as mãos chegam
	-------------------------------------------------------------------
	local rows = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json")) :: any
	local joints = {}
	for name, j in rows.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]) }
	end
	for name, act in Gestures.Acts do
		for _, phase in { "Enter", "Last", "Grab", "Leave" } do
			t.check(act[phase] ~= nil, name .. ": tem a parte " .. phase)
		end
		local pose = {}
		for _, phase in { "Enter", "Work", "WorkB", "Last", "Grab" } do
			local clip = act[phase]
			local last = {}
			for _, key in if clip then clip.Keys else {} do
				for channel, value in key do
					if channel ~= "T" and channel ~= "Ease" and channel ~= "Arc" then
						t.check(key.T <= clip.Length + 1e-6 and key.T >= (last[channel] or -1), ("%s %s: %s em ordem e dentro da parte (%.2f)"):format(name, phase, channel, key.T))
						last[channel] = key.T
						pose[phase] = pose[phase] or {}
						pose[phase][channel] = value
					end
				end
			end
			for _, beat in if clip then clip.Beats or {} else {} do
				local list = (act.Sounds or {})[beat[2]] or RobActs.Sounds[beat[2]]
				t.check(list ~= nil and beat[1] <= clip.Length + 1e-6, ("%s %s: a batida %s existe e cabe"):format(name, phase, tostring(beat[2])))
				for _, sound in list or {} do
					local id = Config.Sounds[sound[1]]
					t.check(type(id) == "string" and id ~= "", ("%s: o som %s tem ID"):format(name, tostring(sound[1])))
				end
			end
		end
		-- a emenda: o Work e o WorkB acabam na pose em que a Enter acaba
		for _, phase in { "Work", "WorkB" } do
			for channel, value in pose[phase] or {} do
				local from = (pose.Enter or {})[channel] or (if type(value) == "table" and type(value[1]) == "number" then {} else nil) -- (nada dito = tudo zero)
				local same = from ~= nil and type(value) == type(from)
				if same and type(value) == "table" then
					for i, x in value do
						same = same and (if type(x) == "number" then math.abs(x - (from[i] or 0)) < 1e-6 else x == from[i])
					end
				end
				t.check(same, ("%s: o %s acaba na mesma pose em que a Enter acaba (%s)"):format(name, phase, channel))
			end
		end
		-- na frente da coisa, na altura boa: as mãos alcançam o que o gesto manda
		local high = act.High
		local frame, home, low, twist = Gestures.Layout(act, { Feet = Vector3.zero, Look = -Vector3.zAxis, Spot = v(0, high, -act.Reach), Bottom = high, Top = high, Scale = 1, Turn = 1, Walk = 0 })
		t.check(math.abs(frame.Position.Y - high) < 1e-3 and math.abs(low) < 1e-3 and math.abs(twist) < 1e-3, name .. ": na altura boa ele nem agacha nem vira")
		local rig = { Stand = rows.hip + 1, Scale = 1, Joints = joints, Low = low, Twist = twist }
		for _, phase in { "Enter", "Work", "WorkB", "Last" } do
			local miss, jump, before = 0, 0, nil :: any
			for now = 0, (if act[phase] then act[phase].Length else -1) + 1e-6, 1 / 60 do
				local state = RobPose.Solve(act, rig, phase, now, home, { Progress = 0.5 })
				miss = math.max(miss, state.Miss.R, state.Miss.L)
				if before then
					jump = math.max(jump, (state.Palms.R.Position - before.R.Position).Magnitude, (state.Palms.L.Position - before.L.Position).Magnitude)
				end
				before = state.Palms
			end
			t.check(miss < 0.7, ("%s %s: as mãos chegam onde ele manda, o tempo todo (faltam %.2f)"):format(name, phase, miss))
			t.check(jump < 1.1, ("%s %s: a mão vai, não aparece lá (%.2f studs num quadro)"):format(name, phase, jump))
		end
	end

	-------------------------------------------------------------------
	-- 3) em cada lugar, com o jogo rodando
	-------------------------------------------------------------------
	-- a distância de um ponto até a superfície da coisa (dentro dela também conta: a mão entrou no malote)
	local function gap(size: any, at: any, p: any): number
		local half, rel = size / 2, at:PointToObjectSpace(p)
		local near = v(math.clamp(rel.X, -half.X, half.X), math.clamp(rel.Y, -half.Y, half.Y), math.clamp(rel.Z, -half.Z, half.Z))
		local far = (rel - near).Magnitude
		return if far > 0 then far else math.min(half.X - math.abs(rel.X), half.Y - math.abs(rel.Y), half.Z - math.abs(rel.Z))
	end
	local function put(w: any, key: string, place: any): any
		return w.thing("Coisa", key, place[1], place[2], place[3], place.solto)
	end
	places.PROMPT_QUE_NAO_EXISTE = { 2, v(3, 3.6, 3), c(0, 1.8, -1.5) }
	for key, place in places do
		if key == "PROMPT_ROB" or key == "PROMPT_GRAB" then
			continue -- com cena: mais embaixo
		end
		local base = place.pessoa or 2.4
		-- de onde ele aperta: { x, z, giro, tamanho }
		for i, stand in { { 0.3, 0, 5, 1 }, { 0.3, 2.6, 5, 1 }, { 2, 1.2, 100, 1 }, { -1.5, 1.5, 178, 1 }, { 0.3, 0, 5, 0.7 }, { 0.3, 0, 5, 1.3 } } do
			local name = ("%s (%s)"):format(key, ({ "de perto", "de longe", "de lado", "de costas", "boneco pequeno", "boneco grande" })[i])
			local w = World()
			local me = w.person("Eu", stand[1], base + stand[2], { turn = stand[3], scale = stand[4] })
			local prompt = put(w, key, place)
			w.start()
			w.press(prompt)
			local size, at = place[2], place[3]
			local began: number?, touch, frames, jump, last: any, dark = nil, 0, 0, 0, nil, false
			w.play(place[1] * 0.75, function(now)
				if not began and w.off(me) >= SEEN then
					began = now
				end
				dark = dark or (began ~= nil and me.Character:GetAttribute("AtWork") ~= true)
				local r, l = w.hands(me)
				if now > 0.2 then
					frames += 1
					touch += if math.min(gap(size, at, r), gap(size, at, l)) < 0.55 then 1 else 0
				end
				if last then
					jump = math.max(jump, (r - last[1]).Magnitude, (l - last[2]).Magnitude)
				end
				last = { r, l }
			end)
			t.check(began ~= nil and began <= START + 1e-6, ("%s: começa em até %.2f s (%s)"):format(name, START, tostring(began)))
			t.check(place.toca == false or frames == 0 or touch / frames > 0.3, ("%s: a mão encosta na coisa (em %.0f%% do tempo)"):format(name, 100 * touch / math.max(1, frames)))
			t.check(jump < 2.5 * math.max(1, stand[4]), ("%s: a mão não dá salto (%.2f studs num quadro)"):format(name, jump))
			t.check(not dark, name .. ": quem está com as duas mãos ocupadas leva o aviso (a lanterna vai na boca)")
			w.release(prompt)
			w.play(STOP)
			t.check(w.off(me) < 0.05 and me.Character:GetAttribute("AtWork") == false, ("%s: soltou, parou (a mão ainda está a %.2f)"):format(name, w.off(me)))
			t.check(me.Root.Anchored == false, name .. ": soltou, está livre")
			t.eq(#w.props(), 0, name .. ": nada fica no ar")
			t.eq(#w.warns, 0, name .. ": nenhum aviso no Output")
		end
	end

	-------------------------------------------------------------------
	-- 4) toda loja e toda vitrine: segurou, faz; soltou em qualquer instante, para
	-------------------------------------------------------------------
	local ids = {}
	for _, list in { Config.Shops, Config.SmallShops } do
		for id, shop in list do
			if shop.Enabled ~= false then
				table.insert(ids, id)
			end
		end
	end
	table.sort(ids)
	local function begins(name: string, w: any, who: any)
		local began = nil
		w.play(START, function(now)
			began = began or (if w.off(who) >= SEEN then now else nil)
		end)
		t.check(began ~= nil, name .. ": começa em até 0,1 s")
	end
	local function ends(name: string, w: any, who: any)
		w.play(STOP)
		t.check(w.off(who) < 0.05, ("%s: soltou, parou (a mão ainda está a %.2f)"):format(name, w.off(who)))
		t.check(who.Root.Anchored == false, name .. ": soltou, está livre")
	end
	for i, id in ids do
		local w = World()
		local me = w.person("Eu", 0, -5, { turn = 180 })
		local shop = w.shop(id, 0, 0, 0)
		w.start()
		w.press(shop.Prompt)
		begins(id, w, me)
		w.play(({ 0.02, 0.2, 0.6, 1.1 })[i % 4 + 1]) -- antes de a cena abrir, no começo, no meio
		w.release(shop.Prompt)
		ends(id, w, me)
		t.eq(#w.warns, 0, id .. ": nenhum aviso no Output")
	end
	for _, rarity in { "Comum", "Raro", "Epico" } do
		for _, walking in { false, true } do
			local name = rarity .. (if walking then ", andando" else "")
			local w = World()
			local me = w.person("Eu", -1, 3.4, {})
			local shop = w.shop("Pastelaria", 60, 0, 60)
			local glass = w.item(shop, rarity, 0, 3.2, 0)
			w.start()
			if walking then
				w.walk(me, 1, 0)
			end
			w.press(glass.Prompt)
			begins(name, w, me)
			w.play(0.7)
			t.check(w.off(me) > SEEN, name .. ": continua")
			w.release(glass.Prompt)
			ends(name, w, me)
		end
	end
	-- soltar em qualquer instante, até o último: ninguém comemora, ninguém fica com a mão na coisa, na minha tela (eu, ou um amigo: aí conta de quando o
	-- servidor soube)
	for _, case in { { "PROMPT_STEAL", 3 }, { "PROMPT_QUE_NAO_EXISTE", 2 }, { "Pastelaria", 0 } } do
		for _, left in { 0.6, 0.12, 0.034 } do
			for _, friend in { false, true } do
				local w = World()
				local x, z, turn = 0, if case[2] > 0 then 2.4 else -5, if case[2] > 0 then 0 else 180
				local me = w.person("Eu", if friend then 9 else x, z, { turn = turn })
				local who = if friend then w.person("Amigo", x, z, { turn = turn }) else me
				local shop = if case[2] > 0 then nil else w.shop(case[1], 0, 0, 0)
				local prompt = if shop then nil else put(w, case[1], places[case[1]])
				w.start()
				prompt = prompt or shop.Prompt
				w.press(prompt, who)
				w.play(prompt.HoldDuration - left)
				t.check(w.off(who) > SEEN, ("%s, %s: trabalhando"):format(case[1], who.Name))
				w.release(prompt, who)
				w.play((if friend then w.lag else 0) + STOP + 0.05)
				t.check(w.off(who) < 0.05, ("%s, %s: soltou %.2f s antes do fim, parou (a mão ainda está a %.2f)"):format(case[1], who.Name, left, w.off(who)))
			end
		end
	end
	-- o amigo soltou antes do fim e apertou de novo: a cena dele abre outra vez (o soltar de antes não vale para o segurar novo)
	do
		local w = World()
		w.person("Eu", 9, -5, { turn = 180 })
		local who = w.person("Amigo", 0, -5, { turn = 180 })
		local shop = w.shop("Pastelaria", 0, 0, 0)
		w.start()
		for _ = 1, 2 do
			w.press(shop.Prompt, who)
			w.play(w.lag + 1.2)
			t.check(w.off(who) > 4, ("o amigo segura o caixa: a cena no balcão (a mão a %.2f)"):format(w.off(who)))
			w.release(shop.Prompt, who)
			w.play(w.lag + STOP + 0.05)
			t.check(w.off(who) < 0.05, "o amigo soltou: parou")
			w.play(0.5)
		end
	end
	-- e quem segurou até o fim comemora, na tela dele e na dos outros, chegue primeiro o soltar ou o estouro
	for _, first in { false, true } do
		for _, friend in { false, true } do
			local w = World({ triggerFirst = first })
			local me = w.person("Eu", if friend then 9 else 0, 2.4, {})
			local who = if friend then w.person("Amigo", 0, 2.4, {}) else me
			local prompt = put(w, "PROMPT_QUE_NAO_EXISTE", places.PROMPT_QUE_NAO_EXISTE)
			w.start()
			w.press(prompt, who)
			w.play(prompt.HoldDuration + (if friend then w.lag else 0) + 0.3)
			t.check(w.off(who) > SEEN, ("%s segurou até o fim (o estouro %s): comemora"):format(who.Name, if first then "antes do soltar" else "depois do soltar"))
			w.play(1.2)
			t.check(w.off(who) < 0.05, who.Name .. ": e o corpo volta")
		end
	end

	-------------------------------------------------------------------
	-- 5) o fim de cada um
	-------------------------------------------------------------------
	-- o malote: some do chão, vai na mão até as costas, e só aí o das costas aparece; sem entrega, ninguém comemora
	for _, given in { true, false } do
		local w = World()
		local me = w.person("Eu", 0.3, 2.6, { turn = 6 })
		local place = places.PROMPT_PICKUP
		local prompt = put(w, "PROMPT_PICKUP", place)
		w.start()
		w.press(prompt)
		w.play(place[1] + 0.1)
		local cover: any = nil
		if given then
			me.Character:SetAttribute("Carrying", 700)
			local bag = w.new("Model", me.Character)
			bag.Name = "MaloteBack"
			cover = w.new("Part", bag)
			cover.Name, cover.Size = "Body", v(1.4, 1.7, 0.9)
		end
		local arrived: number?, moved = nil, 0
		w.play(1.2, function(now)
			moved = math.max(moved, if now > 0.6 then w.off(me) else 0)
			if cover and not arrived and (cover.LocalTransparencyModifier or 0) < 1 then
				arrived = now
			end
		end)
		if given then
			t.check(arrived ~= nil and arrived > 0.2 and arrived < 0.8, ("o malote das costas aparece quando o da mão chega lá (%s)"):format(tostring(arrived)))
			t.check((cover.LocalTransparencyModifier or 0) == 0, "o malote das costas fica à vista no fim")
		else
			t.check(moved < 0.05, "não levou o malote: não comemora")
		end
		if not given then
			t.check(w.off(me) < 0.05, "não levou o malote: o corpo volta") -- (com ele nas costas, a direita vai na alça: é o jeito de carregar)
		end
	end
	-- o cofre: a roda gira com a mão e, no fim ou ao soltar, está no lugar exato (a cena da porta conta de onde ela está)
	for _, early in { false, true } do
		local w = World()
		local me = w.person("Eu", 0.5, 2.4, { turn = 4 })
		local place = places.PROMPT_STEAL
		local prompt = put(w, "PROMPT_STEAL", place)
		local safe = w.new("Model", w.new("Folder", w.space))
		safe.Name, safe.WorldPivot = "Cofre", place[3]
		local wheel = w.new("Part", safe)
		local rest = place[3] * c(1.37, 0.1, 2.5)
		wheel.Name, wheel.Size, wheel.CFrame = "Wheel_Aco_Metal", v(1.4, 1.4, 0.4), rest
		w.start()
		w.press(prompt)
		local most, slid = 0, 0
		w.play(if early then 1.5 else place[1], function()
			most = math.max(most, math.acos(math.clamp(wheel.CFrame.UpVector:Dot(rest.UpVector), -1, 1)))
			slid = math.max(slid, (wheel.CFrame.Position - rest.Position).Magnitude)
		end)
		t.check(math.deg(most) > 40 and slid < 1e-3, ("a roda do cofre gira com a mão, no eixo dela (%.0f graus)"):format(math.deg(most)))
		if early then
			w.release(prompt)
		end
		w.play(1 / 60)
		t.check((wheel.CFrame.Position - rest.Position).Magnitude < 1e-3 and wheel.CFrame.UpVector:Dot(rest.UpVector) > 0.99999, "a roda volta ao lugar exato antes de a porta abrir")
		t.check(early or me.Root.Anchored == false, "abriu o cofre: a pessoa está livre na hora (o servidor pode levá-la dali)")
		w.play(Config.RobHands.Linger + STOP)
		t.check(w.off(me) < 0.05, "abriu o cofre: sem soquinho, o corpo já é da cena da porta")
	end
	-- levado para outro lugar no fim (entrou no banco): o gesto não vai junto
	do
		local w = World()
		local me = w.person("Eu", 0.6, 4.6, { turn = 6 })
		local prompt = put(w, "PROMPT_COFRAO", places.PROMPT_COFRAO)
		w.start()
		w.press(prompt)
		w.play(places.PROMPT_COFRAO[1] + 0.05)
		me.Root.CFrame += v(0, 0, 60)
		w.play(1 / 60 + Config.RobHands.Out + 0.02)
		t.check(w.off(me) < 0.05, "levado para outro lugar: o gesto ficou para trás")
	end

	-------------------------------------------------------------------
	-- 6) quem manda no corpo
	-------------------------------------------------------------------
	-- as mãos 1 s depois de apertar (idle = sem apertar nada); aos 0,7 s toca um clipe do corpo, ou a pessoa é nocauteada
	local function hands(clip: string?, knocked: boolean?, idle: boolean?): (any, any)
		local w = World()
		local me = w.person("Eu", 0.4, 2.4, { turn = 4 })
		local prompt = put(w, "PROMPT_STEAL", places.PROMPT_STEAL)
		w.start()
		if not idle then
			w.press(prompt)
		end
		w.play(0.7)
		if clip then
			w.client.require("BodyAnim").Play(me.Character, clip, { seconds = 1 })
		end
		if knocked then
			me.Character:SetAttribute("Knocked", true)
		end
		w.play(0.3)
		local r, l = w.hands(me)
		if knocked and not idle then
			me.Character:SetAttribute("Knocked", false)
			w.play(0.5)
			t.check(me.Character:GetAttribute("AtWork") == true and w.off(me) > SEEN, "levantou com o dedo ainda no botão: volta ao serviço")
		end
		return r, l
	end
	local function apart(a: { any }, b: { any }): number
		return math.max((a[1] - b[1]).Magnitude, (a[2] - b[2]).Magnitude)
	end
	local work = { hands(nil) }
	for clip, wins in { Punch = false, Dizzy = true } :: { [string]: boolean } do
		local far = apart({ hands(clip) }, work)
		t.check(if wins then far > 0.3 else far < 0.02, ("%s: %s (as mãos mudaram %.2f)"):format(clip, if wins then "manda mais que o serviço" else "não tira a mão do serviço", far))
	end
	local far = apart({ hands(nil, true) }, { hands(nil, true, true) })
	t.check(far < 0.05, ("nocauteado: larga tudo, como quem não segurava nada (%.2f)"):format(far))
	-- parada em cima do skate, ou de um veículo da corrida (os dois ligam o atributo Skate; a peça de um se chama Skate, a do outro, Veiculo): o lugar, o quadril e
	-- as pernas são de quem a leva, e só o tronco e as mãos trabalham. Sem isso o corpo descia dele e deslizava até a coisa, e o veículo ficava em pé sozinho
	local LOW = { "LowerTorso", "RightUpperLeg", "RightLowerLeg", "RightFoot", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot" }
	for _, board in { "Skate", "Veiculo" } do
		for _, key in { "PROMPT_PICKUP", "NATAL_PROMPT", "PROMPT_CODE" } do
			for _, whose in { "eu", "outra pessoa" } do
				local function ride(hold: boolean): ({ any }, { any }, number)
					local w = World()
					local me = w.person("Eu", if whose == "eu" then 0.3 else 7, 4.4, { turn = 5 })
					local who = if whose == "eu" then me else w.person("Outro", 0.3, 4.4, { turn = 5 })
					local model = w.new("Model")
					model.Name, model.Parent = board, who.Character
					who.Character:SetAttribute("Skate", true)
					local prompt = put(w, key, places[key])
					w.start()
					w.client.require("BodyAnim").Play(who.Character, "SkateRide", { walks = true })
					w.play(0.4)
					if hold then
						w.press(prompt, who)
					end
					local seen, hands, pinned = {}, {}, 0
					w.play(places[key][1] - 0.05, function()
						local at = w.where(who)
						for _, piece in LOW do
							table.insert(seen, at[who.limbs[piece]].Position)
						end
						local r, l = w.hands(who)
						table.insert(hands, r)
						table.insert(hands, l)
						pinned += if who.Root.Anchored then 1 else 0
					end)
					return seen, hands, pinned
				end
				local name = ("parada em cima do %s, segurando %s, vista por %s"):format(board, key, if whose == "eu" then "ela mesma" else "outra pessoa")
				local rest, idle = ride(false)
				local at, busy, pinned = ride(true)
				local function most(a: { any }, b: { any }): number
					local far = 0
					for i, p in a do
						far = math.max(far, (p - b[i]).Magnitude)
					end
					return far
				end
				t.check(most(at, rest) < 0.02, ("%s: o quadril e as pernas não saem do lugar (saíram %.2f)"):format(name, most(at, rest)))
				t.eq(pinned, 0, name .. ": nada a prende")
				t.check(most(busy, idle) > SEEN, ("%s: e as mãos trabalham (%.2f)"):format(name, most(busy, idle)))
			end
		end
	end
	-- o servidor prende o corpo (o nocaute, a cadeia, o esconderijo, a cabine da roda-gigante) na mesma âncora que a tela usa: quando o gesto, ou a cena, larga a
	-- pessoa, essa fica. Se saísse, ela andava tonta só na tela dela, e aparecia longe quando o servidor a soltasse
	for mark, value in { Knocked = true, Jailed = true, Hidden = true, Wheel = 2 } :: { [string]: any } do
		for _, place in { "o cofre", "a vitrine", "o caixa" } do
			local name = ("%s segurando %s"):format(mark, place)
			local w = World()
			local me = w.person("Eu", if place == "a vitrine" then -1 else 0.4, if place == "o caixa" then 4.6 elseif place == "o cofre" then 2.8 else 3.4, {})
			local shop = w.shop("Pastelaria", if place == "o caixa" then 0 else 60, 0, if place == "o caixa" then 0 else 60)
			local glass = if place == "a vitrine" then w.item(shop, "Epico", 0, 3.2, 0) else nil
			local vault = if place == "o cofre" then put(w, "PROMPT_STEAL", places.PROMPT_STEAL) else nil
			w.start()
			local prompt = vault or (if glass then glass.Prompt else shop.Prompt)
			w.press(prompt)
			w.play(1)
			t.check(me.Root.Anchored == true, name .. ": antes, a tela a prende no lugar (sem isso este caso não prova nada)")
			me.Root.Anchored = true -- o servidor: a âncora e a marca, no mesmo quadro
			me.Character:SetAttribute(mark, value)
			local loose = 0
			w.play(0.4, function()
				loose += if me.Root.Anchored then 0 else 1
			end)
			w.release(prompt)
			w.play(0.4, function()
				loose += if me.Root.Anchored then 0 else 1
			end)
			t.eq(loose, 0, name .. ": continua presa em todos os quadros")
			t.check(mark == "Knocked" or w.off(me) < 0.05, ("%s: e o gesto a largou (%.2f)"):format(name, w.off(me))) -- (nocauteada, o que se vê é o tonto)
			me.Root.Anchored = false -- o servidor solta
			me.Character:SetAttribute(mark, nil)
			w.play(0.2)
			t.check(me.Root.Anchored == false, name .. ": o servidor soltou, ela está livre")
		end
	end
	-- e ninguém fica preso. A marca veio e saiu sem o servidor mexer na âncora: a trava que ficou por baixo dela era a desta tela, e sai com a última marca
	for _, place in { "o cofre", "o caixa" } do
		local w = World()
		local me = w.person("Eu", 0.4, if place == "o caixa" then 4.6 else 2.8, {})
		local shop = w.shop("Pastelaria", if place == "o caixa" then 0 else 60, 0, if place == "o caixa" then 0 else 60)
		local vault = if place == "o cofre" then put(w, "PROMPT_STEAL", places.PROMPT_STEAL) else nil
		w.start()
		local prompt = vault or shop.Prompt
		w.press(prompt)
		w.play(1)
		me.Character:SetAttribute("Knocked", true)
		w.play(0.2)
		w.release(prompt)
		me.Character:SetAttribute("Hidden", true)
		me.Character:SetAttribute("Knocked", false)
		w.play(0.2)
		t.check(me.Root.Anchored == true, place .. ": uma marca saiu, mas ainda há outra: continua presa")
		me.Character:SetAttribute("Hidden", nil)
		w.play(0.1)
		t.check(me.Root.Anchored == false, place .. ": saiu a última marca, e ela está livre")
	end
	do -- ela acorda ainda segurando: o gesto volta e a prende de novo. O aviso da marca pode chegar depois disso, e não solta esta trava, que é outra
		local w = World()
		local me = w.person("Eu", 0.4, 2.8, {})
		local late: { [any]: boolean } = {} -- quem ouve as marcas dela: o aviso fica guardado e só chega no fim (o Roblox pode entregar depois)
		rawset(me.Character, "AttributeChanged", {
			Connect = function(_, go: any): any
				late[go] = true
				return {
					Disconnect = function()
						late[go] = nil
					end,
				}
			end,
			Fire = function() end,
		})
		w.shop("Pastelaria", 60, 0, 60)
		local prompt = put(w, "PROMPT_STEAL", places.PROMPT_STEAL)
		w.start()
		w.press(prompt)
		w.play(1)
		me.Root.Anchored = true -- o servidor
		me.Character:SetAttribute("Knocked", true)
		w.play(0.3)
		me.Root.Anchored = false -- o servidor
		me.Character:SetAttribute("Knocked", false)
		w.play(0.6)
		t.check(me.Root.Anchored == true, "acordou segurando: o gesto volta e a prende no lugar (sem isso este caso não prova nada)")
		for go in table.clone(late) do
			go("Knocked")
		end
		t.check(me.Root.Anchored == true, "acordou segurando: o aviso atrasado não solta a trava nova")
		w.release(prompt)
		w.play(0.4)
		t.check(me.Root.Anchored == false, "acordou segurando e soltou o botão: está livre")
	end

	-------------------------------------------------------------------
	-- 7) a cena do caixa da Pastelaria: a que o dono viu e aprovou
	-------------------------------------------------------------------
	local rig = { Stand = rows.hip + 1, Scale = 1, Joints = joints }
	local act = RobActs.For("Pastelaria")
	local spot = CFrame.new(3, -5, -5.5) * CFrame.Angles(0, math.rad(150), 0)
	local HOLD = 3
	-- { instante, a raiz (3), a mão direita (3), a esquerda (3), a gaveta, o saco, a câmera (3), a lente }
	local FILM: { { number } } = {
		{ 0.1, 3, -1.808, -5.5, 1.909, -2.709, -6.611, 4.507, -2.709, -5.111, 0, 0, 12.202, -3.137, -12.533, 64.017 },
		{ 0.25, 4.439, 3.377, -3.179, 3.246, 4.895, -4.31, 4.941, 4.895, -1.613, 0, 0, 11.868, -2.617, -12.57, 61.785 },
		{ 0.45, 6.1, 3.092, -0.5, 4.658, 2.424, -1.328, 4.534, 2.464, 0.328, 0, 0, 11.63, -2.246, -12.597, 60.198 },
		{ 0.7, 6.1, 3.092, -0.5, 6.754, 3.443, -1.769, 4.828, 3.593, 0.079, 0, 0, 8.125, 3.063, -11, 46 },
		{ 1, 6.1, 3.092, -0.5, 5.065, 3.306, -1.25, 4.958, 3.398, 0.25, 0, 0, 3.175, 2.388, -11, 46 },
		{ 1.35, 6.1, 3.092, -0.5, 6.738, 3.49, -2.16, 5.629, 4.03, 0.834, 0, 0, 6.2, 2.8, -11, 46 },
		{ 1.8, 6.1, 3.092, -0.5, 6.835, 3.43, -1.78, 4.928, 3.643, 0.104, 0, 0, 7.575, 2.988, -11, 46 },
		{ 2.3, 8.444, 3.355, -0.5, 7.735, 3.185, -1.469, 7.646, 3.23, 0.469, 0, 0, 10.604, 1.734, -11.534, 48.165 },
		{ 2.7, 7.259, 4.017, -0.5, 7.689, 5.012, -2.167, 7.689, 5.012, 1.167, 0, 0, 7.572, 1.229, -11.029, 49.428 },
		{ 2.9, 7.085, 3.691, -0.5, 8.017, 4.405, -2.207, 8.017, 4.405, 1.207, 0, 0, 6.384, 1.031, -10.831, 49.923 },
		{ 3.05, 6.431, 3.629, -0.516, 8.413, 2.848, -2.211, 8.413, 2.848, 1.18, 1.134, 0, -1.049, 2.198, -13.494, 56 },
		{ 3.25, 5.987, 3.467, -0.819, 5.267, 1.617, -2.498, 5.947, 2.107, 0.362, 1, 0.303, -1.177, 2.708, -14.771, 56 },
		{ 3.6, 5.2, 3.092, -1.1, 5.809, 1.575, -1.938, 3.623, 1.647, -2.227, 1, 0.964, -0.906, 6.008, -11.682, 41.725 },
		{ 4, 5.2, 3.092, -1.1, 2.942, 0.889, -3.016, 2.926, 1.102, -2.199, 1, 1.177, 1.195, 5.191, -12.033, 40.558 },
		{ 4.4, 5.2, 3.092, -1.1, 6.22, 4.021, -2.757, 3.797, 4.796, -0.791, 1, 1.33, 3.308, 2.146, -12.238, 41.461 },
		{ 4.8, 5.2, 3.092, -1.1, 5.148, 3.681, -2.143, 4.859, 2.15, 0.304, 1, 0.9, 3.6, 2, -11.8, 40 },
		{ 5.2, 3, -1.808, -5.5, 1.551, -2.558, -5.99, 4.149, -2.558, -4.49, 0, 0, 7, 1.6, -19, 60 },
	}
	for _, row in FILM do
		local now = row[1]
		local after = if now >= HOLD then now - HOLD else nil
		local phase, at = RobPose.At(act, now, HOLD, after)
		local s = RobPose.Solve(act, rig, phase, at, spot, { Progress = RobPose.Progress(act, now, HOLD, after) })
		local eye, lens = RobPose.Camera(act, phase, at, HOLD, 16 / 9)
		local a, b, d, e = s.Root.Position, s.Palms.R.Position, s.Palms.L.Position, eye.Position
		for i, x in { a.X, a.Y, a.Z, b.X, b.Y, b.Z, d.X, d.Y, d.Z, s.Drawer, s.Bag, e.X, e.Y, e.Z, lens } do
			t.check(math.abs(x - row[i + 1]) < 2e-3, ("a cena da Pastelaria mudou aos %.2f s (número %d: era %.3f, agora %.3f). Ela foi aprovada pelo dono: não mude"):format(now, i, row[i + 1], x))
		end
	end
	t.check(#FILM >= 12, "a cena da Pastelaria está guardada")
end
