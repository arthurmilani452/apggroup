#!/usr/bin/env python3
"""
Confere as telas e a cena do Banco Cofrão num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/cofrao_ui_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/cofrao_ui_check.py --script        # só escreve o script
    python3 avenida/tools/smoke/cofrao_ui_check.py --dump <a.json> # também grava a árvore das telas, para desenhar o estudo de composição

Os módulos são os de avenida/src: o CofraoScreen, o CofraoWorld e o CofraoGame (tela) ligados no Game/Cofrao (servidor), com o Banco montado pelo
gerador de agora e o Hud, a barra das armas e o botão de atacar em volta. Dublês: os jogadores (um corpo R15 ancorado), as teclas, os remotos, o
malote e a câmera do palco. Não exercitado: o dedo num botão, um celular de verdade, o som e a rede entre a tela e o servidor.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cofrao_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

CLIENT = ("Hud", "WeaponBar", "AttackInput", "CofraoScreen")
SERVER = ("Registry", "Models", "Cofrao")


def arvore():
    """O gravador da árvore das telas é o do screens_check."""
    text = screens_check.PRELUDE
    return "\n".join(['local TextService = game:GetService("TextService")', "local press: any = setmetatable({}, { __mode = \"k\" })", "local AssetIds = require(Shared.AssetIds)",
                      "for _, name in ICONS_WITHOUT_ID do AssetIds[name] = \"estudo://\" .. name end",
                      text[text.index("local images = {}"):text.index("local panels = playerGui.AvenidaPanels")]])


def client_source(name):
    remotes = 'ReplicatedStorage:WaitForChild("Remotes")'
    return screens_check.client_source(name).replace(remotes, "(_G.Tela.Remotes :: any)")


def build_script():
    players = 'game:GetService("Players")'
    server = [(n, t.replace(players, "(_G.Tela.Players :: any)")) for n, t in game_check.modules(game_check.GAME) if n in SERVER]
    names = screens_check.with_needs(CLIENT)
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(server),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in names]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local TREE = " + game_check.lua_inst(cofrao_check.bank_tree()),
        museum_check.HEAD, museum_check.build_node_source(), arvore(), BODY,
    ])


BODY = r"""
local function signal()
	local s = { list = {} }
	function s:Connect(fn)
		local key = {}
		s.list[key] = fn
		return { Disconnect = function() s.list[key] = nil end }
	end
	s.Once = s.Connect
	function s:Fire(...) for _, fn in table.clone(s.list) do fn(...) end end
	return s
end
local RealRun = game:GetService("RunService")
local place = Instance.new("Folder")
place.Name, place.Parent = "CofraoStage", Workspace
local all, byCharacter = {}, {}
local function person(id, name)
	local m = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	m.Name = name
	m.HumanoidRootPart.Anchored = true
	for k, v in { Stamina = 100, MaxStamina = 100, BaseWalkSpeed = 18.4 } do m:SetAttribute(k, v) end
	m.Parent = place
	local gui = Instance.new("Folder")
	gui.Name, gui.Parent = "Gui" .. name, game:GetService("StarterGui")
	local attributes, bag = Instance.new("Folder"), Instance.new("Folder")
	local p = {
		Character = m, UserId = id, Name = name, DisplayName = name, Parent = true, Gui = gui, Bag = bag, CharacterAdded = signal(), CharacterRemoving = signal(), ChildAdded = signal(),
		GetAttribute = function(_, k) return attributes:GetAttribute(k) end, SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
		GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
		WaitForChild = function(_, n) return if n == "Backpack" then bag else gui end, FindFirstChild = function(_, n) return if n == "Backpack" then bag else gui end,
		FindFirstChildOfClass = function(_, class) return if class == "Backpack" then bag else gui end,
	}
	byCharacter[m] = p
	table.insert(all, p)
	return p
