-- O movimento e o som das telas (MotionRules + Config.UI.Motion)
return function(t)
	local R = t.require("ReplicatedStorage/Shared/MotionRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local M = Config.UI.Motion

	-- "Menos movimento": a escolha do jogador manda; sem escolha vale o aparelho; lixo não liga
	t.eq(R.Less(nil, true), true)
	t.eq(R.Less(nil, false), false)
	t.eq(R.Less(nil, nil), false)
	t.eq(R.Less(false, true), false, "desligou nos Ajustes: vale a escolha")
	t.eq(R.Less(true, false), true)
	t.eq(R.Less("sim", nil), false)

	-- o botão: aperta em 0,07 s a 0,96 descendo 2 px, solta em 0,12 s sem passar de 1,03
	t.eq(R.Pressed(false), 0.96)
	t.eq(M.PressTime, 0.07)
	t.eq(M.ReleaseTime, 0.12)
	t.eq(M.Sink, 2)
	t.check(R.Peak() <= 1.03, "a mola passa de 1,03")
	t.check(R.Peak() > 1, "a mola precisa aparecer")
	t.eq(R.Rest(false, false), 1)
	t.eq(R.Rest(true, false), M.Hover)
	-- com menos movimento nada cresce nem encolhe
	t.eq(R.Pressed(true), 1)
	t.eq(R.Rest(true, true), 1)

	-- um toque, um som: o botão e a área de toque avisam juntos
	t.eq(M.SoundGap, 0.05)
	t.eq(R.Allowed(0, nil, M.SoundGap), true)
	t.eq(R.Allowed(1, 1, M.SoundGap), false)
	t.eq(R.Allowed(1.049, 1, M.SoundGap), false)
	t.eq(R.Allowed(1.05, 1, M.SoundGap), true, "o limite já vale")
	t.eq(R.PressSound(false, false), "UiPress")
	t.eq(R.PressSound(false, false, "UiTab"), "UiTab")
	t.eq(R.PressSound(false, false, ""), "", "botão mudo")
	t.eq(R.PressSound(false, true, "UiTab"), "UiDeny", "indisponível")
	t.eq(R.PressSound(true, true), nil, "esperando o servidor: nenhum som")
	t.check(M.BuyQuiet >= 0.3, "toque repetido em comprar")

	-- fechar o painel
	t.eq(M.CloseTime, 0.14)

	-- o número da entrega: nunca passa do valor do servidor e termina exato, até com centavos ou zero
	t.eq(R.Count(0, 1210, 0), 0)
	t.eq(R.Count(0, 1210, 1), 1210)
	t.eq(R.Count(0, 1210, 7), 1210)
	t.eq(R.Count(0, 0, 0.5), 0)
	t.eq(R.Count(500, 500, 0.3), 500)
	local before = -1
	for i = 0, 40 do
		local n = R.Count(0, 987654, i / 40)
		t.check(n >= before and n <= 987654, "o número anda para trás ou passa do valor")
		before = n
	end

	-- os sons das telas: cada chave com o ID do arquivo dela, e o volume mais baixo que o dos efeitos
	local ids = t.require("ReplicatedStorage/Shared/AssetIds")
	for key, name in { UiPress = "press", UiOpen = "open", UiClose = "close", UiTab = "tab", UiEquip = "equip", UiDeny = "deny", ShutterUp = "shutter" } do
		t.check(ids["som_ui_" .. name] ~= nil and Config.Sounds[key] == ids["som_ui_" .. name], "Config.Sounds." .. key .. " é o som_ui_" .. name)
	end
	t.eq(Config.Sounds.UiBuy, Config.Sounds.Tchaching, "comprar toca o tchaching")
	t.check(Config.Sounds.UiVolume < Config.Sounds.Volume, "som de botão mais baixo que os efeitos")
end
