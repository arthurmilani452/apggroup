--[[
	robberyfx_spec: segurando E com cara de filme (parte D, Task 8 do plano 2026-12-17-avenida-fase3-parteD-roubo).
	  - RobberyRules.Quarter(elapsed, hold): o quarto do segurar (0 a 4), nos tempos de verdade de cada caixa e raridade;
	    passou do tempo, 4; antes de começar ou entrada ruim, 0 (sem erro);
	  - RobberyRules.ArmPose(t): os ângulos dos ombros (direito, esquerdo) de 0 ao Config.RobberyFX.Reach, vai e volta sem
	    pulo e volta ao começo a cada ciclo (o começo é o braço solto, o mesmo da volta quando o HeldBy zera);
	  - RobberyRules.Bills(lowGfx): as notas de cada quarto (gráficos baixos: metade);
	  - RobberyRules.Films(robbed, last, every) e Walked(since, now, nudge): em qual roubo a câmera de cinema passa, e quando andar corta a cena;
	  - Config.RobberyFX, os sons Tchaching, Gaveta e Notas com ID e sem a tremida padrão (tocam a cada quarto);
	  - o servidor, pelo texto do código: o HeldBy do LootItem (Game/Loot, como o do Register no Game/Shops) e a escala do clone
	    do caixa (atributo Scale do Caixa3D, Shops.dressRegister), que multiplica a distância da gaveta;
	  - a tela, pelo texto do código: o RobberyFX (o HeldBy, o HoldDuration do prompt, os efeitos pelo FX.Play, a volta de tudo; o corpo é do
	    RobHands, que o RobStage e o BodyAnim desenham) e o ClientMain (num pcall com substituto, como os outros enfeites). O gesto em si, na tela, é
	    medido no roubo_gesto_tela_spec.
	Puro (sem o Lune): roda também dentro do Roblox no game_check.
]]

