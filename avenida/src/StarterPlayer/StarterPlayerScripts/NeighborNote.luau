--[[
	NeighborNote (ModuleScript em StarterPlayer > StarterPlayerScripts): quem invadiu a casa da pessoa enquanto ela estava fora do jogo (Game/Neighbors).
	Uma linha no cartão da volta (o do cofre da noite, ou o "VOCÊ VOLTOU!" pequeno), com a foto de quem foi. Numa volta sem cartão nenhum, um aviso
	pequeno no canto. O troco é o da vingança de sempre: o cartaz no portão, a foto no mural e a linha do próximo prêmio já levam até a casa dele.
	  NeighborNote.SetSnapshot(snapshot)   o State: Tomorrow.Raid = { { Id, Name } }, o mais novo primeiro
	  NeighborNote.Line(outra?)            -> ((parent, y, altura) -> ())?   quem desenha a linha (nil = nenhuma). `outra` = a da mala e do túnel: com as
	                                       duas na mesma volta a linha é desta, e a mala dá o aviso dela logo depois
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Locale = require(Shared:WaitForChild("Locale"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local NeighborNote = {}

local CARD_FIRST = 20 -- s de tela livre: se nenhum cartão veio até aqui, é o aviso pequeno que conta
local LONG = 14 -- nome mais comprido que isto é cortado na linha: no cartão pequeno do celular ele encolheria a letra até sumir

type Note = (Instance, number, number) -> ()

local raid: { { Id: number, Name: string } }? = nil
local told = false -- ela já sabe (nesta entrada)
local waiting = false

local function args(list: { { Id: number, Name: string } }): { [string]: any }
	return { name = list[1].Name, n = #list - 1 }
end

local function short(name: string): string
	local count = utf8.len(name)
	return if count and count > LONG then string.sub(name, 1, (utf8.offset(name, LONG) :: number) - 1) .. "…" else name
end

function NeighborNote.Line(other: (() -> Note?)?): Note?
	local list = raid
	if told or not list then
		return if other then other() else nil
	end
	told = true
	return function(parent: Instance, y: number, tall: number)
		local plate = PanelKit.Plate(parent, "RaidNote", UI.Colors.Danger, { Position = UDim2.fromOffset(0, y), Size = UDim2.new(1, 0, 0, tall), Radius = 16, ZIndex = 4 })
		local side = tall - 8
		PanelKit.Face(plate, list[1].Id, UDim2.new(0, 8, 0.5, -side / 2), side, 6, side / 2)
		local who = args(list)
		who.name = short(who.name)
		-- duas linhas curtas da mesma altura: no celular o cartão encolhe, e um nome comprido ainda tem de dar para ler
		local function line(name: string, text: string, top: number, props: { [string]: any })
			props.Name, props.Text, props.Parent = name, text, plate
			props.Position, props.Size = UDim2.new(0, side + 20, 0, tall * top), UDim2.new(1, -side - 30, 0, tall * 0.45)
			props.TextXAlignment, props.ZIndex = Enum.TextXAlignment.Left, 6
			UI.label(props)
		end
		line("What", Locale.T("NEIGHBOR_NOTE"), 0.05, { Font = UI.TitleFont, StrokeThickness = 3 })
		line("Who", Locale.T(if #list == 1 then "NEIGHBOR_NOTE_WHO" else "NEIGHBOR_NOTE_MORE", who), 0.5, { TextColor3 = UI.Colors.Paper, StrokeThickness = 2.5 })
	end
end

function NeighborNote.SetSnapshot(snapshot: any)
	local state = if type(snapshot) == "table" then snapshot.Tomorrow else nil
	local list = if type(state) == "table" then state.Raid else nil
	if told or type(list) ~= "table" or #list == 0 then
		return
	end
	raid = list
	if waiting then
		return
	end
	waiting = true
	ScreenTurn.Start()
	task.spawn(function()
		local calm = 0
		while not told and calm < CARD_FIRST do
			task.wait(1)
			calm += if ScreenTurn.Free() then 1 else 0
		end
		if not told then
			told = true
			local last = raid :: any -- (o State pode ter mudado enquanto ela esperava)
			PanelKit.Toast(if #last == 1 then "NEIGHBOR_BACK" else "NEIGHBOR_BACK_MORE", "bad", args(last))
		end
	end)
end

return NeighborNote
