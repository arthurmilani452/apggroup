--[[
	WorldLife (ModuleScript em StarterPlayer > StarterPlayerScripts): a Vida no mapa, o que se mexe só na tela de cada
	jogador (o servidor não gasta nada). Task 21 (Cidade Neon) põe:
	  • Screens  (a peça Screen do telão): troca a imagem do ImageLabel a cada Config.WorldLife.ScreenEvery s, pelas chaves do
	             atributo ("tela_1,tela_3,...", os IDs do Shared/AssetIds);
	  • Hover    (a âncora do holograma, "<rótulo>:<studs>"): a peça <rótulo> do modelo (o Model que o Swaps monta pelo
	             Pivot_/Axis_) sobe e desce; se a âncora também tem Spin no mesmo rótulo, gira aqui junto (a Task 24, que põe o
	             Spin dos marcos, pula as âncoras com Hover);
	  • Sky      (a âncora do holofote, o ângulo de saída em graus): o feixe (Beam do Attachment Beam da âncora até um ponto
	             lá no alto) e a Cabeca do modelo varrem o céu de um lado para o outro, mais fortes à noite;
	  • Steam    (o aro do bueiro): o vapor iluminado subindo (ParticleEmitter);
	  • SkyRoutes (a pasta de rotas): um CarroVoador (ReplicatedStorage.Models3D) em cada rota, voando em laço pelos pontos P1,
	             P2... na velocidade Speed, na cor Color_Body (e o Alpha_ do vidro), sem colisão.
	Task 24 (a Vida no mapa da spec A.8, os barcos da A.6c e os marcos da A.6d) põe:
	  • Spin     (a âncora, "<rótulo>:<rpm>"): a peça que se mexe <rótulo> gira no rpm em volta do eixo dela (a roda-gigante,
	             as pás do moinho, a luz do farol, o carrossel, os itens das vitrines, o Rolo da máquina de dinheiro). Pula as
	             âncoras com Hover (o Hover já gira). Item escondido (transparente) ou tirado do mapa dorme, sem erro; com menos
	             movimento (LessMotion) fica parado. Cada peça sai de um ponto da volta; SpinPhase (graus) escolhe o ponto: é o das
	             engrenagens da Relojoaria, que encaixam uma na outra;
	  • Clock    (a torre do relógio): os ponteiros (Pivot_Ponteiro...; os PonteiroMin... são dos minutos) andam com a hora do
	             DayCycle, desenhados nas 12;
	  • Bob      (os barcos): o clone do modelo sobe e desce ±Bob.Amp e inclina de leve;
	  • Sway     (graus, um número: o clone inteiro gira em volta do X da âncora, o varal de luzes em volta da corda; ou
	             "<rótulo>:<graus>[,<rótulo>:<graus>...]": as peças que se mexem da âncora, cada uma em volta do eixo dela e no tempo
	             dela, o rabo do vira-lata e o tênis pendurado das entradas das zonas); com menos movimento (LessMotion) fica parado;
	  • Blink    ("<rótulo>[,<rótulo>...]", as peças de neon <rótulo>_ do clone; sem o modelo, as de Neon em blocos): piscam,
	             falham ou correm, com o jeito (ou o atributo BlinkMode) e os tempos sorteados pela posição; apagado, o neon vira
	             plástico escuro; com menos movimento fica aceso;
	  • Fountain (o chafariz da praça): cada Attachment Jato da Anchor (o gerador põe: Style, Reach, Rise, Drop) vira o arco de
	             água (WorldLifeRules.Jet): as gotas (ParticleEmitter) e, nos estilos com Beam, o fio d'água (Beam na mesma
	             parábola, a textura correndo);
	  • Gulls    (uma peça fantasma em cima do mar, quantas): as gaivotas (na pasta WorldLife) voam em círculo, sobem e descem,
	             inclinam na curva e batem as asas de vez em quando. Com o modelo de juntas (Config.CritterLook.Gaivota) no
	             Models3D, as asas dobram no pulso, a cabeça olha em volta e uma em cada OneIn leva um chinelo no bico; sem ele,
	             são as de peças simples;
	  • Print    (a máquina de dinheiro das bases, Task 27: "Nota:1.2"): a peça <rótulo> sai pelo eixo dela a cada tantos
	             segundos e brilhos verdes voam dela.
	  As peças que se mexem são os Models <rótulo> que o Swaps monta no clone Model3D (Pivot_/Axis_ da âncora; o UpVector do
	  pivô é o eixo) ou, fora do Swaps (o PlotBuilder monta a máquina de dinheiro), um Model <rótulo> qualquer lá dentro.
	Task 31 (o mar mais vivo da Praia; a água do terreno não muda) põe:
	  • Foam     (a faixa fina na linha da água, o número é quantos studs ela vai e volta; a peça é a faixa de espuma e a
	             Texture põe a renda): a faixa vai para a areia e volta pelo -Z dela, e lá na areia fica mais branca (a
	             Transparency da peça e a da Texture: o efeito vale mesmo se o motor apagar a Texture junto com a peça); a
	             renda corre devagar ao longo da praia; com "gráficos baixos" fica parada;
	  • Fish     (a peça fantasma com os Attachments Salto, os pontos no mar): a cada 5 a 10 s (Config.WorldLife.Fish) um
	             cardume de 1 a School peixes (clones do Peixe do Models3D, cada um de uma cor) salta em arco num ponto
	             sorteado, espirrando água ao sair e ao entrar;
	  • Dolphin  (igual, longe da areia): o golfinho (o clone do Golfinho) salta a cada 30 a 60 s.
	  Os clones são feitos uma vez (no máximo School peixes ou um golfinho por peça fantasma) e reaproveitados em todo salto;
	  sem o modelo no Models3D, ninguém salta (tenta de novo a cada Retry s). Se o modelo de juntas (Config.CritterLook) já
	  chegou, é ele que salta: o corpo dobra no arco, as nadadeiras e a cauda batem e, de vez em quando, o golfinho dá uma
	  cambalhota. As juntas só andam perto e na frente da câmera (lively); o arco, os tempos e as cores são os mesmos.
	Task 32 (rua com mais detalhe) põe:
	  • Traffic  (a âncora do Semaforo, a fase: 0 ou 1): das lâmpadas Vermelho, Amarelo e Verde (os Models que o Swaps junta no
	             clone; sem o modelo, as peças em blocos com esses nomes) só fica acesa a da vez (WorldLifeRules.TrafficLamp no
	             relógio do servidor: todo mundo vê a mesma cor; troca a cada 6 s, com 2 s de amarelo); apagada, a lâmpada vira
	             plástico escuro da cor dela. Só escreve quando a cor troca, então continua com "gráficos baixos" (como o relógio).
	  • WorldLife.Start()
	Task 3 da parte C (a viatura da polícia) põe:
	  • Siren    (a âncora Viatura, atributo Siren = true): os dois giroflex (as peças Giroflex em blocos, com o atributo Color 1
	             ou 2; no modelo do Blender, as Giroflex_FF2828 e Giroflex_285AFF, o vermelho é o 1 e o azul o 2; só as do clone
	             quando ele chega) piscam, um aceso e o outro apagado, trocando a cada Config.Police.Post.Flash s (R.SirenLit no
	             relógio do servidor: todo mundo vê o mesmo). Aceso: neon na cor de Config.Police.Post.Colors e uma PointLight de
	             alcance Post.Light; apagado: plástico escuro. Com "gráficos baixos" só a cor troca, sem luz nenhuma.
	Como fica leve:
	  - um laço só (RunService.Heartbeat) para tudo;
	  - cada coisa com um atributo da tabela HANDLERS (e cada rota do céu) vira uma entrada quando aparece (o Workspace
	    inteiro no começo e o DescendantAdded depois), com o ponto e o alcance dela; a que sai do mapa sai da lista (e entra
	    de novo se voltar);
	  - a cada quadro só andam as entradas a até o alcance da câmera (Config.WorldLife.Range; as rotas, SkyRoutes.Range); a
	    que se afasta dorme (o vapor, o feixe, os jatos, as gaivotas e o carro somem, o neon fica aceso) e o telão só mexe
	    quando a imagem muda;
	  - o que se mexe é achado uma vez e guardado (com o pivô de quando parado): nada de GetDescendants por quadro; o que
	    ainda não chegou é procurado de novo a cada Config.WorldLife.Retry s; o neon só é escrito quando acende ou apaga;
	  - "gráficos baixos" (atributo LowGfx do jogador; pelo AutoGfx, o que sobra sai aos poucos, sem ninguém ver): sem vapor, metade dos feixes e dos carros voadores e (LowGfx.Every) metade
	    das gaivotas, dos jatos, dos balanços, dos barcos, dos letreiros piscando e das máquinas de dinheiro; e (Task 31) a
	    espuma parada e metade dos pontos de salto dos peixes e do golfinho. Os semáforos (Task 32) continuam trocando.
	Para pôr um efeito novo: uma entrada em HANDLERS com o nome do atributo e as funções add (monta a entrada; devolve nil se
	não der), step (cada quadro, perto da câmera) e, se precisar, sleep (quando se afasta) e drop (quando sai do mapa: apaga o
	que a tela criou). Cada uma roda num pcall: uma entrada com erro sai da lista e o resto continua. As contas puras ficam no
	Shared/WorldLifeRules (o Lune testa).
]]

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local DayCycle = require(Shared:WaitForChild("DayCycle"))
local R = require(Shared:WaitForChild("WorldLifeRules"))
local CM = require(Shared:WaitForChild("CritterMoves"))
local CritterRig = require(Shared:WaitForChild("CritterRig"))
local GfxRules = require(Shared:WaitForChild("GfxRules"))

