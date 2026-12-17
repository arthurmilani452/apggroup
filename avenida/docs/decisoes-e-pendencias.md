# Decisões e pendências da construção (primeiro teste)

Registro das decisões tomadas durante a construção (onde o plano ou o GDD não diziam, ou se contradiziam) e dos pontos pequenos que ficaram para depois. Texto técnico, em inglês, copiado do registro de trabalho de 15 e 16/12/2026. Cada decisão diz quanto custa se estiver errada.

## Decisões

- Ruling R1: T2 writes Config.Shops[id].Drops as a list of {Kind="Decoder"|"Piston"|"Parts"|"Blueprint", Id, Chance, Count} (T3's format); Parts has Chance 1 — avoids a T3 rewrite — cost if wrong: small Config edit.
- Ruling R2: plot center radius 160 (Config.Map.PlotRadius), not 140: GDD §4 geometry overlaps at inner corners; 160 leaves ~6.5 studs; plot 60 wide (tangent, front faces plaza) x 70 deep (radial); T6 test asserts 160 ± 0.5 — cost if wrong: one Config number.
- Ruling R3: shop register at x = 45 + Start (Start measured from the plaza edge, GDD 7.1), beside the road (|z| > 18) — cost if wrong: positions shift ≤45 studs.
- Ruling R4: modules call later systems through Registry with a nil guard (e.g. `local inv = Registry.Invasion; if inv and inv.VaultLocked(p) then ...`) so earlier tasks run without them — cost: none.
- Ruling R5: Combat.DamageGuard lowers the guard's Health attribute and calls Registry.Guards.OnHit(model, attacker) if present (Guards owns guard knockout). Gate parts carry attribute GatePlot=<index>; Combat calls Registry.Invasion.DamageGate(plotIndex, amount, attacker) if present — cost if wrong: rename.
- Task 3: Ruling: plan-mandated ±1.5pp frequency band is 5-12 sigma wide and can't catch a wrong Config chance — tighten to ~4.5 sigma (±0.8pp at 25%, ±0.6pp at 10%, ±0.5pp at 5%, ±0.4pp at 3%) with the fixed seed — cost if wrong: none (deterministic seed).
- Task 4: Ruling (carry into Task 13): security-0 bases — TrySteal checks s.Open, which Tick only sets when security > 0. Task 13's server, before TrySteal at a security-0 plot with s.Open false, starts a virtual opening (s.Open = true, s.OpenUntil = now + OpenFor, s.Removed = 0) so theft works and the close tick grants ProtectAfterSteal — keeps the pure module's API — cost if wrong: one helper later.
- Ruling R6 (Tasks 8+): every ProximityPrompt carries attributes `For` = "Owner" | "Invader" | "All" (and `PlotIndex` when tied to a plot) plus `ActionKey`/`ObjectKey` (Strings keys); server sets a PT fallback ActionText; the client (Task 10) localizes the text and hides prompts not meant for the local player. Server still re-checks on Triggered — cost if wrong: client filter tweak.
- Ruling R7: character attribute `BaseWalkSpeed` = Formulas.WalkSpeed(Speed), set on spawn (Main) and on Speed purchase (Economy); Humanoid.WalkSpeed = BaseWalkSpeed × (Carrying > 0 and Config.Carry.SpeedMult or 1). Economy applies it when not carrying; Task 9 Carry applies/restores — cost: none.
- Ruling R8: the vault accumulates fractional money; displays and attributes floor it; Collect moves floor(Vault) to Wallet and keeps the fraction — cost: none.
- Ruling R9 (Task 9+): systems may expose `OnPlayerRemoving(player)`; Main calls each (pcall, SYSTEMS order) at the start of onPlayerRemoving, before Data.Save and Plots.Release — deterministic leave cleanup (drop malote, free register, cancel decoders, owner-fled split) — cost: none.
- Ruling R10 (Task 10+): the server never toggles ProximityPrompt.Enabled after creating a prompt (replication would fight the client filter). Busy registers use attribute `HeldBy` (UserId or 0) on the Register part; the client filter hides a prompt whose parent has HeldBy ≠ 0 and ≠ the local user, prompts For="Owner" unless the plot Owner is the local user, For="Invader" when it is, and shop prompts while the snapshot Cooldowns says closed. The server re-checks everything on HoldBegan/Triggered — cost: none.
- Ruling R11: until Task 16's title screen, ClientMain fires Remotes.TitleDone right after it loads so the server spawns the character immediately — cost: none (Task 16 replaces it).
- Ruling R12 (Task 11): knockback on player characters is applied by the victim's own client (Event "Knockback" {velocity}) because players own their character physics; guards (server-owned) get velocity on the server. Weapon swing visuals run on the attacker's client (tween) when Config.Animations ids are empty — cost: none.
- Ruling R13: user asked (16/12) for a dedicated map-beauty section → plan Task 20 added (commit b08168b); execution order: Task 11 → Task 20 → Task 12..18 (Task 19 waits for the owner answer). Concept art references in avenida/art/concept/.
- Ruling R14 (Task 13): live play time = Data.PlayTime + (os.time() − profile.SessionMark) via a new `Data.PlayTimeNow(player)`; the newbie shield protects the VICTIM's base (GDD 6.3), written to profile ShieldUntil (approx os.time()+left) for the sign; post-theft protection blocks gate damage and decoders (GDD 6.2 step 6) and is written to profile ProtectedUntil. Gate/door open state lives in Invasion per plot and is re-applied after Plots.Rebuild via a nil-guarded `Registry.Invasion.ApplyVisuals(plotIndex)` hook (same pattern as Economy.AttachPrompts) — cost: none.
- Task 13: implementer ad764a7994beaafda DONE_WITH_CONCERNS dfbfac9 — Invasion.luau 985 lines; extras: server hold-duration check, security-0 virtual opening starts at vault hold (grief: can lock a sec-0 vault 25 s repeatedly — Ruling: accepted for the test, sec-0 is early game and the owner gets the alarm; revisit after playtest), eject players left inside when the door closes, freeze plot during the leaving owner's final save, open gates skip melee, Config.Invasion.StudioShield; vault prompt works through walls; owner leaving between theft and close saves no protection.
- Task 13: review 1 → 1 Important (I-1: hold-begin on a security-0 vault locks it 25 s repeatably with no theft). Ruling (supersedes my earlier acceptance): fix with (a)+(b) — the hold-begin virtual opening lasts only StealHold + margin, extends to OpenFor on a successful theft, and closes on HoldEnded with no theft (no protection, alarm cleared if nothing else is active) — cost if wrong: small.
- Ruling R15 (Task 16): the server mirrors Data.Tutorial into the player attribute `Tutorial` at load and on every advance (replicates before the first State), so the title screen can pick the long or short flight before TitleDone; R11's immediate TitleDone is replaced by JOGAR/PULAR, with a safety: if the title module errors or 20 s pass, fire TitleDone anyway — cost: none.
- Ruling R16 (Task 17): Analytics.Log keeps the plan signature (player, eventName, value?, fields?) with fields {[string]=string} mapped to Enum.AnalyticsCustomFieldKeys.CustomField01..03; existing callers (Carry passes a table as 3rd arg; Invasion via hook) are updated to the signature in Task 17 — cost: none.
- Ruling R17: treat "Killer Club Studios" as the voice transcription of Critter Club Studios and upload to group 869887016; state it to the user so they can correct — cost if wrong: assets land in the user's other group (can be archived and re-uploaded).
- Ruling R18: keep wood (1) and chain-link (2) fences see-through for shots/melee LOS and brick (3) + gate solid — matches what players see (rails/mesh with gaps) and makes the brick wall the cover upgrade in the progression — pin it with a spec and a comment — cost if wrong: one-line canSeeThrough change.
- Ruling: one fix wave covers C1, I1, I2, M1–M7 and the two fix-before-playtest triage items — they're all small and land before the first Studio playtest — cost if wrong: a few extra lines.

## Pendências pequenas (ficaram para depois do primeiro teste)

- Task 2: minor (deferred): StarCost no input guards (unknown id / toStar<1 / >MaxTest)
- Task 2: minor (deferred): UpgradeCost low-bound inconsistency (House 1 → 0, Fence 0 → nil) and non-integer levels
- Task 2: minor (deferred): OfflineVault may return fractional money (income unrounded)
- Task 2: minor (deferred): Security loops count times per piston — huge corrupt count stalls; cap at slots
- Task 2: minor (deferred): VaultCap test tautological (pin 123696); no StealAmount MinVault boundary test; config_spec pins no GDD values
- Task 2: minor (deferred): invented values unmarked (Pasteleiro guard stats, Fence heights lvl3-5, zone 6-8 colors/light)
- Task 2: minor (deferred): Config display names without accents (Mansao, Muro Eletrico, Vulcao)
- Task 3: minor (deferred): untested chances (Pastelaria Comum, Joalheria Pistola blueprint, Quiosque, Raro); no test for shop without Drops; no type annotations; owned not validated (callers must pass Weapons and Blueprints); Chance(1) spends a draw for Parts.
- Task 3: minor (deferred): drops_spec.luau:11 comment says ~4-5 sigma; real margin ~2.6-3.3 sigma
- Task 4: minor (deferred): Open bool duplicates OpenUntil (consistent via Tick); untested: PickDecoder with disabled Lendario, closed clears Working, OwnerLeft after close; PickDecoder ties depend on pairs order.
- Task 5: minor (deferred): PurchaseRules level kinds — Validate defaults nil level to 0 but Apply `+= 1` errors on nil; Weapon with Price nil would error (latent, all weapons priced); purchase_spec one-line `;` style (plan-sanctioned)
- Task 6: minor (deferred): JunkShop title SurfaceGui faces away from customers (ry=0 → 180)
- Task 6: minor (deferred): BarrierPost/BarrierSign float 0.2-0.25 stud off the barrier
- Task 6: minor (deferred): duplicated _sign vs text_board, FONT/FACE consts in two files, EDGE name clash (24 vs 260), plaza lamp loop re-implements lamp(), `cz - side*0.0` leftover
- Task 6: minor (deferred): GUARDS test map not synced with Config.Guards keys; plot Bounds CanTouch/CanQuery not asserted
- Task 6: minor (deferred): 0.1-stud seam WestFloor/zone-1 floor; zone-5 hill (~10.7 high, ~8 studs from 14-stud barrier) may allow jumping the barrier — check in Studio
- Task 7: minor (deferred): numeric literals in PlotBuilder (dial, window factor, door/piston offsets, farm offsets) and 0.1 s poll in Main; material() fallback can't catch invalid Enum names; groupName duplicated + group kinds hard-coded; missing Workspace.Plots → everyone kicked SERVER_FULL; Floor2 unreachable, pistons/door overlap wall 0.1, stakes overlap fence; Config.Player.WalkSpeed/MaxHealth unused
- Task 8: minor (deferred): Buy type check before RateLimit (swap); Push after leave recreates pushState entry; sendNow/Snapshot in task.delay without pcall; Unlocked fires per matching shop
- Task 9: minor (deferred): deliver() Tutorial/Analytics hooks not pcall'd (could skip Push); failed pickup always says ALREADY_CARRYING; returned invasion malote lost silently when victim vault full; carrySpeed fallback compounds if BaseWalkSpeed missing; MALOTE_DELIVERED string unused; carry loop overwrites WalkSpeed every 0.15 s (conflicts with any later speed system); groundPosition raycast may hit invisible CanQuery parts
- Task 10: minor (deferred): re-press during 0.6 s grace window gives a dead hold; no feedback for carrying/knocked HoldBegan; server sets PT prompt text (flash); drop toasts can evict "+$" toast (Max 4); cooldowns in memory only; watchPlot never disconnects; Hud.OnBase and Siren handlers pending (Tasks 14/15)
- Task 10: minor (deferred): module-level requires in ClientMain still run before TitleDone; hudReady false if PromptFilter.Start throws (HUD frozen); TitleDone handler Push not pcall'd; State listener Update not pcall'd
- Task 11: minor (deferred): spendAmmo before aim validation; Hit_ name uses nonexistent HitFx (Task 15 must handle Hit_<weaponId>); knocked mid-air anchored 3 s; Backpack race on CharacterAdded; regen loop no pcall; gate LOS end point; Pistola Ammo no HUD
- Task 11: minor (deferred): castSolid 6th see-through part not added to filter before the final cast (fails closed); Combat.luau over 600 lines
- Task 20: minor (deferred): render.mjs requires playwright but package.json lists only three (README prerequisite); README hardcodes /home/user/apggroup; paths test doesn't cover plaza interior / shop doors / guard posts; test_decor_flags covers Map only; wedge orientation unverified in Studio; render.mjs traversal guard no-op; spawn pad dominates praca view
- Task 12: minor (deferred): false "stuck" jump at the start of patrol legs/chase restarts (reset lastPos/lastMoveAt when not moving); patrol-return one-tick stall; guard attack without LOS; camera Lens parts not re-aimed and may clip rays; leash-edge Chasing flicker; laserHit global; Guards.luau 808 lines (cameras/lasers could split)
- Task 13: minor (deferred): vault prompt reachable through the back/side wall (could require root inside the house footprint); eject+lag may drop the bag (money returns to victim); Decoder stop effect over unreliable remote (client must time out by seconds); no refund for decoders cancelled on open; ownerFled pays everyone on the plot; Combat reads gate Open attribute implicitly; Studio: Porta model CanCollide, PromptButtonHoldBegan/Ended on server; Invasion.luau 985 lines
- Task 13: minor (deferred): residual sec-0 grief — release at ≥80% of hold keeps a ~4 s lock per press (option (c) per-player cooldown would close it); door-invasion alarm now ends exactly at close/reset (raiseAlarm no longer extends alarmUntil); Invasion.luau 1070 lines
- Task 14: minor (deferred): single pendingOpen slot; LOADING toasts stack; shop deferred open may flash when far
- Task 15: minor (deferred): danger stars as * and - (use ★ like JunkShop); unreliable CameraSpot/Laser off may leave stale visuals (no timeout); guard Dizzy 3 s vs 20 s down; late joiners miss BagGlow/Siren; BagGlow races Carrying attribute; alarm pulse tween residue; Decoder half-ring untested; ClockTime tween path; FX.luau 753 lines
- Task 15: minor (deferred): Alarm.luau header comment still says "a sua base"
- Task 16: minor (deferred): runCinema sets cinemaActive before setup outside pcall (could disable cutscenes for the session); title re-enables every hidden ScreenGui and hides TouchGui; pill pop may be skipped; UI arrow bars fixed px; slow DataStore → short flight for new players
- Task 17: minor (deferred): invasao_fim undercounts lost when the last carrier left / dropped by first carrier; Studio testing consumes persisted first-flags; first-heist seconds include title/tutorial time; float noise in 0.1 rounding (duplicated in Invasion)
- Task 18: minor (deferred): MeshPart not valid for Malote/guards; list PistaoAco/PistaoBlindado too; "Places > Server Size" menu path unverified; STUDIO-CHECKLIST stub; animation ownership fact unsourced in spec
- Task 19: minor (deferred): Models loader would LoadAsset sequentially at startup once ids exist (spawn per model / bounded wait); models_spec covers pure helpers only + hardcoded sizes; no Decal→Image resolver
- Task 21: minor (deferred): engine check probes centres not margin edges; Mud shared by pond beds and zone 8 (one global color); part budget 5181/5250 tight; Studio edit mode shows FallbackGround not terrain
- Task 22: minor (deferred): retracted rod tip pokes 0.39 out of the barrel; Sign anchor value untested; Sobrado 2nd floor/balcony unreachable shell; brick-fence pillars non-colliding decor; Blender Pistao models must be authored lying down
- Task 23: minor (deferred): AgentHeight 5 vs Joalheria 5.67; pose thresholds no hysteresis; Models3D override without Animator slides; skin order depends on spawn order
- Task 25: minor (deferred): Map/Spawn height changed (unused by code); cars skip ±6% variation; palm trunk 9 studs from barrier; cars make zone-1 roofs reachable; mobile perf unmeasured (65 SurfaceGuis, 2762 shadow casters); engine checks ran on the old published map

## Revisão final

- Final review (opus) → With fixes: C1 Config.Alarm defined twice (Duration nil → shop alarm throws: no siren/guards chase/cameras/pasteleiro, tutorial step 3 skipped, primeiro_assalto never logged, laser loop dies); I1 gate bypass via Bounds strip (ExitPlot when pressed against gate); I2 config_spec pins nothing + no used-keys strings spec (SOON missing); M1 TextKey signs never localized; M2 join path not pcall'd; M3 tutorial 2→3 on RegisterStarted (should be RegisterDone); M4 prompts without server distance check (Shops HoldBegan, Carry pickup, Economy Collect); M5 literals (Combat 8, Economy 4, Carry 4); M6 Data shallow clone in UpdateAsync; M7 money in toasts unformatted. Triage: fix-before-playtest = config_spec pins (T2) and T14 tap targets; everything else ok to defer.
- Final fix wave: implementer (opus), base 02f3aac
- Final fix wave: a2fbdee9c4db57abe done 02f3aac..ca5bbd9 (4 commits) — notes: Skip/JOGAR/ATACAR carry two UIScales (pre-existing); Plots loops not pcall'd
- Final fix wave re-review: all addressed, no new Critical/Important (minor: two UIScales on Skip/JOGAR/ATACAR → touch area not enlarged there; TouchArea may overlap neighbours; Carry distance from model pivot)
- Revisão final da fase 2 (opus) → com correções: ATACAR ficava com ~77 x 42 pt no celular (autoScale; agora Config.UI.Attack.ScaleMul e Config.UI.Scale.SkipMul), salva-vidas do Quiosque nascia dentro da cadeira (posto movido para a frente dela), dono que sai depois de um roubo e antes da porta fechar perdia a proteção de 3 min, LEIA-ME desatualizado (itens 13, 24, 26, 28, 30, 32), este documento sem R17/R18 e sem as pendências da fase 2, caixas do muro de tijolo virariam passa-tiro com um modelo Cerca3 (Config.Combat.WallModelAlpha) e a câmera da revelação de loja mostrava os fundos das lojas do lado +z (agora mira o caixa, pelo lado da pista).
- Revisão final da fase 2: comprar Farm reconstrói a base inteira (adiado para depois do primeiro teste) — custo se errado: poucas linhas em Plots/PlotBuilder.

## Caça aos bugs (Task 24, 16/12/2026)

Cada pendência pequena acima (Tasks 2 a 23 e a revisão final) foi olhada: o que pode afetar o jogador (comportamento errado, travar, aviso que não aparece, dinheiro perdido, brecha, defeito visual que se nota, desempenho) foi corrigido; estilo, nomes, testes e documentação ficaram, menos o que era trivial. A tabela completa (item → corrigido / ficou, e o porquê) está no relatório da tarefa: `.superpowers/sdd/2026-12-15-avenida-primeiro-teste/task-24-report.md`.

- Ruling R19: a decoder still working when the door opens (opened by other invaders' points) is refunded to its owner (DECODER_REFUND): it removed nothing; losing a decoder stays reserved for walking away / being knocked (GDD 6.2) — cost if wrong: one call in Invasion.stepPlot.
- Ruling R20: shop reopen cooldowns are kept per UserId for the server's lifetime (leaving and rejoining the same server no longer reopens a shop); expired entries are pruned on leave — cost if wrong: one table key.
- Ruling R21: a returned invasion malote that does not fit in the victim's vault (the vault never exceeds VaultCap, GDD 5.3) goes to the victim's wallet with the MALOTE_RETURNED_WALLET notice — cost if wrong: one branch in Carry.returnToVictim.
- Ruling R22: the title screen hides only the game's own ScreenGuis (name prefix Config.Cutscenes.Title.OwnGuiPrefix = "Avenida") and restores only those; Roblox's own guis (TouchGui of the mobile thumbstick, chat) are left to their owners — cost if wrong: a prefix.
- Ruling R23: UIKit keeps ONE UIScale per GuiObject: Scale = Base (screen autoScale) × factors ("spring", "pop", "pulse", each a NumberValue tweened by TweenService) — fixes Skip/JOGAR/ATACAR/buy buttons whose second UIScale was ignored — cost if wrong: UIKit only.
- Engine smoke test: `avenida/tools/smoke/game_check.py` runs the real ModuleScripts (ModuleScript.Source can be set in a Luau Execution session) on the published place: every Init, remotes, guards, terrain, map names, PlotBuilder on every plot, a fake player's join/buy/leave, guard knockout/recovery, shop alarm, lasers, a mid-air knockout settling to the ground, and the pure specs inside Roblox. (em 17/12/2026, com a fase 3 parte A: 209 ok, 0 falharam, Output limpo, incluindo a linha "trocas"); the camera lens now follows the camera re-aimed at the register.

## Fase 3, parte A: mapa em 3D (16 e 17/12/2026)

Decisões tomadas durante a parte A (o mapa em 3D). Cada uma começa com "O que muda para você" e traz embaixo o detalhe técnico (para quem programa) e quanto custa se estiver errada. As entradas "R-A" do registro de trabalho viraram R24 em diante.

- **Decisão R24: Carros do tamanho dos blocos.** O que muda para você: os carros 3D ficam do mesmo tamanho dos carros quadrados que eles trocam.
  - Detalhe técnico: Era R-A1: o carro do Blender é desenhado no tamanho do bloco (escala s, não s/1,15). Custo se errada: carros 15% fora do tamanho (o teste de encaixe ainda passa).
- **Decisão R25: Conferências do chão e dos pedestres.** O que muda para você: nada muda no jogo; só as conferências automáticas ficaram mais completas.
  - Detalhe técnico: Era R-A2 e R-A3: o `game_check` ganhou a linha dos pedestres; o xadrez do chão não ganhou linha nova porque o pytest já fixa que a camada não colide nem entra em consulta (o `terrain_check` pegaria uma que colidisse). Custo se errada: nenhum.
- **Decisão R26: Modelos antigos reenviados.** O que muda para você: as armas, o cofre, o malote e os pistões continuam iguais, só viraram do jeito certo.
  - Detalhe técnico: Era R-A5: o Roblox gira todo FBX 180 graus em Y ao importar (medido). Os modelos do mapa já saem pré-girados do Blender e os 15 da fase 2 foram reexportados e enviados de novo (Task 3b). Custo se errada: uma rodada de envio.
- **Decisão R27: Colisão do cacto.** O que muda para você: você bate no cacto só no caule, sem prender na ponta.
  - Detalhe técnico: Era R-A6: o cacto colide com Ø 1,6 vezes a escala; os outros troncos, Ø 1,3 vezes a escala. Custo se errada: a colisão do cacto fica um pouco larga.
- **Decisão R28: Lojas maiores, mesmo alcance de jogo.** O que muda para você: as lojas ficam bem maiores, mas câmeras, lasers, seguranças e o prompt do caixa funcionam como antes.
  - Detalhe técnico: Era R-A7: câmeras com alcance 40 a 15, 30 e 45 de fundo, ponto de alcance 28, perseguição 40, coleira 60, patrulha 8; tudo continua cobrindo a loja de 54 de fundo. Custo se errada: uma rodada de ajuste fino.
- **Decisão R29: Arco da entrada, mesas do deserto e árvores longe viram modelo.** O que muda para você: o arco da entrada, as mesas do deserto (as formações de pedra de topo plano) e as árvores do horizonte ficam redondos como o resto.
  - Detalhe técnico: Eram R-A8, R-A9 e R-A13: viram âncoras também; no ponto de ônibus e na banca a Hitbox cobre só o que é sólido no chão (a cobertura acima de 3 studs passa da Hitbox, como no bloco de antes). Custo se errada: um modelo um pouco maior que a colisão em alguns pontos.
- **Decisão R30: Cor própria em cada carro e lixeira.** O que muda para você: cada carro sai com uma cor diferente e as lixeiras e postes têm a cor da zona.
  - Detalhe técnico: Era R-A10: a cor por âncora (`Color_<Rótulo>`) foi para o `Swaps` na Task 8. Custo se errada: nenhum.
- **Decisão R31: Plantas das lojas em tamanho final.** O que muda para você: nada muda para você; a loja de 1,5 vez já vem com o tamanho final.
  - Detalhe técnico: Era R-A11: as plantas dos interiores usam studs finais (loja 66 x 54 x 14, caixa a 21, lasers a 21, 28,5, 36 e 43,5, largura 45, porta dos fundos a 18), porque o script do Blender precisa de medida real. Custo se errada: refazer um arquivo.
- **Decisão R32: Limite de peso do mapa para o celular.** O que muda para você: o mapa pode ter muitos detalhes em 3D, e o teste no seu celular, depois de publicar, é quem diz se pesou; se pesar, a saída é "Gráficos baixos" ou tirar detalhe de uma zona.
  - Detalhe técnico: Eram R-A12, R-A14 e R-A16 a R-A16d: a soma ingênua de triângulos superestima o que o celular desenha de uma vez (o Roblox reaproveita a malha, corta o que está fora da tela e reduz peças longe). Valem hoje: por vista (modelos a até 300 studs do centro de cada zona, mais as bases no pior caso) até 600.000; mapa todo dentro das paredes até 1.200.000; malhas únicas até 400.000; horizonte fora das paredes até 250.000; modelos com `RenderFidelity` automático. Custo se errada: taxa de quadros no celular.
- **Decisão R33: Esferas viradas do avesso.** O que muda para você: bolinhas, flores e lâmpadas deixam de aparecer ocas.
  - Detalhe técnico: Era R-A15: as formas esfera e blob do `lowpoly` podiam sair com a face para dentro (o Roblox desenha oco); a Task 12b consertou, pôs um teste de normais para fora em todo modelo e reenviou os afetados com os mesmos IDs. Custo se errada: modelos ocos.
- **Decisão R34: Tamanho das lojas.** O que muda para você: as lojas crescem o máximo que cabe na zona (pelo menos 1,3 vez); o Quiosque cresce só ao longo da avenida, para o mar de trás ficar como está.
  - Detalhe técnico: Pastelaria, Posto e outras ficaram em 4/3 (a regra da spec é "o maior que couber, no mínimo 1,3"; 1,5 pediria mover lojas). Quiosque: piso 88 x 54, paredes 18, porta 16, três áreas, interior ainda em escala 1 até a Task 18. Custo se errada: o dono quer maior, então mover as lojas para o meio das zonas.
- **Decisão R35: Mapa sorteado zona por zona.** O que muda para você: se uma zona mudar, as outras não mudam de lugar; o mapa fica um pouco diferente da versão 8 (as fotos foram refeitas).
  - Detalhe técnico: A semente do sorteio é uma por zona, mas completa (bordas, horizonte, terrenos e tudo depois do laço das zonas), com teste de que um sorteio a mais numa zona não mexe em outra nem nas bases. Custo se errada: o mapa muda de novo em relação à versão 8.
- **Decisão R36: Rede de vôlei e ordem da praia.** O que muda para você: a praia ganha duas redes de vôlei (você aprovou) e as torres e cabanas têm prioridade de lugar sobre palmeiras e guarda-sóis.
  - Detalhe técnico: As redes são postes novos e sólidos; a ordem da praia fica como está. Custo se errada: uma linha para tirar a rede (`volley_spot` em `biome_praia`) ou um conflito de mesclagem.
- **Decisão R37: Sem tufo de grama.** O que muda para você: não há grama animada nem tufos de grama alta, porque você pediu "tira a grama".
  - Detalhe técnico: A grama animada do terreno saiu na versão 8 e os tufos da lista da rua (A.9, item 8) saíram do plano. Custo se errada: pôr os tufos de volta na Task 32.
- **Decisão R38: Duas frentes de trabalho.** O que muda para você: o trabalho andou mais rápido, como você pediu ("liga duas frentes"); nada muda no jogo.
  - Detalhe técnico: 17/12: uma frente para o jogo (Luau, na cópia principal) e outra para o Blender (worktree à parte, branch local `trilha-blender`, mesclada na principal pelo controle depois de cada revisão limpa, com o lugar reconstruído e os testes rodados de novo; conflitos de `models.json`, `Config.Models` e arquivos de teste resolvidos por união, com o `resolve_merge.py`). Custo se errada: conflito de mesclagem.
- **Decisão R39: Tarefas trocadas de frente.** O que muda para você: nada muda para você; só a ordem em que as coisas ficaram prontas.
  - Detalhe técnico: Pedestres, Céu, Clima, Bichinhos e Obras ficaram com a frente do jogo (muito Luau); a do Blender manteve Tirolesa, Mar, Rua com detalhe e o resto. Custo se errada: um conflito a mais em `models.json` ou `Config.Models`.
- **Decisão R40: Céu: lados das imagens.** O que muda para você: o céu pode aparecer com um lado trocado; se acontecer, me diga que eu inverto sem refazer a arte.
  - Detalhe técnico: Usa a orientação de faces da documentação do Roblox (Ft -Z, Bk +Z, Rt +X, Lf -X, Up +Y, Dn -Y), aceita sem poder ver (a Open Cloud não renderiza); as faces são degradês suaves, então erro só deixaria emendas. Custo se errada: trocar linhas de `AssetIds`. Conferir no jogo depois de publicar.
- **Decisão R41: Luz, céu e clima até as paredes dos lados.** O que muda para você: a luz, o céu, o clima e os pedestres da zona valem até as paredes dos lados, e não voltam para a praça quando você sai da faixa do meio (o trampolim, o campo e o parquinho ficam nessas laterais).
  - Detalhe técnico: As caixas das zonas (os fantasmas de luz, clima e céu) eram mais estreitas (±120) que o terreno jogável (±260); tudo além de |z| 120 valia como praça. Foram alargadas até as paredes dos lados, com teste de que nunca cobrem a praça nem um terreno. Custo se errada: uma constante do gerador.
- **Decisão R42: Espuma do mar sempre visível.** O que muda para você: a espuma na beira da praia aparece de verdade, como uma faixa branca com renda de bolhas por cima.
  - Detalhe técnico: A faixa `Espuma` é uma peça branca visível (Transparency perto de 0,6, animada entre 0,55 e 0,70) com a Texture de renda por cima, porque não dá para ter certeza de que o Roblox mostra textura em peça invisível; a faixa visível aparece sob qualquer das duas regras. Custo se errada: a espuma fica um pouco mais branca que o desenho.
- **Decisão R43: Semáforos da mesma faixa de pedestre.** O que muda para você: os dois semáforos de uma faixa de pedestre trocam de cor juntos, e os carros dos dois lados param ao mesmo tempo.
  - Detalhe técnico: O plano dizia fase oposta, o que estava errado para uma faixa no meio do quarteirão (as duas luzes viradas para os carros fecham o trânsito juntas). Custo se errada: um valor de atributo.
- **Decisão R44: Centro Financeiro sem clima.** O que muda para você: nenhum efeito de clima no Centro Financeiro (só Bairro, Deserto, Montanha e Vulcão têm).
  - Detalhe técnico: A lista da spec não o cita. Custo se errada: barato de pôr depois.
- **Decisão R45: Bichinhos mais redondos.** O que muda para você: o cachorro, o gato, o pombo e o caranguejo ficam mais redondos, menos quadrados, como você pediu.
  - Detalhe técnico: Os bichinhos (Task 35) foram pela frente do jogo, porque o `Critters.luau` se liga aos pedestres. O limite de triângulos deles subiu de 600 para 1.500 (o mesmo de rua e placa) na Task 35b, com os mesmos IDs (atualização). Custo se errada: folga do limite por vista (cerca de 24.000 triângulos a mais na vista da praça).
- **Decisão R46: As folhas de fotos são os "PDFs".** O que muda para você: as folhas de fotos e o álbum em PDF ficam bonitos: capa, título, destaque e sem texto de câmera por cima das fotos.
  - Detalhe técnico: O dono confirmou em 17/12 ("Sim, as fotos"). Texto de câmera só no modo `--debug`; layout novo; `album_fase3.pdf` com capa e sete páginas. Custo se errada: refazer o layout.
- **Decisão R47: Divisa de zona no chão (o que estava errado na conferência).** O que muda para você: nada muda no jogo: o chão já estava certo; era a régua da conferência que estava apertada demais.
  - Detalhe técnico: O `terrain_check` dizia "divisa x=245: a areia começa em 242 / 246" e acusava falha. O plano põe o bloco da Praia na grade de voxels de 4 studs (245 vira 244) e o motor pinta voxels inteiros, então o material muda até meio voxel (2 studs) para cada lado da grade, e para qual lado depende da linha (areia a partir de 242 em z=40 e z=64, de 246 em z=-44 e z=-68). A régua antiga aceitava só 1,5 stud ao redor de 245. Agora `seam_ok` compara com a grade (x arredondado ao voxel) e aceita meio voxel; o teste `test_terrain_seam_tolerance_is_half_a_voxel` fixa as medidas reais. O gerador de terreno não mudou. Custo se errada: uma régua mais frouxa que pode esconder uma divisa fora da grade.
- **Decisão R48: Placa do dono flutuando, sem postes.** O que muda para você: a placa de neon com o seu nome flutua sobre a base, sem postes: nada atrapalha a vista nem os tiros.
  - Detalhe técnico: Task 27: os postes da placa tinham 28 studs, pretos e sólidos, e um deles cortava a janela do Sobrado. Foram tirados; a moldura de neon flutua na altura da placa, atrás do cartão do dono, sem colidir, sem poluir a vista nem bloquear tiros. Custo se errada: o dono quer os postes de volta, então pôr postes curtos e finos. As linhas brancas nas bordas do terreno ficaram.
- **Decisão R49: Conferência "trocas" no teste ao vivo.** O que muda para você: uma conferência automática garante que todo objeto com modelo 3D foi trocado e que você não atravessa o que vê.
  - Detalhe técnico: Task 36: o `game_check` ganhou a linha "trocas". FALHA quando: o lugar publicado não tem nenhuma âncora; um modelo com ID em `Config.Models` usado por uma âncora não chegou em `Models3D` (o `Models.Init` quebrou); uma âncora com modelo enviado não foi trocada (`Swapped`); um clone do modelo colide ou entra em consulta, ou uma peça em blocos colide fora da `Hitbox` (a casca em blocos das lojas colide quase invisível, de propósito, e não conta); uma âncora trocada de uma família que colide (todas as âncoras do nome têm Hitbox no `.rbxlx` gerado agora, 68 nomes; cones e cavaletes não colidiam e não entram) perdeu a Hitbox; ou o `.rbxlx` não deu família nenhuma. Só INFORMA as âncoras sem ID em `Config.Models` (ficam em blocos de propósito). Custo se errada: uma linha de conferência.

## Pendências da fase 3, parte A (por área)

Só entram as que ainda importam; o que foi corrigido depois ficou de fora. Em resumo, o que ainda pode incomodar no jogo: desempenho no celular, a orientação do céu, o xadrez do chão visto de perto, a porta da loja que o jogador pode fechar de novo logo depois de o segurança empurrá-la (Task 19) e os pombos e caranguejos que param juntos se um deles der erro (Task 35). O resto é limpeza de código, escrita em linguagem técnica.

**Para ver com o dono no celular (ao publicar)**
- Taxa de quadros e memória no celular com tudo em 3D (limites da decisão R32); se travar, afinar zona por zona ou pôr LOD nas casas.
- Orientação das faces do céu, textura do xadrez (fase e direção) e atributos `Vector3` no Studio: nada disso dá para ver sem renderizar de verdade.
- Botão de feedback e rebote do trampolim (conferir no jogo).
- A primeira troca nas lojas: o interior do Posto e da Joalheria está com 11.892 e 11.904 dos 12.000 triângulos (sem folga para crescer).

**Terreno, xadrez e mar**
- A faixa de praia sem xadrez (8 studs) e a ponta leste sem xadrez (1645 a 1700) não estão documentadas nos testes; `BEACH_DRY` guarda o voxel 4 fixo.
- Espuma com "Gráficos baixos" fica parada em vez de reduzida (só 2 faixas); o golfinho tem 2 fantasmas e um lado perde o golfinho (igual a peixes e gaivotas); o splash compartilhado por fantasma move e emite para até 3 peixes por quadro sem ter sido visto.
- Os comentários de `beach.py` e `world.py` dizem a regra do motor como fato; a prévia agora desenha textura em peça transparente (portais conferidos, 0 px de diferença).

**Colisão e encaixe**
- Hitboxes de pernas da roda-gigante e do moinho um pouco grandes (cerca de 0,65 invisível); copa da palmeira só cobre os 5 de baixo; os testes de encaixe dependem do `bpy` e pulam sem Blender (rodar na máquina com Blender); vão estreitos de 0,4 a 1,5 entre sólidos dos interiores (mesa, banquinho, pranchas, barris) para alargar a 1,5; itens redondos usam Hitbox quadrada.
- `Swaps`: sem aviso quando a âncora não tem `Anchor` nem é Model; Apply só roda no Init (âncora criada depois precisa chamar o Apply: o `PlotBuilder` já faz); o ramo "peça colidindo que não é Hitbox" só tem teste ao vivo (`swaps_check` H), sem spec do Lune; `scaleClone` só dimensiona certo por eixo em peça sem giro.
- O `PlotBuilder` destrói qualquer descendente chamado `Pivot` (inclusive uma peça de segurança com esse nome); tapete em bloco colado ao modelo do cofre quando só a Casa existe.

**Lojas e interiores**
- Pasteleiro e outros: faixas de espaço dos interiores (`PARTITION_D`, `PASSAGE`) à mão para o interior provisório; refazer após a Task 18; a lâmpada de teto do Barraco sumiu (só a lanterna a 7 studs); a escada do Sobrado é só enfeite.
- Portas das lojas: jogador apertando E pode fechar uma porta que o segurança acabou de empurrar (travar o fechamento depois do empurrão); o tutorial não fecha a porta da Pastelaria a menos de 8 studs; trocar o sentido no meio do giro inverte a direção; falta spec do Lune para `ShopDoors`.
- Os alcances de jogo ficaram como antes das lojas de 1,5 vez (decisão R28): uma rodada de ajuste se o dono sentir os seguranças curtos.
- O teste ao vivo da guarita 3 e da câmera 3 (Eletrônicos) e do laser 4 (Joalheria), movidos para os fundos, passou no último publicado (v9); refazer no próximo.

**Pedestres e bichinhos**
- Os corpos dos pedestres só aparecem na pasta depois dos 8 trajes prontos; se demorar, o cliente desiste em 15 s naquela sessão; corpo meio montado não é destruído se der erro; teleporte na troca de zona pode aparecer na vista perto de uma divisa.
- Bichinhos: qualquer erro do Heartbeat para os pombos e caranguejos juntos (`stepPets` deveria ter seu `pcall`); `LowGfx` não desliga a conexão depois do `stop()`; a fuga dos pombos ignora a geometria (o bando do leste pode passar pelo topo do `ArcoZona1`, só visual); bando em voo que sai do alcance congela no ar até a câmera voltar; a lógica da passada assume calçadas alinhadas em X.
- `WorldLife`: `consider()` marca como visto mesmo se o `add` devolver nil (morde se ligarem streaming); `stepLeap` aloca vetores por quadro no pulo.

**Céu, clima e luz**
- `ZoneLight`: sem guarda contra duplo `Start`; `applySky` reescaneia o Sky a cada Heartbeat quando faltam imagens; as faces da tarde e da noite não têm `PreloadAsync` (possível piscada no primeiro corte); o teste do céu compara 18 PNGs com igualdade exata (frágil entre versões do numpy e lento).
- Clima: um fechamento e um `CFrame` por quadro no `step`; ao trocar de zona só desliga o `Enabled`, e as partículas velhas ficam 5 a 9 s (falta `:Clear()`); um refazer que falhe depois do `rebuilt` não é repetido até trocar de zona; pasta `WeatherClient` órfã se tirarem do Workspace; `MAX_FAILS` = 60 quadros vale 1 s só a 60 quadros por segundo; `WeatherRules.For(Config, nil)` sem spec.
- Faixa de neon `NeonBand` a 0,98 pode brilhar fraco; `Quiosque` com palha lisa; a cortina da zona 1 fica 0,2 na frente da placa da zona 1 (cobre o texto); textura dos portais parada quando dorme ou com `LowGfx`.

**Rua, obras e placas**
- Semáforos e placas: sem faixa de todos-vermelhos entre lados (sem importância depois da decisão R43); a linha do nome do jogo na placa fica com 14 px de altura, só se lê de perto; o spec "mesma fase" compara fase 0 com fase 2 (vazio) e precisa de conserto; `world.ZW` e `HALF` sem uso.
- Tampa de bueiro pode ser empurrada para outra faixa (grampo sequencial); tampa perdeu o `DiamondPlate`; `LaneGlow` e `DashGlow` a 0,01 a 0,03 da pista (pode cintilar de longe); o poste de neon perdeu o brilho do poste (rótulo sem `_Neon`).
- Obras: os cones da barreira (2,9 de altura em z de mais ou menos 16,8) escondem a borda de baixo da arte do tapume vista da avenida; a Hitbox do operário (1,4 de fundo) é menor que o modelo (1,8, pá), inalcançável atrás da barreira; `art/obras/make.py` cai em fonte padrão sem aviso se faltar a `DejaVuSans-Bold`; `MonteTerra` foi refeito, mas olhar de novo na neve.
- Vulcão e neve: modelo quadrado de neve no vulcão (sem brilho); revisar nas Tasks 24 e 29 se o dono notar.

**Tirolesa**
- As Hitboxes de telhado inclinado ficam dentro do modelo `Ladder`; o gancho da `Zipline` roda em todo `DescendantAdded`; os testes de folga do morro usam centros; a prévia de terreno mostra o morro em colunas de 4 studs.
- Descer logo depois de cair, parado em cima do prompt (já coberto: intervalo `cooldown`).

**Trampolim e movimento**
- O `FX Flip` multiplica o CFrame da raiz a cada Heartbeat (briga com a física se pousar cedo; zera inclinação e rolagem); ficar parado na lona não relança (o `Touched` só dispara em contato novo).

**Bases e lojas (Task 27, 16c, 19b)**
- O cartão do dono cobre a moldura no celular (dimensionar o cartão pela moldura na parte B); pilha de caixotes improvisada; esteira com `Belt` e `Console` sempre sólidos (de propósito); o `FerroVelho` ao vivo diverge até a próxima publicação.
- Cerca viva, canteiro e pedra: o `Canteiro` sempre tem arbustos nas pontas e `HEDGE_TONES` só mexe nos blocos escondidos; contagens mágicas de lagos fora no `test_natureza`.
- Casas: `CasasBase.py` com cerca de 1.200 linhas; `HouseLayout` duplica fórmulas de casa e pistões; sem spec ligando a zona de Travas aos pistões reais.

**Feedback e ferramentas**
- Botão de feedback: `lastSent` só vale por servidor (trocar de servidor zera o limite); `InvokeServer` pode travar se o `Feedback.Init` falhou (o botão fica cinza); o limite de 1/s devolve `FEEDBACK_WAIT` (o texto fala em 10 min); textos com "300" fixo; `Config.Feedback` e `Config.UI.Feedback` com o mesmo nome; `ler.py` repete o tratamento de 401, 403 e 404, sem backoff para 429, com o id do universo fixo.
- Folhas de fotos (Task 36a): o grão de fundo (mais ou menos 1,2) incha os JPEG (370 a 750 KB) e o álbum (5,2 MB); o álbum recodifica os JPEG (segunda geração com perda; `img2pdf` guardaria sem perda); `date.today()` nas folhas refaz todos os binários a cada reconstrução (fixar a data ou usar `--data`); `_wrap` corta com "…" sem avisar passando do máximo de linhas.
- Modelos e ferramentas do Blender: `models.json` e `preview.jpg` mudam a cada build; 5 envios antigos sem uso no grupo (mais um órfão de `Casa4` e um do erro desconhecido); testes que dependem do `bpy` pulam sem Blender (rodar na máquina com Blender); `FBX_NAME` do `main.js` sem âncora no último `_RRGGBB`; `--check-models` sem teste automático; `ITEM_TRIS` duplicado no `test_blender_models`.

