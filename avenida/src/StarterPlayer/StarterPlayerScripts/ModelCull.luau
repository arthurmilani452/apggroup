--[[
	ModelCull (ModuleScript em StarterPlayer > StarterPlayerScripts): tira geometria de longe, só da tela de cada um. O jogo não usa
	streaming: todo celular guarda e desenha o mapa inteiro. Os modelos 3D longe da câmera saem do mapa, só nesta tela, e voltam
	quando ela chega perto.
	  • sempre: o miúdo (flor, arbusto, cone, pedra: até Config.Details.Size studs) a mais de Config.Details.ModelCullRange (Crowd,
	    enquanto um grandão está na rua: o carro-forte, o Delegado Robô), e o que fica dentro de uma loja ou de um vagão (o atributo
	    CullAt da âncora: a quantos studs ele aparece), que da rua ninguém vê de longe;
	  • com "gráficos baixos" (o atributo LowGfx do jogador), qualquer modelo mais longe que CullRules.Range (Config.LowGfx: 300 studs,
	    ou SizeFactor vezes o tamanho dele; revisão final da parte A, I3; no computador, mais longe: Config.LowGfxDesk), e a casca quase invisível das lojas e das portas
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
	  • NADA PULA NA TELA (Config.CullSmooth; dono, 28/12: "quando estou indo pra frente o mapa está bugando"): o modelo que volta acende em In
	    segundos, e o que some na vista da pessoa se apaga em Out (LocalTransparencyModifier); fora da vista sai na hora. No computador, quem
	    corre recebe tudo um pouco antes (CullRules.Lead): na distância de sempre o modelo já está inteiro. Só vale na hora quando a câmera
	    pula (nasceu, a cena de uma loja), com o mais perto primeiro, e quando a pessoa mexe na chave dos Ajustes;
	  • LowGfx desligado: o que ele escondia volta na hora;
	  • quando quem liga é o AutoGfx (o atributo LowGfxAuto), a distância vai fechando aos poucos (Config.LowGfx.Ease): some primeiro o mais
	    longe, e não tudo de uma vez. O segundo degrau dele (LowGfxMore) usa os números do .More de cada tabela.
	Como fica leve:
	  - a primeira varredura do Workspace monta a lista das âncoras aos poucos (Config.Details.Scan peças por quadro; as que chegam
	    depois entram pelo DescendantAdded; a que sai do mapa sai da lista, com o clone de volta nela);
	  - a cada quadro olha só um pedaço das âncoras, em roda: a volta inteira leva CullSmooth.Round, corra a pessoa o quanto correr. Só o pulo
	    da câmera olha todas de uma vez;
	  - pôr um modelo no mapa é o que custa (cada peça avisa meio jogo): no máximo CullSmooth.Show peças entram ou saem por quadro (Cut no
	    pulo), e no máximo Room acendem e OutRoom se apagam ao mesmo tempo. O resto espera a vez, o mais perto primeiro;
	  - o tamanho do modelo é medido uma vez, quando ele aparece; o modelo que chega atrasado (LoadAsset lento) numa âncora já
	    escondida sai do mapa na próxima volta.
	Um erro no laço avisa uma vez, põe tudo de volta e desliga o corte (nada some para sempre).
	  • ModelCull.Start()
	  • ModelCull.Crowd(who, on)   - um grandão entrou na rua ou saiu dela (who = o nome dele): vale na próxima volta, sem travar o quadro
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local CullRules = require(Shared:WaitForChild("CullRules"))
local GfxRules = require(Shared:WaitForChild("GfxRules"))

local ModelCull = {}

local L = Config.LowGfx
local D = Config.Details
local S = Config.CullSmooth
local player = Players.LocalPlayer

local SHOPS = { Shops = true, SmallShops = true, BigHeists = true } -- as pastas das lojas no Workspace
local FRONTS = { Shell = true, Fachada = true } -- a âncora do prédio de cada loja
local OUT = 0.5 -- o MaxDistance de um letreiro apagado (0 seria sem limite)
local SAME = 1e-3 -- a transparência que se lê de volta é a que se escreveu, a menos disto
local LONG = 0.1 -- um quadro mais longo que isto (s) conta como isto: quem acende num engasgo não pula de uma vez
local STEADY = 0.2 -- em quanto tempo (s) a velocidade da câmera acompanha a de verdade

-- um modelo no meio do caminho de acender ou de se apagar: cada peça, a transparência que ela tem de verdade e a última escrita aqui
type Veil = { parts: { BasePart }, base: { number }, last: { number }, own: number, p: number, see: number, way: number }
type Rest = { parts: { [BasePart]: number }, guis: { [SurfaceGui]: number } } -- o que foi apagado, e como estava
type Entry = {
	anchor: Model,
	x: number,
	y: number,
	z: number,
	size: number?, -- o maior lado do modelo (studs); nil até o modelo aparecer
	at: number?, -- o CullAt da âncora: o que é de dentro só aparece a até aqui
	far: number, -- o CullSize da âncora: conta como se o modelo fosse deste tamanho (a torre que se vê de longe), ou 0
	shop: Instance?, -- a loja inteira, se esta âncora é a fachada dela
	hidden: boolean, -- pela regra, ela não aparece (o modelo pode ainda estar se apagando, ou esperando a vez)
	away: number, -- a que distância da câmera ela estava da última vez (studs)
	count: number, -- quantas peças o modelo tem (0: ainda não se contou)
	clone: Instance?, -- o clone fora do mapa (Parent = nil) enquanto escondida
	veil: Veil?, -- está acendendo ou se apagando
	line: { coming: boolean?, going: boolean? }, -- em que filas ela está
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
local coming: { Entry } = {} -- fora do mapa, esperando a vez de voltar
local going: { Entry } = {} -- no mapa, esperando a vez de sair
local veils: { Entry } = {} -- acendendo ou se apagando agora
local lighting, dimming = 0, 0 -- quantas peças fazem cada coisa neste quadro
local swift = 0 -- quantas âncoras ainda se olham sem aos poucos (a chave dos Ajustes; o pulo da câmera)
local lastEye: Vector3? = nil
local vx, vz = 0, 0 -- a velocidade da câmera no chão (studs/s)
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
		y = p.Y,
		z = p.Z,
		size = nil,
		at = inst:GetAttribute("CullAt") :: any,
		far = if type(far) == "number" and far > 0 then far else 0,
		shop = if folder and SHOPS[folder.Name] and folder.Parent == Workspace then shop else nil,
		hidden = false,
		away = 0,
		count = 0,
		clone = nil,
		veil = nil,
		line = {},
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

-- anota o que some junto com o modelo: o letreiro se apaga aqui mesmo; a peça, com `blocks`, quem apaga é o véu dela
local function note(inst: Instance, rest: Rest, blocks: boolean)
	if inst:IsA("SurfaceGui") then
		if inst.MaxDistance ~= OUT then
			rest.guis[inst] = inst.MaxDistance
			inst.MaxDistance = OUT
		end
	elseif blocks and inst:IsA("BasePart") and inst.LocalTransparencyModifier < 1 then
		rest.parts[inst] = inst.LocalTransparencyModifier
	end
end

-- o mesmo em tudo o que há dentro de inst; a âncora que tem corte próprio cuida do que é dela
local function noteAll(inst: Instance, rest: Rest, blocks: boolean)
	for _, child in inst:GetChildren() do
		if not known[child] then
			note(child, rest, blocks)
			noteAll(child, rest, blocks)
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
	note(inst, rest, true)
	if rest.parts[inst :: any] then
		(inst :: BasePart).LocalTransparencyModifier = 1
	end
end

-- o que some junto com ela: os letreiros e, se é a fachada, a loja inteira
local function fold(e: Entry): Rest
	local rest: Rest = { parts = {}, guis = {} }
	e.rest = rest
	noteAll(e.anchor, rest, false)
	local shop = e.shop
	if shop then
		noteAll(shop, rest, true)
		shop:SetAttribute("Folded", true)
		e.late = shop.DescendantAdded:Connect(function(inst)
			arrived(shop, inst, rest)
		end)
	end
	return rest
end

-- volta tudo como estava (o que outro script mexeu no meio do caminho fica como ele deixou)
local function unfold(e: Entry)
	local rest, late = e.rest, e.late
	e.rest, e.late = nil, nil
	if late then
		late:Disconnect()
	end
	if not rest then
		return
	end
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
	if e.shop then
		e.shop:SetAttribute("Folded", nil)
	end
end

local function add(v: Veil, part: BasePart, base: number, now: number)
	if base < 1 then -- a que outro script já escondeu fica com ele
		local n = #v.parts + 1
		v.parts[n], v.base[n], v.last[n] = part, base, now
	end
end

-- o véu dela: as peças do modelo (as `own` primeiras) e o que some junto; `see` = quanto aparecem agora (0 ou 1)
local function veilOf(clone: Instance, rest: Rest, see: number): Veil
	local v: Veil = { parts = {}, base = {}, last = {}, own = 0, p = see, see = see, way = 0 }
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") then
			add(v, d, d.LocalTransparencyModifier, d.LocalTransparencyModifier)
		end
	end
	v.own = #v.parts
	for part, was in rest.parts do
		local now = part.LocalTransparencyModifier
		if math.abs(now - (if see == 1 then was else 1)) < SAME then -- mudou enquanto estava apagada: fica como está
			add(v, part, was, now)
		end
	end
	return v
end

-- todas as peças do véu com `see` (0 a 1) da transparência delas; a que outro script mexeu no meio do caminho fica como ele deixou
local function paint(v: Veil, see: number)
	v.see = see
	for i, part in v.parts do
		if math.abs(part.LocalTransparencyModifier - v.last[i]) < SAME then
			local value = 1 - (1 - v.base[i]) * see
			part.LocalTransparencyModifier = value
			v.last[i] = value
		else
			v.last[i] = math.huge -- nunca mais bate: é do outro
		end
	end
end

-- quantas peças o modelo tem (o que custa pôr ou tirar)
local function weigh(e: Entry, clone: Instance): number
	if e.count == 0 then
		e.count = math.max(1, #clone:GetDescendants())
	end
	return e.count
end

-- o modelo saiu: fora do mapa ele fica com a transparência de sempre
local function out(e: Entry, v: Veil, clone: Instance)
	e.veil = nil
	e.clone = clone
	clone.Parent = nil
	for i = 1, v.own do
		if math.abs(v.parts[i].LocalTransparencyModifier - v.last[i]) < SAME then
			v.parts[i].LocalTransparencyModifier = v.base[i]
		end
	end
end

-- começa a se apagar (now = de uma vez)
local function hide(e: Entry, now: boolean)
	local clone = e.anchor:FindFirstChild("Model3D")
	if not clone then
		return
	end
	local v = veilOf(clone, e.rest or fold(e), 1)
	if now then
		paint(v, 0)
		out(e, v, clone)
	else
		v.way = -1
		e.veil = v
		table.insert(veils, e)
	end
end

-- volta para o mapa, apagado, e começa a acender (now = já inteiro)
local function show(e: Entry, now: boolean)
	local clone, rest = e.clone, e.rest
	e.clone = nil
	if not clone then
		return
	end
	local v: Veil? = nil
	if not now then
		v = veilOf(clone, rest or { parts = {}, guis = {} }, 0)
		paint(v :: Veil, 0)
	end
	-- a âncora destruída trava o Parent: o pcall segura e o clone vai embora com ela
	pcall(function()
		clone.Parent = e.anchor
	end)
	if v then
		v.way = 1
		e.veil = v
		table.insert(veils, e)
	else
		unfold(e)
	end
end

-- o fim do caminho, agora: inteiro ou fora do mapa
local function finish(e: Entry)
	local v = e.veil
	if not v then
		return
	end
	local clone = e.anchor:FindFirstChild("Model3D")
	if v.way < 0 and clone then
		paint(v, 0)
		out(e, v, clone)
	else
		paint(v, 1)
		e.veil = nil
		unfold(e)
	end
end

-- ninguém está vendo este modelo (atrás da câmera ou fora da vista)?
local function unseen(e: Entry, eye: Vector3, look: Vector3): boolean
	return GfxRules.Unseen(e.x - eye.X, e.y - eye.Y, e.z - eye.Z, look.X, look.Y, look.Z, e.size or 0)
end

-- a regra mudou de ideia sobre ela
local function leave(e: Entry)
	e.hidden = true
	if e.veil then
		e.veil.way = -1 -- estava acendendo: volta pelo mesmo caminho
	elseif not e.line.going then
		e.line.going = true
		table.insert(going, e)
	end
end

local function come(e: Entry)
	e.hidden = false
	if e.veil then
		e.veil.way = 1
	elseif e.clone and not e.line.coming then
		e.line.coming = true
		table.insert(coming, e)
	end
end

local function visit(e: Entry, eye: Vector3, desk: boolean)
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
	local dx, dz = e.x - eye.X, e.z - eye.Z
	e.away = math.sqrt(dx * dx + dz * dz)
	local lead = if desk and e.hidden then CullRules.Lead(dx, dz, vx, vz, S) else 0
	if rule and CullRules.Hidden(dx, dz, e.size, e.hidden, rule, lead, if desk then S.LeadMax else 0) then
		-- escondendo agora, ou o modelo chegou atrasado numa âncora já escondida
		if not e.hidden or (e.clone == nil and e.veil == nil and anchor:FindFirstChild("Model3D") ~= nil) then
			leave(e)
		end
	elseif e.hidden then
		come(e)
	end
end

local function nearest(a: Entry, b: Entry): boolean
	return a.away < b.away
end

-- põe e tira do mapa os da vez: no máximo `budget` peças neste quadro. now = de uma vez, sem aos poucos
local function flush(eye: Vector3, look: Vector3, budget: number, now: boolean)
	local spent = 0
	if #coming > 0 then
		table.sort(coming, nearest)
		local wait: { Entry } = {}
		for _, e in coming do
			local clone = e.clone
			if e.hidden or not clone then
				e.line.coming = nil
				continue -- mudou de ideia enquanto esperava
			end
			local n = weigh(e, clone)
			local whole = now or e.away < S.Near
			if (spent > 0 and spent + n > budget) or (not whole and lighting > 0 and lighting + n > S.Room) then
				table.insert(wait, e)
				continue
			end
			spent += n
			if not whole then
				lighting += n
			end
			e.line.coming = nil
			show(e, whole)
		end
		coming = wait
	end
	if #going > 0 then
		local wait: { Entry } = {}
		for _, e in going do
			local clone = if e.hidden and not e.veil and not e.clone then e.anchor:FindFirstChild("Model3D") else nil
			if not clone then
				e.line.going = nil
				continue -- mudou de ideia, já saiu, ou o modelo ainda não chegou
			end
			local n = weigh(e, clone)
			local whole = now or unseen(e, eye, look)
			if (spent > 0 and spent + n > budget) or (not whole and dimming > 0 and dimming + n > S.OutRoom) then
				table.insert(wait, e)
				continue
			end
			spent += n
			if not whole then
				dimming += n
			end
			e.line.going = nil
			hide(e, whole)
		end
		going = wait
	end
end

-- mais um passo de quem está acendendo ou se apagando
local function fade(dt: number, eye: Vector3, look: Vector3, now: boolean)
	lighting, dimming = 0, 0
	local i = 1
	while i <= #veils do
		local e = veils[i]
		local v = e.veil
		if v then
			v.p = math.clamp(v.p + v.way * math.min(dt, LONG) / (if v.way > 0 then S.In else S.Out), 0, 1)
			if now or v.p == (if v.way > 0 then 1 else 0) or (v.way < 0 and unseen(e, eye, look)) then
				finish(e)
				v = nil
			else
				local see = CullRules.See(v.p, S.Steps)
				if see ~= v.see then
					paint(v, see)
				end
				if v.way > 0 then
					lighting += e.count
				else
					dimming += e.count
				end
			end
		end
		if v then
			i += 1
		else
			veils[i] = veils[#veils]
			veils[#veils] = nil
		end
	end
end

-- tudo no lugar e inteiro, agora (o corte parou, ou a âncora saiu do mapa)
local function restore(e: Entry)
	e.hidden = false
	if e.veil then
		e.veil.way = 1
		finish(e)
	elseif e.clone then
		show(e, true)
	else
		unfold(e)
	end
	setShells(e, false)
end

-- onde está a câmera (nil sem câmera)
local function viewNow(): CFrame?
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame else nil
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

-- a velocidade da câmera no chão. true = ela pulou de um lugar para outro
local function pace(eye: Vector3, dt: number): boolean
	local last = lastEye
	lastEye = eye
	if last == nil or (eye - last).Magnitude > S.Jump then
		vx, vz = 0, 0
		return true
	end
	if dt > 0 then
		local k = math.min(1, dt / STEADY)
		vx += ((eye.X - last.X) / dt - vx) * k
		vz += ((eye.Z - last.Z) / dt - vz) * k
	end
	return false
end

local function step(dt: number)
	local view = viewNow()
	if not view or #entries == 0 then
		return
	end
	local eye, look, desk = view.Position, view.LookVector, not UserInputService.TouchEnabled
	close()
	local jumped = pace(eye, dt)
	-- um pedaço das âncoras, para a volta inteira levar sempre S.Round; a câmera pulou: todas agora
	local todo = if jumped then #entries else math.clamp(math.ceil(#entries * math.min(dt, LONG) / S.Round), math.min(L.CullPerFrame, #entries), #entries)
	if jumped then
		swift = #entries
	end
	local now = swift > 0
	while todo > 0 and #entries > 0 do
		if cursor > #entries then
			cursor = 1
		end
		local e = entries[cursor]
		if not e.anchor:IsDescendantOf(Workspace) then
			-- saiu do mapa: devolve o que a tela tirou e esquece (se voltar, entra de novo)
			restore(e)
			known[e.anchor] = nil
			entries[cursor] = entries[#entries]
			entries[#entries] = nil
		else
			visit(e, eye, desk)
			cursor += 1
		end
		todo -= 1
		swift -= 1
	end
	fade(dt, eye, look, now)
	flush(eye, look, if now then S.Cut else S.Show, now)
	swift = if now and #coming + #going > 0 then math.max(swift, 1) else math.max(swift, 0) -- o pulo só acaba quando todos entraram
end

local function restoreAll()
	for _, e in entries do
		restore(e)
	end
	table.clear(coming)
	table.clear(going)
	table.clear(veils)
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
	local view = viewNow()
	lastEye = if view then view.Position else nil
	conn = RunService.Heartbeat:Connect(function(dt: number)
		local ok, err = pcall(step, dt)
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
-- volta, sem travar o quadro do clique nos Ajustes, e sem aos poucos: a tela dos Ajustes está na frente)
local function apply()
	local on = player:GetAttribute("LowGfx") == true and not broken
	local goal: any = if not on then nil else CullRules.Low(UserInputService.TouchEnabled, player:GetAttribute("LowGfxMore") == true)
	if goal == (if closing then closing.goal else cut) then
		return
	end
	if goal and conn and player:GetAttribute("LowGfxAuto") == true then
		local from = if cut then cut.ModelCullRange else L.Ease.From
		local rule = { ModelCullRange = from, SizeFactor = goal.SizeFactor, CullMargin = goal.CullMargin }
		cut, closing = rule, { goal = goal, from = from, at = os.clock(), rule = rule }
	else
		cut, closing = goal, nil
		swift = #entries
	end
	low = on
	if not on then
		local view = viewNow()
		if not view then
			restoreAll()
			return
		end
		local desk = not UserInputService.TouchEnabled
		for _, e in entries do
			visit(e, view.Position, desk)
		end
		fade(0, view.Position, view.LookVector, true)
		flush(view.Position, view.LookVector, math.huge, true)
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
