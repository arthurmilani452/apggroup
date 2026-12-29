--[[
	RaidTip (ModuleScript em StarterPlayer > StarterPlayerScripts): de tempos em tempos, um aviso pequeno no canto lembra que dá para roubar a base dos outros:
	de quem é o cofre que mais vale a pena agora e quanto ele dá a esta pessoa (contas no Shared/RaidRules; números em Config.RaidTip). Nunca no tutorial, na
	fuga, com o malote, na corrida, com janela aberta ou no meio de uma cena, e só quando existe mesmo uma base que compense.
	  RaidTip.Update(state)   o State chegou
	  RaidTip.Start(quieto?)  uma vez. quieto() = a tela está livre? (sem ele, a vez do ScreenTurn)
]]

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local RaidRules = require(Shared:WaitForChild("RaidRules"))

local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))

local RaidTip = {}

local R = Config.RaidTip
local player = Players.LocalPlayer
local memory: RaidRules.Memory = {}
local state: any = nil

local function number(value: any): number
	return if type(value) == "number" and value == value then value else 0
end

local function bases(): { RaidRules.Base }
	local list = {}
	local folder = Workspace:FindFirstChild("Plots")
	for _, plot in if folder then folder:GetChildren() else {} do
		local id = number(plot:GetAttribute("Owner"))
		local owner = if id ~= 0 then Players:GetPlayerByUserId(id) else nil
		if owner and owner ~= player then
			local gang = player:GetAttribute("Gang")
			table.insert(list, {
				Index = number(plot:GetAttribute("Index")), Owner = id, Name = owner.DisplayName, Vault = number(plot:GetAttribute("Vault")),
				Level = LevelRules.Level({ Farm = plot:GetAttribute("BaseLevel") }),
				Until = math.max(number(plot:GetAttribute("ShieldUntil")), number(plot:GetAttribute("ProtectedUntil"))),
				Away = plot:GetAttribute("Away") == true, Flow = number(plot:GetAttribute("Flow")), Friend = gang ~= nil and owner:GetAttribute("Gang") == gang,
			})
		end
	end
	return list
end

local function calm(quiet: () -> boolean): boolean
	local character = player.Character
	return state ~= nil and number(state.Tutorial) > Config.Tutorial.Steps and character ~= nil and not PanelKit.IsOpen() and quiet()
		and player:GetAttribute("Chased") ~= true and player:GetAttribute("Racing") ~= true
		and number(character:GetAttribute("Carrying")) == 0 and character:GetAttribute("Knocked") ~= true
end

function RaidTip.Update(new: any)
	if type(new) == "table" then
		state = new
	end
end

-- um passo (a conferência chama com a hora dela). Devolve o que mostrou
function RaidTip.Step(now: number, quiet: () -> boolean): { Base: RaidRules.Base, Amount: number }?
	if not RaidRules.Due(memory, now, calm(quiet)) then
		return nil
	end
	local best = RaidRules.Best(bases(), LevelRules.Level(state), number(state.Income), Workspace:GetServerTimeNow(), memory)
	if not best then
		return nil -- ninguém vale a pena agora: olha de novo no próximo passo
	end
	memory.Last, memory.Who = now, best.Base.Owner
	PanelKit.Toast("RAID_TIP", "info", { name = best.Base.Name, amount = PanelKit.Money(best.Amount) })
	return best
end

function RaidTip.Start(quiet: (() -> boolean)?)
	task.spawn(function()
		while true do
			task.wait(R.Tick)
			local ok, err = pcall(RaidTip.Step, os.clock(), quiet or ScreenTurn.Free)
			if not ok then
				warn("[RaidTip]", err)
			end
		end
	end)
end

return RaidTip
