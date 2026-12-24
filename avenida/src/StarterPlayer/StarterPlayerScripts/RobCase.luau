--[[
	RobCase: o vidro, as luzes e os raios das cenas das vitrines, na tela de cada um (as contas são do Shared/RobGlass; quem manda é o RobStage).
	Enquanto a cena roda, o vidro da loja que passa em volta do item some (é uma malha só para todas as vitrines, e tingia o ladrão de cinza) e a
	cena desenha a caixa dela: três lados fixos, o da frente (Act.Pane) que levanta, racha, estoura ou fica com o buraco do corte. No fim tudo volta.
	  Act.Lights = { { x, y, z, alcance, brilho, r, g, b, acende?, apaga?, pisca? } }: as luzes de cinema, no quadro do pedestal. acende e apaga = as
	  partes da cena ("Grab"; false = desde o começo, ou até o fim); pisca = quantas vezes por segundo (o alarme). Gráficos baixos: nenhuma.
	  • RobCase.Open(act, quadro, item, meio do item) -> Case
	  • RobCase.Draw(case, state, agora, parte, idade da cena, idade depois do segurar?, o que sobra até o fim, pen)      um quadro
	  • RobCase.Close(case)
]]

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local RobGlass = require(Shared.RobGlass)
local ShineRules = require(Shared.ShineRules)

local FX = require(script.Parent.FX)

local RobCase = {}

local PHASES = { Enter = 1, Work = 2, WorkB = 2, Pop = 2, Shock = 2, Last = 3, Grab = 4, Leave = 5 }

type Lamp = { light: PointLight, def: any, on: number }
export type Pen = { put: (kind: string, scale: number, at: CFrame) -> BasePart, bar: (kind: string, from: Vector3, to: Vector3, thick: number, color: { number }?) -> (), low: boolean, share: number }
export type Case = {
	act: any, frame: CFrame, veil: { BasePart }, sides: Model?, front: Model?, rim: Model?, holed: boolean, lift: number, glow: Color3, rainbow: boolean, lamps: { Lamp }, last: number,
}

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local CHIP, WHITE = rgb(RobGlass.Chip), Color3.new(1, 1, 1)

---------------------------------------------------------------------
-- O vidro da loja: some para quem vê a cena, e volta quando a última cena dali acaba
---------------------------------------------------------------------

local veiled: { [BasePart]: number } = {}

