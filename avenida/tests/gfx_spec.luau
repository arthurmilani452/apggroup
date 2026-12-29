-- Os gráficos leves que ligam sozinhos (Shared/GfxRules, Config.AutoGfx): quando o aparelho está mesmo engasgando, a distância que fecha aos poucos, quem pode
-- sumir sem ninguém ver e o que fica guardado de cada aparelho
return function(t)
	local Rules = t.require("ReplicatedStorage/Shared/GfxRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local G = Config.AutoGfx

	-- roda `seconds` segundos de quadros; frame(i) = a duração do quadro i. Devolve em que segundo ligou, ou nil
	local function play(m: any, seconds: number, frame: (i: number) -> number): number?
		local clock, i = 0, 0
		while clock < seconds do
			i += 1
			local dt = frame(i)
			clock += dt
			if Rules.Feed(m, dt, G) then
				return clock
			end
		end
		return nil
	end
	local function steady(fps: number): (i: number) -> number
		return function()
			return 1 / fps
		end
	end

	-- quem não pode ligar nunca, em dez minutos
	for _, fps in { 240, 120, 60, 45, 30, 28, 26 } do
		t.eq(play(Rules.Meter(), 600, steady(fps)), nil, fps .. " quadros por segundo: dá para jogar, não liga")
	end
	t.eq(play(Rules.Meter(), 600, function(i)
		return if i % 2 == 0 then 1 / 30 else 1 / 28
	end), nil, "poupando a bateria (30 por segundo, com a trepidação dele): não liga")
	t.eq(play(Rules.Meter(), 600, function(i)
		return if i % 60 == 0 then 0.3 else 1 / 60
	end), nil, "um soluço por segundo: não liga")
	t.eq(play(Rules.Meter(), 600, function(i)
		return if i % 900 < 35 then 0.1 else 1 / 60 -- 3,5 s a 10 por segundo, a cada 18 s
	end), nil, "uns segundos ruins de vez em quando (a base montando, uma cena cheia): as janelas boas descontam")
	t.eq(play(Rules.Meter(), 600, function()
		return 1.5
	end), nil, "o app aberto atrás de outro: um quadro por segundo e meio não é engasgo")

	-- quem precisa: em uns 10 s se é ruim, em uns 6 se é péssimo
	for _, fps in { 24, 20, 15 } do
		local at = play(Rules.Meter(), 60, steady(fps))
		t.check(at ~= nil and at >= 9.9 and at < 11.5, fps .. " por segundo o tempo todo: liga em uns 10 s (" .. tostring(at) .. ")")
	end
	for _, fps in { 12, 8, 4 } do
		local at = play(Rules.Meter(), 60, steady(fps))
		t.check(at ~= nil and at >= 5.9 and at < 7.5, fps .. " por segundo: liga em uns 6 s (" .. tostring(at) .. ")")
	end
	local jumpy = play(Rules.Meter(), 60, function(i)
		return if i % 4 < 2 then 0.07 else 0.025 -- metade a 14, metade a 40 por segundo
	end)
	t.check(jumpy ~= nil and jumpy < 12, "aos trancos o tempo todo: liga (" .. tostring(jumpy) .. ")")

	-- no computador é preciso engasgar mais: gravar a tela já derruba até uns 21 por segundo, e a pessoa ainda joga
	local desk = Rules.Device(G, false)
	t.eq(Rules.Device(G, true), G, "o celular fica com os números de sempre")
	t.eq(Rules.Device(G, false), desk, "a mesma tabela toda vez")
	t.check(desk.Slow == G.Desk.Slow and desk.Slow > G.Slow and desk.Need == G.Need and desk.Window == G.Window and desk.Top == G.Top, "o do computador muda só o que o Desk diz")
	local function onDesk(fps: number): number?
		local m, clock = Rules.Meter(), 0
		while clock < 600 do
			clock += 1 / fps
			if Rules.Feed(m, 1 / fps, desk) then
				return clock
			end
		end
		return nil
	end
	for _, fps in { 60, 30, 27, 24, 21 } do
		t.eq(onDesk(fps), nil, "computador a " .. fps .. " por segundo: não liga")
	end
	for _, fps in { 18, 15, 8 } do
		local at = onDesk(fps)
		t.check(at ~= nil and at < 11.5, "computador a " .. fps .. " por segundo: liga (" .. tostring(at) .. ")")
	end

	-- depois de ligar o medidor começa de novo: o segundo degrau precisa de outros segundos ruins
	local m = Rules.Meter()
	t.check(play(m, 60, steady(20)) ~= nil and m.Score == 0 and m.Time == 0, "ligou: zera")
	t.check(play(m, 9, steady(20)) == nil and play(m, 3, steady(20)) ~= nil, "e o degrau seguinte leva os mesmos 10 s")
	-- a janela que uma cena corta não vale, e os pontos ficam
	m = Rules.Meter()
	t.check(play(m, 8.1, steady(20)) == nil and m.Score == 4, "quatro janelas ruins: ainda não (" .. m.Score .. ")")
	Rules.Skip(m)
	t.check(m.Time == 0 and m.Frames == 0 and m.Slow == 0 and m.Score == 4, "a cena corta só a janela aberta")
	for _, dt in { 0, -1, 0 / 0 } do
		t.eq(Rules.Feed(m, dt, G), false, "quadro sem sentido: ignora")
	end
	t.check(m.Time == 0 and m.Score == 4, "e não estraga a conta")

	-- a distância que fecha
	local E, L = Config.LowGfx.Ease, Config.LowGfx
	t.eq(Rules.Range(0, E.From, L.ModelCullRange, E.Time), E.From, "começa longe")
	t.eq(Rules.Range(E.Time / 2, E.From, L.ModelCullRange, E.Time), (E.From + L.ModelCullRange) / 2, "no meio do caminho")
	t.eq(Rules.Range(E.Time, E.From, L.ModelCullRange, E.Time), L.ModelCullRange, "e para na distância certa")
	t.eq(Rules.Range(1e9, E.From, L.ModelCullRange, E.Time), L.ModelCullRange, "e fica nela")
	t.eq(Rules.Range(3, E.From, L.ModelCullRange, 0), L.ModelCullRange, "sem tempo: na hora")
	t.check(L.More.ModelCullRange < L.ModelCullRange and L.More.ModelCullRange >= 180 and L.More.SizeFactor <= L.SizeFactor and L.More.SizeFactor >= 4, "o segundo degrau corta mais, e o prédio ainda some pequeno")
	t.check(L.More.CullMargin >= 20 and L.More.CullMargin < L.More.ModelCullRange / 4, "com a folga da borda")
	t.check(Config.Pedestrians.LowMore < Config.Pedestrians.LowGfx and Config.Pedestrians.LowMore >= 2, "e a rua não fica deserta")

	-- quem pode ir embora sem ninguém ver: a câmera olha para +X
	t.check(not Rules.Unseen(50, 0, 0, 1, 0, 0, 3), "bem na frente: não")
	t.check(not Rules.Unseen(50, 0, 80, 1, 0, 0, 3), "no canto do celular deitado (58 graus): não")
	t.check(Rules.Unseen(50, 0, 130, 1, 0, 0, 3), "de lado, a 69 graus: sim")
	t.check(Rules.Unseen(-10, 0, 0, 1, 0, 0, 3), "atrás: sim")
	t.check(not Rules.Unseen(-1, 0, 1, 1, 0, 0, 3), "encostado na câmera: não, um pedaço ainda aparece")
	t.check(not Rules.Unseen(50, 0, 130, 1, 0, 0, 60), "e o grande precisa estar mais longe da beira")

	-- o aparelho
	t.eq(Rules.Key(true, 812, 375), "T812x375", "celular deitado")
	t.eq(Rules.Key(true, 375, 812), "T812x375", "em pé é o mesmo")
	t.eq(Rules.Key(false, 1920.4, 1080), "M1920x1080", "computador")
	for _, bad in { "", "T812", "X812x375", "T812x375x", "T81234567x375", 7, {}, "T-1x5" } do
		t.check(not Rules.Valid(bad, 1), "aparelho sem sentido: " .. tostring(bad))
	end
	for _, bad in { 3, -1, 0.5, 0 / 0, "1", true } do
		t.check(not Rules.Valid("T812x375", bad), "degrau sem sentido: " .. tostring(bad))
	end

	-- o save: precisa engasgar em Sure visitas para já entrar leve
	local save = Rules.Clean(nil)
	t.check(save.Key == "" and save.Level == 0 and save.Times == 0 and not save.Hand, "save de quem nunca precisou")
	t.eq(Rules.Told(save, G), nil, "nada a dizer")
	t.eq(G.Sure, 2, "duas visitas")
	save = Rules.Note(save, "T812x375", 1, false)
	t.check(save.Times == 1 and save.Level == 1, "a primeira vez fica anotada")
	t.eq(Rules.Told(save, G), nil, "mas uma vez só pode ser azar: a próxima visita começa normal")
	save = Rules.Note(save, "T812x375", 2, false, true)
	t.check(save.Times == 1 and save.Level == 2, "o segundo degrau na mesma visita não conta outra vez")
	save = Rules.Note(save, "T812x375", 1, false)
	t.check(save.Times == 2 and Rules.Told(save, G) == "T812x375:1", "a segunda visita confirma: daqui em diante já entra leve")
	t.eq(Rules.Level("T812x375:1", "T812x375"), 1, "neste aparelho")
	t.eq(Rules.Level("T812x375:1", "M1920x1080"), nil, "no computador da mesma pessoa, normal")
	t.eq(Rules.Level(nil, "T812x375"), nil, "sem nada guardado")
	t.eq(Rules.Level("lixo", "T812x375"), nil, "ou com lixo")
	t.eq(Rules.Level("T812x375:7", "T812x375"), nil, "ou com um degrau que não existe")
	t.check(Rules.Note(save, "M1920x1080", 1, false).Times == 1, "outro aparelho começa a conta dele")
	-- a mão manda
	local off = Rules.Note(save, "T812x375", 0, true)
	t.eq(Rules.Told(off, G), "T812x375:0", "desligou à mão: a próxima visita já sabe")
	t.eq(Rules.Note(off, "T812x375", 1, false), off, "e o automático não passa por cima")
	t.eq(Rules.Told(Rules.Note(save, "T812x375", 1, true), G), "T812x375:1", "ligou à mão: vale já na próxima visita")
	t.eq(Rules.Told(Rules.Note(Rules.Note(save, "T812x375", 1, true), "T812x375", 2, false), G), "T812x375:2", "e se ainda engasgar, o segundo degrau fica guardado também")
	t.eq(Rules.Note(save, "T812x375", 0, false), save, "sozinho ele nunca desliga")
	-- save estragado
	for _, bad in { 5, "x", { Key = 3 }, { Key = "T812x375" }, { Key = "T812x375", Level = 9 }, { Key = "lixo", Level = 1, Times = 5 } } do
		t.eq(Rules.Told(Rules.Clean(bad), G), nil, "save estragado: como se não houvesse")
	end
	local odd = Rules.Clean({ Key = "T812x375", Level = 1, Times = 0 / 0, Hand = "sim" })
	t.check(odd.Times == 0 and odd.Hand == false, "número ou marca sem sentido: zero")

	t.check(G.Slow > 1 / 30 and G.Slow <= 1 / 24, "o limite fica abaixo dos 30 da bateria e acima do que já não dá para jogar")
	t.check(G.Settle >= 5 and G.Rest >= 5 and G.Top == 2, "dá tempo de assentar antes de medir")
end
