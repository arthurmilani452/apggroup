--[[
	FloorPile (ModuleScript em StarterPlayer > StarterPlayerScripts): o MONTE de um andar de cima (Shared/FloorBook), no pedestal do meio da sala: barras, pedras ou gemas do
	minério, em cinco tamanhos, que crescem conforme enche; e a plaquinha com o nome, quanto está cheio e quanto isso vale para quem está olhando (o dono, o que ele recolhe;
	o ladrão, o que ele leva, na escala dele). Quanto está cheio sai do atributo Floors do terreno: a tela conta sozinha entre um aviso e outro.
	  FloorPile.Mount(base, andar, terreno, pai) -> pile     pile.Update(state?) (state = o State.Floors da pessoa: { Worth, Zone }) / pile.Drop()
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local FloorLayout = require(Shared:WaitForChild("FloorLayout"))
local FloorRooms = require(Shared:WaitForChild("FloorRooms"))
local LevelBook = require(Shared:WaitForChild("LevelBook"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("FloorRules"))
local FloorLift = require(script.Parent:WaitForChild("FloorLift"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local FloorPile = {}

local HOP = 0.4 -- cresceu ou esvaziou: o monte pula por tanto (s)
local STONE = { "PedraClara", "PedraEscura", "Pedra" } -- as peças das pedras do jogo, e o tom do minério de cada uma
local TONE = { 2, 3, 1 }
local player = Players.LocalPlayer

export type Pile = { Update: (any) -> (), Drop: () -> () }

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

-- a pedra do jogo, na cor do minério; nil = o modelo ainda não chegou
local function stone(def: any, tone: { { number } }, frame: CFrame, parent: Instance): Model?
	local model = if def.Model then FX.Made(def.Model) else nil
	if not model then
		return nil
	end
	model:ScaleTo(def.Scale)
	model:PivotTo(frame * CFrame.new(def.At[1], def.At[2] - def.Size[2] * 0.42, def.At[3]) * CFrame.Angles(0, math.rad(def.Turn[2]), 0))
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			for i, name in STONE do
				if string.sub(part.Name, 1, #name) == name then
					part.Color = rgb(tone[TONE[i]])
					break
				end
			end
		end
	end
	model.Parent = parent
	return model
end

-- quanto o que está no monte vale para quem olha
local function worth(plot: Instance, floor: number, fill: number, state: any): number?
	if type(state) ~= "table" then
		return nil
	elseif plot:GetAttribute("Owner") == player.UserId then
		local full = type(state.Worth) == "table" and state.Worth[floor - 1]
		return if type(full) == "number" then full * fill else nil
	end
	local bag = Rules.Bag(floor, tonumber(state.Zone) or 1, fill)
	return LevelRules.Bag({ Kind = "invasion", Floor = floor, Amount = bag.Amount, Rate = bag.Rate }, tonumber(player:GetAttribute("BaseLevel")) or 1)
end

function FloorPile.Mount(index: number, floor: number, plot: Instance, parent: Instance): Pile?
	local room = HomeInside.FloorFrame(index, floor)
	if not room then
		return nil
	end
	local P, tone = FloorLayout.Pedestal, LevelBook.Ores[floor].Tone
	local frame = room * CFrame.new(P.X, P.Top, P.Z)
	local host = Instance.new("Folder")
	host.Name = "Monte"
	-- a plaquinha: um atril baixo na frente do pedestal, meio deitado para quem chega
	local at = room * CFrame.new(P.X, 1.06, P.Z + P.R + 0.42) * CFrame.Angles(math.rad(-32), 0, 0)
	FloorLift.Piece({ Name = "Placa", Kind = "Block", At = { 0, 0, -0.1 }, Size = { 3.7, 1.34, 0.2 }, Color = 0xBE984E, Material = "Metal", Alpha = 0 }, at, host)
	local plate = FloorLift.Piece({ Name = "PlacaTexto", Kind = "Block", At = { 0, 0, 0.02 }, Size = { 3.46, 1.12, 0.1 }, Color = 0x1E202E, Material = "SmoothPlastic", Alpha = 0 }, at, host)
	local gui = UI.create("SurfaceGui", {
		Name = "FloorPlate", Adornee = plate, Face = Enum.NormalId.Back, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 80, LightInfluence = 0.2, MaxDistance = 40, ResetOnSpawn = false, Parent = plate,
	})
	local function line(name: string, y: number, tall: number, color: Color3): TextLabel
		return UI.create("TextLabel", {
			Name = name, Position = UDim2.fromScale(0.04, y), Size = UDim2.fromScale(0.92, tall), BackgroundTransparency = 1, Font = UI.TitleFont, TextScaled = true, Text = "", TextColor3 = color, Parent = gui,
		})
	end
	local title = line("Title", 0.05, 0.42, rgb(tone[2]):Lerp(Color3.new(1, 1, 1), 0.2))
	local text = line("Full", 0.5, 0.44, Color3.fromRGB(255, 246, 220))
	title.Text = Locale.T("ORE_" .. LevelBook.Ores[floor].Id)
	host.Parent = parent

	local shown, size = nil :: Folder?, -1
	local rel: { { part: BasePart, at: CFrame } } = {}
	local link: RBXScriptConnection? = nil
	local function build(new: number)
		if shown then
			shown:Destroy()
		end
		table.clear(rel)
		local folder = Instance.new("Folder")
		folder.Name = "Tamanho" .. new
		for _, def in FloorRooms.Pile(floor, new) do
			if not stone(def, tone, frame, folder) then
				FloorLift.Piece(def, frame, folder)
			end
		end
		for _, part in folder:GetDescendants() do
			if part:IsA("BasePart") then
				table.insert(rel, { part = part, at = frame:ToObjectSpace(part.CFrame) })
			end
		end
		folder.Parent = host
		shown = folder
	end
	-- o pulinho: o monte sobe um pouco e assenta
	local function hop()
		if link then
			link:Disconnect()
			link = nil
		end
		if UI.lessMotion() or player:GetAttribute("LowGfx") == true or #rel == 0 then
			return
		end
		local t0 = os.clock()
		link = RunService.PreRender:Connect(function()
			local u = math.min((os.clock() - t0) / HOP, 1)
			local up = math.sin(u * math.pi) * 0.5 * (1 - u * 0.4)
			local parts, frames = {}, {}
			for i, one in rel do
				parts[i], frames[i] = one.part, frame * CFrame.new(0, up * (0.4 + one.at.Y * 0.35), 0) * one.at
			end
			Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
			if u >= 1 and link then
				link:Disconnect()
				link = nil
			end
		end)
	end
	local pile = {}
	function pile.Update(state: any)
		local fill = Rules.Fill(Rules.Decode(plot:GetAttribute("Floors")), floor, Workspace:GetServerTimeNow())
		local new = Rules.Size(fill)
		if new ~= size then
			local before = size
			size = new
			build(new)
			if before >= 0 then
				hop()
				if new < before then -- alguém levou: o tilintar baixo, no lugar dele
					FX.Sound("Notas", frame.Position, 0.5)
				end
			end
		end
		local money = if new > 0 then worth(plot, floor, fill, state) else nil
		local part = if new == 0 then Locale.T("FLOOR_EMPTY_TAG") elseif new == 5 then Locale.T("FLOOR_FULL_TAG") else math.floor(fill * 100) .. "%"
		text.Text = if money and money >= 1 then part .. "  " .. PanelKit.Money(math.floor(money)) else part
	end
	function pile.Drop()
		if link then
			link:Disconnect()
			link = nil
		end
		host:Destroy()
	end
	return pile
end

return FloorPile