local function glassAround(inst: Instance, at: Vector3): { BasePart }
	local shop: Instance = inst
	while shop.Parent and shop.Parent.Parent and shop.Parent.Parent ~= workspace and shop.Parent ~= workspace do
		shop = shop.Parent
	end
	local out = {}
	local name = Config.RobberyFX.Scene.Glass
	for _, d in shop:GetDescendants() do
		if d:IsA("BasePart") and (string.sub(d.Name, 1, #name) == name or (d.Material == Enum.Material.Glass and string.sub(d.Name, 1, 6) ~= "Vidro_")) then
			local p = d.CFrame:PointToObjectSpace(at)
			if math.abs(p.X) <= d.Size.X / 2 and math.abs(p.Y) <= d.Size.Y / 2 and math.abs(p.Z) <= d.Size.Z / 2 then
				table.insert(out, d)
			end
		end
	end
	return out
end

---------------------------------------------------------------------
-- As folhas
---------------------------------------------------------------------

local LOOK: { [string]: any } = {
	Glass = { Color = RobGlass.Tint, Alpha = RobGlass.Clear, Thick = 0.05 },
	Shine = { Color = { 255, 255, 255 }, Alpha = 0.6, Thick = 0.07 },
	Edge = { Color = { 232, 248, 255 }, Alpha = 0.12, Thick = 0.09 },
}

-- as peças de uma folha (só os tipos pedidos) num Model com o pivô no meio dela
local function sheet(rows: { { any } }, kinds: { [string]: boolean }): Model
	local model = Instance.new("Model")
	for _, row in rows do
		if kinds[row[1]] then
			local look = LOOK[row[1]]
			local part = FX.Block(model, Vector3.new(row[4], row[5], look.Thick), look.Color)
			part.Name, part.Transparency, part.Material = "Rob" .. row[1], look.Alpha, Enum.Material.SmoothPlastic
			part.CFrame = CFrame.new(row[2], row[3], 0) * CFrame.Angles(0, 0, math.rad(row[6]))
		end
	end
	model.WorldPivot = CFrame.identity
	return model
end

local ALL = { Glass = true, Shine = true, Edge = true }
local INSIDE = { Glass = true, Shine = true }
local RIM = { Edge = true }

function RobCase.Open(act: any, frame: CFrame, inst: Instance, at: Vector3): Case
	local rarity = inst:GetAttribute("Rarity")
	local shine = ShineRules.Of(inst:GetAttribute("Shine"))
	local glow = if shine then Config.Loot.Shine[shine].Glow else Config.Loot.Glow[rarity] or { 255, 214, 120 }
	local case: Case = {
		act = act, frame = frame, veil = if act.Case or act.Pane then glassAround(inst, at) else {}, sides = nil, front = nil, rim = nil, holed = false, lift = -1,
		glow = rgb(glow):Lerp(Color3.new(1, 1, 0.92), 0.12), rainbow = shine == "ArcoIris", lamps = {}, last = 0,
	}
	for _, part in case.veil do
		veiled[part] = (veiled[part] or 0) + 1
	end
	if act.Case then
		local sides = Instance.new("Model")
		for _, side in RobGlass.Case(act) do
			local model = sheet(RobGlass.Sheet(side[2], side[3], nil, side[4]), ALL)
			model:PivotTo(frame * side[1])
			model.Parent = sides
		end
		sides.Name, sides.Parent = "RobCase", FX.Folder()
		case.sides = sides
	end
	if act.Pane then
		local rows = RobGlass.Sheet(act.Pane[4], act.Pane[5])
		local front, rim = sheet(rows, INSIDE), sheet(rows, RIM)
		front.Name, rim.Name = "RobPane", "RobRim"
		case.front, case.rim = front, rim
	end
	return case
end

function RobCase.Close(case: Case)
	for _, part in case.veil do
		local left = (veiled[part] or 1) - 1
		veiled[part] = if left > 0 then left else nil
		if left <= 0 then
			part.LocalTransparencyModifier = 0
		end
	end
	table.clear(case.veil)
	for _, name in { "sides", "front", "rim" } do
		local model = (case :: any)[name] :: Model?
		if model then
			model:Destroy();
			(case :: any)[name] = nil
		end
	end
	for _, lamp in case.lamps do
		(lamp.light.Parent :: Instance):Destroy()
	end
	table.clear(case.lamps)
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

local function drawPane(case: Case, state: any, broken: boolean)
	local act, front, rim = case.act, case.front, case.rim
	local p = act.Pane
	if broken and front and not case.holed then
		front:Destroy()
		case.front, case.holed, case.lift = nil, true, -1
		if not act.Break then -- a rodela do corte saiu: a mesma folha, com o buraco
			local cut = act.Cut
			local model = sheet(RobGlass.Sheet(p[4], p[5], { cut[1] - p[1], cut[2] - p[2] - p[5] / 2, cut[4] }), INSIDE)
			model.Name = "RobPane"
			case.front = model
		end
		front = case.front
	end
	if math.abs(state.Pane - case.lift) > 0.001 then
		case.lift = state.Pane
		local at = case.frame * CFrame.new(p[1], p[2] + p[5] / 2 + p[6] * state.Pane, p[3])
		for _, model in { front :: any, rim :: any } do
			model:PivotTo(at)
			model.Parent = FX.Folder()
		end
	end
end

local function drawLamps(case: Case, phase: string, clock: number, left: number)
	local step = math.clamp((clock - case.last) / 0.18, 0, 1)
	for i, def in case.act.Lights or {} do
		local lamp = case.lamps[i]
		if not lamp then
			local spot = FX.Block(FX.Folder(), Vector3.one * 0.2, { 255, 255, 255 })
			spot.Name, spot.Transparency = "RobLamp", 1
			spot.CFrame = case.frame * CFrame.new(def[1], def[2], def[3])
			local light = Instance.new("PointLight")
			light.Range, light.Brightness, light.Shadows, light.Color = def[4], 0, false, Color3.fromRGB(def[6], def[7], def[8])
			light.Parent = spot
			lamp = { light = light, def = def, on = 0 }
			case.lamps[i] = lamp
		end
		local order = PHASES[phase]
		local lit = order >= PHASES[def[9] or "Enter"] and order < (if def[10] then PHASES[def[10]] else 9) and left > 0.18
		if def[12] then -- (o clarão do choque: só nessa parte)
			lit = phase == def[9]
		end
		lamp.on += math.clamp((if lit then 1 else 0) - lamp.on, -step, step)
		local pulse = if def[11] then 0.25 + 0.75 * math.max(0, math.sin(clock * 2 * math.pi * def[11])) else 1
		lamp.light.Brightness = def[5] * lamp.on * pulse
	end
end

-- now = o relógio da cena (o das batidas); clock = segundos desde que o corpo entrou; left = quanto falta para acabar
function RobCase.Draw(case: Case, state: any, beats: { any }, now: number, phase: string, clock: number, left: number, pen: Pen)
	local act, frame = case.act, case.frame
	for _, part in case.veil do
		part.LocalTransparencyModifier = 1
	end
	local burst: any = nil
	for i, b in beats do
		if b.kind == "Burst" then
			burst = burst or b
		end
		local age = now - b.t
		if (b.kind == "Hit" or b.kind == "Burst") and b.at and age >= 0 and age < RobGlass.StarTime and (act.Break or act.Cut) then
			local at = frame * CFrame.new(b.at[1], b.at[2], b.at[3])
			for _, ray in RobGlass.Star(i * 20, age, b.power) do
				local part = pen.put("Star", 1, at * ray[1])
				part.Size = ray[2]
				part.Color = if b.kind == "Hit" then Color3.fromRGB(255, 244, 196) else Color3.fromRGB(224, 248, 255)
			end
		end
	end
	local broken = burst ~= nil and now >= burst.t and (act.Break ~= nil or act.Cut ~= nil)
	if act.Pane then
		drawPane(case, state, broken)
	end
	if act.Break then
		if broken then
			local eye, solid = workspace.CurrentCamera.CFrame.Position, RobGlass.Solid(now - burst.t)
			for _, line in RobGlass.Cracks(act, state.Web, now - burst.t) do -- a beirada que ainda não soltou continua trincada
				pen.bar("Crack", frame * line[1], frame * line[2], line[3])
			end
			for _, shard in RobGlass.Shards(act, now - burst.t, pen.share, left) do
				local at = frame * shard[1]
				local part = pen.put("Shard", 1, at)
				if part.Size ~= shard[2] then
					part.Size = shard[2]
				end
				-- o caco que passa rente à câmera fica transparente: de perto ele taparia tudo
				local alpha = 1 - (0.3 + 0.55 * shard[3]) * shard[4] * solid * math.clamp(((at.Position - eye).Magnitude - 0.6) / 1.2, 0, 1)
				if math.abs(part.Transparency - alpha) > 0.06 then
					part.Transparency = alpha
					part.Color = CHIP:Lerp(WHITE, shard[3])
				end
			end
			if not pen.low then
				for _, glint in RobGlass.Glints(act, now - burst.t, pen.share) do -- uma cruz de luz virada para a câmera
					local at = frame * glint[1]
					local cross = CFrame.lookAt(at, eye) * CFrame.Angles(0, 0, glint[3])
					for i = 0, 1 do
						pen.put("Glint", 1, cross * CFrame.Angles(0, 0, i * math.pi / 2)).Size = Vector3.new(glint[2] * (1.3 - 0.4 * i), 0.07 * glint[2] + 0.015, 0.03)
					end
				end
			end
		else
			for _, line in RobGlass.Cracks(act, state.Web) do
				pen.bar("Crack", frame * line[1], frame * line[2], line[3])
				if not pen.low then
					local at, size = RobGlass.Plate(line[1], line[2], line[3])
					pen.put("Seam", 1, frame * at).Size = size
				end
			end
		end
	end
	if state.Glory > 0.02 and state.Item then
		local camera = workspace.CurrentCamera
		local tall = act.Carry or 2.6
		local middle = (frame * state.Item * CFrame.new(0, tall * 0.42, 0)).Position
		local back = CFrame.lookAt(middle, camera.CFrame.Position) * CFrame.new(0, 0, 1.1)
		for i, ray in RobGlass.Rays(clock, 3.4 * state.Glory) do
			local part = pen.put("Ray", 1, back * ray[1])
			part.Size, part.Color = ray[2], if case.rainbow then Color3.fromHSV(i / 12, 0.7, 1) else case.glow
		end
	end
	if act.Lights and not pen.low then
		drawLamps(case, phase, clock, left)
	end
	case.last = clock
end

return RobCase