end
local me, friend = person(11, "Eu"), person(22, "Amigo")
local beat, render, effect, event = signal(), signal(), signal(), signal()
local binds, keyKind = {}, Enum.UserInputType.Touch
local inputChanged = signal()
local asked = {}
local serverAsk = signal()
_G.Tela = {
	Players = {
		LocalPlayer = me, GetPlayers = function() return table.clone(all) end, PlayerAdded = signal(), PlayerRemoving = signal(),
		GetPlayerFromCharacter = function(_, m) return byCharacter[m] end,
		GetPlayerByUserId = function(_, id) for _, p in all do if p.UserId == id then return p end end return nil end,
	},
	GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end, GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		LastInputTypeChanged = inputChanged, GetFocusedTextBox = function() return nil end, GetLastInputType = function() return keyKind end, GetPropertyChangedSignal = function() return signal() end,
		GetImageForKeyCode = function() return "" end },
	RunService = { Heartbeat = beat, RenderStepped = render, PreRender = signal(), PreSimulation = signal(), IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindActionAtPriority = function(_, name, fn) binds[name] = fn end, BindAction = function(_, name, fn) binds[name] = fn end, UnbindAction = function(_, name) binds[name] = nil end },
	ProximityPromptService = { PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptShown = signal(), PromptHidden = signal() },
	StarterGui = { SetCoreGuiEnabled = function() end },
	Remotes = { WaitForChild = function(_, name)
		return {
			OnClientEvent = if name == "Effect" then effect elseif name == "Event" then event else signal(),
			FireServer = function(_, ...) if name == "Cofrao" then table.insert(asked, { ... }) serverAsk:Fire(me, ...) end end,
		}
	end },
}
local oldCamera = Workspace.CurrentCamera
local camera = Instance.new("Camera")
camera.Parent = place
Workspace.CurrentCamera = camera

