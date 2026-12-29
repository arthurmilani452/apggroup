--[[
	Os andares por dentro da base em números, para o andares.py montar as fotos de estudo fora do Roblox: as peças e as luzes são as do jogo (Shared/FloorRooms).
	  lune run avenida/tools/preview/andares entrada.json saida.json     (rode da pasta do repositório)
	entrada: { floor, size = o tamanho do monte (0 a 5), door = quanto a porta do elevador está aberta (0 a 1), top = o andar mais alto da base }
	saída: { room, lift, hall, pile, lights, world, dots } com as peças no quadro da SALA (hall = o elevador no quadro do SALÃO)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local ROOT = "avenida/src/ReplicatedStorage/Shared/"
local loaded: { [string]: any } = {}
local Shared = setmetatable({ WaitForChild = function(_, name) return name end }, { __index = function(_, name) return name end })
local function shared(name: string): any
	if loaded[name] == nil then
		local env = setmetatable({ script = { Parent = Shared }, require = shared }, { __index = getfenv() })
		loaded[name] = luau.load(fs.readFile(ROOT .. name .. ".luau"), { debugName = name, environment = env :: any })()
	end
	return loaded[name]
end
local Rooms, Layout, Hall, Book = shared("FloorRooms"), shared("FloorLayout"), shared("HomeLayout"), shared("LevelBook")
local ask: any = serde.decode("json", fs.readFile(process.args[1]))

local lift = Rooms.Lift()
for _, one in lift do
	one.At[1] += (one.Slide or 0) * ask.door
end
for i = 1, ask.top do -- a luzinha de cada andar: a de onde se está, acesa
	local on = i == ask.lit
	local tone = if i == 1 then { 236, 226, 206 } else Book.Ores[i].Tone[if on then 2 else 1]
	local k = if on then 1 else 0.42
	table.insert(lift, {
		Name = "Luz_Andar", Kind = "Ball", At = Rooms.Dot(i, ask.top), Size = if on then { 0.36, 0.36, 0.36 } else { 0.27, 0.27, 0.27 },
		Color = math.floor(tone[1] * k) * 65536 + math.floor(tone[2] * k) * 256 + math.floor(tone[3] * k), Material = if on then "Neon" else "SmoothPlastic", Alpha = 0,
	})
end
fs.writeFile(process.args[2], serde.encode("json", {
	lift = lift, room = if ask.floor > 1 then Rooms.Room(ask.floor) else {}, pile = if ask.floor > 1 then Rooms.Pile(ask.floor, ask.size) else {},
	lights = if ask.floor > 1 then Rooms.Lights(ask.floor) else {}, world = Layout.World, hall = Hall.Lift, pedestal = Layout.Pedestal, shell = Layout.Shell,
}))
