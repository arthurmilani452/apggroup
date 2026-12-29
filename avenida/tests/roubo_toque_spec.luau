--[[
	roubo_toque_spec: o primeiro roubo da vida com um toque só. No celular 3 em cada 10 pessoas novas chegavam na frente do caixa e não roubavam (29/12: 121 -> 85): um toque
	não fazia nada, e nada perto do botão dizia para segurar. O PromptUI, o Shops e o RobHands do jogo, no mundo de mentira (tools/preview/telamaos, com screen).
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	for _, name in { "CFrame", "Vector3" } do
		t.env[name] = (roblox :: any)[name]
	end
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local StartRules = t.require("ReplicatedStorage/Shared/StartRules")
	local HOLD, P = Config.Shops.Pastelaria.Hold, Config.UI.Prompt
	local make = luau.load(t.readFile("avenida/tools/preview/telamaos.luau"), { debugName = "telamaos" })()
	-- step = o passo do tutorial (o atributo do jogador); shop = a loja; mais perto que o alcance do botão
	local function World(step: number?, shop: string?, screen: string?, more: any?): (any, any, any, any)
		local spec = more or {}
		spec.screen = screen or "Touch"
		local w = make(t.readFile, fs.isFile, function(name) return t.require("ReplicatedStorage/Shared/" .. name) end, spec)
		local me = w.person("Eu", 0, if shop == "Padaria" then -4.5 else -7, { turn = 180 }) -- (o alcance do botão das lojinhas é menor)
		me.Player:SetAttribute("Tutorial", step)
		local one = w.shop(shop or "Pastelaria", 0, 0, 0)
		w.start()
		local steps = {}
		w.registry.Analytics = { OnRegisterStarted = function() end, FirstRob = function(_, name, held) table.insert(steps, { name, held }) end }
		w.play(0.4) -- (no começo o PromptFilter pisca os botões, para trocar o desenho)
		return w, me, one, steps
	end
	local function tap(w: any)
		w.touch(true)
		w.play(0.1)
		w.touch(false)
	end
	local function carrying(me: any): boolean
		return (me.Character:GetAttribute("Carrying") or 0) > 0
	end
	local function words(w: any): (string, string)
		local all = w.button():FindFirstChild("Words")
		return all.Verb.Text, all.Place.Text
	end
	local function alive(name: string, w: any)
		t.check(w.client.require("PromptUI").Ready() and #w.warns == 0, name .. ": o nosso botão continua valendo, sem avisos " .. table.concat(w.warns, " / "))
	end

	-- a regra
	for step = 0, 2 do
		t.check(StartRules.FirstRob(step, "PROMPT_ROB", "Pastelaria"), "antes do primeiro roubo, no passo " .. step)
	end
	t.check(not StartRules.FirstRob(3, "PROMPT_ROB", "Pastelaria") and not StartRules.FirstRob(6, "PROMPT_ROB", "Pastelaria"), "depois dele, não")
	t.check(not StartRules.FirstRob(nil, "PROMPT_ROB", "Pastelaria"), "sem o save, não")
	t.check(not StartRules.FirstRob(1, "PROMPT_ROB", "Padaria") and not StartRules.FirstRob(1, "PROMPT_GRAB", "Pastelaria"), "nem em outra loja, nem na vitrine")

	-- um toque: rouba, no tempo de sempre
	for step = 0, 2 do
		local w, me, one, steps = World(step)
		tap(w)
		w.play(HOLD - 0.4)
		t.check(w.holding() == one.Prompt and not carrying(me), "um toque: o botão enche sozinho, e o dinheiro ainda não veio (passo " .. step .. ")")
		t.eq(one.Register:GetAttribute("HeldBy"), me.Player.UserId, "e para o servidor é ele quem está no caixa")
		w.play(0.7)
		t.check(carrying(me), "um toque roubou o caixa (passo " .. step .. ")")
		w.play(1)
		t.check(w.holding() == nil, "e não começa outro sozinho")
		local names = {}
		for _, s in steps do
			table.insert(names, s[1])
		end
		t.eq(table.concat(names, " "), "Began Done", "a conta do servidor: apertou e roubou")
		alive("um toque", w)
	end
	-- a criança que toca sem parar: um roubo só, e no mesmo tempo de quem tocou uma vez
	do
		local w, me, one, steps = World(1)
		for _ = 1, 7 do
			tap(w)
			w.play(0.3)
		end
		t.check(w.holding() == one.Prompt and not carrying(me), "tocando sem parar, ele não recomeça")
		w.play(HOLD - 2.8 + 0.15)
		t.check(carrying(me), "e o roubo vale no tempo do primeiro toque")
		t.eq(#steps, 2, "um começo e um fim")
		alive("sem parar", w)
	end
	-- segurar até o fim continua valendo, e soltar no meio não perde o roubo
	for _, down in { 0.8, HOLD + 0.3 } do
		local w, me = World(1)
		w.touch(true)
		w.play(down)
		w.touch(false)
		w.play(math.max(0, HOLD + 0.3 - down) + 0.1)
		t.check(carrying(me), ("segurou %.1f s: roubou"):format(down))
		w.play(1)
		t.check(w.holding() == nil, "e acabou")
		alive("segurando", w)
	end
	-- saiu de perto: para, nada é pago, e voltando é preciso outro toque
	do
		local w, me, one, steps = World(1)
		tap(w)
		w.play(0.5)
		w.walk(me, 0, -16)
		w.play(1.2)
		t.check(w.shown() == nil and w.holding() == nil, "saiu de perto: para de encher")
		t.eq(one.Register:GetAttribute("HeldBy"), 0, "e o caixa fica livre")
		w.play(HOLD)
		t.check(not carrying(me), "sem dinheiro")
		t.check(steps[2] ~= nil and steps[2][1] == "Quit" and steps[2][2] < HOLD, "a conta do servidor: soltou antes")
		w.walk(me, 0, 16)
		for _ = 1, 240 do
			w.play(1 / 60)
			if w.shown() then break end
		end
		w.walk(me, 0, 0)
		w.play(0.5)
		t.check(w.holding() == nil, "voltou: espera o toque")
		tap(w)
		w.play(HOLD + 0.3)
		t.check(carrying(me), "e um toque rouba")
		alive("saiu de perto", w)
	end
	-- caiu tonto, ou o aplicativo foi para trás: para
	for _, how in { "tonto", "janela" } do
		local w, me = World(1)
		tap(w)
		w.play(0.5)
		if how == "tonto" then
			me.Character:SetAttribute("Knocked", true)
		else
			w.blur()
		end
		w.play(0.3)
		t.check(w.holding() == nil, how .. ": para")
		me.Character:SetAttribute("Knocked", nil)
		w.play(HOLD)
		t.check(not carrying(me), how .. ": e nada é pago")
		alive(how, w)
	end
	-- o Roblox parou de encher sozinho (o segurar caiu sem o botão sumir): o próximo toque começa de novo
	do
		local w, me, one = World(1)
		tap(w)
		w.play(0.5)
		w.release(one.Prompt)
		w.play(0.5)
		tap(w)
		w.play(HOLD + 0.3)
		t.check(carrying(me), "o segurar caiu, e outro toque rouba")
		alive("caiu", w)
	end

	-- dali em diante, e nas outras lojas, segurar é segurar: um toque só mostra SEGURE! no botão
	for _, case in { { 3, "Pastelaria" }, { 6, "Pastelaria" }, { 1, "Padaria" }, { nil, "Pastelaria" } } do
		local w, me = World(case[1] :: any, case[2] :: any)
		local name = ("passo %s, %s"):format(tostring(case[1]), case[2] :: any)
		local verb = words(w)
		tap(w)
		w.play(0.2)
		t.check(w.holding() == nil, name .. ": um toque não segura")
		local now, place = words(w)
		t.check(now == "PROMPT_HOLD" and place == verb, name .. ": o botão diz SEGURE! (" .. now .. ")")
		w.play(P.Hint + 0.1)
		t.eq(words(w), verb, name .. ": e volta ao que dizia")
		w.touch(true)
		w.play(1)
		w.touch(false)
		w.play(0.1)
		t.check(w.holding() == nil and words(w) == verb, name .. ": quem segurou e desistiu não leva lição")
		w.touch(true)
		w.play(Config.Shops.Pastelaria.Hold + 4)
		t.check(carrying(me), name .. ": segurando, rouba")
		w.touch(false)
		alive(name, w)
	end

	-- a cara do primeiro: maior, com SEGURE! e a mão que aperta e mostra a volta enchendo; no meio do roubo a mão sai
	do
		local w = World(1)
		local button = w.button()
		t.check(math.abs(button:GetAttribute("Mul") * P.Size - P.First.TouchPx) < 0.01, "o botão do primeiro roubo, na tela do celular")
		local hand = button.Round:FindFirstChild("Hand")
		t.check(hand ~= nil and hand.Visible, "a mão está em cima do botão")
		t.eq(words(w), "PROMPT_HOLD", "e ele diz SEGURE!")
		local near, far, most = math.huge, 0, 0
		w.play(P.First.Every, function()
			local away = hand.Position.Y.Scale - 0.5
			near, far = math.min(near, away), math.max(far, away)
			most = math.max(most, button.Words.Verb:FindFirstChildOfClass("UIGradient").Offset.X + 0.5)
		end)
		t.check(near == 0 and far > 0.3, "a mão desce e levanta")
		t.check(most > 0.9 and w.holding() == nil, "e mostra a volta enchendo, sem roubar nada")
		tap(w)
		w.play(0.2)
		t.check(not hand.Visible and words(w) ~= "PROMPT_HOLD", "começou: a mão sai, e o botão volta a dizer o que é")
		alive("a mão", w)
	end
	-- onde ele fica: ao alcance do dedão, fora do analógico do Roblox (deitado, os 40% da esquerda; em pé, os 40% de baixo) e do botão de pular, e longe da pílula
	for _, size in { { 844, 390, 0.55 }, { 667, 375, 0.55 }, { 375, 812, 0.55 }, { 390, 844, 0.55 }, { 1024, 768, 0.8 }, { 768, 1024, 0.8 } } do
		local W, H, scale = size[1], size[2], size[3]
		local w = World(1, nil, nil, { view = roblox.Vector2.new(W, H), scale = scale })
		w.play(0.5)
		local button = w.button()
		local k = scale * button:GetAttribute("Mul")
		local x, y, mid = button.Position.X.Offset, button.Position.Y.Offset, P.Size / 2 * k
		local right, name = x - mid + button.Size.X.Offset * k, W .. " x " .. H
		t.check(math.abs(mid * 2 - P.First.TouchPx) < 0.01, name .. ": o tamanho na tela")
		t.check(x - mid >= 0 and right <= W and y + mid <= H, ("%s: cabe na tela (%d a %d)"):format(name, x - mid, right))
		if W > H then
			t.check(x - mid > 0.4 * W, ("%s: fora do analógico (começa em %d)"):format(name, x - mid))
		else
			t.check(y + mid < 0.6 * H, ("%s: fora do analógico (acaba em %d)"):format(name, y + mid))
		end
		local jump = if math.min(W, H) <= 500 then { W - 95, H - 90 } else { W - 170, H - 210 }
		t.check(right <= jump[1] or y + mid <= jump[2], name .. ": não encosta no botão de pular")
		t.check(y - mid > 110, ("%s: longe da pílula (%d)"):format(name, y - mid))
		alive(name, w)
	end
	do -- "menos movimento": a mão fica parada
		local w = World(1, nil, nil, { still = true })
		local hand, moved = w.button().Round.Hand, false
		local at = hand.Position
		w.play(P.First.Every, function()
			moved = moved or hand.Position ~= at
		end)
		t.check(hand.Visible and not moved, "menos movimento: a mão está lá, parada")
		alive("menos movimento", w)
	end
	do -- nos outros, o tamanho de sempre e nenhuma mão; no teclado também não
		for _, case in { { 3, "Touch" }, { 1, "Keyboard" } } do
			local w = World(case[1] :: any, nil, case[2] :: any)
			local button = w.button()
			t.check(button.Round:FindFirstChild("Hand") == nil and button:GetAttribute("Mul") * P.Size <= math.max(P.TouchPx, P.Size) and words(w) ~= "PROMPT_HOLD", ("passo %d, %s: o botão de sempre"):format(case[1] :: any, case[2] :: any))
		end
	end
	-- quem avisa que o botão apareceu: uma vez por botão, só o do primeiro roubo
	for _, step in { 1, 3 } do
		local w = make(t.readFile, fs.isFile, function(name) return t.require("ReplicatedStorage/Shared/" .. name) end, { screen = "Touch" })
		w.person("Eu", 0, -7, { turn = 180 }).Player:SetAttribute("Tutorial", step)
		w.shop("Pastelaria", 0, 0, 0)
		local said = {}
		w.onClient = function(client: any)
			client.require("PromptUI").Seen = function(input: string) table.insert(said, input) end
		end
		w.start()
		w.play(0.5)
		t.eq(said[1], if step == 1 then "Touch" else nil, "o aviso de que o botão apareceu, no passo " .. step)
	end

	-- as frases existem nas duas línguas, e a mão cabe no tempo dela
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	t.check(Strings.pt.PROMPT_HOLD ~= nil and Strings.en.PROMPT_HOLD ~= nil, "SEGURE! nas duas línguas")
	local F = P.First
	t.check(F.Down < F.Up and F.Up + F.Off < F.Every and F.TouchPx > P.TouchPx, "a mão desce, segura, levanta e descansa")
end
