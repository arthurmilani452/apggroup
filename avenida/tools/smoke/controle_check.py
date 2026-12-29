#!/usr/bin/env python3
"""O jogo no controle e na TV, no servidor do Roblox (Luau Execution): as telas de verdade com um aparelho de mentira (console, tela de 1920 x 1080).

    python3 avenida/tools/smoke/controle_check.py

Confere: as peças do canto longe da beirada que a TV corta, o desenho do botão do controle no MENU, o gatilho da direita bate de mão vazia (e não
bate com uma janela aberta) e as janelas nascem com um botão escolhido. Não é um controle de verdade: isso só se confere com um aparelho na mão.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_check  # noqa: E402
import screens_check  # noqa: E402

BODY = r"""
local out, r = {}, {}
out.r = r
local ok, err = xpcall(function()
	local Hud, Attack, Menu, Kit, Layout = require(Client.Hud), require(Client.AttackInput), require(Client.MenuPanel), require(Client.PanelKit), require(Shared.HudLayout)
	local input, screen = _G.Tela.UserInputService, _G.Tela.GuiService
	view = Vector2.new(1920, 1080)
	input.TouchEnabled, input.GamepadEnabled, input.PreferredInput = false, true, Enum.PreferredInput.Gamepad
	input.GetLastInputType = function() return Enum.UserInputType.Gamepad1 end
	input.GetImageForKeyCode = function(_, key) return "estudo://" .. key.Name end
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	player.CharacterAdded = player.CharacterAdded or signal()
	Hud.Mount(hudGui)
	Hud.Place()
	task.wait(0.3)
	local cutX, cutY = view.X * Layout.Tv, view.Y * Layout.Tv
	local left, stats = hudGui.Left, hudGui.Stats
	r.left = left.Position.X.Offset >= cutX
	r.foot = view.Y - (stats.Position.Y.Offset + stats.Size.Y.Offset * UIKit.currentScale()) >= cutY - 0.5
	local key = left:FindFirstChild("Key", true)
	r.hint = key and key:IsA("ImageLabel") and key.Image
	-- o soco: o pedido que vai para o servidor
	local sent = {}
	_G.Tela.Remotes.WaitForChild = function(_, name) return { FireServer = function(_, weapon) table.insert(sent, name .. " " .. tostring(weapon)) end, OnClientEvent = signal() } end
	Attack.Start(hudGui)
	local function press_(code, processed) input.InputBegan:Fire({ KeyCode = code, UserInputType = Enum.UserInputType.Gamepad1, UserInputState = Enum.UserInputState.Begin }, processed) task.wait(1.2) return #sent end
	r.hit = { press_(Enum.KeyCode.ButtonR2, false), sent[1] }
	r.other = press_(Enum.KeyCode.ButtonR1, false)
	r.used = press_(Enum.KeyCode.ButtonR2, true)
	screen.SelectedObject = left
	r.open = press_(Enum.KeyCode.ButtonR2, false)
	screen.SelectedObject = nil
	r.again = press_(Enum.KeyCode.ButtonR2, false)
	-- a janela do MENU nasce com um botão escolhido, e o B fecha
	Menu.Toggle()
	task.wait(0.8)
	r.menu, r.chosen = Kit.IsOpen(), screen.SelectedObject ~= nil
	Kit.CloseCurrent()
	task.wait(0.5)
	r.closed = not Kit.IsOpen()
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
return HttpService:JSONEncode(out)
"""


def main():
    script = screens_check.build_script(BODY)
    old = "IsTenFootInterface = function() return false end"
    assert script.count(old) == 1, "o aparelho de mentira mudou de cara"
    script = script.replace(old, "IsTenFootInterface = function() return true end")
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do controle", script, "120s")
    if result is None:
        return 1
    r = result["r"]
    bad = 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        print(("ok     " if ok else "FALHOU ") + text)

    row(not r.get("err"), f"a tela rodou inteira ({r.get('err')})")
    row(r.get("left") is True and r.get("foot") is True, "os botões e o dinheiro ficam longe da beirada que a TV corta")
    row(r.get("hint") == "estudo://ButtonL2", f"o MENU mostra o desenho do botão que abre ({r.get('hint')})")
    row(r.get("hit") == [1, "Attack Soco"], f"o gatilho da direita dá o soco de mão vazia ({r.get('hit')})")
    row(r.get("other") == 1, "outro botão não bate")
    row(r.get("used") == 1, "o toque que uma tela já usou não bate")
    row(r.get("open") == 1, "com um botão da janela escolhido, o gatilho não bate")
    row(r.get("again") == 2, "fechou a janela, volta a bater")
    row(r.get("menu") is True and r.get("chosen") is True, "o MENU abre com um ladrilho já escolhido")
    row(r.get("closed") is True, "e fecha")
    print(f"\n{'tudo certo' if not bad else str(bad) + ' falharam'}")
    print(f"{10 - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
