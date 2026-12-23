--[[
	HouseLayout (ModuleScript em ReplicatedStorage > Shared)
	A planta das casas das bases (Casa1 a Casa4, spec A.6b): a fonte única para o jogo e para o Blender.
	- O PlotBuilder monta a casa em blocos pelo Config.PlotLook. Com o modelo Casa<n> em Models3D, a estrutura em blocos
	  (paredes, pisos, telhado, varanda) fica quase invisível e continua colidindo, o modelo entra sem colisão e os
	  móveis grandes daqui (Solid) ganham uma Hitbox; cada luz daqui ganha uma PointLight.
	- avenida/art/blender/CasasBase.py desenha os modelos pela mesma planta, exportada pelo Lune
	  (avenida/art/blender/houselayout.luau).
	Puro (só o Config): o PlotBuilder, os testes (Lune e dentro do Roblox) e o exportador usam o mesmo módulo.

	Frame da casa (o do modelo: a peça Pivot fica na origem): origem na âncora Door do terreno, no chão (y = 0 é o chão
	do terreno); X = tangente do terreno, +Z = frente (o portão; a casa fica toda em -Z), Y para cima.

	HouseLayout.Shell(nível) -> a casa em blocos do PlotBuilder nesse frame (as contas do houseOf e do buildShell):
	  { W, D, H, Floors, Wall, Front (z da fachada), Back, FloorTop, Ceiling (teto do térreo), DoorWidth (o vão),
	    DoorTop, Inside = { x0, x1, z0, z1 } (as faces de dentro das paredes) }
	HouseLayout.Items[nível] -> os móveis: { Name, X, Z (centro), Y (fundo, acima do piso), Size = { sx, sy, sz } (caixa nos
	  eixos do frame), Facing ("+z" olha a porta, "-z", "+x", "-x"), Solid (Hitbox do tamanho da caixa), Ramp (a Hitbox é
	  uma rampa que sobe para esse lado: a escada), Light (o móvel acende: a altura da lâmpada na caixa, de 0 a 1) }. Item
	  baixinho (Size[2] <= Flat: tapete, piso) é só visual e pode ficar embaixo de outro e nas áreas livres. O que fica em
	  cima de um móvel (a fruteira na mesa, a panela no fogão) está dentro da caixa dele.
	HouseLayout.Box(nível, item) -> centro { x, y, z } e tamanho { sx, sy, sz } no frame
	HouseLayout.Clear(nível) -> as áreas livres { Name, Min = { x, y, z }, Max = { x, y, z } }: o vão da porta (Porta), o
	  giro dela na invasão (GiroPorta), o caminho da porta até o cofre (Caminho), o cofre (Cofre) e as travas do lado de
	  fora (Travas). Nenhum móvel (menos os baixinhos) nem peça do modelo entra nelas.
	HouseLayout.Lights[nível] -> { { Name, X, Y, Z } }: as luzes (a lâmpada da varanda e as de dentro)
	HouseLayout.Vault -> { x, z }: a âncora Vault no frame (world.py: Door (0, -2), Vault (0, -14))
	HouseLayout.GlassAlpha: a transparência do vidro do modelo (peças Vidro_...): o Glass do Roblox é opaco em 0
]]

local Config = require(script.Parent.Config)

local Look = Config.PlotLook
local Gap = Config.Plots.PieceGap

local HouseLayout = {}

HouseLayout.Vault = { 0, -12 }
HouseLayout.GlassAlpha = 0.55
HouseLayout.Flat = 0.1

export type Item = {
	Name: string,
	X: number,
	Z: number,
	Y: number,
	Size: { number },
	Facing: string,
	Solid: boolean,
	Ramp: string?,
	Light: number?,
}

