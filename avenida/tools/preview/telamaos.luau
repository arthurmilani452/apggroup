--[[
	Quem segura um botão, fora do Roblox: da tela, o RobberyFX, o RobStage, o BodyAnim, o PromptFilter (o RobHands e, com screen, o PromptUI) do jogo; do servidor, o Shops, o Loot,
	o RateLimit (e o Hands). O relógio, a rede, as pessoas, as peças, o dedo e a câmera são de mentira: o que o dedo faz chega na hora na tela dele e `lag`
	segundos depois no servidor, e o que o servidor escreve já aparece em todas. Com vários botões por perto só aparece um, o que está mais no meio da câmera,
	e o que deixa de aparecer solta (a documentação do ProximityPrompt: "only one prompt will be shown", "the camera is pointing at"). Quem usa:
	tests/roubo_gesto_tela_spec, roubo_gesto_spec e roubo_dedo_spec.
	  local w = require(isto)(readFile, exists, load, { lag?, behind?, low?, still?, triggerFirst?, stride? })     behind = o servidor vê cada pessoa onde ela estava
	                                                há tantos segundos; triggerFirst = o estouro do botão chega antes do soltar; stride = quem anda mexe as pernas (fotos)
	                                                screen = "Keyboard" ou "Touch": com o PromptUI do jogo na tela; aí o dedo é o w.key ou o w.touch
	                                                view, scale = o tamanho da tela (Vector2) e a escala dela (UIKit), com screen
	                                                hits = com o AttackInput do jogo na tela: é ele quem põe a velocidade de um golpe
	  w.person(nome, x, z, { turn?, r6?, bare?, scale? }) -> pessoa      { Name, Player, Character, Humanoid, Root }; a primeira é a dona da tela (w.me). bare = as juntas
	                                                ainda não chegaram (pessoa.joints() as entrega); turn = para onde olha (graus); scale = o tamanho do boneco (R15)
	  w.shop(id, x, y, z) -> loja                   { Model, Register, Prompt }: o caixa de uma loja, ligado no Shops de verdade
	  w.item(loja, raridade, x, y, z) -> item       { Model, Anchor, Prompt }: um item de vitrine, ligado no Loot de verdade
	  w.thing(nome, chave, hold, tamanho, CFrame, loose?) -> botão     qualquer outro lugar (loose = o botão mora num Attachment)
	  w.start()                                     liga o servidor e a tela (depois de montar o mundo)
	  w.press(botão, pessoa?), w.release(botão, pessoa?)        o dedo (a minha câmera olha para o botão); segurando até o fim, o botão estoura sozinho
	  w.key(apertada, jogo?), w.touch(no botão?)    com screen: a tecla do botão (jogo = um minijogo ou o chat ficou com ela) e o dedo, que desce no botão que está na
	                                                tela. Como no Roblox, a tecla só começa a segurar se o botão já está na tela quando ela desce. w.blur() = a janela
	                                                perdeu o foco
	  w.button() -> TextButton?                     com screen: o nosso botão na tela (o atributo Mul = quantas vezes o tamanho normal)
	  w.look(ponto), w.shown() -> botão?            a minha câmera vira para o ponto; o botão que o Roblox mostra para mim agora
	  w.holding(pessoa?) -> botão?                  o que ela está segurando
	  w.walk(pessoa, vx, vz)                        anda (studs/s); w.walk(pessoa, 0, 0) para
	  w.event(nome, dados)                          com hits: o aviso do servidor (o remoto Event) acaba de chegar na minha tela. Quem ganha uma velocidade na raiz solta
	                                                voa uns 10 studs (com 60 studs/s) em FLY s e cai em pé; o chão que o Humanoid diz demora dois quadros a mudar, como no Roblox
	  w.play(segundos, fn(t)?)                      os quadros
	  w.hands(pessoa) -> (R, L)                     onde as mãos desenhadas estão; w.idle(pessoa) onde estariam sem ninguém mexer no corpo
	  w.off(pessoa) -> studs                        quanto a mão que mais saiu do lugar está longe de onde estaria parada
	  w.now, w.toasts, w.sounds, w.warns, w.props() (as peças soltas da cena no mundo)
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame, Vector3, Enum = roblox.CFrame, roblox.Vector3, roblox.Enum
local SCREEN, GAME = "avenida/src/StarterPlayer/StarterPlayerScripts/", "avenida/src/ServerScriptService/Game/"
local REAL = { RobberyFX = SCREEN, RobStage = SCREEN, BodyAnim = SCREEN, RobHands = SCREEN, PromptFilter = SCREEN, PromptUI = SCREEN, AttackInput = SCREEN, Shops = GAME, Loot = GAME, RateLimit = GAME, Hands = GAME }
local FPS = 60
local FLY = 1 / 3 -- quanto dura o voo de quem levou um golpe (s): cada vez mais devagar
-- um passo de andar, para as fotos (pace de -1 a 1): no jogo é a animação do Roblox
local STRIDE: { [string]: (number) -> number } = {
	RightHip = function(p) return 0.62 * p end, LeftHip = function(p) return -0.62 * p end,
	RightKnee = function(p) return -0.75 * math.max(0, -p) end, LeftKnee = function(p) return -0.75 * math.max(0, p) end,
	RightShoulder = function(p) return -0.5 * p end, LeftShoulder = function(p) return 0.5 * p end,
}

---------------------------------------------------------------- as Instances de mentira
local function signal(): any
	local list: { any } = {}
	local self = {}
	function self.Connect(_, fn)
		local link = { fn = fn, Connected = true }
		function link.Disconnect()
			link.Connected = false
			local at = table.find(list, link)
			if at then
				table.remove(list, at)
			end
		end
		table.insert(list, link)
		return link
	end
	function self.Once(_, fn)
		local link
		link = self:Connect(function(...)
			link.Disconnect()
			fn(...)
		end)
		return link
	end
	function self.Fire(_, ...)
		for _, link in table.clone(list) do
			if link.Connected then
				link.fn(...)
			end
		end
	end
	return self
end

local Node, meta = {}, {}
local waiting: { [any]: { [string]: { old: any } } }? = nil -- os atributos que o servidor mexeu neste quadro
local KINDS: { [string]: { string } } = {
	Part = { "BasePart", "PVInstance" }, MeshPart = { "BasePart", "PVInstance" }, Model = { "PVInstance" }, PointLight = { "Light" }, SpotLight = { "Light" },
}
local SIGNALS = { AncestryChanged = true, ChildAdded = true, ChildRemoved = true, DescendantAdded = true, Changed = true, AttributeChanged = true, Destroying = true,
	PromptButtonHoldBegan = true, PromptButtonHoldEnded = true, Triggered = true, CharacterAdded = true, CharacterRemoving = true, Died = true, InputBegan = true }
local function new(class: string, parent: any?): any
	local self = setmetatable({ class = class, kids = {}, marks = {}, heard = {}, props = { Name = class, ClassName = class } :: { [string]: any } }, meta)
	local props = rawget(self, "props")
	if class == "Part" or class == "MeshPart" then
		props.CFrame, props.Size, props.Color, props.Material, props.Transparency = CFrame.new(), Vector3.new(4, 1, 2), roblox.Color3.new(0.6, 0.6, 0.6), Enum.Material.Plastic, 0
		props.LocalTransparencyModifier, props.CanCollide, props.Anchored, props.AssemblyLinearVelocity = 0, true, false, Vector3.zero
	elseif class == "ProximityPrompt" then
		props.HoldDuration, props.MaxActivationDistance, props.Enabled, props.ActionText, props.ObjectText = 0, 10, true, "", ""
		props.KeyboardKeyCode, props.GamepadKeyCode, props.ClickablePrompt = Enum.KeyCode.E, Enum.KeyCode.ButtonX, true
	elseif class == "Attachment" then
		props.CFrame = CFrame.new()
	elseif class == "Model" then
		props.Scale = 1
	end
	if parent then
		self.Parent = parent
	end
	return self
end
meta.__index = function(self: any, key: string): any
	local method = Node[key]
	if method then
		return method
	end
	local props = rawget(self, "props")
	if props[key] ~= nil then
		return props[key]
	elseif SIGNALS[key] then
		props[key] = signal()
		return props[key]
	elseif key == "Position" and props.CFrame then
		return props.CFrame.Position
	elseif key == "WorldCFrame" or key == "WorldPosition" then
		local cf = (if props.Parent then props.Parent.CFrame else CFrame.new()) * props.CFrame
		return if key == "WorldCFrame" then cf else cf.Position
	end
	return Node.FindFirstChild(self, key)
end
meta.__newindex = function(self: any, key: string, value: any)
	local props = rawget(self, "props")
	local old = props[key]
	if key == "Position" and props.CFrame then
		key, value = "CFrame", CFrame.new(value) * props.CFrame.Rotation
	elseif key == "Parent" then
		if old == value then
			return
		end
		if old then
			local kids = rawget(old, "kids")
			table.remove(kids, table.find(kids, self) :: number)
		end
		if value then
			table.insert(rawget(value, "kids"), self)
		end
	end
	props[key] = value
	if key == "Parent" then
		self.AncestryChanged:Fire(self, value)
		if value then
			value.ChildAdded:Fire(self)
			local up = value
			while up do
				up.DescendantAdded:Fire(self)
				up = up.Parent
			end
		end
	end
	local heard = rawget(self, "heard")["." .. key]
	if heard and old ~= value then
		heard:Fire()
	end
	if key == "Value" and old ~= value then
		self.Changed:Fire(value)
	end
end
function Node:IsA(class: string): boolean
	local own = rawget(self, "class")
	return own == class or class == "Instance" or (KINDS[own] ~= nil and table.find(KINDS[own], class) ~= nil)
end
function Node:GetChildren(): { any }
	return table.clone(rawget(self, "kids"))
end
function Node:GetDescendants(): { any }
	local out = {}
	local function walk(one: any)
		for _, kid in rawget(one, "kids") do
			table.insert(out, kid)
			walk(kid)
		end
	end
	walk(self)
	return out
end
local function first(self: any, deep: boolean?, fits: (any) -> boolean): any
	for _, one in if deep then self:GetDescendants() else rawget(self, "kids") do
		if fits(one) then
			return one
		end
	end
	return nil
end
function Node:FindFirstChild(name: string, deep: boolean?): any
	return first(self, deep, function(one) return one.Name == name end)
end
function Node:WaitForChild(name: string): any
	return first(self, false, function(one) return one.Name == name end)
end
function Node:FindFirstChildOfClass(class: string): any
	return first(self, false, function(one) return rawget(one, "class") == class end)
end
function Node:FindFirstChildWhichIsA(class: string, deep: boolean?): any
	return first(self, deep, function(one) return one:IsA(class) end)
end
function Node:FindFirstAncestorWhichIsA(class: string): any
	local up = self.Parent
	while up and not up:IsA(class) do
		up = up.Parent
	end
	return up
end
function Node:IsDescendantOf(other: any): boolean
	local game = type(other) == "table" and rawget(other, "GetService") ~= nil -- o `game` de cada lado: vale a raiz do mundo
	local up = self.Parent
	while up do
		if up == other or (game and rawget(up, "class") == "DataModel") then
			return true
		end
		up = up.Parent
	end
	return false
end
function Node:GetAttribute(key: string): any
	return rawget(self, "marks")[key]
end
function Node:SetAttribute(key: string, value: any)
	local marks = rawget(self, "marks")
	if marks[key] == value then
		return
	end
	local old = marks[key]
	marks[key] = value
	if waiting then -- foi o servidor: na tela só chega o que sobrou no fim do quadro dele (0 e de volta ao mesmo valor não chega)
		waiting[self] = waiting[self] or {}
		if waiting[self][key] == nil then
			waiting[self][key] = { old = old }
		end
		return
	end
	local heard = rawget(self, "heard")[key]
	if heard then
		heard:Fire()
	end
	self.AttributeChanged:Fire(key)
end
function Node:GetAttributeChangedSignal(key: string): any
	local heard = rawget(self, "heard")
	heard[key] = heard[key] or signal()
	return heard[key]
end
function Node:GetPropertyChangedSignal(key: string): any
	return Node.GetAttributeChangedSignal(self, "." .. key)
end
function Node:Destroy()
	self.Destroying:Fire()
	self.Parent = nil
end
function Node:GetFullName(): string
	return self.Name
end
-- os modelos: o pivô é um CFrame guardado (sem ele, o da primeira peça)
function Node:GetPivot(): any
	local props = rawget(self, "props")
	if props.CFrame then
		return props.CFrame
	end
	local part = props.WorldPivot == nil and self:FindFirstChildWhichIsA("BasePart", true)
	return if part then part.CFrame else props.WorldPivot or CFrame.new()
end
function Node:PivotTo(to: any)
	local from = self:GetPivot()
	for _, d in self:GetDescendants() do
		if d:IsA("BasePart") then
			d.CFrame = to * from:ToObjectSpace(d.CFrame)
		end
	end
	rawget(self, "props")[if rawget(self, "props").CFrame then "CFrame" else "WorldPivot"] = to
end
function Node:GetScale(): number
	return self.Scale
end
function Node:ScaleTo(to: number)
	local k, from = to / self.Scale, self:GetPivot()
	for _, d in self:GetDescendants() do
		if d:IsA("BasePart") then
			local rel = from:ToObjectSpace(d.CFrame)
			d.CFrame, d.Size = from * (CFrame.new(rel.Position * k) * rel.Rotation), d.Size * k
		end
	end
	self.Scale = to
end
function Node:GetBoundingBox(): (any, any)
	local at = self:GetPivot()
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, d in self:GetDescendants() do
		if d:IsA("BasePart") then
			local rel = at:ToObjectSpace(d.CFrame)
			low, high = low:Min(rel.Position - d.Size / 2), high:Max(rel.Position + d.Size / 2)
		end
	end
	return if low.X < high.X then at * CFrame.new((low + high) / 2) else at, if low.X < high.X then high - low else Vector3.one
end
function Node:GetPlayingAnimationTracks(): { any }
	return { {} } -- a respiração de sempre está tocando
end
-- (o botão)
local function worldOf(prompt: any): any
	local up = prompt
	while up.Parent do
		up = up.Parent
	end
	return rawget(up, "w")
end
function Node:InputHoldBegin()
	local w = worldOf(self)
	if w and w.shown() == self and not w.holding() then
		w.press(self)
	end
end
function Node:InputHoldEnd()
	local w = worldOf(self)
	if w then
		w.release(self)
	end
end
function Node:ChangeState() end
function Node:WorldToViewportPoint(at: any): any
	return Vector3.new(640, 360, -self.CFrame:PointToObjectSpace(at).Z)
end
-- (o mundo)
function Node:GetServerTimeNow(): number
	return rawget(self, "clock")()
end
function Node:BulkMoveTo(parts: { any }, places: { any })
	for i, part in parts do
		part.CFrame = places[i]
	end
end
function Node:Raycast(from: any, way: any): any
	return rawget(self, "cast")(from, way, 0)
end
function Node:Spherecast(from: any, radius: number, way: any): any
	return rawget(self, "cast")(from, way, radius)
end

return function(readFile: (string) -> string, exists: (string) -> boolean, load: (string) -> any, spec: any): any
	local Config = load("Config")
	local w: any = { now = 100, toasts = {}, sounds = {}, warns = {}, people = {}, later = {}, lag = spec.lag or 0.15, walls = {} }

	local function folder(name: string, parent: any?): any
		local f = new("Folder", parent)
		f.Name = name
		return f
	end
	local top = new("DataModel")
	rawset(top, "w", w)
	local space, rs = folder("Workspace", top), folder("ReplicatedStorage", top)
	rawset(space, "clock", function() return w.now + 5000 end) -- o relógio do servidor é outro número
	-- os raios: o chão no Y = 0 e as caixas de w.walls ({ meio, tamanho })
	rawset(space, "cast", function(from: any, way: any, radius: number): any
		local best: any = nil
		local function hit(t: number, normal: any)
			if t >= 0 and t <= 1 and (not best or t < best.t) then
				best = { t = t, Position = from + way * t, Normal = normal, Distance = way.Magnitude * t, Instance = space }
			end
		end
		if way.Y < -1e-6 then
			hit((from.Y - radius) / -way.Y, Vector3.yAxis)
		end
		for _, wall in w.walls do
			local low, high = wall[1] - wall[2] / 2 - Vector3.one * radius, wall[1] + wall[2] / 2 + Vector3.one * radius
			local enter, leave = 0, 1
			for _, axis in { "X", "Y", "Z" } do
				local o, d = from[axis], way[axis]
				if math.abs(d) < 1e-9 then
					if o < low[axis] or o > high[axis] then
						enter, leave = 1, 0
					end
				else
					local a, b = (low[axis] - o) / d, (high[axis] - o) / d
					enter, leave = math.max(enter, math.min(a, b)), math.min(leave, math.max(a, b))
				end
			end
			if enter <= leave and enter > 0 then
				hit(enter, Vector3.yAxis)
			end
		end
		return best
	end)
	local shops, small, map = folder("Shops", space), folder("SmallShops", space), folder("Map", space)
	w.space, w.new = space, new
	space.Gravity = 196.2
	local camera = new("Camera", space)
	camera.CFrame, camera.CameraType, camera.FieldOfView = CFrame.new(0, 8, 14), Enum.CameraType.Custom, 70
	space.CurrentCamera = camera
	folder("Shared", rs)
	local names = setmetatable({}, { __index = function(_, k: string): any
		return k
	end })
	local shelf = setmetatable({}, { __index = function(_, k: string): any
		return if k == "WaitForChild" then function(_, name: string) return name end elseif k == "Parent" then names else k
	end })

	---------------------------------------------------------------- as pessoas
	local rows = serde.decode("json", readFile("avenida/tools/preview/boneco_r15.json")) :: any
	local players: any = { PlayerAdded = signal(), PlayerRemoving = signal(), LocalPlayer = nil }
	function players.GetPlayers(): { any }
		local list = {}
		for _, one in w.people do
			table.insert(list, one.Player)
		end
		return list
	end
	function players.GetPlayerByUserId(_, id: number): any
		for _, one in w.people do
			if one.Player.UserId == id then
				return one.Player
			end
		end
		return nil
	end
	function players.GetPlayerFromCharacter(_, character: any): any
		for _, one in w.people do
			if one.Character == character then
				return one.Player
			end
		end
		return nil
	end
	-- as juntas do boneco antigo (R6): { nome, de, para, C0, C1 }
	local turned = CFrame.Angles(0, math.pi / 2, 0)
	local OLD = {
		{ "RootJoint", "HumanoidRootPart", "Torso", CFrame.Angles(-math.pi / 2, 0, math.pi), CFrame.Angles(-math.pi / 2, 0, math.pi) },
		{ "Right Shoulder", "Torso", "Right Arm", CFrame.new(1, 0.5, 0) * turned, CFrame.new(-0.5, 0.5, 0) * turned },
		{ "Left Shoulder", "Torso", "Left Arm", CFrame.new(-1, 0.5, 0) * turned:Inverse(), CFrame.new(0.5, 0.5, 0) * turned:Inverse() },
		{ "Right Hip", "Torso", "Right Leg", CFrame.new(1, -1, 0) * turned, CFrame.new(0.5, 1, 0) * turned },
		{ "Left Hip", "Torso", "Left Leg", CFrame.new(-1, -1, 0) * turned:Inverse(), CFrame.new(-0.5, 1, 0) * turned:Inverse() },
		{ "Neck", "Torso", "Head", CFrame.new(0, 1, 0) * CFrame.Angles(-math.pi / 2, 0, math.pi), CFrame.new(0, -0.5, 0) * CFrame.Angles(-math.pi / 2, 0, math.pi) },
	}
	function w.person(name: string, x: number, z: number, how: any?): any
		how = how or {}
		local scale = how.scale or 1
		local player, body, humanoid = new("Player"), new("Model"), new("Humanoid")
		player.Name, player.DisplayName, player.UserId = name, name, 11 * (#w.people + 1)
		player.Parent = top
		folder("PlayerGui", player)
		body.Name = name
		humanoid.RigType = if how.r6 then Enum.HumanoidRigType.R6 else Enum.HumanoidRigType.R15
		humanoid.HipHeight, humanoid.Health, humanoid.MoveDirection, humanoid.Jump, humanoid.FloorMaterial = if how.r6 then 0 else rows.hip * scale, 100, Vector3.zero, false, Enum.Material.Concrete
		humanoid.WalkSpeed, humanoid.Sit = 16, false
		new("Animator", humanoid)
		local limbs: { [string]: any } = {}
		local function limb(part: string, size: any)
			local p = new("Part")
			p.Name, p.Size, p.Parent = part, size, body
			limbs[part] = p
		end
		if how.r6 then
			for part, size in { HumanoidRootPart = { 2, 2, 1 }, Torso = { 2, 2, 1 }, ["Right Arm"] = { 1, 2, 1 }, ["Left Arm"] = { 1, 2, 1 }, ["Right Leg"] = { 1, 2, 1 }, ["Left Leg"] = { 1, 2, 1 }, Head = { 1, 1, 1 } } do
				limb(part, Vector3.new(size[1], size[2], size[3]))
			end
		else
			for part, size in rows.parts do
				limb(part, Vector3.new(size[1], size[2], size[3]) * scale)
			end
		end
		if not limbs.Head then
			limb("Head", Vector3.new(1.2, 1.2, 1.2) * scale)
		end
		local one: any = { Name = name, Player = player, Character = body, Humanoid = humanoid, Root = limbs.HumanoidRootPart, limbs = limbs, links = {}, speed = Vector3.zero, r6 = how.r6, trail = {}, wrote = Vector3.zero }
		one.Root.CFrame = CFrame.new(x, if how.r6 then 3 else (rows.hip + 1) * scale, z) * CFrame.Angles(0, math.rad(how.turn or 0), 0)
		humanoid.Parent = body
		function one.joints()
			local function joint(joinName: string, from: string, to: string, C0: any, C1: any)
				local j = new("Motor6D")
				j.Name, j.Part0, j.Part1, j.C0, j.C1, j.Transform = joinName, limbs[from], limbs[to], C0, C1, CFrame.new()
				j.Parent = limbs[to]
				table.insert(one.links, j)
			end
			if how.r6 then
				for _, j in OLD do
					joint(j[1], j[2], j[3], j[4], j[5])
				end
			else
				for joinName, j in rows.joints do
					joint(joinName, j[1], j[2], CFrame.new(j[3][1] * scale, j[3][2] * scale, j[3][3] * scale), CFrame.new(j[4][1] * scale, j[4][2] * scale, j[4][3] * scale))
				end
			end
		end
		if not how.bare then
			one.joints()
		end
		player.Character = body
		body.Parent = space
		table.insert(w.people, one)
		if not w.me then
			w.me, players.LocalPlayer = one, player
			player:SetAttribute("LowGfx", spec.low)
			player:SetAttribute("LessMotion", spec.still)
		else
			players.PlayerAdded:Fire(player)
		end
		return one
	end
	-- onde cada peça do corpo está, pelas juntas; plain = só com a respiração, sem ninguém mexendo
	local function where(one: any, plain: boolean?): { [any]: any }
		local at: { [any]: any } = { [one.Root] = one.Root.CFrame }
		local left = table.clone(one.links)
		while #left > 0 do
			local before = #left
			for i = #left, 1, -1 do
				local j = left[i]
				local from = at[j.Part0]
				if from then
					at[j.Part1] = from * j.C0 * (if plain then CFrame.new() else j.Transform) * j.C1:Inverse()
					table.remove(left, i)
				end
			end
			if #left == before then
				break
			end
		end
		return at
	end
	local PALM = { CFrame.new(0, -0.02, 0), CFrame.new(0, -0.95, 0) } -- o meio da mão: do R15, e do braço de uma peça só
	local function handsOf(one: any, plain: boolean?): (any, any)
		local at = where(one, plain)
		local function palm(new15: string, old6: string): any
			local limb = one.limbs[if one.r6 then old6 else new15]
			return ((at[limb] or one.Root.CFrame) * PALM[if one.r6 then 2 else 1]).Position
		end
		return palm("RightHand", "Right Arm"), palm("LeftHand", "Left Arm")
	end
	function w.hands(one: any): (any, any)
		return handsOf(one)
	end
	function w.idle(one: any): (any, any)
		return handsOf(one, true)
	end
	function w.off(one: any): number
		local r, l = handsOf(one)
		local a, b = handsOf(one, true)
		return math.max((r - a).Magnitude, (l - b).Magnitude)
	end
	function w.where(one: any): { [any]: any }
		return where(one)
	end
	function w.walk(one: any, vx: number, vz: number)
		one.speed = Vector3.new(vx, 0, vz)
		one.Humanoid.MoveDirection = if one.speed.Magnitude > 0.01 then one.speed.Unit else Vector3.zero
	end

	---------------------------------------------------------------- os lugares
	local built: { () -> () } = {} -- o que só dá para pegar depois que o servidor ligou
	function w.shop(id: string, x: number, y: number, z: number): any
		local shop, register = new("Model"), new("Part")
		shop.Name = id
		shop:SetAttribute("ShopId", id)
		register.Name, register.Size, register.CFrame, register.Anchored = "Register", Vector3.new(4, 3, 2), CFrame.new(x, y + 1.5, z), true
		register.Parent = shop
		folder("LootItems", shop)
		shop.Parent = if Config.Shops[id] then shops else small
		local one = { Id = id, Model = shop, Register = register, Prompt = nil :: any }
		table.insert(built, function()
			one.Prompt = register:FindFirstChildOfClass("ProximityPrompt")
		end)
		return one
	end
	local used: { [any]: boolean } = {}
	function w.item(shop: any, rarity: string, x: number, y: number, z: number): any
		local item, anchor, block = new("Model"), new("Part"), new("Part")
		local slot = 0
		for _, spot in load("LootSpots") do -- um lugar que existe na tabela do jogo: o servidor confere
			if slot == 0 and spot.ShopId == shop.Id and spot.Rarity == rarity and not used[spot] then
				used[spot], slot = true, spot.Slot
			end
		end
		assert(slot > 0, "a loja não tem lugar de item " .. rarity)
		item.Name = "LootItem"
		for key, value in { ShopId = shop.Id, Slot = slot, Rarity = rarity, Item = "Teste" } do
			item:SetAttribute(key, value)
		end
		anchor.Name, anchor.Size, anchor.CFrame, anchor.Anchored, anchor.Transparency = "Anchor", Vector3.one, CFrame.new(x, y + 0.8, z), true, 1
		block.Name, block.Size, block.CFrame, block.Anchored = "Item", Vector3.one, CFrame.new(x, y + 0.8, z), true
		anchor.Parent, block.Parent = item, item
		item.Parent = shop.Model.LootItems
		local one = { Model = item, Anchor = anchor, Slot = slot, Prompt = nil :: any }
		table.insert(built, function()
			one.Prompt = anchor:FindFirstChildOfClass("ProximityPrompt")
		end)
		return one
	end
	function w.thing(name: string, key: string, hold: number, size: any, at: any, loose: boolean?): any
		local part, prompt = new("Part"), new("ProximityPrompt")
		part.Name, part.Size, part.CFrame, part.Anchored = name, size, at, true
		prompt.HoldDuration, prompt.MaxActivationDistance = hold, 10
		prompt:SetAttribute("ActionKey", key)
		if loose then
			local point = new("Attachment", part)
			prompt.Parent = point
		else
			prompt.Parent = part
		end
		part.Parent = map
		return prompt
	end

	---------------------------------------------------------------- os dois lados
	local keys: { [string]: boolean } = {}
	local keyboard: any = { InputBegan = signal(), InputEnded = signal(), WindowFocusReleased = signal(), TouchEnabled = spec.screen == "Touch" }
	function keyboard.IsKeyDown(_, code: any): boolean
		return keys[code.Name] == true
	end
	function keyboard.IsGamepadButtonDown(): boolean
		return false
	end
	function keyboard.GetStringForKeyCode(_, code: any): string
		return code.Name
	end
	local frames: any = { PreSimulation = signal(), Heartbeat = signal(), RenderStepped = signal(), PreRender = signal(), Stepped = signal(), PostSimulation = signal() }
	function frames.BindToRenderStep(_, name: string, order: number, fn: (number) -> ())
		frames.PreRender:Connect(fn)
	end
	function frames.UnbindFromRenderStep() end
	local function wait(at: number, go: () -> (), mine: boolean?) -- mine = é da minha tela, e não do servidor
		table.insert(w.later, { at = w.now + at, go = go, mine = mine })
	end
	local registry: any = {
		Remotes = {
			NotifyPlayer = function(player: any, key: string)
				table.insert(w.toasts, { who = player.Name, key = key })
			end,
			NotifyAll = function() end,
			Effect = { FireAllClients = function() end },
			Event = { FireClient = function(_, player: any, name: string, data: any)
				if name == "Robbed" and player == players.LocalPlayer and w.robbed then
					w.robbed(data)
				end
			end },
		},
		Carry = {
			IsCarrying = function(player: any): boolean
				return (player.Character:GetAttribute("Carrying") or 0) > 0
			end,
			Give = function(player: any, bag: any): boolean
				player.Character:SetAttribute("Carrying", bag.Amount)
				return true
			end,
		},
	}
	w.registry = registry
	local function fake(name: string): any
		return setmetatable({}, { __index = function(_, key: string)
			return function() end
		end, __tostring = function() return name end })
	end
	local fxFolder = folder("FX", space)
	local FX = {
		Folder = function() return fxFolder end,
		Block = function(parent: any, size: any, color: { number }, shape: any): any
			local p = new("Part")
			p.Size, p.Color, p.Anchored, p.CanCollide, p.Shape = size, roblox.Color3.fromRGB(color[1], color[2], color[3]), true, false, shape
			p.Parent = parent
			return p
		end,
		Prop = function() return nil end, Template = function() return false end, Puff = function() end,
		Sound = function(name: string)
			table.insert(w.sounds, { t = w.now, name = name })
		end,
		Play = function(name: string)
			table.insert(w.sounds, { t = w.now, name = name })
		end,
	}
	local wires: { [string]: any } = {} -- os remotos, do lado da tela
	local remotes = { WaitForChild = function(_, name: string): any
		wires[name] = wires[name] or { OnClientEvent = signal(), FireServer = function() end }
		return wires[name]
	end }
	function w.event(kind: string, data: any)
		remotes:WaitForChild("Event").OnClientEvent:Fire(kind, data)
	end
	local function side(server: boolean): any
		local service = { PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptTriggered = signal(), PromptShown = signal(), PromptHidden = signal(), Enabled = true }
		local made: { [string]: any } = if server then { Registry = registry } else {
			Locale = { T = function(key: string) return key end },
			FX = FX, Juice = fake("Juice"), ShineFX = fake("ShineFX"), VaultLock = fake("VaultLock"), RobCase = { Open = function() return nil end },
			UIKit = { label = function() return new("TextLabel") end, lessMotion = function() return spec.still == true end },
			RobberyScene = { Ask = function() end, Step = function() end, Count = function() end, Sieve = function() return {} end, Lost = function(stage: any)
				w.lost = (w.lost or 0) + 1
			end },
		}
		if spec.hits and not server then -- (a barra das armas e o botão do celular não entram aqui)
			for _, name in { "Hud", "HudLayout", "ShopView", "ArmRules", "AssetIds", "Skin", "Toy", "WeaponBar", "ArmPhoto" } do
				made[name] = made[name] or fake(name)
			end
		end
		if spec.screen and not server then
			made.PromptUI = nil
			local UI = { Colors = setmetatable({}, { __index = function() return roblox.Color3.new(1, 1, 1) end }), TitleFont = "", TOP_INSET = 0, upper = string.upper }
			function UI.create(class: string, props: any, kids: any): any
				local one = new(class)
				for key, value in props do
					if key ~= "Parent" then
						one[key] = value
					end
				end
				for _, kid in kids or {} do
					kid.Parent = one
				end
				one.Parent = props.Parent
				return one
			end
			UI.label = function(props: any): any return UI.create("TextLabel", props) end
			UI.border, UI.lid = function(): any return new("UIStroke") end, function(): any return new("Frame") end
			UI.popOut = function(one: any) one:Destroy() end
			UI.viewport, UI.currentScale = function(): any return spec.view or roblox.Vector2.new(1280, 720) end, function(): number return spec.scale or 1 end
			UI.lessMotion = function(): boolean return spec.still == true end
			UI.icon, UI.popIn, UI.pulse = function() end, function() end, function() end
			UI.autoScale = function(one: any, mul: number?) one:SetAttribute("Mul", mul) end
			made.UIKit = UI
			made.Toy = { Image = function(parent: any, name: string, image: string, props: any): any
				props.Name, props.Parent = name, parent
				return UI.create("ImageLabel", props)
			end }
			made.Skin, made.UISound = { Tint = function(c: any): any return c end }, fake("UISound")
		end
		local threads: { [thread]: boolean } = {}
		local function resume(thread: thread, ...)
			local ok, err = coroutine.resume(thread, ...)
			assert(ok, err)
		end
		local env: any
		env = setmetatable({
			script = { Parent = shelf }, Instance = { new = new }, CFrame = CFrame, Vector3 = Vector3, Vector2 = roblox.Vector2, Color3 = roblox.Color3, Enum = Enum, UDim2 = roblox.UDim2,
			NumberSequence = roblox.NumberSequence, NumberSequenceKeypoint = roblox.NumberSequenceKeypoint, ColorSequence = roblox.ColorSequence, ColorSequenceKeypoint = roblox.ColorSequenceKeypoint,
			UDim = roblox.UDim, NumberRange = roblox.NumberRange, Random = { new = function() return { NextInteger = function() return 5 end, NextNumber = function() return 0.5 end } end },
			TweenInfo = { new = function() return {} end }, RaycastParams = { new = function() return {} end }, OverlapParams = { new = function() return {} end },
			workspace = space,
			os = { clock = function() return w.now end, time = function() return math.floor(w.now) end },
			task = {
				spawn = function(fn, ...)
					local thread = coroutine.create(fn)
					threads[thread] = true
					resume(thread, ...)
				end,
				defer = function(fn, ...)
					local args = { ... }
					wait(0, function() fn(table.unpack(args)) end, not server)
				end,
				delay = function(seconds, fn, ...)
					local args = { ... }
					wait(seconds, function() fn(table.unpack(args)) end, not server)
				end,
				wait = function(seconds: number?) -- só espera quem nasceu de um task.spawn (o resto já está montado)
					local thread = coroutine.running()
					if threads[thread] then
						wait(seconds or 0, function() resume(thread) end, not server)
						coroutine.yield()
					end
				end,
			},
			typeof = function(v: any): string
				return if type(v) == "table" and rawget(v, "kids") then "Instance" else typeof(v)
			end,
			warn = function(...)
				local words = {}
				for _, v in { ... } do
					table.insert(words, tostring(v))
				end
				table.insert(w.warns, table.concat(words, " "))
			end,
			game = { GetService = function(_, name: string): any
				return ({
					Workspace = space, Players = players, ReplicatedStorage = { WaitForChild = function(_, child: string): any return if child == "Remotes" then remotes else shelf end, FindFirstChild = function() return nil end, Shared = names },
					RunService = frames, ProximityPromptService = service, TweenService = { Create = function() return { Play = function() end } end }, Debris = { AddItem = function() end },
					GuiService = {}, UserInputService = keyboard, TextService = { GetTextSize = function(_, text: string, size: number): any return roblox.Vector2.new(#text * size / 2, size) end },
					ContentProvider = { PreloadAsync = function() end, GetAssetFetchStatus = function(): any return Enum.AssetFetchStatus.None end }, CollectionService = { AddTag = function() end, RemoveTag = function() end, HasTag = function() return false end, GetTagged = function() return {} end },
				} :: any)[name] or error("pediram o serviço " .. name)
			end },
		}, { __index = getfenv() })
		env.require = function(name: any): any
			name = if type(name) == "string" then name else name.Name
			if made[name] == nil then
				local at = REAL[name]
				made[name] = if at then luau.load(luau.compile(readFile(at .. name .. ".luau")), { debugName = name, environment = env })() else load(name)
			end
			return made[name]
		end
		return { env = env, service = service, made = made, require = env.require }
	end
	local client, server

	function w.start()
		assert(w.me, "o mundo precisa de uma pessoa")
		client, server = side(false), side(true)
		w.client, w.server = client, server
		registry.RateLimit = server.require("RateLimit")
		for _, name in { "Shops", "Loot", "Hands" } do
			if exists(GAME .. name .. ".luau") then
				registry[name] = server.require(name)
				registry[name].Init()
			end
		end
		for _, go in built do
			go()
		end
		client.require("PromptFilter").Start()
		if w.onClient then
			w.onClient(client)
		end
		if spec.screen then
			client.require("PromptUI").Start(client.require("PromptFilter").SetStyle)
		end
		client.require("BodyAnim").Start()
		client.require("RobberyFX").Start()
		if spec.hits then
			local input = client.require("AttackInput")
			input.Shoved = client.require("RobberyFX").Shove -- como o ClientMain liga
			input.Start(new("ScreenGui"))
		end
		w.robbed = function(data: any)
			client.require("RobberyFX").Robbed(data.shopId, function(filmed: boolean)
				w.title = filmed
			end)
		end
	end

	---------------------------------------------------------------- o dedo
	local holds: { [any]: { prompt: any, at: number } } = {}
	local function tell(name: string, own: string, prompt: any, who: any)
		if who == w.me then
			client.service[name]:Fire(prompt, who.Player)
		end
		wait(w.lag, function()
			prompt[own]:Fire(who.Player)
			server.service[name]:Fire(prompt, who.Player)
		end)
	end
	-- tudo o que o servidor faz (w.later) roda com cada pessoa onde ele a vê: o que a tela dela mostrava há `lag` + `behind` segundos
	local function asServer(go: () -> ())
		local real = {}
		for _, one in w.people do
			real[one] = one.Root.CFrame
			local seen = one.Root.CFrame
			for i = #one.trail, 1, -1 do
				seen = one.trail[i][2]
				if one.trail[i][1] <= w.now - w.lag - (spec.behind or 0) + 1e-6 then
					break
				end
			end
			rawget(one.Root, "props").CFrame = seen
		end
		waiting = {}
		local ok, err = pcall(go)
		local list = waiting :: any
		waiting = nil
		for one, cf in real do
			rawget(one.Root, "props").CFrame = cf
		end
		assert(ok, err)
		for node, keys in list do
			for key, was in keys do
				if node:GetAttribute(key) ~= was.old then
					local heard = rawget(node, "heard")[key]
					if heard then
						heard:Fire()
					end
					node.AttributeChanged:Fire(key)
				end
			end
		end
	end
	local function pointOf(prompt: any): any
		return if prompt.Parent:IsA("Attachment") then prompt.Parent.WorldPosition else prompt.Parent.Position
	end
	function w.look(at: any)
		camera.CFrame = CFrame.lookAt(camera.CFrame.Position, at)
	end
	function w.shown(): any
		local best, least = nil, math.huge
		for _, d in space:GetDescendants() do
			if d:IsA("ProximityPrompt") and d.Enabled and (w.me.Root.Position - pointOf(d)).Magnitude <= d.MaxActivationDistance then
				local way = camera.CFrame:PointToObjectSpace(pointOf(d))
				local angle = math.atan2(math.sqrt(way.X * way.X + way.Y * way.Y), -way.Z)
				if angle < least then
					best, least = d, angle
				end
			end
		end
		return best
	end
	function w.press(prompt: any, who: any?)
		who = who or w.me
		if who == w.me then
			w.look(pointOf(prompt))
		end
		holds[who] = { prompt = prompt, at = w.now }
		tell("PromptButtonHoldBegan", "PromptButtonHoldBegan", prompt, who)
	end
	function w.release(prompt: any, who: any?)
		who = who or w.me
		if holds[who] and holds[who].prompt == prompt then
			holds[who] = nil
			tell("PromptButtonHoldEnded", "PromptButtonHoldEnded", prompt, who)
		end
	end
	local showing: any, byKey = nil, false
	local function fingers()
		local mine = holds[w.me]
		if mine and w.shown() ~= mine.prompt then
			w.release(mine.prompt) -- o botão sumiu da tela: o Roblox solta, com o dedo ainda nele
		end
		local see = if spec.screen then w.shown() else nil
		if see ~= showing then
			local old = showing
			showing = see
			if old then
				client.service.PromptHidden:Fire(old)
			end
			if see then
				client.service.PromptShown:Fire(see, (Enum.ProximityPromptInputType :: any)[spec.screen])
			end
		end
		for who, hold in table.clone(holds) do
			if w.now - hold.at >= hold.prompt.HoldDuration - 1e-6 then
				holds[who] = nil
				local ended = function() tell("PromptButtonHoldEnded", "PromptButtonHoldEnded", hold.prompt, who) end
				local fired = function() tell("PromptTriggered", "Triggered", hold.prompt, who) end
				if spec.triggerFirst then
					fired()
					ended()
				else
					ended()
					fired()
				end
			end
		end
	end
	function w.key(on: boolean, game: boolean?)
		keys.E = on
		local event = { KeyCode = Enum.KeyCode.E, UserInputType = Enum.UserInputType.Keyboard, UserInputState = if on then Enum.UserInputState.Begin else Enum.UserInputState.End }
		if on then
			if showing and not game and not holds[w.me] then
				byKey = true
				w.press(showing)
			end
			keyboard.InputBegan:Fire(event, game == true)
		else
			local mine = holds[w.me]
			if byKey and mine then
				w.release(mine.prompt)
			end
			byKey = false
			keyboard.InputEnded:Fire(event, game == true)
		end
	end
	local finger: any = nil
	function w.touch(on: boolean)
		if on then
			finger = { UserInputType = Enum.UserInputType.Touch, UserInputState = Enum.UserInputState.Begin }
			for _, d in top:GetDescendants() do
				if d.Name == "Prompt" and d:IsA("TextButton") then
					d.InputBegan:Fire(finger)
				end
			end
			finger.UserInputState = Enum.UserInputState.Change
		elseif finger then
			finger.UserInputState = Enum.UserInputState.End
			keyboard.InputEnded:Fire(finger, false)
			finger = nil
		end
	end
	function w.button(): any
		for _, d in top:GetDescendants() do
			if d.Name == "Prompt" and d:IsA("TextButton") then
				return d
			end
		end
		return nil
	end
	function w.blur()
		keyboard.WindowFocusReleased:Fire()
	end
	function w.holding(who: any?): any
		local hold = holds[who or w.me]
		return hold and hold.prompt
	end

	---------------------------------------------------------------- os quadros
	function w.frame(dt: number)
		w.now += dt
		for _, one in w.people do
			local root = one.Root
			if not root.Anchored and (root.AssemblyLinearVelocity - one.wrote).Magnitude > 5 then -- alguém pôs uma velocidade nele: um golpe
				one.push, one.flew, one.floor = root.AssemblyLinearVelocity * Vector3.new(1, 0, 1), 0, one.floor or one.Humanoid.FloorMaterial
			end
			local going = one.speed
			if one.push then
				one.flew += dt
				local k = 1 - one.flew / FLY
				if k <= 0 or root.Anchored then -- caiu em pé (ou prenderam ele no meio do voo)
					one.Humanoid.FloorMaterial, one.push, one.floor = one.floor, nil, nil
				else
					going = one.push * k
					if one.flew > 2.5 / FPS then
						one.Humanoid.FloorMaterial = Enum.Material.Air
					end
				end
			end
			if going.Magnitude > 0 and not root.Anchored then
				root.CFrame += going * dt
			end
			one.wrote = if root.Anchored then Vector3.zero else going
			root.AssemblyLinearVelocity = one.wrote
			table.insert(one.trail, { w.now, one.Root.CFrame })
			if #one.trail > 90 then
				table.remove(one.trail, 1)
			end
			local pace = if spec.stride and one.speed.Magnitude > 0.1 then math.sin(w.now * 9) else 0
			for _, j in one.links do -- a animação do Roblox escreve todas as juntas antes de nós
				j.Transform = STRIDE[j.Name] and CFrame.Angles(STRIDE[j.Name](pace), 0, 0) or CFrame.new()
			end
		end
		fingers()
		local i = 1
		while i <= #w.later do -- na ordem em que foram pedidos
			if w.later[i].at <= w.now + 1e-9 then
				local job = table.remove(w.later, i)
				if job.mine then
					job.go()
				else
					asServer(job.go)
				end
			else
				i += 1
			end
		end
		frames.PreSimulation:Fire(dt)
		for _, one in w.people do
			for part, cf in where(one) do
				part.CFrame = cf
			end
		end
		frames.PreRender:Fire(dt)
		frames.Heartbeat:Fire(dt)
	end
	function w.play(seconds: number, fn: ((number) -> ())?)
		local from = w.now
		for _ = 1, math.floor(seconds * FPS + 0.5) do
			w.frame(1 / FPS)
			if fn then
				fn(w.now - from)
			end
		end
	end
	function w.props(): { any }
		local out = {}
		for _, d in fxFolder:GetDescendants() do
			if d:IsA("BasePart") and d.CFrame.Position.Y < 1000 and d.Transparency < 1 then
				table.insert(out, d)
			end
		end
		return out
	end
	return w
end
