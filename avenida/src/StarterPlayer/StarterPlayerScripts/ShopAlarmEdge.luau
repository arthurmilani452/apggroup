--[[
	ShopAlarmEdge (ModuleScript em StarterPlayer > StarterPlayerScripts): a borda vermelha da tela de quem está dentro de uma
	loja com o alarme tocando (parte D, Task 9: o alarme com cara de filme). Só na tela de cada jogador; nunca pega clique nem
	toque (os quadros não são Active nem Modal) e fica abaixo do HUD (Config.FX.ScreenEdge.DisplayOrder).
	  • ShopAlarmEdge.Start() - cria a ScreenGui e, a cada Config.FX.ScreenEdge.Check s, confere o personagem
	  • ShopAlarmEdge.Hold(ligada) - estão roubando a casa da pessoa (o Alarm chama): a mesma borda, em qualquer lugar da avenida
	Quais lojas: só as com alarme agora (FX.AlarmedShops(), do Siren do FX); sem nenhuma, nada é conferido. Dentro =
	RobberyRules.Inside(a caixa da loja, a raiz do personagem). A caixa da loja é a união das peças fantasmas da pasta Rooms (o
	salão, as vitrines e a sala dos fundos: de parede a parede e do piso ao teto; o telhado, a calçada e a porta dos fundos
	ficam fora); sem a pasta, a caixa do Model inteiro. Medida uma vez por loja.
	A borda: quatro faixas vermelhas (uma por lado, em degradê da beira para o meio) que pulsam em Period s enquanto o jogador
	está dentro; com "gráficos baixos" (atributo LowGfx), um pulso calmo (LowPeriod) e mais fraco (LowBright); com "menos movimento",
	acesa e parada (LowBright). Some em Fade s ao sair da loja ou quando o alarme acaba.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local FX = require(script.Parent:WaitForChild("FX"))

local ShopAlarmEdge = {}

local E = Config.FX.ScreenEdge
local player = Players.LocalPlayer

type Box = { CFrame: CFrame, Size: Vector3 }

local boxes: { [Model]: Box } = setmetatable({}, { __mode = "k" }) :: any
local gui: ScreenGui? = nil
local edges: { Frame } = {}
local tweens: { Tween } = {}
local showing = false
local showingLow = false
local held = false -- a casa da pessoa está sendo roubada
local token = 0 -- cada mudança troca o número: o sumiço antigo não desliga a borda que voltou
local started = false

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

-- a caixa da loja: a união das peças da pasta Rooms (cada uma girada como estiver); sem elas, a caixa do Model
local function boxOf(shop: Model): Box
	local cached = boxes[shop]
	if cached then
		return cached
	end
	local lo: Vector3?, hi: Vector3? = nil, nil
	local rooms = shop:FindFirstChild("Rooms")
	for _, p in (if rooms then rooms:GetChildren() else {}) do
		if p:IsA("BasePart") then
			local h = p.Size / 2
			for _, sx in { -1, 1 } do
				for _, sy in { -1, 1 } do
					for _, sz in { -1, 1 } do
						local c = p.CFrame:PointToWorldSpace(Vector3.new(sx * h.X, sy * h.Y, sz * h.Z))
						lo = if lo then lo:Min(c) else c
						hi = if hi then hi:Max(c) else c
					end
				end
			end
		end
	end
	local box: Box
	if lo and hi then
		box = { CFrame = CFrame.new((lo + hi) / 2), Size = hi - lo }
	else
		local cf, size = shop:GetBoundingBox()
		box = { CFrame = cf, Size = size }
	end
	boxes[shop] = box
	return box
end

-- a caixa de uma loja, para quem mais precisar saber se alguém está dentro (LiveBody)
ShopAlarmEdge.Box = boxOf

-- a grossura das faixas em pixels: Width do lado menor da tela
local function layout()
	local g = gui
	if not g then
		return
	end
	local size = g.AbsoluteSize
	local px = math.floor(math.min(size.X, size.Y) * E.Width + 0.5)
	local top, bottom, left, right = edges[1], edges[2], edges[3], edges[4]
	top.Size = UDim2.new(1, 0, 0, px)
	bottom.Size = UDim2.new(1, 0, 0, px)
	left.Size = UDim2.new(0, px, 1, 0)
	right.Size = UDim2.new(0, px, 1, 0)
end

local function build()
	local g = UI.create("ScreenGui", {
		Name = "AvenidaAlarmEdge",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = E.DisplayOrder,
		Enabled = false,
		Parent = player:WaitForChild("PlayerGui"),
	})
	gui = g
	local color = Color3.fromRGB(E.Color[1], E.Color[2], E.Color[3])
	-- cada faixa: anchor no lado dela e o degradê da beira (opaca) para o meio (transparente); Rotation do UIGradient: 0 =
	-- da esquerda para a direita, 90 = de cima para baixo
	for _, spec in
		{
			{ "Top", Vector2.new(0, 0), UDim2.fromScale(0, 0), 90 },
			{ "Bottom", Vector2.new(0, 1), UDim2.fromScale(0, 1), -90 },
			{ "Left", Vector2.new(0, 0), UDim2.fromScale(0, 0), 0 },
			{ "Right", Vector2.new(1, 0), UDim2.fromScale(1, 0), 180 },
		}
	do
		local frame = UI.create("Frame", {
			Name = spec[1],
			AnchorPoint = spec[2],
			Position = spec[3],
			BackgroundColor3 = color,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			Active = false,
			Parent = g,
		}, {
			UI.create("UIGradient", {
				Rotation = spec[4],
				Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0),
					NumberSequenceKeypoint.new(0.4, 0.55),
					NumberSequenceKeypoint.new(1, 1),
				}),
			}),
		})
		table.insert(edges, frame)
	end
	layout()
	g:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