function HouseLayout.Shell(lv: number): any
	local look = Look.House[lv]
	local t = Look.Wall
	local f = -Gap -- a fachada fica 0,05 atrás da âncora (houseOf)
	local back = f - look.D
	return {
		W = look.W,
		D = look.D,
		H = look.H,
		Floors = look.Floors,
		Wall = t,
		Front = f,
		Back = back,
		FloorTop = Look.FloorTop,
		Ceiling = if look.Floors >= 2 then look.H / 2 - Look.FloorSlab / 2 else look.H,
		DoorWidth = Look.Door.Width + 2 * Gap,
		DoorTop = Look.FloorTop + Gap + Look.Door.Height + Gap,
		Inside = { -look.W / 2 + t, look.W / 2 - t, back + t, f - t },
	}
end

-- móvel: nome, centro (x, z), tamanho e o resto (y = fundo acima do piso, facing, solid = false, ramp, light = a altura da
-- lâmpada na caixa, de 0 a 1: o móvel acende)
local function item(name: string, x: number, z: number, size: { number }, o: { [string]: any }?): Item
	local opts = o or {}
	return {
		Name = name,
		X = x,
		Z = z,
		Y = opts.y or 0,
		Size = size,
		Facing = opts.facing or "+z",
		Solid = opts.solid ~= false,
		Ramp = opts.ramp,
		Light = opts.light,
	}
end

local LOOSE = { solid = false }