local WorldLife = {}

local W = Config.WorldLife
local player = Players.LocalPlayer

type Entry = {
	kind: any,
	inst: Instance,
	pos: Vector3,
	range: number,
	index: number,
	awake: boolean,
	[string]: any,
}

local entries: { Entry } = {}
local seen: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local counts: { [string]: number } = {}
local low = false
local wait = false -- foi o AutoGfx que ligou os gráficos baixos: o que sobra sai aos poucos, sem ninguém ver
local calm = false -- menos movimento (os Ajustes ou o aparelho): o que gira, balança ou pisca fica parado
local view: CFrame? = nil -- a câmera neste quadro
local localFolder: Folder? = nil

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

-- o que sobra nos gráficos baixos já pode sair da tela? Na hora, se foi a pessoa que os ligou; pelo AutoGfx, só quando ninguém está vendo
local function leaves(at: Vector3, size: number): boolean
	if not wait or not view then
		return true
	end
	local d, look = at - view.Position, view.LookVector
	return GfxRules.Unseen(d.X, d.Y, d.Z, look.X, look.Y, look.Z, size)
end

-- a peça fantasma Anchor de uma âncora (o ponto e o giro no chão)
local function ghostOf(model: Instance): BasePart?
	local g = model:FindFirstChild("Anchor")
	return if g and g:IsA("BasePart") then g else nil
end

-- o Model <rótulo> que o Swaps montou no clone (a peça que se mexe), ou nil se o modelo ainda não chegou
local function mover(model: Instance, label: string): Model?
	local clone = model:FindFirstChild("Model3D")
	local found = clone and clone:FindFirstChild(label)
	return if found and found:IsA("Model") then found else nil
end

-- a pasta só da tela (os carros voadores e as gaivotas)
local function folder(): Folder
	local f = localFolder
	if f and f.Parent then
		return f
	end
	local created = Instance.new("Folder")
	created.Name = "WorldLife"
	created.Parent = Workspace
	localFolder = created
	return created
end

-- Task 24 ----------------------------------------------------------

local LOW_EVERY = W.LowGfx.Every
local BEAM_OUT = 2 -- em quantos segundos um facho do céu se apaga quando os gráficos leves ligam sozinhos
local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"

-- o ponto da entrada: a Anchor da âncora, o pivô do Model ou a peça
local function placeOf(inst: Instance): Vector3?
	local ghost = ghostOf(inst)
	if ghost then
		return ghost.Position
	elseif inst:IsA("Model") then
		return inst:GetPivot().Position
	elseif inst:IsA("BasePart") then
		return inst.Position
	end
	return nil
end

-- o Model <rótulo> que se mexe: o que o Swaps monta no clone Model3D ou, fora do Swaps (o PlotBuilder), um Model com esse
-- nome lá dentro (a busca funda só roda quando não achou, no máximo a cada W.Retry s)
local function searchMover(inst: Instance, label: string): Model?
	local fast = mover(inst, label)
	if fast then
		return fast
	end
	for _, d in inst:GetDescendants() do
		if d.Name == label and d:IsA("Model") then
			return d
		end
	end
	return nil
end

type Mover = { model: Model, base: CFrame, sample: BasePart?, rested: boolean? }

-- a peça que se mexe `label` da entrada, guardada com o pivô de quando foi achada (o "parado"); nil se ainda não chegou ou
-- saiu da âncora
local function moverOf(e: Entry, label: string, t: number): Mover?
	local cache = e.movers
	if not cache then
		cache = {}
		e.movers = cache
	end
	local c = cache[label]
	if c then
		if c.model:IsDescendantOf(e.inst) then
			return c
		end
		cache[label] = nil
	end
	local retry = e.retry
	if retry and retry[label] and t < retry[label] then
		return nil
	end
	local found = searchMover(e.inst, label)
	if not found then
		e.retry = retry or {}
		e.retry[label] = t + W.Retry
		return nil
	end
	local made: Mover = { model = found, base = found:GetPivot(), sample = found:FindFirstChildWhichIsA("BasePart", true) }
	cache[label] = made
	return made
end

-- o clone Model3D inteiro da âncora (o barco, o trecho do varal), guardado com o pivô de quando parado
local function cloneOf(e: Entry): Mover?
	local clone = e.inst:FindFirstChild("Model3D")
	if not (clone and clone:IsA("Model")) then
		return nil
	end
	local c = e.clone
	if not c or c.model ~= clone then
		c = { model = clone, base = clone:GetPivot(), sample = clone:FindFirstChildWhichIsA("BasePart", true) }
		e.clone = c
	end
	return c
end

-- escondida (a parte D esconde o item roubado: transparente) ou sem peça: não mexe
local function isHidden(c: Mover): boolean
	local s = c.sample
	if not (s and s.Parent) then
		s = c.model:FindFirstChildWhichIsA("BasePart", true)
		c.sample = s
	end
	return s == nil or s.Transparency >= 0.99
end

-- mexe a peça (ou o clone) para `cf`; com "gráficos baixos" esta entrada fica parada: volta ao pivô de parada uma vez (cada peça
-- sabe a sua vez: uma âncora pode ter várias, como o rabo e o tênis da entrada do Bairro)
local function moveTo(c: Mover, cf: CFrame?)
	if cf then
		c.rested = false
		c.model:PivotTo(cf)
	elseif not c.rested then
		c.rested = true
		c.model:PivotTo(c.base)
	end
end

