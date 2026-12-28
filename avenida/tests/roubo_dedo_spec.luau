--[[
	roubo_dedo_spec: o dedo (ou a tecla) que já estava apertado quando o botão apareceu. O Roblox só começa a segurar se o botão já está na tela quando a tecla
	desce: quem chegava correndo com ela apertada, ou saía do alcance um instante e voltava, ficava segurando à toa, com o boneco parado. O PromptUI do jogo, com
	o RobHands e o Shops, no mundo de mentira (tools/preview/telamaos, com screen). O que o Roblox faz com a tecla é a regra que está lá, e não uma prova.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	for _, name in { "CFrame", "Vector3" } do
		t.env[name] = (roblox :: any)[name]
	end
	local Vector3 = roblox.Vector3
	local make = luau.load(t.readFile("avenida/tools/preview/telamaos.luau"), { debugName = "telamaos" })()
	local function World(screen: string): any
		return make(t.readFile, fs.isFile, function(name) return t.require("ReplicatedStorage/Shared/" .. name) end, { screen = screen })
	end
	local function alive(name: string, w: any)
		t.check(w.client.require("PromptUI").Ready() and #w.warns == 0, name .. ": o nosso botão continua valendo, sem avisos " .. table.concat(w.warns, " / "))
	end
	-- a pessoa a `far` studs do caixa, andando para ele
	local function shop(screen: string, far: number): (any, any, any)
		local w = World(screen)
		local me = w.person("Eu", 0, -far, { turn = 180 })
		local one = w.shop("Pastelaria", 0, 0, 0)
		w.start()
		return w, me, one
	end
	local function walkIn(w: any, me: any, speed: number)
		w.walk(me, 0, speed)
		for _ = 1, 240 do
			w.play(1 / 60)
			if w.shown() then
				break
			end
		end
		t.check(w.shown() ~= nil, "chegou no alcance do botão")
	end

	-- correu com a tecla apertada: o botão aparece, e em até 0,1 s ele já está roubando
	do
		local w, me, one = shop("Keyboard", 16)
		w.key(true)
		walkIn(w, me, 16)
		t.check(w.holding() == nil, "o Roblox não conta a tecla que já estava apertada")
		w.play(0.1)
		t.check(w.holding() == one.Prompt, "chegou com a tecla apertada: o botão começa a encher sozinho")
		w.play(0.1)
		t.check(w.off(me) >= 0.45, ("e o boneco faz o gesto (a mão a %.2f)"):format(w.off(me)))
		w.walk(me, 0, 0)
		w.key(false)
		w.play(0.25)
		t.check(w.holding() == nil and w.off(me) < 0.05, ("soltou a tecla: para (a mão a %.2f)"):format(w.off(me)))
		w.play(0.5)
		t.check(w.holding() == nil, "e não começa de novo sozinho")
		alive("chegar correndo", w)
	end
	-- saiu do alcance um instante, com a tecla ou com o dedo no botão, e voltou: continua roubando
	for _, screen in { "Keyboard", "Touch" } do
		local w, me, one = shop(screen, 9)
		local function down(on: boolean)
			if screen == "Touch" then w.touch(on) else w.key(on) end
		end
		w.play(0.3) -- (no começo o PromptFilter pisca os botões, para trocar o desenho)
		down(true)
		w.play(0.3)
		t.check(w.holding() == one.Prompt, screen .. ": segurou perto do caixa")
		w.walk(me, 0, -12)
		w.play(0.7) -- (a cena prende o corpo até entender que ele quer sair)
		t.check(w.holding() == nil and w.shown() == nil, screen .. ": saiu do alcance, o segurar cai")
		walkIn(w, me, 12)
		w.walk(me, 0, 0)
		w.play(0.2)
		t.check(w.holding() == one.Prompt and w.off(me) >= 0.45, ("%s: voltou com o dedo ainda no botão, e ele rouba de novo (a mão a %.2f)"):format(screen, w.off(me)))
		w.play(3.3)
		t.check((me.Character:GetAttribute("Carrying") or 0) > 0, screen .. ": e o roubo vale, com o tempo inteiro contado de novo")
		w.play(1.5)
		t.check(w.holding() == nil, screen .. ": o mesmo aperto não rouba duas vezes")
		down(false)
		alive(screen .. " saiu e voltou", w)
	end
	-- soltou lá fora: nada começa
	for _, screen in { "Keyboard", "Touch" } do
		local w, me = shop(screen, 9)
		local function down(on: boolean)
			if screen == "Touch" then w.touch(on) else w.key(on) end
		end
		w.play(0.3)
		down(true)
		w.play(0.3)
		w.walk(me, 0, -12)
		w.play(0.7)
		down(false)
		walkIn(w, me, 12)
		w.walk(me, 0, 0)
		w.play(0.4)
		t.check(w.holding() == nil and w.off(me) < 0.05, screen .. ": soltou fora do alcance, e nada começa sozinho")
		alive(screen .. " soltou fora", w)
	end
	-- a tecla que já estourou um botão não vale para o próximo, a de um minijogo ou do chat não vale nunca, e botão de apertar não dispara sozinho
	do
		local w = World("Keyboard")
		local me = w.person("Eu", 0, 0, {})
		w.thing("Porta", "PROMPT_DECODER", 0.5, Vector3.new(4, 6, 0.4), roblox.CFrame.new(0, 3.4, -4))
		local far = w.thing("Cofre", "PROMPT_STEAL", 1, Vector3.new(4, 4, 4), roblox.CFrame.new(0, 2, -20))
		w.start()
		w.play(0.3)
		w.key(true)
		w.play(0.6)
		t.check(w.holding() == nil, "a porta estourou")
		w.look(far.Parent.Position)
		me.Root.CFrame = roblox.CFrame.new(0, me.Root.Position.Y, -14)
		w.play(0.4)
		t.check(w.shown() == far and w.holding() == nil, "com a mesma tecla ainda apertada, o cofre espera um aperto novo")
		w.key(false)
		w.play(0.1)
		w.key(true)
		w.play(0.1)
		t.check(w.holding() == far, "soltou e apertou: vale")
		alive("dois botões", w)
	end
	do
		local w, me = shop("Keyboard", 16)
		w.key(true, true)
		walkIn(w, me, 16)
		w.walk(me, 0, 0)
		w.play(0.4)
		t.check(w.holding() == nil, "a tecla é do minijogo (ou do chat): o caixa não começa sozinho")
		alive("a tecla do minijogo", w)
	end
	do
		local w = World("Keyboard")
		local me = w.person("Eu", 0, 0, {})
		local fired = 0
		local tap = w.thing("Loja", "PROMPT_SHOP", 0, Vector3.new(4, 4, 4), roblox.CFrame.new(0, 2, -16))
		tap.PromptButtonHoldBegan:Connect(function() fired += 1 end)
		w.start()
		w.key(true)
		walkIn(w, me, -16)
		w.play(0.5)
		t.check(fired == 0, "um botão de apertar não dispara sozinho com a tecla de antes")
		alive("de apertar", w)
	end
	-- o caixa estava ocupado por outra pessoa (o botão some para mim) e ela largou, com a minha tecla já apertada: é a minha vez
	do
		local w = World("Keyboard")
		local me, other = w.person("Eu", 1, -6, { turn = 180 }), w.person("Outra", -1, -6, { turn = 180 })
		local one = w.shop("Pastelaria", 0, 0, 0)
		w.start()
		w.play(0.3)
		w.press(one.Prompt, other)
		w.play(0.6)
		t.check(w.shown() == nil, "ocupado: o botão some para mim")
		w.key(true)
		w.play(0.3)
		t.check(w.holding() == nil and w.off(me) < 0.05, "ocupado: não há botão para segurar")
		w.release(one.Prompt, other)
		w.play(1.2)
		t.check(w.holding() == one.Prompt and w.off(me) >= 0.45, ("ela largou, e eu já estava com a tecla apertada: começo (a mão a %.2f)"):format(w.off(me)))
		alive("ocupado", w)
	end
	-- caiu tonto com a tecla apertada: ao levantar, só com um aperto novo. A janela que perde o foco também esquece a tecla
	do
		local w, me = shop("Keyboard", 16)
		w.key(true)
		me.Character:SetAttribute("Knocked", true)
		walkIn(w, me, 16)
		w.walk(me, 0, 0)
		w.play(0.3)
		t.check(w.holding() == nil, "tonto, ele não rouba")
		me.Character:SetAttribute("Knocked", nil)
		w.play(0.3)
		w.walk(me, 0, -12)
		w.play(0.4)
		walkIn(w, me, 12)
		w.walk(me, 0, 0)
		w.play(0.3)
		t.check(w.shown() ~= nil and w.holding() == nil, "levantou com a mesma tecla apertada: espera um aperto novo")
		w.key(false)
		w.key(true)
		w.play(0.1)
		t.check(w.holding() ~= nil, "apertou de novo: vale")
		alive("tonto", w)
	end
	do
		local w, me, one = shop("Keyboard", 16)
		w.key(true)
		walkIn(w, me, 16)
		w.walk(me, 0, 0)
		w.play(0.2)
		t.check(w.holding() == one.Prompt, "chegou com a tecla apertada")
		w.blur()
		w.play(0.3)
		t.check(w.holding() == nil and w.off(me) < 0.05, "a janela perdeu o foco: solta")
		alive("janela", w)
	end
end