HouseLayout.Items = {
	-- Barraco (por dentro x -6..6, z -17,05..-1,05, teto a 7,65 do piso): colchão, caixote com o lampião, fogareiro
	[1] = {
		item("TapeteCofre", 0, -11.6, { 5.2, 0.05, 5.0 }, LOOSE),
		item("Colchao", -4.55, -13.8, { 2.8, 1.0, 6.2 }),
		item("Caixote", 4.3, -5.2, { 2.2, 1.3, 2.2 }, { facing = "-x" }),
		item("Lampiao", 4.3, -5.2, { 0.9, 1.3, 0.9 }, { y = 1.3, solid = false, light = 0.45 }),
		item("Toco", 4.4, -2.75, { 1.3, 1.2, 1.3 }),
		item("Fogareiro", 4.6, -14.4, { 2.0, 2.2, 2.2 }, { facing = "-x" }),
		item("Prateleira", 5.55, -14.4, { 0.9, 1.7, 3.6 }, { y = 3.3, facing = "-x" }),
		item("Balde", -4.8, -2.6, { 1.2, 1.3, 1.2 }),
		item("Vassoura", -5.55, -6.4, { 0.8, 4.4, 1.0 }, { facing = "+x" }),
		item("Cartaz", -1.0, -17.0, { 2.4, 3.0, 0.1 }, { y = 2.6, solid = false }),
		item("Tapete", 0, -6.4, { 3.6, 0.04, 2.6 }, LOOSE),
	},
	-- Casa de Madeira (x -7..7, z -19,05..-1,05, teto a 8,65): sofá, TV, mesa com cadeiras, cama
	[2] = {
		item("TapeteCofre", 0, -11.6, { 5.2, 0.05, 5.0 }, LOOSE),
		item("Sofa", -5.85, -5.6, { 2.2, 2.6, 5.0 }, { facing = "+x" }),
		item("MesaCentro", -3.6, -5.6, { 1.3, 1.1, 2.6 }, { facing = "+x" }),
		item("Tapete", -3.8, -5.6, { 3.4, 0.04, 4.2 }, LOOSE),
		item("TV", 6.3, -5.6, { 1.3, 4.4, 4.2 }, { facing = "-x" }),
		item("Abajur", -6.3, -2.0, { 1.2, 4.8, 1.2 }, { light = 0.85 }),
		item("Quadro", -6.93, -5.6, { 0.12, 2.0, 3.0 }, { y = 3.6, facing = "+x", solid = false }),
		item("Planta", 3.6, -1.9, { 1.3, 2.8, 1.3 }),
		item("Mesa", 5.0, -15.4, { 2.6, 3.2, 2.6 }),
		item("Cadeira", 5.0, -17.9, { 1.4, 2.9, 1.4 }, { facing = "+z" }),
		item("Cadeira", 5.0, -12.9, { 1.4, 2.9, 1.4 }, { facing = "-z" }),
		item("Cama", -5.25, -16.0, { 3.4, 2.6, 6.0 }),
		item("CriadoMudo", -2.6, -18.3, { 1.3, 1.6, 1.3 }),
		item("Estante", 1.0, -18.4, { 3.6, 5.0, 1.2 }),
		item("Luminaria", 0, -11.7, { 1.6, 2.4, 1.6 }, { y = 6.25, solid = false, light = 0.2 }),
	},
	-- Casa de Tijolo (x -9..9, z -21,05..-1,05, teto a 9,65): sala (sofá, TV, tapete), cozinha (geladeira, fogão) e
	-- quarto (cama, guarda-roupa)
	[3] = {
		item("TapeteCofre", 0, -11.6, { 5.2, 0.05, 5.0 }, LOOSE),
		-- sala, na frente à esquerda
		item("Sofa", -5.6, -8.6, { 5.0, 2.6, 2.2 }, { facing = "+z" }),
		item("Poltrona", -8.0, -5.1, { 1.8, 2.5, 2.0 }, { facing = "+x" }),
		item("TV", -5.2, -1.75, { 4.0, 4.6, 1.4 }, { facing = "-z" }),
		item("MesaCentro", -5.0, -5.1, { 2.6, 1.1, 1.4 }),
		item("Tapete", -5.6, -5.2, { 5.6, 0.04, 4.6 }, LOOSE),
		item("Abajur", -8.3, -2.0, { 1.1, 5.0, 1.1 }),
		item("Quadro", -8.93, -8.9, { 0.12, 2.0, 2.6 }, { y = 3.2, facing = "+x", solid = false }),
		item("Luminaria", -5.6, -5.2, { 1.8, 2.6, 1.8 }, { y = 7.05, solid = false, light = 0.2 }),
		-- quarto, no fundo à esquerda (a estante separa da sala)
		item("Divisoria", -6.5, -11.4, { 4.9, 5.0, 1.0 }),
		item("Cama", -7.05, -17.8, { 3.8, 2.8, 6.4 }),
		item("CriadoMudo", -4.4, -20.3, { 1.3, 1.6, 1.3 }),
		item("GuardaRoupa", -1.8, -20.25, { 2.8, 6.5, 1.5 }),
		-- cozinha, à direita
		item("Geladeira", 7.9, -20.15, { 2.1, 6.2, 1.8 }),
		item("Armario", 5.0, -20.3, { 3.4, 3.0, 1.5 }),
		item("Prateleira", 5.0, -20.5, { 3.4, 1.5, 1.1 }, { y = 4.6, solid = false }),
		item("Pia", 8.1, -15.7, { 1.7, 2.9, 3.6 }, { facing = "-x" }),
		item("Fogao", 8.15, -12.6, { 1.6, 2.9, 2.0 }, { facing = "-x" }),
		item("Coifa", 8.35, -12.6, { 1.2, 5.05, 1.8 }, { y = 4.6, facing = "-x", solid = false }),
		item("PisoCozinha", 6.0, -11.05, { 5.9, 0.06, 19.9 }, LOOSE),
		item("Mesa", 5.6, -6.5, { 2.8, 3.2, 2.8 }),
		item("Cadeira", 5.6, -9.2, { 1.4, 2.9, 1.4 }, { facing = "+z" }),
		item("Cadeira", 5.6, -3.8, { 1.4, 2.9, 1.4 }, { facing = "-z" }),
		item("Cadeira", 8.1, -6.5, { 1.4, 2.9, 1.4 }, { facing = "-x" }),
		item("Luminaria", 5.6, -6.5, { 1.8, 2.6, 1.8 }, { y = 7.05, solid = false, light = 0.2 }),
		item("Planta", 3.6, -1.9, { 1.3, 3.0, 1.3 }),
	},
	-- Sobrado (x -11..11, z -23,05..-1,05, teto do térreo a 7,4): o mesmo, maior, com a escada no fundo e enfeites
	[4] = {
		item("TapeteCofre", 0, -11.6, { 5.2, 0.05, 5.0 }, LOOSE),
		-- escada no fundo: sobe para a esquerda até o teto (a Hitbox é a rampa)
		item("Escada", -5.95, -21.4, { 10.0, 7.4, 3.2 }, { facing = "-z", ramp = "-x" }),
		-- sala, na frente à esquerda
		item("Sofa", -4.2, -5.5, { 2.4, 2.7, 5.6 }, { facing = "-x" }),
		item("TV", -10.25, -5.5, { 1.4, 5.2, 4.6 }, { facing = "+x" }),
		item("MesaCentro", -7.2, -5.5, { 1.6, 1.1, 3.0 }, { facing = "+x" }),
		item("Tapete", -7.0, -5.5, { 6.2, 0.04, 6.0 }, LOOSE),
		item("Poltrona", -7.2, -9.3, { 2.2, 2.6, 2.0 }, { facing = "+z" }),
		item("Abajur", -10.3, -9.4, { 1.1, 5.2, 1.1 }),
		item("Lustre", -7.2, -5.5, { 2.6, 2.0, 2.6 }, { y = 5.4, solid = false, light = 0.3 }),
		item("Planta", -10.2, -1.9, { 1.4, 3.2, 1.4 }),
		item("Cabideiro", -3.4, -1.8, { 1.0, 5.0, 1.0 }),
		item("Quadro", -10.93, -2.0, { 0.12, 2.2, 1.6 }, { y = 3.2, facing = "+x", solid = false }),
		-- quarto, à esquerda no meio
		item("Cama", -7.9, -15.6, { 6.0, 2.9, 4.0 }, { facing = "+x" }),
		item("CriadoMudo", -10.2, -18.4, { 1.3, 1.6, 1.3 }),
		item("GuardaRoupa", -3.8, -17.0, { 1.5, 6.5, 3.0 }, { facing = "+x" }),
		-- cozinha, no fundo à direita, e a sala de jantar na frente à direita
		item("Geladeira", 9.85, -22.15, { 2.2, 6.4, 1.8 }),
		item("Armario", 6.4, -22.3, { 4.2, 3.0, 1.5 }),
		item("Prateleira", 6.4, -22.5, { 4.2, 1.5, 1.1 }, { y = 4.6, solid = false }),
		item("Fogao", 2.9, -22.25, { 2.2, 2.9, 1.6 }),
		item("Coifa", 2.9, -22.45, { 1.8, 2.8, 1.2 }, { y = 4.6, solid = false }),
		item("Pia", 10.15, -17.0, { 1.6, 3.0, 4.0 }, { facing = "-x" }),
		item("Ilha", 6.0, -16.5, { 3.6, 3.4, 2.0 }),
		item("Banqueta", 5.0, -14.0, { 1.2, 2.3, 1.2 }, { facing = "-z" }),
		item("Banqueta", 7.0, -14.0, { 1.2, 2.3, 1.2 }, { facing = "-z" }),
		item("PisoCozinha", 6.9, -18.1, { 8.1, 0.06, 9.9 }, LOOSE),
		item("Mesa", 6.4, -6.2, { 3.0, 3.2, 4.4 }),
		item("Cadeira", 6.4, -9.6, { 1.4, 2.9, 1.4 }, { facing = "+z" }),
		item("Cadeira", 6.4, -2.8, { 1.4, 2.9, 1.4 }, { facing = "-z" }),
		item("Cadeira", 3.7, -6.2, { 1.4, 2.9, 1.4 }, { facing = "+x" }),
		item("Cadeira", 9.1, -6.2, { 1.4, 2.9, 1.4 }, { facing = "-x" }),
		item("Lustre", 6.4, -6.2, { 2.6, 2.0, 2.6 }, { y = 5.4, solid = false, light = 0.3 }),
		item("Planta", 10.2, -1.9, { 1.4, 3.2, 1.4 }),
		item("Planta", 3.5, -1.9, { 1.2, 2.6, 1.2 }),
	},
}

