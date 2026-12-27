--[[
	ModelCull (ModuleScript em StarterPlayer > StarterPlayerScripts): tira geometria de longe, só da tela de cada um. O jogo não usa
	streaming: todo celular guarda e desenha o mapa inteiro. Os modelos 3D longe da câmera saem do mapa, só nesta tela, e voltam
	quando ela chega perto.
	  • sempre: o miúdo (flor, arbusto, cone, pedra: até Config.Details.Size studs) a mais de Config.Details.ModelCullRange (Crowd,
	    enquanto um grandão está na rua: o carro-forte, o Delegado Robô), e o que fica dentro de uma loja ou de um vagão (o atributo
	    CullAt da âncora: a quantos studs ele aparece), que da rua ninguém vê de longe;
	  • com "gráficos baixos" (o atributo LowGfx do jogador), qualquer modelo mais longe que CullRules.Range (Config.LowGfx: 300 studs,
	    ou SizeFactor vezes o tamanho dele; revisão final da parte A, I3), e a casca quase invisível das lojas e das portas
	    (CullRules.Shell: as peças em blocos que colidem a WallModelAlpha, 0,98, e seguram tiro no servidor) fica com
	    LocalTransparencyModifier 1, perto ou longe: some da passada transparente do celular (é ali, de perto, que ela cobre a tela)
	    e não muda nada no servidor;
	  • o que some é o clone Model3D (o modelo do Blender que o Swaps põe na âncora) de cada âncora que o Shared/CullRules aceita
	    (Cullable: as com peça que se mexe, Pivot_<Rótulo>, ficam sempre), com a folga CullMargin para não piscar na borda. O clone vai
	    para Parent = nil e volta para a mesma âncora (a mesma peça, com o que o servidor mudar nela enquanto isso);
	  • quem some leva o que é dele, para não sobrar nada solto no ar: os letreiros (SurfaceGui) da âncora e, quando é a fachada de uma loja
	    (FRONTS), o resto da loja que não tem corte próprio: as peças em blocos e o que se mexe nela (os itens da vitrine, o letreiro do telhado).
	    Isso só se apaga desta tela (LocalTransparencyModifier e SurfaceGui.MaxDistance), sem sair do mapa: quem anima a peça não nota. A peça
	    que chega numa loja já apagada (num servidor novo os modelos chegam aos poucos) se apaga também. Enquanto
	    dura, a loja tem o atributo Folded (só nesta tela): quem também esconde peça dela (a máscara do Museu, a montanha do Banco) espera
	    e pinta de novo quando ele sai;
	  • a colisão nunca muda: a Hitbox e as peças em blocos ficam onde estão, nada é escrito no servidor e nada sai da tela de
	    outro jogador;
	  • LowGfx desligado: o que ele escondia volta na hora;
	  • quando quem liga é o AutoGfx (o atributo LowGfxAuto), a distância vai fechando aos poucos (Config.LowGfx.Ease): some primeiro o mais
	    longe, e não tudo de uma vez. O segundo degrau dele (LowGfxMore) usa os números de Config.LowGfx.More.
	Como fica leve:
	  - a primeira varredura do Workspace monta a lista das âncoras aos poucos (Config.Details.Scan peças por quadro; as que chegam
	    depois entram pelo DescendantAdded; a que sai do mapa sai da lista, com o clone de volta nela);
	  - a cada quadro olha só Config.LowGfx.CullPerFrame âncoras, em roda (uma volta no mapa em menos de 1 s); se a câmera
	    andou mais que a folga do miúdo desde o começo da volta (nasceu, voltou para a base, a cena de uma loja, a tirolesa), olha
	    todas de uma vez;
	  - o tamanho do modelo é medido uma vez, quando ele aparece; o modelo que chega atrasado (LoadAsset lento) numa âncora já
	    escondida sai do mapa na próxima volta.
	Um erro no laço avisa uma vez, põe tudo de volta e desliga o corte (nada some para sempre).
	  • ModelCull.Start()
	  • ModelCull.Crowd(who, on)   - um grandão entrou na rua ou saiu dela (who = o nome dele): vale na próxima volta, sem travar o quadro
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local CullRules = require(Shared:WaitForChild("CullRules"))
local GfxRules = require(Shared:WaitForChild("GfxRules"))

local ModelCull = {}

local L = Config.LowGfx
local D = Config.Details
local player = Players.LocalPlayer

local SHOPS = { Shops = true, SmallShops = true, BigHeists = true } -- as pastas das lojas no Workspace
local FRONTS = { Shell = true, Fachada = true } -- a âncora do prédio de cada loja
local OUT = 0.5 -- o MaxDistance de um letreiro apagado (0 seria sem limite)

type Rest = { parts: { [BasePart]: number }, guis: { [SurfaceGui]: number } } -- o que foi apagado, e como estava
type Entry = {
	anchor: Model,
	x: number,
	z: number,
	size: number?, -- o maior lado do modelo (studs); nil até o modelo aparecer
	at: number?, -- o CullAt da âncora: o que é de dentro só aparece a até aqui
	far: number, -- o CullSize da âncora: conta como se o modelo fosse deste tamanho (a torre que se vê de longe), ou 0
	shop: Instance?, -- a loja inteira, se esta âncora é a fachada dela
	hidden: boolean,
	clone: Instance?, -- o clone fora do mapa (Parent = nil) enquanto escondida
	rest: Rest?, -- o que ela apagou junto
	late: RBXScriptConnection?, -- a loja apagada escuta o que ainda chega nela
	shells: { BasePart }?, -- a casca quase invisível (achada uma vez, depois da troca)
	shellsOff: boolean,
}

local entries: { Entry } = {}
local known: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any -- as âncoras já vistas: true = tem corte próprio
local started = false
local broken = false
local low = false
local cut: any = nil -- os números do corte dos gráficos leves agora (nil: desligados)
local closing: { goal: any, from: number, at: number, rule: any }? = nil -- a distância ainda está fechando
local crowd: { [string]: boolean } = {} -- os grandões que estão na rua agora
local cursor = 1
local cycleEye: Vector3? = nil
local conn: RBXScriptConnection? = nil

-- uma âncora nova (Model com Model3D e a peça fantasma Anchor) entra na lista
local function consider(inst: Instance)
	if inst.Name == "Anchor" then
		-- a peça fantasma chegou depois do Model: olha o Model de novo
		local parent = inst.Parent
		if parent and parent:IsA("Model") then
			consider(parent)
		end
		return
	end
	if known[inst] ~= nil or not inst:IsA("Model") or type(inst:GetAttribute("Model3D")) ~= "string" then
		return
	end
	local ghost = inst:FindFirstChild("Anchor")
	if not (ghost and ghost:IsA("BasePart")) then
		return -- entra quando a Anchor chegar
	end
	known[inst] = CullRules.Cullable(inst:GetAttributes())
	if not known[inst] then
		return
	end
	local p, far = ghost.Position, inst:GetAttribute("CullSize")
	local shop = if FRONTS[inst.Name] then inst.Parent else nil
	local folder = shop and shop.Parent
	table.insert(entries, {
		anchor = inst :: Model,
		x = p.X,
		z = p.Z,
		size = nil,
		at = inst:GetAttribute("CullAt") :: any,
		far = if type(far) == "number" and far > 0 then far else 0,
		shop = if folder and SHOPS[folder.Name] and folder.Parent == Workspace then shop else nil,
		hidden = false,
		clone = nil,
		rest = nil,
		late = nil,
		shells = nil,
		shellsOff = false,
	})
end

-- a casca quase invisível da âncora (só depois da troca: antes dela as paredes são o visual em blocos)
local function shellsOf(e: Entry): { BasePart }
	local list = e.shells
	if list then
		return list
	end
	local found: { BasePart } = {}
	for _, d in e.anchor:GetDescendants() do
		if d:IsA("BasePart") and CullRules.Shell(d :: any) then
			table.insert(found, d)
		end
	end
	e.shells = found
	return found
end

local function setShells(e: Entry, off: boolean)
	if e.shellsOff == off then
		return
	end
	if off and e.anchor:GetAttribute("Swapped") ~= true then
		return -- ainda em blocos: a casca é o que se vê
	end
	for _, part in shellsOf(e) do
		part.LocalTransparencyModifier = if off then 1 else 0
	end
	e.shellsOff = off
end

-- apaga desta tela um letreiro ou, com `blocks`, uma peça
local function fade(inst: Instance, rest: Rest, blocks: boolean)
	if inst:IsA("SurfaceGui") then
		if inst.MaxDistance ~= OUT then
			rest.guis[inst] = inst.MaxDistance
			inst.MaxDistance = OUT
		end
	elseif blocks and inst:IsA("BasePart") and inst.LocalTransparencyModifier < 1 then
		rest.parts[inst] = inst.LocalTransparencyModifier
		inst.LocalTransparencyModifier = 1
	end
end

-- o mesmo em tudo o que há dentro de inst; a âncora que tem corte próprio cuida do que é dela
local function dim(inst: Instance, rest: Rest, blocks: boolean)
	for _, child in inst:GetChildren() do
		if not known[child] then
			fade(child, rest, blocks)
			dim(child, rest, blocks)
		end
	end
end

-- chegou uma coisa na loja apagada
local function arrived(shop: Instance, inst: Instance, rest: Rest)
	local up: Instance? = inst
	while up and up ~= shop do
		if known[up] then
			return -- é de uma âncora com corte próprio
		end
		up = up.Parent
	end
	fade(inst, rest, true)
end

-- volta tudo como estava (o que outro script mexeu no meio do caminho fica como ele deixou)
local function undim(rest: Rest)
	for part, was in rest.parts do
		if part.LocalTransparencyModifier == 1 then
			part.LocalTransparencyModifier = was
		end
	end
	for gui, was in rest.guis do
		if gui.MaxDistance == OUT then
			gui.MaxDistance = was
		end
	end
end

local function hide(e: Entry)
	local clone = e.anchor:FindFirstChild("Model3D")
	if clone then
		e.clone = clone
		clone.Parent = nil
		if not e.rest then
			local rest: Rest = { parts = {}, guis = {} }
			e.rest = rest
			dim(e.anchor, rest, false)
			local shop = e.shop
			if shop then
				dim(shop, rest, true)
				shop:SetAttribute("Folded", true)
				e.late = shop.DescendantAdded:Connect(function(inst)
					arrived(shop, inst, rest)
				end)
			end
		end
	end
	e.hidden = true
end

local function show(e: Entry)
	local clone, rest, late = e.clone, e.rest, e.late
	e.clone, e.rest, e.late = nil, nil, nil
	e.hidden = false
	if late then
		late:Disconnect()
	end
	if rest then
		undim(rest)
		if e.shop then
			e.shop:SetAttribute("Folded", nil)
		end
	end
	if clone then
		-- a âncora destruída trava o Parent: o pcall segura e o clone vai embora com ela
		pcall(function()
			clone.Parent = e.anchor
		end)
	end
end

local function visit(e: Entry, eye: Vector3)
	local anchor = e.anchor
	if e.size == nil then
		local clone = e.clone or anchor:FindFirstChild("Model3D")
		if clone and clone:IsA("Model") then
			local s = clone:GetExtentsSize()
			e.size = math.max(s.X, s.Y, s.Z, e.far)
		end
	end
	setShells(e, low)
	local rule = CullRules.Rule(e.size, cut, e.at, next(crowd) ~= nil)
	if rule and CullRules.Hidden(e.x - eye.X, e.z - eye.Z, e.size, e.hidden, rule) then
		-- escondendo agora, ou o modelo chegou atrasado numa âncora já escondida
		if not e.hidden or (e.clone == nil and anchor:FindFirstChild("Model3D") ~= nil) then
			hide(e)
		end
	elseif e.hidden then
		show(e)
	end
end

-- onde está a câmera (nil sem câmera)
local function eyeNow(): Vector3?
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else nil
end

-- a distância que está fechando anda um pouco; no fim ficam os números certos
local function close()
	local c = closing
	if not c then
		return
	end
	local elapsed = os.clock() - c.at
	if elapsed >= L.Ease.Time then
		cut, closing = c.goal, nil
	else
		c.rule.ModelCullRange = GfxRules.Range(elapsed, c.from, c.goal.ModelCullRange, L.Ease.Time)
	end
end

local function step()
	local eye = eyeNow()
	if not eye or #entries == 0 then
		return
	end
	close()
	local todo = math.min(L.CullPerFrame, #entries)
	local last = cycleEye
	if last == nil or (eye - last).Magnitude > D.CullMargin then
		todo = #entries -- a câmera pulou ou andou demais nesta volta: olha todas agora
		cycleEye = eye
	end
	while todo > 0 and #entries > 0 do
		if cursor > #entries then
			cursor = 1
			cycleEye = eye -- uma volta inteira: a próxima conta a partir daqui
		end
		local e = entries[cursor]
		if not e.anchor:IsDescendantOf(Workspace) then
			-- saiu do mapa: devolve o que a tela tirou e esquece (se voltar, entra de novo)
			show(e)
			setShells(e, false)
			known[e.anchor] = nil
			entries[cursor] = entries[#entries]
			entries[#entries] = nil
		else
			visit(e, eye)
			cursor += 1
		end
		todo -= 1
	end
end

local function restoreAll()
	for _, e in entries do
		if e.hidden then
			show(e)
		end
		setShells(e, false)
	end
end

local function stopLoop()
	local c = conn
	conn = nil
	if c then
		c:Disconnect()
	end
end

-- liga o laço (uma vez): a primeira volta vai aos poucos
local function run()
	cycleEye = eyeNow()
	conn = RunService.Heartbeat:Connect(function()
		local ok, err = pcall(step)
		if not ok then
			warn("[ModelCull] parou:", err)
			broken = true
			low, cut, closing = false, nil, nil
			stopLoop()
			pcall(restoreAll)
		end
	end)
	Workspace.DescendantAdded:Connect(consider)
	for i, d in Workspace:GetDescendants() do
		consider(d)
		if i % D.Scan == 0 then
			RunService.Heartbeat:Wait()
		end
	end
end

-- os gráficos baixos ligados, desligados ou um degrau acima: o que muda de regra é olhado de novo (desligou: tudo na hora; ligou: na próxima
-- volta, sem travar o quadro do clique nos Ajustes)
local function apply()
	local on = player:GetAttribute("LowGfx") == true and not broken
	local goal: any = if not on then nil elseif player:GetAttribute("LowGfxMore") == true then L.More else L
	if goal == (if closing then closing.goal else cut) then
		return
	end
	if goal and conn and player:GetAttribute("LowGfxAuto") == true then
		local from = if cut then cut.ModelCullRange else L.Ease.From
		local rule = { ModelCullRange = from, SizeFactor = goal.SizeFactor, CullMargin = goal.CullMargin }
		cut, closing = rule, { goal = goal, from = from, at = os.clock(), rule = rule }
	else
		cut, closing = goal, nil
	end
	low = on
	if not on then
		local eye = eyeNow()
		for _, e in entries do
			if eye then
				visit(e, eye)
			else
				show(e)
				setShells(e, false)
			end
		end
	end
end

function ModelCull.Crowd(who: string, on: boolean)
	crowd[who] = if on then true else nil
end

function ModelCull.Start()
	if started then
		return
	end
	started = true
	for _, name in { "LowGfx", "LowGfxMore" } do
		player:GetAttributeChangedSignal(name):Connect(function()
			local ok, err = pcall(apply)
			if not ok then
				warn("[ModelCull]", err)
			end
		end)
	end
	apply()
	task.spawn(run)
end

return ModelCull
