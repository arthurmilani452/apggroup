-- As animações e cenas ligadas no jogo (F-7): lidas na fonte, porque estes módulos usam serviços do Roblox. Só no Lune: a corrida
-- dos specs no Roblox (game_check.py) tem limite de tamanho, e estes arquivos são grandes
local fs = require("@lune/fs")

return function(t)
	local function src(path)
		return fs.readFile("avenida/src/" .. path)
	end
	local function has(text, what, msg)
		t.check(string.find(text, what, 1, true) ~= nil, msg)
	end
	local SCREEN = "StarterPlayer/StarterPlayerScripts/"

	-- pancadas: a tela de quem ataca toca na hora, as outras pelo efeito Swing (um por ataque aceito, nada por quadro)
	local input = src(SCREEN .. "AttackInput.luau")
	has(input, "BodyAnim.Play(player.Character", "o AttackInput toca o golpe")
	has(input, "BodyClips.ForWeapon(weaponId, def.Kind)", "o golpe certo de cada arma")
	t.check(string.find(input, "TweenService", 1, true) == nil, "o balanço antigo saiu")
	local combat = src("ServerScriptService/Game/Combat.luau")
	local _, sends = string.gsub(combat, 'effect%("Swing"', "")
	t.eq(sends, 1, "um aviso de golpe por ataque")
	local accepted = string.find(combat, "times[weaponId] = now", 1, true)
	local sent = string.find(combat, 'effect("Swing"', 1, true)
	local hit = string.find(combat, "doMelee(player, character, root, weaponId, star)", accepted, true)
	t.check(accepted < sent and sent < hit, "o golpe é avisado depois de aceito e antes de acertar")
	local fx = src(SCREEN .. "FX.luau")
	has(fx, "handlers.Swing = ", "o FX trata o Swing")
	has(fx, "at ~= player.Character", "quem atacou não vê o golpe duas vezes")
	t.eq(t.require("ReplicatedStorage/Shared/Config").FX.Shake.Swing, 0, "golpe dos outros não treme a tela")

	-- o malote e o nocaute seguem os atributos (confiáveis), e o corpo de quem segura um botão é do RobHands (com as pernas de quem está andando)
	local body = src(SCREEN .. "BodyAnim.luau")
	for _, what in { 'GetAttributeChangedSignal("Knocked")', 'GetAttributeChangedSignal("Carrying")', "RunService.PreSimulation", ":Disconnect()", '"AnimationConstraint"', '"LessMotion"', '"LowGfx"' } do
		has(body, what, "BodyAnim: " .. what)
	end
	local stage = src(SCREEN .. "RobStage.luau")
	has(stage, 'BodyAnim.Play(character, "RobHands", {', "o gesto de quem segura entra como um clipe do BodyAnim")
	has(stage, "stage.layer()", "e sai")
	local main = src(SCREEN .. "ClientMain.client.luau")
	has(main, "BodyAnim = BodyAnim.Start,", "o ClientMain liga o BodyAnim")

	-- a fuga: todos os avisos do contrato têm desenho, e o ClientMain entrega
	has(main, 'elseif kind == "EscapeAnim" then', "o ClientMain ouve o aviso da fuga")
	has(main, "EscapeFX.On(data)", "e passa para o EscapeFX")
	has(main, "EscapeFX = EscapeFX.Start,", "o ClientMain liga o EscapeFX")
	has(main, "EscapeFX.Scenes = Cutscenes", "as cenas são as do Cutscenes")
	local escape = src(SCREEN .. "EscapeFX.luau")
	for _, kind in { "Smoke", "Banana", "Slip", "SkateOn", "SkateOff", "SkateFall", "HideIn", "HideOut", "SewerIn", "SewerOut", "Escaped" } do
		has(escape, "function kinds." .. kind .. "(data)", "EscapeFX: " .. kind)
	end
	for _, name in { "Smoke", "Slip", "HideShake", "SewerBurst", "SkateTrail" } do
		has(fx, "handlers." .. name .. " = function", "FX: " .. name)
	end
	local _, scenes = string.gsub(escape, "if data.Mine and [%w%. ]*EscapeFX.Scenes then", "")
	t.eq(scenes, 2, "as cenas só tocam para o próprio jogador")
end
