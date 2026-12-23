-- As animações e cenas ligadas no jogo (F-7): lidas na fonte, porque estes módulos usam serviços do Roblox
return function(t)
	local function src(path)
		return t.readFile("avenida/src/" .. path)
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

	-- o malote e o nocaute seguem os atributos (confiáveis), e o RobberyFX é dono dos braços enquanto alguém segura E
	local body = src(SCREEN .. "BodyAnim.luau")
	for _, what in { 'GetAttributeChangedSignal("Knocked")', 'GetAttributeChangedSignal("Carrying")', "RunService.PreSimulation", ":Disconnect()", '"AnimationConstraint"', '"LessMotion"', '"LowGfx"' } do
		has(body, what, "BodyAnim: " .. what)
	end
	local robbery = src(SCREEN .. "RobberyFX.luau")
	has(robbery, "BodyAnim.Reserve(character, ARMS)", "o RobberyFX reserva os braços")
	has(robbery, "freeBody(s)", "e devolve")
	local main = src(SCREEN .. "ClientMain.client.luau")
	has(main, "BodyAnim = BodyAnim.Start,", "o ClientMain liga o BodyAnim")
end
