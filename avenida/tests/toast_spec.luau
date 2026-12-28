--[[
	O AVISO CURTO do alto da tela (Config.UI.Toast; o toast do ClientMain, a caixa e o tempo no HudLayout.Toast): todo texto que sai nele se lê no celular.
	  • nenhum passa de Toast.Letters letras, já com um nome de 14 letras, o dinheiro e o resto no lugar, nas duas línguas
	  • a letra dá 12 pontos ou mais no celular deitado, e quem é comprido fica mais tempo
	  • só cresce a caixa de quem precisa, só o que precisa, e ela não pisa em nada da tela
	Texto novo entra aqui sozinho: vale toda chave que o servidor, as regras (*Rules) e o Config citam, e as das telas que mostram avisos.
]]
return function(t)
	local fs = require("@lune/fs")
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local TunnelRules = t.require("ReplicatedStorage/Shared/TunnelRules")
	local T, S = Config.UI.Toast, Config.UI.Scale
	local LEAST = 12 -- a menor letra que se lê no celular, em pontos da tela

	-- textos compridos que essas mesmas partes do jogo citam e que não saem no aviso
	local ELSEWHERE = {
		SAVE_FAILED_KICK = "a caixa do Roblox, de quem saiu do servidor",
		SAVE_OTHER_SERVER_KICK = "a mesma caixa",
		GANG_PITCH = "o texto grande da janela da quadrilha",
		FRIEND_NEW = "o cartão da janela dos amigos",
		DISPUTE_CROWN_NONE = "a página da coroa, na janela da disputa",
	}

	---------------------------------------------------------------------
	-- a letra: a Fredoka One, medida no arquivo da fonte (com a conta que o servidor do Roblox confirmou), em partes do tamanho dela, para cima
	---------------------------------------------------------------------
	local WIDE = {
		[0.18] = "'", [0.20] = ",.:;·", [0.22] = " Iijí", [0.24] = "!Í", [0.28] = "l", [0.32] = "(){}›", [0.34] = "1", [0.36] = '"-', [0.38] = "frtº", [0.40] = "$", [0.42] = "s★", [0.44] = "+/?\\cç",
		[0.46] = "5Jk", [0.48] = "679exéê", [0.50] = "48LSabdgopqzàáâãóôõ", [0.52] = "023hnuyú", [0.54] = ">BEFKPRZvÉÊ", [0.58] = "CYÇ", [0.60] = "DGHN", [0.62] = "TUXÚ", [0.64] = "#&AÁÃ",
		[0.66] = "OVwÓÔÕ", [0.70] = "%Q_", [0.72] = "m", [0.74] = "M", [0.76] = "@…", [0.84] = "W",
	}
	local glyph: { [string]: number } = {}
	for wide, list in WIDE do
		for _, code in utf8.codes(list) do
			glyph[utf8.char(code)] = wide
		end
	end
	local function width(text: string): number -- numa linha só, com a letra em 1
		local sum = 0
		for _, code in utf8.codes(text) do
			sum += glyph[utf8.char(code)] or 0.84
		end
		return sum
	end
	-- a maior letra com que o texto cabe em w x h, quebrando nos espaços: o TextScaled do Roblox
	local function scaled(text: string, w: number, h: number): number
		local size = 60
		while size > 1 do
			local lines, at = 1, 0
			for word in string.gmatch(text, "%S+") do
				local long = width(word) * size
				if long > w then
					lines = 99
				elseif at > 0 and at + glyph[" "] * size + long > w then
					lines, at = lines + 1, long
				else
					at += (if at > 0 then glyph[" "] * size else 0) + long
				end
			end
			if lines * size <= h then
				return size
			end
			size -= 0.25
		end
		return size
	end
	local function screen(w: number, h: number, touch: boolean): any
		return { W = w, H = h, Touch = touch, Scale = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max), Inset = Config.UI.TopInset, Dock = 0, DockW = 0 }
	end
	local PHONE = screen(812, 375, true)
	local function box(text: string, s: any?): (number, number, number)
		return HudLayout.Toast(s or PHONE, width(text) * T.Letter, utf8.len(text) :: number)
	end
	local function letter(text: string, s: any?): number -- em pontos da tela
		local at = s or PHONE
		local w, h = box(text, at)
		return scaled(text, w - T.Pad, h - 18) * at.Scale
	end

	---------------------------------------------------------------------
	-- quem sai no aviso, e o texto como a pessoa lê
	---------------------------------------------------------------------
	local keys: { [string]: string } = {}
	local function walk(folder: string)
		for _, name in fs.readDir(folder) do
			local path = folder .. "/" .. name
			if fs.isDir(path) then
				walk(path)
			elseif string.sub(name, -5) == ".luau" and name ~= "Strings.luau" then
				local source = t.readFile(path)
				local always = string.find(path, "/ServerScriptService/", 1, true) or string.sub(name, -10) == "Rules.luau" or name == "Config.luau"
				if always or string.find(source, "Toast(", 1, true) or string.find(source, "toast(", 1, true) then
					for key in string.gmatch(source, '"([A-Z][A-Za-z0-9_]*)"') do
						if Strings.pt[key] then
							keys[key] = name
						end
					end
				end
				for line in string.gmatch(source, "[^\n]+") do -- as montadas: "CLIMA_ON_" .. is
					if always or string.find(line, "Toast(", 1, true) or string.find(line, "toast(", 1, true) then
						for start in string.gmatch(line, '"([A-Z][A-Za-z0-9_]*_)"%s*%.%.') do
							for key in Strings.pt do
								if string.sub(key, 1, #start) == start then
									keys[key] = name
								end
							end
						end
					end
				end
			end
		end
	end
	walk("avenida/src")
	local count = 0
	for _ in keys do
		count += 1
	end
	t.check(count > 400, `só {count} textos? a busca quebrou`)
	for _, key in { "TAP_IN", "CROWN_LOST", "NEIGHBOR_BACK_MORE", "GANG_READY", "CODE_NO_RACE", "CLIMA_ON_Dinheiro", "NO_MONEY", "COFRAO_CROWBAR", "RIDE_ON_Bicicleta", "TREAD_GOLD_PRIZE" } do
		t.check(keys[key] ~= nil, key .. ": sai no aviso, e a busca não achou")
	end

	local function longest(lang: string, start: string, ids: any): string
		local best = ""
		for _, id in ids do
			local text = Strings[lang][start .. id] or ""
			best = if (utf8.len(text) :: number) > (utf8.len(best) :: number) then text else best
		end
		return best
	end
	local shops, rivals, span = {}, {}, ""
	for id in Config.Shops do
		table.insert(shops, id)
	end
	for _, rival in Config.Rivals.List or {} do
		table.insert(rivals, rival.Id)
	end
	for _, stop in Config.Tunnel.Stops do
		span = if #TunnelRules.Span(stop.Time) > #span then TunnelRules.Span(stop.Time) else span
	end
	local function read(lang: string, key: string): string
		local fill: { [string]: string } = {
			name = "MarianaRosa123", amount = "1.250.000", money = "$125 mil", time = if string.sub(key, 1, 7) == "TUNNEL_" then span else "59:59", shop = longest(lang, "SHOP_", shops), rival = longest(lang, "RIVAL_", rivals),
			what = if lang == "pt" then "Decodificador Raro x2" else "Rare Decoder x2", item = "Coxinha", n = if string.sub(key, 1, 12) == "REBIRTH_NEWS" then "5" else "10",
		}
		return (string.gsub(Strings[lang][key], "{(%w+)}", function(blank)
			return fill[blank] or "99"
		end))
	end

	---------------------------------------------------------------------
	-- a regra
	---------------------------------------------------------------------
	local worst, worstText = 0, ""
	for key, where in keys do
		for _, lang in { "pt", "en" } do
			local text = read(lang, key)
			local letters = utf8.len(text) :: number
			if ELSEWHERE[key] then
				continue
			end
			t.check(letters <= T.Letters, `{lang}.{key} ({where}): {letters} letras no aviso, o máximo é {T.Letters}. Encurte sem perder a instrução: {text}`)
			t.check(letter(text) >= LEAST, ("%s.%s: letra de %.1f no celular (%s)"):format(lang, key, letter(text), text))
			if width(text) > worst then
				worst, worstText = width(text), text
			end
		end
	end
	for key, why in ELSEWHERE do
		local long = keys[key] ~= nil and math.max(utf8.len(read("pt", key)) :: number, utf8.len(read("en", key)) :: number) > T.Letters
		t.check(long, key .. ": não precisa mais da exceção (" .. why .. "). Tire daqui")
	end

	---------------------------------------------------------------------
	-- a caixa: a de sempre para quem cabe nela; o comprido ganha só o que falta, e mais tempo
	---------------------------------------------------------------------
	local SHORT = Strings.pt.NO_MONEY
	-- uma lista de prêmios não tem tamanho certo
	local LIST = "Decodificador Épico x2 + $1.250.000 + 12 Peças + Biscoito de ouro x3 no bolso!"
	t.eq(table.concat({ box(SHORT) }, " "), "440 44 2.5", "o aviso curto continua do mesmo tamanho e com o mesmo tempo")
	do
		local w, h, stay = box(worstText)
		t.check(w == T.Width and h == T.Tall, ("o mais comprido do jogo ganha só uma linha: %d x %d (%s)"):format(w, h, worstText))
		t.check(letter(worstText) >= 13.5, ("com a letra quase do tamanho da do aviso curto: %.1f"):format(letter(worstText)))
		t.check(stay >= T.Duration + (utf8.len(worstText) :: number) / 20, "e fica 1 segundo a mais a cada 20 letras")
		w, h, stay = box(LIST)
		t.check(w > T.Width and w <= T.Wide and h == T.Tall and letter(LIST) >= LEAST, ("a lista de prêmios também alarga: %d x %d, letra de %.1f"):format(w, h, letter(LIST)))
		t.check(stay > 6 and stay < 8, "e o tempo de ler: " .. stay)
	end
	for _, v in {
		{ 812, 375, true }, { 667, 375, true }, { 640, 360, true }, { 568, 320, true }, { 390, 844, true }, { 360, 640, true }, { 320, 568, true }, { 1024, 768, true }, { 820, 1180, true }, { 1280, 720, false },
		{ 800, 450, false }, { 1920, 1080, false },
	} do
		local name, s = v[1] .. "x" .. v[2], screen(v[1], v[2], v[3])
		local at, wide, tall = HudLayout.Of(s), 0, 0
		for _, text in { worstText, LIST } do
			local w, h = box(text, s)
			wide, tall = math.max(wide, w * s.Scale), math.max(tall, h * s.Scale)
			t.check(letter(text, s) >= LEAST, ("%s: letra de %.1f (%s)"):format(name, letter(text, s), text))
		end
		local r = { X = (s.W - wide) / 2, Y = at.CenterTop, W = wide, H = tall }
		t.check(r.X >= 0, name .. ": o aviso cabe na largura")
		local places = { Botoes = at.Row, Stats = at.Stats, Tokens = at.Tokens, Breath = at.Breath, Corrida = HudLayout.Race(s), Fuga = HudLayout.EscapeRect(s, 3), Bater = if s.Touch then HudLayout.Attack(s) else nil }
		for id, place in places do -- (com 320 de largura, em pé, o pé dele passa 4 pontos do primeiro botão da fuga: o aviso não pega o toque, e some logo)
			t.check(s.W < 360 or not HudLayout.Hit(r, place), name .. ": o maior aviso em cima de " .. id)
		end
	end

	---------------------------------------------------------------------
	-- o aviso de verdade: o pedaço do ClientMain, no estúdio das telas
	---------------------------------------------------------------------
	local PIECE = "Aviso"
	local HEAD = [[
		local ReplicatedStorage, TweenService = game:GetService("ReplicatedStorage"), game:GetService("TweenService")
		local Shared = ReplicatedStorage:WaitForChild("Shared")
		local Config = require(Shared:WaitForChild("Config"))
		local Hud = require(script.Parent:WaitForChild("Hud"))
		local RateCard = require(script.Parent:WaitForChild("RateCard"))
		local Toy = require(script.Parent:WaitForChild("Toy"))
		local UI = require(script.Parent:WaitForChild("UIKit"))
		local C, T, playerGui = UI.Colors, Config.UI.Toast, game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui")
	]]
	local function source(path: string): string
		if not string.find(path, "/" .. PIECE .. ".luau", 1, true) then
			return t.readFile(path)
		end
		local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
		local from = assert(string.find(main, "local toastColors", 1, true), "o aviso mudou de lugar no ClientMain")
		return HEAD .. string.sub(main, from, assert(string.find(main, "local function moneyText", from, true)) - 1) .. "\nreturn { Show = toast, Host = toastHost }"
	end
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local w = Telas(source, { lang = "pt" })
	w.view = roblox.Vector2.new(812, 375)
	w.services.Workspace.CurrentCamera.ViewportSize = w.view
	w.services.TextService = { GetTextSize = function(_, text: string, size: number)
		return roblox.Vector2.new(width(text) * size, size)
	end }
	w.fakes.Hud = { Screen = function()
		return PHONE
	end }
	w.fakes.RateCard = { Start = function() end }
	local Toast = w.client(PIECE)
	local function shown(text: string): any
		for _, one in Toast.Host:GetChildren() do
			local label = one:FindFirstChildOfClass("TextLabel")
			if one.Name == "Toast" and label and label.Text == text then
				return one
			end
		end
		return nil
	end
	for _, case in { { SHORT, "o curto" }, { worstText, "o mais comprido" }, { LIST, "a lista" } } do
		local text, name = case[1], case[2]
		local wide, tall, stay = box(text)
		Toast.Show(text, "bad")
		local one = shown(text)
		t.check(one ~= nil and math.abs(one.Size.X.Offset - wide) < 1 and one.Size.Y.Offset == tall, name .. ": a caixa do tamanho da conta")
		w.run(stay - 0.2)
		t.check(shown(text) ~= nil, name .. ": ainda dá para ler")
		w.run(0.2 + T.Fade + 0.3)
		t.eq(shown(text), nil, name .. ": e depois some")
	end

	-- a mesma recusa de novo (o botão de comprar sem dinheiro, apertado várias vezes): um aviso só, que fica mais tempo. Eram quatro iguais, um embaixo
	-- do outro (gravação do dono, 28/12). Os prêmios iguais continuam um para cada: ali a conta importa
	local function count(text: string): number
		local n = 0
		for _, one in Toast.Host:GetChildren() do
			local label = one:FindFirstChildOfClass("TextLabel")
			n += if one.Name == "Toast" and label and label.Text == text then 1 else 0
		end
		return n
	end
	local stay = select(3, box(SHORT))
	for _ = 1, 4 do
		Toast.Show(SHORT, "bad")
		w.run(0.5)
	end
	t.eq(count(SHORT), 1, "quatro recusas iguais: um aviso só")
	w.run(stay - 0.7)
	t.eq(count(SHORT), 1, "e o tempo dele conta da última")
	w.run(0.2 + T.Fade + 0.3)
	t.eq(count(SHORT), 0, "e depois some")
	Toast.Show(SHORT, "bad")
	t.eq(count(SHORT), 1, "outra recusa mais tarde aparece de novo")
	Toast.Show(LIST, "bad")
	t.eq(count(SHORT) + count(LIST), 2, "recusas diferentes: as duas")
	w.run(8)
	Toast.Show(SHORT, "good")
	Toast.Show(SHORT, "good")
	t.eq(count(SHORT), 2, "dois prêmios iguais: um aviso para cada")
end