local function piece(name: string, size: Vector3, color: { number }, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.Color = rgb(color)
	p.Material = Enum.Material.SmoothPlastic
	if shape then
		p.Shape = shape
	end
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	return p
end

-- a gaivota de peças simples (a tela só): corpo redondo, cabeça, bico, cauda e as asas (a de dentro clara, a ponta escura),
-- com a escala Gulls.Size (a envergadura dá uns 6,6 x Size)
type Gull = { model: Model, parts: { BasePart }, k: number }

local WHITE, GRAY, DARK, BEAK = { 246, 246, 242 }, { 204, 210, 220 }, { 52, 56, 66 }, { 255, 190, 40 }

local function makeGull(): Gull
	local k = W.Gulls.Size
	local m = Instance.new("Model")
	m.Name = "Gaivota"
	local body = piece("Corpo", Vector3.new(0.75, 0.7, 2.3) * k, WHITE)
	local mesh = Instance.new("SpecialMesh")
	mesh.MeshType = Enum.MeshType.Sphere
	mesh.Parent = body
	local parts = {
		body,
		piece("Cabeca", Vector3.one * 0.62 * k, WHITE, Enum.PartType.Ball),
		piece("Bico", Vector3.new(0.14, 0.12, 0.5) * k, BEAK),
		piece("Cauda", Vector3.new(0.55, 0.08, 0.7) * k, GRAY),
		piece("AsaE", Vector3.new(2.0, 0.09, 0.85) * k, GRAY),
		piece("PontaE", Vector3.new(1.0, 0.08, 0.62) * k, DARK),
		piece("AsaD", Vector3.new(2.0, 0.09, 0.85) * k, GRAY),
		piece("PontaD", Vector3.new(1.0, 0.08, 0.62) * k, DARK),
	}
	for _, p in parts do
		p.Parent = m
	end
	return { model = m, parts = parts, k = k }
end

-- põe a gaivota no CFrame do corpo (a frente -Z), com a asa girada `wing` para cima e a ponta `tip` em relação à asa
local function placeGull(g: Gull, body: CFrame, wing: number, tip: number)
	local k, p = g.k, g.parts
	p[1].CFrame = body
	p[2].CFrame = body * CFrame.new(0, 0.22 * k, -1.05 * k)
	p[3].CFrame = body * CFrame.new(0, 0.16 * k, -1.5 * k)
	p[4].CFrame = body * CFrame.new(0, 0.05 * k, 1.3 * k)
	for i, s in { -1, 1 } do
		local hinge = body * CFrame.new(s * 0.3 * k, 0.18 * k, -0.15 * k) * CFrame.Angles(0, 0, s * wing)
		p[3 + 2 * i].CFrame = hinge * CFrame.new(s * 1.0 * k, 0, 0)
		p[4 + 2 * i].CFrame = hinge * CFrame.new(s * 2.0 * k, 0, 0) * CFrame.Angles(0, 0, s * tip) * CFrame.new(s * 0.5 * k, 0, 0)
	end
end

-- Os bichos de juntas daqui (a gaivota, e os do mar mais embaixo): o modelo do Config.CritterLook, o esqueleto (CritterRig) e as poses (CritterMoves).
-- Com rig: as peças, a junta de cada uma, o lugar dela na junta (near) e no bicho parado (still) e onde ela vai ficar (frames). Sem rig é o modelo de hoje
type Puppet = {
	model: Model, rig: CritterRig.Rig?, parts: { BasePart }, joint: { number }, near: { CFrame }, still: { CFrame }, frames: { CFrame },
}

local LOOK = Config.CritterLook
local FADE = 15 -- studs: chegando no limite de longe, as juntas vão parando (nada de tranco)

local function modelNamed(name: string): Model?
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local found = models and models:FindFirstChild(name)
	return if found and found:IsA("Model") then found else nil
end

-- a cópia de um modelo para a tela: a origem na peça Pivot (o meio do corpo), nada colide, toca, entra em consulta nem faz sombra
local function seaClone(template: Model): Model
	local m = template:Clone()
	local pivot = m:FindFirstChild("Pivot", true)
	if pivot and pivot:IsA("BasePart") then
		m.WorldPivot = pivot.CFrame
		pivot:Destroy()
	end
	for _, d in m:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.CastShadow = false
		end
	end
	return m
end

-- o quanto as juntas de quem está em `at` aparecem: 1 perto da câmera, indo a 0 até o limite dele (Near da ficha, ou o de todos); 0 atrás dela, com
-- "gráficos baixos" e com menos movimento
local function lively(look: any, at: Vector3): number
	if low or calm or view == nil then
		return 0
	end
	local way = at - view.Position
	if way:Dot(view.LookVector) < -8 then
		return 0
	end
	return math.clamp(((look.Near or LOOK.Near) - way.Magnitude) / FADE, 0, 1)
end

-- a pose de agora do esqueleto vira a de parado
local function settle(b: Puppet)
	local rig = b.rig
	if rig then
		CritterRig.Solve(rig, CFrame.new())
		for i, j in b.joint do
			b.still[i] = if j == 0 then b.near[i] else rig.frames[j] * b.near[i]
		end
	end
end

-- monta o bicho de juntas `kind` do modelo dele, k vezes o tamanho; without = o rótulo de uma peça que este não tem
local function puppet(kind: string, source: Model, k: number, without: string?): Puppet
	local m = seaClone(source)
	m.Name = kind
	if k ~= 1 then
		m:ScaleTo(m:GetScale() * k)
	end
	local rig = CritterRig.New(LOOK[kind], Vector3.one * k)
	local b: Puppet = { model = m, rig = rig, parts = {}, joint = {}, near = {}, still = {}, frames = {} }
	local origin = m.WorldPivot
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") then
			local j = CritterRig.Joint(rig, d.Name)
			if without and rig.names[j] == without then
				d:Destroy()
			else
				table.insert(b.parts, d)
				table.insert(b.joint, j)
				table.insert(b.near, CritterRig.Near(rig, j, origin:ToObjectSpace(d.CFrame)))
			end
		end
	end
	settle(b)
	return b
end

-- o modelo de hoje, sem juntas
local function plain(source: Model): Puppet
	return { model = seaClone(source), parts = {}, joint = {}, near = {}, still = {}, frames = {} }
end

-- põe o bicho em cf, na pose de agora do esqueleto (posed) ou parado
local function placePuppet(b: Puppet, cf: CFrame, posed: boolean)
	local rig = b.rig
	if not rig then
		b.model:PivotTo(cf)
		return
	end
	if posed then
		CritterRig.Solve(rig, cf)
		for i, j in b.joint do
			b.frames[i] = (if j == 0 then cf else rig.frames[j]) * b.near[i]
		end
	else
		for i, place in b.still do
			b.frames[i] = cf * place
		end
	end
	Workspace:BulkMoveTo(b.parts, b.frames, Enum.BulkMoveMode.FireCFrameChanged)
end

-- a gaivota de juntas número n: parada é planando, e uma em cada OneIn leva o que roubou no bico
local function gullPuppet(source: Model, n: number): Puppet
	local look = LOOK.Gaivota
	local b = puppet("Gaivota", source, W.Gulls.Size, if n % look.OneIn == 1 then nil else look.Extra)
	if b.rig then
		CM.Pose("Gaivota", "Flap", 0, 0, b.rig.pose)
		settle(b)
	end
	return b
end

-- o voo dela no instante t: perto, bate e plana (a mesma batida da de peças), olhando em volta; longe, plana parada
local function flyGull(b: Puppet, cf: CFrame, t: number, plan: any)
	local much = lively(LOOK.Gaivota, cf.Position)
	if b.rig and much > 0 then
		local beats, open = R.GullBeat(t, plan)
		CM.Pose("Gaivota", "Flap", beats, open * much, b.rig.pose)
		CM.Pose("Gaivota", "Glide", t + 7 * plan.phase, if plan.w > 0 then much else -much, b.rig.pose)
	end
	placePuppet(b, cf, much > 0)
end

-- o Attachment no ponto p com o eixo X (o Axis, por onde o Beam curva e o ParticleEmitter Right solta) na direção dir, dentro
-- de `holder` (uma peça)
local function axisAttachment(holder: BasePart, name: string, p: Vector3, dir: Vector3, side: Vector3): Attachment
	local a = Instance.new("Attachment")
	a.Name = name
	a.Parent = holder
	local x = dir.Unit
	a.WorldCFrame = CFrame.fromMatrix(p, x, side:Cross(x), side)
	return a
end

type Jet = { start: Attachment, fx: ParticleEmitter, beam: Beam?, on: boolean }

-- um jato do chafariz: o Attachment Jato do gerador (a boca, o LookVector para onde a água vai) vira as gotas e o fio d'água
local function makeJet(ghost: BasePart, at: Attachment): Jet?
	local F = W.Fountain
	local style = F.Styles[at:GetAttribute("Style")]
	local reach, rise, drop = at:GetAttribute("Reach"), at:GetAttribute("Rise"), at:GetAttribute("Drop")
	if not (style and type(reach) == "number" and type(rise) == "number" and type(drop) == "number") then
		return nil
	end
	local g = F.Gravity
	local vh, vy, T = R.Jet(reach, rise, drop, g)
	if not (vh and vy and T) then
		return nil
	end
	local look = at.WorldCFrame.LookVector
	local h = Vector3.new(look.X, 0, look.Z)
	if h.Magnitude < 1e-3 then
		return nil
	end
	h = h.Unit
	local side = h:Cross(Vector3.yAxis) -- deitado, de lado do arco (o Z dos Attachments)
	local c0, c1, endVy = R.JetCurve(vh, vy, g, T)
	local mouth = at.WorldPosition
	local start = axisAttachment(ghost, "JatoBoca", mouth, h * vh + Vector3.yAxis * vy, side)
	local color = rgb(F.Color)
	local fx = Instance.new("ParticleEmitter")
	fx.Name = "Gotas"
	fx.Texture = SPARKLE
	fx.EmissionDirection = Enum.NormalId.Right
	local speed = math.sqrt(vh * vh + vy * vy)
	fx.Speed = NumberRange.new(speed * 0.97, speed * 1.03)
	fx.Acceleration = Vector3.new(0, -g, 0)
	fx.Drag = 0
	fx.Lifetime = NumberRange.new(T * 0.92, T)
	fx.Rate = style.Rate
	fx.SpreadAngle = Vector2.new(3, 3)
	fx.Rotation = NumberRange.new(0, 360)
	fx.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, style.Size), NumberSequenceKeypoint.new(1, style.Size * 0.6) })
	fx.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.2),
		NumberSequenceKeypoint.new(0.8, 0.45),
		NumberSequenceKeypoint.new(1, 1),
	})
	fx.Color = ColorSequence.new(color)
	fx.LightEmission = 0.35
	fx.LightInfluence = 0.7
	fx.Enabled = false
	fx.Parent = start
	local beam: Beam? = nil
	if style.Beam > 0 then
		local land = mouth + h * reach - Vector3.yAxis * drop
		local stop = axisAttachment(ghost, "JatoFim", land, h * vh + Vector3.yAxis * endVy, side)
		local b = Instance.new("Beam")
		b.Name = "Fio"
		b.Attachment0 = start
		b.Attachment1 = stop
		b.CurveSize0 = c0
		b.CurveSize1 = c1
		b.Segments = 12
		b.FaceCamera = true
		b.Width0 = style.Beam
		b.Width1 = style.Beam * 0.8
		b.Texture = SPARKLE
		b.TextureMode = Enum.TextureMode.Wrap
		b.TextureLength = 1.2
		b.TextureSpeed = 1.6
		b.Color = ColorSequence.new(color)
		b.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.3),
			NumberSequenceKeypoint.new(0.85, 0.45),
			NumberSequenceKeypoint.new(1, 0.9),
		})
		b.LightEmission = 0.4
		b.LightInfluence = 0.6
		b.Enabled = false
		b.Parent = start
		beam = b
	end
	return { start = start, fx = fx, beam = beam, on = false }
