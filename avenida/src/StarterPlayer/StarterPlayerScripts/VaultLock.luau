--[[
	VaultLock (ModuleScript em StarterPlayer > StarterPlayerScripts): a tranca de gambiarra da vitrine do Lendário na tela: o Model VaultLock de cada
	loja grande (o TravaLendario do Blender), com um pregador e uma lâmpada de Natal por trava, nos cantos do pedestal, e a tomada com a luzinha, onde
	o aparelho pluga. Quem manda é o servidor (Loot e Game/Hacker), pelos atributos do LootItem do Lendário. Aqui:
	  • com o item lá, as lâmpadas ficam vermelhas; sem ele (Absent ou Taken), apagadas; com a vitrine aberta, verdes até a rodada seguinte;
	  • cada trava que estoura (Popped): o pregador voa com faísca e a lâmpada dela fica verde;
	  • o choque (Shock): as lâmpadas piscam por Config.Hacker.Look.Blink segundos.
	"Menos movimento": sem voar e sem piscar. Gráficos leves: sem voar e menos faísca (FX.Puff).
	  VaultLock.Start()
	  VaultLock.Face(item, frame)   vira a tomada para o -Z do quadro da cena (RobberyFX): é desse lado que o ladrão pluga o fio
	  VaultLock.Views()             loja -> o que está na tela (para as conferências)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local VaultLock = {}

local LOOK = Config.Hacker.Look
local FLOOR = 4.4 -- do tampo do pedestal até o chão
local player = Players.LocalPlayer

type View = {
	item: Instance, base: CFrame, turn: CFrame, -- o lugar da tranca no mapa e o giro que ela tem agora
	parts: { [BasePart]: CFrame }, -- cada peça e o lugar dela sem o giro
	popped: number, shocks: number, dark: boolean,
}

local views: { [string]: View } = {}

-- "Pin2_ECB268_Wood" -> "Pin", 2 (na versão em peças, sem o modelo, é só "Pin2")
local function label(part: BasePart): (string, number)
	local kind, n = string.match(part.Name, "^(%a+)(%d*)")
	return kind or "", tonumber(n) or 0
end

local function count(view: View, name: string): number
	return tonumber(view.item:GetAttribute(name)) or 0
end

local function paint(view: View)
	local item, popped = view.item, count(view, "Popped")
	local open = popped > 0 and popped >= count(view, "Locks")
	local live = open or (item:GetAttribute("Absent") ~= true and item:GetAttribute("Taken") ~= true)
	for part in view.parts do
		local kind, n = label(part)
		if kind == "Luz" or kind == "Painel" then
			local on = live and not view.dark
			local tone = if not on then LOOK.Off elseif open or (n > 0 and n <= popped) then LOOK.Open else LOOK.Locked
			part.Color = Color3.fromRGB(tone[1], tone[2], tone[3])
			part.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
		elseif kind == "Pin" then
			part.LocalTransparencyModifier = if n <= popped then 1 else 0
		end
	end
end

local function near(view: View): boolean
	local camera = Workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - view.base.Position).Magnitude <= Config.Sounds.MaxDistance
end

-- a trava n estourou: a pancadinha, a faísca e o pregador voando para fora
local function burst(view: View, n: number)
	local pin = Instance.new("Model")
	local at: CFrame? = nil
	for part in view.parts do
		local kind, k = label(part)
		if kind == "Pin" and k == n then
			local piece = part:Clone()
			piece.LocalTransparencyModifier = 0
			piece.Parent = pin
			at = at or part.CFrame
		end
	end
	if not at then
		return
	end
	local out = ((at.Position - view.base.Position) * Vector3.new(1, 0, 1)).Unit
	local way = CFrame.lookAt(at.Position, at.Position + out + Vector3.yAxis * 0.6)
	FX.Sound("Hit_Chinelo", at.Position, 0.45, 1.6)
	FX.Sound("Tracer", at.Position, 0.35, 1.5)
	if not FX.Template("Hack_Trava", way) then
		FX.Puff(way, Config.RobberyFX.Scene.Shine)
	end
	if not UI.lessMotion() and player:GetAttribute("LowGfx") ~= true then
		pin.WorldPivot = at
		FX.Toss(pin, at, out * 13 + Vector3.new(0, 24, 0), Vector3.new(13, 5, 9), 1.4, view.base.Position.Y - FLOOR + 0.2)
	end
end

local function onPopped(view: View)
	local from, to = view.popped, count(view, "Popped")
	view.popped = to
	if near(view) then
		for n = from + 1, to do
			burst(view, n)
		end
	end
	paint(view)
end

local function onShock(view: View)
	view.shocks += 1
	if UI.lessMotion() then
		return
	end
	local mine, stop = view.shocks, os.clock() + LOOK.Blink
	task.spawn(function()
		while view.shocks == mine and os.clock() < stop do
			view.dark = not view.dark
			paint(view)
			task.wait(0.2)
		end
		if view.shocks == mine then
			view.dark = false
			paint(view)
		end
	end)
end

function VaultLock.Face(item: Instance, frame: CFrame)
	for _, view in views do
		if view.item == item then
			view.turn = CFrame.new(view.base.Position) * frame.Rotation * view.base:Inverse()
			for part, rest in view.parts do
				part.CFrame = view.turn * rest
			end
		end
	end
end

local function add(shop: Instance, item: Instance, look: Instance)
	local anchor = look:FindFirstChild("Anchor")
	if not (anchor and anchor:IsA("BasePart")) then
		return
	end
	local view: View = { item = item, base = anchor.CFrame, turn = CFrame.identity, parts = {}, popped = 0, shocks = 0, dark = false }
	local function adopt(d: Instance)
		if d:IsA("BasePart") and d ~= anchor and not view.parts[d] then
			view.parts[d] = d.CFrame
			d.CFrame = view.turn * d.CFrame
		end
	end
	for _, d in look:GetDescendants() do
		adopt(d)
	end
	-- o modelo 3D pode chegar depois e tomar o lugar das peças
	look.DescendantAdded:Connect(function(d)
		adopt(d)
		paint(view)
	end)
	look.DescendantRemoving:Connect(function(d)
		view.parts[d :: any] = nil
	end)
	for _, name in { "Absent", "Taken", "Locks" } do
		item:GetAttributeChangedSignal(name):Connect(function()
			paint(view)
		end)
	end
	item:GetAttributeChangedSignal("Popped"):Connect(function()
		onPopped(view)
	end)
	item:GetAttributeChangedSignal("Shock"):Connect(function()
		onShock(view)
	end)
	view.popped = count(view, "Popped")
	views[shop.Name] = view
	paint(view)
end

function VaultLock.Views(): { [string]: View }
	return views
end

function VaultLock.Start()
	local shops = Workspace:WaitForChild("Shops", 30)
	for _, shop in if shops then shops:GetChildren() else {} do
		local look, items = shop:FindFirstChild("VaultLock"), shop:FindFirstChild("LootItems")
		for _, item in if look and items then items:GetChildren() else {} do
			if item:GetAttribute("Rarity") == "Lendario" then
				add(shop, item, look :: Instance)
			end
		end
	end
end

return VaultLock
