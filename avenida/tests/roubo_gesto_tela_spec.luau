--[[
	roubo_gesto_tela_spec: enquanto o botão está apertado, o boneco faz a ação de roubar. Aqui rodam o RobberyFX, o RobStage e o BodyAnim do jogo, com o
	Shops, o Loot e o RateLimit de verdade do outro lado de uma rede de mentira (tools/preview/telamaos). Um caso para cada jeito que deixava o boneco parado.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	for _, name in { "CFrame", "Vector3" } do
		t.env[name] = (roblox :: any)[name]
	end
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local make = luau.load(t.readFile("avenida/tools/preview/telamaos.luau"), { debugName = "telamaos" })()
	local function World(spec: any?): any
		return make(t.readFile, fs.isFile, function(name) return t.require("ReplicatedStorage/Shared/" .. name) end, spec or {})
	end
	local START, STOP, SEEN = 0.1, 0.15, 0.45 -- s até começar, s até parar, e o quanto a mão tem de sair do lugar (studs) para se ver

	-- segura `seconds` e diz: quando a mão saiu do lugar, por quantos quadros seguidos ela ficou parada depois disso (na emenda do gesto com a cena ela só
	-- passa pelo lugar), e quanto ela andou de um lado para o outro
	local PASSING = 6 -- 0,1 s
	local function watch(w: any, who: any, seconds: number): (number?, number, number)
		local began: number?, lazy, run = nil, 0, 0
		local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
		w.play(seconds, function(at)
			local off = w.off(who)
			if off >= SEEN and not began then
				began = at
			end
			run = if at > START + 1e-6 and off < SEEN then run + 1 else 0
			lazy = math.max(lazy, run)
			local r, l = w.hands(who)
			local a = who.Root.CFrame:PointToObjectSpace(r) - who.Root.CFrame:PointToObjectSpace(l)
			low, high = low:Min(a), high:Max(a)
		end)
		return began, lazy, (high - low).Magnitude
	end
	-- already = ela já vinha segurando: a mão não pode parar nem no primeiro quadro
	local function must(name: string, w: any, who: any, seconds: number, already: boolean?)
		local began, lazy, range = watch(w, who, seconds)
		local limit = if already then 1 / 60 else START
		t.check(began ~= nil and began <= limit + 1e-6, ("%s: a mão começa em até %.2f s (começou em %s)"):format(name, limit, if began then ("%.2f"):format(began) else "nunca"))
		t.check(lazy <= PASSING, ("%s: a mão não para no meio (%d quadros seguidos parada de %d)"):format(name, lazy, math.floor(seconds * 60)))
		t.check(range > 0.3, ("%s: as mãos trabalham, não ficam numa pose só (%.2f)"):format(name, range))
		for _, warning in w.warns do
			t.check(false, name .. ": aviso no Output: " .. warning)
		end
	end
	local function done(name: string, w: any, who: any)
		w.play(STOP)
		t.check(w.off(who) < 0.05, ("%s: soltou, parou em %.2f s (a mão ainda está a %.2f do lugar)"):format(name, STOP, w.off(who)))
	end
	-- um mundo com o caixa da Pastelaria (a pessoa na frente dele) e mais o que o caso quiser
	local function Till(spec: any?, how: any?): (any, any, any)
		local w = World(spec)
		local me = w.person("Eu", 0, -5, how or { turn = 180 })
		return w, me, w.shop("Pastelaria", 0, 0, 0)
	end

	-------------------------------------------------------------------
	-- 1) o gesto esperava a resposta do servidor
	-------------------------------------------------------------------
	do
		local w, me, shop = Till()
		w.start()
		w.press(shop.Prompt)
		must("caixa, parado na frente", w, me, 1.5)
		w.release(shop.Prompt)
		done("caixa, parado na frente", w, me)
	end
	do
		local w, me, shop = Till({ lag = 0.45 })
		w.start()
		w.press(shop.Prompt)
		must("caixa, com a internet ruim", w, me, 1.5)
	end

	-------------------------------------------------------------------
	-- 2) andando, ou no ar, a cena não abre
	-------------------------------------------------------------------
	do
		local w, me, shop = Till()
		w.start()
		w.walk(me, 2, 0) -- o dedo encostado no direcional
		w.press(shop.Prompt)
		must("caixa, andando", w, me, 1.5)
	end
	do
		local w, me, shop = Till()
		w.start()
		me.Humanoid.FloorMaterial = roblox.Enum.Material.Air
		w.press(shop.Prompt)
		must("caixa, no ar", w, me, 1.5)
	end
	do -- a cena já estava passando e a pessoa andou: ela acaba, mas o botão continua apertado
		local w, me, shop = Till()
		w.start()
		w.press(shop.Prompt)
		w.play(1)
		w.walk(me, 3, 0)
		w.play(0.35)
		must("caixa, andou no meio da cena", w, me, 0.8, true)
	end

	-------------------------------------------------------------------
	-- 3) só o caixa e a vitrine tinham gesto
	-------------------------------------------------------------------
	for _, place in {
		{ "o cofre da casa", "PROMPT_STEAL", 3, Vector3.new(4.5, 4.2, 3.4) }, { "o decodificador na porta", "PROMPT_DECODER", 1, Vector3.new(4, 6, 0.4) }, { "a máscara do museu", "PROMPT_MUSEUM", 1, Vector3.new(3, 4, 3) },
		{ "a porta do banco", "PROMPT_COFRAO", 1.2, Vector3.new(4, 4, 1) }, { "o malote no chão", "PROMPT_PICKUP", 0.5, Vector3.new(1.6, 1.8, 1.2) }, { "o meu cofre", "PROMPT_COLLECT", 0.5, Vector3.new(4.5, 4.2, 3.4) },
		{ "a senha do dia", "PROMPT_CODE", 0.3, Vector3.new(4, 3, 4) }, { "o presente do Natal", "NATAL_PROMPT", 0.5, Vector3.new(2, 5, 2) }, { "o presente da praça", "PLAZA_PROMPT", 0.5, Vector3.new(2, 2, 2) },
		{ "a roda-gigante", "PROMPT_WHEEL", 0.35, Vector3.one }, { "um lugar novo, sem gesto próprio", "PROMPT_QUE_NAO_EXISTE", 2, Vector3.new(3, 3, 3) },
	} :: { any } do
		for _, mine in { true, false } do
			local name = place[1] .. (if mine then "" else ", visto por outra pessoa")
			local w = World()
			local me = w.person("Eu", 0, -5, { turn = 180 })
			local other = w.person("Outra", 3, -5, { turn = 180 })
			local prompt = w.thing("Coisa", place[2], place[3], place[4], CFrame.new(0, place[4].Y / 2, 0))
			w.start()
			local who = if mine then me else other
			w.press(prompt, who)
			w.play(if mine then 0 else w.lag) -- a dos outros só chega com a rede
			must(name, w, who, math.min(place[3], 1.6) - 0.05)
			if place[3] > 1.7 then
				w.release(prompt, who)
				w.play(if mine then 0 else w.lag)
				done(name, w, who)
			end
		end
	end

	-------------------------------------------------------------------
	-- 4) o servidor recusava calado: apertou várias vezes seguidas, ou chegou correndo
	-------------------------------------------------------------------
	for _, item in { false, true } do
		local name = if item then "vitrine" else "caixa"
		local w, me, shop = Till()
		local glass = if item then w.item(shop, "Raro", 0, 0, 0) else shop
		w.start()
		for _ = 1, 9 do -- 7 apertos por segundo: o dedo de quem está com pressa
			w.press(glass.Prompt)
			w.play(0.07)
			w.release(glass.Prompt)
			w.play(0.07)
		end
		w.press(glass.Prompt)
		must(name .. ", depois de apertar várias vezes", w, me, 1)
		w.play(4)
		t.check((me.Character:GetAttribute("Carrying") or 0) > 0, name .. ", depois de apertar várias vezes: segurou até o fim e o roubo valeu")
	end
	do
		local w = World({ behind = 0.12 })
		local me = w.person("Eu", 0, -20, { turn = 180 })
		local shop = w.shop("Pastelaria", 0, 0, 0)
		w.start()
		w.walk(me, 0, 45)
		repeat
			w.play(1 / 60)
		until w.shown() == shop.Prompt -- o botão acabou de aparecer
		w.press(shop.Prompt)
		w.play(0.12)
		w.walk(me, 0, 0)
		w.play(4)
		t.check((me.Character:GetAttribute("Carrying") or 0) > 0, "caixa, chegou correndo: segurou até o fim e o roubo valeu")
	end

	-------------------------------------------------------------------
	-- 5) duas pessoas no mesmo item: a primeira continua segurando
	-------------------------------------------------------------------
	do
		local w, me, shop = Till()
		local other = w.person("Outra", 3, -4, { turn = 180 })
		local glass = w.item(shop, "Epico", 0, 0, 0)
		w.start()
		w.press(glass.Prompt)
		w.play(1)
		w.press(glass.Prompt, other)
		must("vitrine, com outra pessoa no mesmo item", w, me, 1.5, true)
	end

	-------------------------------------------------------------------
	-- 6) soltou no fim e apertou de novo antes de o servidor soltar o caixa
	-------------------------------------------------------------------
	do
		local w, me, shop = Till()
		w.start()
		local hold = shop.Prompt.HoldDuration
		w.press(shop.Prompt)
		w.play(hold * 0.87)
		w.release(shop.Prompt)
		w.play(0.3)
		w.press(shop.Prompt)
		w.play(0.4)
		must("caixa, apertou de novo em seguida", w, me, 1.2, true)
	end

	-------------------------------------------------------------------
	-- 7) virou a câmera no meio, com outro botão por perto: o Roblox trocava o botão e o segurar caía com o dedo ainda nele
	-------------------------------------------------------------------
	for _, place in { "caixa", "cofre" } do
		local w, me, shop = Till()
		local vault = if place == "cofre" then w.thing("Cofre", "PROMPT_STEAL", 3, Vector3.new(4.5, 4.2, 3.4), CFrame.new(0, 2.1, 12)) else nil
		local other = w.thing("Vizinho", "PROMPT_SHOP", 0, Vector3.one, CFrame.new(6, 2, if vault then 10 else -3))
		if vault then
			me.Root.CFrame += Vector3.new(0, 0, 12)
		end
		w.start()
		local prompt = vault or shop.Prompt
		w.press(prompt)
		w.play(0.5)
		w.look(other.Parent.Position)
		must(place .. ", virou a câmera segurando", w, me, 1.2, true)
		t.check(w.holding() == prompt, place .. ", virou a câmera segurando: o botão continua o mesmo")
		w.release(prompt)
		w.play(0.2)
		t.check(w.shown() == other, place .. ", soltou: o outro botão volta a aparecer")
	end

	-------------------------------------------------------------------
	-- 8) o servidor não deixa (já leva um malote): o botão enche do mesmo jeito, e o boneco faz o gesto
	-------------------------------------------------------------------
	do
		local w, me, shop = Till()
		w.start()
		me.Character:SetAttribute("Carrying", 500)
		w.play(0.4)
		local _, before = w.hands(me)
		w.press(shop.Prompt)
		w.play(START + 0.05)
		local _, after = w.hands(me) -- a direita já segura o malote: quem mostra o gesto é a esquerda
		t.check((after - before).Magnitude > SEEN, ("caixa, já com um malote nas costas: a mão livre começa (andou %.2f)"):format((after - before).Magnitude))
		must("caixa, já com um malote nas costas", w, me, 1.5, true)
	end

	-------------------------------------------------------------------
	-- 9) soltou um tiquinho antes do fim: a tela espera um instante para saber se foi até o fim, e mesmo assim as mãos param na hora
	-------------------------------------------------------------------
	for _, friend in { false, true } do
		local w = World()
		local me = w.person("Eu", 0, if friend then 14 else 5, {})
		local who = if friend then w.person("Outra", 0, 5, {}) else me
		local vault = w.thing("Cofre", "PROMPT_STEAL", 3, Vector3.new(4.5, 4.2, 3.4), CFrame.new(0, 2.1, 0))
		w.start()
		w.press(vault, who)
		w.play(3 - 0.04)
		w.release(vault, who)
		if friend then
			w.play(w.lag) -- (o aviso do servidor chega agora)
		end
		done(if friend then "cofre, um amigo que soltou a um tiquinho do fim" else "cofre, soltou a um tiquinho do fim", w, who)
	end

	-------------------------------------------------------------------
	-- 10) um golpe que empurra. Quem prende no lugar a pessoa que segura um botão é só a tela dela (o gesto, ou a cena), e o golpe manda mais: solta no mesmo
	--     quadro, ela voa, sai do alcance e o roubo para. A âncora que o servidor pôs (o nocaute) não é desta conta: fica
	-------------------------------------------------------------------
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local BAT = Vector3.new(0, Config.Combat.KnockLift, Config.Weapons.TacoMadeira.Knockback * Config.Combat.KnockSpeedPerStud) -- o Taco de Madeira
	-- a pessoa a uns 4 studs de cada coisa, de costas para o +Z, que é para onde o golpe joga
	local function Hit(place: string): (any, any, any)
		local w = World({ hits = true })
		local me = w.person("Eu", if place == "vitrine" then -1 else 0, if place == "caixa" then 5 else 4, {})
		local shop = w.shop("Pastelaria", 0, 0, if place == "caixa" then 0 else -60)
		local glass = if place == "vitrine" then w.item(shop, "Epico", 0, 3.2, 0) else nil
		local vault = if place == "cofre" then w.thing("Cofre", "PROMPT_STEAL", 3, Vector3.new(4.5, 4.2, 3.4), CFrame.new(0, 2.1, -2)) else nil
		w.start()
		return w, me, vault or (if glass then glass.Prompt else shop.Prompt)
	end
	for _, place in { "cofre", "caixa", "vitrine" } do
		for _, at in { 0.5, 1.6 } do
			local name = ("%s, levou um golpe aos %.1f s"):format(place, at)
			local w, me, prompt = Hit(place)
			w.press(prompt)
			w.play(at)
			t.check(me.Root.Anchored == true, name .. ": antes dele, parada, a tela a prende no lugar (sem isso este caso não prova nada)")
			local from = me.Root.Position
			w.event("Knockback", { velocity = BAT })
			t.check(me.Root.Anchored == false and me.Root.AssemblyLinearVelocity == BAT, name .. ": solta no mesmo quadro, com a velocidade do golpe")
			local stuck = 0
			w.play(0.5, function()
				stuck += if me.Root.Anchored then 1 else 0
			end)
			t.eq(stuck, 0, name .. ": não prende de novo no meio do voo")
			t.check((me.Root.Position - from).Magnitude > 8, ("%s: voa (andou %.1f studs)"):format(name, (me.Root.Position - from).Magnitude))
			t.check(w.holding() == nil, name .. ": saiu do alcance, o segurar cai")
			w.play(0.2)
			t.check(w.off(me) < 0.05, ("%s: e o corpo é dela outra vez (a mão ainda está a %.2f)"):format(name, w.off(me)))
			w.play(prompt.HoldDuration + 1)
			t.eq(me.Character:GetAttribute("Carrying") or 0, 0, name .. ": o roubo não valeu")
			for _, warning in w.warns do
				t.check(false, name .. ": aviso no Output: " .. warning)
			end
		end
	end
	for _, place in { "caixa", "vitrine" } do -- bem na hora em que a cena ia abrir (o Humanoid ainda diz que ela está no chão): a cena não a prende no ar
		for frames = 6, 12 do
			local w, me, prompt = Hit(place)
			w.press(prompt)
			w.play(frames / 60)
			w.event("Knockback", { velocity = BAT })
			local stuck = 0
			w.play(0.5, function()
				stuck += if me.Root.Anchored then 1 else 0
			end)
			t.eq(stuck, 0, ("%s, levou um golpe %d quadros depois de apertar: nada a prende no voo"):format(place, frames))
		end
	end
	for _, place in { "cofre", "caixa", "vitrine" } do -- um empurrão fraco, que não tira do alcance: ela não para de roubar, e quando cai em pé volta para a coisa
		local name = place .. ", um golpe fraco"
		local w, me, prompt = Hit(place)
		w.press(prompt)
		w.play(0.6)
		w.event("Knockback", { velocity = Vector3.new(9, 0, 0) })
		must(name, w, me, 0.9, true)
		t.check(w.holding() == prompt, name .. ": continua no serviço")
		t.check(me.Root.Anchored == true or place == "vitrine", name .. ": o corpo volta para perto da coisa (a vitrine já está ao alcance do braço)")
	end
	for _, place in { "caixa", "vitrine" } do -- na comemoração, já com o malote: também voa
		local name = place .. ", levou um golpe comemorando"
		local w, me, prompt = Hit(place)
		w.press(prompt)
		w.play(prompt.HoldDuration + 0.4)
		t.check((me.Character:GetAttribute("Carrying") or 0) > 0 and me.Root.Anchored == true, name .. ": antes dele, já roubou e a cena ainda a prende")
		w.event("Knockback", { velocity = BAT })
		t.check(me.Root.Anchored == false and me.Root.AssemblyLinearVelocity == BAT, name .. ": solta no mesmo quadro")
		local from = me.Root.Position
		w.play(0.5)
		t.check((me.Root.Position - from).Magnitude > 8, name .. ": e voa")
	end
	do -- apertou o botão no meio do voo: as mãos vão, o corpo não fica no ar
		local w, me, vault = Hit("cofre")
		w.play(0.3)
		w.event("Knockback", { velocity = BAT * 0.25 })
		w.play(0.02)
		w.press(vault)
		local stuck = 0
		w.play(0.3, function()
			stuck += if me.Root.Anchored then 1 else 0
		end)
		t.check(stuck == 0 and w.off(me) >= SEEN, ("apertou voando: ninguém fica preso no ar (%d quadros), e as mãos trabalham (%.2f)"):format(stuck, w.off(me)))
	end
	do -- quem o servidor prendeu (nocauteada) não voa
		local w, me, vault = Hit("cofre")
		w.press(vault)
		w.play(0.6)
		me.Character:SetAttribute("Knocked", true)
		me.Root.Anchored = true
		w.play(0.1)
		local from = me.Root.Position
		w.event("Knockback", { velocity = BAT })
		w.play(0.5)
		t.check(me.Root.Anchored == true and (me.Root.Position - from).Magnitude < 1e-3, "nocauteada: um golpe não solta a âncora do servidor")
	end
	do -- o trampolim joga para cima quem segura um botão em cima dele
		local w, me, vault = Hit("cofre")
		w.press(vault)
		w.play(0.6)
		w.event("Launch", t.require("ReplicatedStorage/Shared/Formulas").LaunchData(60))
		t.check(me.Root.Anchored == false and me.Root.AssemblyLinearVelocity.Y == 60, "o trampolim também solta quem segura um botão")
	end
	do -- quem liga, no jogo, é o ClientMain; a pisada do DELEGADO ROBÔ, que também joga longe, solta antes de pôr a velocidade
		local PLAYER = "avenida/src/StarterPlayer/StarterPlayerScripts/"
		local main, robo = t.readFile(PLAYER .. "ClientMain.client.luau"), t.readFile(PLAYER .. "RoboFight.luau")
		t.check(string.find(main, "AttackInput.Shoved = RobberyFX.Shove", 1, true) ~= nil and string.find(main, "fight.Shoved = fight.Eta, RobberyFX.Shove", 1, true) ~= nil, "o ClientMain liga o golpe ao RobberyFX.Shove")
		local let, push = string.find(robo, "\t\t\tRoboFight.Shoved()", 1, true), string.find(robo, "root.AssemblyLinearVelocity = ", 1, true)
		t.check(let ~= nil and push ~= nil and let < push, "a pisada do robô solta antes de jogar")
	end

	-------------------------------------------------------------------
	-- o que já não era problema (continua não sendo)
	-------------------------------------------------------------------
	for _, spec in { { low = true }, { still = true } } do
		local w, me, shop = Till(spec)
		w.start()
		w.press(shop.Prompt)
		w.play(0.35)
		must(if spec.low then "caixa, gráficos leves" else "caixa, menos movimento", w, me, 1.2, true)
	end
	do
		local w = World()
		local me = w.person("Eu", 20, -5, { turn = 180 })
		local other = w.person("Outra", 0, -5, { turn = 180 })
		local shop = w.shop("Pastelaria", 0, 0, 0)
		w.start()
		w.press(shop.Prompt, other)
		w.play(w.lag + 0.15)
		must("caixa, visto por outra pessoa", w, other, 1.2, true)
		t.check(w.off(me) < 0.05, "quem está só olhando não se mexe")
	end
	do -- boneco antigo (R6)
		local w, me, shop = Till(nil, { turn = 180, r6 = true })
		w.start()
		w.press(shop.Prompt)
		w.play(0.35)
		must("caixa, boneco antigo", w, me, 1.2, true)
	end
end