end

local function setJet(j: Jet, on: boolean)
	if j.on ~= on then
		j.on = on
		j.fx.Enabled = on
		if j.beam then
			j.beam.Enabled = on
		end
	end
end

-- as peças de neon que piscam: as <rótulo>_ do clone (na ordem dos rótulos e dos nomes); sem o modelo, as de Neon em blocos
type Light = { part: BasePart, material: Enum.Material, color: Color3, dark: Color3, lit: boolean }

local function neonLights(inst: Instance, clone: Instance?, labels: { string }): { Light }
	local found: { BasePart } = {}
	if clone then
		for _, label in labels do
			local prefix = label .. "_"
			local group = {}
			for _, d in clone:GetDescendants() do
				if d:IsA("BasePart") and string.sub(d.Name, 1, #prefix) == prefix and d.Material == Enum.Material.Neon then
					table.insert(group, d)
				end
			end
			table.sort(group, function(a, b)
				return a.Name < b.Name
			end)
			table.move(group, 1, #group, #found + 1, found)
		end
	else
		for _, d in inst:GetDescendants() do
			if d:IsA("BasePart") and d.Material == Enum.Material.Neon and d.Transparency < 1 then
				table.insert(found, d)
			end
		end
	end
	local out = {}
	local dim = W.Blink.Dim
	for _, p in found do
		local c = p.Color
		table.insert(out, { part = p, material = p.Material, color = c, dark = Color3.new(c.R * dim, c.G * dim, c.B * dim), lit = true })
	end
	return out
end

local function setLight(l: Light, on: boolean)
	if l.lit ~= on then
		l.lit = on
		l.part.Material = if on then l.material else Enum.Material.SmoothPlastic
		l.part.Color = if on then l.color else l.dark
	end
end

local function relight(e: Entry)
	for _, l in e.lights or {} do
		setLight(l, true)
	end
end

-- Task 31 ----------------------------------------------------------

local sea = Random.new() -- o sorteio dos saltos (só da tela)

-- o que o cardume pinta no modelo de hoje, e o quanto cada peça escurece (o de juntas diz as dele em Paint, pela cor que está no nome da peça)
local PAINT = { Corpo = 0, Barbatana = 0.18 }

-- pinta as peças <tag>_... ou ..._<tag> do clone (o corpo e as nadadeiras de cada peixe)
local function paint(m: Model, tag: string, color: Color3)
	local prefix, suffix = tag .. "_", "_" .. tag
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") and (string.sub(d.Name, 1, #prefix) == prefix or string.sub(d.Name, -#suffix) == suffix) then
			d.Color = color
		end
	end
end

-- os pontos dos saltos: os Attachments Salto da peça fantasma, no mundo (o meio do arco, no nível da água)
local function leapSpots(ghost: BasePart): { Vector3 }
	local out = {}
	for _, a in ghost:GetChildren() do
		if a:IsA("Attachment") and a.Name == "Salto" then
			table.insert(out, a.WorldPosition)
		end
	end
	return out
end

-- os respingos quando o bicho fura a água: um ParticleEmitter só por peça fantasma (feito no primeiro), levado até o ponto
local function splash(e: Entry, L: any, at: Vector3)
	local fx = e.splash
	if not (fx and fx.Parent and fx.Parent.Parent) then
		local holder = Instance.new("Attachment")
		holder.Name = "Respingo"
		holder.Parent = e.inst
		fx = Instance.new("ParticleEmitter")
		fx.Name = "Respingo"
		fx.Texture = SPARKLE
		fx.EmissionDirection = Enum.NormalId.Top
		fx.Rate = 0
		fx.Speed = NumberRange.new(L.Length * 0.7, L.Length * 1.1)
		fx.SpreadAngle = Vector2.new(35, 35)
		fx.Acceleration = Vector3.new(0, -45, 0)
		fx.Lifetime = NumberRange.new(0.45, 0.8)
		fx.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, L.Length * 0.05), NumberSequenceKeypoint.new(1, L.Length * 0.02) })
		fx.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 1) })
		fx.Color = ColorSequence.new(Color3.fromRGB(225, 245, 255))
		fx.LightEmission = 0.3
		fx.Parent = holder
		e.splash = fx
	end
	local holder = fx and fx.Parent
	if fx and holder and holder:IsA("Attachment") then
		holder.WorldPosition = at
		fx:Emit(L.Splash)
	end
end

-- os clones da entrada saem da tela (parados, longe ou com "gráficos baixos")
local function hideLeap(e: Entry)
	e.jump = nil
	e.next = nil
	for _, c in e.pool do
		c.model.Parent = nil
	end
end

