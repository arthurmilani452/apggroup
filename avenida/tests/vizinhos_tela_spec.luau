--[[
	A linha de quem invadiu a casa enquanto a pessoa estava fora (StarterPlayerScripts/NeighborNote de verdade, em tools/preview/telas), dentro dos dois
	cartões da volta: o do cofre da noite e o "VOCÊ VOLTOU!" pequeno. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()

	local function new(lang: string?): any
		local w = Telas(t.readFile, { lang = lang or "pt" })
		w.fakes.ScreenTurn = { Start = function() end, Free = function() return w.busy ~= true end }
		w.Note = w.client("NeighborNote")
		w.host = w.make("Frame", w.panels)
		w.back = function(...: any)
			w.Note.SetSnapshot({ Tomorrow = { Days = 2, Raid = { ... } } })
		end
		w.texts = function(note: any): (string, string)
			note(w.host, 0, 50)
			local plate = w.host:FindFirstChild("RaidNote")
			t.check(plate ~= nil and plate:FindFirstChild("Face") ~= nil, "a foto de quem invadiu")
			return plate.What.Text, plate.Who.Text
		end
		return w
	end
	local BIA, LEO, NINA = { Id = 11, Name = "Bia" }, { Id = 12, Name = "Leo" }, { Id = 13, Name = "Nina" }

	-- ninguém invadiu: a linha da mala (ou nenhuma) continua como sempre
	local w = new()
	w.Note.SetSnapshot({ Tomorrow = { Days = 2 } })
	w.Note.SetSnapshot({})
	w.Note.SetSnapshot(nil)
	local bag = function() end
	t.eq(w.Note.Line(function() return bag end), bag, "sem invasão, a da mala")
	t.eq(w.Note.Line(nil), nil, "sem nada, nenhuma")
	w.run(60)
	t.eq(#w.toasts, 0, "e nenhum aviso")

	-- uma pessoa: a linha é dela, uma vez só, e diz que ele não perdeu nada
	w = new()
	w.back(BIA)
	local what, who = w.texts(w.Note.Line(function() return bag end))
	t.eq(what, "INVADIRAM A SUA CASA!")
	t.eq(who, "Nada sumiu! Foi Bia")
	t.eq(w.Note.Line(function() return bag end), bag, "a próxima linha já é a da mala")
	w.back(BIA)
	w.run(60)
	t.eq(#w.toasts, 0, "quem viu no cartão não recebe o aviso de novo")
	t.eq(#w.warns, 0, tostring(w.warns[1]))

	-- várias, e em inglês
	w = new("en")
	w.back(NINA, LEO, BIA)
	what, who = w.texts(w.Note.Line(nil))
	t.eq(what, "YOUR HOUSE GOT RAIDED!")
	t.eq(who, "All safe! Nina +2")

	-- nome comprido: a linha corta (no cartão pequeno do celular a letra sumiria), sem partir um acento no meio
	for name, cut in { ["Leozinho_da_Rua_12"] = "Leozinho_da_R…", ["Joãozinho_do_Pão"] = "Joãozinho_do_…", ["Quatorze_letra"] = "Quatorze_letra" } do
		w = new()
		w.back({ Id = 14, Name = name })
		_, who = w.texts(w.Note.Line(nil))
		t.eq(who, "Nada sumiu! Foi " .. cut)
	end

	-- voltou logo, sem cartão nenhum: um aviso pequeno, com a tela livre
	w = new()
	w.busy = true
	w.back(BIA, LEO)
	w.run(60)
	t.eq(#w.toasts, 0, "com o título ou um roubo na tela, espera")
	w.busy = false
	w.run(40)
	t.eq(#w.toasts, 1, "um aviso, uma vez")
	t.eq(w.toasts[1].text, "Bia e mais 1 invadiram a sua casa! Nada seu sumiu, mas... vai deixar barato?")
	t.eq(w.Note.Line(nil), nil, "e o cartão não repete")

	-- a plaquinha do portão: a dona pode estar jogando em outro servidor (a ficha dela é guardada de tempos em tempos), então o texto só diz que ela não está ali
	for lang, text in { pt = "SAIU PRO ROLÊ", en = "OUT AND ABOUT" } do
		t.eq(new(lang).shared("Locale").T("NEIGHBOR_AWAY"), text, lang .. ": verdade também para quem joga em outro lugar")
	end
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/PlotBuilder.luau"), '"SAIU PRO ROLÊ", "NEIGHBOR_AWAY"', 1, true) ~= nil, "e a placa já nasce com ele")

	-- a linha entra nos dois cartões pelo mesmo caminho da mala, e o State chega antes deles
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	local note, night = string.find(main, "NeighborNote.SetSnapshot(snapshot)", 1, true), string.find(main, "NightCard.SetSnapshot(snapshot)", 1, true)
	t.check(note ~= nil and night ~= nil and note < night, "quem invadiu é sabido antes de o cartão se abrir")
	t.check(string.find(main, "module.Line(before)", 1, true) ~= nil, "a linha entra na fila da mala e do túnel")
	-- o vizinho não é um Player: o nome e a casa dele vêm do terreno (o atributo Away)
	local screens = "avenida/src/StarterPlayer/StarterPlayerScripts/"
	t.check(string.find(t.readFile(screens .. "RevengeFX.luau"), 'plot:GetAttribute("Away") == true or Players:GetPlayerByUserId(owner)', 1, true) ~= nil, "o cartaz de PROCURADO e a rota vão até a casa de quem está fora")
	t.check(string.find(t.readFile(screens .. "HomeScene.luau"), 'elseif s.plot:GetAttribute("Away") == true then s.plot:GetAttribute("OwnerName")', 1, true) ~= nil, "e o título da casa dele, na invasão, tem o nome")
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Tomorrow.luau"), "state.Raid = Registry.Neighbors.Back(player)", 1, true) ~= nil, "o servidor manda no State")
end