function HouseLayout.Box(_lv: number, it: Item): ({ number }, { number })
	return { it.X, Look.FloorTop + it.Y + it.Size[2] / 2, it.Z }, it.Size
end

-- as luzes: a lâmpada da varanda (no lugar da lâmpada da porta da casa em blocos, PlotBuilder.buildFront) e a de cada
-- móvel que acende (Light)
HouseLayout.Lights = {}
for lv, list in HouseLayout.Items do
	local sh = HouseLayout.Shell(lv)
	local lights = {
		{ Name = "Varanda", X = sh.DoorWidth / 2 + Look.Door.Trim + 1.3, Y = sh.DoorTop + 0.2 - 0.075, Z = sh.Front + 0.55 },
	}
	for _, it in list do
		if it.Light then
			table.insert(lights, { Name = it.Name, X = it.X, Y = Look.FloorTop + it.Y + it.Size[2] * it.Light, Z = it.Z })
		end
	end
	HouseLayout.Lights[lv] = lights
end

-- uma área livre pelos cantos
local function zone(name: string, x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): any
	return { Name = name, Min = { x0, y0, z0 }, Max = { x1, y1, z1 } }
end

function HouseLayout.Clear(lv: number): { any }
	local sh = HouseLayout.Shell(lv)
	local FT, f, t = sh.FloorTop, sh.Front, sh.Wall
	local half = sh.DoorWidth / 2
	local d = Look.Door
	local vx, vz = HouseLayout.Vault[1], HouseLayout.Vault[2]
	-- a porta (PlotBuilder.buildDoor): no vão, gira DoorSwing graus para dentro pela dobradiça da esquerda
	local cz = f - t / 2 + 0.15
	-- as travas (PlotBuilder.buildPistons): cilindros à esquerda da porta, a haste atravessa a frente da porta até o
	-- encaixe, e as luzes das vagas à direita; do pé do primeiro cilindro ao topo do último (os modelos Trava<Id>: o volante sai 0,9 do
	-- eixo e a chapa do encaixe vai até 3,6 do meio da porta)
	local pl = Look.Piston
	local slots = Config.House[lv].Slots
	local len, barD = pl.Size[2], pl.Barrel
	local inside = len * (1 - Config.Invasion.PistonSink) + Gap
	local barrelLen = math.ceil((len * Config.Invasion.PistonSink + inside + 0.1) * 10) / 10
	local xEnd = -half - Gap
	local zc = f + 0.4 + barD / 2
	local lx = half + d.Trim + 0.65
	local y0 = FT + pl.First - barD / 2 - 0.05
	local y1 = FT + pl.First + (slots - 1) * pl.Spacing + barD / 2 + 0.05
	local vaultFront = vz + 3.0 -- a frente do tapete do cofre e de quem recolhe
	return {
		zone("Porta", -half + 0.01, FT + 0.05, f - t + 0.01, half - 0.01, sh.DoorTop - 0.01, f - 0.01),
		zone("GiroPorta", -half - 0.2, FT + 0.12, cz - d.Width - 0.25, half, sh.DoorTop, f - t - 0.1),
		zone("Caminho", -2.5, FT + 0.12, vaultFront, 2.5, FT + 5.5, f - t - 0.3), -- (o rodapé e as ripas da parede ficam)
		zone("Cofre", vx - 3.0, FT + 0.12, vz - 2.6, vx + 3.0, FT + 5.0, vaultFront),
		zone("Travas", xEnd - barrelLen - 0.05, y0, f + 0.35, math.max(lx + 0.3, 3.62), y1, zc + 0.9),
	}
end

return HouseLayout