-- começa um salto: o ponto, o rumo e quantos (o cardume); os clones que faltam são feitos aqui, no máximo School (ou um) por
-- entrada; sem o modelo no Models3D (nem o de juntas nem o de hoje) devolve nil
local function startLeap(e: Entry, model: string, L: any, t: number): any
	local look = LOOK[model]
	local jointed = look and modelNamed(look.Model)
	local template = jointed or modelNamed(model)
	if not template then
		return nil
	end
	if e.source ~= template then
		-- chegou o de juntas: os clones do de hoje saem
		for _, c in e.pool do
			c.model:Destroy()
		end
		e.pool, e.source = {}, template
	end
	local n = if L.School then sea:NextInteger(1, L.School) else 1
	for k = #e.pool + 1, n do
		e.pool[k] = if jointed then puppet(model, jointed, 1) else plain(template)
	end
	if L.Colors then
		for k = 1, n do
			local c = rgb(L.Colors[sea:NextInteger(1, #L.Colors)])
			for tag, dark in if jointed then look.Paint else PAINT do
				paint(e.pool[k].model, tag, c:Lerp(Color3.new(0, 0, 0), dark))
			end
		end
	end
	local dx, dz = R.LeapDir(sea:NextNumber(), sea:NextNumber(), L.Turn)
	return {
		start = t,
		at = e.spots[sea:NextInteger(1, #e.spots)],
		dir = Vector3.new(dx, 0, dz),
		side = Vector3.new(-dz, 0, dx),
		look = look,
		act = if look and look.Flip and sea:NextNumber() < look.Flip then "Flip" else "Leap", -- a cambalhota, de vez em quando
		n = n,
		out = {},
		back = {},
	}
end

-- anda o salto: cada bicho no arco (o nariz seguindo a curva, e o corpo dobrando se ele tem juntas), respingos ao sair e ao entrar; false quando todos voltaram
local function stepLeap(e: Entry, model: string, L: any, j: any, t: number): boolean
	local uOut, uIn = R.LeapSurface(L)
	local running = false
	for k = 1, j.n do
		local body = e.pool[k]
		local side, delay = R.School(k, j.n, L.Spread or 0, L.Stagger or 0)
		local u = (t - j.start - delay) / L.Time
		if u < 0 then
			running = true
			body.model.Parent = nil
		elseif u > 1 then
			body.model.Parent = nil
		else
			running = true
			local along, up, pitch = R.Leap(u, L)
			local ground = j.at + j.side * side + j.dir * (along - L.Length / 2)
			local p = ground + Vector3.new(0, up, 0)
			local much = if body.rig then lively(j.look, p) else 0
			if much > 0 then
				CM.Pose(model, j.act, u, much, body.rig.pose)
			end
			placePuppet(body, CFrame.lookAt(p, p + j.dir * math.cos(pitch) + Vector3.yAxis * math.sin(pitch)), much > 0)
			body.model.Parent = folder()
			local cross = j.at + j.side * side + j.dir * (L.Length * (if u < 0.5 then uOut else uIn) - L.Length / 2)
			if u >= uOut and not j.out[k] then
				j.out[k] = true
				splash(e, L, cross)
			end
			if u >= uIn and not j.back[k] then
				j.back[k] = true
				splash(e, L, cross)
			end
		end
	end
	return running
end

-- a entrada dos bichos do mar (atributo Fish ou Dolphin na peça fantasma dos saltos): o modelo do Models3D e os números L
local function leaper(model: string, L: any)
	return {
		add = function(inst: Instance)
			if not inst:IsA("BasePart") then
				return nil
			end
			local spots = leapSpots(inst)
			if #spots == 0 then
				return nil
			end
			return { pos = inst.Position, spots = spots, pool = {} }
		end,
		step = function(e: Entry, t: number)
			if not R.Shown(e.index, low, LOW_EVERY) and not (wait and e.jump) then -- (o salto que já começou termina)
				if e.next then
					hideLeap(e)
				end
				return
			end
			if not e.next then
				e.next = t + sea:NextNumber(1, L.Every[1]) -- o primeiro salto logo depois de chegar perto
			end
			if not e.jump and t >= e.next then
				e.jump = startLeap(e, model, L, t)
				e.next = if e.jump then t + R.LeapGap(sea:NextNumber(), L.Every) else t + W.Retry
			end
			if e.jump and not stepLeap(e, model, L, e.jump, t) then
				e.jump = nil
			end
		end,
		sleep = hideLeap,
		drop = function(e: Entry)
			for _, c in e.pool do
				c.model:Destroy()
			end
			e.pool = {}
			local holder = e.splash and e.splash.Parent
			if holder then
				holder:Destroy()
			end
		end,
	}
end

-- a espuma volta ao lugar, a peça como o gerador pôs e a Texture na transparência de lá na areia
local function restFoam(e: Entry)
	if not e.rested then
		local part = e.inst :: BasePart
		e.rested = true
		part.CFrame = e.base
		part.Transparency = e.alpha
		for _, tex in e.textures do
			tex.Transparency = W.Foam.Alpha[1]
			tex.OffsetStudsU = 0
		end
	end
end

-- Task 32 ----------------------------------------------------------

local TRAFFIC_LAMPS = { "Vermelho", "Amarelo", "Verde" }

-- as lâmpadas do semáforo (rótulo -> luzes): as peças do Model <rótulo> que o Swaps juntou no clone ou, sem o modelo, as peças
-- em blocos com o nome do rótulo
local function trafficLamps(inst: Instance, clone: Instance?): { [string]: { Light } }
	local out = {}
	local dim = W.Traffic.Dim
	for _, label in TRAFFIC_LAMPS do
		local parts: { BasePart } = {}
		local group = clone and clone:FindFirstChild(label)
		if group then
			for _, d in group:GetDescendants() do
				if d:IsA("BasePart") then
					table.insert(parts, d)
				end
			end
		elseif not clone then
			for _, d in inst:GetChildren() do
				if d.Name == label and d:IsA("BasePart") then
					table.insert(parts, d)
				end
			end
		end
		local lights = {}
		for _, p in parts do
			local c = p.Color
			table.insert(lights, { part = p, material = p.Material, color = c, dark = Color3.new(c.R * dim, c.G * dim, c.B * dim), lit = true })
		end
		out[label] = lights
	end
	return out
end

-- acende de volta as três (como o gerador e o modelo puseram)
local function trafficReset(e: Entry)
	for _, lights in e.lamps or {} do
		for _, l in lights do
			setLight(l, true)
		end
	end
	e.lit = nil
end

-- Task 3 da parte C ------------------------------------------------

local POST = Config.Police.Post

-- o giroflex de cada cor (1 e 2): as peças <Giroflex...> do clone do modelo ou, sem ele, as do corpo em blocos (o atributo Color)
local function sirenLights(inst: Instance, clone: Instance?): { [number]: { Light } }
	local out: { [number]: { Light } } = { {}, {} }
	local dim = W.Blink.Dim
	for _, d in (clone or inst):GetDescendants() do
		if d:IsA("BasePart") then
			local which = R.SirenSide(d.Name, d:GetAttribute("Color"))
			if which then
				local c = d.Color
				table.insert(out[which], { part = d, material = d.Material, color = c, dark = Color3.new(c.R * dim, c.G * dim, c.B * dim), lit = true })
			end
		end
	end
	return out
end

-- tira a luz de uma peça (as da tela, que o servidor não vê)
local function sirenOff(l: Light)
	local light = l.part:FindFirstChild("SirenLight")
	if light then
		light:Destroy()
	end
end

-- põe os giroflex como o gerador e o modelo fizeram (acesos, sem luz)
local function sirenReset(e: Entry)
	for _, lights in e.siren or {} do
		for _, l in lights do
			setLight(l, true)
			sirenOff(l)
		end
	end
	e.lit = nil
end

---------------------------------------------------------------------
-- Os efeitos, por atributo
---------------------------------------------------------------------
local HANDLERS: { [string]: any } = {
	Screens = {
		add = function(inst: Instance)
			local gui = inst:FindFirstChildWhichIsA("SurfaceGui")
			local label = gui and gui:FindFirstChildWhichIsA("ImageLabel")
			local keys = R.List(inst:GetAttribute("Screens"))
			if not (inst:IsA("BasePart") and label and #keys > 0) then
				return nil
			end
			return { pos = inst.Position, label = label, keys = keys, last = -1 }
		end,
		step = function(e: Entry, t: number)
			local i = R.ScreenIndex(t, #e.keys, W.ScreenEvery, e.index)
			if i ~= e.last then
				e.last = i
				local url = AssetIds[e.keys[i]]
				if url then
					e.label.Image = url
				end
			end
		end,
	},
	Hover = {
		add = function(inst: Instance)
			local ghost = ghostOf(inst)
			local label, amp = R.LabelValue(inst:GetAttribute("Hover"))
			if not (inst:IsA("Model") and ghost and label and amp) then
				return nil
			end
			local spinLabel, rpm = R.LabelValue(inst:GetAttribute("Spin"))
			return { pos = ghost.Position, label = label, amp = amp, rpm = if spinLabel == label then rpm or 0 else 0 }
		end,
		step = function(e: Entry, t: number)
			local m = e.part or mover(e.inst, e.label)
			if not m then
				return
			end
			if e.part ~= m then
				e.part, e.base = m, m:GetPivot()
			end
			local up = R.Hover(t, e.amp, W.Hover.Period, e.index)
			m:PivotTo(e.base * CFrame.new(0, up, 0) * CFrame.Angles(0, R.SpinAngle(t, e.rpm), 0))
		end,
	},
	Sky = {
		add = function(inst: Instance)
			local ghost = ghostOf(inst)
			local start = ghost and ghost:FindFirstChild("Beam")
			local phase = inst:GetAttribute("Sky")
			if not (ghost and start and start:IsA("Attachment") and type(phase) == "number") then
				return nil
			end
			local tip = Instance.new("Attachment")
			tip.Name = "BeamTip"
			tip.Position = start.Position + Vector3.new(0, W.Sky.Length, 0)
			tip.Parent = ghost
			local beam = Instance.new("Beam")
			beam.Name = "SkyBeam"
			beam.Attachment0 = start
			beam.Attachment1 = tip
			beam.FaceCamera = true
			beam.Segments = 1
			beam.Width0 = W.Sky.Width[1]
			beam.Width1 = W.Sky.Width[2]
			beam.LightEmission = 1
			beam.LightInfluence = 0
			beam.Color = ColorSequence.new(rgb(W.Sky.Color))
			beam.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0.45),
				NumberSequenceKeypoint.new(0.6, 0.8),
				NumberSequenceKeypoint.new(1, 1),
			})
			beam.Enabled = false
			beam.Parent = ghost
			return { pos = ghost.Position, phase = phase, start = start, tip = tip, beam = beam }
		end,
		step = function(e: Entry, t: number)
			local on = not (low and e.index % W.LowGfx.BeamsEvery ~= 0)
			-- pelo AutoGfx o facho vai se apagando (ele é só luz: com o brilho a zero, some)
			e.lit = if on then 1 elseif wait then math.max(0, (e.lit or 1) - (t - (e.last or t)) / BEAM_OUT) else 0
			e.last = t
			e.beam.Enabled = e.lit > 0
			if e.lit <= 0 then
				return
			end
			local yaw = R.SkyYaw(t, e.phase, W.Sky.Swing, W.Sky.Period)
			local x, y, z = R.SkyDir(yaw, W.Sky.Tilt)
			e.tip.Position = e.start.Position + Vector3.new(x, y, z) * W.Sky.Length
			e.beam.Brightness = (W.Sky.Day + (W.Sky.Night - W.Sky.Day) * R.Night(Lighting.ClockTime)) * e.lit
			local head = e.part or mover(e.inst, "Cabeca")
			if head then
				if e.part ~= head then
					e.part, e.base = head, head:GetPivot()
				end
				head:PivotTo(e.base * CFrame.Angles(0, yaw, 0))
			end
		end,
		sleep = function(e: Entry)
			e.beam.Enabled = false
		end,
		drop = function(e: Entry)
			e.beam:Destroy()
			e.tip:Destroy()
		end,
	},
	Steam = {
		add = function(inst: Instance)
			if not inst:IsA("BasePart") then
				return nil
			end
			local S = W.Steam
			local at = Instance.new("Attachment")
			at.Name = "Steam"
			at.Parent = inst
			at.WorldCFrame = CFrame.new(inst.Position + Vector3.new(0, 0.15, 0))
			local fx = Instance.new("ParticleEmitter")
			fx.Name = "Steam"
			fx.Texture = "rbxasset://textures/particles/smoke_main.dds"
			fx.Rate = S.Rate
			fx.Lifetime = NumberRange.new(S.Life[1], S.Life[2])
			fx.Speed = NumberRange.new(S.Speed[1], S.Speed[2])
			fx.SpreadAngle = Vector2.new(14, 14)
			fx.Acceleration = Vector3.new(0.6, 1.2, 0)
			fx.Drag = 0.6
			fx.Rotation = NumberRange.new(0, 360)
			fx.RotSpeed = NumberRange.new(-25, 25)
			fx.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, S.Size[1]), NumberSequenceKeypoint.new(1, S.Size[2]) })
			fx.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0.55),
				NumberSequenceKeypoint.new(0.3, 0.7),
				NumberSequenceKeypoint.new(1, 1),
			})
			fx.Color = ColorSequence.new(rgb(S.Color))
			fx.LightEmission = 0.35
			fx.LightInfluence = 0.6
			fx.Enabled = false
			fx.Parent = at
			return { pos = inst.Position, fx = fx }
		end,
		step = function(e: Entry)
			e.fx.Enabled = not low
		end,
		sleep = function(e: Entry)
			e.fx.Enabled = false
		end,
		drop = function(e: Entry)
			local at = e.fx.Parent
			if at then
				at:Destroy()
			end
		end,
	},

	-- Task 24 ------------------------------------------------------
	Spin = {
		add = function(inst: Instance)
			if inst:GetAttribute("Hover") ~= nil then
				return nil -- o Hover já gira a peça (os hologramas, o ímã do Ferro-Velho)
			end
			local label, rpm = R.LabelValue(inst:GetAttribute("Spin"))
			local pos = placeOf(inst)
			if not (label and rpm and pos) then
				return nil
			end
			local phase = inst:GetAttribute("SpinPhase")
			return { pos = pos, label = label, rpm = rpm, phase = phase, fixed = ghostOf(inst) ~= nil }
		end,
		step = function(e: Entry, t: number)
			local c = moverOf(e, e.label, t)
			if not c or isHidden(c) then
				return
			end
			if not e.fixed then
				e.pos = c.base.Position -- fora do Swaps (sem Anchor): o ponto é o da peça
			end
			local turn = R.SpinAngle(t, e.rpm) + R.SpinPhase(e.index, e.phase)
			moveTo(c, if calm then nil else c.base * CFrame.Angles(0, turn, 0))
		end,
	},
	Clock = {
		add = function(inst: Instance)
			local pos = placeOf(inst)
			local hands = {}
			for key in inst:GetAttributes() do
				local label = string.match(key, "^Pivot_(Ponteiro%w*)$")
				if label then
					table.insert(hands, { label = label, minute = string.sub(label, 1, 11) == "PonteiroMin" })
				end
			end
			if not pos or #hands == 0 then
				return nil
			end
			return { pos = pos, hands = hands, nextAt = 0 }
		end,
		step = function(e: Entry, t: number)
			if t < e.nextAt then
				return
			end
			e.nextAt = t + W.Clock.Every
			local hour, minute = R.ClockHands(DayCycle.ClockAt(Workspace:GetServerTimeNow(), Config.DayCycle))
			for _, hand in e.hands do
				local c = moverOf(e, hand.label, t)
				if c then
					c.model:PivotTo(c.base * CFrame.Angles(0, if hand.minute then minute else hour, 0))
				end
			end
		end,
		sleep = function(e: Entry)
			e.nextAt = 0
		end,
	},
	Bob = {
		add = function(inst: Instance)
			local ghost = ghostOf(inst)
			if not (inst:IsA("Model") and ghost) then
				return nil
			end
			local p = ghost.Position
			return { pos = p, phase = R.Hash(p.X, p.Y, p.Z, 4) * 2 * math.pi }
		end,
		step = function(e: Entry, t: number)
			local c = cloneOf(e)
			if not c then
				return
			end
			if not R.Shown(e.index, low, LOW_EVERY) then
				moveTo(c, nil)
				return
			end
			local dy, roll, pitch = R.Bob(t, e.phase, W.Bob)
			moveTo(c, c.base * CFrame.new(0, dy, 0) * CFrame.Angles(pitch, 0, roll))
		end,
	},
	Sway = {
		add = function(inst: Instance)
			local value = inst:GetAttribute("Sway")
			local pos = placeOf(inst)
			local whole = type(value) == "number" and value > 0
			local pieces = R.LabelValues(value)
			if not pos or not (whole or #pieces > 0) then
				return nil
			end
			return { pos = pos, pieces = pieces, amp = if whole then value else nil, phase = R.WindPhase(pos.X, pos.Z, W.Sway.Wave) }
		end,
		step = function(e: Entry, t: number)
			local still = calm or not R.Shown(e.index, low, LOW_EVERY)
			if e.amp then
				-- o clone inteiro, em volta do X da âncora (a corda)
				local c = cloneOf(e)
				if c then
					moveTo(c, if still then nil else c.base * CFrame.Angles(R.Sway(t, e.amp, W.Sway.Period, e.phase), 0, 0))
				end
				return
			end
			for k, swing in e.pieces do
				-- a peça que se mexe gira em volta do eixo dela (o UpVector), a segunda um pouco depois da primeira
				local c = moverOf(e, swing.label, t)
				if c then
					local a = R.Sway(t, swing.value, W.Sway.Period, e.phase + (k - 1) * 1.3)
					moveTo(c, if still then nil else c.base * CFrame.Angles(0, a, 0))
				end
			end
		end,
	},
	Blink = {
		power = true,
		add = function(inst: Instance)
			local labels = R.List(inst:GetAttribute("Blink"))
			local p = placeOf(inst)
			if #labels == 0 or not p then
				return nil
			end
			local mode = inst:GetAttribute("BlinkMode")
			local plan = R.BlinkPlan(R.Hash(p.X, p.Y, p.Z, 1), R.Hash(p.X, p.Y, p.Z, 2), R.Hash(p.X, p.Y, p.Z, 3), W.Blink, mode)
			return { pos = p, labels = labels, plan = plan, scanned = false }
		end,
		step = function(e: Entry, t: number)
			local clone = e.inst:FindFirstChild("Model3D")
			if not e.scanned or clone ~= e.model then
				-- o modelo chegou (ou trocou): volta a acender as peças de antes e pega as novas, uma vez
				relight(e)
				e.scanned, e.model = true, clone
				e.lights = neonLights(e.inst, clone, e.labels)
			end
			local steady = calm or not R.Shown(e.index, low, LOW_EVERY)
			local n = #e.lights
			for k, l in e.lights do
				setLight(l, steady or R.BlinkLit(t, e.plan, k, n))
			end
		end,
		sleep = relight,
		drop = relight,
	},
	Fountain = {
		add = function(inst: Instance)
			local ghost = ghostOf(inst)
			if not ghost then
				return nil
			end
			local jets = {}
			for _, at in ghost:GetChildren() do
				if at:IsA("Attachment") and at.Name == "Jato" then
					local ok, jet = pcall(makeJet, ghost, at) -- um jato com erro não leva o chafariz junto
					if ok and jet then
						table.insert(jets, jet)
					elseif not ok then
						warn("[WorldLife] jato em " .. at:GetFullName() .. " falhou:", jet)
					end
				end
			end
			if #jets == 0 then
				return nil
			end
			return { pos = ghost.Position, jets = jets }
		end,
		step = function(e: Entry)
			for k, jet in e.jets do
				setJet(jet, R.Shown(k, low, LOW_EVERY))
			end
		end,
		sleep = function(e: Entry)
			for _, jet in e.jets do
				setJet(jet, false)
			end
		end,
		drop = function(e: Entry)
			for _, jet in e.jets do
				local stop = jet.beam and jet.beam.Attachment1
				jet.start:Destroy()
				if stop then
					stop:Destroy()
				end
			end
		end,
	},
	Gulls = {
		add = function(inst: Instance)
			local n = inst:GetAttribute("Gulls")
			if not (inst:IsA("BasePart") and type(n) == "number" and n >= 1) then
				return nil
			end
			return { pos = inst.Position, count = math.floor(n), birds = {} }
		end,
		step = function(e: Entry, t: number)
			if not e.plans then
				-- cada ponto voa diferente: as gaivotas dele são as de número (ponto - 1) * n + 1 até ponto * n
				e.plans = {}
				for i = 1, e.count do
					e.plans[i] = R.GullPlan((e.index - 1) * e.count + i, e.count, W.Gulls)
				end
			end
			if not e.source and t >= (e.look or 0) then
				-- o modelo de juntas chegou? as de peças simples saem, e as novas entram no lugar
				e.look = t + W.Retry
				e.source = modelNamed(LOOK.Gaivota.Model)
				if e.source then
					for i, bird in e.birds do
						bird.model:Destroy()
						e.birds[i] = nil
					end
				end
			end
			local spot = (e.inst :: BasePart).Position
			for i, plan in e.plans do
				local n = (e.index - 1) * e.count + i
				local bird = e.birds[i]
				if not R.Shown(n, low, LOW_EVERY) and (not bird or bird.model.Parent == nil or leaves(spot + Vector3.new(R.Gull(t, plan)), 4)) then
					if bird then
						bird.model.Parent = nil
					end
					continue
				end
				if not bird then
					bird = if e.source then gullPuppet(e.source, n) else makeGull()
					e.birds[i] = bird
				end
				local x, y, z, vx, vy, vz, bank = R.Gull(t, plan)
				local at = spot + Vector3.new(x, y, z)
				local cf = CFrame.lookAt(at, at + Vector3.new(vx, vy, vz)) * CFrame.Angles(0, 0, bank)
				if bird.rig then
					flyGull(bird, cf, t, plan)
				else
					local wing, tip = R.GullWing(t, plan)
					placeGull(bird, cf, wing, tip)
				end
				bird.model.Parent = folder()
			end
		end,
		sleep = function(e: Entry)
			for _, bird in e.birds do
				bird.model.Parent = nil
			end
		end,
		drop = function(e: Entry)
			for _, bird in e.birds do
				bird.model:Destroy()
			end
		end,
	},
	Print = {
		add = function(inst: Instance)
			local P = W.Print
			local value = inst:GetAttribute("Print")
			local label, every = R.LabelValue(value)
			if value == true then
				label = P.Label
			elseif type(value) == "number" then
				label, every = P.Label, value
			end
			local pos = placeOf(inst)
			if not (label and pos) then
				return nil
			end
			return { pos = pos, label = label, every = if every and every > 0 then every else P.Every, fixed = ghostOf(inst) ~= nil, last = -1 }
		end,
		step = function(e: Entry, t: number)
			local c = moverOf(e, e.label, t)
			if not c or isHidden(c) then
				return
			end
			if not e.fixed then
				e.pos = c.base.Position
			end
			if not R.Shown(e.index, low, LOW_EVERY) then
				moveTo(c, nil)
				return
			end
			local P = W.Print
			local n, slide = R.PrintStep(t, e.every, P.Out)
			moveTo(c, c.base * CFrame.new(0, slide * P.Slide, 0))
			if n ~= e.last then
				e.last = n
				local fx = e.fx
				if not (fx and fx.Parent and fx.Parent.Parent) and c.sample then
					local at = Instance.new("Attachment")
					at.Name = "Notas"
					at.Parent = c.sample
					fx = Instance.new("ParticleEmitter")
					fx.Name = "Notas"
					fx.Texture = SPARKLE
					fx.EmissionDirection = Enum.NormalId.Top
					fx.Speed = NumberRange.new(4, 6)
					fx.SpreadAngle = Vector2.new(25, 25)
					fx.Acceleration = Vector3.new(0, -6, 0)
					fx.Lifetime = NumberRange.new(0.8, 1.2)
					fx.Rate = 0
					fx.Size = NumberSequence.new(0.35)
					fx.Color = ColorSequence.new(Color3.fromRGB(90, 220, 110))
					fx.LightEmission = 0.5
					fx.Parent = at
					e.fx = fx
				end
				local at = fx and fx.Parent
				if fx and at and at:IsA("Attachment") then
					-- os brilhos verdes saem da boca da máquina (o fim do curso da nota), pelo eixo dela
					at.WorldCFrame = c.base * CFrame.new(0, P.Slide, 0)
					fx:Emit(P.Burst)
				end
			end
		end,
		drop = function(e: Entry)
			if e.fx and e.fx.Parent then
				e.fx.Parent:Destroy()
			end
		end,
	},

	-- Task 31 ------------------------------------------------------
	Foam = {
		add = function(inst: Instance)
			local amp = inst:GetAttribute("Foam")
			if not (inst:IsA("BasePart") and type(amp) == "number" and amp > 0) then
				return nil
			end
			local textures = {}
			for _, c in inst:GetChildren() do
				if c:IsA("Texture") then
					table.insert(textures, c)
				end
			end
			local p = inst.Position
			return {
				pos = p,
				amp = amp,
				base = inst.CFrame,
				alpha = inst.Transparency,
				textures = textures,
				phase = R.Hash(p.X, p.Y, p.Z, 5) * 2 * math.pi,
			}
		end,
		step = function(e: Entry, t: number)
			if low then
				restFoam(e)
				return
			end
			e.rested = false
			local Fo = W.Foam
			local part = e.inst :: BasePart
			local off, alpha = R.Foam(t, e.amp, Fo.Period, e.phase, Fo.Alpha)
			local _, partAlpha = R.Foam(t, e.amp, Fo.Period, e.phase, Fo.Part)
			part.CFrame = e.base * CFrame.new(0, 0, -off) -- o -Z da faixa olha a areia: offset > 0 sobe na areia
			part.Transparency = partAlpha -- a faixa (a peça) também fica mais branca lá na areia
			for _, tex in e.textures do
				tex.Transparency = alpha
				tex.OffsetStudsU = (t * Fo.Drift) % math.max(tex.StudsPerTileU, 1e-3)
			end
		end,
		sleep = restFoam,
	},
	Fish = leaper("Peixe", W.Fish),
	Dolphin = leaper("Golfinho", W.Dolphin),
	Traffic = {
		power = true,
		add = function(inst: Instance)
			local phase = inst:GetAttribute("Traffic")
			local pos = placeOf(inst)
			if type(phase) ~= "number" or not pos then
				return nil
			end
			return { pos = pos, phase = phase }
		end,
		step = function(e: Entry)
			local clone = e.inst:FindFirstChild("Model3D")
			if not e.lamps or clone ~= e.model then
				-- o modelo chegou (ou trocou): acende as de antes e pega as lâmpadas novas, uma vez
				trafficReset(e)
				e.model = clone
				e.lamps = trafficLamps(e.inst, clone)
			end
			-- o relógio do servidor (todo mundo vê a mesma cor); só escreve quando a cor troca
			local lit = R.TrafficLamp(Workspace:GetServerTimeNow(), e.phase, W.Traffic)
			if lit ~= e.lit then
				e.lit = lit
				for label, lights in e.lamps do
					for _, l in lights do
						setLight(l, label == lit)
					end
				end
			end
		end,
		drop = trafficReset,
	},
	Siren = {
		add = function(inst: Instance)
			local pos = placeOf(inst)
			if inst:GetAttribute("Siren") ~= true or not pos then
				return nil
			end
			return { pos = pos }
		end,
		step = function(e: Entry)
			local clone = e.inst:FindFirstChild("Model3D")
			if not e.siren or clone ~= e.model then
				-- o modelo chegou (ou trocou): volta as de antes e pega os giroflex novos, uma vez
				sirenReset(e)
				e.model = clone
				e.siren = sirenLights(e.inst, clone)
			end
			-- o relógio do servidor (todo mundo vê o mesmo); com "gráficos baixos" só a cor troca, e a luz sai
			local lit = R.SirenLit(Workspace:GetServerTimeNow(), POST.Flash)
			if lit ~= e.lit or low ~= e.low then
				e.lit, e.low = lit, low
				for which, lights in e.siren do
					for _, l in lights do
						local on = which == lit
						setLight(l, on)
						local light = l.part:FindFirstChild("SirenLight")
						if on and not low then
							if not light then
								local created = Instance.new("PointLight")
								created.Name = "SirenLight"
								created.Shadows = false
								created.Brightness = 3
								created.Range = POST.Light
								created.Color = rgb(POST.Colors[which])
								created.Parent = l.part
							end
						elseif light then
							light:Destroy()
						end
					end
				end
			end
		end,
		sleep = function(e: Entry)
			-- longe da câmera: apaga a luz (o neon que sobrar fica como estava; a próxima volta recomeça)
			for _, lights in e.siren or {} do
				for _, l in lights do
					sirenOff(l)
				end
			end
			e.lit = nil
		end,
		drop = sirenReset,
	},
}

