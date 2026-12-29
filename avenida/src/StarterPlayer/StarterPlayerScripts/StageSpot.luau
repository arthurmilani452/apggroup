--[[
	StageSpot (ModuleScript em StarterPlayer > StarterPlayerScripts): o que dividem as cenas que acontecem no chão, na frente da pessoa: a entrega do presente (GiftScene)
	e a arma rara aparecendo (RareScene). Só desta tela, e nada aqui fala com o servidor.
	  StageSpot.Free() -> (boneco, raiz, humanoide)           ela está livre, de pé e no chão; senão, nada
	  StageSpot.Cast(params, de, caminho, largo?) -> batida?  um raio (ou uma bola deste raio) que atravessa o que nem se vê nem segura
	  StageSpot.Find(raiz, longe, chão, lados, cabe) -> (quadro, lado, inteiro)   um pedaço de chão livre a `longe` studs dela, sem nada em cima, começando por onde ela olha.
	                                                          O quadro: a origem no chão da cena e a pessoa em (0, 0, -longe), olhando para +Z. chão = { Wide, Flat, Step, Open };
	                                                          cabe(params, quadro, lado) -> (dá, inteiro?): o primeiro inteiro ganha; sem nenhum, o primeiro que dá
	  StageSpot.Sees(params, quadro, câmera, tempos, folga) -> boolean   nada tapa a câmera em nenhum destes segundos; câmera(t) -> (olho, alvo) no quadro
	  StageSpot.Controls(livres)                              os botões do celular, os de segurar e o andar
	  StageSpot.Skin(boneco) -> lista                         as peças dela, para ela aparecer mesmo em primeira pessoa
	  StageSpot.Crowd(sumidos, pele, olho, meio, perto)       outra pessoa perto da câmera (perto.Lens) ou da cena (perto.Pack) some, só nesta tela; Show(sumidos) devolve
	  StageSpot.Broken(boneco, raiz, onde, longe) -> boolean  a cena não segue: ela caiu, morreu, trocou de boneco, foi perseguida, tocou o alarme, ou a tiraram do lugar
	  StageSpot.Halo(peça, cor, quantos) -> (brilho, ponto)   a luz fofa atrás do prêmio: brilhos parados, um por cima do outro, apagada até quem usa ligar
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local Workspace = game:GetService("Workspace")

local Alarm = require(script.Parent:WaitForChild("Alarm"))
local FX = require(script.Parent:WaitForChild("FX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local StageSpot = {}

local TURNS = { 0, 30, -30, 60, -60, 95, -95, 135, -135, 180 } -- para que lado procura chão livre, a partir de onde ela olha (graus)
local TIED = { "Knocked", "Hidden", "Skate", "Zipline", "Wheel", "Parasol" } -- com um destes no boneco, o corpo já está ocupado

export type Floor = { Wide: number, Flat: number, Step: number, Open: number }

local player = Players.LocalPlayer

function StageSpot.Free(): (Model?, BasePart?, Humanoid?)
	local character, root, humanoid = SceneKit.Body()
	if not (character and root and humanoid) or player:GetAttribute("HandsBusy") == true or player:GetAttribute("Treading") == true then
		return nil, nil, nil
	end
	for _, key in TIED do
		local value = character:GetAttribute(key)
		if value and value ~= 0 then
			return nil, nil, nil
		end
	end
	if humanoid.SeatPart or root.Anchored or humanoid.FloorMaterial == Enum.Material.Air or humanoid.FloorMaterial == Enum.Material.Water then
		return nil, nil, nil
	end
	return character, root, humanoid
end

---------------------------------------------------------------------
-- O lugar
---------------------------------------------------------------------

-- atravessa as zonas; a caixa invisível de um modelo tem colisão e conta
function StageSpot.Cast(params: RaycastParams, from: Vector3, way: Vector3, wide: number?): RaycastResult?
	for _ = 1, 12 do
		local hit = if wide then Workspace:Spherecast(from, wide, way, params) else Workspace:Raycast(from, way, params)
		if not hit or hit.Instance.CanCollide or hit.Instance.Transparency < 0.95 then
			return hit
		end
		params:AddToFilter(hit.Instance)
	end
	return nil
end
local cast = StageSpot.Cast

-- a altura do chão neste ponto (at.Y = a altura da pessoa), se ele está limpo em volta e sem nada por cima
local function floorAt(params: RaycastParams, at: Vector3, spot: Floor): number?
	local top, down = at + Vector3.yAxis * spot.Open, Vector3.yAxis * -(spot.Open + 3)
	local middle = cast(params, top, down)
	if not middle or middle.Material == Enum.Material.Water or not middle.Instance.CanCollide or math.abs(middle.Position.Y - at.Y) > spot.Step then
		return nil
	end
	local floor = middle.Position.Y
	local around = cast(params, top, down, spot.Wide) -- uma bola larga descendo: bate no toldo, no galho, no banco, no poste e no muro
	if not around or math.abs(around.Position.Y - floor) > spot.Flat then
		return nil
	end
	for i = 1, 4 do -- nenhuma beirada no vazio
		local edge = cast(params, top + CFrame.Angles(0, math.rad(90 * i), 0) * Vector3.new(spot.Wide * 0.8, 0, 0), down)
		if not edge or math.abs(edge.Position.Y - floor) > spot.Flat then
			return nil
		end
	end
	return floor
end

function StageSpot.Find(root: BasePart, far: number, spot: Floor, sides: { any }, fits: (RaycastParams, CFrame, any) -> (boolean, boolean?)): (CFrame?, any, boolean)
	local skip: { Instance } = { FX.Folder() }
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(skip, p.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = skip
	local under = cast(params, root.Position, Vector3.yAxis * -8)
	if not under then
		return nil, nil, false
	end
	local home = Vector3.new(root.Position.X, under.Position.Y, root.Position.Z)
	local ahead = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	ahead = if ahead.Magnitude > 0.05 then ahead.Unit else Vector3.zAxis
	for _, turn in TURNS do
		local way = CFrame.Angles(0, math.rad(turn), 0) * ahead
		local at = home + way * far
		-- na altura do peito, nada entre ela e a cena
		local floor = if cast(params, home + Vector3.yAxis * 2, way * far, 0.9) then nil else floorAt(params, at, spot)
		if floor then
			at = Vector3.new(at.X, floor, at.Z)
			local frame, plain = CFrame.lookAt(at, at - way), nil
			for _, side in sides do
				local ok, whole = fits(params, frame, side)
				if ok and whole ~= false then
					return frame, side, true
				end
				plain = plain or (if ok then side else nil)
			end
			if plain then
				return frame, plain, false
			end
		end
	end
	return nil, nil, false
end

function StageSpot.Sees(params: RaycastParams, frame: CFrame, camera: (number) -> (Vector3, Vector3), times: { number }, lens: number): boolean
	for _, t in times do
		local eye, aim = camera(t)
		local look = frame * aim
		local way = frame * eye - look
		-- a bola não enxerga a parede em que já nasce encostada: o raio fino, pelo mesmo caminho, enxerga
		if cast(params, look, way, lens) or cast(params, look, way) then
			return false
		end
	end
	return true
end

---------------------------------------------------------------------
-- As pessoas e os controles
---------------------------------------------------------------------

function StageSpot.Controls(free: boolean)
	pcall(function()
		GuiService.TouchControlsEnabled = free
	end)
	pcall(function()
		ProximityPromptService.Enabled = free
	end)
	pcall(function()
		local scripts = player:FindFirstChild("PlayerScripts")
		local module = scripts and scripts:FindFirstChild("PlayerModule")
		local keys = module and (require(module) :: any):GetControls()
		if keys then
			(if free then keys.Enable else keys.Disable)(keys)
		end
	end)
end

function StageSpot.Skin(character: Model): { any }
	local skin = {}
	for _, d in character:GetDescendants() do
		if d:IsA("BasePart") or d:IsA("Decal") then
			table.insert(skin, d)
		end
	end
	return skin
end

function StageSpot.Crowd(hidden: { [BasePart]: number }, skin: { any }, eye: Vector3, middle: Vector3, near: { Lens: number, Pack: number })
	for _, d in skin do
		d.LocalTransparencyModifier = 0
	end
	for _, p in Players:GetPlayers() do
		local character, root = SceneKit.Body(p)
		if p ~= player and character and root then
			local close = (root.Position - eye).Magnitude < near.Lens or (root.Position - middle).Magnitude < near.Pack
			for _, part in if close then character:GetDescendants() else {} do
				if part:IsA("BasePart") then
					if hidden[part] == nil then
						hidden[part] = part.LocalTransparencyModifier
					end
					part.LocalTransparencyModifier = 1
				end
			end
		end
	end
end

function StageSpot.Show(hidden: { [BasePart]: number })
	for part, was in hidden do
		part.LocalTransparencyModifier = was
	end
end

function StageSpot.Broken(character: Model, root: BasePart, home: Vector3, stray: number): boolean
	if SceneKit.Body() ~= character or Alarm.IsActive() or player:GetAttribute("Chased") == true or player:GetAttribute("Racing") == true or player:GetAttribute("HomeIn") ~= nil then
		return true
	end
	return character:GetAttribute("Knocked") == true or (tonumber(character:GetAttribute("Carrying")) or 0) > 0 or (root.Position - home).Magnitude > stray
end

function StageSpot.Halo(host: BasePart, color: Color3, rate: number): (ParticleEmitter, Attachment)
	local spot, e = Instance.new("Attachment"), Instance.new("ParticleEmitter")
	e.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	e.Rate, e.Lifetime, e.Speed = rate, NumberRange.new(0.16), NumberRange.new(0)
	e.Rotation, e.LockedToPart, e.LightEmission, e.ZOffset = NumberRange.new(0, 360), true, 1, -1
	e.Color, e.Enabled = ColorSequence.new(color), false
	e.Parent, spot.Parent = spot, host
	return e, spot
end

return StageSpot