local pump
local ok, err = xpcall(function()
	local Config = require(Shared.Config)
	local Locale = require(Shared.Locale)
	Locale.Set("pt")
	local C, L = Config.Cofrao, Config.CofraoLook
	buildNode(TREE, Workspace)
	local bank = Workspace.BigHeists.Cofrao
	local frame = bank.Frame.CFrame

	-- a tela do jogo em volta: os botões da lateral, o dinheiro e a velocidade, as armas, o fôlego e o botão de atacar
	local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
	local UIKit = require(Client.UIKit)
	local view = Vector2.new(812, 375)
	UIKit.viewport = function() return view end
	local realButton = UIKit.button
	UIKit.button = function(props, text, fn)
		local b, t = realButton(props, text, fn)
		press[b] = fn
		return b, t
	end
	require(Client.Skin).Enable()
	local input = _G.Tela.UserInputService
	local Hud = require(Client.Hud)
	local snapshot = { Wallet = 1284000, Vault = 96000, VaultCap = 2000000, Income = 32, House = 6, Fence = 5, Farm = 5, Treadmill = { Tier = 3, Level = 4, Bar = 10 }, Stamina = 4,
		Pistons = {}, Decoders = {}, Parts = 14, Blueprints = {}, Weapons = { Soco = 1, Chinelo = 1, TacoMadeira = 1, PeDeCabra = 1, TacoAluminio = 1 },
		Escape = { Smoke = 0, Banana = 0, Skate = false }, Security = 3, ProtectedUntil = 0, ShieldLeft = 0, Cooldowns = {}, Tutorial = 9, PlotIndex = 1 }
	me:SetAttribute("Tutorial", 9)
	for _, id in { "Chinelo", "TacoMadeira", "PeDeCabra", "TacoAluminio" } do
		local tool = Instance.new("Tool")
		tool.Name = id
		tool:SetAttribute("WeaponId", id)
		tool.Parent = me.Bag
	end
	local hudGui = nil
	local function spot(o)
		local scale = o:FindFirstChildOfClass("UIScale")
		local k = if scale then scale.Scale else 1
		local w, h = o.Size.X.Offset * k, o.Size.Y.Offset * k
		local x, y = o.Position.X.Scale * view.X + o.Position.X.Offset - o.AnchorPoint.X * w, o.Position.Y.Scale * view.Y + o.Position.Y.Offset - o.AnchorPoint.Y * h
		return { math.floor(x), math.floor(y), math.ceil(x + w), math.ceil(y + h) }
	end
	-- monta a tela do jogo no tamanho pedido (as armas e o ataque leem o tamanho ao nascer)
	local function screen(w, h, pc)
		view = Vector2.new(w, h)
		input.TouchEnabled, input.KeyboardEnabled = not pc, pc == true
		if hudGui then hudGui:Destroy() end
		for _, c in me.Gui:GetChildren() do if c.Name == "AvenidaClock" then c:Destroy() end end
		hudGui = Instance.new("ScreenGui")
		hudGui.Name, hudGui.Parent = "AvenidaHud", me.Gui
		Hud.Mount(hudGui)
		Hud.Update(snapshot)
		for _, name in { "WeaponBar", "AttackInput" } do
			local old = Client[name]
			local fresh = old:Clone()
			old.Parent, fresh.Parent = nil, Client
			require(fresh).Start(hudGui)
		end
		me.Character:SetAttribute("Stamina", 62)
		task.wait(0.2)
		Hud.Place()
	end
	out.shots, r.spots = {}, {}
	local function shot(name, gui, plate)
		local at = { w = view.X, h = view.Y }
		for _, o in { hudGui.Left, hudGui.Stats, hudGui.Stamina, hudGui.WeaponBar, hudGui:FindFirstChild("AttackButton") or false } :: { any } do
			if o and o.Visible then at[o.Name] = spot(o) end
		end
		if plate then at.plate = spot(plate) end
		r.spots[name] = at
		local tree = round(dump(hudGui))
		for _, c in round(dump(gui)).children do table.insert(tree.children, c) end
		out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = tree }
	end

	-- 1) a placa, em cada tamanho de tela
	local HudLayout = require(Shared.HudLayout)
	local Screen = require(Client.CofraoScreen)
	for _, v in { { "pc", 1280, 720, true }, { "celular", 812, 375 }, { "empe", 390, 844 } } do
		screen(v[2], v[3], v[4])
		local gui = Instance.new("ScreenGui")
		gui.Name, gui.Parent = "AvenidaCofrao", me.Gui
		local plate = Screen.Build(gui, function() end)
		local at = HudLayout.Of(Hud.Screen())
		plate.Place((at.Ledge or at.Breath.Y) - L.Plate.Gap * UIKit.currentScale())
		plate.Keys(if v[4] then "keyboard" else "touch")
		plate.Show("Drill")
		plate.Drill(13.4, 0.33, 0.3, 2, false)
		task.wait(0.4)
		shot("verde_" .. v[1], gui, plate.Views.Drill)
		plate.Drill(8.2, 0.59, 0.66, 2, false)
		task.wait(0.4)
		shot("fura_" .. v[1], gui, plate.Views.Drill)
		plate.Drill(9.1, 0.62, 1, 1, true)
		task.wait(0.4)
		shot("ferveu_" .. v[1], gui, plate.Views.Drill)
		plate.Show("Clock")
		plate.Clock(7.3, 12, 0b10100101)
		task.wait(0.4)
		shot("cofre_" .. v[1], gui, plate.Views.Clock)
		plate.Clock(2.4, 12, 0b10110111100101)
		task.wait(0.4)
		shot("pressa_" .. v[1], gui, plate.Views.Clock)
		plate.Show("Rest")
		plate.Rest(272)
		task.wait(0.4)
		shot("descansa_" .. v[1], gui, plate.Views.Rest)
		gui:Destroy()
	end
end, function(e) return tostring(e) .. " " .. debug.traceback() end)
r.err = if ok then false else tostring(err)
if pump then pump:Disconnect() end
if oldCamera then Workspace.CurrentCamera = oldCamera end
for _, p in all do p.Gui:Destroy() end
place:Destroy()
return answer_(out)
"""


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    row(not get("err"), f"as telas do Banco rodam inteiras sem erro {get('err') or ''}")
    noise = [m["text"][:220] for m in result.get("logs", []) if m["kind"] == "MessageError" or re.search(r"Cofrao|ClientCheck", m["text"])]
    row(not noise, f"nenhum erro nem aviso dos nossos módulos {noise[:4] if noise else ''}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    if len(script.encode()) > game_check.SIZE_LIMIT:
        print(f"FALHOU o script tem {len(script.encode())} bytes, acima de {game_check.SIZE_LIMIT}")
        return 1
    result = game_check.run_one("das telas do Banco", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