end

local function stopTweens()
	for _, tw in tweens do
		tw:Cancel()
	end
	table.clear(tweens)
end

local function tweenAll(info: TweenInfo, alpha: number)
	for _, frame in edges do
		local tw = TweenService:Create(frame, info, { BackgroundTransparency = alpha })
		table.insert(tweens, tw)
		tw:Play()
	end
end

-- liga (aparece e pulsa) ou desliga (some) a borda
local function setInside(inside: boolean)
	local g = gui
	if not g then
		return
	end
	local low = lowGfx()
	if inside == showing and (not inside or low == showingLow) then
		return
	end
	showing, showingLow = inside, low
	token += 1
	local mine = token
	stopTweens()
	if inside then
		layout()
		g.Enabled = true
		local calm = UI.lessMotion()
		local bright = if low or calm then E.LowBright else E.Bright
		local period = if low then E.LowPeriod else E.Period
		tweenAll(TweenInfo.new(E.Fade, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), bright)
		task.delay(E.Fade, function()
			if token == mine and not calm then
				-- o pulso: do pico ao vale e de volta, sem fim (meio pulso para cada lado)
				tweenAll(TweenInfo.new(period / 2, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), E.Dim)
			end
		end)
	else
		tweenAll(TweenInfo.new(E.Fade, Enum.EasingStyle.Quad, Enum.EasingDirection.In), 1)
		task.delay(E.Fade, function()
			if token == mine then
				g.Enabled = false
			end
		end)
	end
end

local function check()
	if held then
		setInside(true)
		return
	end
	local shops = FX.AlarmedShops()
	if #shops == 0 then
		setInside(false)
		return
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local inside = false
	if root and root:IsA("BasePart") then
		for _, shop in shops do
			if RobberyRules.Inside(boxOf(shop), root.Position) then
				inside = true
				break
			end
		end
	end
	setInside(inside)
end

function ShopAlarmEdge.Hold(on: boolean)
	held = on
	if on then
		setInside(true) -- na hora; quem apaga é a conferência (a pessoa pode estar numa loja com alarme)
	end
end

function ShopAlarmEdge.Start()
	if started then
		return
	end
	started = true
	build()
	task.spawn(function()
		while true do
			local ok, err = pcall(check)
			if not ok then
				warn("[ShopAlarmEdge]", err)
				pcall(setInside, false)
				return -- um erro desliga a borda de vez (avisa uma vez, nada fica vermelho para sempre)
			end
			task.wait(E.Check)
		end
	end)
end

return ShopAlarmEdge