-- as rotas do céu (a pasta SkyRoutes, não um atributo): um carro voador por rota
local ROUTES = {
	add = function(route: Instance)
		local pts = {}
		for _, p in route:GetChildren() do
			local k = tonumber(string.match(p.Name, "^P(%d+)$"))
			if k and p:IsA("BasePart") then
				pts[k] = { p.Position.X, p.Position.Y, p.Position.Z }
			end
		end
		local speed = route:GetAttribute("Speed")
		if #pts < 3 or type(speed) ~= "number" then
			return nil
		end
		local sum = Vector3.zero
		for _, q in pts do
			sum += Vector3.new(q[1], q[2], q[3])
		end
		return { pos = sum / #pts, range = W.SkyRoutes.Range, points = pts, speed = speed, length = R.RouteLength(pts) }
	end,
	step = function(e: Entry, t: number)
		local hidden = low and e.index % W.LowGfx.CarsEvery ~= 0
		local car = e.car
		if not car then
			local models = ReplicatedStorage:FindFirstChild("Models3D")
			local template = models and models:FindFirstChild("CarroVoador")
			if hidden or not (template and template:IsA("Model")) then
				return -- o modelo ainda não chegou (ou o carro está desligado): tenta de novo no próximo quadro
			end
			car = WorldLife.PrepareCar(template, e.inst)
			e.car = car
		end
		if hidden and (car.Parent == nil or leaves(car:GetPivot().Position, 12)) then
			car.Parent = nil
			return
		end
		local x, y, z, tx, ty, tz = R.Route(e.points, t * e.speed + e.length * (e.index - 1) / 4)
		local at = Vector3.new(x, y, z)
		car:PivotTo(CFrame.lookAt(at, at + Vector3.new(tx, ty, tz)))
		car.Parent = folder()
	end,
	sleep = function(e: Entry)
		if e.car then
			e.car.Parent = nil
		end
	end,
}

-- o clone do CarroVoador para uma rota: a origem na peça Pivot (o pé), nada colide, a cor e o vidro pelos atributos
-- Color_<Rótulo> e Alpha_<Rótulo> da rota (como o Swaps faz nas âncoras)
function WorldLife.PrepareCar(template: Model, route: Instance): Model
	local car = template:Clone()
	local pivot = car:FindFirstChild("Pivot", true)
	if pivot and pivot:IsA("BasePart") then
		car.WorldPivot = pivot.CFrame
		pivot:Destroy()
	end
	for _, d in car:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.CastShadow = false
			for key, value in route:GetAttributes() do
				local prefix = string.sub(key, 7) .. "_"
				if string.sub(d.Name, 1, #prefix) == prefix then
					if string.sub(key, 1, 6) == "Color_" and typeof(value) == "Color3" then
						d.Color = value
					elseif string.sub(key, 1, 6) == "Alpha_" and type(value) == "number" then
						d.Transparency = value
					end
				end
			end
		end
	end
	car.Name = "CarroVoador"
	return car
end

---------------------------------------------------------------------
-- Entradas e o laço
---------------------------------------------------------------------
local function register(kind: any, name: string, inst: Instance)
	local ok, entry = pcall(kind.add, inst)
	if not ok then
		warn("[WorldLife] " .. name .. " em " .. inst:GetFullName() .. " falhou:", entry)
		return
	end
	if entry then
		counts[name] = (counts[name] or 0) + 1
		entry.kind, entry.inst, entry.index, entry.awake = kind, inst, counts[name], false
		entry.range = entry.range or W.Range
		table.insert(entries, entry :: any)
	end
end

local function consider(inst: Instance)
	if seen[inst] then
		return
	end
	if inst.Name == "SkyRoutes" and inst:IsA("Folder") then
		seen[inst] = true
		for _, route in inst:GetChildren() do
			register(ROUTES, "SkyRoutes", route)
		end
		return
	end
	local attrs = inst:GetAttributes()
	if next(attrs) == nil then
		return -- quase tudo no mapa: sem atributo nenhum
	end
	for name, kind in HANDLERS do
		if attrs[name] ~= nil then
			seen[inst] = true
			register(kind, name, inst)
		end
	end
end

local started = false
local t0 = 0
WorldLife.Out = false -- o apagão (ClimaFX): o que vive da tomada (neon que pisca, semáforo) dorme, e quem apaga e acende é ele

local function step()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	view = camera.CFrame
	local eye = camera.CFrame.Position
	local t = os.clock() - t0
	low = player:GetAttribute("LowGfx") == true
	wait = low and player:GetAttribute("LowGfxAuto") == true
	calm = player:GetAttribute("LessMotion") == true
	local i = 1
	while i <= #entries do
		local e = entries[i]
		if not e.inst:IsDescendantOf(Workspace) then
			-- saiu do mapa (o item roubado, a base reconstruída): apaga o que a tela criou e, se voltar, entra de novo
			local undo = e.kind.drop or e.kind.sleep
			if undo then
				pcall(undo, e)
			end
			seen[e.inst] = nil
			table.remove(entries, i)
			continue
		end
		local d = e.pos - eye
		if R.Near(d.X, d.Y, d.Z, e.range) and not (WorldLife.Out and e.kind.power) then
			e.awake = true
			local ok, err = pcall(e.kind.step, e, t)
			if not ok then
				warn("[WorldLife] " .. e.inst:GetFullName() .. " parou:", err)
				table.remove(entries, i)
				continue
			end
		elseif e.awake then
			e.awake = false
			if e.kind.sleep then
				pcall(e.kind.sleep, e)
			end
		end
		i += 1
	end
end

function WorldLife.Start()
	if started then
		return
	end
	started = true
	t0 = os.clock()
	for _, d in Workspace:GetDescendants() do
		consider(d)
	end
	Workspace.DescendantAdded:Connect(consider)
	RunService.Heartbeat:Connect(step)
end

return WorldLife