return function(t)
	local R = t.require("ReplicatedStorage/Shared/RobberyRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local X = Config.RobberyFX

	local function near(a: number, b: number): boolean
		return math.abs(a - b) < 1e-6
	end

	-------------------------------------------------------------------
	-- Config.RobberyFX
	-------------------------------------------------------------------
	t.check(type(X) == "table", "Config.RobberyFX existe")
	if type(X) ~= "table" then
		return
	end
	t.eq(X.Reach, 0.9, "Reach")
	t.eq(X.DrawerOut, 0.8, "DrawerOut")
	t.eq(X.Bills, 8, "Bills")
	t.eq(X.RingRadius, 2.6, "RingRadius")

	-------------------------------------------------------------------
	-- RobberyRules.Films e Walked (a cena do roubo)
	-------------------------------------------------------------------
	local S = X.Scene
	t.check(R.Films(0, nil, S.Every.Register), "caixa: a câmera no 1º roubo")
	t.check(R.Films(1, 0, S.Every.Register) and R.Films(7, 6, S.Every.Register), "caixa: a câmera em todo roubo da loja")
	t.check(not R.Films(1, 0, 3) and R.Films(2, 0, 3), "1 em cada 3: o seguinte não, o outro sim")
	t.check(R.Films(3, nil, 3), "a câmera que o perigo não deixou passar fica para o próximo roubo")
	local order = { "Lendario", "Epico", "Raro", "Comum" }
	for i, rarity in order do
		t.check(type(S.Every[rarity]) == "number" and S.Every[rarity] >= 1 and S.Every[rarity] % 1 == 0, "vitrine " .. rarity .. ": de quantos em quantos roubos")
		t.check(i == 1 or S.Every[rarity] >= S.Every[order[i - 1]], "quanto mais raro o item, mais vezes a câmera passa (" .. rarity .. ")")
	end
	for rarity in Config.Loot.Hold do
		t.check(S.Every[rarity] ~= nil, "a raridade " .. rarity .. " tem a sua vez na câmera")
	end
	t.check(not R.Walked(nil, 10, S.Nudge), "parada não corta a cena")
	t.check(not R.Walked(10, 10 + S.Nudge - 0.01, S.Nudge) and R.Walked(10, 10 + S.Nudge, S.Nudge), "um toque no direcional não corta, andar corta")
	t.check(S.Nudge < S.Wait and S.Danger > math.max(Config.GuardAI.AttackReach, Config.Police.Reach), "o toque é mais curto que a espera, e a câmera volta antes de o policial alcançar")

	-------------------------------------------------------------------
	-- RobberyRules.Quarter
	-------------------------------------------------------------------
	t.check(type(R.Quarter) == "function", "RobberyRules.Quarter existe")
	if type(R.Quarter) == "function" then
		t.eq(R.Quarter(0, 3), 0, "Quarter(0, 3)")
		t.eq(R.Quarter(0.75, 3), 1, "Quarter(0.75, 3)")
		t.eq(R.Quarter(3, 3), 4, "Quarter(3, 3)")
		t.eq(R.Quarter(0.74, 3), 0, "um fio antes do 1º quarto")
		t.eq(R.Quarter(1.5, 3), 2, "metade")
		t.eq(R.Quarter(2.99, 3), 3, "um fio antes do fim")
		t.eq(R.Quarter(9, 3), 4, "passou do tempo: 4 (nunca mais de 4)")
		t.eq(R.Quarter(-1, 3), 0, "antes de começar: 0")
		t.eq(R.Quarter(1, 0), 4, "sem tempo de segurar: já cheio")
		-- os tempos de verdade: o de cada caixa e o de cada raridade, cada quarto exato
		local holds = {}
		for id, shop in Config.Shops do
			holds["caixa " .. id] = shop.Hold
		end
		for rarity, hold in Config.Loot.Hold do
			holds["item " .. rarity] = hold
		end
		for label, hold in holds do
			for k = 0, 4 do
				t.eq(R.Quarter(hold * k / 4, hold), k, ("%s: %d/4 de %g s"):format(label, k, hold))
			end
			t.eq(R.Quarter(hold * 0.24, hold), 0, label .. ": antes do 1º quarto")
		end
		-- entrada ruim: 0, sem erro
		for label, args in
			{
				["sem elapsed"] = { nil, 3 },
				["sem hold"] = { 1, nil },
				["texto"] = { "1", 3 },
				["elapsed NaN"] = { 0 / 0, 3 },
				["hold NaN"] = { 1, 0 / 0 },
			}
		do
			local ok, q = pcall(R.Quarter, args[1], args[2])
			t.check(ok and q == 0, "Quarter com entrada ruim (" .. label .. "): 0 sem erro")
		end
	end

	-------------------------------------------------------------------
	-- RobberyRules.ArmPose
	-------------------------------------------------------------------
	t.check(type(R.ArmPose) == "function", "RobberyRules.ArmPose existe")
	if type(R.ArmPose) == "function" then
		local reach = X.Reach
		local r0, l0 = R.ArmPose(0)
		t.check(r0 == 0 and l0 == 0, "no começo os dois braços estão soltos (0, 0): a mesma pose da volta")
		-- volta ao começo a cada ciclo
		for i = 0, 40 do
			local x = i / 40
			local r, l = R.ArmPose(x)
			for _, k in { 1, 2, 7 } do
				local r2, l2 = R.ArmPose(x + k)
				t.check(near(r, r2) and near(l, l2), ("ArmPose(%g) = ArmPose(%g + %d)"):format(x, x, k))
			end
			t.check(r >= 0 and r <= reach + 1e-9 and l >= 0 and l <= reach + 1e-9, ("ArmPose(%g): de 0 ao Reach"):format(x))
		end
		local r1, l1 = R.ArmPose(1)
		t.check(near(r1, 0) and near(l1, 0), "no fim do ciclo, de volta ao começo")
		-- vai e volta: a mão direita vai ao fundo (o Reach) e volta na primeira metade do ciclo; a esquerda na segunda
		local rq, lq = R.ArmPose(0.25)
		t.check(near(rq, reach) and near(lq, 0), "1/4 do ciclo: a direita no fundo, a esquerda solta")
		local rh, lh = R.ArmPose(0.5)
		t.check(near(rh, 0) and near(lh, 0), "metade do ciclo: as duas de volta")
		local r3, l3 = R.ArmPose(0.75)
		t.check(near(r3, 0) and near(l3, reach), "3/4 do ciclo: a esquerda no fundo, a direita solta")
		-- sobe até o fundo e desce, sem pulo
		local pr, pl = R.ArmPose(0)
		local jumps = 0
		for i = 1, 400 do
			local r, l = R.ArmPose(i / 200)
			if math.abs(r - pr) > 0.05 or math.abs(l - pl) > 0.05 then
				jumps += 1
			end
			local u = (i / 200) % 1
			if u > 0 and u <= 0.25 then
				t.check(r >= pr - 1e-9, ("a direita sobe até 1/4 (%g)"):format(i / 200))
			elseif u > 0.25 and u <= 0.5 then
				t.check(r <= pr + 1e-9, ("a direita volta até 1/2 (%g)"):format(i / 200))
			end
			pr, pl = r, l
		end
		t.eq(jumps, 0, "ArmPose sem pulo (passos de 1/200 de ciclo mudam pouco)")
		-- entrada ruim: os braços soltos, sem erro
		for label, bad in { ["nil"] = false, ["NaN"] = 0 / 0, ["infinito"] = math.huge, ["texto"] = "x" } do
			local ok, r, l = pcall(R.ArmPose, if bad == false then nil else bad)
			t.check(ok and r == 0 and l == 0, "ArmPose com entrada ruim (" .. label .. "): 0, 0 sem erro")
		end
	end

	-------------------------------------------------------------------
	-- RobberyRules.Bills
	-------------------------------------------------------------------
	t.check(type(R.Bills) == "function", "RobberyRules.Bills existe")
	if type(R.Bills) == "function" then
		t.eq(R.Bills(false), X.Bills, "gráficos bons: Config.RobberyFX.Bills notas por quarto")
		t.eq(R.Bills(true), X.Bills // 2, "gráficos baixos: metade das notas")
	end

	-------------------------------------------------------------------
	-- Os sons do segurar: com ID, tocados pela tela de quem está perto, sem a tremida padrão (são 4 por segurar)
	-------------------------------------------------------------------
	for _, key in { "Tchaching", "Gaveta", "Notas" } do
		t.check(string.match(Config.Sounds[key] or "", "^rbxassetid://%d+$") ~= nil, "Config.Sounds." .. key .. " tem ID")
		t.eq(Config.FX.Shake[key], 0, "Config.FX.Shake." .. key .. " (sem tremer a tela)")
	end

	-------------------------------------------------------------------
	-- O servidor (texto): o HeldBy do LootItem e a escala do clone do caixa
	-------------------------------------------------------------------
	local loot = t.readFile("avenida/src/ServerScriptService/Game/Loot.luau")
	local function body(source: string, header: string): string
		return string.match(source, "\n" .. header .. ".-\nend\n") or ""
	end
	t.check(string.find(loot, 'model:SetAttribute("HeldBy", 0)', 1, true) ~= nil, "Loot: o LootItem nasce livre (HeldBy 0)")
	local claim = body(loot, "local function claim%(")
	t.check(string.find(claim, 'SetAttribute("HeldBy", player.UserId)', 1, true) ~= nil, "Loot: claim põe o UserId no HeldBy")
	local unclaim = body(loot, "local function unclaim%(")
	t.check(string.find(unclaim, 'SetAttribute("HeldBy"', 1, true) ~= nil, "Loot: unclaim troca o HeldBy")
	t.check(string.find(unclaim, "held", 1, true) ~= nil, "Loot: unclaim passa o HeldBy para outro que ainda segura o item")
	t.check(string.find(body(loot, "local function onHoldBegan%("), "try(item, player, press)", 1, true) ~= nil
		and string.find(body(loot, "local function try%("), "claim(item, player, press.from", 1, true) ~= nil, "Loot: começar a segurar ocupa o item (HeldBy)")
	t.check(string.find(body(loot, "local function onHoldEnded%("), "unclaim(item, player)", 1, true) ~= nil,
		"Loot: soltar o botão libera o HeldBy")
	t.check(string.find(body(loot, "local function onTriggered%("), "unclaim(item, player)", 1, true) ~= nil,
		"Loot: o Triggered libera o HeldBy")
	t.check(string.find(body(loot, "function Loot.Release%("), "unclaim(", 1, true) ~= nil,
		"Loot: soltar pela fuga libera o HeldBy")
	t.check(string.find(body(loot, "function Loot.OnPlayerRemoving%("), "Loot.Release(", 1, true) ~= nil,
		"Loot: sair do jogo libera o HeldBy")
	t.check(string.find(claim, "HoldMargin", 1, true) ~= nil, "Loot: guarda (Hold + HoldMargin) se o soltar se perder")

	local shops = t.readFile("avenida/src/ServerScriptService/Game/Shops.luau")
	local dress = body(shops, "local function dressRegister%(")
	t.check(string.find(dress, 'clone:SetAttribute("Scale", clone:GetScale())', 1, true) ~= nil,
		"Shops.dressRegister: a escala do clone (Scale) para a tela multiplicar a distância da gaveta")

	-------------------------------------------------------------------
	-- A tela (texto): RobberyFX e ClientMain
	-------------------------------------------------------------------
	local fx = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/RobberyFX.luau")
	for _, need in
		{
			{ 'GetAttributeChangedSignal("HeldBy")', "segue o HeldBy" },
			{ '"LootItems"', "acha os itens (Shops/<Loja>/LootItems)" },
			{ '"Register"', "acha os caixas" },
			{ "HoldDuration", "o tempo do HoldDuration do prompt" },
			{ "Config.Sounds.MaxDistance", "só perto (onde os sons somem)" },
			{ "RobberyRules.Quarter(", "os quartos pelo RobberyRules.Quarter" },
			{ "RobHands.Start(hooks)", "o corpo de quem segura é do RobHands" },
			{ "RobHands.Step(now, dt)", "o gesto anda no mesmo laço" },
			{ "RobHands.Yield(character)", "o gesto sai da frente quando a cena começa" },
			{ "RunService.PreSimulation", "depois da animação do quadro (PreSimulation)" },
			{ '"Caixa3D"', "a gaveta do modelo do caixa (Caixa3D)" },
			{ '"Gaveta_"', "as peças Gaveta_ do modelo" },
			{ "X.DrawerOut", "a distância da gaveta (Config.RobberyFX.DrawerOut)" },
			{ 'GetAttribute("Scale")', "vezes a escala do clone" },
			{ "X.RingRadius", "o anel no raio do Config.RobberyFX.RingRadius" },
			{ 'FX.Play("Tchaching"', "o Tchaching pelo FX.Play (som posicional e modelo do VFX Studio)" },
			{ 'FX.Play("Notas"', "as notas pelo FX.Play" },
			{ 'FX.Play("Gaveta"', "o som da gaveta pelo FX.Play" },
		}
	do
		t.check(string.find(fx, need[1], 1, true) ~= nil, "RobberyFX: " .. need[2])
	end
	local stop = body(fx, "local function stop%(")
	t.check(stop ~= "", "RobberyFX: stop existe (a volta de tudo)")
	for _, need in
		{
			{ ".rest[", "a gaveta no lugar exato de antes" },
			{ ":Destroy()", "o anel some" },
		}
	do
		t.check(string.find(stop, need[1], 1, true) ~= nil, "RobberyFX.stop devolve " .. need[2])
	end

	-- o corpo: quem ouve o dedo é o RobHands (na hora, sem esperar o servidor), quem desenha é o RobStage, pelas juntas do BodyAnim
	local hands = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/RobHands.luau")
	for _, need in
		{
			{ "ProximityPromptService.PromptButtonHoldBegan:Connect(onBegan)", "ouve o dedo nesta tela" },
			{ "PromptButtonHoldEnded:Connect(", "e o soltar" },
			{ "PromptTriggered:Connect(", "e o estouro" },
			{ 'FindFirstChild("Hands")', "os outros pelo que o servidor escreve (Game/Hands)" },
			{ "RobStage.Play(", "desenha pelo RobStage" },
			{ 'BodyAnim.Play(character, "RobHands"', "e pelo clipe, no boneco antigo" },
			{ "PromptFilter.Focus(", "um botão só enquanto segura" },
		}
	do
		t.check(string.find(hands, need[1], 1, true) ~= nil, "RobHands: " .. need[2])
	end
	for file, needs in {
		RobStage = { '"RightShoulder"', '"LeftShoulder"', '"RightElbow"', '"LeftElbow"', "RobPose.Solve(", "BodyAnim.Play(" }, -- quais juntas, e a conta delas
		BodyAnim = { ".Transform = ", "CFrame.identity", "RunService.PreSimulation" }, -- quem escreve, depois da animação, e devolve
	} do
		local text = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/" .. file .. ".luau")
		for _, need in needs do
			t.check(string.find(text, need, 1, true) ~= nil, file .. ": " .. need)
		end
	end

	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(string.find(main, 'require(script.Parent:WaitForChild("RobberyFX"))', 1, true) ~= nil, "ClientMain carrega o RobberyFX")
	t.check(string.find(main, "RobberyFX = {%s*Start = function%(%) end,%s*Robbed = function%(%)%s*return false%s*end,%s*}") ~= nil,
		"ClientMain: se o RobberyFX falhar ao carregar, entra um substituto vazio (e o ASSALTO! segue do jeito de sempre)")
	t.check(string.find(main, "pcall(RobberyFX.Robbed, data.shopId, showHeistTitle)", 1, true) ~= nil,
		"ClientMain pergunta primeiro à cena do roubo se ela põe o ASSALTO!")
	t.check(string.find(main, "RobberyFX = RobberyFX.Start", 1, true) ~= nil,
		"ClientMain liga o RobberyFX com os outros enfeites (cada um num pcall)")
end
