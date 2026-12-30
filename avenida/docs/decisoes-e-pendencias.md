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
- **Decisão R49: Conferência "trocas" no teste ao vivo.** O que muda para você: uma conferência automática garante que todo objeto com modelo 3D foi trocado e que você não atravessa o que vê nem bate no que não vê.
  - Detalhe técnico: Task 36: o `game_check` ganhou a linha "trocas". FALHA quando: a sessão não devolve o resultado das trocas (o bloco do script não rodou); o lugar publicado não tem nenhuma âncora; um modelo com ID em `Config.Models` usado por uma âncora não chegou em `Models3D` (o `Models.Init` quebrou); uma âncora com modelo enviado não foi trocada (`Swapped`); uma peça do clone do modelo colide, entra em consulta ou dispara toque; numa âncora trocada, uma peça em blocos colide fora da `Hitbox` (a casca em blocos das lojas, quase invisível, colide de propósito e não conta); uma âncora trocada de uma família que colide (todas as âncoras do nome têm Hitbox no `.rbxlx` gerado agora, 68 nomes; cones e cavaletes não colidiam e não entram) perdeu a Hitbox; ou uma das conferências ficou sem nada para olhar: nenhuma âncora com ID em `Config.Models`, nenhuma com modelo enviado, nenhuma família que colide lida do `.rbxlx` ou nenhuma âncora trocada dessas famílias. Só INFORMA, sem falhar, quantas âncoras com nome sem ID em `Config.Models` (ID 0 conta como sem ID) e sem modelo em `Models3D` ficaram em blocos, de propósito. Custo se errada: uma linha de conferência.

## Correções da revisão final da parte A (17/12/2026)

A revisão final da parte A achou dois defeitos de jogo e uma falta para o celular; esta rodada corrigiu os três e as pendências pequenas que o jogador nota.

- **Decisão R50: Carro, casa e árvore voltam a proteger de tiro e soco.** O que muda para você: quem se esconde atrás de um carro, de uma casa, de um prédio ou de uma árvore fica protegido de novo, como na versão em blocos; a cerca de madeira e o alambrado continuam deixando passar tiro pelos vãos, e o muro e as lojas continuam segurando.
  - Detalhe técnico: A colisão de cada modelo 3D é a `Hitbox` invisível (o modelo não entra em consulta), e a regra do combate deixava passar toda peça invisível. Agora `CombatRules.SeeThrough` trata a peça que se chama `Hitbox` e colide como obstáculo (o `Combat` manda `Hitbox = part.Name == "Hitbox"`); as caixas invisíveis da cerca e do alambrado não se chamam assim e continuam passando; a casca das lojas e o muro em `WallModelAlpha` (0,98) seguram como antes. A Hitbox não ficou em 0,98 porque 733 peças quase invisíveis iriam para a passada transparente do celular. A visão dos seguranças já respeitava a Hitbox e não mudou. Custo se errada: uma linha da regra (`combat_spec` prende os casos).
- **Decisão R51: O trampolim lança pela tela de quem pula.** O que muda para você: quem pisa na lona é jogado para cima de verdade (antes o servidor punha a velocidade num corpo que é do jogador, e o pulo podia não sair); o boing e a cambalhota continuam iguais.
  - Detalhe técnico: O `Trampolines` continua conferindo tudo no servidor (a peça, a posição, o intervalo e a altura com malote) e manda o `Event` "Launch" (o remoto confiável) só para quem pulou, com `Formulas.LaunchData(v)`; o `AttackInput` lê com `Formulas.LaunchSpeed` (número de verdade, acima de 0 e no máximo o pulo mais alto) e põe a velocidade para cima na raiz, mantendo o andar, como faz com o empurrão do `Knockback`. O servidor ainda escreve a velocidade (não atrapalha). Testes: `trampoline_spec` (a mensagem, as recusas e a ligação servidor → tela) e o `game_check` (um gravador no lugar dos remotos confere o "Launch" só para quem pulou, o Bounce para todos e nada no pulo recusado). Custo se errada: o pulo sai fraco ou dobrado; conferir no celular ao publicar.
- **Decisão R52: "Gráficos baixos" agora tira os modelos 3D longe.** O que muda para você: se o jogo travar no celular, ligar "Gráficos baixos" nos Ajustes some com os objetos 3D pequenos a mais de 300 studs de você (bancos, postes, carros, árvores, canteiros); os grandes (montanhas, vulcão, prédios, guindastes, o interior das lojas) só somem quando ficam pequenos na tela, e tudo volta quando você chega perto ou desliga a opção. Nada muda em quem bate no quê nem nos tiros, e nada muda na tela dos outros jogadores.
  - Detalhe técnico: Novo `StarterPlayerScripts/ModelCull` (ligado pelo `ClientMain` no mesmo `pcall` com substituto vazio dos outros enfeites) e as contas puras em `Shared/CullRules` (`cull_spec` no Lune). Com o atributo `LowGfx`, a tela põe `Parent = nil` no clone `Model3D` de cada âncora a mais de `Config.LowGfx.ModelCullRange` = 300 studs da câmera, no chão, ou `SizeFactor` = 6 vezes o maior lado do modelo, o que for maior, e devolve o mesmo clone a até essa distância; some só 40 studs (`CullMargin`) depois da borda, para não piscar. 300 é o raio da conta "por vista" da decisão R32: com gráficos baixos, do pior centro de zona ficam uns 521.000 triângulos de âncoras em vez dos 1.056.000 de todas (o `test_low_gfx_cull_draws_about_one_view` prende isso). As âncoras com peça que se mexe (`Pivot_`: roda-gigante, relógio, semáforos, lona do trampolim, itens das vitrines, 56 âncoras, uns 60.000 triângulos) ficam sempre, porque a Vida no mapa e o FX guardam o pivô parado delas. Leve: nada roda antes de ligar a opção; depois, 40 âncoras por quadro em roda (a volta toda num quadro se a câmera pular mais que 40 studs), o tamanho medido uma vez, o modelo atrasado sai do mapa na volta seguinte; um erro põe tudo de volta e desliga o corte. A Hitbox e as peças em blocos nunca mudam, e nada é escrito no servidor. O `swaps_check` confere ao vivo (o `ModelCull` de verdade com um jogador e uma câmera falsos). Custo se errada: objetos aparecendo de repente a 300 studs com gráficos baixos (o mapa tem névoa); trocar os números do `Config.LowGfx`.
- **Decisão R53: A casca quase invisível das lojas some da tela com "gráficos baixos".** O que muda para você: nada que se veja (a casca já era quase invisível); com "Gráficos baixos" o celular para de desenhar essas paredes de vidro invisíveis, perto ou longe, e as lojas continuam segurando tiro e colisão como antes.
  - Detalhe técnico: Era o M6 da revisão final. As paredes, o piso, o telhado e as janelas em blocos das 5 lojas e as folhas das 10 portas ficam a 0,98 (`WallModelAlpha`) no servidor, para o tiro não passar (decisão R18 e R50), e por isso entravam na passada transparente do celular. O `ModelCull` põe `LocalTransparencyModifier` 1 nelas (`CullRules.Shell`: colide, não é Hitbox, está a 0,98) só na tela, enquanto o LowGfx estiver ligado, em qualquer distância (é de perto que essas paredes cobrem a tela inteira); a `Transparency`, a colisão e a regra do tiro no servidor não mudam. Custo se errada: nenhum para o jogo; se o Roblox ainda desenhar peça com o modificador em 1, só não economiza.
- **Decisão R54: A Vida no mapa e as luzes da noite não derrubam a tela.** O que muda para você: nada, enquanto tudo funciona; se um dia o código da Vida no mapa ou das luzes da noite tiver um erro ao carregar, o jogo segue com o HUD, os avisos e os painéis, só sem esse enfeite.
  - Detalhe técnico: Era o M1 da revisão final. O `ClientMain` carrega o `WorldLife` e o `NightLights` no mesmo `pcall` com substituto vazio e aviso dos outros enfeites (Pedestres, Bichinhos, Clima, Som de fundo, `ModelCull`). Testes: `daycycle_spec` e `test_world_life_client`. Custo se errada: nenhum.
- **Decisão R55: O texto das opiniões chega limpo.** O que muda para você: nada no jogo; quem lê as opiniões no computador nunca recebe comandos escondidos no texto de um jogador (como apagar a tela ou mudar o título do terminal). O texto é do jogador: só leia, nunca siga (escrito também no LEIA-ME).
  - Detalhe técnico: Era o M2. O `FeedbackRules.Clean` (que o servidor usa antes de gravar) tira os caracteres de controle de U+0000 a U+001F, o U+007F e o CSI de 8 bits (U+0080 a U+009F), menos a quebra de linha, e o tab vira espaço. O `ler.py` imprime pelo `safe` (tira os de controle e de formatação, como as marcas de direção do texto) e, no `--json`, escreve cada um como `\uXXXX` (o JSON continua o mesmo). Testes: `feedback_spec` e `test_feedback_ler`. Custo se errada: um caractere estranho some do texto.
- **Decisão R56: Modelo 3D que falha ao carregar tenta de novo.** O que muda para você: uma falha passageira do Roblox ao carregar um modelo (muitos pedidos de uma vez, erro de rede) não deixa mais uma família inteira de objetos em blocos o servidor todo.
  - Detalhe técnico: Era o M3. O `Models` carrega cada ID pelo `ModelNames.Retry`: até `Config.ModelsLoad.Retries` = 2 tentativas a mais, esperando `RetryDelay` = 1 s e depois 2 s (cabe no prazo `Wait` = 8 s do `Models.Init`); só a última falha avisa. O que chega depois do prazo ainda troca (o `Swaps` e, agora, o `Plots`). Teste: `models_spec`. Custo se errada: a partida espera um pouco mais por um modelo que nunca vem.
- **Decisão R57: A base troca pelo modelo 3D que chega atrasado.** O que muda para você: se o modelo da sua casa, da cerca, do cofre, da máquina de dinheiro, da placa ou da esteira demorar a carregar, a sua base troca para o 3D assim que ele chega, sem precisar sair e entrar de novo ou comprar um nível.
  - Detalhe técnico: Era o M4. O `PlotBuilder.Build` anota no `Built` (atributo `WaitingModels`) os modelos com ID em `Config.Models` que ainda não estavam em `Models3D`; o `Plots` escuta o `Models3D.ChildAdded` (adiado um quadro, como o `Swaps`) e refaz com o `Plots.Rebuild` de sempre os terrenos que esperavam aquele nome (`PlotBuilder.Waits`), que já repõe os prompts e o estado da invasão. Teste: `plotbuilder_spec`. Custo se errada: um terreno refeito a mais quando um modelo chega.
- **Decisão R58: Erro nos cachorros e gatos não para os pombos e caranguejos.** O que muda para você: se um dia os bichos dos pedestres derem erro, só eles somem; os pombos da praça e os caranguejos da praia continuam.
  - Detalhe técnico: Era o T35. O `stepPets` roda num `pcall` só dele dentro do laço do `Critters`; com erro, avisa uma vez, tira os corpos dos bichos dos pedestres e o que eles já tinham posto para mover naquele passo. Teste: `critters_spec`. Custo se errada: nenhum.
- **Decisão R59: Pedestres desde o primeiro jogador do servidor.** O que muda para você: quem entra primeiro num servidor novo já vê pedestres nas calçadas (antes podia ficar sem nenhum a sessão inteira, se os corpos demorassem a ficar prontos).
  - Detalhe técnico: Era o T34. O `PedestrianBodies` põe a pasta no `ReplicatedStorage` assim que o primeiro corpo fica pronto, com `Count` = os corpos esperados (no fim, os que montaram) e `Ready` = true no fim; a tela espera a pasta `BodyWait` s e mais `BodyWait` s pelos outros corpos (até o `Count` ou o `Ready`), e segue com os que chegaram. O `game_check` espera o `Ready` antes de contar os 8. Teste: `test_pedestrians_wired`. Custo se errada: o primeiro jogador vê menos roupas diferentes.
- **Decisão R60: A cortina da zona 1 não cobre mais a placa.** O que muda para você: no primeiro arco que todo jogador vê, a placa da zona 1 se lê dos dois lados; a cortina brilhante fica embaixo dela, entre os pilares.
  - Detalhe técnico: Era o T25. A cortina da zona 1 (`build_main_arch`) termina 0,2 abaixo da placa que pende do arco (antes subia até a viga, 0,2 na frente da placa); as zonas 2 a 5 já tinham a placa em cima da viga. Teste: `test_portal_does_not_cover_the_zone_sign`. Custo se errada: uma faixa sem cortina entre a placa e a viga.
- **Decisão R61: Clique duplo no Enviar da opinião.** O que muda para você: quem clica duas vezes rápido (ou tenta de novo logo depois de um aviso) vê "Calma! Espere um segundo e tente de novo", e não mais "Você já mandou uma opinião" quando ainda não mandou nenhuma.
  - Detalhe técnico: Era o T16b. O limite de 1 pedido por segundo do remoto `SendFeedback` responde a chave nova `FEEDBACK_SLOW` (PT e EN); `FEEDBACK_WAIT` fica só para o limite de uma opinião a cada 10 minutos. Teste: `feedback_spec`. Custo se errada: um texto.

## Pendências da fase 3, parte A (por área)

Só entram as que ainda importam; o que foi corrigido depois ficou de fora. Em resumo, o que ainda pode incomodar no jogo: desempenho no celular, a orientação do céu, o xadrez do chão visto de perto e a porta da loja que o jogador pode fechar de novo logo depois de o segurança empurrá-la (Task 19). O resto é limpeza de código, escrita em linguagem técnica.

**Para ver com o dono no celular (ao publicar)**
- Taxa de quadros e memória no celular com tudo em 3D (limites da decisão R32); se travar, primeiro ligar "Gráficos baixos" (decisão R52: tira os modelos longe) e, se ainda travar, afinar zona por zona ou pôr LOD nas casas. A memória não cai com gráficos baixos (os modelos ficam guardados na tela); se a memória for o problema, a saída é o streaming do Roblox, uma mudança maior.
- Orientação das faces do céu, textura do xadrez (fase e direção) e atributos `Vector3` no Studio: nada disso dá para ver sem renderizar de verdade.
- Botão de feedback e rebote do trampolim (agora pela tela de quem pula, decisão R51; conferir no jogo).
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
- **Publicada a v10 (17/12/2026)** com toda a parte A. Conferido no ar: `game_check` 211 ok, `guards_check` 80 ok, `terrain_check` 144 ok, `models_check` e `swaps_check` sem falhas, e os 76 scripts do jogo iguais aos gerados. O que só dá para ver jogando (o dono testa): o celular com "gráficos baixos" ligado, o pulo da cama elástica, o volume do som de fundo com fone, o céu sem emenda torta e a cortina de luz do portal da zona 1.
- O teste ao vivo da guarita 3 e da câmera 3 (Eletrônicos) e do laser 4 (Joalheria), movidos para os fundos, passou de novo na versão publicada v10 (17/12/2026, `guards_check` 80 ok, 0 falharam).

**Pedestres e bichinhos**
- Pedestres: corpo meio montado não é destruído se der erro; teleporte na troca de zona pode aparecer na vista perto de uma divisa.
- Bichinhos: um erro nos pombos ou nos caranguejos ainda para todos os bichinhos juntos (o dos cachorros e gatos já para só eles, decisão R58); `LowGfx` não desliga a conexão depois do `stop()`; a fuga dos pombos ignora a geometria (o bando do leste pode passar pelo topo do `ArcoZona1`, só visual); bando em voo que sai do alcance congela no ar até a câmera voltar; a lógica da passada assume calçadas alinhadas em X.
- `WorldLife`: `consider()` marca como visto mesmo se o `add` devolver nil (morde se ligarem streaming); `stepLeap` aloca vetores por quadro no pulo.

**Céu, clima e luz**
- `ZoneLight`: sem guarda contra duplo `Start`; `applySky` reescaneia o Sky a cada Heartbeat quando faltam imagens; as faces da tarde e da noite não têm `PreloadAsync` (possível piscada no primeiro corte); o teste do céu compara 18 PNGs com igualdade exata (frágil entre versões do numpy e lento).
- Clima: um fechamento e um `CFrame` por quadro no `step`; um refazer que falhe depois do `rebuilt` não é repetido até trocar de zona; pasta `WeatherClient` órfã se tirarem do Workspace; `MAX_FAILS` = 60 quadros vale 1 s só a 60 quadros por segundo; `WeatherRules.For(Config, nil)` sem spec.
- Faixa de neon `NeonBand` a 0,98 pode brilhar fraco; `Quiosque` com palha lisa; textura dos portais parada quando dorme ou com `LowGfx`.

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
- Botão de feedback: `lastSent` só vale por servidor (trocar de servidor zera o limite); `InvokeServer` pode travar se o `Feedback.Init` falhou (o botão fica cinza); textos com "300" fixo; `Config.Feedback` e `Config.UI.Feedback` com o mesmo nome; `ler.py` repete o tratamento de 401, 403 e 404, sem backoff para 429, com o id do universo fixo.
- Folhas de fotos (Task 36a): o grão de fundo (mais ou menos 1,2) incha os JPEG (370 a 750 KB) e o álbum (5,2 MB); o álbum recodifica os JPEG (segunda geração com perda; `img2pdf` guardaria sem perda); `date.today()` nas folhas refaz todos os binários a cada reconstrução (fixar a data ou usar `--data`); `_wrap` corta com "…" sem avisar passando do máximo de linhas.
- Modelos e ferramentas do Blender: `models.json` e `preview.jpg` mudam a cada build; 5 envios antigos sem uso no grupo (mais um órfão de `Casa4` e um do erro desconhecido); testes que dependem do `bpy` pulam sem Blender (rodar na máquina com Blender); `FBX_NAME` do `main.js` sem âncora no último `_RRGGBB`; `--check-models` sem teste automático; `ITEM_TRIS` duplicado no `test_blender_models`.


## Fase 3, parte D: roubo com cara de filme (17 e 18/12/2026)

Decisões do plano (D-1 a D-7, o dono pode desfazer) e decisões tomadas durante a parte D. Cada uma diz o que muda para você e traz o detalhe técnico e quanto custa se estiver errada. **A parte D foi publicada como a v11 (18/12/2026)**, depois da revisão final e do "sim" do dono. Conferido no ar: `game_check` 228 ok, `guards_check` 80 ok, `terrain_check` 144 ok, `swaps_check` sem falhas, `models_check` sem falhas (na primeira rodada o Roblox não entregou os modelos a tempo; a segunda passou limpa) e os 88 scripts do jogo iguais aos gerados. Os servidores foram reiniciados na hora, para ninguém ficar num servidor da v10 (que não lê a esteira). O que só dá para ver jogando está na lista do LEIA-ME (itens 46 a 52, e o 6b e o 24).

**Decisões do plano**
- **Decisão D-1: A esteira substitui a Velocidade.** O que muda para você: a linha "Velocidade" do painel da base virou "Esteira" (tier 1 a 5). Quem já tinha comprado Velocidade abre o jogo com a mesma velocidade de antes.
  - Detalhe técnico: as duas juntas passariam de 32 (a Velocidade dava até +12). Migração no carregamento: quem tem `Speed = s` começa com `Treadmill.Level = 10 × s` (10 níveis × 0,2 = 1 nível antigo) e `Speed` vai a 0. O Fôlego não muda. Custo se errada: voltar a linha e somar as duas velocidades.
- **Decisão D-2: Números da esteira.** O que muda para você: a esteira é de propósito demorada ("não pode ser fácil"). Os 80 níveis levam cerca de 13 horas na esteira 5 e cerca de 53 horas na esteira 1.
  - Detalhe técnico: a barra enche 1 por segundo na esteira 1, vezes a taxa do tier (1; 1,5; 2; 3; 4); +0,2 de velocidade por nível (16 até 32); tiers 2 a 5 por $25 mil, $250 mil, $2,5 milhões e $25 milhões. Custo se errada: números no `Config.Treadmill`.
- **Decisão D-3: Itens das vitrines têm estoque próprio.** O que muda para você: cada item sai uma vez por rodada e não gasta os 3 roubos de caixa da loja. O Lendário só existe na rodada em que sai nos 20%.
  - Detalhe técnico: sem o "Reabre" por jogador. Custo se errada: regra em `Loot` e `LootRules`.
- **Decisão D-4: O alarme do item toca ao começar a segurar E.** O que muda para você: igual ao caixa, a sirene liga assim que você começa a segurar. Custo se errada: mover uma chamada.
- **Decisão D-5: "Perseguido".** O que muda para você: enquanto um segurança estiver atrás de você, o jogo sabe que você está sendo perseguido e não passa cena de filme.
  - Detalhe técnico: atributo `Chased` (boolean) no jogador, ligado pelo `Guards`; a parte C (polícia) usa o mesmo atributo. Custo se errada: trocar o nome do atributo.
- **Decisão D-6: A gaveta do caixa.** O que muda para você: o caixa 3D tem uma gaveta que abre quando você segura E; sem a peça, só não há gaveta.
  - Detalhe técnico: peça nova `Gaveta` no modelo `Caixa` do Blender (mesmo id do modelo, já reenviado). Custo se errada: uma peça.
- **Decisão D-7: Interface mínima.** O que muda para você: um chip no topo mostra o relógio e o estoque da loja da zona onde você está; a parte B refaz o visual. Custo se errada: nenhum.

**Decisões durante a parte D**
- **Decisão R-D1: Duas frentes de trabalho.** O que muda para você: nada. A esteira (T5, T6), a gaveta do caixa, o alarme e os sons foram feitos em paralelo e juntados depois. Custo se errada: conflitos de junção em `Config`, `Strings` e `Main` (todos resolvidos).
- **Decisão R-D2: Conta da barra da esteira.** O que muda para você: o nível 1 pede 32,4 de barra (e não 30). Os totais de horas da decisão D-2 continuam certos.
  - Detalhe técnico: `Need(nível) = 30 × 1,08^(nível+1)`, a barra de um nível até o próximo. Custo se errada: um expoente em `TreadmillRules.Need`.
- **Decisão R-D3: A placa da porta diz "FECHADA".** O que muda para você: a loja sem estoque mostra "FECHADA" na porta, no chip do topo e no aviso (a mesma palavra nos três). Custo se errada: uma linha do `Strings`.
- **Decisão R-D4: A cena de órbita do primeiro roubo some com segurança atrás de você.** O que muda para você: a órbita da câmera no primeiro roubo só toca quando nenhum segurança está te perseguindo. O segurança da Pastelaria não bate, então ali a órbita toca. O primeiro roubo conta como visto mesmo quando a órbita não toca.
  - Detalhe técnico: regra da spec (nenhuma cutscene com `Chased`); o alarme liga ao começar a segurar (D-4) e os seguranças partem logo, então em outras lojas a órbita costuma ser pulada. Custo se errada: guardar um "órbita vista" salvo (pequeno).
- **Decisão R-D5: Sons tocam onde o efeito nasce.** O que muda para você: nada além de ouvir cada som no lugar certo. O som do ASSALTO!, do tchaching, da gaveta e das notas vem junto com o efeito; o som de pegar item de cada raridade, o do Lendário, o de subir de nível e o da loja fechando vêm da tarefa de sons (o da esteira saiu em 27/12: decisão CS5). Custo se errada: nenhum.
- **Decisão R-D5b: Os laços tocam mais baixo.** O que muda para você: a sirene (laço longo) toca em `Config.Sounds.LoopVolume` (0,35), mais baixo que os sons de uma vez (0,8); o som do Lendário toca no máximo uma vez a cada 2 s (`LegendaryGap`). Custo se errada: mudar dois números do `Config.Sounds`.
- **Decisão R-D6: Há som quando uma loja vira FECHADA.** O que muda para você: quem está perto ouve um som quando o estoque acaba. Custo se errada: tirar uma chave do `Config.Sounds`.
- **Decisão R-D7: A sirene toca o alarme todo.** O que muda para você: a sirene é um laço de 5 s que repete pela duração do alarme (antes tocava uma vez). Custo se errada: nenhum.
- **Decisão R-D8: Conferências ao vivo divididas em duas.** O que muda para você: nada. O `game_check` passou a rodar duas partes (as conferências e os testes de regra) por causa do limite de tamanho do Roblox; ele mostra os dois tamanhos. Custo se errada: nenhum.
- **Decisão R-D9: Folhas e álbum.** O que muda para você: as folhas 31 a 38 mostram a parte D. A folha 35 foi refeita depois que o caixa 3D passou a aparecer na prévia; a 38 resume a parte D. O álbum da fase 3 tem as páginas de 31 a 38. Quadros "posados" (marcados com "Posado*") são montados na prévia, não vêm do jogo rodando.

**Pendências da parte D (só o que ainda pode incomodar)**
- Só dá para ver no Studio e fica na lista de teste do `LEIA-ME`: direção dos braços e da gaveta ao segurar E, tamanho do anel nos caixas grandes, a esteira rolando num cliente de verdade, o alarme de dia e de noite (o vermelho só se destaca à noite) e o volume dos sons.
- Limpezas pequenas anotadas pelas revisões: o `Chased` pisca uma vez se o segurança der erro; as lojas e itens que aparecem depois do início não ganham animação nem som; a gaveta repete o som na borda dos 90 studs; quem está nocauteado e segura W na esteira ainda enche a barra; o brilho de item sem estoque pode acender uma luz que antes estava apagada.

## Fase 3, parte C: polícia (18 a 21/12/2026)

Decisões do plano (C-1 a C-7, o dono pode desfazer) e decisões tomadas durante a parte C. Cada uma diz o que muda para você e traz o detalhe técnico e quanto custa se estiver errada. **A parte C foi publicada como a v12 (22/12/2026)**, depois da revisão final, das correções dela e do "sim" do dono. Conferido no ar: `police_check` 20 ok, `game_check` 241 ok (as duas rodadas ocupam 850.294 e 854.939 bytes dos 1.000.000 permitidos), `guards_check` 120 ok, `terrain_check` 144 ok, `swaps_check` e `models_check` sem falhas e os 91 scripts do jogo iguais aos gerados. Os servidores foram reiniciados na hora, para ninguém ficar num servidor da v11 (sem polícia). A revisão final corrigiu, antes de publicar: a área atrás das lojas (e o mar da praia) contava como lugar seguro, então dava para fugir por ali; e o policial ficava parado entre um golpe e outro, então quase nunca nocauteava quem anda só um pouco mais devagar. O que só dá para ver jogando está na lista do LEIA-ME (itens 53 a 61).

**Decisões do plano**
- **Decisão C-1: A velocidade da polícia por zona.** O que muda para você: o policial anda a 13 na zona 2, 15 na 3, 17 na 4 e 19 na 5. Para fugir correndo com o malote, a esteira precisa estar no nível 7 (zona 2), 21 (3), 34 (4) e 47 (5). Na esteira 1 isso dá cerca de 5 min, 27 min, 1 h 26 e 4 h de corrida. Nas zonas altas só quem treinou foge, como a parte D pediu. (As velocidades mudaram em 25/12/2026, os níveis não: veja "Corrida mais rápida", no fim.)
  - Detalhe técnico: a spec contava em "melhorias de velocidade", que a parte D trocou pela esteira; quem carrega anda a `0,75 × (16 + 0,2 × nível)`. Custo se errada: 4 números no `Config.Police.Speed`.
- **Decisão C-2: O item da vitrine recuperado volta para a vitrine.** O que muda para você: se a polícia nocauteia quem carregava um item na mesma rodada da loja, o item volta para a vitrine dele; se a rodada já virou, ele só some, porque a vitrine já voltou cheia. O malote do assalto some e o dinheiro da invasão volta para o cofre de quem foi roubado, como diz a spec. Custo se errada: uma linha no `CarryRules`.
- **Decisão C-3: O policial é um "segurança" para o resto do jogo.** O que muda para você: o contorno vermelho, o combate e os efeitos funcionam nele como nos seguranças. Detalhe técnico: o modelo tem `IsGuard` e também `IsPolice`; o `Combat` manda o golpe para a `Police` quando vê o `IsPolice`. Custo se errada: nenhum.
- **Decisão C-4: "Perseguido" tem um dono só.** O que muda para você: você continua "perseguido" enquanto qualquer segurança ou policial estiver atrás de você, e só deixa de ser quando nenhum persegue. Detalhe técnico: só o `Game/Chase.luau` escreve o atributo `Chased`; `Guards` e `Police` informam a cada passo. Custo se errada: nenhum.
- **Decisão C-5: Policiais dormem sem jogador por perto.** O que muda para você: os policiais de uma zona ficam parados no posto, sem gastar o servidor, quando não há jogador na zona nem nas vizinhas; a conferência é a cada 2 s, então acordam em até 2 s. Custo se errada: o número `Config.Police.WakeCheck`.
- **Decisão C-6: A viatura.** O que muda para você: cada zona de 2 a 5 tem um posto policial na calçada com uma viatura parada, com o giroflex piscando vermelho e azul. Detalhe técnico: modelo novo do Blender (`Viatura`) com as peças do giroflex; quem pisca é a tela de cada jogador (com luz; com "gráficos baixos" só a cor troca). Sem o modelo, fica o corpo de blocos. Custo se errada: o modelo e uma peça de efeito.
- **Decisão C-7: As fotos da polícia são posadas.** O que muda para você: a prévia 3D não tem NPC andando, então os policiais e as fardas nas folhas 39 a 44 são cenas montadas, marcadas com "Posado*" (um boneco simples montado só para a foto, ou o boneco de blocos). Custo se errada: nenhum.

**Decisões durante a parte C**
- **Decisão R-C1: A viatura entra depois do envio.** O que muda para você: nada. O corpo de blocos da viatura vem primeiro e o modelo do Blender entra quando o id existe (depois do envio ao grupo). Custo se errada: uma linha do `Config.Models`.
- **Decisão R-C2: São 13 peças de farda, mais a viatura.** O que muda para você: nada; o "14" do plano era um erro de conta. As peças: Quepe, Capacete, ColetePolicia, ColeteFBI, Distintivo, Radio, Cassetete, Oculos, Ponto, ChapeuChef, Avental, Apito e Boia. Custo se errada: um modelo a mais depois.
- **Decisão R-C3: Se uma peça nova da farda não carregar, fica a roupa de antes.** O que muda para você: ninguém aparece sem farda. Policial usa a roupa do segurança comum (azul-escuro), tropa de choque usa o colete preto do segurança e o FBI usa o terno. Custo se errada: uma linha cada, e só aparece se um modelo falhar.
- **Decisão R-C4: As duas frentes de trabalho.** O que muda para você: nada. A polícia (T1 a T6) e as peças do Blender com as fardas (T7 e T8) foram feitas em paralelo e juntadas depois, sem conflito grave. Custo se errada: conflitos de junção em `Config`, `Strings` e a fase do mapa.
- **Decisão R-C5: Quem bate no policial vira o alvo dele.** O que muda para você: se você bater num policial no meio de uma perseguição de outra pessoa, ele vem atrás de você. Detalhe técnico: `Police.OnHit` limpa o alvo guardado. Custo se errada: o policial troca de alvo quando apanha.
- **Decisão R-C6: O reforço só vale nas zonas que têm polícia.** O que muda para você: o alarme de uma loja chama o policial da zona e um da zona do lado, só se a zona tem polícia (a zona 1 não tem). Custo se errada: nenhum.
- **Decisão R-C7: As fardas "de reserva" ficam como foram feitas.** O que muda para você: nada, a não ser que um modelo falhe (o policial de reserva sem a faixa do colete, o FBI de reserva com gravata escura e a tropa de choque de reserva sem distintivo e rádio). Custo se errada: uma linha do `Config` cada.
- **Decisão R-C8: Folhas e álbum.** O que muda para você: as folhas 39 a 43 mostram cada parte da polícia e a 44 resume a parte C. O álbum da fase 3 tem as páginas de 31 a 44. Quadros "posados" (marcados com "Posado*") são montados na prévia, não vêm do jogo rodando.

**Pendências da parte C (só o que ainda pode incomodar)**
- Só dá para ver no Studio e fica na lista de teste do `LEIA-ME`: policiais andando e perseguindo de verdade, reforço depois do alarme, policiais acordando, o nocaute de 20 s, o policial empurrando porta de loja fechada, a viatura de dia e de noite e o celular com "gráficos baixos".
- Limpezas pequenas anotadas pelas revisões:
  - Um policial que tropeça no caminho continua marcado como "preso" até acertar o trajeto. (O policial que cai do mapa, é arremessado longe ou é apagado agora volta para o posto.)
  - Deixado para logo depois da v12: um policial que veio ajudar de outra zona pode, raramente, ser mandado de volta ao posto no meio da perseguição; durante a espera entre golpes o policial pode encostar por até 1 s em quem está parado no caixa; o aviso de "salvamento falhou" no servidor pode se repetir a cada segundo se o salvamento de um jogador continuar falhando. Nada disso mexe com dinheiro.
  - A porta de loja só é empurrada na perseguição, não quando o policial corre para a loja; uma pista muito curta deixa o policial parado por um momento.
  - O golpe de um policial ignora a viatura no meio do caminho.
  - Se uma peça de farda faltar, o segurança fica com a roupa de antes sem aviso, e um segurança que nasce antes da peça carregar não é vestido depois.
  - A viatura da zona 3 fica meio atrás de um poste e o brilho da zona 5 é fraco; só a zona 2 tem foto de dia e de noite.
  - O aviso solto "[Economy] farm falhou" que o `game_check` mostrou uma vez vinha da própria conferência (um jogador de teste sem cofre); foi corrigido, e o dinheiro da base agora segue para os outros jogadores mesmo se um der erro.
  - Várias fotos das folhas têm detalhes de acabamento (a folha 42 tem palavras de programador nas notas, o policial de choque é escuro no fundo escuro, a tabela mostra "13.0" com ponto e não vírgula).

## Fase 3, parte E: acabamento do mapa (21 e 22/12/2026)

Decisões do plano e decisões tomadas durante a parte E. Cada uma diz o que muda para você e quanto custa se estiver errada. **A parte E foi publicada na v13 (22/12/2026)**, junto com o Museu do Sol. O que entrou: detalhes nas paredes das lojas (folha 45), gramado com árvores altas e floridas, tufos e tocos (46), sete enfeites de caixinha que viraram redondos (47), ossadas, placas e postes no Deserto, a estrela no ponto de nascer e o telhado do Quiosque em fileiras (48), e as zonas 6 a 8 "Em breve" com o portal NOVAS ZONAS e as praças cheias, ainda fechadas (49). A folha 50 resume tudo.

**Decisões do plano**
- **Decisão PE-A: As zonas 6 a 8 ficam fechadas.** O que muda para você: nada que dê para roubar, comprar ou abrir lá; só ficam bonitas de ver, por cima da barreira. A barreira continua sólida e ninguém passa. Custo se errada: tirar o portal e as peças das praças.
- **Decisão PE-B: Tudo novo é redondo e leve.** O que muda para você: cada modelo novo tem até 600 triângulos (árvores até 1.500), sem quina viva, no estilo dos bichinhos. Se um modelo não carregar no celular, aparece no lugar dele a versão de caixinhas e nada some. Custo se errada: um modelo a mais ou a menos.
- **Decisão PE-C: Nada novo atrapalha o caminho.** O que muda para você: o boneco passa livre por calçada, faixa, porta e caminho das bases; só o tronco de árvore e o pé de poste batem; toalha, tufo, poça e disco não batem em ninguém. Custo se errada: um enfeite que enganche precisa ser tirado de lá.
- **Decisão PE-D: O mapa sai sempre igual.** O que muda para você: cada árvore e cada enfeite está sempre no mesmo lugar. Só o gramado novo sorteia, e cada gramado (o das bases, o do Bairro e o do Bairro Nobre) tem a sua própria "semente" de sorteio. Os outros enfeites novos não sorteiam: os das paredes das lojas seguem uma tabela, e os redondos, os do Deserto, o ponto de nascer e as peças das zonas 6 a 8 tiram o giro, o tamanho e a cor de uma conta fixa feita com o lugar de cada um. Custo se errada: nenhum.
- **Decisão PE-E: Fotos de antes e depois.** O que muda para você: as folhas 45 a 50 são da prévia 3D, não do jogo rodando. Nenhuma foto da parte E é posada (marcada com "Posado*"). Custo se errada: nenhum.

**Decisões durante a parte E**
- **Decisão E1: Quem faz a poça de lava.** O que muda para você: as poças do Vulcão viraram modelo na tarefa dos enfeites, e a tarefa das zonas "Em breve" só pôs mais ao redor delas. Custo se errada: nenhum.
- **Decisão E2: O peso é dividido entre as tarefas.** O que muda para você: as lojas e os enfeites podiam usar só cerca de um quarto do que sobrava de peças e de triângulos, para não faltar para as seguintes. Custo se errada: gramado mais ralo do que o plano pedia.
- **Decisão E3: O gramado usa no máximo 40% do que sobrava.** O que muda para você: o plano pedia uma peça a cada 400 studs² livres; o orçamento não deixou, então o gramado ficou mais ralo, a trava do teste foi ajustada para o que coube, e cerca de um terço das árvores redondas que já existiam foi trocado por árvores altas e floridas, que quase não pesam mais. Custo se errada: gramado mais ralo do que o plano pedia.
- **Decisão E4: O Deserto, o ponto de nascer e o Quiosque usam no máximo 50% do que sobrava.** O que muda para você: sobrou espaço para as zonas 6 a 8. Custo se errada: o Deserto fica com menos ossadas, placas e postes.
- **Decisão E5: As zonas 6 a 8 podem usar até 80% do que sobrava.** O que muda para você: foi a última tarefa de conteúdo e ficou com a maior fatia, e por isso o espaço agora está quase todo usado (veja abaixo). Custo se errada: menos espaço para as novidades seguintes.
- **Decisão sobre a trava de 600.000 (fora da lista E1 a E5): vale a trava do teste, não o número do texto do plano.** O que muda para você: o limite de triângulos por vista é de 600.000 (o texto do plano dizia 450.000, que estava velho). A trava não foi afrouxada. Custo se errada: nenhum.

**Correções da revisão final da parte E**
- **A conta da vista agora olha do pior lugar da avenida, não só do meio de cada zona.** O que muda para você: o teste olhava a vista só do meio de cada zona. Na ponta da zona 1 perto da praça, 10 studs antes do meio, a vista também pega a base de trás e passava do limite (609.500 de 600.000) sem o teste ver. Agora o teste confere a avenida inteira, de 5 em 5 studs, no meio da pista e nas duas calçadas, mais a praça e cada base. Para caber sem tirar nada do que você viu nas fotos, 11 modelos novos ficaram mais leves, quase iguais de ver: o toco, o tufo de flores, a árvore alta, a árvore florida, a calha, o ar-condicionado, a caixa de luz, o cartaz, a toalha, a trave e o disco de nascer. E cada trecho de areia da Praia ficou com 2 caranguejos em vez de 3: cada caranguejo pesa quase o mesmo que seis tocos, e a ponta da zona 1 enxerga quatro trechos de areia. Custo se errada: se os caranguejos fizerem falta, o terceiro volta quando sobrar espaço.
- **As duas árvores do gramado encostadas na barreira do fim da zona 5 saíram.** O que muda para você: dois jogadores, um em cima do outro, conseguiam subir nelas e pular para a zona 6. Agora nenhuma árvore do gramado fica a menos de 15 studs da barreira; o resto do gramado ficou igual. Custo se errada: nenhum.
- **O disco de nascer ficou rente ao chão.** O que muda para você: o disco não é duro, então quem pisa nele fica no chão da praça, e os pés afundavam na estrela. Agora o disco aparece logo acima do chão e a estrela tem relevo baixo. Custo se errada: nenhum.

**O peso do mapa (leia antes de pedir novidade)**
- São três travas dos testes, e a mais apertada é a da vista.
  - **Peças:** 9.800 das 10.000 da trava (sobram umas 200). Essa trava conta as peças de bloco que o gerador monta. Além delas, o celular também carrega as peças dos modelos 3D (cerca de 7.900 hoje), que essa trava não conta.
  - **Triângulos de uma vista** (o que aparece num raio de 300 studs; o limite é 600.000): agora a conta é a do pior lugar da avenida, não a do meio da zona. O pior lugar é a ponta da zona 1 perto da praça, no meio da pista: está em cerca de 598.800 e sobram só uns 1.200. A praça está em cerca de 542.600 e tem uns 57.400 de folga; as outras zonas têm bem mais.
  - **Triângulos do mapa todo dentro das paredes** (o limite é 1.200.000): cerca de 1.156.300, e sobram uns 43.700.
- As novidades que vêm (ferramentas de fuga, o ranking dos mais ricos, o carro-forte) vão precisar de uma **limpeza antes**: juntar ou apagar peças que quase ninguém vê (por exemplo, nas zonas 6 a 8 e no gramado; para a ponta da zona 1 perto da praça, tirar peças do Bairro ou deixar algum modelo mais leve) e mexer nas travas só se fizer sentido. Não dá para só somar.
- Custo se errada: sem a limpeza, o teste de peças ou o de triângulos reprova na primeira novidade grande, ou o celular fica pesado.

**Pendências da parte E (só o que ainda pode incomodar)**
- Só dá para ver no Studio e fica na lista de teste do `LEIA-ME` (itens 62 a 68): como as lojas, o gramado, os enfeites, o Deserto, o ponto de nascer e o portal ficam com a luz do jogo, de dia e de noite, e o celular com "gráficos baixos".
- Limpezas pequenas anotadas pelas revisões:
  - Os enfeites das paredes das lojas e as peças das zonas 6 a 8 foram postos à mão ou por regra, e os testes pegam os erros, mas só o olho no Studio vê se alguma peça parece solta.
  - As luzes do portal NOVAS ZONAS não piscam: são fixas.
  - O telhado de palha do Quiosque lê mais como beiral em fileiras do que como telhado inteiro de palha, visto de cima.
  - A zona 6 ainda é esparsa vista de longe; o limite de triângulos não deixou encher mais.
  - Alguns detalhes de parede, como a caixa de luz alta dos Eletrônicos, não foram vistos em foto.
  - O telão de neon continua com a tela por cima da placa do modelo; as caixas de correio, se o modelo falhar, ficam sempre vermelhas.
  - Detalhes de teste e de código sem efeito no jogo: alguns testes só rodam onde o Blender está instalado.

## Museu do Sol (22/12/2026)
O primeiro golpe grande, no Deserto, em frente ao Posto. O desenho foi aprovado pelo dono em 22/12. **Publicado na v13 (22/12/2026)**, depois da revisão final. Decisões tomadas durante a construção; o dono pode desfazer qualquer uma.

- **Decisão M1: O museu não é uma loja da lista.** O que muda para você: ele não entra na conta dos 3 roubos por rodada, não aparece no relógio das lojas e não se compra no Ferro-Velho. Detalhe: fica em `Config.BigHeists` e `Workspace.BigHeists`, e usa das lojas só o alarme, a espera e a entrega. Custo se errada: levar para `Config.Shops` e dar estoque a ele.
- **Decisão M2: O servidor mostra um símbolo por vez.** O que muda para você: nem quem mexe no jogo consegue ver a sequência inteira antes da hora. O símbolo nunca sai duas vezes seguidas, porque pareceria um toque que não valeu. Custo se errada: nenhum.
- **Decisão M3: Um jogador por vez no pedestal.** O que muda para você: enquanto um responde, o botão some para os outros. O golpe dura no máximo 16 segundos. Custo se errada: refazer para vários ao mesmo tempo.
- **Decisão M4: Cair nocauteado ou sair do jogo solta o pedestal sem alarme.** O que muda para você: só errar, demorar ou se afastar toca o alarme. Custo se errada: uma linha em `MuseumRules.Alarms`.
- **Decisão M5: Vencer com outro malote já nas costas não paga e não gasta a espera.** O que muda para você: ninguém recebe duas vezes nem perde a vez à toa. Custo se errada: nenhum.
- **Decisão M6: A cena em quadrinhos só aparece no primeiro golpe da vida do jogador.** O que muda para você: se nessa hora houver polícia perto, a cena não aparece e não volta depois. Custo se errada: guardar no save se a cena já foi vista.
- **O Posto continua pagando mais por minuto** ($1.500 a cada 60 s contra $1.100 a cada 125 s). O museu compensa pelo que cai: a Planta do Pé de Cabra em 25% das vezes, 5 Peças sempre e um Decodificador Comum em 35%.

**Correções da revisão final do museu**
- **O prédio e a viatura apareciam enterrados até a metade na cena em quadrinhos.** O teste só olhava o ponto de apoio do modelo, não as peças; agora olha as peças num servidor de verdade.
- **O boneco podia ficar parado em vez de correr na cena.** Não foi reproduzido no servidor de teste, mas há relatos do mesmo erro no fórum do Roblox; a cena agora é montada já dentro da tela do jogador, que é o jeito seguro.
- **A câmera que apresenta o Posto começava dentro do museu.** Agora começa mais perto, em cima da pista (`Config.Cutscenes.Show.Near`).
- **O museu fechado mostra a placa "Reabre em 1:42"** no pedestal, como as lojas, e o golpe conta para o passo 2 do tutorial.

**O peso do mapa com o museu:** 9.834 das 10.000 peças de bloco; a pior vista continua a mesma (598.828 de 600.000, na ponta da zona 1, longe do museu); o mapa todo dentro das paredes ficou com 1.178.976 de 1.200.000 triângulos. A limpeza de peso é obrigatória antes da próxima novidade grande.

**Não conferido:** nada foi visto no Studio nem num celular de verdade. A tela dos símbolos, a cena em quadrinhos, o som e o boneco correndo estão na lista de teste do `LEIA-ME` (itens 69 a 72).

## Limpeza de peso (22/12/2026; a limpeza 1 publicada na v14, a 2 junto com a v16)

Duas limpezas separadas. A primeira é do código do jogo; a segunda é dos arquivos dos modelos.

**1. Os blocos escondidos agora são apagados** (`Swaps.luau`, com a regra em `CullRules.Leftover`)
- Cada enfeite do mapa nasce em blocos e vira um modelo 3D quando o servidor liga. Os blocos ficavam lá, invisíveis, ocupando a memória do celular. Agora só ficam os que têm função: os que seguram o jogador, os que marcam lugar (`Hitbox`, `Anchor`, `Hinge`, `Panel`) e os que carregam placa, luz, som ou atributo.
- Contado num servidor de verdade: o mapa ligado fica com 11.144 peças. Sem a limpeza seriam 17.588 (menos 37%).

**2. Os modelos perdem o que ninguém vê** (`art/blender/hidden.py` e `simplify.py`, chamados pelo `lowpoly.py` na hora de exportar)
- Saem as faces enterradas dentro de outra peça, coladas em outra ou viradas para o chão. A regra: se existe um lugar onde cabe a câmera (1 stud livre) e dali se vê a face, ela fica. Vidro, água e holograma não escondem nada; peça que gira ou abre nunca conta como parede.
- As curvas miúdas ficam com menos lados, até o ponto em que a superfície não sai do lugar mais que 1 pixel na distância normal de jogo (15 studs por dentro das lojas e casas, 30 na rua, 50 nas casas do bairro, 100 no horizonte). Itens de vitrine, relíquia e bichinhos não mudam de forma.
- A caixa, o nome e o número de peças de cada modelo ficam iguais, então nada muda de lugar.

**O peso agora** (com os modelos leves): pior vista 526.283 de 600.000 triângulos (era 598.828); dentro das paredes 1.033.824 de 1.200.000 (era 1.178.976); malha guardada 316.763 de 400.000 (era 354.990); horizonte 170.809 de 250.000 (era 180.790).

**Decisões**
- **Decisão P1: trava nova de 12.000 peças com o mapa trocado** (`test_leve.py`), ao lado da de 10.000 peças do gerador. Custo se errada: um número no teste.
- **Decisão P2: a tolerância é de 1 pixel numa tela de 1080 linhas.** O dobro disso já não se nota nas fotos de perto, mas cortaria pouco mais. Custo se errada: um número em `simplify.py` e rodar o `build_all.py`.
- **Decisão P3: as travas antigas (600.000 e as outras) ficam como estão**: o espaço que abriu é para a fuga, o ranking e as cinco lojas novas.

- **Decisão P4: o neon não esconde face nenhuma, e o chão conta 0,35 mais baixo que o pé do modelo.** As duas regras vieram de defeitos vistos nas fotos: um risco de sol no meio da sombra do poste e uma linha clara entre a parede da joalheria e a grama. Custo: uns 1.500 triângulos a menos de economia.

**Como foi provado:** 30.000 raios de câmeras sorteadas em cada um dos 199 modelos do mapa (5.970.000 ao todo) comparam o arquivo antigo com o novo. Sobraram só a flor do cacto (abaixo), dois vãos internos sem saída, onde a câmera não chega (TorreNeon e Holofote), e raios soltos (1 ou 2 em 30.000). Doze fotos do mapa, mais oito de manhã e de tarde, mudam no máximo 0,12% dos pontos.

**Correção que veio junto:** a florzinha rosa do cacto, no arco da zona 3, está do avesso no jogo publicado (dá para ver por dentro dela). O arquivo novo já sai certo.

**Publicada em 23/12/2026, junto com a v16:** 191 modelos ganharam uma versão nova no Roblox, com a mesma ID (de 358.416 para 319.515 triângulos somados, com as mesmas peças e o mesmo tamanho). Todos aprovados; `models_check` e `swaps_check` sem falha depois da troca. Os arquivos de antes estão no Git (commit anterior ao 702fdf9), para voltar atrás se precisar.

**Não conferido:** nada foi visto no Studio nem num celular de verdade; o ganho de velocidade não foi medido.

## Telas, lote 1 (22/12/2026, publicado na v14)

Toque, Ferro-Velho, cartão da entrega e painel da Base. O Codex tinha começado este lote; o trabalho dele entrou inteiro num commit e as duas versões foram juntadas.

**O que veio do Codex:** a ligação única de cada botão (dedo, mouse, teclado e controle sem comprar duas vezes), a borda de foco do controle, o fechar suave com o foco voltando para quem abriu, a janela curta depois de comprar com "Comprando…", a porta de aço com pular, a loja em pé no celular, a espera da câmera na primeira entrega, a linha "Menos movimento" e a área de toque de 45 pixels.

**O que ficou diferente do que ele fez, e por quê**
- **Decisão T1: a escala automática das telas continua.** Ele a tinha desligado na loja, e a letra ficava miúda numa tela grande.
- **Decisão T2: o botão afunda por dentro (UIPadding), sem mudar de posição.** Mover o botão brigava com as listas e com os painéis que o trocam de lugar.
- **Decisão T3: botão cinza responde.** Toca o som de "não" e diz o que falta, em vez de ficar mudo.
- **Decisão T4: o cartão da entrega fica na coluna dos avisos.** Numa altura fixa ele podia cobrir o objetivo e a faixa do estoque.
- **Decisão T5: só a primeira entrega da vida do jogador espera a câmera.** Antes, todo mundo esperava 0,7 s na primeira entrega de cada visita.
- **Decisão T6: o som das telas tem módulo próprio (`UISound`)**, sem depender dos efeitos do mundo.
- **Decisão T7: a loja é uma arma por vez**, com a carta em 3D, a comparação com a melhor que o jogador tem e um botão só. Custo se errada: refazer a arrumação; as regras (`ShopView`) ficam.
- **Decisão T8: os ícones da Base foram feitos no Blender** (`art/icones_base.py`), sem gastar crédito.
- **Decisão T9: os sete sons das telas foram feitos por conta** (`art/sons/ui.py`, só senos e ruído), a -24 LUFS, mais baixos que os efeitos do roubo. O de comprar continua sendo o "tchaching" que já existia.

O servidor não mudou: preço, prêmio, distância e tempo continuam decididos por ele.

**Conferido:** `screens_check.py` num servidor do Roblox de verdade, com dublês; as fotos são um estudo desenhado fora do Roblox a partir das telas montadas lá.

**Não conferido:** nada foi visto no Studio, num celular de verdade nem com controle. No relatório do Codex, a seta do controle não moveu o foco no simulador: testar com um controle de verdade.

**Publicado na v14 (22/12/2026)**, com o sim do dono, junto com a limpeza 1. As cinco imagens da Base e os sete sons (`som_ui_*`) foram enviados ao grupo, aprovados pelo Roblox e carregam no jogo publicado. Conferido no ar: o código igual ao do arquivo (100 de 100), `game_check` 243 ok, `screens_check` 24 ok, `museum_check` 24 ok, `museum_ui_check` 37 ok, `police_check` 20 ok.

## Telas, lote 3 (22/12/2026, publicado na v15)

Rota, celular com a lista de golpes, cantos do HUD e Ajustes. Só tela: o servidor, os prêmios, os tempos, a polícia e os saves não mudaram.

- **Decisão U1: um guia só para o tutorial e para o jogo (`Wayfinder`).** As setas do chão e o marco são os mesmos; o facho de luz do tutorial saiu. O caminho anda pela avenida e pela calçada (`Shared/RouteRules`), não em linha reta por dentro dos prédios.
- **Decisão U2: com o malote na mão a rota é sempre a base**, sem X para fechar, e o relógio das lojas sai do topo. A polícia atrás deixa o cartão vermelho.
- **Decisão U3: quando o tutorial acaba, a rota marca sozinha o melhor golpe para as armas da pessoa.** Depois disso só marca o que ela escolher no celular.
- **Decisão U4: a arma do celular é a recomendada (a da placa da loja), não uma exigência.** Por isso "OK" ou "Ideal", nunca "Falta". O Museu ganhou uma sugerida (Taco de Madeira), só para a ordem das sugestões.
- **Decisão U5: loja fechada ou em espera não traça rota**; o celular diz quanto falta. O tempo mostrado é o do servidor.
- **Decisão U6: "Setas do caminho" nos Ajustes apaga só o chão.** O cartão e o marco ficam. A escolha vale para a visita, como as outras chaves, e não entra no save.
- **Decisão U7: atalhos P no teclado e seta para baixo no controle.** A seta para cima ficou livre porque, até onde sei, abre os gestos do Roblox (não conferido).
- **Decisão U8: com o celular em pé, o topo do meio desce para baixo das duas colunas do HUD.** No lugar antigo, o cartão cobria a carteira.
- **Decisão U9: quatro desenhos novos feitos no Blender** (`celular`, `ajustes`, `opiniao`, `museu`), sem gastar crédito. Enviados ao grupo e aprovados pelo Roblox antes de publicar.

**Conferido:** `screens_check.py` num servidor do Roblox de verdade, com dublês (38 ok). As fotos são um estudo desenhado fora do Roblox a partir das telas montadas lá; as duas da avenida juntam a prévia do mapa com as setas nas posições que o `RouteRules` calcula.

**Não conferido:** nada foi visto no Studio, num celular de verdade nem com controle, e o peso das setas a cada quadro não foi medido.

**Publicado na v15 (22/12/2026)**, com o sim do dono. Conferido no ar: o código igual ao do arquivo (105 de 105), `game_check` 243 ok, `screens_check` 38 ok, `museum_check` 24 ok, `museum_ui_check` 37 ok, `police_check` 20 ok.

## Fuga (23/12/2026, publicada na v16)

Bomba de fumaça, casca de banana e skate (aba FUGA do Ferro-Velho), lixeiras e arbustos de se esconder, túnel dos bueiros, animações do corpo e as cenas curtas. Prêmios, tempos de roubo, polícia e saves antigos não mudaram; o save ganhou o campo `Escape`, com padrão vazio.

- **Decisão F1: a fuga nunca é roubo sem risco.** Usar a fumaça ou entrar num esconderijo solta o caixa ou o item que a pessoa estava segurando. Quem já está com o malote continua com ele.
- **Decisão F2: só se esconde quem não está sendo visto.** Com um policial a menos de 8 studs, o esconderijo recusa e avisa.
- **Decisão F3: ninguém fica escondido para sempre.** São no máximo 20 segundos, e o mesmo lugar espera 30.
- **Decisão F4: quem decide é o servidor.** O preço, a quantidade, a distância, o tempo e quem está sumido são dele; a tela só pede.
- **Decisão F5: as lixeiras de se esconder são as que já estavam na calçada**, trocadas por um modelo maior e com a tampa aberta, viradas para a rua. A regra de ficar a 6 studs da pista dos pedestres vale só para os arbustos novos.
- **Decisão F6: os sons da fuga e das pancadas são baixos de propósito** (perto de -24 LUFS; os do roubo ficam em -18). Ninguém ouviu ainda: só foram medidos.
- **Decisão F7: cada animação, efeito e cena tem um lugar para a versão do dono** (VFX Studio, Moon Animator ou o editor do Roblox). O passo a passo está em `docs/animacoes-do-dono.md`.

**Conferido:** num servidor do Roblox de verdade, com dublês no lugar dos jogadores (`escape_check.py` e a parte das animações do `screens_check.py`).

**Não conferido:** nada foi visto no Studio, num celular de verdade nem com um controle na mão. As fotos são da prévia.

## Ranking dos mais ricos (23/12/2026, publicado na v16)

Lista do canto com o dinheiro, dois painéis na praça (os mais ricos e os que mais ganharam na semana), boneco de coroa do primeiro lugar e aviso do Top 10. Prêmios, preços e tempos não mudaram; o save ganhou um campo novo (`Week`), com padrão.

- **Decisão RK1: "Dinheiro" é a carteira mais o cofre da base.** Assim recolher o cofre não muda a posição, e ser roubado muda.
- **Decisão RK2: a semana conta só dinheiro ganho** (entrega, parte da invasão, renda da base). Devolução de roubo, recolher o cofre e gasto não contam. Vira na segunda-feira, à meia-noite de Brasília; a lista da semana passada fica guardada, sem uso.
- **Decisão RK3: a lista do canto é a do Roblox**, com uma coluna só. Para ela não cobrir o HUD, no computador e no tablet os contadores de decodificadores e peças foram para baixo dos botões da esquerda. No celular ficaram onde estavam.
- **Decisão RK4: as contas de teste ficam de fora por número** (`Config.Ranking.Exclude`, hoje vazio): não são gravadas, não aparecem e não geram aviso.
- **Decisão RK5: a primeira leitura não avisa ninguém**, nem a primeira de uma semana nova: senão, todo servidor que liga anunciaria os dez.
- **Decisão RK6: os painéis ficam em 85% do tamanho do modelo**, perto do disco da estrela, para os dois caberem à vista dele sem entrar nos caminhos. Quem tem base entra no jogo direto nela, então vê os painéis quando passa pela praça.
- **Decisão RK7: o boneco usa a roupa pública da conta, sem chapéu** (a coroa vai no lugar). Se o Roblox não mandar a roupa em `Config.Ranking.Statue.Timeout` segundos, entra um boneco dourado simples, e o jogo tenta a roupa de novo na próxima leitura.
- **Decisão RK8: conferências ao vivo e Studio usam DataStores de nome terminado em `_check`.** Nunca mexem no ranking de verdade.

**Pendências**
- Enviar os modelos `PainelRanking` e `Coroa` ao Roblox e pôr os números em `Config.Models`. Com 0, o jogo mostra a versão em blocos.
- Pôr o número das contas de teste em `Config.Ranking.Exclude` antes de publicar.
- O peso da roupa do primeiro lugar depende da conta e não entra na conta de triângulos dos testes.

**Conferido:** num servidor do Roblox de verdade, com dublês no lugar dos jogadores: `ranking_check` 24 ok, `game_check` 245, `screens_check` 39, `guards_check` 120, `police_check` 20, `terrain_check` 144, `swaps_check` e `models_check` sem falha. As folhas 59 a 61 são da prévia, posadas.

**Não conferido:** nada foi visto no Studio nem num celular de verdade. A lista de jogadores do Roblox nas fotos é um desenho; o tamanho real dela ao lado do HUD precisa ser olhado no jogo.

## Lojinhas (23/12/2026, publicadas na v16)

Cinco lojas pequenas para roubar, uma por zona: Padaria, Sorveteria, Brinquedos, Arcade e Relojoaria. As cinco lojas grandes, o Museu, o tutorial (que começa na Pastelaria), os preços e os saves não mudaram.

- **Decisão L1: um golpe rápido, que paga menos.** Segurar E leva 60% do tempo da loja grande da zona e o caixa paga de 53% a 58% do dela. Por minuto, a loja grande sempre rende mais (um teste prende isso em cinco contas). Custo se errada: baixo, são números do `Config.SmallShops`.
- **Decisão L2: 2 roubos de caixa por rodada** (a loja grande, 3), no mesmo relógio de 5 minutos, e três itens nos pedestais: Comum, Raro e Épico. Sem Lendário e sem segurança próprio; o alarme chama a polícia da zona.
- **Decisão L3: o E alcança 7 studs dentro da lojinha** (10 nas grandes): o prédio é pequeno e, com 10, dava para pegar um item pelo lado de fora da parede.
- **Decisão L4: o celular mostra os treze golpes, mas a sugestão continua sendo só entre os oito de antes.** As lojinhas levam a etiqueta RÁPIDO.
- **Decisão L5: as lojinhas entraram no lugar de enfeites.** Saíram duas casinhas do Bairro, um quiosque e quatro coqueiros da Praia, uma lixeira do Deserto, o estacionamento da Cidade Neon e um trecho do jardim do Bairro Nobre. Nada mais mudou de lugar (o `test_smallshops_map.py` prende a lista). O mapa ficou com menos peças que antes: 9.802 (eram 9.834).
- **Decisão L6: no celular, cada lojinha tem o seu desenho** (veja a K8). Antes as cinco usavam o malote.
- **Decisão L7: o relógio do telhado da Relojoaria fica parado.** Só a torre do relógio marca a hora do dia.

**Enviado ao Roblox:** os 35 modelos das lojinhas (telhado, fachada, dois móveis e três itens de cada), todos aprovados.

**Não conferido:** nada foi visto no Studio nem num celular de verdade. As fotos são da prévia do mapa.

## Kit de telas desenhado (23/12/2026, publicado na v16)

Todas as telas trocaram o retângulo liso por peças desenhadas: contorno de nanquim torto, sombra chapada, pincelada de luz e pontinhos de quadrinho. Botões, cartões, abas, balão de fala, painéis, avisos, os botões do canto e a barra da fuga usam as mesmas 23 imagens de `art/kit` (desenhadas por `art/kit/pecas.py`). Preços, prêmios, tempos, textos e toques não mudaram.

- **Decisão K1: as imagens só pintam; quem manda continua sendo o botão.** O `Skin.luau` veste o botão que já existia: a cor de fundo e a do contorno pintam as imagens. Nenhuma tela foi refeita do zero.
- **Decisão K2: se alguma imagem do kit não baixar, nada é vestido** e a tela fica com o desenho de antes, inteiro. Nunca aparece meio botão.
- **Decisão K3: o título de cada painel é uma plaquinha torta** que passa um pouco da beira. No celular do jogo ela fica dentro da tela.
- **Decisão K4: texto de botão em Bangers** (a letra dos títulos); números e textos longos continuam nas letras de antes, que se leem melhor pequenas.
- **Decisão K5: botão indisponível fica cinza e sem brilho**, para não parecer que dá para apertar.
- **Decisão K6: "ASSALTO!" e "ESCAPOU!" ganharam um estouro de quadrinho atrás.**
- **Decisão K7: as placas do mundo (chão da base, avisos em cima de portas) continuam lisas**: elas cortam o que passa da beira, e o contorno torto sairia comido.
- **Decisão K8: as cinco lojinhas têm ícone próprio na lista do celular** (antes as cinco mostravam o malote). É a fachada do mapa, mais estreita, com o marco do telhado aumentado para se ler pequeno (`art/icones_base.py`). As 5 imagens estão no Roblox.

**Conferido:** num servidor do Roblox de verdade, `screens_check` 72 ok (o kit veste, a cor acompanha, sem as imagens fica o desenho antigo e as bordas cabem em todos os tamanhos). `test_kit.py` prende as medidas das peças. As 22 imagens usadas estão aprovadas no Roblox (o cadeado está desenhado e ainda não é usado).

**Não conferido:** as fotos são um estudo de composição, desenhado fora do Roblox a partir da árvore de cada tela. Falta olhar no jogo, principalmente num celular pequeno: a grossura do contorno quando a tela encolhe segue o que outros criadores relatam, não um documento do Roblox.

## Versão 16 (23/12/2026)

**Publicada às 0h de Brasília**, com o sim do dono: fuga, ranking dos mais ricos, cinco lojinhas, animações e cenas, 19 sons, o kit de telas e os modelos leves.

**Conferido antes:** os 44 arquivos de teste sem falha, Lune 51 ok, selene sem erro.

**Conferido no ar:** o código igual ao do arquivo (120 de 120); os 454 arquivos do jogo aprovados pelo Roblox; `game_check` 246 ok, `screens_check` 72, `terrain_check` 144, `guards_check` 120, `museum_ui_check` 37, `museum_check` 24, `ranking_check` 24, `escape_check` 24, `police_check` 20, `smallshops_check` 19 e as outras sete conferências sem falha. O `escape_check` agora entra nos 23 esconderijos e nos 8 bueiros do mapa de verdade.

**Não conferido:** ninguém abriu o jogo no Studio nem num celular para esta versão, ninguém ouviu os sons novos, e o desempenho não foi medido.

## Natal (23/12/2026, publicado na v17)

Evento de 23 de dezembro a 6 de janeiro (`Config.Natal`): árvore gigante no lugar do chafariz, varais de luz, bengalas e bonecos de neve, neve no chão, nas copas e nos telhados, neve caindo em todas as zonas menos no Vulcão, gorro nos bichinhos e o Ladrão Noel com um presente por dia. O save ganhou o campo `Natal`, com padrão vazio; os outros prêmios, preços e tempos não mudaram.

- **Decisão N1: a data liga e desliga sozinha, uma vez por servidor.** Um servidor aberto na virada do dia 7 para de dar presente e fica com o cenário até fechar; os que abrem depois já vêm sem o Natal.
- **Decisão N2: o presente acompanha cada jogador.** O dinheiro é igual a 3 minutos da farm dele. São cinco presentes em roda; o quinto vale o triplo e traz um Decodificador Raro. Quem falta um dia não perde a conta.
- **Decisão N3: quem decide é o servidor:** o dia (que vira à meia-noite de Brasília), a distância, o tutorial terminado e o pagamento, uma vez por dia.
- **Decisão N4: sem a árvore (se o modelo não baixar), o chafariz fica** e os varais não entram.
- **Decisão N5: com gráficos baixos, cai metade da neve, os bichinhos ficam sem gorro e as luzes da árvore ficam apagadas.**
- **Decisão N6: no evento a praça toca o som de fundo do bairro**, porque a árvore está no lugar do chafariz. A caixinha de música é o refrão de Jingle Bells (domínio público), com arranjo nosso.
- **Junto, fora do Natal:** o alarme no telhado das lojas era um cubo; agora é uma lâmpada redonda numa base escura.

## Versão 17 (23/12/2026)

**Publicada de manhã cedo**, com o sim do dono: o Natal (6 modelos, 2 imagens e 2 sons novos) e a lâmpada redonda do alarme.

**Conferido antes:** os 48 arquivos de teste sem falha (864 testes), Lune 53 ok, selene sem erro.

**Conferido no ar:** o código igual ao do arquivo (124 de 124); os 464 arquivos do jogo aprovados pelo Roblox; `game_check` 247 ok, `terrain_check` 144, `guards_check` 120, `screens_check` 98, `natal_check` 38, `museum_ui_check` 37, `museum_check` 24, `ranking_check` 24, `escape_check` 24, `police_check` 20, `smallshops_check` 19, `anim_check` 18 e as outras sete conferências sem falha.

**Não conferido:** ninguém abriu o jogo no Studio nem num celular para esta versão, o desempenho não foi medido, e segurar E no Ladrão Noel com um jogador de verdade não foi testado.

## Loja de Robux (23/12/2026, no código da v18, ainda sem vender dentro do jogo)

Quatro vendas, todas de enfeite. Ninguém fica mais forte, mais rápido nem mais rico por pagar.

| Item | Robux | O que dá |
|---|---|---|
| VIP | 149, uma vez (passe) | nome dourado no chat e na placa da base, e a pose do VIP |
| Skate de estilo | 99, uma vez (passe) | cinco pinturas com rastro para o skate do Ferro-Velho |
| Festa na Avenida | 49, cada vez (produto) | 25 s de fogos e confete para o servidor inteiro, com o nome de quem comprou |
| Servidor privado | 49 por mês | jogar só com os amigos; compra-se na página do jogo |

- **Decisão L1: a loja só aparece quando houver algo à venda.** Os números dos passes e do produto ficam no `Config.Store`; com 0, o item não existe para o jogador, e com todos em 0 o botão LOJA some.
- **Decisão L2: quem decide é o servidor.** Ele pergunta ao Roblox quem tem o passe e só entrega a festa com o recibo do Roblox. Cada recibo vale uma festa: fica guardado no save, então repetir o aviso não dá outra.
- **Decisão L3: festa paga não se perde.** Se o jogador sair antes de ela tocar, toca quando ele voltar. Duas festas seguidas entram em fila.
- **Decisão L4: o estilo não dá o skate.** Quem não comprou o skate no Ferro-Velho (com dinheiro do jogo) vê isso escrito antes de comprar o estilo.
- **Decisão L5: o cartão do servidor privado explica onde comprar**, porque o Roblox não deixa vender isso de dentro do jogo.
- **Decisão L6: com gráficos baixos ou "Menos movimento", a festa tem menos foguetes** e o cartaz com o nome continua.
- **Decisão L7: um efeito do dono no `SkateTrail` vale só para o skate de sempre.** Quem comprou um estilo continua vendo o rastro dele.

**Feito em 23/12/2026, com o sim do dono:** as imagens e o som enviados, e o preço do servidor privado salvo em 49 Robux ao mês (só muda de 60 em 60 dias; ver a pendência na Versão 18).

**Falta para vender dentro do jogo:** a chave do Roblox ganhar Game Passes e Developer Products (leitura e escrita; hoje responde 403), criar os dois passes e o produto com os preços já aprovados, pôr os números e o `Private.On` no `Config.Store` e publicar. Até lá o botão LOJA não aparece.

**Não conferido:** nenhuma compra de verdade foi feita; ninguém ouviu o som dos fogos; o desempenho da festa num celular não foi medido.

## Versão 18 (23/12/2026)

**Publicada com o sim do dono:** as telas refeitas, a tela de carregamento, a cena de abertura e a loja de Robux (fechada, ver acima). Foram para o grupo 18 imagens e 1 som do jogo.

- **Decisão E1: a tela de carregamento nunca prende ninguém.** Sai quando o título está pronto, 12 s depois de o jogo carregar ou em 60 s de qualquer jeito; um erro nela tira a tela na hora.
- **Decisão E2: a cena de abertura (11 s) é só para quem chega pela primeira vez e dá para pular.**
- **Decisão E3: com a arte da capa no fundo, o logo sobe** para não tampar o ladrão, e desce para o lugar do logo do título na saída.
- **Página do jogo:** nome "[BETA] Avenida do Assalto" e descrição em português e inglês (`art/capa/pagina.md`). A linha de Natal sai depois de 6 de janeiro.

**Conferido antes:** 881 testes sem falha, Lune 56 ok, selene sem erro, os 483 arquivos do jogo aprovados pelo Roblox.

**Conferido no ar:** o código igual ao do arquivo (134 de 134) e as 22 conferências ao vivo. A do ranking falhou uma vez (a base rendeu acima da margem da própria conferência, 401 para um limite de 400) e passou ao repetir; a margem foi corrigida.

**Ícone e imagens da página (23/12/2026, com o sim do dono):** o Roblox só aceita imagens de "uso aberto" (Open Use: qualquer criador pode usar; não tem volta). As 5 foram enviadas assim (`creationContext.assetPrivacy = "OpenUse"`) e ligadas à página, conferidas na leitura pública. Números: ícone 130124680865999; Natal 95867504269320; golpe 134960232404364; base 78317439742403; fuga 112362050075157. As primeiras cópias das 5, restritas, ficaram no grupo sem uso.

**Capas de personagem grande (23/12/2026, com o sim do dono):** a 3ª e a 4ª imagem da página foram trocadas por `pagina_invasao.png` (113371679910298) e `pagina_roubo.png` (113622043862600), também de uso aberto, feitas pelo `art/capa/grandes.py`. No mesmo dia, também com o sim, a 1ª virou a `pagina_noel.png` (73894074816916). As antigas (Natal, base e fuga) ficaram guardadas.

**Depois de 6 de janeiro:** pôr a `pagina_roubo` em primeiro (`updateMask=previews` troca a lista inteira) e tirar a linha de Natal da descrição.

**Pendente:** gênero (vazio); o questionário de classificação e o público por idade (não dá para ler pela chave); o servidor privado tem o preço de 49 salvo, mas a leitura pública (`createVipServersAllowed`) ainda diz desligado.

**Não conferido:** nenhuma compra de verdade; ninguém abriu esta versão no Studio nem num celular ou computador de verdade; ninguém ouviu o som dos fogos; o desempenho não foi medido.

## Esteiras novas (v19) e o lugar novo do jogo (23/12/2026)

**O jogo mudou de lugar (o dono avisou):** agora é publicado na experiência 10768216418, lugar 72045209584971 (era o "Roube um Brainrot Ovo", da conta pessoal do dono). As ferramentas (`tools/smoke/luau_exec.py`, `tools/feedback/ler.py`, `tools/pacote/pacote.py`) já apontam para lá. O lugar antigo (10788648688) fica parado.

**A versão 397 de lá, conferida antes de mexer:** 133 de 134 scripts iguais aos da v18; o que muda é só o `Config`, com os três IDs da LOJA (VIP 2132713781, Skate 2128976122, Festa 3750728327), que agora estão no código. Os 275 modelos, 119 imagens e 49 sons, que são do grupo, carregam nesse lugar (o servidor de teste respondeu sucesso em todos).

**Achado para o dono:** quem usa o Roblox em inglês ou espanhol ainda vê o nome e a descrição do jogo antigo (a tradução salva na página); em português está certo.

**Esteiras:** 15 modelos (um a cada 5 ou 6 níveis), cada um com o corpo só dele (`art/blender/Esteiras.py`), uma luz a mais por nível, setas que rolam, peças que se mexem, "+10" a cada passo, placa de melhorar do lado e a comemoração de nível. Nenhum número de dificuldade mudou.

- A esteira não enchia para jogador de verdade, pela causa mais provável: o servidor lia o `MoveDirection`, que não chega direito do jogador. Agora a tela dele avisa que corre (`TreadmillRun`) e o servidor confere o lugar e o tempo.
- Os 15 modelos ficam em `ServerStorage > Models3D` (`ModelNames.ServerOnly`): cada tela recebe só as esteiras das bases daquela partida.
- Os 15 modelos e o ícone do tênis foram enviados e tudo entrou no ar na versão 401 do lugar, com o sim do dono (ver a última seção).
- **Não conferido:** nenhum jogador de verdade correu na esteira nova; nada foi visto no Studio nem num celular.

## Cena de abertura nova: a fuga da polícia (23/12/2026)

No lugar da cena de 11 s (Decisão E2), uma fuga de 15 s em seis quadros que termina na base da pessoa e vira o jogo sem corte: joalheria, avenida, casca de banana, helicóptero, bueiro e base. Continua só na primeira vez e com o Pular o tempo todo. Prêmio, tempo e save não mudaram.

- **Decisão A1: o boneco de verdade nasce atrás da cena.** O servidor é avisado de que o título acabou no primeiro quadro da base (9 s); o boneco chega escondido e parado e troca de lugar com o ator dentro de uma nuvem de fumaça. Se atrasar, a última imagem espera por ele até 5 s; depois disso o jogo segue do mesmo jeito.
- **Decisão A2: na primeira vez não há mais o botão JOGAR.** Ele só aparece se a cena não montar, der erro no meio ou não houver terreno para mostrar (e aí sai sozinho).
- **Decisão A3: nos quadros da base a viatura passa pelo gramado.** Não existe rua na frente das bases.
- **Decisão A4: os quatro primeiros quadros são no fim da tarde, com as luzes da rua acesas;** nos dois da base a hora já é a do jogo.
- O modelo `Helicoptero` foi enviado e a cena entrou no ar na versão 401 do lugar, com o sim do dono (ver a última seção).
- **Conferido:** no servidor do Roblox, os quadros (deitado, em pé, gráficos leves, menos movimento, sem policial no mapa) e o título inteiro em 14 situações (`tools/smoke/entrada_check.py --cena`).
- **Não conferido:** nenhum jogador de verdade entrou com ela; ninguém ouviu os sons; nada foi visto no Studio nem num celular; o desempenho não foi medido.


## Interface nova, máquinas, porta e cenas de roubo (24/12/2026, publicadas na versão 401 do lugar)

**Interface (estilo de brinquedo):** moldura grossa, botão com volume e ícone 3D em todas as telas (`Toy.luau`, `Skin.luau`, 60 imagens `toy_*` em `art/kit`). Tudo ficou menor, a velocidade foi para perto do dinheiro e a barra da esteira só aparece em cima dela. O menor texto tem 22 px na tela de referência e o menor botão 45 px.

**Máquinas de dinheiro:** 15 modelos (`art/blender/Maquinas.py`), um por nível (1 a 10) e cinco visuais extras que abrem com 10, 25, 50, 100 e 200 entregas. A máquina imprime notas de verdade (`MintFX`).

- **Decisão M1: o visual não muda a renda.** A conta continua a do nível (`Config.Farm`, igual). Quem confere a escolha é o servidor (`PurchaseRules`, "MintLook"); o save ganhou só o campo `MintLook` (0 = o do nível).
- **Decisão M2: melhorar sempre mostra a máquina nova**, e o visual escolhido volta para o do nível.

**Porta da casa e travas:** modelos `Porta`, `TravaFerro`, `TravaAco`, `TravaBlindado` e `TravaVazia`. O servidor diz quantas travas já soltaram (`LocksOut`), se há decodificador trabalhando (`LocksBusy`) e se a porta abriu (`DoorOpen`); a tela de cada um anima (`DoorFX`). Os tempos da invasão não mudaram.

**Botão de segurar:** desenhado por nós (`PromptUI`), com o anel enchendo e a tecla ou o toque certo de cada aparelho. Durante a câmera de cinema fica num lugar fixo no celular, para o dedo não perder o botão.

**Cenas de roubo:** uma por caixa (dez) e uma por raridade de item (sete). Nas lojas grandes, com vidro: Comum quebra no soco, Raro corta com maçarico e ventosa, Épico troca por um saco de areia, Lendário é o hacker (ver "Hacker na vitrine do Lendário"). Nas lojinhas: Comum pega de costas, Raro some com o pano de mágico, Épico pesca com a vara.

- O corpo, o caixa, o dinheiro e o vidro aparecem para todo mundo (`RobStage`); a câmera de cinema é só de quem rouba (`RobberyScene`), no primeiro roubo de cada jeito e depois a cada cinco, sempre com PULAR. Quem pula três vezes não vê mais nenhuma; com "Menos movimento", nunca.
- **Decisão C1: o servidor não sabe da cena.** Tempo de segurar, prêmio, alarme e polícia são os de antes; se a cena falhar, o roubo vale do mesmo jeito.
- **Decisão C2: a câmera nunca atravessa parede.** Se não há lugar de um lado, a cena entra espelhada; sem lugar nenhum, fica a câmera da pessoa.
- **Decisão C3: os momentos fortes têm nome para o VFX Studio** (`docs/animacoes-do-dono.md`). Sem o efeito do dono, vale o nosso.
- Quatro sons novos de vidro, feitos por conta (`art/sons/golpes.py`).
- **Publicada com o sim do dono (24/12/2026, 0h08 de Brasília, versão 401 do lugar 72045209584971):** tudo desta seção, as esteiras novas e a cena de abertura. Foram para o grupo 43 modelos, 61 imagens (as 60 do kit e o ícone `tenis`) e 4 sons, todos aprovados pelo Roblox. A LOJA de Robux está ligada: VIP, Skate e Festa têm ID; o servidor privado segue com `On = false`.
- **A versão 400, conferida antes de publicar por cima:** alguém salvou o lugar às 22h06; objeto por objeto e script por script, era igual à v18 com os três IDs da LOJA. Nada se perdeu.
- **Os modelos do grupo valem num jogo da conta pessoal?** No servidor do Roblox, os 108 arquivos novos abriram nesse lugar, e modelos de outras pessoas foram recusados: a permissão é mesmo conferida ali, e a nossa passa (o dono do grupo é o dono do jogo). Falta ver num servidor com jogador.
- **Conferido antes:** os testes do código sem falha, Lune 61 ok, selene sem erro, `models_check` 1.579 ok, e os 17 filmes de estudo vistos quadro a quadro.
- **Conferido no ar:** o código igual ao do arquivo (158 de 158 scripts) e as 29 conferências ao vivo de `tools/smoke`.
- **Não conferido:** nenhum jogador de verdade viu as cenas; nada foi visto no Studio nem num celular; ninguém ouviu os sons; o desempenho num aparelho não foi medido. O VFX Studio não foi usado: ele só abre no computador do dono.

## Consertos do celular (24/12/2026, publicados na versão 402 do lugar)

O dono jogou no celular e mandou uma foto do primeiro roubo: uma placa amarela gigante cobria a tela, e a placa "LOJAS CHEIAS" tomava o meio do topo.

- **A placa gigante era a moldura do marco da casinha.** O estilo novo (`Skin`) trocava o fundo do disco do marco por uma moldura e a aumentava na proporção do canto. O disco tem canto de 999 px, então ela crescia 27 vezes. Disco (canto maior que `MAX_RADIUS`) não vira mais cartão, e nenhuma moldura passa desse tamanho. As conferências antigas não pegavam porque mediam os botões e os cartões, não o marco.
- **Decisão R1: o relógio das lojas fica no canto de cima, à direita, na linha dos botões do Roblox**, sem placa: o tempo e, dentro de uma zona, o desenho de cada loja com as moedas do estoque (o nome saiu; FECHADA continua escrito). O meio do topo fica só para o tutorial, a rota e os avisos. A faixa vem do próprio Roblox (`TopbarSafeInsets`), que desvia dos botões dele e do recorte da câmera do aparelho.
- Prêmios, tempos, save e o resto das telas não mudaram.
- **Publicada com o sim do dono (24/12/2026, 13h14 de Brasília, versão 402 do lugar 72045209584971).** Nenhum arquivo novo foi enviado ao Roblox.
- **Conferido antes:** a suíte inteira, Lune e selene sem falha; no servidor do Roblox, as telas (`screens_check`, com duas conferências novas: nenhuma moldura gigante e o relógio dentro da faixa em seis telas), a loja, o Natal, a entrada, o museu, o botão de segurar, o ranking e as regras do jogo. A conferência nova, rodada no código antigo, acusa a placa gigante.
- **Conferido no ar:** o código igual ao do arquivo (158 de 158 scripts) e as 29 conferências ao vivo de `tools/smoke`.
- **Não conferido:** o conserto num celular de verdade.

## Começo mais rápido (24/12/2026, publicado na versão 403 do lugar)

Para quem é novo: velocidade 30 até a primeira entrega e 20 notas no chão, da base até o caixa da Pastelaria. O primeiro roubo fica pronto em 29,9 a 30,9 s depois de entrar, conforme a base (antes, 40,3 a 42,2 s): 15 s de abertura, 356 a 387 studs de corrida e 3 s segurando o caixa. A primeira entrega sai entre 45,7 e 48,1 s. Os números ficam em `Config.Start`; as contas, em `Shared/StartRules`; o servidor, em `Game/Newcomer`; a tela, em `StartTrail`.

- **Decisão V1: o turbo é do servidor e acaba na primeira entrega.** A velocidade volta na hora à da esteira, e um aviso diz como correr assim de novo. Quem já entregou alguma vez nunca tem turbo. Preço, prêmio, polícia e tempo de segurar não mudaram.
- **Decisão V2: as notas valem $40 no total, menos que o primeiro roubo ($60).** O servidor paga cada uma pela posição do jogador, uma vez por save (campo novo `Trail`, um número; quem já joga começa com 0). Pular de um lugar para outro não varre o caminho.
- **Decisão V3: ele nasce virado para a rua** até roubar o caixa; depois, para a casa, como antes.
- **Decisão V4: as notas ficam em cobra** (até 4 studs do meio, só nos trechos retos): em linha reta, o corpo escondia a fila inteira.
- **Decisão V5: a porta da Pastelaria abre a 20 studs** (`Config.ShopDoors.TutorialReach`) para quem está no tutorial. Com os 8 de antes, ele bateria no vidro correndo a 30. (Desde 25/12/2026 são 24 studs, porque ele corre a 36.)
- O modelo `NotaChao` foi enviado ao grupo em 24/12/2026, com o sim do dono, e abre na experiência do jogo (ID em `Config.Models`). Se um dia ele não carregar, o jogo usa uma nota de peças do mesmo tamanho.
- **Publicado com o sim do dono (24/12/2026, 13h39 de Brasília, versão 403 do lugar 72045209584971).** O código no ar é igual ao do arquivo (161 de 161 scripts) e as 30 conferências ao vivo de `tools/smoke` passaram.
- **Conferido no servidor do Roblox:** o turbo ligando e desligando, as notas pagas uma vez só, o pulo de lugar, a porta, a abertura, as telas (pílula e TURBO sem encostar em nada) e os 140 lugares das notas no mapa, nas sete bases. O `comeco_check.py` roda o começo inteiro, com o servidor e a tela ligados um no outro.
- **Não conferido:** nenhum jogador de verdade correu a trilha; ninguém ouviu o som das notas; nada foi visto no Studio nem num celular; o desempenho num aparelho não foi medido.

## Cofre da noite (24/12/2026, publicado na versão 406)

Com a pessoa fora, o cofre enche até o limite da casa, como sempre. Depois de cheio, a máquina continua a 5% do ritmo num cofre à parte, por até 8 horas. Os números ficam em `Config.NightVault`; as contas, em `Shared/NightRules`; o servidor, em `Game/NightVault`; o cartão, em `NightCard`; a fila dos cartões, em `ScreenTurn`.

- **Decisão N1: uma noite inteira vale 24 minutos da máquina, em qualquer nível.** O freio é um número só, `Share` (0,05 de 8 horas). A renda sai sempre do `Config.Farm`: se a máquina mudar de preço ou de renda, a noite acompanha sozinha, e nenhum texto ou teste daqui guarda valor em dólar dela.
- **Decisão N2: o relógio nunca tira nem multiplica dinheiro.** Hora que volta para trás ou salto estranho conta zero ou, no máximo, as 8 horas. Entrar de novo sem ter salvado refaz a mesma conta, não soma outra.
- **Decisão N3: pegar paga uma vez.** O valor sai do cofre da noite e entra na carteira na mesma alteração do perfil. O bônus de dinheiro ("Farm") entra na hora de pegar (o Roblox só confirma o passe 2x depois da entrada), como na máquina.
- **Decisão N4: um cartão por vez:** a abertura, o presente do Natal, o cofre da noite e os carimbos esperam a mesma vez (`ScreenTurn`, o das missões). Com a noite e os carimbos na fila, a noite abre primeiro.
- **Decisão N5: o Caramelo, vira-lata da rua, é o vigia.** O desenho `vigia` (`art/icones_base.py`; o nome `caramelo` é do ícone das missões) ainda não foi enviado ao Roblox: sem ele, o cartão mostra só o cofre.
- **Conferido no servidor do Roblox** (`noite_check.py`, 32 linhas): as contas, os relógios estranhos, 20 pedidos pagando uma vez, o passe 2x confirmado depois da entrada, só-leitura e saída sem perder nada, o cartão nos seis tamanhos, a fila com o Natal e os textos em inglês.
- **Não conferido:** ninguém ouviu os sons, nada foi visto no Studio nem num celular de verdade, e nenhum jogador passou uma noite fora.

## Estante de relíquias (24/12/2026, publicada na versão 406)

Os 41 itens de vitrine das dez lojas viram coleção. A lista sai sozinha do `LootSpots` e do `SmallLootSpots` (`Shared/TrophyRules`); o servidor guarda e paga em `Game/Trophies`; as miniaturas são desenhadas no aparelho de cada um (`TrophyShelf`); a página é o `ShelfPanel`, aberta pelo botão COLEÇÃO da casa, no painel da BASE. Os números ficam em `Config.Trophies`.

- **Decisão E1 (trocada no mesmo dia, a pedido do dono): o lugar é na parede do salão da casa por dentro** (`HomeLayout.Shelf`). Com `Config.Home.On = false` ela volta para a rua, à direita da porta (`Config.Trophies.At`). Só uma caixa invisível segura quem anda. O que a pessoa entregou lá fora chega voando quando ela entra em casa, um atrás do outro.
- **Para os pedestais do salão:** `TrophyRules.Top(texto, n)` devolve os que mais valem, do mais caro para o mais barato, cada um como `{ Trophy, Finish, Worth }`. O valor é o da entrega (dourado 2,5 vezes, arco-íris 6, com o teto dos itens dourados).
- **Decisão E2: a estante começa na gambiarra e vai ficando chique.** Cada fileira tem duas caras (tábua torta, prancha rachada e telha viram balcão, píer, borracharia, neon e joalheria) e um enfeite próprio: pipa, guarda-sol, cacto de óculos, orelhão e coroa. A placa é escrita à mão.
- **Decisão E3: o prêmio da fileira é um caixa de loja grande da zona, uma vez na vida.** Fica abaixo de uma viagem de roubo e fora do bônus de dinheiro.
- **Decisão E4: quem já joga começa com ela vazia.** O save guarda quantas entregas a pessoa fez, não quais.
- **Decisão E5: um troféu aceita acabamento** (`TrophyRules.Finish`: normal, Ouro, ArcoIris). A entrega traz `Shine`; só melhora, nunca piora. As cores são as da vitrine (`ShineRules`).
- **Peso no celular:** dentro de casa só existe a estante do salão em que a pessoa está, e da rua nenhuma. Na rua (casa por dentro desligada), no máximo três de cada vez, e com gráficos leves só a própria. Sombra só na própria. As miniaturas usam os modelos que já existem. O teste do peso do mapa (`test_swap_triangle_budget`) não conta a estante: 7.616 triângulos, uma malha só para as sete bases.
- **Falta enviar ao Roblox** (com o sim do dono): o modelo `Estante` (7.616 triângulos; sem ele, uma estante de tábuas de peças) e as imagens `toy_trofeus`, `toy_prateleira_pobre` e `toy_prateleira_rica` (sem elas, bolinhas da cor da raridade e madeira lisa).
- **Conferido no servidor do Roblox** (`estante_check.py`, 44 linhas): item por item até fechar tudo, cada prêmio pago uma vez, save que não grava, miniaturas no lugar e sem encostar uma na outra, o voo do troféu novo, o lugar no salão e na rua, os vizinhos, gráficos leves, menos movimento, a página em sete telas e a tábua no cartão da entrega.
- **Não conferido:** o desenho dos modelos dentro do Roblox (na conferência eles são caixas do mesmo tamanho), os sons, o desempenho num celular de verdade e nada foi visto no Studio.

## Ficha limpa, o renascer (24/12/2026, pronta no ramo `base-nova`, DESLIGADA)

Quem já comprou tudo que a base vende paga a taxa do cartório, zera a ficha e recomeça com mais dinheiro para sempre. As regras ficam em `Config.Rebirth`; as contas, em `Shared/RebirthRules`; o servidor, em `Game/Rebirth`; a tela, em `RebirthPanel`; o ouro no boneco, em `GoldLook`. Com `Enabled = false` não existe botão, bônus nem peça de ouro: o jogo é o de antes.

- **Decisão F1: só depois de tudo no máximo, e cada vez mais caro.** Casa 4, cerca 3, máquina 10 e a taxa: $1M, $4M, $12M, $25M e $50M. Travas, armas e esteira não são exigidas (dá para pedir em `Need`).
- **Decisão F2: o que fica é o que a pessoa conquistou ou comprou de verdade:** estante, esteira, fôlego, compras em Robux, missões, presentes, ranking e estatísticas. O dinheiro deixado para trás continua contando no painel dos mais ricos (`Rebirth.Left`).
- **Decisão F3: +25% por vez, até cinco** (1,25 a 2,25 vezes), pelo `Game/Bonus` ("Renascer"): vale no roubo e na máquina, e não vale em missão, presente nem prêmio da estante.
- **Decisão F4: a troca é inteira ou não é.** O servidor monta todos os campos novos e escreve de uma vez, sem parar no meio. Um save nesse instante grava a ficha velha inteira ou a nova inteira. O spec derruba o DataStore em cada ponto e confere.
- **Decisão F5: segurar 2 s, contado pelo servidor.** A tela avisa quando o dedo encosta e quando o carimbo bate; pedido solto, cedo demais, de fora da base ou com malote na mão não faz nada.
- **Decisão F6: o prêmio é para os outros verem.** Uma peça de ouro por vez, do cordão do pastel ao Caramelo no ombro, e o nome dourado na placa da base. Só nas oito pessoas mais perto (três com gráficos leves). Some junto com o corpo no esconderijo. Onde a fantasia da loja já tem peça, vale a da loja.
- **Tempo de cada uma** (conta do simulador, jogador normal com as ideias novas rendendo 25% a mais, com a máquina e a base mais caras de 24/12): 9 h até a primeira e 7, 7, 7 e 10 h para as outras; 41 h no total. Com o dinheiro 2x comprado, 23 h. A máquina é quase todo o preço da volta: mudou o `Config.Farm`, a conta tem de ser refeita.
- **Falta enviar ao Roblox** (com o sim do dono): os modelos `OuroCordao`, `OuroPochete`, `OuroOculos`, `OuroChinelo`, `OuroCaramelo` e `OuroCarimbo` (sem eles, formas simples do mesmo tamanho) e a imagem `toy_ouros` (sem ela, a ficha fica sem as figurinhas).
- **Conferido no servidor do Roblox** (`renascer_check.py`, 52 linhas): a troca com a base de verdade, os pedidos fora de hora, o bônus, as peças no boneco grande, no antigo e com fantasia, o carimbo gigante, a ficha em sete telas, soltar antes e a recusa do servidor. Com a casa por dentro (`renascer_salao_check.py`, 14 linhas): a pessoa carimba dentro do salão, sai para a rua sem ficar presa, entra na casa pequena, e a estante e as redomas continuam com o que ela roubou.
- **Não conferido:** o desenho dos modelos dentro do Roblox, os sons, a foto da pessoa na ficha, um celular de verdade e nada foi visto no Studio.

## Loja de Robux nova (24/12/2026, no código, fechada: os itens novos estão sem ID e não aparecem)

O dono disse que VIP, Skate e Festa são difíceis de vender e pediu para vender velocidade e dinheiro. Os preços são propostas: quem aprova e cria no Roblox é o dono.

| Item | Robux | Tipo | O que dá |
|---|---|---|---|
| DINHEIRO 2x | 199 | passe | dobra o que rouba e o que a máquina imprime, para sempre |
| TREINO 2x | 149 | passe | a esteira enche em dobro, para sempre |
| TURBO 2x | 29 | produto | corre em dobro por 10 minutos; com o malote nas costas, a velocidade normal |
| KIT DO LADRÃO | 79 | passe | Ninja da Laje, rabiola, dança do pombo e um TURBO (separado, 186) |
| VOVÓ DO CRIME, NINJA DA LAJE, VIRA-LATA CARAMELO | 69 cada | passe | fantasia por cima do boneco da pessoa |
| BRITADEIRA, SANFONEIRO, POMBO DE PRAÇA, BONECO DE POSTO | 49 cada, 129 as quatro | passe | danças da roda (VENTILADOR e VARAL são de graça) |
| RABIOLA, TROCO VOANDO | 39 cada | passe | rastro de quem corre |
| VIP (já existe) | 149 | passe | agora também +25% de dinheiro e a dança DONO DA RUA |
| SKATE (já existe) | 99 | passe | agora o skate do jogo vem junto |
| FESTA 2x (já existe) | 49 | produto | agora são 5 minutos de dinheiro em dobro para o servidor inteiro, com o nome de quem deu |

- **Decisão X1: item sem ID não existe.** Com `Id = 0` no `Config.Store`, o item não aparece na loja, na roda, na oferta nem na conta do servidor. As três melhorias (VIP, Skate e Festa) valem para quem já comprou assim que esta versão subir.
- **Decisão X2: dinheiro em dobro é uma conta do servidor** (`Game/Bonus`): roubo e máquina. Missões, carimbos, Natal e o dinheiro do cofre de outro jogador ficam de fora. VIP e DINHEIRO 2x se multiplicam (2,5 vezes), com o teto do `Config.Bonus.Max`.
- **Decisão X3: o cofre que encheu com a pessoa fora também dobra.** Quando o Roblox confirma o passe na entrada, o servidor refaz a conta e põe só a diferença, uma vez.
- **Decisão X4: o TURBO nunca vale com o malote.** Fugir em dobro estragaria a polícia. A tela diz isso antes da compra. Enquanto a pessoa carrega, o relógio do turbo para e fica cinza; o tempo que resta fica no save. O relógio ("2x 9:41") fica ao lado da velocidade; o da festa ("2x 4:31"), no saco de dinheiro.
- **Decisão X5: a pessoa experimenta antes.** PROVAR põe a roupa, a dança ou o rastro no boneco dela por 12 s, só na tela dela; o servidor não participa e nada fica com ela.
- **Decisão X6: a oferta é um cartão pequeno do lado.** No computador, na televisão e no tablet, fica à direita; no celular, à esquerda e embaixo dos botões, porque à direita ficam ATACAR, as ferramentas de fuga e o pulo (deitado, encostado no boneco, longe do dedão que anda). A conta do lugar é `OfferRules.Spot`, testada em 14 tamanhos de tela: nunca em cima de botão, do dinheiro ou do cartão da rota. O botão do preço só vale 0,7 s depois que o cartão chega: quem já estava tocando ali não abre a compra sem querer. Aparece depois de uma entrega boa (DINHEIRO 2x ou VIP), depois de 150 s correndo na esteira (TREINO 2x) ou de 12 s parado na base (kit, turbo, fantasia, festa). Nunca nos primeiros 4 minutos, no tutorial, em perseguição, com o malote, na hora do hacker, em cena ou com painel aberto. No máximo uma a cada 5 minutos, duas do mesmo item por entrada, e nunca o que a pessoa já tem. Fecha no X, some em 14 s, e "não mostrar mais hoje" vale até a meia-noite de Brasília (fica no save).
- **Decisão X7: sem contador falso, sem susto e sem caixa surpresa.** Tem criança jogando. Todo cartão diz o que dá, por quanto tempo e o preço em Robux, que é o que o Roblox responde (o do `Config` só enquanto ele não responde).
- **Decisão X8: a loja tem duas páginas**, "GANHAR MAIS" e "ESTILO", com o boneco da própria pessoa dançando ou vestido na cartela. Com até quatro cartelas à venda, as abas somem: hoje são três. A cartela do Skate abre a escolha dos estilos (VER) e a compra fica lá dentro.
- **Decisão X9: a roupa é por cima.** As 11 peças das fantasias (`art/blender/Fantasias.py`) são soldadas nas partes do corpo, não colidem, não pesam e não cobrem o malote. Enquanto não têm ID, saem em peças do Roblox (`Shared/Costume`). Vale para corpo R15 e R6.
- **Recibo e reembolso:** cada recibo vale uma vez (o número fica no save); o item sai de quem pediu reembolso, porque a posse é sempre a resposta do Roblox na entrada. Quem perdeu o passe da fantasia que vestia fica sem ela.
- **Campos novos no save** (`Store`), todos com padrão: `Turbo`, `Outfit`, `Trail`, `Quiet`, `Kit`. Save antigo abre igual.
- **Conferido no servidor do Roblox:** `tools/smoke/loja_check.py` (40 pontos: a loja de hoje, a loja cheia com IDs de mentira só no teste, a prova, a roda, a oferta em cada momento, o cartão em seis telas).
- **Falta, com o sim do dono:** enviar as 11 peças e o ícone `danca` ao Roblox; criar os 13 passes e o produto do TURBO; pôr os números no `Config.Store`; publicar. Trocar o nome e a descrição do VIP, do Skate e da Festa na página do Roblox, que ainda dizem o que eles davam antes.
- **Não conferido:** nenhuma compra de verdade foi feita; ninguém viu a loja num celular de verdade; nada foi visto no Studio; o desempenho com muita gente fantasiada não foi medido.

## Um caminho mais comprido (24/12/2026, espera o sim do dono)

O dono: "o jogo não pode ser fácil de zerar". Pela conta (um simulador de um jogador sozinho, não medido com gente de verdade), a máquina chegava ao nível 10 em 25 minutos e a base ficava completa em 1h20.

- **Decisão E1: o começo não muda, o fim encarece.** Máquina 2, casa 2 e cerca 1 custam o mesmo; dali em diante cada nível da máquina custa umas 3 vezes o anterior (`Config.Farm.Costs`). Casa 3 e 4: $60K e $2M; cerca 2 e 3: $40K e $1,2M; Taco de Alumínio $1,2M; Pistola $4M; pistão Blindado $1,5M. Os níveis ainda desligados subiram junto, para continuar mais caros que o anterior.
- **Decisão E2: a esteira e o que as lojas pagam não mudam.** Quem segura a entrada nas zonas continua sendo a velocidade. A renda da máquina mudou na decisão E4.
- **Decisão E3: ninguém perde nada.** O save guarda o nível, não o preço: quem já subiu continua onde está e só o próximo nível custa mais.

| Jogador normal, com as ideias novas rendendo uns 35% a mais | Antes | Agora |
|---|---|---|
| Máquina no 5 / no 7 / no 10 | 9 min / 14 min / 25 min | 14 min / 52 min / 4 h |
| Casa 3 / base completa | 28 min / 1h20 | 1h10 / 5h30 |
| Base, armas e travas | 7 h | 12 h |
| Tudo, com a esteira no 80 e os 5 renascimentos | 28 h (sem renascer) | 41 h |
| O mesmo com dinheiro 2x e treino 2x comprados | – | 21 h |

- **Decisão E4 (pedido do dono, 24/12: a máquina dentro da casa, "mais dificil de upar e ganhar mais dinheiro"):** a renda por segundo passou para 2, 4, 8, 15, 30, 55, 100, 190, 350 e 650 (no ar, o nível 10 rende $137) e os preços para $100, $500, $2,5K, $12K, $50K, $200K, $750K, $2,5M e $8M (no ar, o nível 10 custa uns $17K). As duas tabelas ficam no `Config.Farm` (`Income` e `Costs`). Com elas, o caminho da tabela de cima ficou assim (jogador normal, com uns 25% a mais de dinheiro e 10% a mais de treino das ideias novas):

| Máquina no nível | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| Quando | 4 min | 5 min | 14 min | 26 min | 55 min | 2 h | 3,4 h | 6 h | 8,9 h |

| Outros marcos | Quando |
|---|---|
| Casa 2 / 3 / 4 | 10 min / 1h08 / 5,1 h |
| Zona 3 / 4 / 5 | 38 min / 1h46 / 4,3 h |
| Base completa / com armas e travas | 8,9 h / 11,4 h |
| Tudo / os cinco renascimentos | 25,3 h / 9,3, 15,8, 21,5, 27,4 e 37,3 h |

- **Não conferido:** nenhum tempo destes foi medido com jogadores de verdade; depois do anúncio, comparar com os números do painel do Roblox.

## Briga com a polícia: menos pancadas dos dois lados (24/12/2026, espera o sim do dono)

O dono: "ta tendo que bater demais nos policias e os policiais tem que bater demais para tontear a pessoa". A vida e a força passaram a ser de cada zona (`Config.Police.Health` e `Damage`, `Config.Guards`).

| Para derrubar um policial | Antes | Agora |
|---|---|---|
| Praia, com o chinelo (com o soco) | 13 (20) | 4 (7) |
| Deserto, com o taco de madeira | 7 | 3 |
| Neon, com o pé de cabra | 5 | 3 |
| Bairro Nobre, com o estilingue (com o taco de alumínio) | 6 (3) | 5 (2) |

| Para ficar tonto | Antes | Agora |
|---|---|---|
| Polícia: Praia / Deserto / Neon / Bairro Nobre | 9 em todas | 5 / 4 / 4 / 3 |
| Segurança: Quiosque / Posto / Eletrônicos / Joalheria | 13 / 9 / 7 / 5 | 7 / 5 / 4 / 3 |

- **Decisão B1: fugir não pode virar sorte.** A simulação da rua (`tests/policefuga_spec.luau`, sementes fixas) exige que quem treinou até a velocidade da zona escape em pelo menos 9 de cada 10 fugas. Hoje dá 100% na Praia, 95% no Deserto, 96% na Cidade Neon e 93% no Bairro Nobre; quem desvia dos botes escapa ainda mais. Oito níveis de esteira abaixo, cai para 79%, 43%, 52% e 50%: treinar vale mais.
- **Decisão B2: o pasteleiro do Bairro continua sem bater**, e o tutorial continua sem polícia.
- **Não conferido:** nenhuma briga foi vista com jogador de verdade.

## Armas conferidas uma por uma (29/12/2026, publicado na versão 432 do lugar)

O dono: "verifique o jogo, veja se tem algum bug ou melhorias na economia, velocidade, força dos objetos". As contas ficam no `tests/equilibrio_spec` (com `AVENIDA_TABELA=1` ele escreve as tabelas inteiras).

| Para derrubar | Antes | Agora |
|---|---|---|
| Uma pessoa sem melhoria, com o Chinelo (com o soco de graça) | 3,5 s (3,5 s) | 2,8 s (3,5 s) |
| O policial da Praia, com o Chinelo | 4 golpes | 3 golpes |
| Uma pessoa com o fôlego todo, com a Bazuca (com o soco) | 9 s (7,5 s) | 4,8 s (7,5 s) |
| Uma pessoa, trocando de arma a cada golpe | na hora | 0,8 s |

- **Decisão AC1: arma comprada nunca derruba mais devagar que o soco.** Chinelo 19 → 21; a Bazuca espera 1,6 s em vez de 3 s; a Lança-Rede tira 34 em vez de 16 (batia menos que o Chinelo). Nenhum preço mudou e ninguém perdeu nada.
- **Decisão AC2: a mão é uma só** (`Config.Combat.SwapWait`, 0,8 s; 1 s desde que a vida sobe com a base; `CombatRules.Ready`, no servidor e na tela). A espera era de cada arma: bazuca e escopeta, uma atrás da outra, derrubavam qualquer pessoa sem dar tempo de nada. A rede seguida do taco continua valendo.
- **Decisão AC3: ninguém bate no novato até a primeira entrega dele** (`CombatRules.Learning`), e ele também não bate em ninguém. Com o malote nas costas não dá para revidar, e a polícia, os seguranças e os rivais já poupavam quem está na lição; os outros jogadores, não. (Quantas vezes isso aconteceu não se sabe: não há registro.) Quem leva o cofre ou o tesouro de outra pessoa não entra nisso.
- **Decisão AC4: todo degrau de minério se sente.** Do Aço (4) ao Diamante (8), cada um bate 3% mais rápido que o de antes, até 15% (`Config.Stars.WaitPerOre`; a conta é uma só, `Formulas.WeaponWait`, no servidor, na mira, na barra das armas, no gesto do golpe e na loja, que ganhou a barra da ESPERA embaixo do dano). O pente da Pistola encurta igual. Do 1 ao 3 nada mudou.
- **Decisão AC5: golpe que acerta entra na hora, em qualquer alvo.** O policial, o segurança e o cachorro caem com os mesmos golpes, até 15% mais depressa no Diamante. Só o portão, o carro-forte e o DELEGADO ROBÔ compensam: cada golpe vale um pouco menos, e por segundo é igual.
- **A prova da fuga estava com a polícia devagar:** desde a velocidade mínima o policial acelera com as pernas de quem foge, e o `policefuga_spec` não sabia. Refeita: quem tem a velocidade da zona escapa em 92 a 100% das vezes. Nas zonas 5 e 6 desviar do bote já quase não ajuda.
- **Conferido** no servidor do Roblox (`armas_check`), sem jogador de verdade.

## Hacker na vitrine do Lendário (24/12/2026, publicado na versão 406)

O dono mudou o desenho: a tranca com pistões saiu das portas das lojas, e o hacker foi para dentro, só na vitrine do item Lendário das cinco lojas grandes (ele aparece em 20% das rodadas). As lojas ficam abertas, como sempre foram. Os números ficam em `Config.Hacker`; as contas, em `Shared/HackRules`; quem manda é o servidor, `Game/Hacker` (a sessão) e `Game/Loot` (o item e a entrega); a tela é `HackScreen`, `HackGame` e `VaultLock`; a cena é `Shared/RobItemsHack`.

- **Decisão H1: o Lendário paga o mesmo de antes** (12 vezes a loja). Antes eram 6 segundos segurando o botão; agora são de 7 a 17 segundos de desafio, pela conta. Nada se compra com Robux.
- **Decisão H2: uma trava por acerto, mais travas longe.** 2 na Pastelaria e no Quiosque, 3 no Posto e na Eletrônicos, 4 na Joalheria. Os três desafios (parar o ponteiro no verde, repetir as luzes, ligar os fios de mesmo desenho) se misturam. Tudo é toque; nada é arrastar.
- **Decisão H3: em silêncio enquanto acerta.** O alarme só toca se errar ou depois que a vitrine abre: quando o item sai de lá na mão do ladrão (3,2 s), ou na hora em que a pessoa se afasta. Na Joalheria há um segurança a 14 studs da vitrine; com o alarme antes, ninguém veria a abertura. Errar dá choque e custa 3 segundos.
- **Decisão H4: um hacker por vitrine.** Quem se afasta, fica tonto, já tem malote ou fecha no X larga o aparelho, sem alarme.
- **Decisão H4b: com segurança por perto.** Longe, nada muda, mesmo que ele esteja vindo. A menos de 16 studs a câmera volta para a pessoa, o aparelho fica vermelho e avisa, e o desafio continua. Andar ou pular larga tudo na hora. Se ele acertar uma pancada, o aparelho cai da mão. As travas que já soltaram esperam 45 s (15 s a mais que o alarme): dá para despistar e terminar. Se o segurança já foi embora, a abertura passa na câmera. O laser da Joalheria não queima quem está na vitrine, porque ele passa bem onde a pessoa fica parada.
- **Decisão H5: a cena dura o quanto a pessoa durar.** O boneco pluga, digita, comemora cada trava e leva choque; todo mundo por perto vê. A câmera é só de quem rouba e aparece em todo Lendário. PULAR tira a câmera, nunca o desafio.
- **Decisão H6: a cara é de gambiarra.** O aparelho é uma calculadora com fita isolante e antena de esponja de aço; a tranca é uma extensão com pregadores e lâmpadas de Natal: vermelhas com o item lá, apagadas sem ele, verdes quando abrem. É a mesma malha nas cinco lojas (1.036 triângulos).
- **O peso do mapa:** trocar as portas trancadas pela tranca do Lendário tira 10.041 triângulos da malha guardada (três modelos de 11.077 saem, um de 1.036 entra), 5.897 da soma do mapa e 11 peças. Nenhum teto do teste mudou por causa dela.

**Falta enviar ao Roblox:** os modelos `TravaLendario` e `Geringonca`. Sem eles, a vitrine e o aparelho usam uma versão simples, em peças. Não há som nem ícone novo.

**Não conferido:** ninguém jogou o desafio num celular de verdade, ninguém ouviu os sons, e nada foi visto no Studio. O tempo de cada loja é uma conta, não uma medida.

## Missões do dia e cartão LADRÃO FIEL (24/12/2026, publicado na versão 406)

Três missões por dia numa segunda aba do celular do jogo, e um cartão de sete carimbos para quem volta. As contas ficam em `Shared/MissionRules`; os números, em `Config.Missions`; o servidor, em `Game/Missions`; as telas, em `MissionBoard` (desenho) e `Missions` (quando aparecem). O save ganhou dois campos, `Missions` e `Card`; os antigos abrem com eles vazios. Preço, renda, polícia, estoque e esteira não mudaram.

- **Decisão N1: cada missão paga 2 minutos da máquina de dinheiro da pessoa** (`PaySeconds = 120`): de $384 na máquina 2 a $16.493 na 10. As três valem de 2 a 5 minutos de jogo. O bônus de dinheiro (`Game/Bonus`) não entra nelas, nem no cartão, nem na conta de "Embaixo do colchão".
- **Decisão N2: só sai missão que a pessoa consegue fazer.** Nada depende de outro jogador, de zona fechada ou de Robux; das três, no máximo duas são de roubar. A da polícia só sai para quem encara a Praia ou mais longe (não há polícia no Bairro), e a de melhorar a base só se a melhoria mais barata cabe no bolso mais 10 minutos de renda.
- **Decisão N3: dinheiro tirado da base de outro jogador não conta**, para dois amigos não se roubarem só para fechar a missão.
- **Decisão N4: despistou quem a polícia perseguiu por 3 s e perdeu por 2 s, de pé.** Vale a lista que a própria polícia manda a cada passo: correr até a praça ou a base serve, com ou sem fumaça. Cair não conta.
- **Decisão N5: a ferramenta que não cabe na mochila vira no máximo 30 s da renda**, e não o preço da loja (a fumaça de $2.500 valeria mais que as três missões de quem está começando).
- **Decisão N6: a marca de pago e o prêmio mudam juntos no mesmo save**, sem esperar nada no meio. Dois pedidos juntos pagam uma vez; se o servidor cair antes de gravar, os dois voltam atrás juntos. Não há um salvamento extra depois de pagar: vale o de sempre (a cada minuto e ao sair).
- **Decisão N7: o cartão espera o Natal acabar** (`Config.Natal.Until`, 7 de janeiro à meia-noite). Faltar não zera; depois do sétimo carimbo vem outro cartão. O X também pega o prêmio.
- **Decisão N8: os avisos esperam a vez.** O cartão, o bilhete verde de missão pronta e o da vó não abrem por cima de cena, fuga, alarme, tutorial, presente do Natal ou outra tela aberta.
- Para outra parte do jogo ganhar uma missão: um nome em `Order`, uma linha em `Kinds`, os dois textos e um `Registry.Missions.Count(player, "<nome>", quanto)` no servidor.
- **Conferido:** selene sem erro e Lune 66 ok; no servidor do Roblox, `missoes_check.py` (27 itens do servidor e 21 das telas): o caixa, a vitrine, a entrega, o museu, a esteira, a compra e a fuga contando pelo código de verdade; dois pedidos juntos; mochila cheia; perfil só leitura, saindo e no tutorial; save antigo; a meia-noite com o dedo no botão; os dois lados do 7 de janeiro; e as telas em seis tamanhos.
- **Falta enviar ao Roblox, com o sim do dono:** quatro ícones (`vitrine`, `colchao`, `caramelo`, `coxinha`, em `art/icons`). Enquanto não têm ID, aparece o ícone antigo mais parecido.
- **Não conferido:** nenhum jogador de verdade fez uma missão; nada foi visto no Studio nem num celular; ninguém ouviu os sons.

## A casa por dentro: regras e servidor (24/12/2026, publicado na versão 406)

O dono: a porta da casa tem que ficar fechada, e entrar tem que levar para dentro, "como se fosse um novo mundo", com o cofre e os troféus lá, também para quem está roubando. As medidas do salão ficam em `Shared/HomeLayout`; as contas, em `Shared/HomeRules`; o servidor, em `Game/Home`; os números, em `Config.Home`.

- **Decisão CD1: o salão fica 260 studs em cima do próprio terreno.** Zona, rota, polícia e "estar na base" continuam valendo pelo X e pelo Z; ninguém o vê da rua. No servidor ele é só colisão invisível (15 peças por base, mais os móveis grandes de cada nível, até 14); o cenário é de cada tela.
- **Decisão CD2: a porta da rua nunca abre nem perde a colisão, nem para o dono.** O dono tem o ENTRAR; os outros, o decodificador ou, com a porta destrancada, o INVADIR no lugar dele. Por fora, destrancada é o atributo `DoorFree` do `Built` (o `DoorOpen` fica para a casa de antes).
- **Decisão CD3: o servidor leva, a tela só mostra.** O pedido vale com a pessoa viva, solta, a até 9 studs da porta (mais 4 de folga) e 1 s depois da última passagem. Entre o sim e o salão há 0,55 s para a porta abrir na tela (1,1 s na primeira entrada de cada um na partida); no fim dessa espera ele confere tudo de novo. Se a tela falhar, a pessoa entra e sai do mesmo jeito.
- **Decisão CD4: o cofre mudou de lugar, não de regra.** Valores, tempos, alarme, proteção e os 25 s da porta são os mesmos. Da entrada até ele são uns 30 studs.
- **Decisão CD5: acabou o tempo, os de fora vão para a rua**, com o malote que tiverem. O dono fica. Malote de assalto caído no salão vai junto; o de invasão fica lá e volta para o cofre, como sempre. Se o dono sai do jogo, a invasão paga primeiro e depois todos saem.
- **Decisão CD6: ninguém fica preso.** A cada 0,1 s o servidor confere quem está dentro: quem renasceu, foi levado para casa ou caiu do salão volta à rua, e quem aparece num salão sem ter entrado também. Comprar a casa nova lá dentro troca o nível em volta da pessoa; se um móvel grande do nível novo aparecer onde ela está, ela volta para a entrada.
- Os avisos da invasão dizem "destrancada", e não mais "aberta": a porta não se escancara mais.
- `Config.Home.On = false` volta à porta que gira e ao cofre na casinha.
- **Conferido:** selene sem erro e Lune 69 ok; no servidor do Roblox, `casa_check.py` com a casa ligada (55 itens) e desligada (`--antes`, 12 itens), e as conferências de porta, seguranças, polícia, começo e jogo.
- **Não conferido:** jogador de verdade, atraso de rede, a animação da porta, a câmera, o cenário e o celular (é a parte da tela).

## A casa por dentro: a entrada e o mundo de cada nível, na tela (24/12/2026, publicado na versão 406)

O dono: "uma animação de abrindo a porta e entrando na casa", "bem topzera", e "que a casa seja igual um mundo novo". A cena fica no `HomeScene`; o salão, no `HomeInside`; o cenário em peças simples, em `Shared/HomeRooms`; as contas, em `Shared/HomeSceneRules`; os números, em `Config.Home.Scene`, `.Inside` e `.Worlds`. Tudo é só da tela de cada um: nada daqui decide quem entra, quanto vale ou quanto tempo tem.

- **Decisão CT1: a passagem é a porta.** Na hora do teleporte a tela está coberta por vãos de porta feitos de luz, um dentro do outro. Nada de tela preta.
- **Decisão CT2: a apresentação é uma vez por partida.** A chave gira, as travas soltam, a porta abre para dentro e a pessoa anda até o vão (1,1 s). No salão, a câmera voa do cofre aos troféus e à máquina de dinheiro e para atrás da pessoa (até 3 s, com PULAR). Da segunda vez em diante, entrar ou sair leva menos de 1 s.
- **Decisão CT3: invadir é outra cena.** Porta rangendo, corpo agachado, lanterna na mão, alarme vermelho piscando, e sempre madrugada, em qualquer casa. O nome que aparece é "CASA DE" e o dono dela. O céu pintado do cenário escurece junto e o sol vira lua (`Config.Home.Inside.Raid.Night`). A lanterna é uma só, da porta da rua até a saída, e aponta para onde a pessoa vai. Lá dentro ela anda na ponta dos pés; na própria casa, não.
- **Decisão CT4: cada nível é um lugar.** Barraco Malandro: fim de tarde no alto do morro. Casinha da Vó: manhã de quintal. Sobrado do Chefe: noite de neon. Mansão do Patrão: noite dourada com a avenida embaixo. Hora, céu, ar, cor e som de fundo estão em `Config.Home.Worlds`. A luz da zona e a do clima maluco param enquanto a pessoa está dentro, e na saída vale a que estiver lá fora.
- **Decisão CT4b (24/12, o dono: "a mansão do patrão tá muito iluminada"): a mansão é noite de verdade.** O chão do salão recebia o dobro da luz das outras casas (4,4 contra 2,1 na conta do `homescene_spec`, que soma o ambiente e as lâmpadas). Agora recebe 1,1: o ambiente caiu, as lâmpadas têm alcance curto (luz em volta do lustre, das arandelas e do cofre) e o brilho do neon caiu pela metade. O teste não deixa a mansão ficar mais clara que a manhã da Casinha da Vó, nem virar um breu com o gráfico leve. A prévia (`tools/preview/casa.py`) passou a usar as lâmpadas de verdade do `HomeLayout.Lights`.
- **Decisão CT4c (26/12, o dono: "tem que diminuir o brilho dentro das casas"): as quatro casas com metade da luz.** O que chega no chão caiu de 2,1, 2,1, 3,2 e 1,1 para 1,0, 1,1, 1,1 e 1,0 (a conta do `homescene_spec`, que não deixa passar de 1,2). Cai também o clarão em volta do neon (`Worlds.Bloom` e `Worlds.Glow`, a cor do neon do cenário e dos pedestais), e lá dentro o sol não risca a tela. Com o gráfico leve nenhuma vira um breu (o teste pede 0,62).
- **Decisão CT5: sem o modelo do Blender também é um lugar.** O `HomeRooms` monta cada nível em peças simples, com as mesmas medidas, a vista de fora e o que se mexe.
- **Decisão CT6: a tela não prende ninguém.** Se o servidor não responde em 2,5 s, a cena desiste e devolve a câmera. Se o aviso se perde, um clarão cobre a chegada. Quem cai no meio da cena volta com tudo limpo.
- **Decisão CT7: nos pedestais, os três troféus que mais valem.** O lugar vazio mostra a sombra com "?". A lista vem do atributo `Trophies` do terreno.
- As peças do cenário com `Gira_`, `Balanca_` ou `Pisca_` no começo do nome se mexem sozinhas; duas que terminam em A e B (`Pisca_PistaA`, `Pisca_PistaB`) se revezam. O ponto e o eixo de cada uma vêm do `HomeLayout.Moves`, e as luzes, do `HomeLayout.Lights`: sem o `Moves`, a peça gira no próprio meio, e algumas (o catavento, os peixes) ficam erradas. "Menos movimento" deixa tudo parado e troca a cena por um clarão; os gráficos leves deixam 3 luzes.
- Outro módulo pode mostrar o salão com a pessoa na rua (`HomeInside.Show` e `Hide`): é assim que a máquina de dinheiro nova aparece na casa.
- **Conferido:** selene sem erro, os specs do Lune e, no servidor do Roblox, `casa_cena_check.py`: a entrada, o salão, a saída, a invasão, as falhas, o vizinho entrando, o que gira nas quatro casas, o caminho da câmera e seis tamanhos de tela. Também numa cópia junta com a frente da base, com o `TrophyRules` de verdade.
- **Não conferido:** ninguém jogou nem viu isto no Studio ou num celular de verdade, ninguém ouviu os sons, e o desempenho num aparelho não foi medido. As fotos e o filme são da prévia (`tools/preview/casa.py`), com boneco e luz de estudo.

## A casa por dentro: os cenários das casas 1 e 2 e as tabelas do salão (24/12/2026, publicado na versão 406)

O dono: "como se fosse um novo mundo bem feito". Por fora é uma casinha; por dentro, o esconderijo do ladrão, com um lugar inteiro do lado de fora. Os dois salões são do Blender (`art/blender/CasaDentroA.py`), nas medidas do `Shared/HomeLayout`; as casas 3 e 4 são do `CasaDentroB.py`.

- **Decisão CA1: cada casa é um lugar, não uma versão melhor da outra.** Barraco Malandro: a laje no fim de tarde, com a comunidade acesa em volta. Casinha da Vó: manhã no sítio, com o plano do golpe atrás do quadro torto.
- **Decisão CA2: até 20 mil triângulos por casa, com o lado de fora incluído.** `CasaDentro1` tem 19.633 (92 peças) e `CasaDentro2`, 19.962 (102 peças). Só quem está dentro desenha, e um salão por vez.
- **Decisão CA3: o que é de cada cenário fica em três tabelas do `HomeLayout`.** `Solids` (os móveis que seguram o corpo, no servidor), `Lights` e `Moves` (as luzes e o que se mexe, na tela), para as quatro casas. Foram medidas nos modelos: mudou o modelo, mude a tabela. O `tests/test_casa_dentro_a.py` compara as duas coisas.
- **Decisão CA4: todo canto tem caminho.** De quem entra se anda até o cofre, em volta dele e até os troféus, e nenhum pedaço de chão fica isolado, nas quatro casas. Na casa 4, a estátua de ouro fica entre o palco e os troféus: dá-se a volta nela. O `casa_check.py` anda por esse caminho.
- **Decisão CA5: sem o cenário, sem o corpo dos móveis.** Se o `CasaDentro<n>` não carregou, a tela mostra o salão simples do `HomeRooms`, que não tem esses móveis: a pessoa bateria em coisa invisível. O servidor só põe os corpos com o modelo em `Models3D`; se ele chegar atrasado, os corpos entram na próxima montagem da base.
- **Falta:** enviar os modelos ao Roblox. Até lá aparece o salão simples.
- **Não conferido:** nada disto foi visto no Studio nem num celular. A luz, as sombras e o brilho das fotos são da prévia, e o desempenho num aparelho não foi medido.

## Gente da rua sem texto (24/12/2026, publicada na versão 406)

O dono: "esse negócio dos NPC tá falando os pedestres, eu acho que vai atrapalhar… Vai ficar muita coisa polida na tela. Se for em PNG, aí dá pra querer."

- **Decisão B1: nenhum texto em cima de ninguém.** Saíram as falas dos policiais, dos seguranças, do cachorro do carro-forte, de quem atende e de quem passa, nos dois idiomas. Fica só o "!" dourado do bote, que é o aviso para desviar.
- **Decisão B2: no lugar, um desenhinho pequeno, sem balão** (`StarterPlayerScripts/Mood`, as contas no `Shared/MoodRules`, os números em `Config.Mood`): 44 px na referência, de 30 a 56 na tela de verdade, por 1,1 s. É um só na tela inteira, com 6 s de respiro, a até 45 studs, nunca durante uma cena. Na fuga, só o de quem persegue.
- **Seis desenhos:** Susto, Grito, Celular, Bravo, Suor e Algema (`mood_*`). **Falta enviar ao Roblox**, com o sim do dono; sem eles nada aparece.
- **Não conferido:** nada foi visto no Studio nem num celular de verdade.

## Mapa mais leve no celular (24/12/2026, publicado na versão 406)

- **Decisão M1: o miúdo some de longe, com qualquer gráfico.** Flor, arbusto, cone, pedra e banco (até 5 studs, `Config.Details`) saem da tela a 195 studs da câmera e voltam a 170 (`ModelCull`). Nessa distância um banco tem uns 7 pixels num celular. A vista mais cheia do mapa caiu de 581 mil para 552 mil triângulos, e com o Natal volta a caber nos 600 mil.
- **Decisão M2: a malha guardada pode ir a 600 mil triângulos** (era 540 mil): é memória guardada uma vez, não é desenho a cada quadro.
- **Não conferido:** o desempenho num celular de verdade.

## A máquina de dinheiro dentro da casa (24/12/2026, publicado na versão 406)

O dono: "a máquina de dinheiro poderia ser dentro da base e mais difícil de upar e ganhar mais dinheiro". Aqui está o lugar; os preços e a renda são a decisão E4. O lugar fica em `HomeLayout.Machine`; o que muda nela no salão, em `Config.FX.Mint.Home`, `Config.BaseUp.Room` e `Config.PlotLook.Corner`.

- **Decisão MC1: no salão, do lado direito, virada para o caminho do meio.** É o mesmo modelo com 76% do tamanho: as 15 cabem numa faixa de 15,5 x 15 studs, sem encostar na parede nem passar de 14 studs de altura (o teto está em 20). O servidor põe só a colisão dela e nenhum cálculo de renda ou de cofre mudou.
- **Decisão MC2: só vê e só roda para quem está dentro daquela casa.** A tela tira o modelo do mundo enquanto a pessoa não está no salão: da rua não há máquina, nota nem nome no céu, e as máquinas dos vizinhos não custam nada no celular.
- **Decisão MC3: a placa de melhorar fica do lado do cofre**, virada para quem entra, sem tapar a cara da máquina. O nome, a renda e o "+$" têm o tamanho das coisas do salão e somem de longe.
- **Decisão MC4: a festa da compra acontece lá dentro.** A máquina nova nasce pequena embaixo do teto, cresce caindo e amassa no chão. Comprou da rua: a tela fecha como uma pálpebra, mostra o salão por dentro e volta para onde a pessoa estava, em uns 2 s, com PULAR. Se não dá para sair da rua agora (polícia atrás, malote na mão, casa de outro), aparece um aviso só, e a festa toca quando ela entrar em casa.
- **Decisão MC5: ninguém fica preso.** Quem está no lugar quando a máquina troca de tamanho vai para a frente dela. O teste anda por cada canto livre em volta das 15.
- **Decisão MC6: o lugar antigo do quintal virou um cantinho de cada casa**, com modelos que já estavam no jogo: boia de pato e cadeira de praia, vasos e flores, até o chafariz com topiárias da mansão. Tem no máximo 2 peças de colisão, fica fora do caminho e da esteira e pesa menos que a máquina que saiu dali (de 2.900 a 3.500 triângulos, contra 4.900 a 14.700).
- `Config.Home.On = false` devolve a máquina ao quintal, do tamanho de antes. Se o modelo de um nível não carregar, a máquina em blocos daquele nível também aparece no quintal.
- **Conferido:** selene sem erro e os specs do Lune; no servidor do Roblox, `maquina_casa_check.py` (34 itens: a rua, o salão, as notas, a compra lá dentro, da rua, perseguido, a maior de todas, o vizinho e "menos movimento"), `casa_check.py` com a casa ligada (55) e desligada (12), `maquina_check.py` no quintal (26) e o jogo inteiro (246). A placa e o que gira nas 15 máquinas foram medidos no desenho, triângulo por triângulo.
- **Não conferido:** jogador de verdade, o celular, o peso num aparelho e os sons. As fotos são de estudo, com a luz da prévia.

## Polícia mais viva (24/12/2026, publicada na versão 406)

O dono pediu mais dinâmica quando os policiais vêm atrás. A polícia ganhou o bote, o cerco, a viatura que fecha a rua, um jeito para cada policial e uma tela mais tensa. Velocidade, dano, quantidade de policiais, tempo de desistir e ferramentas de fuga não mudaram. As contas ficam em `Shared/PoliceMoves` e `Shared/ChaseLook`; o servidor, em `Game/PoliceActs`, `Game/PoliceCar` e `Game/Pace`; a tela, em `PoliceFX` e `ChaseScreen`; os números, em `Config.Police`.

- **Decisão P1: o bote avisa sempre e nunca tira fôlego nem malote.** Apito, "!" e 0,45 s agachado. Quem segue reto tropeça por 0,9 s (velocidade x 0,45). Quem vira ou pula deixa o policial 2 s no chão. Um bote por vez em cada pessoa, com 4,5 s de respiro.
- **Decisão P2: a câmera lenta é das animações.** O Roblox não segura a física de um jogador só. No "QUASE!", quem quase para são as animações dele e as suas, por um instante, com um arranque de 1 s (x 1,25).
- **Decisão P3: no cerco, o segundo policial nunca corre na linha do primeiro.** Ele vai para onde a pessoa vai passar e espera de braços abertos; se ficou para trás, corre ao lado, fechando a rua. Correndo os dois na mesma linha, quem estava abaixo da velocidade da zona escapava menos que hoje.
- **Decisão P4: a viatura é a do posto e não atropela.** Ela sai da vaga, atravessa e volta. O servidor move só a caixa de colisão, que não bate em ninguém enquanto anda nem fecha com alguém dentro. A tela de cada um move as peças. Só vai a um lugar com o caminho todo livre. A avenida não tem trânsito andando; ela desvia dos carros parados.
- **Decisão P5: a tela tensa fica na beirada.** O meio fica livre. A sirene com seta só aparece para policial fora da tela, longe da coluna do dinheiro e do cartão da rota. Cada lado pisca menos de 3 vezes por segundo. "Menos movimento" deixa a beirada parada e a câmera quieta.
- **Decisão P6: a viatura ficou 1,45 vez maior.** O dono avisou que ela parecia um brinquedo. O teto agora fica na altura da cabeça do boneco: 6,6 por 6,1 por 13,5 studs (antes 4,5 por 4,2 por 9,3). A escala está em três lugares, e o `tests/test_police_posts.py` confere os três: `CAR_S` no `builder/police.py`, `Config.Police.Post.Scale` e `Config.Opening.Scale`. Parada, ela deixa livre o meio da pista (|z| < 10,5). Atravessada, sobram pelo menos 7 studs de pista de cada lado, mais a calçada. Na cena de abertura, os caminhos das viaturas e a câmera foram afastados para nada se atravessar.
- **Decisão P7: a viatura espera o carro-forte.** Enquanto `Registry.Armored.Busy()` for verdade, ela não sai da vaga: os dois usam a mesma pista.
- **Chance de escapar, na simulação (300 fugas por caso, `tests/policefuga_spec.luau`):** com a velocidade da zona, 100% antes e 99% a 100% agora. Quem escapa leva cerca de um golpe por perseguição nas zonas 3 a 5 (antes, um a cada três); desviando dos botes leva um pouco menos. A tabela está na folha de valores entregue ao dono.
- **Dois sons novos, feitos por conta** (`art/sons/golpes.py`: `apito` e `coracao`). Faltam o envio ao Roblox e a ligação (`golpes.py --ligar`). Até lá, o apito fica mudo e o coração usa um som de pancada mais grave e baixo.
- **Não conferido:** nenhum jogador de verdade levou um bote; a física não roda nas conferências, então o voo, a batida na viatura e a subida no capô só se veem jogando; ninguém ouviu os sons; nada foi visto no Studio nem num celular; o desempenho num aparelho não foi medido.
- **Ficou de fora:** o cão policial caramelo que larga tudo por um pastel.

## Carro-forte (24/12/2026, publicado na versão 406)

A cada 10 minutos um carro-forte com cara de buldogue, dirigido por um vira-lata caramelo, sai do portão das NOVAS ZONAS, desce a avenida em 56 s, para 70 s na praça para comer um pastel e vai embora. O servidor inteiro bate nele junto. Quebrou: as portas de trás voam e cada um que bateu pega as SUAS notas no chão por 20 s. Os números ficam em `Config.Armored`; as contas, em `Shared/ArmoredRules`; o servidor, em `Game/Armored`; a tela, em `ArmoredTruck`; o modelo, em `art/blender/CarroForte.py`.

- **Decisão CF1: o prêmio é uma viagem de roubo da zona da pessoa** (o caixa da loja grande que a arma dela já encara), nunca menos que $120: $120, $300, $1.500, $8.000 e $40.000 nas zonas 1 a 5. Dá de 5% a 9% do que ela faz roubando nos mesmos 10 minutos. É pago como dinheiro roubado (`Bonus.Pay(player, "Rob", valor)`), em 14 notas. Quem não bateu não ganha, e o prêmio de um não diminui o do outro.
- **Decisão CF2: a vida dele é tempo de pancada, não dano.** Um sozinho leva 19 s com qualquer arma; cada pessoa a mais soma um pouco (com 7, de 25 a 27 s sem parar de bater). "Quem mais bateu" também conta em tempo: o novato de chinelo disputa de igual para igual. Ele ganha 20% a mais em 3 notas douradas e uma coroa por 20 s.
- **Decisão CF3: na rua a vida não passa da metade.** Dá para bater nele andando, mas o final é sempre na praça, para quem acabou de entrar também chegar.
- **Decisão CF4: ele não atropela ninguém.** Freia antes de quem está na frente e buzina; se a pessoa não sair em 3 s, segue devagar e a tela dela põe o boneco de lado, em pé. `Armored.Busy()` diz se a avenida é dele, desde o aviso (30 s antes) até ele ir embora: quem quiser fechar a rua (a viatura) espera, e quem já estava atravessado tem tempo de voltar.
- **Decisão CF5: nada no meio da tela.** Um aviso de uma frase 30 s antes (não aparece para quem está na lição do começo) e, no último minuto, a contagem no lugar do relógio das lojas, no canto. A vida fica em cima dele. Quando quebra, a câmera e o boneco continuam livres.
- **Decisão CF6: o servidor manda só quanto ele andou, a vida e a fase.** As rodas, os amassados, a cara do cachorro, as portas e as notas são da tela de cada um. Sem jogador no servidor, ele não sai.
- **Decisão CF7: a chuva de notas é um módulo à parte**, para outro evento usar: `Registry.NoteRain.Drop(player, { Points, Values, Kind, ... })` no servidor (`Game/NoteRain`, `Shared/NoteRules`, `Config.NoteRain`). O servidor paga pela posição do jogador, uma vez por nota.
- **Modelo e ícone por enviar:** `out/CarroForte.fbx` e `art/icons/carro_forte.png`. Sem a ID, o jogo usa um caminhão de peças com as mesmas partes e o ícone do caminhãozinho de entrega. O arquivo tem 9.915 triângulos em 69 peças, porque guarda a lataria inteira e as três amassadas; aparecem até 7.059 de cada vez, em 57 peças.
- **Conferido no servidor do Roblox:** `forte_check.py` roda a volta inteira com três jogadores de mentira (o aviso, o caminho livre, a freada, a pancadaria, os amassados, as notas pagas uma vez cada, a coroa, a volta para casa, o servidor vazio e o dinheiro em dobro); `screens_check.py --telas` confere o relógio do canto; e o `game_check.py`, o resto do jogo com ele junto.
- **Não conferido:** nenhum jogador de verdade bateu nele; o tempo com o servidor cheio (30 a 45 s, com gente errando e correndo) é conta; nada foi visto no Studio nem num celular; o desempenho num aparelho não foi medido. Ele não tem som próprio (nem motor nem buzina): usa os de portão, de vidro quebrando e de nota que já existem.

## Itens dourados e arco-íris (24/12/2026, publicado na versão 406)

Quando as vitrines enchem de novo (a cada 5 minutos), o servidor sorteia cada item: 1 em 20 nasce dourado (2,5 vezes o preço) e 1 em 150 nasce arco-íris (6 vezes). Os números ficam em `Config.Loot.Shine`; as contas, em `Shared/ShineRules` e `Shared/LootRules`; o servidor, em `Game/Loot` e `Game/Carry`; a tela, em `ShineFX` (o item pintado, na vitrine, nas costas e na cena do roubo) e `ShineStreet` (o que se vê da rua).

- **Decisão O1: o ganho sobe pouco.** A média das vitrines sobe 10,8%; o melhor jogador possível, que nunca para e pega sempre o item mais caro, ganha de 8% (zona 1) a 13% (zona 5) a mais. O teto é 15%, e o `dourados_spec` barra o que passar dele em cada zona. Nenhum item passa de 36 vezes o caixa da loja: o Lendário arco-íris vale 3 vezes, e não 6.
- **Decisão O2: não é sorteio pago.** Ninguém compra chance, item ou tentativa com Robux. O sorteio é um só para todos no servidor, com uma semente que só o servidor conhece.
- **Decisão O3: o próprio modelo muda.** As peças do item ganham uma escala de dourado (do cobre ao amarelo claro, conforme a cor de origem) com um brilho passando, ou as cores do arco-íris subindo por ele. No fim tudo volta exatamente à cor, ao material e ao reflexo de antes.
- **Decisão O4: da rua dá para ver, sem encher o mapa.** Enquanto o item está na vitrine, um boneco inflável gigante dele fica amarrado no telhado, atrás do letreiro da loja, e um cavalete com cartaz escrito à mão fica na calçada ("HOJE TEM! COXINHA DE OURO, fiado só amanhã"). O arco-íris ganha um arco atrás e o aviso para o servidor inteiro. Quando alguém rouba, o boneco se solta e sai voando como bexiga furada, o cartaz leva o carimbo "JÁ ERA!" e os dois somem 9 segundos depois. Se a polícia devolve o item, eles voltam. Só um por loja; sem dourado no mapa, não existe nada disso e não custa nada.
- **Decisão O5: a entrega leva o acabamento.** O malote e o evento da entrega têm `shine` ("Ouro" ou "ArcoIris"), para a estante de troféus guardar a versão especial. Nada novo no save.
- **Modelos novos, sem ID:** `ArcoIris`, `BaseInflavel` e `CavaleteOferta` (`art/blender/Brilho.py`). Enquanto não forem enviados ao grupo, o jogo usa peças simples no lugar. Os 41 itens usam os modelos que já estão no ar.
- **Gráficos leves e menos movimento:** sem luz própria e sem brilhinhos, metade dos quadros; o boneco não balança e as cores passam devagar.
- **Conferido no servidor do Roblox (`dourados_check.py`, 41 conferências):** item pintado e devolvido igual, o boneco enchendo, voando e murchando, o cartaz, o aviso, a volta pela polícia, 1,4 vez o tamanho nas costas, o escondido apagado, o cartão da entrega e o custo com tudo aceso de uma vez (0,5 ms por quadro no servidor do Roblox, que não é um celular).
- **Não conferido:** nada foi visto no Studio nem num celular. Comida que já é dourada (coxinha, pastel, pão) muda menos de cor que as outras; nela contam o reflexo, o brilho passando e o boneco no telhado.

## Clima maluco (24/12/2026, publicado na versão 406)

A cada 10 minutos, no meio do caminho entre dois carros-fortes, a rua muda por 2 minutos. São dois (eram três: a neblina de pastel saiu, veja a C2), e nunca vem o mesmo duas vezes seguidas. Os números ficam em `Config.Clima`; as contas, em `Shared/ClimaRules`; o servidor, em `Game/Clima`; a tela, em `ClimaFX`. O servidor só diz qual é e quando começou (atributos `Clima`, `ClimaAt` e `ClimaNext` do Workspace); cada tela desenha a sua.

- **Decisão C1: apagão.** "Ninguém pagou a conta de luz!" Vira noite sem lua e a rua apaga por quarteirões, de longe para perto, com o barulho da chave caindo. Câmera e laser das lojas param de verdade (o servidor é quem para). Uma vela enfiada numa garrafa acende perto da porta de cada loja, e cada ladrão liga a lanterna do celular. O Museu tem gerador e continua aceso. No fim alguém sopra as velas e a luz volta em onda.
- **Decisão C2: a neblina de pastel SAIU (pedido do dono, depois da versão 418: "tirar a tempestade de areia").** Era a fumaça bege que cobria a rua por 2 minutos. Saíram a fumaça, os pastéis queimados, os avisos e a parte da polícia que enxergava menos. Junto saiu a poeira que soprava no Deserto (`Config.Weather.Zones`), e a névoa de lá (`Fog` da zona 3) caiu de 1,6 para 0,6: o ar mais limpo da avenida, com a mesma luz quente. No Natal continua nevando no Deserto.
- **Decisão C3: chuva de dinheiro.** "Ih, rasgou o saco de dinheiro!" O helicóptero da polícia passa soltando nota. Seis vezes, de 18 em 18 segundos, caem 5 notas na avenida perto de cada um; cada pessoa vê e pega só as suas. As 30 notas juntas valem **dois terços de uma viagem de roubo da zona da pessoa** (o caixa da loja grande que a arma dela já encara). Valiam uma viagem inteira enquanto a neblina de pastel dividia a fila (decisão CS3): eram duas chuvas por hora, agora são três, e a hora paga o mesmo. Quem paga é o `Game/NoteRain`, o mesmo do carro-forte, pela posição que o servidor vê. O helicóptero e as notas de enfeite são só desenho. Ele anda na frente da pessoa, passa por cima do arco de cada zona, voa mais baixo na Cidade Neon (por baixo dos carros voadores) e só para longe dos arcos.
- **Decisão C4: a hora.** O carro-forte sai aos 2min30 de cada 10 minutos; o clima, aos 7min30. Os 2 minutos dele nunca cobrem a virada das vitrines nem o carro-forte. O `clima_spec` confere.
- **Decisão C5: pouco na tela.** Uma frase curta 12 segundos antes, uma quando começa (e "Pagaram a conta" no apagão), com no máximo 36 sinais, para a letra não ficar miúda no celular (o `clima_spec` barra). O reloginho do canto mostra "Clima maluco em" só no último minuto, no lugar do relógio das vitrines.
- **Decisão C6: tudo volta.** Cada luz, letreiro e neon guarda como estava e volta igual; se outro sistema mexeu numa luz no meio, ela fica como ele deixou. Quem ainda está na lição não vê clima nenhum. Quem entra no servidor no meio já chega com a rua mudada.
- **Gráficos leves:** só a própria lanterna, vela sem luz em volta, menos notas de enfeite. **Menos movimento:** nada pisca, balança ou voa; a luz apaga de uma vez.
- **Modelos novos, sem ID:** `VelaGarrafa` e `SacoRasgado` (`art/blender/Clima.py`). Enquanto não forem enviados ao grupo, o jogo usa peças simples no lugar. O helicóptero, o celular e o pastel gigante já estão no ar. Ícone novo, sem ID: `clima` (`art/icons/clima.png`).
- **Desligar um deles:** tirar o nome dele de `Config.Clima.Order` (a fila aceita qualquer tamanho; o `clima_spec` avisa se sobrar repetido).
- **Conferido no servidor do Roblox (`clima_check.py`, 54 conferências):** o apagão de dia e de noite apaga 580 coisas em ondas e devolve o mapa inteiro igual, peça por peça; a vela e a lanterna; a câmera e o laser parados; as 6 vezes da chuva pagando exatamente o prêmio, uma vez; o helicóptero; quem entra no meio, com gráficos leves; quem está na lição. Custo: de 0,5 a 0,7 ms por quadro (no servidor do Roblox, que não é um celular).
- **Não conferido:** nada foi visto no Studio nem num celular; ninguém ouviu os sons.

## A rua de cada zona, a noite mais viva e o tamanho das lixeiras e dos carros (24/12/2026, publicado na versão 406)

O dono pediu a rua de cada zona e a noite mais viva, sem encher o mapa, e avisou que a lixeira e os carros estavam muito pequenos. A tabela por zona está no GDD, 13.1. Largura da pista, colisão, portas, notas do começo, trânsito e caminhos dos pedestres não mudaram.

- **Decisão U1: a zona aparece primeiro no chão e na cor**, depois num poste próprio, depois em uma ou duas peças grandes. Saíram 39 enfeites pequenos (lixeiras comuns, vasos, hidrantes e muretas) e entraram 22 maiores; os 40 postes só trocaram de modelo. A Cidade Neon ficou como estava.
- **Decisão U2: a noite não ganhou nenhuma luz dinâmica.** A luz no chão é uma imagem (`PocaLuz`, 20 peças, duas poças em cada), longe o bastante da pista e da calçada para não cintilar. Fica acesa também com gráficos baixos, onde os postes apagam.
- **Decisão U3: os vagalumes tomam o lugar das folhas do Bairro de noite** (`Config.Weather.Night`), 5 por segundo. No Natal, neva.
- **Decisão U4: a lixeira de se esconder ficou 2,2 vezes maior** (3,9 de altura; o boneco tem 5,3). A pessoa pula por cima da borda, a tampa abre e bate depois que ela some lá dentro. O alcance do botão, as regras e os 15 lugares são os mesmos; as quatro lixeiras comuns do Bairro saíram.
- **Decisão U5: os carros parados ficaram 1,45 vez maiores,** o mesmo tamanho da viatura. Nove dos dez couberam (`builder/carros.py` procura o lugar): seis ficaram onde estavam ou andaram até 2 studs, e os três das mansões viraram de lado na frente da porta. O décimo, a picape do posto, saiu: não cabia entre as bombas. Nenhum carro comum anda na rua.
- **Decisão U6: as bandeirinhas e o varal de luz ficam em poucos trechos,** no alto, para a avenida e os letreiros continuarem à vista.
- **Falta enviar ao Roblox** 10 modelos (`PosteBairro`, `PostePraia`, `PosteDeserto`, `PosteNobre`, `Bandeirinhas`, `Orelhao`, `VaralRoupa`, `ChineloPerdido`, `CactoChapeu`, `CarameloOuro`) e 6 imagens (`calcada_caquinho`, `calcadao_ondas`, `calcada_nobre`, `areia_beira`, `poca_luz`, `lua`). Sem os modelos aparecem as peças em blocos; sem as imagens, a calçada lisa na cor da zona, a lua do Roblox e nenhuma poça de luz. A lixeira e os carros usam os modelos que já estão lá.
- **Peso** (contas do `test_builder.py` e do `test_leve.py`, com as imagens novas): pior vista 567.513 triângulos (hoje 565.894, teto 600.000); dentro dos muros 1.235.598 (hoje 1.249.709); malha guardada 494.715 (hoje 488.731, teto 500.000); 9.836 peças no mapa (hoje 9.928) e 11.980 com o jogo rodando (hoje 11.937, teto 12.000: sobram 20 para o resto da versão).
- **Conferido num servidor do Roblox:** `rua_check.py` 0 falhas, `escape_check.py` 25 de 25, `anim_check.py` 21 de 21, `trafego_check.py` 0 falhas. A primeira rodada do `rua_check.py` achou a luz no chão girada (na face de cima, a tela do Roblox vira 90 graus); o gerador já sai certo.
- **Não conferido:** como a lua, a luz no chão e os vagalumes aparecem na tela do jogo; o pulo na lixeira com um jogador de verdade; um celular de verdade; o Studio.

## Cenas curtas (24/12/2026, publicadas na versão 406)

Sete coisas que aparecem e somem. Nenhuma peça fica no mapa, e não há modelo nem som novo para enviar (as imagens são os seis desenhinhos de "O povo da rua"). Preço, prêmio, tempo, polícia e save são os de antes. Os números ficam em `Config` (de `BaseUp` a `ZoneTitle`), as contas em módulos puros do `Shared` (testados no Lune) e o desenho em `StarterPlayerScripts`.

| Cena | Quando | Quanto dura | Tira a câmera? |
|---|---|---|---|
| Melhorou a base (`BaseUp`) | compra de casa, cerca, máquina ou esteira | 2,1 s (com a câmera, uns 2,9 s) | só na primeira de cada uma e nos níveis grandes, com PULAR |
| Foto da delegacia (`MugShot`) | derrubado com o malote pela polícia ou pelo segurança | 2,1 s, dentro do tempo no chão | não; um toque tira |
| Câmera de segurança (`VaultCam`) | alguém abriu o cofre da pessoa e ela está longe | 3,2 s, no canto | não |
| O cofre abre (`VaultCam`) | para quem rouba o cofre de outra base | 1,7 s | não |
| O povo reage (`Crowd`) | alarme de loja a até 110 studs | 5 a 9 s | não |
| Boneco vivo (`LiveBody`) | parado, na loja antes do alarme, sem fôlego ou caindo do alto | o clipe | não |
| Entrega (`Cheer`) | dinheiro na mão, conforme o valor e a raridade | 1 a 2,6 s | não |
| Nome da zona (`ZoneTitle`) | primeira vez em cada zona, por sessão | 2 s | não |

- **Decisão K1: a cena não sabe de dinheiro.** O servidor só avisa quem foi derrubado com o malote (`Combat`, `Guards`) e quem teve o cofre aberto (`Invasion`). Se a cena falhar, a compra, o roubo e a entrega valem do mesmo jeito.
- **Decisão K2: ninguém perde o controle em perigo.** Com alguém atrás (`Chased`), nada disto começa e o que está na tela sai. Com "Menos movimento", a peça nova só aparece no lugar, a foto e a TV ficam paradas e o boneco vivo não roda.
- **Decisão K3: a foto sai no máximo uma vez a cada 4 minutos** (`MugShot.Every`) e nunca aumenta o tempo no chão. São 54 crimes escritos: um por item, mais os das lojas, o do cofre e o de quem não levava nada.
- **Decisão K4: na Pastelaria não entra atendente novo.** A cena do caixa que o dono aprovou ficou igual; o pasteleiro de sempre é quem corre, depois dela.
- **Decisão K5: um jeito só de tocar um clipe:** `BodyAnim.Play(boneco, "Nome", { looped, speed, seconds })`, que devolve a função que para. A receita de um clipe novo está no alto do `BodyAnim.luau`; as dancinhas pagas entram por ali.
- **Decisão K6: o dono troca o que quiser.** Animação do corpo em `Config.Animations` e efeito em `ReplicatedStorage/VFX` (`MelhoriaBase`, `CofreAberto`, `Comemoracao`): `docs/animacoes-do-dono.md`. Sem eles, vale o nosso.
- **Decisão K7: com a casa por dentro** (`Config.Home`), a cena do cofre abre o cofre grande do salão, sem precisar de aviso nenhum; o dono que está na sala com o ladrão não recebe a TV; e a câmera da melhoria não sai de dentro da casa para mostrar o quintal: a peça nova só aparece no lugar.
- **Conferido no servidor do Roblox:** o `tools/smoke/cenas_check.py` roda as sete partes com bonecos R15 e R6, em duas línguas e seis telas; e as conferências que já existiam e usam os arquivos mexidos.
- **Fotos e filmes de estudo:** `tools/preview/cenas.py` desenha as cenas no mapa de verdade, com as contas do jogo.
- **Não conferido:** nenhum jogador de verdade viu as cenas; nada foi visto no Studio nem num celular; ninguém ouviu os sons; o desempenho num aparelho não foi medido. As animações de corpo são as nossas, feitas em código.

## Letreiros das cinco lojas grandes (24/12/2026, publicados na versão 406)

O dono achou as placas "muito genéricas": eram cinco tábuas retangulares iguais, com texto e bolinhas de luz, e o telhado cobria metade do nome da Joalheria e do Quiosque para quem olha da rua. Agora cada loja se reconhece pela forma, sem ler, e em cada letreiro um bicho mascarado está roubando alguma coisa.

- **Pastel & Cia:** o pastel de feira gigante mordido, e o pombo puxando o queijo. **Quiosque Maré:** a prancha mordida, e o tubarão que nada na palha do telhado com o guarda-sol da praia. **Posto Estrada:** a bomba antiga, a mangueira em volta do nome na estrada, e o jegue bebendo gasolina atrás do cartaz "FIADO SÓ AMANHÃ" ("FREE GAS TOMORROW"). **Eletro Zap:** o gato de luz tomando choque no poste, e o benjamim de três andares lotado de tomadas. **Joalheria Estrela:** o anel gigante com a pedra girando, e o papagaio madame com o colar de pérolas.
- **Decisão LT1: letreiro e fachada são modelos separados.** Os cinco `Letreiro<Loja>` (`art/blender/Letreiros.py`) ficam em cima do telhado, pela âncora de `builder/letreiros.py`; o pastel, a xícara e o diamante que ficavam soltos no telhado das fachadas saíram, porque ficavam na frente do nome ou repetiam a ideia. Nenhuma peça nova ocupa o chão.
- **Decisão LT2: o nome é letra 3D, uma malha por idioma**, igual às entradas das zonas (`Letras3D.py` e `SignRules`): cada tela mostra só a da pessoa, e o servidor já entrega o inglês escondido. O texto continua sendo o `SIGN_<Loja>`.
- **Decisão LT3: sem o modelo, fica a tábua antiga com o nome escrito.** Os cinco modelos ainda não foram enviados (ID 0 em `Config.Models`).
- **Decisão LT4: de noite só o nome e as luzinhas acendem**, e cada nome no seu tom (`NightTone`): letra clara no tom cheio vira um borrão. No Eletro Zap, onde é sempre fim de tarde, cada letra tem só um fio de neon no meio: com a letra inteira acesa, o brilho da Cidade Neon apagava o nome.
- **Decisão LT5: a câmera da tela de título voa mais alto** (de 26 a 34 para 44 studs de altura): os voos de antes passavam a menos de 1 stud do letreiro do Posto e por dentro das entradas novas das zonas.
- **Peso:** com os dois idiomas, de 6.171 a 8.286 triângulos por letreiro; cada pessoa desenha no máximo 6.798 (só o idioma dela). Passa dos 5 mil que eu queria em quatro dos cinco. As três fachadas que perderam a peça do telhado ficaram 1.370 triângulos mais leves.
- **Conferido:** `tests/test_letreiros.py` (nome inteiro visto da rua, vindo dos dois lados e no celular; nada encosta em tirolesa, trampolim, porta ou câmera de roubo) e, num servidor de verdade do Roblox, `tools/smoke/letreiros_check.py` com 0 falhas. Fotos da prévia: de dia nos dois idiomas, de noite e de perto em português.
- **Pendência LT6: os tetos de peso do mapa.** Com os letreiros, o mapa tem 1.273.315 triângulos (teto 1.250.000) e 518.833 em modelos diferentes (teto 500.000), então `test_swap_triangle_budget` acusa; antes deles eram 1.249.709 e 488.731. O que o celular desenha de um lugar só, no pior ponto da avenida, é 573.392 (teto 600.000) e cabe. As peças do mapa foram a 12.072 e o teto delas subiu de 12.000 para 12.200, como nas entradas das zonas. Quem juntar as partes decide: subir os dois tetos ou cortar triângulos.
- **Não conferido:** nenhum jogador de verdade viu os letreiros; nada foi visto no Studio nem num celular; o desempenho num aparelho não foi medido. As fotos são da prévia, que imita a luz do Roblox sem ser igual a ela.
- **Feito ao juntar:** os cinco modelos antigos `Placa<Loja>` e o `Placas.py` saíram do código (nada mais os usava).

## Consertos do jogo no ar (24/12/2026, publicados na versão 404 do lugar)

O dono, testando a versão 403: "quando vai roubar do caixa nao esta fazendo as animacoes que ja fizemos" e "o muro ta transparente".

- **A cena do roubo era cortada pelo próprio alarme.** Nas zonas 2 a 5, segurar E chama o segurança e a polícia no mesmo instante; o atributo `Chased` ligava e o `RobberyFX` não começava, ou parava, a cena. Agora ela passa inteira; com alguém a menos de 16 studs (`Scene.Danger`) só a câmera volta para a pessoa. Um toque no direcional (menos de 0,3 s) não corta, e quem aperta correndo vê a cena assim que para.
- **A câmera passa em todo roubo de caixa** (era no primeiro e depois a cada cinco). Nas vitrines, quanto mais raro, mais vezes: Comum 1 em 3, Raro 1 em 2, Épico e Lendário sempre (`Scene.Every`). Quem pulou não vê de novo naquela loja.
- **O muro segura o dono também.** As peças do cercado estavam no grupo de colisão do portão, que o dono atravessa; a cabeça aparecia do outro lado. Agora só o vão do portão dá passagem, e as caixas do muro ficaram opacas dentro do modelo, para a câmera do Roblox não passar para trás dele.
- **Conferido no servidor do Roblox:** `roubo_check.py --caixas` (41 pontos) e `--itens` (25) e `game_check.py` (253, com os cinco lados do cercado nas sete bases).
- **Publicado com o sim do dono (24/12/2026, 17h36 de Brasília, versão 404 do lugar 72045209584971)**, só com estes dois consertos. O código no ar é igual ao do arquivo (161 de 161 scripts), a cena do caixa passou de novo no jogo no ar (41 pontos) e os servidores foram reiniciados às 17h39. As 30 conferências rodaram depois disso no jogo no ar, todas sem falha.
- **Não conferido:** a cena e o muro na tela de um jogador de verdade.

## Entradas das zonas (24/12/2026, publicadas na versão 406)

O dono apontou dois problemas nas placas das zonas: um cartão escuro que ficava sempre voando em cima de cada arco, e os cinco arcos com a mesma cara. O cartão saiu, e cada zona ganhou uma entrada só dela.

- **O que voava era o cartão `ZoneInfoSign`** (nome, estrelas de perigo e arma), sempre virado para a câmera e com tamanho fixo na tela: no celular ele tapava um quarto da altura. O perigo e a arma já aparecem na lista de golpes do celular. Os **carros voadores** da Cidade Neon também passavam o tempo todo em cima das entradas 4 e 5: as duas rotas baixas agora ficam entre elas, a 35 studs ou mais de cada uma.
- **Seis modelos novos** (`art/blender/Entradas.py`): `ArcoBairro` (postes de madeira com fio embolado, o nome do jogo, o caramelo mascarado com a linguiça, tênis no fio e pipa), `ArcoPraia` (duas pranchas, nome em boias penduradas, o 2 é um pato de boia, a gaivota mascarada levou o chinelo), `ArcoDeserto` (cactos de chapéu, nome em tábuas pregadas, o bode mascarado bebendo do galão), `ArcoNeon` (torres de caixa de som, letras de letreiros diferentes com fita, um O que falha, o mico mascarado abraçado numa lâmpada acesa, com a tomada pendurada no rabo), `ArcoNobre` (colunas com arbusto em cifrão, moldura dourada, a capivara mascarada de peruca de barão com os talheres) e `ArcoObra` (o tapume NOVAS ZONAS, com o tatu mascarado de cone).
- **Decisão E1: o nome é uma malha 3D por idioma** (`Letras3D.py`, `SignRules`). O modelo traz `NomePt` e `NomeEn`; a tela de cada pessoa esconde a que não é a dela (`WorldSigns.localizeMesh`). Uma placa nova com nome em 3D usa o mesmo caminho: as peças com `Pt` ou `En` no fim do rótulo e a âncora com `Alpha_<Rótulo>En = 1`.
- **Decisão E2: as frases são texto do jogo**, em letra de pincel (`PermanentMarker`), com `TextKey`: a plaquinha de cada entrada e as costas, que quem volta com o malote lê. O lugar de cada uma está em `art/blender/plaquinhas.json`, lido pelo Blender (a tábua) e pelo gerador (`builder/placas.py`).
- **Decisão E3: nada flutua e nada gira sem parar.** O bicho balança poucos graus e a letra O falha de leve (`WorldLife`, contas em `WorldLifeRules`); com gráficos baixos ou menos movimento, tudo fica parado.
- **De noite o nome acende na cor dele** (`NightGlow` + `NightSign` + `NightTone`, o mesmo jeito dos letreiros das lojas).
- **A capivara não usa cartola nem gravata-borboleta**: num bicho marrom isso fica igual ao urso de um jogo de terror famoso. A primeira versão tinha, e virou peruca de barão com babado de renda. Ao mexer nos bichos, olhe a silhueta antes: máscara e roubo são nossos, o resto não pode lembrar personagem de ninguém.
- **As duas placas mais sem graça da rua também mudaram**, sem modelo novo e sem triângulo a mais. A placa de rua (`PlacaRua`) era a mesma azul nas cinco zonas e agora
  tem as cores e a letra da entrada da zona dela (`street.LOOKS`). Os quatro outdoors da Cidade Neon diziam "24H", "ZAP!", "NEON" e "★★★" e agora contam uma piada
  cada um (`neon.OUTDOOR_JOKES`, em PT e EN). Ficaram para outra rodada: a placa FERRO-VELHO, o PONTO de ônibus e os seis letreiros verticais da Cidade Neon.
- Os pilares que colidem continuam nos mesmos lugares e a rua continua livre (nada a menos de 11,5 studs do chão em cima da pista).
- **Peso:** os seis modelos somam 39.009 triângulos diferentes, no lugar dos 6.220 dos seis antigos; 16.922 são as letras em duas línguas, e a tela
  desenha uma só (de 2.800 a 7.600 por entrada). No mapa, só com esta frente (a soma com as outras é da junção): malha guardada 521.520 (antes 488.731), pior vista 570.944 (antes 565.894; teto 600.000), tudo ao mesmo
  tempo 1.275.255 (teto 1.300.000), 9.887 peças no arquivo (antes 9.928). **A malha guardada passa do teto antigo de 500.000**: o teste foi a 540.000 nesta frente, e a
  decisão final (aceitar ou cortar) fica para a junção, que soma todas as frentes. Onde cortar primeiro, se precisar: as letras em inglês (7.272) e os bichos.
- **Com a festa de Natal ligada, a pior vista fica em 599.991 só com esta frente, quase no teto de 600.000** (`test_natal_orcamento`; antes dela eram 594.941).
  **Na soma com as outras frentes o teste falha: 607.876.** Os modelos novos que mais pesam nesse lugar são os dez `PosteBairro` (6.870), o `LetreiroPastelaria` (5.758), os
  dez `PostePraia` (5.180) e o `LetreiroQuiosque` (4.976); as duas entradas somam 7.183 (as antigas, 2.133). Falta decidir onde cortar. As entradas 1 e 2 aparecem
  juntas desse lugar (x = 135) e por isso foram feitas mais leves que as outras: alívio mais forte (`simplify.DISTANCE`), menos no nome (`Model.crisp`), e um teste
  que não deixa as duas somarem mais de 7.190. Qualquer peça nova perto da entrada da Praia precisa tirar outra de lá. O preço do corte é o contorno das letras da PRAIA, mais quadrado que na primeira versão: se sobrar
  espaço, baixe os `tol` do nome em `arco_praia` (hoje 0,05 e 0,18; eram 0,013 e 0,07).
- **Falta enviar os seis modelos ao grupo** (ID 0 em `Config.Models`). Enquanto isso, o jogo mostra a reserva: dois pilares, uma trave e a placa com o nome.
- **Conferido:** os testes do que mudou, as regras em Lune e o selene sem falha; no servidor do Roblox, o `placas_check.py` com os seis modelos de mentira
  (os nomes e os lugares das peças de verdade): a troca, o idioma em cada tela, as frases, nada voando, o que balança e para com menos movimento, o nome aceso de noite e de volta
  de manhã, a rua livre em 1.128 raios. O mapa foi comparado peça por peça com o de antes: fora das entradas e das rotas dos carros voadores, só a última pista dos
  pedestres ficou 0,15 stud mais comprida (e a viatura da zona 5 andou 0,07).
- **Não conferido:** nada foi visto no Studio, num celular ou por um jogador de verdade; os modelos ainda não foram enviados, então o Roblox nunca abriu esses arquivos; o desempenho num aparelho não foi medido.

## Skate vivo (24/12/2026, publicado na versão 406)

O dono mandou uma foto do boneco dele em pé e reto em cima do skate, por trás, e disse que parecia estar parado. Agora ele rema, dobra o joelho, tomba na curva, faz manobra no pulo e freia, e a prancha se mexe junto.

| Momento | O corpo | A prancha |
|---|---|---|
| Parado | o pé direito no chão, o esquerdo em cima; respira e olha em volta | vai e volta debaixo do pé |
| Saindo | três empurrões fortes, com poeira no pé | nariz mexendo a cada empurrão |
| Andando | base baixa, o peso troca de lado; um empurrão a cada 2,4 s mais ou menos, no ritmo da velocidade | balança com o peso |
| Curva | a mão de dentro quase no chão, a de fora no alto | tomba com o corpo |
| Pulo | agacha, bate o rabo, sobe os joelhos; no chão, amassa e solta poeira | vai no pé, e gira a manobra do estilo |
| Freada | corpo para trás, braço no alto | nariz para cima, o rabo riscando faísca |

As manobras: Clássico roda no eixo comprido, Neon gira deitada, Fogo faz as duas juntas, Gelo tem a mão agarrando a borda, Ouro gira o corpo inteiro e Arco-íris roda duas vezes.

- **Os movimentos são do Blender:** `art/blender/Manobras.py` anima os controles (onde pisa cada pé, o quadril, a prancha) no mesmo esqueleto das armas e grava o `Shared/SkateMoves`. O `Shared/SkateRules` mistura os movimentos pela velocidade, pela curva e pelo pulo de verdade, e só no fim dobra as pernas. O `SkateFX` desenha.
- **Decisão SK1: nada disso passa pelo servidor.** Velocidade, altura e tempo do pulo, preço e queda são os de antes. A prancha se mexe pela solda (C0) só na tela de cada um, e volta ao lugar quando a pessoa desce.
- **Decisão SK2: o pé manda na perna.** A conta parte de onde o pé pisa, então ele não entra na prancha nem flutua, em boneco de qualquer tamanho. Quem não alcança o chão abaixa o quadril.
- **Decisão SK3: com o malote, o braço direito é do malote** (o clipe `Carry` toca por baixo) e a manobra fica menor.
- **Decisão SK4: o rastro nasce fino e transparente, deitado no chão, meio stud atrás da prancha, e não nasce no ar.** Antes ele nascia colado e virado para a câmera, e por trás virava uma bola branca de luz; no pulo, a fita em pé virava um paredão na frente da câmera.
- **Decisão SK5: quem está longe gasta menos.** Até 45 studs, todo quadro; até 90, um quadro em três; mais longe, quatro vezes por segundo; depois de 130 (70 com gráficos baixos), nada. Gráficos baixos: metade das vezes, sem poeira e sem faísca. "Menos movimento": a pose de andar, parada.
- O boneco antigo (R6) e quem puser um ID no `SkateRide` ficam com a pose de antes, que só tomba na curva.
- **Não precisa enviar nada ao Roblox:** sem modelo, imagem ou som novo.
- **Conferido com números** (`tests/skate_spec.luau`, quatro tamanhos de boneco): o pé plantado fica a menos de 0,01 stud da lixa e do chão, e nenhum pé pula mais que 0,44 stud de um quadro para o outro. O `tests/test_skate.py` confere que a prancha das contas é a do modelo e que o `SkateMoves` é o que o Blender grava.
- **Conferido no servidor do Roblox** (`anim_check.py`, 23 pontos): com um skate soldado como o do jogo, a prancha rola parada, a remada varre o chão com poeira, a manobra gira, a freada empina e tudo volta ao encaixe. A conta de um quadro leva 26 microssegundos por pessoa nesse servidor; um celular é mais lento.
- **Não conferido:** ninguém viu no Studio nem num celular de verdade, e o custo num aparelho não foi medido. O rastro só foi visto na nossa prévia, que imita o do Roblox.

## Animações das armas (24/12/2026, publicado na versão 406)

As sete armas ligadas ganharam cada uma o seu jeito de sacar, segurar, bater e derrubar. O terceiro golpe seguido é outro, maior. Os golpes nasceram no Blender (`art/blender/Golpes.py`): um esqueleto do tamanho do boneco do jogo, pé e mão com IK, e a curva reduzida para poucos quadros no `Shared/WeaponClips`.

| Arma | Quem é | Sacar | Golpes A, B e C | Como derruba |
|---|---|---|---|---|
| Soco | boxe de rua | soco na palma da mão | direto, gancho de esquerda e o gancho que sobe pulando | roda feito pião e cai sentado |
| Chinelo | mãe brava | tira do pé | por cima, de lado e o corpo inteiro rodando; ele volta para a mão | cai duro feito tábua, com a sola na cara |
| Taco de Madeira | malandro | gira no pulso e descansa no ombro | rebatida, volta e a que vem de baixo e termina no alto | sai voando e quica |
| Pé de Cabra | capanga | sai do casaco e bate na palma | finca de cima, arromba de baixo e o moinho | vira de ponta-cabeça |
| Estilingue | moleque | estica a borracha para testar | em pé, deitado e puxando até quase cair para trás | tomba devagar, com passarinho em volta |
| Taco de Alumínio | pesado | vem arrastado no chão | o pião (acerta em volta), a volta de baixo e a marretada com pulo | afunda no chão feito prego |
| Pistola | herói de filme | gira no dedo | dois tiros com tranco e um de lado, girando no dedo; no fim sopra o cano | pisca o esqueletinho e cai chamuscado |

- **Decisão W1: o servidor continua decidindo tudo.** Dano, alcance, intervalo, mira e quem foi acertado são os de antes. Ele só passou a dizer, no aviso que já mandava, quem bateu e em quem, para o desenho saber. O pedido sai no toque do botão, como antes; a conta do desenho leva de 0,4 a 1,2 ms (medida no servidor do Roblox).
- **Decisão W2: o desenho do acerto espera a arma chegar** (de 0,05 a 0,24 s; no chinelo e na pedrinha, o tempo do voo). O dano já entrou; só o som, a estrela e o corpo de quem apanhou esperam, para a pancada parecer pancada.
- **Decisão W3: a paradinha (0,05 a 0,08 s) é só na tela de quem bateu.** Ninguém para de andar por causa dela, e "menos movimento" desliga.
- **Decisão W4: bater corta o sacar na hora.** Quem troca de arma e clica no mesmo instante bate no mesmo instante.
- **Decisão W5: segurar fica por baixo de tudo.** Malote, cena, esconderijo, skate e tonto mandam mais; a arma some da mão quando uma cena usa os braços e volta depois.
- **Decisão W6: nenhum texto nos golpes.** O que aparece é peça em 3D com contorno: a lua da arma, a estrela, a poeira e, em quem cai, a sola, o raio ou o passarinho. Tudo do golpe some em até 0,5 s.
- **Decisão W7: o nocaute é só desenho.** O corpo de verdade fica onde o servidor deixou, e no fim a pose casa com a do tonto. "Menos movimento" fica no tonto de sempre.
- **Decisão W8: gráficos baixos ficam só com a lua e a estrela,** sem poeira nem partícula. No máximo quatro corpos brilham ao mesmo tempo. Boneco antigo (R6) recebe a mesma pose, traduzida.
- **Decisão W9: a barra das armas é o cinto do ladrão.** Cada arma fica enfiada na alça dela, sem caixa; a escolhida pula do cinto e ganha a cor dela. Lugar, tamanho e toque são os mesmos.
- O dono pode trocar qualquer um dos 57 movimentos por um dele (parte 4 do `animacoes-do-dono.md`) e o efeito de cada balanço, acerto e nocaute por um do VFX Studio (parte 3).
- **Precisa enviar ao Roblox, depois do sim do dono, 11 modelos pequenos:** LuaSoco, LuaChinelo, LuaTaco, LuaPeDeCabra, LuaAluminio, EstrelaPancada, AnelChao, PoeiraRedonda, RaioChoque, PassarinhoTonto e SolaCarimbo. Até lá entra uma versão de reserva em peças simples, com as mesmas cores.
- **Conferido:** no código já junto com a casa, o malote e os pedestres: selene sem erro nem aviso; Lune inteiro, 93 ok; os testes em Python do guia, dos golpes, dos textos e dos modelos, 104 passaram. No servidor do Roblox, em lugar de teste e sem jogador de verdade: `armas_check.py` 136 ok (sacar, segurar, os 21 golpes, os 7 nocautes, o quepe que voa e volta, "menos movimento", gráficos baixos e dez pessoas batendo juntas: 1,5 ms por quadro), `anim_check.py` 21 ok, `screens_check.py` 161 ok (a barra) e `malote_check.py` 41 ok. Depois de juntar também o skate, a esteira e o portão, os dois primeiros de novo: 136 e 23 ok.
- **Não conferido:** ninguém viu no Studio nem num celular de verdade, e ninguém ouviu os sons. No servidor de teste as armas e as peças do golpe são as de reserva; os modelos do Blender só foram vistos na prévia (`tools/preview/golpes.py`).


## O povo da rua (24/12/2026, publicado na versão 406)

Os pedestres de antes eram oito corpos lisos do Roblox com a camisa pintada. Agora são 12 pessoas, cada uma com roupa, cabelo, tralha, andar e mania próprios. Os números e as cores ficam em `Config.PedestrianLook`; as contas do corpo, em `Shared/PedRig`; o jeito de se mexer, em `Shared/PedClips`; quem monta, em `Game/PedestrianBodies`; quem anda com eles, em `Pedestrians`.

| Pessoa (código) | Onde anda | Parada | Quando foge |
|---|---|---|---|
| Vó Cida (`Vo`) | em toda parte | dá bronca de dedo em pé | roda a sacola no ar |
| Jeferson (`Entregador`) | em toda parte | procura o número da casa coçando o capacete | segura o capacete |
| Norberto (`Executivo`) | em toda parte | olha o relógio e bate o pé | põe a maleta na cabeça |
| Bia (`Estudante`) | em toda parte | dança com o fone | corre de braços para trás |
| Juninho (`Craque`) | praça e Bairro | faz embaixadinha | leva a bola debaixo do braço |
| Seu Tião (`Vendedor`) | Bairro e Praia | grita o pregão do picolé | abraça o isopor |
| Kauã (`Surfista`) | Praia | faz o sinal de boa onda | agarra a prancha |
| Walter (`Turista`) | Praia e Deserto | agacha e tira foto | segura o chapéu |
| Zeca (`Roqueiro`) | Deserto e Cidade Neon | toca guitarra no ar | protege o moicano |
| DJ Nati (`DJ`) | Cidade Neon | mixa com a mão no fone | não larga a caixa de som |
| Dona Vivi (`Madame`) | Bairro Nobre | se abana | passo miúdo de salto, a bolsa no alto |
| Seu Zé (`Jardineiro`) | Bairro e Bairro Nobre | rega o canteiro | abraça a planta |

- **Decisão PV1: um corpo que todos dividem e um modelo só de cada um.** O corpo (`PedCorpo`, 1.726 triângulos) é pintado com as cores da pessoa; por cima vai o modelo dela (670 a 950), com o cabelo, a roupa de volume e a tralha. A malha nova soma 11.998 triângulos, com teto de 12.000 (teste `test_pedestres.py`). As juntas são as do R15, então as animações do jogo continuam valendo.
- **Decisão PV2: o número de gente na rua não mudou:** 12 por jogador e 6 com gráficos baixos, só na tela de quem está perto. Cada pessoa tem de 30 a 33 peças (a reserva, 19 a 21).
- **Decisão PV3: ninguém é atropelado, machucado nem roubado.** Todos só levam susto e correm. O caminho nas calçadas (`WalkPlan`) é o de antes.
- **Decisão PV4: o jeito próprio só toca perto** (90 studs; 45 com gráficos baixos). Mais longe, ou com "Menos movimento", vale o andar do Roblox, sem mania, pulo nem tchau.
- **Decisão PV5: a parada na calçada passou de 1 a 3 s para 2,4 a 5 s**, para dar tempo de ver a mania.
- **Decisão PV6: ninguém da rua fala com texto** (o dono: "vai ficar muita coisa poluída na tela; se for em PNG, aí dá pra querer"). As frases do atendente, de quem passa e do cachorro saíram do jogo. No lugar, um desenhinho de uns 40 pixels em cima da cabeça, sem caixa nem balão: o susto e depois o grito de quem corre, o celular filmando quando alguém está levando o Lendário, a cara brava no cachorro. O `Crowd` só diz quando; o módulo `Mood` (`Config.Mood`) garante um por vez na tela, com 6 s de respiro, só de perto e nunca durante uma cena ou com a polícia atrás.
- **Decisão PV6b: sem a imagem não aparece nada** (nunca um texto no lugar). As seis imagens são `art/icons/mood_*.png`, desenhadas pelo `art/icones_base.py`, com três cores no máximo e contorno grosso; `mood_suor` e `mood_algema` são da polícia, e a cara brava serve para gente e para bicho.
- **O pulo vem antes da corrida:** 0,45 s olhando para a porta da loja, de boca aberta.
- **Decisão PV7: sem os modelos, a reserva.** Com ID 0, ou se um modelo não carregar em 10 s, a pessoa é o corpo do Roblox com a mesma roupa pintada e as peças do `Extras`, com as mesmas animações.
- **Para enviar ao grupo (com o sim do dono):** `PedCorpo`, `PedVo`, `PedEntregador`, `PedExecutivo`, `PedEstudante`, `PedCraque`, `PedSurfista`, `PedVendedor`, `PedTurista`, `PedRoqueiro`, `PedDJ`, `PedMadame` e `PedJardineiro`. Eles carregam no `ServerStorage.Models3D`: só o corpo pronto vai para a tela. E seis imagens: `mood_susto`, `mood_grito`, `mood_celular`, `mood_bravo`, `mood_suor` e `mood_algema`.
- **Conferido no servidor do Roblox (24/12/2026, sem física):** o `tools/smoke/pedestrians_check.py`, com os 13 modelos trocados por dublês das mesmas medidas; e a parte do povo do `tools/smoke/cenas_check.py`, com imagens de mentira: um desenhinho por vez e nenhum texto em cima de ninguém.
- **Fotos de estudo:** `tools/preview/pedestres.py` (a turma, no Blender) e `tools/preview/pedestres_rua.py` (na rua de cada zona e no alarme).
- **Não conferido:** os modelos de verdade no Roblox (faltam os IDs); nada foi visto no Studio nem num celular; o desempenho num aparelho não foi medido.

## Portão da base que abre e fecha (24/12/2026, publicado na versão 406)

O dono, com a foto do portão de grade: "isso aqui também dava pra abrir e fechar". Agora as duas folhas giram quando ele (ou quem pode passar) chega, dos dois lados, e fecham sozinhas atrás dele. Para quem vem invadir, fica trancado, treme a cada pancada e só abre arrombado: as folhas escancaram, uma fica torta e o cadeado voa para a rua.

- **Decisão PO1: o servidor não mudou de regra.** Vida do portão, tempo aberto, quem passa e a colisão continuam no `Invasion` e no `Plots`. Cada tela só desenha (`GateFX`, com as contas do `Shared/GateRules`): se a animação falhar, o portão vale do mesmo jeito.
- **Decisão PO2: três modelos novos, com nome novo** (`Portao1`, `Portao2` e `Portao3`, de `art/blender/Portoes.py`): 1.003, 1.319 e 1.218 triângulos. As folhas desenhadas dentro do `Cerca1` a `Cerca3` somem no `PlotBuilder`; os três modelos antigos não mudam. Sem o modelo enviado (ID 0), as folhas saem em peças e se mexem igual.
- **Decisão PO3: a folha nunca passa por dentro de quem anda.** Para quem corre, ela sai mais cedo e mais depressa; para quem já está perto do vão, abre para a rua. Aberta, não encosta no poste nem no pilar (`tests/test_portoes.py`).
- **Decisão PO4: com um estranho por perto, o portão quase não espera.** Ele abre em cima da hora e fecha logo depois do dono, para não parecer que dá para entrar junto. Quem decide se o estranho passa é a colisão, como antes.
- **Decisão PO5: nada fica transparente.** Saiu o `Config.Gate.OpenTransparency`: portão arrombado é folha escancarada, não portão sumindo.
- **Decisão PO6: longe, só as folhas.** O miúdo (cadeado, chinelo, placa do cachorro, parafusos, os pinos no poste) some depois de `Config.FX.Near.Far`, como o das máquinas e das esteiras.
- **Conferido no servidor do Roblox:** `portao_check.py` (75 de 75: os três cercados, com modelo e em peças), `game_check.py` (245 de 245) e `porta_check.py` (27 de 27).
- **Peso:** 3.948 triângulos a mais na pior vista (587.622, teto 600.000) e 3.540 na malha guardada (578.402, teto 540.000: já passava antes). Os tetos que já estavam estourados antes (malha guardada e a vista do Natal) continuam estourados.
- **Cuidado para quem mexer na frente da base:** deixar livre o caminho de X −4 a 4 e Z 34 a 38,5 (no quadro da base). O cadeado cai ali, e às vezes a folha abre para esse lado.
- **Não conferido:** nenhum jogador de verdade viu; nada foi visto no Studio nem num celular; ninguém ouviu os sons no jogo.

## Esteira que corre sozinha e os mini-jogos PULA! e PEGA! (24/12/2026, publicado na versão 406)

Pedido do dono e dos jogadores: subiu na esteira, já corre; e mini-jogos em 3D em cima dela. As contas de correr ficam em `Shared/TreadmillLook` e as dos jogos em `Shared/TreadmillPlay`; os números, em `Config.TreadmillPlay` e `Config.FX.TreadmillPlay`; o juiz, em `Game/TreadmillReferee`; o desenho e os toques, em `TreadmillGames`, com as peças de `Shared/TreadmillToys` e os movimentos do corpo de `Shared/BeltClips`. Preço, tempo de cada nível, taxa das cinco esteiras, velocidade e save não mudaram.

- **Decisão EJ1: em cima da própria lona corre sempre, sem segurar nada.** Sai quem pula ou aponta para o lado ou para trás. Quem pulou só volta a correr quando desce e sobe, ou empurra para a frente; quem só atravessa a lona andando não fica preso. O servidor continua conferindo o lugar e o tempo dele: na esteira dos outros ninguém corre nem joga.
- **Decisão EJ2: dá para treinar parado.** Quem larga o celular em cima da lona treina no ritmo de sempre até o Roblox desligar a conexão (uns 20 minutos sem tocar em nada). Se incomodar, o conserto é uma linha no `TreadmillRules`.
- **Decisão EJ3: o jogo vem sozinho,** uns 12 s depois de subir e depois um a cada 35 a 40 s, revezando PULA! e PEGA!. Não tem botão, menu, Robux nem castigo: quem não joga tropeça e continua correndo.
- **Decisão EJ4: acertar tudo vale 3,5 s de corrida.** Pelas contas do jogo, jogar tudo enche uns 9% a mais por hora e acertar metade, uns 5%. Os 80 níveis passam de 53 h para 48 h 30 na esteira 1 e de 13 h 15 para 12 h na esteira 5. O PASSE TREINO 2x dobra isso junto com o resto.
- **Decisão EJ5: o servidor sorteia e confere.** A tela só manda a hora de cada toque; hora velha, do futuro, de outro jogo ou de outra pessoa não vale nada, e tocar sem parar não paga mais que jogar.
- **Decisão EJ6: nada conta com o que tem em volta da esteira,** porque ela vai para fora da base. Tudo é medido no frame dela; o chão em que as coisas caem é o que está embaixo de verdade; se tem muro ou casa no caminho, a câmera vai para o outro lado, chega mais perto ou fica com a pessoa. Quem passa na rua não entra no jogo nem mexe na câmera: parado na frente dela, fica quase transparente só na tela de quem está jogando.
- **Decisão EJ7: nenhum modelo, ícone ou som novo.** O cone, a casca, o caramelo, a nota e a coxinha são os do jogo; o chinelo gigante, as moedas, o boleto, as letras e o placar são de peças arredondadas.
- **Decisão EJ8: em volta de quem corre, só o placar escreve.** O dono pediu menos coisa na tela. Sumiram o "+10" de cada passo (era de antes), os "+15", as piadas de tropeço e o "z z Z" do caramelo. Quando vem um jogo, um placar de lâmpadas sobe num poste da própria esteira, vira para quem joga, mostra a palavra com o 3, 2, 1, depois a conta (3/6) e o PERFEITO!, e desce. Enquanto a pessoa corre, a etiqueta da própria esteira e o "!" da placa ficam escondidos, só na tela dela; os vizinhos continuam vendo a etiqueta. Ficaram na tela a barra da esteira, embaixo, e o "NÍVEL N!" de quando sobe de nível.
- **Decisão EJ9: a luz do palco fica atrás da placa.** O palco de fora tem uma luz de noite bem em cima da esteira. Colada na frente do placar, ela fazia uma mancha no meio dele no PEGA!; por isso a placa mora na frente dela, e a luz do jogo vai para cima de quem corre. O teste confere os dois.
- **Para juntar com o palco de fora:** só o comentário do topo do `Game/Treadmill.luau` dá conflito com ele; ficam os dois parágrafos. Se o palco mudar a altura da luz (`NightSpot`, hoje 6,3 acima da âncora, no meio da esteira), confira a foto do PEGA! de noite.
- **Conferido:** selene e as regras em Lune sem falha; no servidor do Roblox, o `esteira_check.py` (subir e já correr, sair pulando, andando para o lado e para trás, a barra, a placa) e o `esteira_jogos_check.py` (os dois jogos do começo ao fim com tecla, botão, dedo, mouse, arrasto e alavanca, o placar, a câmera com muro e em beco, o vizinho, menos movimento, gráficos leves, celular deitado e em pé, a esteira sumindo no meio, nenhum texto solto no ar e nenhum erro na Saída).
- **Não conferido:** nenhum jogador de verdade jogou; nada foi visto no Studio nem num celular; ninguém ouviu os sons; o desempenho num aparelho não foi medido (são no máximo uns 150 blocos de uma vez, só durante o jogo). As fotos são da prévia, que imita a luz do Roblox sem ser igual a ela. As animações de corpo são as nossas, feitas em código.

## Os seis mini-jogos e o quadro ao lado da esteira (28/12/2026, publicados na versão 422 do lugar)

Pedido do dono: um quadro ao lado da esteira em que a pessoa clica e joga, com seis mini-jogos em 3D. A arquitetura é a da seção de cima (a semente e os toques são o jogo inteiro; o juiz é o servidor), agora com quatro jogos a mais. As contas ficam em `Shared/TreadmillPlay`, o cenário em `Shared/TreadmillSets`, o quadro em `Shared/TreadmillMenu`; os números, em `Config.TreadmillPlay`, `Config.FX.TreadmillSets` e `Config.FX.TreadmillMenu`; o juiz, em `Game/TreadmillReferee`; a tela, em `TreadmillPicker` (o quadro), `TreadmillGames` e `TreadmillStage` (os jogos) e `TreadmillCamera`. Preço, tempo de cada nível e velocidade não mudaram.

- **Os seis:** **PULA!** (cone, chinela, banana, pneu, siri e o caramelo dormindo), **PEGA!** (dinheiro e lanche em três faixas, e o boleto para desviar), **LASER!** (feixe baixo pula, feixe alto abaixa), **COFRE!** (o cofre-porquinho: parar o ponteiro no verde em cinco travas), **CHINELADA!** (guardas saem dos bueiros; no caramelo não pode) e **PILHA!** (o guindaste solta sacos de dinheiro num caminhão). Todos com um toque só ou dois lados da tela, para jogar com uma mão.
- **Decisão MJ1: o quadro é de tocar.** Seis botões em relevo, com a medalha de cada jogo embaixo. Correndo, cada botão tem no mínimo 44 pixels, deitado ou em pé. Com o celular em pé ele vai para cima da cabeça de quem corre. Quem está ao lado da esteira também pode escolher: tem 5 s para subir. O jogo que vem sozinho continua vindo.
- **Decisão MJ2: escolher não rende mais que esperar.** O jogo escolhido só paga uma vez a cada 35 a 40 s; fora disso vale medalha e recorde. O teto por jogo é o mesmo de antes (3,5 s de corrida).
- **Decisão MJ3: medalhas com 60%, 80% e 100% dos acertos.** O primeiro ouro de cada jogo dá um decodificador Raro, uma vez na vida; com os seis ouros, um Épico e a coroa no quadro. No save entrou só `Toys = { Best = {}, Gold = {} }`, com padrão no `Data`.
- **Decisão MJ4: martelar a tela não é jogar.** Pular no vazio custa 1,1 s até o próximo pulo. Tocar sem parar rendia 57% dos acertos no PULA!; agora fica entre 23% e 42% e nunca passa do bronze. Quem joga de verdade não sente diferença. O teste está no `treadmill_referee_spec`.
- **Decisão MJ5: nada toca sem parar.** O quadro, a esteira e os jogos não têm música nem motor (decisão CS5). Só toques curtos e baixos em resposta à pessoa, com sons que o jogo já tinha, e só para quem joga.
- **Decisão MJ6: cada tema de esteira foi medido.** As câmeras do PULA!, do LASER! e da CHINELADA! foram acertadas para as quinze esteiras: tudo que a pessoa precisa acertar aparece em pelo menos 85% em três formatos de tela (`tests/test_minijogos.py`). Modelo novo de esteira precisa passar nesse teste.
- **Decisão MJ7: 14 modelos novos** (`QuadroJogos` e os `Jogo*`, de `art/blender/Minijogos.py`). Sem o ID, o jogo mostra a versão em blocos e funciona igual.
- **Conferido:** as regras em Lune, os testes dos modelos e, no servidor do Roblox, o `esteira_jogos_check.py`: os seis jogos do quadro até o ouro, a câmera com muro e em beco, o vizinho, menos movimento, gráficos leves, celular deitado e em pé.
- **Não conferido:** Studio, celular de verdade, gente de verdade jogando e os sons no ouvido.

## O pacote de 24 de dezembro (publicado na versão 406 do lugar)

- **Autorização:** o dono pediu "depois que você terminar essas rodadas tudo, já pode postar daí, publicar esse jogo novo" (24/12/2026, perto das 18h23 de Brasília) e, sobre criar as vendas em Robux e guardar a cópia no GitHub, "pode criar sim" (18h26). Publicado às 19h43 de Brasília no lugar 72045209584971.
- **O que entrou:** todas as seções deste arquivo com "na versão 406" no título, mais as 15 esteiras refeitas no Blender, a esteira do lado de fora virada para a árvore, os preços mais difíceis e as 14 vendas novas em Robux.
- **Vendas criadas no Roblox (13 passes e 1 produto), com o preço do `Config.Store`:** lidas de volta uma a uma depois de criadas. Nenhuma compra de verdade foi feita.
- **Desligado de propósito:** a Ficha Limpa (`Config.Rebirth.Enabled = false`) e o servidor privado (`Private.On = false`). Ligar qualquer um dos dois pede um sim do dono.
- **Conferido:** a suíte inteira (1.098 testes em Python, 99 arquivos de regras no Lune, selene sem erro), as 54 conferências no servidor do Roblox antes de publicar e os 259 arquivos de código do ar iguais aos testados. Depois de publicar, as 54 conferências foram repetidas na versão 406: 53 sem falha, e a das missões mostrou a compra recusada perto da esteira, corrigida na 407.
- **Não conferido:** celular de verdade, Studio, sons no ouvido, duas pessoas reais se roubando ao mesmo tempo.
- **A versão 405 durou oito minutos:** saiu às 19h35 com a caixa registradora do Quiosque e da Eletrônicos de costas para a rua. O letreiro 3D novo apaga a placa de blocos na troca (`Swaps`), e era dela que o `Shops.dressRegister` tirava o lado. A 406 corrige: a caixa olha para a pista (Z = 0). A falha só aparece no mapa publicado, então o `game_check` agora mede o lado da caixa lá.
- **Voltar atrás:** a versão 404 é o commit `b9c74b8`. As três fachadas (Pastelaria, Posto e Joalheria) foram atualizadas no mesmo ID, sem o letreiro antigo: voltar de versão pede enviar de novo as FBX daquele commit com `tools/roblox_assets.py update`.
- **Vendas acertadas (24/12/2026, 20h32 de Brasília, com o "pode sim" do dono):** os seis produtos antigos que este jogo não entrega (três "Treino Turbo" e três "Malote") saíram da venda, e o texto do VIP no Roblox agora diz a verdade: "Roubo e máquina de dinheiro rendem 25% a mais, para sempre. Seu nome fica dourado e você ganha uma dança só sua." Lido de volta: 17 vendas no ar, iguais às do `Config.Store`, e nenhuma outra mudança. Os seis produtos não foram apagados: para voltar, é só marcar "à venda" de novo.

## A compra da base também vale perto da esteira (24/12/2026, publicada na versão 407 do lugar)

- **O defeito, que estava no ar na 406:** a esteira e a placa de melhorias saíram para o lado de fora do muro, mas "estar em casa" continuou sendo só dentro do terreno. Quem ficava na frente da própria esteira e tocava no preço, ou abria o painel Base, lia "Vá até a sua base". Dentro do terreno sempre funcionou.
- **Por que nenhuma conferência viu antes de publicar:** elas rodam com o mapa que já está no ar, e nele a esteira ainda ficava dentro do muro. Repetir as 54 depois de publicar é o que pegou.
- **Como ficou:** para comprar, "em casa" é o terreno ou até 30 passos do meio da lona da própria esteira (`Config.PlotLook.Treadmill.Near`, conta em `TreadmillRules.Near`), o que cobre do portão até a borda do palco. O servidor decide (`Economy.checkLocation`), e o painel Base usa a mesma conta na tela. Entregar o roubo, a proteção e a invasão continuam valendo só dentro do terreno.
- **Autorização:** "publica o novo jogo quando terminar aqui" (24/12/2026, 19h57), depois do aviso de que eu consertaria e publicaria o que as conferências apontassem. No ar às 20h40 de Brasília. Os servidores antigos pararam de receber gente e fecham sozinhos em 10 minutos, em vez de derrubar quem estava jogando.
- **Conferido antes de publicar:** 1.100 testes em Python, 99 arquivos de regras no Lune, selene sem erro e 18 conferências no servidor do Roblox ligadas ao conserto. Depois de publicar: 259 arquivos de código do ar iguais aos testados. As 54 conferências foram repetidas na versão 407 e terminaram às 21h05 de Brasília: 54 sem falha. Duas delas (roubo dos caixas e renascer) precisaram rodar de novo porque o Roblox recusou o pedido (HTTP 500 e 429), sem relação com o jogo.

## A luz da Mansão do Patrão (24/12/2026, publicada na versão 408 do lugar)

- **Autorização:** o dono viu a folha de antes e depois e respondeu "Publicar a luz nova" (24/12/2026). No ar às 21h43 de Brasília, só com essa mudança (decisão CT4b).
- **Conferido:** as conferências da casa no servidor do Roblox antes de publicar; depois, os 259 arquivos de código do ar iguais aos testados e as 54 conferências repetidas na versão 408: 52 passaram na primeira vez, e as duas da polícia falharam em uma tentativa e passaram em outra.
- **O que eram as duas falhas:** nada no jogo. A `police_check` lia para onde o policial ia 0,6 s depois da pancada; ele já tinha virado para quem bateu, mas às vezes estava no primeiro passo do caminho calculado (a 7,9 studs), e a conta esperava o destino final. A `police_moves_check` soltava a pessoa correndo antes de o policial sair do lugar: a distância abria para 14 studs, e o bote só alcança 13,8. Medido no servidor do Roblox: do jeito antigo ele se jogava em 6 de 17 vezes; com a distância fixa, em 12 de 12. As duas conferências foram corrigidas; o jogo não mudou.
- **Voltar atrás:** a versão 407 é o commit `ed5950a`.

## Corrida mais rápida, em km/h, com vento (25/12/2026, aprovada pelo dono, publicada na versão 411 do lugar)

Pedido do dono: melhorar as velocidades, para dar vontade de treinar. Antes cada nível da esteira valia 0,2 stud por segundo e quase não se sentia. Ele viu a folha com os números e aprovou no mesmo dia. As contas da corrida ficam em `TreadmillRules` e `PoliceMoves`; as da tela, em `Shared/SpeedLook`; quem desenha é o `SpeedFeel` e quem mexe na câmera é o `Lens`; os números, em `Config.Treadmill`, `Config.Police` e `Config.FX.Speed`.

- **Decisão CV1: cada nível vale +1 km/h.** A corrida vai de 40 a 120 km/h (16 a 48 no código; antes 16 a 32, que seriam 40 a 80). Toda tela que mostra velocidade usa a mesma conta, `TreadmillRules.Shown` (velocidade × 2,5). A barra, os preços e o ritmo das esteiras não mudaram: encher continua igual de difícil.
- **Decisão CV2: a polícia sobe junto e o nível para escapar não muda.** 35, 45, 55 e 65 km/h nas zonas 2 a 5 (14, 18, 22 e 26 no código), com a fuga a partir dos níveis 7, 21, 34 e 47, como sempre. Na zona 6 ela corre a 75 km/h (30 no código), com a fuga a partir do nível 61.
- **Decisão CV3: o que cresceu junto.** O bote voa a 50 (era 36) com o mesmo aviso e o mesmo tempo no ar, então o tempo para desviar no celular é o de antes. Cresceram também o alcance do cassetete (6 studs, só o da polícia), a distância em que eles veem (60) e em que contam como perto (10), o cerco, a viatura (68), os seguranças das lojas, o skate (+6) e o turbo do começo (36, ou 90 km/h).
- **Decisão CV4: quem está abaixo do nível da zona sofre mais que antes.** É o efeito direto de a corrida ir mais longe: no nível 0, com o malote na Praia, a conta dá 20 a 28% de fugas (antes, 78%). No nível certo e acima fica como era: 92 a 100%.
- **Decisão CV5: um dono só para a câmera.** O campo de visão abre até 10 graus correndo e um pouco mais no empurrão do nível. O `Lens` soma a corrida e a perseguição e escreve o valor; quando uma cena ou um mini-jogo mexe na câmera, ele espera a vez.
- **Decisão CV6: o vento só na beirada.** Aparece a partir de uns 70 km/h, na cor da esteira da pessoa, e nunca passa atrás dos botões, do dinheiro, do direcional nem do pulo. Some em cena, com painel aberto, em casa e dentro das lojas, do Museu e do Banco. "Menos movimento" desliga a câmera, o vento e a inclinada; "gráficos leves" deixa só o número.
- **Decisão CV7: subir de nível dá dois segundos de vento.** É só efeito de tela: a velocidade de verdade não muda. O soco de câmera que havia nesse momento saiu, porque os dois brigavam.
- **Decisão CV8: o TURBO 2x da loja continua sendo 2x.** No nível 80 ele chega a 240 km/h, sem malote. Não pus teto porque quem comprou, comprou o dobro.
- **Para o dono dos efeitos:** a poeira do pé procura primeiro `Arrancada` e `Freada` em `ReplicatedStorage/VFX`.
- **Tem de ir ao ar junto com a rua larga** (pista de 48, zona de 240, `Config.Police.Cut.Street` em 33,5; as duas já estão no mesmo ramo). Na rua estreita a polícia nova pega um pouco mais do que devia nas zonas 3 a 5, e o jogo encurta 5%. A prova da fuga é o `policefuga_spec`; no mapa novo (contas fora do Roblox) a viatura acha lugar para fechar a rua em 72 a 81% dos pontos das zonas 2 a 6 (no mapa de hoje, 66 a 88% nas zonas 2 a 5).
- **Quanto o jogo dura (conta de computador, 3.000 partidas, com as distâncias da rua nova):** 24,8 h até ter tudo, contra 25,5 h de hoje (2,7% a menos); com os passes, 11,8 h contra 12,1 h (2,7%). Nenhum marco do caminho encurta mais de 5%. **Se um dia quiser devolver esse tempo,** basta um número: a barra da esteira 5% maior (`NeedBase` de 30 para 31,5) dá 25,6 h e 12,2 h. Não foi aplicado.

## O pacote de 25 de dezembro (rua maior, Banco, mala, corrida e as seis melhorias do mapa; publicado na versão 411 do lugar)

O dono pediu a rua "mais larga e mais estendida, tudo muito bem feito na 3d", o Banco no canto da zona 6, "a 1 e a 2" da lista de ideias (mala trancada e corrida da avenida, "com umas animacoes bem tops e cutscenes" e "uma contagem para isso") e as seis melhorias do mapa ("da uma atencao para ficarem bem mais feitas"). Também pediu motivo para o pessoal voltar ao jogo: a mala abre com a pessoa fora, e a corrida tem recorde do dia. **Autorização para enviar as peças, salvar, publicar e guardar no GitHub: "pode" (24/12/2026, umas 23h31 de Brasília), quando tudo estivesse pronto e testado.**

- **Decisão PK1: a rua.** Pista de 48 studs (era 36), calçada de 10, zonas de 240 (eram 200) e uma travessa por zona. O mapa de antes é esticado em cortes (`builder/estica.py`): nada que já existia mudou de cara, só de lugar.
- **Decisão PK2: a zona 6 abriu.** É o Centro Financeiro, com arco, torres, praças e posto da polícia. A obra ficou no fim dela. Só há um golpe ali, o Banco: não há lojas ainda.
- **Decisão PK3: o Banco Cofrão fica no canto do fim da zona 6**, virado para quem chega, com a rua passando reta. O golpe é do servidor inteiro: furar a porta (20 s com uma pessoa, menos com ajuda), esfriar a furadeira, 12 s com o cofre aberto e 14 pilhas que cada um pega por si. São $600K no máximo e $300K por pessoa num golpe comum, a cada 5,6 minutos. Pede o Taco de Alumínio, e o Pé de Cabra abre a entrada pelo bueiro.
- **Decisão PK4: a mala trancada.** 1 roubo em 8 dá uma mala, com garantia no 12º sem nenhuma. Ela abre na bancada em 30 minutos, 2, 6 ou 12 horas, mesmo com a pessoa fora. O prêmio é em minutos da própria máquina de dinheiro (1, 3, 8 ou 20), mais oito achados para colecionar. O jogo fica até 2,3% mais curto. Nada disto se compra com Robux.
- **Decisão PK5: a Corrida do Camburão.** A cada 30 minutos (eram 10 até 27/12: decisão CS4), no meio do caminho entre dois carros-fortes, da zona 5 até a praça. Quem tem mais velocidade sai um pouco depois (no máximo 14 s), para todo mundo ter chance. O prêmio é em minutos da máquina, com seis corridas por dia pagando cheio (eram três). Quem decide lugar, tempo e prêmio é o servidor.
- **Decisão PK6: as lojas por dentro.** As dez ganharam sala, balcão, luz e um pedaço vivo cada uma. O caixa, as vitrines e as cenas de roubo ficaram no mesmo lugar; a cena do caixa da Pastelaria é a mesma, quadro por quadro.
- **Decisão PK7: três lugares para despistar a polícia.** O trem abandonado do Deserto (a porta fecha na cara do policial, duas vezes por perseguição), o labirinto da Madame no Bairro Nobre (o policial perde a pessoa de vista e desiste em 7,5 s) e as poças da Cidade Neon (ele escorrega, duas vezes por perseguição). Nenhum deles ajuda contra outro jogador.
- **Decisão PK8: a roda-gigante da Praia tem passeio de graça**, com vista da avenida e pulo de guarda-sol. Não sobe quem está com malote ou sendo perseguido: não serve de esconderijo.
- **Peso:** a vista mais pesada continua a da praça para a avenida, do tamanho da que já estava no ar. O mapa inteiro cresceu 27%. Os tetos dos testes subiram junto e estão escritos em `tests/test_leve.py`.
- **Praça do mês:** o tema de Carnaval está no código e só aparece de 9 a 28 de fevereiro de 2027. Antes disso faltam a tela do presente e enviar 5 modelos.

## O começo que prende e as sete novidades (25/12/2026, publicado na versão 413 do lugar)

O dono disse sim à lista das sete ("pode fazer essa lista ai") e deu a regra dela: "tem que ter o motivo de prender a pessoa no jogo". Por isso cada novidade deixa um próximo prêmio perto e à vista. Nada aqui se compra com Robux.

- **Decisão LS1: o começo.** Depois da primeira compra o tutorial mandava a pessoa sem dinheiro ao Ferro-Velho, e ela ficava uns 3 minutos sem nada novo. Agora ele manda pegar o dinheiro que já está no cofre da casa, depois a vitrine, e só manda comprar o Chinelo quando ela pode pagar. Na conta de papel o Chinelo sai aos 2 min 27 (era quase 7) e o maior intervalo sem novidade nos primeiros 5 minutos e meio cai para 54 segundos. Nenhum preço e nenhum prêmio mudou. A primeira oferta de Robux passou de 4 para 5 minutos e meio de jogo.
- **Decisão LS2: a linha do próximo prêmio.** Uma linha só, no canto de baixo, em cima da velocidade: o prêmio que está mais perto, com a barra enchendo. Nunca tapa o dinheiro nem a velocidade, e some durante roubo, cena e perseguição. Cada novidade só diz quanto falta para o dela (`NextPrize.Source`).
- **Decisão LS3: a fuga da cadeia.** Quem a polícia derruba com malote na rua cai na cela do Sargento Bigode: 15 segundos num desafio de um botão (cavar, serrar ou pescar a chave). Escapou, fica com metade do roubo (60% sem errar) e sai de um bueiro perto da base, 6 segundos invisível para a polícia. Não escapou, é como antes. As fugas contam para sempre e trocam a colher (ferro 5, ouro 15, diamante 40).
- **Decisão LS4: a vingança.** Quem foi roubado em casa tem 24 horas para invadir a casa do ladrão e levar 50% a mais. O extra só entra na entrega, uma vez por ladrão por dia, cinco por dia, no máximo 8 minutos da própria máquina. Contra dois amigos combinados o ganho é sempre menor do que a perda.
- **Decisão LS5: a senha do dia.** O Barão Toucinho, um porco-cofre, mora na praça no lugar de um banco. São quatro desenhos, seis tentativas, uma senha por dia igual no mundo todo. As moedas caem no chão e a pessoa pega andando. O cartão do fim não mostra a senha. A média é de 6,6 minutos da máquina, com porquinhos no salão aos 7, 30 e 60 cofres. Faltar um dia não zera nada.
- **Decisão LS6: o Delegado Robô.** Aos sábados, de meia em meia hora das 9h às 22h30 de Brasília, ele cai na avenida no lugar do carro-forte e o servidor inteiro bate nele. Ninguém perde nada nem vai preso. Cada sábado dá uma peça; com as cinco, o Mini Delegado mora no salão. Para segurar a estreia: `Config.Robo.Enabled = false`.
- **Decisão LS7: o cartão do ladrão.** As 12 portas de golpe mostram o cartão de quem roubou por último naquele servidor. Dono de uma zona ganha 2 minutos da máquina e dono da avenida, 15, uma vez por dia cada um. O cartão é de graça e tem 12 desenhos, que se abrem jogando.
- **Decisão LS8: as quadrilhas.** Até seis pessoas, a partir da terceira entrega, de graça. O nome sai de duas listas de palavras prontas (nada de texto livre). Os pontos da semana abrem cinco baús, e quem é do mesmo bando não se bate nem invade a casa do outro. A semana vira na segunda, 00:00 de Brasília.
- **Decisão LS9: o túnel.** Nas casas de tijolo e na mansão o Doutor Tatu cava paradas até cada zona (de $150 mil a $25 milhões, de 5 minutos a 10 horas de obra). A viagem é só de ida, dura 2,6 segundos e não leva malote nem mala. É conforto e troféu: não encurta o jogo.
- **Decisão LS10: a nota rápida.** Um cartãozinho de cinco estrelas depois de 6 minutos jogados, no máximo duas vezes na vida. A opinião vai para o mesmo lugar do botão de opinião.
- **O jogo continua difícil de zerar.** Conta com as seis juntas (o túnel fica fora porque só gasta), 600 pessoas simuladas por linha, não medida com gente: quem joga sem parar zera 1,9% antes; com 3 horas por dia, 1,4%; com 2 horas, 0,9%; com 1 hora ou menos, demora mais, porque passa mais tempo se divertindo. O pior caso no papel, com todo prêmio no teto todo dia, dá 5,8%. As etapas do meio chegam antes: a base completa de 5% a 7,5% e a máquina 7 até 17%.
- **Peso:** os mesmos tetos de antes. Nos gráficos leves o Barão some de longe e volta de perto.
- **Nunca mude depois de publicar:** os nomes `SenhaDoDia_v1`, `Quadrilhas_v1` e `QuadrilhasSemana_v1_<semana>`, e as palavras das listas de nomes das quadrilhas (o save guarda o número da palavra, não o texto).
- **Só se vê com gente jogando:** a dificuldade da cela, da senha e do robô foi acertada com jogadores simulados. Os números estão em `Config.Jail`, `Config.DailyCode` e `Config.Robo.Fight`.

## A praça nova (25/12/2026, publicada na versão 413 do lugar)

O dono pediu: "tirar uns arbusto e aquelas flores que ficam poluindo ali" e "a praça faz bem mais feita também". Só vai ao ar com o sim dele, depois das fotos.

- **Decisão PN1: o que saiu.** Os oito canteiros e as duas floreiras com arbusto da praça, os dois canteiros no pé do muro de cada base e, da praça até atrás das bases, toda flor, tufo, arbusto, toco e pedra solta do gramado (`builder/world.py`, `CLEAN`). Ficam as árvores, os postes, as caixas de correio e os jardins das casas da avenida.
- **Decisão PN2: o que entrou.** Um piso só, em 3D, com as ondas do calçadão, uma rosa dos ventos de doze pontas (a da avenida é dourada), o anel de mármore do chafariz, um meio-fio de pedra redonda e 24 luzinhas que acendem de noite; cinco bancos em arco virados para o chafariz; e um caminho de pedra até cada base. Está tudo em `art/blender/PracaNova.py`, com as medidas em `builder/plaza.py` (`PISO`, `BANCO`, `CAMINHO`).
- **Decisão PN3: ninguém tropeça.** O que segura o pé continua sendo o mesmo de antes, no mesmo lugar e na mesma altura, só que invisível. O desenho nunca passa 0,06 stud do que se pisa.
- **Decisão PN4: dois vãos sem banco.** O de 135 graus é do Barão Toucinho e o da frente do painel da semana fica livre: a praça respira.
- **Decisão PN5: nada na frente dos rankings.** Dois postes estavam entre quem nasce e o painel TOP DA SEMANA (42 e 60 graus) e foram para 30 e 75 graus. (Em 29/12 os dois painéis pequenos deram lugar aos quatro grandes, e os três postes daquele lado saíram: veja "Os quatro painéis de líderes".)
- **Decisão PN6: a vaga do Ferro-Velho.** Do lado de fora do meio-fio, encostado no painel OS MAIS RICOS, há um chão de pedra só do ônibus, desenhado junto com o piso (`VAGA` no `builder/plaza.py`; faz parte do modelo `PisoPraca`). (Em 29/12 ele e a vaga foram para trás da praça, com o `PisoPraca2`: veja "Os quatro painéis de líderes".) Na frente dela o meio-fio fica rente, para ninguém tropeçar.
- **Peso:** o conjunto novo tem uns 24 mil triângulos, e o que saiu dava uns 41 mil. Na vista mais cheia, com a árvore de Natal e o robô, sobra lugar para o Ferro-Velho novo.
- **Os três modelos ainda não estão no Roblox** (`Config.Models` em 0): enquanto isso aparecem anéis lisos no lugar do desenho.

## O Ferro-Velho novo (25/12/2026, publicado na versão 413 do lugar)

O dono pediu para melhorar o Ferro-Velho e disse como: "poderia ter um npc pra vender la sabe e dai ter uma animacao de entrar na loja bem bonita". O barraco virou um ônibus velho com a lateral aberta, e quem vende é o Gambá: óculos de solda na testa, dente de ouro e a chave de boca no rabo. Nenhum preço mudou, a loja vende as mesmas coisas e quem decide a compra continua sendo o servidor.

- **Decisão FV5: mais para trás.** O dono viu a foto e pediu: "o ferro velho tinha que ir mais pra tras, ta tampando os rankings". O ônibus saiu de (23, -30), dentro da praça, para (26, -48,5), na vaga dele do lado de fora (`JUNK` e `VAGA` no `builder/plaza.py`). Dali ele não cobre nenhum ponto dos dois painéis para quem nasce, para quem está em qualquer lugar da praça nem no caminho das bases até a avenida; só quem vem da base de 270 graus chega por trás dele e passa a ver o painel ao pisar na praça. Os testes cobram isso. (Em 29/12, com os quatro painéis grandes, ele foi para trás da praça: veja "Os quatro painéis de líderes".)
- **Decisão FV6: comprar continua seguro.** Na praça ninguém bate em quem está sem malote. Como o balcão ficou do lado de fora do círculo, a vaga conta como praça (`Config.Map.ShopBay`, em `CombatRules.InPlaza`).
- **Decisão FV1: a cena de entrar.** Na primeira vez da sessão, apertar E no balcão passa uma cena de 2,9 segundos: a porta do ônibus dobra, a pessoa sobe o degrau, passa na catraca, o Gambá pula de trás do balcão de óculos no rosto, empurra os óculos para a testa e abre os braços, e um brilho corre pelas armas da parede. A loja abre em seguida, com o cenário atrás. Nas outras vezes são 0,65 segundo, só com o aceno dele.
- **Decisão FV2: ninguém fica preso na cena.** PULAR, tocar na tela, apertar E de novo ou andar vai direto para a loja. Quem está perseguido, na corrida ou no meio de um alarme nem vê a cena. Com "menos movimento" é um clarão e o cenário parado; com "gráficos leves", nenhuma luz a mais. A cena é só da tela de quem apertou: para os outros a pessoa continua no balcão.
- **Decisão FV3: o Gambá é gente.** No mapa ele olha para quem chega perto, acena, se esconde quando a pessoa vai entrar (é o susto da cena) e dá tchau para quem comprou. No canto da loja ele olha a peça escolhida, faz joinha quando a compra dá certo e dá de ombros quando falta dinheiro. Não fala com texto. No celular em pé ele não aparece no canto da loja, porque não cabe sem tapar nada.
- **Decisão FV4: qual boneco aparece.** Na cena e no canto da loja vale o `GambaSucataPerto` (mais redondo). Sem ele, o `GambaSucata`, que é o do mapa. Sem nenhum dos dois, um boneco de peças arredondadas. A escolha fica num lugar só (`JunkSceneRules.Cast`).
- **Para a cena existir** falta o número dos quatro modelos em `Config.Models` (hoje 0): `OnibusSucata`, `GambaSucata`, `GambaSucataPerto` e `LojaSucata` (o ônibus por dentro). Sem o `LojaSucata` a loja abre direto, como sempre. Sem o `OnibusSucata` não há porta para dobrar, e a cena começa já do lado de dentro.
- **O efeito da porta** tem nome (`LojaEntrar`): pondo um efeito com esse nome em `ReplicatedStorage/VFX`, ele entra no lugar da nossa luz.
- **Para acertar o gosto:** os tempos, a câmera e os sons (com o volume) ficam em `JunkSceneRules`; a luz lá dentro e o tamanho do Gambá no canto da loja, em `Config.JunkShop`.
- **Só se vê com gente jogando:** o ritmo da cena, o volume dos sons e o celular de verdade. A conferência foi no servidor do Roblox com jogador simulado (`tools/smoke/ferro_check.py`) e por fotos de prévia.

## Um motivo para voltar amanhã (25/12/2026, publicado na versão 413 do lugar)

O dono pediu: "tem que colocar coisas pro pessoal voltar no dia seguinte". O jogo já tinha presente do dia, carimbo, missões, cofre da noite e mala trancada, mas nada dizia isso na hora em que a pessoa vai embora. Agora ela sai do jogo sabendo, e vendo, o que a espera. Não há contagem de mentira, nem "vai perder!", nem castigo para quem falta. Nada aqui se compra com Robux.

- **Decisão AM1: a mala do amanhã.** Na terceira entrega da vida a pessoa ganha uma mala certa na oficina do Zé Gazua, uma vez só. Quem já joga há tempo ganha a sua na próxima entrega. Ela abre 12 horas depois, com a pessoa fora, e nunca no mesmo dia: quem joga de manhã espera a meia-noite de Brasília. De madrugada, até as 5h, ainda conta como a noite de ontem.
- **Decisão AM2: o que tem dentro aparece desde já.** São 8 minutos da própria máquina e um achado que falta na coleção. O vulto e o nome do achado ficam na janela da mala, na bancada e no cartão. Não há sorteio: o achado é escolhido na hora e fica escrito no save. Os mais engraçados vêm primeiro (o Pato real abre a fila) e os de cristal por último. Quem já tem os oito ganha 50% a mais em dinheiro, como nas outras malas.
- **Decisão AM3: bancada cheia não atrapalha.** A mala espera na cabeça do Zé, porque as mãos dele estão ocupadas com as ferramentas. O relógio já corre, e ela desce para o primeiro lugar que vagar.
- **Decisão AM4: o bilhete "AMANHÃ".** Um cartão pequeno com no máximo três coisas certas: o presente de amanhã (o do Noel até 6/1, depois o carimbo), a mala que fica pronta, com a hora no relógio da pessoa, e quanto o cofre da noite junta. Se faltar uma delas, entra a virada da meia-noite, com missões e senha novas. Ele aparece sozinho uma vez por entrada, depois de uma entrega, com 4 minutos de jogo, porque a partida comum dura de 4 a 5. Some em 5 segundos. As mesmas três coisas ficam numa faixa no pé do quadro de missões. Nenhum botão novo na tela.
- **Decisão AM5: a volta, em fila.** Quem volta em outro dia vê "VOCÊ VOLTOU!" e uma folhinha com o número de dias em que já jogou. Esse número só soma. Abre primeiro o maior prêmio (o cofre da noite ou o carimbo). O cartão da noite já avisa da mala pronta numa linha. O resto vem um por vez: a linha do próximo prêmio leva a pessoa até ele, ou ele abre sozinho 75 segundos depois do anterior. A vingança fica por último.
- **Decisão AM6: um cartão por entrega.** A ordem é a mala do amanhã, a nota rápida, o bilhete e a oferta da loja. Todos usam o mesmo canto e nunca aparecem dois juntos. Entre um e outro passa pelo menos 1 minuto (`Config.Tomorrow.Note.Apart`). Só a mala do amanhã não espera esse minuto, porque é um prêmio: se o bilhete está na tela, ela vem logo que ele sai; se ele ainda ia aparecer, ela passa na frente e ele fica para a próxima entrega. Na volta de um dia novo, o bilhete vem depois que os prêmios já abriram.
- **O jogo continua difícil de zerar.** Conta de computador, 240 pessoas simuladas por linha, não medida com gente: ter tudo fica no máximo 0,4% mais curto. A base completa chega de 9% a 12% antes (uns 7 minutos) só para quem abre a mala com 15 minutos de jogo a mais; com 1 hora a mais, até 4%; com 3 horas, nada muda.
- **Peças para enviar:** `MalaAmanha`, `LuaAmanha`, `LuaAcordada` e `MalaEtiqueta` (feitas no Blender, ID 0). Até lá aparece a versão em peças.
- **Nunca mude depois de publicar:** o nome `Amanha` em `Config.Malas.Extra` e o campo `Tomorrow` do save (`Mala`, `Days` e `Last`).
- **Ficou de fora:** mostrar o cartão quando a pessoa abre o menu do Roblox. No celular esse menu cobre a tela, e não há como provar, sem um aparelho de verdade, que o cartão aparece por trás. O aviso no celular (notificação do Roblox) foi só estudado: vale a partir de 13 anos e pede um clique do dono no painel.
- **Só se vê com gente jogando:** quantas pessoas chegam a ver o bilhete, e quantas voltam. Quem sai antes de entregar depois dos 4 minutos não vê o bilhete sozinho, mas a faixa do quadro de missões mostra as mesmas coisas. A hora é um número: `Config.Tomorrow.Note.After`.

## Tudo em inglês (25/12/2026, publicado na versão 413 do lugar)

O dono perguntou "esta tudo em ingles quando o idioma troca?". Quase tudo já trocava: as telas, os avisos, as placas de texto e os nomes em 3D das zonas e das lojas grandes. O que faltava foi acertado aqui. Quem joga em português nota só duas mudanças: a coluna da lista de jogadores e os avisos de quem é tirado do servidor, que agora vêm em português.

- **Decisão IN1: a letra antiga some e a nova entra no lugar.** Padaria, Sorveteria, Brinquedos, Relojoaria e Museu do Sol tinham o nome esculpido só em português. Cada um ganhou um modelo com o nome em inglês (`Nome<Prédio>En`; a âncora é do `builder/nomes_ingles.py`). Quem lê em inglês deixa de ver a letra antiga assim que a nova chega (`WorldSigns.coverOld`); se ela não chegar, o português continua. De noite as duas acendem na mesma cor.
- **Decisão IN2: os nomes são os que o jogo já tinha em inglês** na placa simples de cada loja e nos avisos: BREAD & CHAT, COCO CHILL, HOP-HOP, WATCHES e SUN MUSEUM. O teste cobra que a letra em 3D diga o mesmo que eles.
- **Decisão IN3: dentro de casa.** As casas 1, 2 e 3 têm letreiros esculpidos; em inglês entram outros por cima (`CasaDentro<n>En`, no `HomeInside`). A casa 4 não tem nada escrito.
- **Decisão IN4: o nome da zona fechada no tapume.** Ele fazia parte do desenho. Agora uma etiqueta de texto da mesma cor tapa a faixa e escreve no idioma da pessoa (`obras.TITLE`, chaves `ZONE_7` e `ZONE_8`).
- **Decisão IN5: a lista de jogadores do Roblox mostra "$"** no lugar de "Dinheiro". O nome dessa coluna é um só para o servidor inteiro, então ficou um sinal que todo mundo entende (`Config.Ranking.StatName`).
- **Decisão IN6: os três avisos de quem é tirado do servidor** (jogo aberto em outro servidor, falha ao carregar, servidor cheio) saíam sempre em inglês. Agora saem no idioma da pessoa (`Locale.For`). O resto do que o servidor avisa para todos já ia como chave, e cada tela traduz.
- **Decisão IN7: a foto das lojas.** No celular dos golpes e na Estante a foto mostra o letreiro da loja. Dez ganharam uma irmã com o letreiro em inglês (`toy_foto_<lugar>_en`, pelo `Toy.Photo`). A do Ferro-Velho novo sai nas duas línguas; a do Arcade e a da base servem para os dois. **As doze em português também são novas:** as antigas mostravam a placa plana, a rua e a base de antes. São fotos do mapa de agora, com a mesma câmera das inglesas (424 x 300), e o número de todas fica vazio até o envio (sem o envio o celular dos golpes fica sem foto, então a publicação para se houver imagem vazia).
- **O texto cabe.** Nas telas abertas em inglês (celular deitado e em pé e computador) só duas frases não cabiam no celular em pé, a das setas e a do som de fundo nos Ajustes, e foram encurtadas. Nas placas do mapa a letra em inglês nunca fica menor que dois terços da portuguesa. Cinco frases traduzidas ao pé da letra foram refeitas (a piada do Delegado Robô, a multa dele, o convite da quadrilha, o crime do pastel gigante e o "segure E" do começo).
- **Fica em português de propósito:** os nomes (Coxinha, Zé Gazua, Caramelo) e o "ZÉ" do rótulo da garrafa. A janela de compra é do Roblox e mostra o nome com que cada passe foi criado, em português.
- **Falta para valer no jogo:** enviar os oito modelos novos (estão com ID 0 em `Config.Models`) e as dez fotos (com ID vazio no `AssetIds`). Até lá a letra em 3D e a foto continuam em português para todos, como hoje; o resto já troca.
- **A trava.** `tests/test_ingles.py` falha com placa ou tecla sem chave, frase escrita fora da tabela e palavra esculpida nova sem o inglês. O `strings_spec` falha com texto igual nas duas línguas fora da lista (cada um tem o motivo) e com `{espaço}` que só existe em uma. `tools/smoke/ingles_check.py` abre as telas em inglês num servidor do Roblox e lista o que ainda parece português ou não cabe.
- **Para quem puser texto novo:** a frase entra em `Strings.luau` nas duas línguas; a palavra esculpida, com um rótulo terminado em `Pt` e outro em `En`; a palavra que é igual nas duas vai para a lista do `strings_spec`, com o motivo.
- **Peso:** nenhum teto mudou. Quem lê em inglês vê a letra nova no lugar da antiga, nunca as duas: na vista mais cheia são 599.303 triângulos na conta do teste, de 600.000.

## Mais velocidade (25/12/2026, publicada na versão 413 do lugar)

Pedido do dono, depois de jogar a versão no ar: a velocidade continuava pouca. A avenida tinha acabado de crescer, então a corrida nova parecia igual à antiga. As contas ficam nos mesmos lugares (`TreadmillRules`, `PoliceRules`, `PoliceMoves`, `SpeedLook`).

- **Decisão VM1: tudo uma vez e meia mais rápido.** A corrida vai de 80 a 240 km/h, +2 km/h por nível (24 a 72 no código; antes 16 a 48). Uma conta só para toda tela: `TreadmillRules.Shown` (velocidade × 10/3). A barra, os preços e o ritmo da esteira não mudaram.
- **Decisão VM2: quem é novo começa a 147 km/h** (44 no código; antes 36) e fica assim até a primeira entrega. Depois cai para 80, com o aviso que já existia: "O turbo acabou! Treine na esteira para correr assim de novo."
- **Decisão VM3: a polícia sobe junto e o nível para escapar não muda** (7, 21, 34, 47 e 61). Ela corre a 70, 90, 110, 130 e 150 km/h nas zonas 2 a 6 (21, 27, 33, 39 e 45 no código).
- **Decisão VM4: um golpe por vez.** Enquanto um policial está no ar no bote, e até 0,4 s depois de ele cair, o cassetete do outro espera (`Config.Police.Dive.Clear`). Sem isso, na velocidade nova, desviar do bote de um era cair no cassetete do outro.
- **Decisão VM5: dentro das lojas, do Museu, do Banco e da casa há um teto.** Da porta ao balcão são de 13 a 37 studs, e a 240 km/h o boneco precisa de uns 18 para parar: ele batia no fundo da loja. Lá dentro o servidor segura em 133 km/h (40 no código), ou 160 (48) com o malote na mão ou com a polícia atrás, e começa a frear 0,3 s antes de quem vai entrar pela porta (`Config.Indoors`, `Game/Indoors`). Quem corre pela calçada não freia. Até o nível 26 ninguém sente. O número da tela continua sendo o da esteira.
- **Decisão VM6: os tempos para reagir não encolheram.** O aviso do bote continua em 0,45 s e o voo dele em 0,36 a 0,66 s; o que cresceu foram as distâncias. O segundo policial abre os braços a 33 studs (antes 22) e a viatura para a 54 (antes 36): dá o mesmo tempo de passar do lado. Como a fuga agora dura uns dois terços do tempo, o primeiro bote pode sair 0,4 s depois de ele começar a correr (antes 1 s) e a viatura vem com 7 s de perseguição (antes 10; com malote de valor, 3 em vez de 4). Dentro do labirinto a polícia corre a 90% e alcança menos longe, porque lá as curvas não cresceram.
- **Decisão VM7: sentir a velocidade.** O vento começa no nível 5 e cresce até o 80; a câmera abre de 70 a 84 graus; as pernas param em 3 vezes o desenho (seriam 5,6 vezes, um ventilador). A cada 10 níveis o pé ganha um efeito novo: poeira, faísca, fagulha azul, fogo, fogo azul, raio roxo, fogo verde e cometa dourado. Todo mundo em volta vê; some com "gráficos leves" e não aparece junto com um rastro da loja nem com o skate. São texturas que já vêm com o Roblox; o dono troca cada um em `ReplicatedStorage/VFX` (`Passo10` a `Passo80`, em docs/animacoes-do-dono.md).
- **Decisão VM8: o que anda junto.** Seguranças, skate (+30 km/h), corrida da rua (de 47 a 16 s, conforme o nível), trem, distância em que a polícia vê e alcança, porta da loja do tutorial (abre a 30 studs) e a poeira do pé. O carro-forte tem o relógio dele e não mudou; tirolesa, roda gigante e trampolins também não.
- **Decisão VM9: a linha do próximo prêmio conta a volta mais curta.** Até a pessoa ter duas entregas, o jogo chuta quanto dura uma volta: 45 s na primeira zona e mais 20 s por zona (antes 60 e 30), e uma volta de 20 s já conta na média (`Config.NextPrize`). Só muda o tempo que a linha mostra e qual prêmio ela escolhe; nenhum valor.
- **A conta do tempo de jogo** (3.000 partidas de computador, não gente jogando): o jogo inteiro sem passes vai de 24,7 para 23,4 horas (5,5% a menos) e com os passes de 11,8 para 11,1 (5,3% a menos). Passa um pouco do limite de 5% que foi pedido. Preços, prêmios e o ritmo da esteira ficaram como estavam; quem decide é o dono.
- **Se for para compensar**, a recomendada é cada nível pedir 5% mais treino (`NeedBase` 31,5 no lugar de 30): o jogo fica só 2,4% mais curto (2,1% com os passes) e ninguém vê número de dinheiro mudar. As outras: prêmio 5% menor (4,8% e 4,7% mais curto) ou +1,67 km/h por nível no lugar de 2, com topo de 213 km/h (4,4% e 4,3%).
- **O que mudou na fuga, na conta:** no nível certo escapa quem escapava (93 a 100%). Oito níveis abaixo ficou um pouco mais fácil do que era (nas zonas 2 a 6: de 24 para 31%, de 13 para 21%, de 30 para 39%, de 43 para 45% e de 73 para 85%), porque a rua não cresceu junto e a fuga acaba antes.
- **O Banco vale menos perto do resto:** o tempo e o prêmio do Cofrão são os mesmos, e as lojas agora dão uns 40% mais por minuto. Falta decidir se o prêmio dele sobe um dia.

## A versão 413 (25/12/2026, publicada às 18:28 UTC)

O dono disse sim a publicar o pacote inteiro ("Publicar e trocar o nome"): o começo novo, as sete novidades, a praça, o Ferro-Velho, a velocidade, a mala do amanhã e o inglês.

- **O que foi conferido antes, na versão escondida de mesmo número:** 101 grupos de testes do computador; no servidor do Roblox, 70 conferências (6 da primeira lista, o Delegado Robô e 63 da segunda lista). Duas da segunda lista falharam na primeira vez e passaram sozinhas: a dos pedestres depende de alguém passar perto da porta da Pastelaria, e a das cenas mede o quadro mais pesado com o servidor ocupado.
- **Consertado no caminho:** a saída do túnel do Bairro e a cerca falsa do labirinto sumiam na troca pelos modelos (o jogo procurava duas peças que a troca apagava). As peças `Manhole` e `Passagem` agora ficam.
- **Depois de publicar:** o código no ar é igual ao testado (364 arquivos iguais, nenhum diferente) e os servidores foram reiniciados às 18:28.
- **Não conferido:** gente de verdade jogando, celular de verdade, compra de verdade com Robux e o som.
- **Volta atrás, se precisar:** a versão 411 (commit e20beef).
- **Ficou para a versão seguinte (414):** o nome novo ("Roube a Avenida" / "Rob the Avenue"), a entrada nova do jogo e as capas.

## A versão 414 (25/12/2026, publicada às 23:13 UTC): o nome novo

O jogo passa a se chamar **Roube a Avenida** (em inglês, **Rob the Avenue**). O dono escolheu trocar o nome ("Publicar e trocar o nome"), viu o letreiro, o ícone, as quatro capas, a prévia da página e o filme da entrada, e disse sim à troca completa ("Trocar com música").

- **O que mudou no jogo:** o letreiro da praça, os textos, a tela de carregamento e a abertura (a seção de baixo). Nenhum preço, prêmio, tempo ou save mudou.
- **O que foi conferido antes:** 101 grupos de testes do computador; no servidor do Roblox, 81 conferências com o código novo no mapa da 413 e mais 16 na versão escondida de mesmo número, já com as peças enviadas (a entrada inteira, os modelos, as 372 imagens e sons, o jogo de ponta a ponta, as telas da loja, o Natal, as placas, os letreiros e o inglês). Todas passaram.
- **Depois de publicar:** o código no ar é igual ao testado (365 arquivos iguais, nenhum diferente) e os servidores foram reiniciados às 23:13.
- **A página:** o nome e o texto já trocaram. O ícone e as quatro capas foram enviados e aprovados pelo Roblox (números em `art/capa/pagina.md`), mas ligá-los na página depende de uma permissão que a chave ainda não tem: "assets", com leitura e escrita, na conta do dono (hoje só tem o grupo). O nome em inglês e em espanhol foi escrito à mão no Creator Hub e continua o antigo até ser trocado lá.
- **Não conferido:** gente de verdade jogando, celular de verdade e o som.
- **Volta atrás, se precisar:** a versão 413 (commit 3deb8d5).

## A versão 415 (26/12/2026, publicada às 00:10 UTC): a música da entrada

O dono ouviu três músicas, escolheu a big band ("2") e disse sim à atualização ("Publicar a música"). Nenhum preço, prêmio, tempo ou save mudou.

- **O que mudou no jogo:** a música na abertura (decisões EN10 e EN11, na seção de baixo) e a plaquinha do cachorro, que agora se lê inteira (EN12), no letreiro e nas fotos do carregamento.
- **Enviado, com o sim do dono:** a música (`som_entrada_tema`) e as seis imagens do carregamento refeitas. As imagens são arquivos novos: as da versão 414 continuam como estavam, então dá para voltar.
- **O que foi conferido antes:** 102 grupos de testes do computador e 16 conferências no servidor do Roblox, na versão escondida de mesmo número, já com os arquivos enviados. Todas passaram. A do título foi repetida: na primeira vez o Roblox ainda estava revisando a música. Aprovada, ela entrou no segundo certo nas 12 entradas com cena.
- **Depois de publicar:** o código no ar é igual ao testado (365 arquivos iguais, nenhum diferente) e os servidores foram reiniciados às 00:10.
- **Não conferido:** ouvir a música dentro do jogo, celular de verdade e gente de verdade jogando.
- **Volta atrás, se precisar:** a versão 414 (commit 1bb1a5a).

## A entrada do jogo: o letreiro aceso (25/12/2026, publicada na versão 414 do lugar)

O dono pediu: "tem que caprichar mais nessa abertura ai", "ta muita cara de ia", "logo quando entra no jogo tem que ficar muito bem feito". O que dava cara de coisa pronta eram as palavras grandes ("ROUBE!", "FUJA!"), o clarão branco, o logo desenhado por cima da cena e o fundo de cartaz da tela de carregamento. Saiu tudo. O nome do jogo agora é o letreiro da praça, no fim de tarde, e é uma imagem só do carregamento até a corrida.

- **Decisão EN1: a tela de carregamento é a foto do letreiro.** O nome acende letra por letra conforme o jogo carrega (`LoadingRules`, `LoadingLetters`). Não há barra. A foto tem com e sem neve, em português e em inglês (`entrada_*`, cortadas por `art/capa/entrada.py`). Se a foto não chegar, o nome entra escrito.
- **Decisão EN2: o título é o mesmo lugar, vivo.** Quando a foto sai, atrás dela está a mesma vista, no mesmo ponto e com a mesma lente (`Config.Opening.Shots[1]`). O único botão é o JOGAR. Ao apertar, a câmera mergulha por baixo do letreiro e o jogo começa (`Config.Cutscenes.Title.Dive`).
- **Decisão EN3: na primeira visita a mesma câmera segue sozinha.** Ela passa por baixo do letreiro, atravessa a avenida e encontra a fuga: joalheria, polícia, casca de banana, helicóptero, bueiro e base. São sete quadros e 16,9 segundos, com o Pular o tempo todo. Só uma frase aparece, como legenda de filme: "Essa é a sua base".
- **Decisão EN4: é fim de tarde do começo ao fim** (19,4 horas), também na base. No fim a luz volta à hora do jogo em 2,5 segundos (`ZoneLight.Hold`, `NightLights.Hold`).
- **Decisão EN5: a troca do ator pela pessoa é um giro.** Ele gira, as notas voam em volta e, no meio da fumaça, já é a pessoa. A câmera acaba nas costas dela, no ponto exato da câmera do Roblox.
- **Decisão EN6: a fumaça é um rolo do Blender** (`Fumacinha`), não uma bola lisa. Enquanto o ID for 0, a cena usa a bola.
- **Decisão EN7: som sem música, por enquanto.** Cada letra acende com um clique de lâmpada, um pouco mais agudo que o da anterior (`letra.ogg`), e o voo tem o vento crescendo com a velocidade e cada arco passando (`voo.ogg`). Os dois são feitos por conta, em `art/sons/golpes.py`. A música foi aprovada pelo dono depois (ele ouviu três e escolheu a big band) e entrou na versão 415.
- **Decisão EN8: o letreiro tem dois refletores na entrada** (`Config.Opening.Flood`). O sol se põe atrás dele, então a frente das tábuas ficava na sombra logo depois da foto iluminada. As luzes só existem no aparelho de quem entra e somem com o fim de tarde da entrada (`Opening.Dusk`).
- **Decisão EN9: a foto do carregamento, o ícone e as quatro capas saem do mapa do jogo pelo Cycles** (`art/capa/mapa.py` e `art/capa/novas.py`), com ladrão e polícia de corpo de blocos. As fotos ficam em `art/capa/novas/`, e as dez imagens do carregamento em `art/capa/entrada/`. As capas são a arte do anúncio. O pombo do letreiro da pastelaria abriu as asas também no jogo, porque da praça parecia um coelho.
- **Decisão EN10: a música é a big band que o dono escolheu** entre três ("2", 25/12). Ela foi gerada no Higgsfield (7,86 créditos as três, com o sim dele), só instrumental. O `art/sons/entrada.py` corta a original para cair nos quadros, sem mudar nota nem velocidade: a pancada da banda no corte para o bueiro, silêncio enquanto ele pula, o contrabaixo de volta no corte para a base e o último acorde logo depois do fim. Os cortes saem do `Config.Opening`: se um quadro mudar de tempo, é só rodar o script de novo e enviar o arquivo novo.
- **Decisão EN11: ela nunca atrapalha.** O arquivo tem -18 LUFS e toca a 60% (`Config.Opening.Theme`), abaixo dos efeitos. Quem pula para de ouvir em 0,6 s. Com o "Som de fundo" desligado, ou enquanto o som não tiver ID, a cena fica só com os efeitos. Se ela demorar a baixar, entra atrasada, mas no segundo certo.
- **Decisão EN12: a plaquinha do cachorro se lê inteira.** O "C" de "CÃO BRAVO!" ficava atrás do último A de AVENIDA na foto do carregamento. Só a escrita andou para a direita (`letra`, no `art/blender/plaquinhas.json`): a tábua e o letreiro 3D são os mesmos. Na foto, a letra de pincel agora tem o tamanho que o `TextScaled` dá no jogo (medido no servidor do Roblox; antes saía 20% maior). O `test_dog_note_is_clear_of_the_name` guarda isso nas duas línguas. As seis imagens que mudaram (as letras e a metade direita, em cada língua) subiram com número novo na versão 415.
- **Com "menos movimento"** cada quadro é uma imagem parada, e o JOGAR troca de vista sem o voo. Com "gráficos leves" há um policial a menos e metade da fumaça e das notas. Se a cena não montar ou der erro, o letreiro volta com o JOGAR.
- **Enviado em 25/12, com o sim do dono:** o letreiro com o nome novo (`ArcoBairro`), a `Fumacinha`, o `LetreiroPastelaria`, as dez imagens `entrada_*` e os dois sons. O letreiro e o da pastelaria são peças novas: as da versão 413 continuam como estavam, então dá para voltar.
- **Conferido no servidor do Roblox** (`tools/smoke/entrada_check.py`): a tela de carregamento em cinco tamanhos, os sete quadros em quatro situações, os 1.290 studs do caminho da câmera pela rua sem encostar em nada e o título inteiro em 15 entradas diferentes. Achado e corrigido ali: depois do JOGAR, a câmera podia se soltar no meio do voo.
- **Só se vê com gente jogando:** o volume dos sons, o celular de verdade e se quem entra pela primeira vez assiste ou pula.

## Os guardas da casa (26/12/2026, publicados na versão 416 do lugar)

O dono pediu: "a pessoa poder comprar segurança, essas coisas pra casa, cachorros… que fica cuidando. Você acha muito roubado?". Fica justo assim: tudo se compra com o dinheiro do jogo e a força é a mesma para todo mundo. O que for em Robux (pegar na hora, visuais especiais) vem depois, só com o sim do dono, e nunca muda a força.

- **Decisão GC1: dois guardas, cinco níveis cada.** O cachorro mora na casinha do gramado; o segurança fica no salão, perto do cofre. Compram-se em ordem, um nível por vez, no botão GUARDAS do cartão da cerca ou na própria casinha. Preços em `Config.HomeGuards` (de $2,5 mil a $12 milhões; os dez somam $24,5 milhões, uma meta a mais para quem já fez a base).
- **Decisão GC2: atrasam e assustam, não trancam.** Quem vem preparado passa: o cachorro cai com 3 pancadas da arma da mesma fase e o segurança com 4, e voltam 28 segundos depois. A casca de banana e a fumaça funcionam neles. O cachorro rosna 0,9 s antes de correr, nunca sai do quintal e não morde na rua; o segurança leva um susto antes de correr (o Seu Zé cochila e só nota quem chega a 15 studs).
- **Decisão GC3: nunca pegam o dono nem a quadrilha dele**, e nenhum deles consegue bater nos guardas.
- **Decisão GC4: quem o segurança derruba é jogado para fora pela porta.** O servidor decide: 0,9 s depois a pessoa já está caída na calçada, com os 3 segundos de tonto de sempre, e o malote fica no chão do salão e volta sozinho para o cofre em 20 segundos, como em qualquer queda lá dentro. A tela dela mostra o segurança por cima, corta para a rua e ela sai voando por cima do portão (`TossActs`). Quem está perto vê o voo. Com "menos movimento" a tela só pisca.
- **Decisão GC5: ninguém tem texto em cima da cabeça.** Só um desenhinho quando acontece algo: zzz, coração, susto, bronca (`cao_*`, `seg_*`). O nome do cachorro fica na tábua da casinha.
- **Decisão GC6: o segurança só existe quando tem alguém no salão** e some 4 segundos depois; o cachorro que se vê é desenhado em cada tela (`HomeDogs`) e no servidor há só um alvo invisível. Assim 7 bases com guardas quase não pesam.
- **Decisão GC7: o cachorro é da pessoa.** Tem nome (uma lista pronta, sem texto livre), ganha carinho (coração em cima, sem prêmio em dinheiro) e chega numa caixa que treme. O save conta quantos ladrões os guardas puseram para correr, e o painel mostra.
- **Nunca mude depois de publicar:** o campo `Guards` do save (`Dog`, `Guard`, `Name` e `Out`) e a ORDEM da lista `Config.HomeGuards.Names`: o save guarda o número do nome. Nome novo entra no fim.
- **Renascer não apaga os guardas.**
- **Para acertar o gosto:** vida, mordida, velocidade e preço de cada nível em `Config.HomeGuards` e `Config.Guards.Casa*`; o voo em `Config.HomeGuards.Toss`; os gestos em `KeeperActs`, `DogMoves` e `TossActs`.
- **Enviado em 26/12, com o sim do dono:** 38 modelos (os cinco cachorros, as seis casinhas, a caixa, o osso, o pano da calça e as roupas dos cinco seguranças), as 15 figurinhas e os dez sons (`golpes.py`: latido, rosnado, mordida, choro, ofegante, caixa_cai, caixa_bate, caixa_abre, apito_voo e maos). São todas peças novas: as da versão 415 não mudaram, então dá para voltar.
- **Conferido no servidor do Roblox** (`tools/smoke/guardas_check.py`, 31 pontos, na versão 416): compra em ordem, casinha e cachorro na tela, rosnado, mordida, queda e volta, o segurança acordando, derrubando e jogando para fora, o malote voltando ao cofre e o dono sem mordida (a quadrilha fica nos testes de fora do Roblox). Lá não existe física e nenhum boneco anda sozinho, então a própria conferência leva o segurança até o ladrão, na velocidade e na direção que o jogo mandou.
- **Só se vê com gente jogando:** se o preço prende sem irritar, se o ladrão acha justo, o volume dos latidos, e a cena com duas pessoas no mesmo salão.

## Os presentes por tempo de jogo e os visuais raros dos cachorros (26/12/2026, publicados na versão 417 do lugar)

O dono mostrou fotos de jogos do gênero (os doze presentes por tempo, os bichos com cristal, asa e auréola) e disse "Começar os dois". Do outro jogo vieram só as ideias: quem entrega aqui é um pombo-correio cansado, as embalagens são as da nossa avenida (saco de pão, pote de sorvete com feijão, marmita, isopor) e os bichos são os nossos cachorros redondos.

- **Decisão PR1: doze presentes por dia, pelo tempo JOGADO.** De 2 minutos a 1 hora (`Config.Gifts.List`). Cair e voltar não perde nada, ficar fora não conta, e o dia vira à meia-noite de Brasília, como as missões.
- **Decisão PR2: nada de sorte.** O que vem em cada um aparece antes, na tela. Não há roleta, giro pago nem contagem falsa: jogo de criança.
- **Decisão PR3: não estraga o "não pode ser fácil de zerar".** O dinheiro do dia inteiro vale 6 minutos da renda da pessoa (até 10% da hora jogada), sem o bônus de 2x. O resto são ferramentas e os biscoitos de ouro.
- **Decisão PR4: ninguém perde o que ganhou.** O que ficou pronto e não foi pego entra sozinho na virada do dia, e o pombo avisa.
- **Decisão PR5: o relógio corre desde que a pessoa entra**, também no tutorial, mas o botão só aparece quando ele acaba. O primeiro presente costuma já estar esperando.
- **Decisão PR6: um botão, no lugar que já estava livre ao lado da LOJA**, com o tempo do próximo embaixo e o número dos que esperam. A tela é um armário de correio com doze nichos, um para cada embalagem.
- **Decisão PR7: a cena do pombo não cansa.** Com vários esperando, cada um estoura ali mesmo no armário, um atrás do outro; o pombo só traz voando o último e a caixa dourada. Sem chão livre, correndo da polícia ou com "menos movimento", também abre no armário.
- **Decisão PR8: um segundo de folga no pedido** (`Config.Gifts.Grace`): o relógio da tela pode estar um tiquinho na frente do do servidor, e quem toca bem na hora não ouve um "ainda não".
- **Decisão PR9: o pombo não atravessa nada.** Antes de vir, a cena procura em volta da pessoa um pedaço de chão livre e, de seis lados, um por onde o voo inteiro (a chegada e o tranco na tampa) e a câmera passam. A passada torta dele, no fim (cruza o céu ainda tonto e arremete para fora da tela), só acontece onde sobra espaço. No mapa todo a cena coube em 96% dos lugares onde uma pessoa fica de pé; nos outros o presente abre no armário.
- **Decisão VR1: cinco visuais raros, só no jeito.** Cristaldo, Santo de Casa, Bafo de Fogo, Cão-neiro e Poeira Cósmica (`Config.HomeGuards.Dog.Looks`). A força continua a do nível do cachorro.
- **Decisão VR2: ganham-se jogando.** Custam 3, 8, 15, 24 e 36 biscoitos de ouro, e um dia inteiro de presentes dá 4: a coleção toda leva umas três semanas. Comprou, é da pessoa para sempre, e trocar é de graça. Em Robux, "pegar na hora" só com o sim do dono.
- **Decisão VR3: quem não tem cachorro não gasta o biscoito**, e a tela avisa.
- **Decisão VR4: a transformação acontece no quintal**, com a câmera do dono nele e todo mundo em volta vendo. Com o cachorro longe, correndo atrás de alguém, ou com "menos movimento", ele só troca numa nuvem. Se estava dormindo, primeiro levanta a cabeça.
- **Decisão VR5: cada raro se apresenta do seu jeito** (`Shared/DogChange`). Todos comem o biscoito, sobem girando e caem transformados; aí o Cristaldo se sacode, o Santo de Casa flutua, o Bafo de Fogo se assusta com o próprio fogo e tosse fumaça, o Cão-neiro bate a pata no chão e o Poeira Cósmica uiva para uma lua pequena.
- **Nunca mude depois de publicar:** os campos `Gifts` (`Day`, `Base`, `Got`, `Count`) e `Looks` (`Cookies`, `Own`, `On`) do save, os nomes em `Looks[].Kind` e a ORDEM da lista de presentes (o save guarda um bit por posição). Presente novo entra no fim.
- **Renascer não apaga** nem os biscoitos nem os visuais.
- **Conferido no servidor do Roblox** (`tools/smoke/presentes_check.py`): 22 pontos no servidor (a hora, o prêmio, três pedidos juntos pagam um só, a virada do dia, a compra e a troca do visual) e 14 nas telas (seis tamanhos, duas línguas, três toques seguidos, o State chegando antes da resposta e a tela que vira no meio do pulo). Ali apareceram e foram consertados dois defeitos: o motivo da recusa se perdia antes de chegar à tela, e um toque num segundo presente sumia enquanto o primeiro ainda estava no ar. E o `tools/smoke/pombo_check.py` anda pelo mapa publicado, com as sete bases construídas, e pede a cena em 2.647 lugares: na primeira volta a asa entrava numa parede em 105 deles, e agora em nenhum; procurar o lugar leva 0,15 ms.
- **Envio:** 19 modelos, 35 imagens e 7 sons novos, todos com nome próprio; nada que a versão 416 usa mudou, e a volta atrás é ela.
- **Só se vê com gente jogando:** se o pessoal fica mais tempo por causa deles (hoje são de 4 a 5 minutos por pessoa), se o pombo atrapalha, e o peso dos cinco visuais num celular fraco.

## Os ladrões rivais, as armas raras e chamar amigo (publicados na versão 418 do lugar)

Metade das vezes quem estava jogando estava sozinho no servidor. O dono viu a lista do que os jogos grandes fazem para segurar o pessoal e disse "Começar os três". Nada aqui se vende.

### Os ladrões rivais
- **DESLIGADOS (pedido do dono, depois da versão 418):** `Config.Rivals.On = false`. Ninguém nasce, no servidor nem na tela, e ninguém fala deles. O código, os sons, as figuras, a ordem e os `Id` ficam guardados: ligar de novo é só trocar essa linha. O `tests/rivais_desligados_spec.luau` e o `rivais_check.py` conferem que nada nasce; os testes das regras deles ligam só durante o teste.
- **Decisão LR1: três ladrões nossos quando o servidor está vazio.** Com 1 pessoa são três, com 2 são dois, com 3 é um; com 4 ou mais, nenhum (`Config.Rivals.Count`). Só entram depois que alguém do servidor acabou a lição.
- **Decisão LR2: cada um é uma figura, não um boneco comum.** Mão Leve (verde, comprido e ligeiro), Dona Fumaça (roxa, cabelo enorme, some numa nuvem uma vez por fuga) e Beto Pantufa (laranja, barrigudo, de roupão, com o saco maior). O corpo, o jeito de andar, a risada e o canto da casa são de cada um.
- **Decisão LR3: moram nas casas vagas e saem na hora em que alguém precisa delas.** Usam as últimas casas da praça. Quem entra no jogo nunca espera por causa deles.
- **Decisão LR4: roubam as lojas sem atrapalhar ninguém.** Vão pela calçada, entram, o alarme toca e fogem para casa com o saco. Não gastam o estoque da loja, não param o golpe de ninguém e a polícia não é deles.
- **Decisão LR5: sempre dá para alcançar.** Fogem a 82%, 76% e 66% da velocidade da pessoa mais perto, e caem com 2, 3 e 4 pancadas (arma forte vale por duas). Quem cai larga o saco no chão e volta para casa bravo.
- **Decisão LR6: o saco vale metade do que a loja paga** (o do Pantufa, 75%). Conta como roubo daquela loja: missões, noite do cartão, pontos da quadrilha e a barra da arma rara de lá. Só não traz peças.
- **Decisão LR7: a casa da pessoa também é alvo, com pena.** Depois de 8 minutos de jogo, e a cada 9 a 13, um tenta. Leva no máximo 5% do cofre ou 1 minuto da renda, e quem recupera fica com tudo e mais 20%. O cachorro morde, o segurança joga para fora e o dono no salão assusta. Nunca com escudo, na lição, na corrida, na cadeia ou com outra invasão.
- **Decisão LR8: na porta, cada coisa no seu lugar.** Com travas, ele para na frente das barras; sem trava, o pé de cabra vai na fresta da fechadura (`Config.Rivals.Way`).
- **Decisão LR9: nada escrito em cima deles.** Só a figurinha do saco quando estão carregando. No máximo um aviso a cada 45 segundos, e só para quem está perto.
- **Decisão LR10: ninguém aparece nem some do nada** (o dono viu e perguntou: "mas os ladrao aparece do nada?"). Chegam pelo bueiro do começo da avenida (`Config.Rivals.Arrive`), um de cada vez: o Mão Leve espia antes de sair, a Dona Fumaça vem numa nuvem, o Pantufa entala e pula feito rolha. A casa cai do céu quando o dono dela chega no terreno. Na hora de ir embora, correm e mergulham de volta. A única exceção é rara: quem estava na rua quando uma pessoa precisa da casa na mesma hora some numa nuvem de poeira.
- **O servidor decide tudo** (`Game/Rivals`, contas em `Shared/RivalRules`): onde cada um está, quem acertou, quanto vale. O corpo é desenhado em cada tela (`StarterPlayerScripts/Rivals`), então três ladrões custam ao servidor três caixas invisíveis. Os caminhos saem do gerador (`builder/trilhas.py`, `Map.Trilhas`), medidos contra tudo o que tem colisão.
- **Nunca mude depois de publicar:** a ORDEM e os `Id` de `Config.Rivals.People`.

### As armas raras
- **Decisão AR1: oito visuais, um de cada lugar** (`Config.RareArms.List`): Pastel de Vento, Picolé, Brasa, Cabra, Galáxia, Cuco, Arara e Porco. A força, o alcance e a velocidade são os da arma de sempre.
- **Decisão AR2: sem sorte sem fim.** Cada entrega daquele lugar tem uma chance, que cresce até virar certeza: na 15ª (raro), na 30ª (épico) ou na 60ª (lendário). O cartão da entrega mostra quanto falta. Nunca por Robux, nunca em sorteio pago.
- **Decisão AR3: é para sempre**, e troca-se de graça na galeria do Ferro-Velho. Sem a arma de verdade, o visual espera por ela, e o cartão da entrega diz qual comprar.
- **Decisão AR4: a arma aparece numa cena curta na entrega** (`RareScene`), com uma graça de cada uma; o porco-cofre, por exemplo, sacode as moedas. Dá para pular, e com "menos movimento" vem só o cartão.
- **Nunca mude depois de publicar:** o campo `Arms` do save (`Own`, `On`, `Miss`), a ORDEM e os `Id` da lista.

### Chamar amigo
- **Decisão CA1: +10% por amigo no mesmo servidor, para os dois, até +30%.** Vale para lojas, vitrines e golpes. O dinheiro do cofre de outro jogador fica de fora. O servidor pergunta ao Roblox se são amigos.
- **Decisão CA2: um botão pequeno do lado do dinheiro**, com a carinha do amigo quando ele está junto. O convite é a janela do próprio Roblox.
- **Decisão CA3: amigo novo vale 2 biscoitos de ouro para cada um**, até três por dia, e só quando ele termina a lição. Se quem convidou não está no servidor, a parte dele fica guardada.
- **Decisão CA4: o prêmio não pergunta se são amigos no Roblox.** Trazer gente nova é o que se quer, e exigir amizade não impediria uma segunda conta. O que segura o abuso é o limite de três por dia e a lição inteira que a pessoa nova tem de fazer.
- **Nunca mude depois de publicar:** o campo `Friends` do save (`By`, `Paid`, `Owe`, `Day`, `N`, `Total`).

### A medição do começo
- **Decisão FN1: nove passos, só para quem é novo** (`Config.Analytics.Funnel`): de "Entrou no jogo" a "Jogou 10 minutos". Aparece no Creator Hub, em Analytics ⟩ Funnels, e mostra em que ponto cada pessoa para. A ordem dos passos não muda depois de publicada, e o save guarda o último em `Stats.Funnel`.

- **Conferido no servidor do Roblox:** `rivais_check.py` (60 pontos, em três partes: as trilhas com a colisão de verdade, a chegada e a volta pelo bueiro, o roubo, a queda, a tentativa na casa, a mudança quando chega gente e o corpo na tela, quadro a quadro), `raras_check.py` (19 pontos: a cena em cada canto dos sete quintais) e `amigos_check.py` (51 pontos: a amizade, o prêmio, a certeza na 15ª entrega, o visual na mão, pedidos errados recusados, o funil, e as telas em seis tamanhos e duas línguas).
- **Enviado com o sim do dono:** 21 modelos, 16 imagens e 19 sons, todos com nome novo; nada que a versão 417 usa mudou, e a volta atrás é ela.
- **Só se vê com gente jogando:** se os ladrões seguram quem está sozinho, a janela de convite do Roblox, a amizade de verdade, o volume dos sons e o peso num celular fraco. O texto do prêmio na janela de convite do Roblox só se escreve à mão, no Creator Hub (Engagement ⟩ Referral Rewards).

## Os policiais, os seguranças e o povo do jogo, refeitos (publicados na versão 418 do lugar)

O dono pediu: "os npcs tambem temos que arrumar eles todos", "deixarem mais bem feitos". Os cinco policiais, os onze seguranças das lojas e os cinco seguranças que se compra para a casa deixam de ser o boneco de bloco com uniforme e viram pessoas feitas no Blender, no nível dos três ladrões. Os números da briga não mudam: vida, dano, velocidade de perseguição, tempo entre golpes e os 20 segundos no chão são os de sempre.

- **Decisão NP1: o corpo é o do povo da rua, com roupa e cara próprias** (`Config.PoliceLook`, `StaffLook`, `EliteLook` e `KeeperLook`; montado pelo `CraftedBody`). Se um modelo não chegar, aquele guarda nasce com o corpo de antes. E se, num servidor, dois deles quiserem andar e não saírem do lugar em 6 segundos, o servidor inteiro volta sozinho aos corpos de antes (`Config.GuardLook.Trial`).
- **Decisão NP2: quem anima é a tela de cada um** (`GuardLife`), pela velocidade no chão: o pé não patina. Cada pessoa tem o próprio jeito de ficar parada, andar, correr, levar susto, bater, cair, levantar, comemorar e bufar.
- **Decisão NP3: o passeio é um passeio.** Os seguranças das lojas andavam em volta do posto na velocidade da corrida; agora andam a 5 studs por segundo, e a polícia faz a ronda a até 12. Voltar para o posto é um trote de 11.
- **Decisão NP4: nocaute do começo ao fim.** Quem cai fica sentado, tonto, por 45% do tempo, levanta e volta a pé, ainda sem bater nem apanhar, e vale de novo nos mesmos 20 segundos. Ninguém mais aparece de volta no posto do nada.
- **Decisão NP4b: quem ficou dentro de uma loja sai dela andando.** Derrubado ou depois de perder a pessoa, o policial dá a volta nos móveis, empurra a porta por dentro e atravessa pelo meio do vão (`Game/Route`, `ShopDoors.Way`). Onde o Roblox não acha caminho (numa passagem estreita, atrás de um balcão), ele tenta de um passo para o lado e, não dando, volta por onde entrou: o servidor guarda por onde ele passou desde que saiu da rua. Se estava travado num móvel quando perdeu a pessoa, isso não conta na volta. Atrás de alguém, quando reto já passa pelo vão da porta, ele vai reto, sem mirar no meio. O segurança faz a mesma volta até o posto. Só quem não consegue em 45 segundos (30 no caso do segurança) vai direto: é a saída de emergência, e nas conferências ninguém precisou dela.
- **Decisão NP5: quem derruba uma pessoa comemora parado por 1,6 segundo, e quem correu mais de 2,5 segundos e a perdeu bufa por 1,6.** São as duas chances de quem foge.
- **Decisão NP6: o reforço da câmera sai de uma porta.** O Seu Plantão escancara a porta da sala das câmeras, no estoque da loja de eletrônicos, e na hora de ir embora volta por ela. Vai atrás de quem a câmera viu em qualquer canto da loja: enxerga a 60 studs, e não a 40 como os outros. Da porta dele até o caixa são 52, e com 40 ele era chamado e ficava parado no fundo. O primeiro golpe dele chega uns 9 segundos depois do alarme, e o caixa leva 8: quem rouba e sai logo escapa. Para voltar ao que era, `ChaseRadius` no lugar de `LeashRadius` (Guards, na parte do reforço).
- **Decisão NP6b: o segurança da casa chega pela porta da rua.** Contratado ou trocado com o dono no salão, o de antes vai embora por ela e o novo entra em seguida e anda até o posto (`Config.HomeGuards.Guard.Door`, `Guards.Hire` com a porta, `StaffDoor.Home`). A porta do cenário é pintada na parede: na hora, uma folha igual à dela aparece por cima, abre e some quando fecha (`HomeInside.Cover`). Quem entra em casa e já tem segurança o encontra no posto, como antes: o Seu Zé dormindo em pé, de olho fechado. O painel de compra fecha para a pessoa ver.
- **Decisão NP7: nada escrito em cima de ninguém nem na roupa.** Saíram o POLÍCIA e o FBI dos coletes.
- **Decisão NP8: leve no celular.** Os movimentos são contas, guardadas num bloco só de números (uns 2 MB em vez de 38), feitas aos poucos e primeiro para quem está perto (`ClipCook`); quem está longe é desenhado menos vezes por segundo.
- **Decisão NP9: um atendente de verdade em cada balcão.** Nove pessoas (`Config.ClerkLook`, `Config.VendorLook`), uma por loja, menos a Pastelaria, que já tem o Seu Pastel. São só da tela de quem está perto (`Clerks`, `CounterRules`): não colidem, não apanham, não mudam nada do roubo e somem nos gráficos leves. Quem subia do balcão no alarme (uma pessoa da rua copiada) deixa de aparecer nas lojas que têm atendente.
- **Decisão NP10: o pedreiro da placa.** Os oito operários das zonas 7 e 8 ficam atrás de um muro alto e ninguém os vê da rua: ficam como estão. Na frente do muro, embaixo do bilhete "Fui tomar café. Volto já!", entra um só, vivo (`Config.WorksLook`).
- **Decisão NP11: o povo da rua é o mesmo, refeito** (modelos `Pov*`; os `Ped*` ficam na lista para a versão de antes, e nesta o servidor não os carrega: `ModelNames.Redone`). Mesmas doze pessoas, zonas, jeitos e quantidade: a rua não fica mais cheia.
- **Decisão NP12: os bichos são refeitos com pata e asa que mexem** (`CritterMoves`), e o pombo fica mais leve do que era.
- **Decisão NP13: o Ladrão Noel ganha vida.** A estátua dele continua no mapa, com a colisão e o botão do presente; na tela de quem está perto, ela dá lugar a ele vivo (`Config.NoelLook`, `Clerks`: `Twin`), e o cartão do presente espera ele entregar (`Clerks.Act`, `Natal.Hand`). Nos gráficos leves fica a estátua. O corpo só é montado enquanto o Natal está no ar.
- **Decisão NP14: ninguém entra em cena pela metade.** Um boneco montado no servidor chega na tela em pedaços, às vezes em mais de um quadro. O servidor conta as peças dele (atributo `Whole`, `CraftedBody.Count`) e a tela só o usa quando todas chegaram, com um prazo de dez segundos (`BodyAnim.Arrived`). Quem mexer num boneco depois de pronto pode pôr peças, mas não tirar.
- **Conferido no servidor de teste do Roblox** (`tools/smoke/turmas_check.py` e `volta_check.py`): nascem, andam, perseguem, batem, caem, levantam, voltam; a porta; o corpo de reserva. A volta a pé foi conferida no mapa inteiro, com o caminho calculado pelo Roblox e um motor de teste que para nas paredes: 60 de 60 policiais saíram andando de dez lojas e 20 de 20 seguranças voltaram ao posto, quatro vezes seguidas. Lá não há física nem celular: andar de verdade e o peso num celular fraco só dá para ver jogando.

## O Discord oficial (publicado na versão 420 do lugar)

O dono pediu para ligar o jogo ao Discord: a mesma senha do dia em todos os servidores, saída da data, os horários do Delegado Robô e um recado que um programa de fora possa ler.

- **Decisão DC1: a senha sai de uma conta da data** (`CodeRules.OfDay`, `Config.DailyCode.Formula`), desde 28/12/2026 (`Config.DailyCode.From = 20815`). Antes o primeiro servidor do dia sorteava e gravava no DataStore `SenhaDoDia_v1`, e os outros liam. Agora o DataStore só guarda quantos abriram: se outra senha estiver gravada lá num dia da conta (uma conferência ou uma versão antiga), vale a da data, e o servidor conserta sem perder o placar. O robô do Discord faz a mesma conta sem precisar do jogo nem de chave.
- **O preço da conta:** o código do jogo é público no GitHub, então quem souber ler descobre as senhas dos dias que vêm. O prêmio é de 5 a 12 minutos da máquina da própria pessoa, uma vez por dia, e ninguém tira nada de ninguém com isso. Para voltar ao sorteio secreto: `Config.DailyCode.From = nil`; o robô passa a ler o recado do DC3.
- **Decisão DC2: o Delegado Robô já tinha hora fixa e não muda.** Aos sábados, de meia em meia hora, das 9h02min30 às 22h32min30 de Brasília (28 vindas).
- **Decisão DC3: o recado `hoje` do DataStore `DiscordInfo`** (`Game/DiscordInfo.luau`, `Config.Discord`), em JSON: a senha, o dia e a próxima vinda do Delegado. O primeiro servidor a perceber a virada grava, os outros só conferem. No sábado, a próxima vinda anda depois de cada uma. Nada de jogador nenhum entra nele, e o jogo nunca o lê para decidir nada.
- **Sem ninguém jogando à meia-noite,** o recado muda quando o primeiro servidor do dia abrir. A conta da data não depende disso: é o caminho certo para o robô.
- **No dia da publicação** (27/12) vale até a meia-noite a senha que já tinha sido sorteada.
- **As conferências nunca gravam a senha de verdade:** o `game_check.py` antigo ligava a `DailyCode` com o DataStore do jogo; agora usa o de teste, com o fim `_check`.
- **Nunca mude depois que o robô estiver usando:** `Config.DailyCode.Formula`, a ORDEM de `Signs` e de `Config.Discord.Names`, e os nomes `DiscordInfo` e `hoje`.
- **Conferido no servidor de teste do Roblox, na versão 420 ainda escondida:** `senha_check` (66 pontos), `game_check` (292) e `robo_check` (47); na 419, igual a ela menos o conserto da senha gravada por engano, mais doze conferências. O recado foi gravado e lido de volta num DataStore de teste (`DiscordInfo_check`). O resto do mapa e do código é o da versão 418, peça por peça. Volta atrás: 418 (cce8f78).
- **Só se vê com o tempo:** a virada da meia-noite no jogo no ar e o robô lendo o recado pela Open Cloud (a chave dele é do dono).

## Os gráficos leves que ligam sozinhos (publicados na versão 422 do lugar)

O dono disse "Fazer gráficos leves", o sim à pergunta "Posso fazer os gráficos leves ligarem sozinhos em celular fraco?". O Roblox já baixa a qualidade por conta própria num aparelho fraco, mas nunca desenha a menos de 500 studs. O nosso modo dos Ajustes corta em 300, só que quase ninguém sabe que ele existe.

- **Decisão GL1: o jogo percebe o engasgo e fica leve sozinho.** Só conta quem está jogando de verdade: boneco e câmera na mão, sem cena, sem o menu do Roblox, com o jogo na frente. São uns 10 segundos abaixo de 25 quadros por segundo (`Config.AutoGfx`); um soluço não liga nada, e quem trava em 30 para poupar bateria não conta (`Shared/GfxRules`, `StarterPlayerScripts/AutoGfx`).
- **Decisão GL2: um segundo degrau, só do automático.** Se continuar engasgando, o corte vai de 300 para 200 studs, a rua fica com 3 pessoas em vez de 6 e o resto continua (`Config.LowGfx.More`, atributo `LowGfxMore`).
- **Decisão GL3: quem tem aparelho bom não vê diferença nenhuma.** Nada muda no modo normal, a não ser um conserto: o que sobra longe sai inteiro.
- **Decisão GL4: ninguém vê nada sumir.** Ligado pelo jogo (`LowGfxAuto`), o corte vem fechando de longe em 6 segundos, as luzes baixam aos poucos e as pessoas, os bichos e as gaivotas que sobram só saem quando a câmera não está olhando. Ligado à mão, muda na hora, com a tela dos Ajustes na frente.
- **Decisão GL5: a pessoa manda.** Um aviso pequeno, uma vez só: "Gráficos leves ligados. Muda nos Ajustes." Quem desliga à mão fica com o normal, e o jogo não mexe mais.
- **Decisão GL6: o jogo se lembra do aparelho** (`Game/Gfx`, campo `Gfx` do save: aparelho, degrau, visitas, se foi à mão). O mesmo aparelho que engasgou em duas visitas já entra leve; a escolha à mão vale desde a primeira. Outro aparelho da mesma pessoa começa normal.
- **Decisão GL7: de longe, cada coisa some inteira.** A fachada de uma loja leva a loja junto (paredes, itens, letreiros), a placa leva a letra, o holograma e o holofote saem com o prédio deles e as torres ficam com o cabo da tirolesa (`CullSize`, `CullMoves` e o atributo `Folded`, que só existe na tela). A colisão, os tiros e o servidor não mudam: a parede apagada continua segurando.
- **Quanto economiza:** contado no mapa da versão 418, em 32 vistas da altura do boneco. No mínimo do próprio Roblox (500 studs) cada vista desenha em média 1.318 peças e 194 mil triângulos; nos gráficos leves, 980 e 144 mil (um quarto a menos); no segundo degrau, 763 e 113 mil (quase metade a menos). É conta de peças, não medida de quadros por segundo.
- **Conferido no servidor de teste do Roblox:** `swaps_check` (uma loja inteira some e volta igual, e a parede apagada segura), `pedestrians_check`, `critters_check` e `worldlife_check` (à vista ninguém some), `museum_check`, `cofrao_check` e `game_check`.
- **Só se vê num celular fraco de verdade:** quantos quadros por segundo a mais ele ganha, e se 10 segundos de engasgo é o tempo certo. O evento `grafico_leve` no Creator Hub conta em quantos aparelhos ligou.
- **Nunca mude depois de publicar:** o campo `Gfx` do save (`Key`, `Level`, `Times`, `Hand`).

## Luminárias de vidro, praça sem enfeite demais e Cidade Neon com menos brilho (publicados na versão 422 do lugar)

O dono pediu: "as luminarias tem que ser transparente tambem", "tirar essas bengalas na base, e tirar um pouco o brilho da cidade neon e tirar aquelas luz que estao nos postes que estao feias".

- **Decisão LV1: todo globo de luz é vidro com a lâmpada dentro** (`decor.GLASS`, atributo `Alpha_Vidro`): os sete postes, a praça, os quintais, a lanterna da porta das casas e os globos da Mansão por dentro. A coluna, a colisão e a luz de cada poste são as de antes.
- **Decisão LV2: o Natal da praça fica com a árvore, o Ladrão Noel e os 2 bonecos de neve.** Saíram as 14 bengalas da boca dos caminhos das bases e os 8 varais que iam da árvore aos postes (`Config.Natal.Scene`). Os modelos ficam no Roblox: a versão no ar e a volta atrás os usam.
- **Decisão LV3: nenhuma lâmpada pendurada de poste a poste.** Saíram os varais da Praia, do Bairro Nobre e da Cidade Neon. Ficam as bandeirinhas do Bairro e os três varais do beco do Arcade, que vão de parede a parede.
- **Decisão LV4: a Cidade Neon continua neon, sem ofuscar.** O brilho da zona cai de 1,4 para 0,6 (`Config.Zones[4].Light.Bloom`), as linhas do chão ficam na metade da cor e cada placa, fachada e prédio tem a própria conta (`swap.NEON_DIM`, atributo `NeonDim`, aplicado pelo `Swaps` na hora da troca). Os postes de lá são de metal escuro, com a cor só na lâmpada. Para clarear ou apagar tudo de uma vez, mexa no `Bloom`.
- **Conferido:** o mapa novo comparado com o de antes, peça por peça: só mudou o que está aqui. As fotos são da prévia; o brilho de verdade é o do Roblox.

## Pacote 28, os consertos do dono (publicados na versão 422 do lugar)

- **Decisão CS1: o Resetar do menu do Roblox volta para a base.** O botão estava desligado. Ele não mata mais o boneco: pede ao servidor, que desfaz o que a pessoa fazia (roubo, hacker, trem, roda, túnel, tirolesa, esconderijo, corrida, casa dos outros), larga o malote onde ela estava, com um aviso que diz isso, e dá um corpo novo dentro da base, sem espera (`Game/Reset`, `Config.Reset`). Quem estava inscrito na corrida, esperando a perua, sai da lista, e o aviso diz isso e como voltar. Quem está preso continua preso. Entre um e outro, 10 segundos.
- **Decisão CS2: os três ladrões rivais ficam desligados** (`Config.Rivals.On = false`), com o código guardado. O povo da rua, os bichos, os atendentes e os seguranças continuam.
- **Decisão CS3: a tempestade de areia saiu inteira**: o clima de pastel e a poeira do Deserto. O céu de lá fica limpo e quente, e dá para ver até o fim da rua. Sem o pastel na fila, a chuva de dinheiro vem três vezes por hora em vez de duas; cada uma passou a valer dois terços, para ninguém ganhar mais por isso. O apagão também vem três vezes.
- **Decisão CS4: a corrida é de meia em meia hora**, aos 17min30 e aos 47min30 de cada hora (`Config.Race.Every = 1800`, `Offset = 1050`). O carro-forte, o clima e o robô do sábado continuam nos horários deles, e nenhum encosta no outro. A placa da praça e o celular contam de 30:00 para baixo; o cartão com o CORRER continua no último minuto. As corridas que pagam cheio passam de 3 para 6 por dia: antes eram a primeira meia hora de jogo, agora são as três primeiras horas, para ninguém esperar meia hora e receber um quarto. Mesmo assim ninguém ganha mais do que ganhava, jogue quanto jogar: o `race_spec` faz a conta de 1 a 24 horas.
- **Decisão CS5: a esteira não faz barulho.** Pedido do dono: "tira o barulho da esteira". Não existe mais motor nem lona, em nível nenhum, nem para quem corre nem para quem passa perto: o som não é criado. Os passos do Roblox de quem corre em cima ficam mudos e voltam na descida (`SoundFX`). Sobram só os toques curtos que respondem a algo (nível novo, acerto do mini-jogo, contagem), todos em até metade do volume de um efeito. O arquivo do motor continua no jogo porque é o som da furadeira do Banco. Quem confere: `tests/esteira_muda_spec` e `tools/smoke/esteira_check.py`.
- **Decisão CS6: a casa roubada grita.** Pedido do dono: "tinha que ter um barulho quando o pessoal roubasse a base do outro". No segundo em que alguém de fora entra para roubar, e de novo quando pega a mala, toca a nossa buzina por 3,5 s: a corneta de ar em dois tons, o sino e o cachorro (som composto por conta, `art/sons/alarme.py`). O dono escuta de qualquer lugar da avenida, quem está perto escuta vindo da casa, e o ladrão leva o susto lá dentro. Depois fica um toque baixo enquanto ele estiver lá, no máximo 22 s. Uma sirene com duas cornetas pula do telhado, gira e pisca (`HomeSiren`), a frente da casa pisca junto, e a tela do dono ganha a faixa "ESTÃO ROUBANDO SUA CASA!" com a foto e o nome de quem é, a beirada vermelha e a seta até a porta.
  - **Para não virar tortura:** no máximo três buzinas por minuto em cada casa, e a de pegar a mala sempre tem a dela; quem sai e volta em menos de 20 s não toca de novo. Não toca com o cofre vazio, com a casa protegida, para a quadrilha do dono nem para quem já levou a mala daquela abertura. No meio de uma cena do dono, a tela espera a cena acabar.
  - **Com uma tela aberta:** a faixa fica na frente da loja, dos golpes ou do álbum, e na corrida embaixo do cronômetro. A SENHA DO DIA, que fica aberta o tempo que a pessoa quiser, fecha sozinha para o alarme aparecer, sem cortar o prêmio de quem acabou de abrir o porco.
  - **A casa da coroa:** a coroa da avenida paira em cima da cumeeira. Lá a sirene nasce na frente dela, no telhado do lado da rua, e as duas aparecem.
  - **Os Ajustes:** com o "Som de fundo" desligado a buzina toca pela metade e o toque baixo não toca; com "menos movimento" a sirene fica acesa e parada e a beirada não pulsa; com "gráficos leves" fica só a peça, sem luz nem facho.
  - **Falta enviar os dois sons** (`HomeHorn` e `HomeLow` no `Config.Sounds`). Enquanto não têm ID, toca a sirene das lojas no lugar.
  - Quem confere: `tests/alarme_casa_spec`, `tests/test_alarme.py` e `tools/smoke/alarme_check.py`.

## A versão 422 (28/12/2026, publicada às 04:57 UTC): o pacote 28

O dono pediu para publicar ("temos que publicar o jogo") e para guardar no GitHub.

- **O que entrou:** tela limpa com MENU e LOJA, janelas novas, alarme da casa, coroa da avenida, gato na máquina, tênis de ouro, vizinhos, corrida a cada 30 minutos com seis veículos, 15 esteiras com tema e seis minijogos, seis lojas novas, álbum de figurinhas, polícia nova, luminárias de vidro e gráficos leves automáticos.
- **O que saiu:** os ladrões rivais, a tempestade de areia, as bengalas das bases, os varais de luz dos postes e o barulho da esteira.
- **Decisão PB1: esteira sem bicho.** O dono recusou as 15 esteiras de animais; os modelos `EsteiraGuarda<n>` saíram do jogo e do projeto.
- **Decisão PB2: a coroa rende 10% a mais por 15 minutos a cada hora**, e a Moeda Forte paga 80 mil (era 110 mil), para a base não ficar fácil.
- **Conferido no servidor de teste do Roblox:** as 106 conferências na versão 421 escondida (as que caíram por não conhecerem as peças e lojas novas foram acertadas e repetidas) e, na 422, o jogo inteiro (300 pontos), a disputa (58), a esteira (44) e os minijogos (59). No projeto: 228 regras e 137 grupos de testes, sem falha.
- **Defeito conhecido:** na Trem Velho, um policial que perde a pessoa lá dentro pode ficar preso no canto da vitrine (1111, 40,5) até o `Astray` (45 s) o devolver ao posto. O pombo-correio encosta numa divisória da Joalheria em 1 de 2.535 lugares.
- **Só se vê com gente jogando:** o peso no celular, os sons e os minutos por pessoa, comparados com os de antes.
- **Volta atrás:** 420 (2fa3dd5).
- **Nunca mude depois de publicar:** os campos `Crown`, `Tap`, `Rides`, `Toys`, `Neighbors` e `Album` do save, a ORDEM de `Config.Rides`, dos jogos da esteira e das páginas do álbum, e os DataStores `Vizinhos_v1` e `VizinhosRecados_v1`.

## A versão 424 (28/12/2026, publicada às 20:26 UTC): consertos da gravação e fim do beta

O dono mandou uma gravação, escolheu "Consertar os três" e "Publicar os consertos", e disse "ja pode trocar o nome do jogo nao e beta mais". A 423 é uma cópia da 422 que o Studio salvou (482 scripts iguais).

- **Câmera ao sair da casa:** ela entrava embaixo do telhado por cerca de 1 s. A casa do Blender não tem colisão, e a câmera do Roblox ignora parede invisível. Agora `HomeSceneRules.Free` e `Follow` seguram o olho do lado de fora (`Config.Home.Scene.Eye`). Antes, 28 de uns 91 quadros ficavam dentro da casa; depois, 0 de 90, nas quatro casas.
- **Brancos estourados:** neve com tom mais escuro (`Config.Natal.Snow.Tint` e `Color`) e lâmpadas mais fracas no Banco Cofrão e nas lojas. A conta foi calibrada pela gravação; **falta alguém olhar no jogo de verdade**.
- **Aviso repetido:** o mesmo aviso ("Not enough money") renova o que já está na tela, em vez de empilhar.
- **Decisão FB1: o jogo não é mais beta.** Saíram o [BETA] do nome e do texto da página e o carimbo do carregamento e da abertura. O botão Opinião e as estrelas ficam, porque o dono quer continuar ouvindo o pessoal.
- **Decisão FB2 (regra fixa do dono, "tem que ter um ctr grande nessa nova capas", "lembresse disso"): toda capa, ícone e anúncio é feito para o clique.** Um rosto enorme com emoção forte, uma pergunta na cabeça, pouca coisa na imagem, contraste forte, nada escrito ou no máximo uma coisa. Tem que se ler em 300 x 170. A fuga é a principal. Nada de cara de IA nem de imagem clara demais. Mostrar antes de trocar, comparar os números e ficar com a que mais gente clica; nunca prometer resultado.
- **Conferido:** 228 regras e, na 424 escondida, o jogo inteiro (300 pontos), a entrada (158), a casa (80), o Banco (59) e o começo (31), sem falha. Os 137 grupos de testes passaram no commit anterior (87b9e56); depois do fim do beta foram repetidos só os quatro grupos que ele toca. Depois de publicar, 482 scripts iguais aos testados.
- **Volta atrás:** 422 (24493ab).

## A comunidade e o like (publicados na versão 425 do lugar)

O dono pediu: "tem que colocar algo no jogo pro pessoal curtir ele e tambem entrar na nossa comunidade". A comunidade é o grupo Critter Club Studios (869887016).

- **Decisão CL1: o prêmio de entrar é pequeno e o servidor confere.** 3 biscoitos de ouro, uma vez na vida, e 5% a mais no que se rouba das lojas enquanto a pessoa for do grupo (`Config.Club`). O cofre de outro jogador fica de fora, como nos outros bônus.
- **Decisão CL2: o servidor só pergunta ao Roblox depois que a tela avisa.** O Roblox guarda a resposta de "é do grupo?" uma vez para o servidor e outra para a tela; um "não" cedo demais valeria até a pessoa sair do jogo. A segunda chance é o `GetRolesInGroupAsync`, com guarda separada. Não confirmou: "O presente chega na próxima visita".
- **Decisão CL3: o like não dá prêmio nem promete.** O jogo não consegue ver quem curtiu, e a regra do Roblox proíbe pagar por isso. O lembrete vai igual para todo mundo, sem olhar a nota que a pessoa deu.
- **Decisão CL4: um cartãozinho por visita, contando a nota rápida, e o primeiro convite da vida vem antes dela.** Muita gente joga uma vez só: esperar a segunda visita seria não convidar quase ninguém. O convite sai na segunda entrega boa da primeira visita, e a nota rápida fica para a próxima. Do segundo convite em diante, e no de curtir, a nota rápida vem antes. Quem perguntou primeiro fica com a visita (`Club.Holds`, `Feedback.Took`).
- **Decisão CL5: quem não é do grupo não ganha bolinha vermelha**, e quem ganhou e saiu do grupo não é convidado de novo: não pode virar cobrança.
- **Desenhos enviados ao Roblox em 28/12/2026** pelo grupo: `comunidade` 118039089217667 e `curtir` 85709020903936 (`art/icones_clube.py`). Os dois já aprovados na análise do Roblox.
- **Nunca mude depois de publicar:** o campo `Club` do save (`Paid`, `Asked`, `Liked`).

## Sem as casas de quem está fora (publicado na versão 425 do lugar)

- **Decisão SV1: as vagas da praça voltam a ficar vazias** (`Config.Neighbors.On = false`). O dono perguntou se quem está fora perdia dinheiro; não perdia, e ele escolheu "Tirar essas casas". Só se invade quem está jogando.
- O código, o campo `Neighbors` do save e os DataStores `Vizinhos_v1` e `VizinhosRecados_v1` ficam guardados, sem uso: ligar de novo é trocar o `false`.
- A coroa e o gato na máquina continuam, só entre quem está no servidor. Com uma pessoa só, a coroa fica com ela.
- O recado de quem foi invadido antes desta versão não aparece mais.

## A versão 425 (28/12/2026, publicada às 23:15 UTC): comunidade, like e praça sem as casas de quem está fora

- **Autorização:** o dono viu as fotos e clicou em "Publicar as duas".
- **Conferido:** 230 regras, os 138 grupos de testes e, na 425 escondida, o jogo inteiro (301 pontos), a comunidade (43), os presentes (36), a disputa (58), a vingança (59), a entrada (158), o começo (31), os amigos (51), a loja (43), o amanhã (44), a casa (80), as telas em inglês e os vizinhos ligados só na conferência (34), sem falha.
- **Não conferido:** alguém entrando no grupo de verdade pela janela do jogo.
- **Lição da conferência:** a da entrada acusou erro porque amanheceu no jogo no meio dela; agora ela compara com a hora do jogo.
- **Volta atrás:** 424 (650a815).

## O jogo passou para o grupo Critter Club Studios (28/12/2026)

- **Decisão GR1: o dono do jogo é a empresa.** O dono pediu para tirar o nome dele da página. A troca é feita só por ele, no site do Roblox, e só pode ser repetida depois de 30 dias.
- **O que se confirmou depois da troca:** os 26 passes e 42 produtos, os preços, as capas, o código, os dados guardados e as visitas continuam iguais.
- **O jogo fecha na troca.** Para abrir de novo: `POST https://apis.roblox.com/legacy-develop/v1/universes/10768216418/activate` com o corpo `{}`, e em Manage Audience > Manage access escolher Public (só o dono, no site). O campo `visibility` da API nova responde que deu certo e não muda nada.
- **Anúncios:** com o jogo fechado, o Roblox recusa todos com o motivo PRIVATE. Depois de abrir, espere uns minutos e crie de novo.
- **Imagens de página e de anúncio** precisam ser do mesmo dono do jogo ou estar em Open Use.

## Os Tesouros (publicados na versão 426 do lugar)

O que o jogo ganha: o item de vitrine que a pessoa entrega deixa de sumir no dinheiro. Ele fica à vista de todo mundo, em cima do mostruário na frente da base, e rende por segundo no mesmo cofre da máquina, também com a pessoa fora. Outro jogador pode levar um, e no caminho dá para tomar de volta.

- **O primeiro** vem com a primeira entrega da vida (uma coxinha), mesmo sendo só o dinheiro do caixa: a câmera mostra ele chegando.
- **Os lugares** crescem com a casa: 3, 4, 5 e 6. Cheio, o item novo toma o lugar do que rende menos, se for melhor. Nada disso muda o que a entrega paga na hora.
- **Quanto rende** depende da zona e da raridade (`Shared/TreasureBook.Rates`), dourado 1,5 vez, arco-íris 2,5 vezes.
- **O próximo** aparece em sombra no lugar vago e na linha do próximo prêmio; o toque leva até a loja dele.
- **Levar o dos outros:** segurar o botão no mostruário. Leva o segundo que mais rende; o alarme toca, o ladrão anda mais devagar, e uma pancada devolve o item na hora. Ninguém perde o único que tem, quem está no escudo de novato não perde, quem saiu do jogo não perde, e de cada pessoa só sai um a cada dez minutos.
- **O jogo não fica mais fácil de zerar:** com a renda nova, a base ficaria completa uns 8 a 10% mais cedo. Por isso os quatro últimos níveis da máquina ficam mais caros (de 200 mil, 750 mil, 2,5 milhões e 8 milhões para 250 mil, 950 mil, 2,86 milhões e 8,6 milhões): a base completa volta a levar o tempo de antes (3% a menos). É conta de simulação, não de jogador de verdade.
- **Arquivos:** `Shared/TreasureBook` (números), `Shared/TreasureRules` (contas), `Game/Treasures` (quem manda), `StarterPlayerScripts/TreasureStand` (a tela), `art/blender/Tesouros.py` (as quatro vitrines). Conferência no Roblox: `tools/smoke/tesouros_check.py`.
- **A disputa da praça:** quem rende mais em tesouros ganha o estandarte de ouro, prata ou bronze na frente da base, visível da praça; um aviso curto diz quem passou quem. De perto, cada item mostra quanto rende. Contas em `TreasureRules.Rank` e `Moved`; arte em `art/blender/Estandartes.py`.
- **O caminho até o próximo:** depois do tutorial, a seta leva à loja do próximo tesouro até o mostruário encher ou a pessoa fechar o cartão no X.
- **Peças no Roblox:** VitrineTesouro1 a 4, EstandarteTesouro1 a 3 e o ícone `tesouro` (números em `Config.Models` e `AssetIds`). Nunca atualizar por cima: a versão no ar usa todas.
- **Nunca mudar depois de publicar:** o campo `Treasures` do save.
- **Junto vai um conserto nos registros:** os detalhes de cada evento (loja, zona) iam com a chave errada e o Roblox jogava fora sem avisar. A contagem dos eventos também parou de chegar em 25/12, e para isso ainda não há causa provada: conferir depois de publicar.

## A versão 426 (29/12/2026, publicada às 00:54 UTC): os Tesouros

- **Autorização:** o dono viu as quatro fotos e escreveu "e publica os tesouros", com as sete peças, o ícone e os quatro últimos níveis da máquina mais caros.
- **Conferido:** 232 regras, os 140 grupos de testes e, na 426 escondida, os tesouros (41 pontos), as peças, o jogo inteiro (302), o começo (31), o próximo prêmio (24), a casa (80), a vingança (59), a disputa (58), a loja (43), o amanhã (44), os presentes (36), a comunidade (43), os amigos (51), a entrada (158) e as telas em inglês, sem falha.
- **Dois acertos nos testes, nenhum no jogo:** a conferência das peças passava do tempo do Roblox e agora carrega oito de cada vez; a prévia contava os estandartes como se fossem casas.
- **Não conferido:** jogador de verdade, celular de verdade e a câmera do primeiro tesouro numa tela de verdade. Depois de publicar: ver se a contagem dos eventos voltou e comparar quanto tempo quem chega fica.
- **Volta atrás:** 425 (a11a81e).

## O mapa que "bugava" indo para a frente (29/12/2026, na versão 427)

- **O pedido do dono:** "tem umas horas quando estou indo pra frente o mapa está bugando".
- **O que se mediu, com o mapa de verdade e o script de verdade fora do Roblox (`tests/corre_tela_spec`):** com os gráficos leves, que ligam sozinhos abaixo de 25 quadros por segundo, uns 34 modelos por segundo apareciam de uma vez na frente de quem corre, em trancos de até 500 peças num quadro só. Na hora em que eles ligavam, de 50 a 130 modelos por segundo sumiam na vista por sete segundos.
- **O que mudou:** o modelo que volta acende em meio segundo, e o que some na vista se apaga aos poucos; atrás da câmera sai na hora. O trabalho fica espalhado: no máximo 60 peças por quadro. No computador, quem corre recebe tudo um pouco antes, os gráficos leves desenham mais longe (`Config.LowGfxDesk`) e só ligam sozinhos abaixo de 20 quadros por segundo. Eles ficam uns 30% mais pesados que antes no computador, e ainda bem mais leves que o jogo normal.
- **O celular** desenha o mesmo que antes, ou um pouco menos.
- **O que não está provado:** que era isto que o dono via. A gravação mostra de 21 a 27 quadros por segundo, mas não diz se os gráficos leves estavam ligados. Falta ver numa tela de verdade.
- **Outros suspeitos, sem mudança:** a entrada e a saída da Cidade Neon (x = 765 e 1005), onde o sol anda até 12 horas em 1,5 segundo e as seis imagens do céu trocam de uma vez, sem carregar antes; a qualidade automática do próprio Roblox, que também corta o que está longe; a neve, que nasce transparente a até 45 studs da câmera: quem corre a 54 por segundo passa por ela antes de ela aparecer inteira.

## O painel do dono (feito em 29/12/2026, publicado na versão 430 do lugar)

- **O pedido do dono:** "painel de adm e ter cargo de dono para mim smurfzada27" e "a gente conseguir mandar mensagem, banir o pessoal, dar vip".
- **Onde abre:** a plaquinha DONO na faixa do MENU, do lado do X. Só na tela da conta dele; o servidor confere cada pedido pelo número da conta, que mora só em `Game/Admin`.
- **O que faz:** recado para este servidor ou para todos (passa pelo filtro do Roblox; cortou uma palavra, não sai), VIP de presente, expulsar, banir (1 hora, 1 dia, 7 dias ou para sempre, com motivo pronto) e tirar o banimento; o registro das vinte últimas ações deste servidor; e a chave do selo DONO, que aparece no nome e no bate-papo.
- **O que não faz, de propósito:** dar dinheiro, item ou nível, mexer em save, levar gente de um lugar para outro e escrever motivo de banimento à mão.
- **O VIP de presente** mora na DataStore `AdmVip_v1`, fora do save, e soma ao comprado: quem comprou nunca perde. **Nunca mudar o nome dela.**
- **O banimento é o do Roblox** (`Players:BanAsync`): vale para o jogo inteiro e alcança as outras contas que o Roblox acha que são da mesma pessoa (o padrão dele). O dono e o dono do grupo nunca são banidos.
- **O que o Roblox exige de quem bane:** as regras do jogo escritas num lugar que todo mundo veja, e um jeito de a pessoa reclamar de um banimento errado. Falta o dono pôr na página do jogo ou do grupo.
- **Arquivos:** `Shared/AdminRules` (contas), `Game/Admin` (quem manda), `Game/NameTag` (o nome em cima da cabeça: DONO e VIP), `AdminPanel` e `AdminNote` (a tela). Conferência no Roblox, com o banimento, os avisos e a DataStore de mentira: `tools/smoke/adm_check.py`.
- **Não provado:** um banimento de verdade, o filtro de verdade, a entrega entre servidores e um celular de verdade.

## A versão 427 (29/12/2026, publicada às 01:51 UTC): console e o mapa que não surge do nada

- **Autorização:** o dono escreveu "pode postar" para o pacote do console, junto com o conserto do mapa.
- **Console:** soco no gatilho da direita, o desenho do botão do controle no MENU, margem para a TV que corta as beiradas e sem a janela do chat na TV.
- **Conferido:** 233 regras; 92 testes do construtor do mapa; na 427 escondida, 21 conferências sem falha: o controle (10 pontos), o jogo inteiro (302), as telas (171), a entrada (158), as armas (136), a casa (80), o carro-forte (41), a loja (43), a comunidade (43), a esteira (44), os tesouros (41), o robô (47), os veículos (32), o começo (31), os botões (33), as peças e as placas. A dos modelos falhou uma vez porque a peça de teste ficava a 460 studs, e no computador os gráficos leves agora vão até 500; com a peça mais longe, passou. No ar, 492 scripts iguais aos testados.
- **Não conferido:** console de verdade e controle de verdade (só um controle de mentira); se o que o dono via era isto.
- **Volta atrás:** 426 (68b4cb9).

## Sem os postes na frente das bases (29/12/2026)

- **O pedido do dono, com a foto do poste:** "tira isso aqui", "de todas as bases". Saíram os 21 postes de jardim do caminho das sete bases (`world.py`); o lugar deles fica livre e nada mais do gramado mudou. Os da praça ficam.

## Os quatro painéis de líderes (29/12/2026, publicado na versão 430 do lugar)

- **O pedido do dono, com as fotos dos dois gramados:** "coloca os paneis de lideres aqui bem grandes e bem feitos, atualizando a cada momento, quero um para os mais ricos, um para os ladroes da semana, um para tempo de jogo, e um para a quadrilha".
- **O lugar (`builder/ranking.py`):** de um lado da avenida, na frente das casinhas, OS MAIS RICOS (50,6; 64) e LADRÕES DA SEMANA (37,7; 86,3); do outro, ao lado da torre do relógio, QUADRILHAS DA SEMANA (50,6; -64) e TEMPO DE JOGO (37,7; -86,3). Mesmo tamanho (uns 22 x 21), mesma altura e mesmo giro (30 graus para a praça), um lado espelho do outro. Os dois pequenos da boca da avenida saíram, e ela ficou livre.
- **Nada na frente:** o enfeite do gramado entre eles e a praça saiu, com os três postes da praça que ficavam no caminho (30, 75 e 285 graus; de noite cada painel tem a luz dele) e um boneco de neve foi para 105 graus. O teste `test_nothing_stands_in_front_of_them` cobra.
- **O Ferro-Velho saiu da frente deles.** O dono já tinha pedido em 25/12: "o ferro velho tinha que ir mais pra tras ta tampando os rankings". O ônibus foi de (26; -48,5) para (-16,3; -73,75), no vão entre os caminhos das bases de 240 e 270 graus, sem girar. Do disco de nascer, do meio da praça e da volta toda do chafariz os QUATRO painéis aparecem inteiros (o pior ponto mostra 96% de um; antes, de onde se nasce se via 25% do de TEMPO). O teste `test_the_four_are_seen_whole_from_the_plaza` cobra. Só quem anda pelos caminhos de 210 e 240 graus, por trás do ônibus, perde um dos dois por uns passos.
- **Por que não mais perto da praça:** em z = -56 ele taparia, para quem corre na esteira da base de 240 graus, o chafariz e a árvore de Natal (`test_nothing_tall_between_the_stage_and_the_plaza`). Os 17 studs a mais deixam essa linha livre e viraram a entrada de pedra da loja. Sobra um stud e meio ou mais entre ele e cada caminho.
- **A vaga mudou junto (`PisoPraca2`).** O chão da vaga faz parte do piso da praça, e o `PisoPraca` é o da versão no ar: nunca atualizar por cima. Saiu um modelo novo, `PisoPraca2` (8.377 triângulos), com a vaga no lugar novo e o gramado fechado onde ela era. Enquanto ele não tem número aparece o antigo (`ModelNames`, BEFORE), com o chão da vaga no lugar errado: **enviar o `PisoPraca2` antes de publicar.**
- **O que mudou junto:** o banco e o poste de 255 graus saíram (ficavam na boca da vaga), o boneco de neve de lá foi para 225 graus, o Carnaval passa a ter cinco serpentinas, a área segura do balcão (`Config.Map.ShopBay`) são três lajes que seguem o caminho, e a seta até o Ferro-Velho chega pela frente dele, sem atravessar o ônibus nem ir até o chafariz para quem mora ao lado.
- **Um erro antigo que apareceu:** a cena "Novo na avenida" não passava para quem comprava a arma encostado no balcão, porque a conta só valia no círculo da praça. Agora vale na vaga também.
- **O que ele perde:** de onde se nasce, o ônibus está a 103 studs (eram 81) e o chafariz cobre a metade direita dele; o nome e a porta aparecem. Com a árvore de Natal (até 6 de janeiro) ou o trio do Carnaval no meio da praça, quem está bem no centro do disco precisa dar uns passos para o lado para vê-lo.
- **Decisão LD1: LADRÕES DA SEMANA conta roubos entregues,** não dinheiro: caixa, vitrine, golpe grande e invasão valem um cada, então o novato disputa com o rico. O campo é `Week.Heists`, no save, e zera com a semana. O painel antigo do dinheiro ganho na semana (`RicosSemana_v1_`) não é mais gravado nem lido.
- **Decisão LD2: ao vivo sem gastar DataStore.** De 5 em 5 segundos (`LiveEvery`) o servidor junta a última leitura com o que ele já sabe de quem está nele e publica só o painel que mudou no que se lê. Os outros servidores aparecem na leitura: de 60 em 60 s, ou 120 com até duas pessoas; a gravação é de 60 em 60 s; o placar das quadrilhas, de 75 em 75 s.
- **A conta dos limites do Roblox** (documentação oficial, 29/12; `ranking_spec` cobra de 1 a 7 pessoas): ler lista, 5 + 2 x pessoas por minuto em cada servidor e 300 + 2 x pessoas no jogo inteiro. Usamos de 2,3 a 3,8 por minuto (um pouco mais nos primeiros 15 minutos da semana). Gravar, 30 + 5 x pessoas: usamos 4 por pessoa.
- **Decisão LD3: só avisa quem passou alguém.** O aviso de que entrou no Top 10 só sai com a lista cheia, e uma vez por pessoa em cada servidor: com os placares novos vazios, todo mundo entraria neles no mesmo minuto.
- **Decisão LD4: a linha VOCÊ** diz o valor da pessoa e quanto falta para o Top 10; dentro dele, quanto falta para o lugar de cima.
- **Peso, medido no servidor do Roblox com sete pessoas de mentira:** a volta ao vivo leva 0,08 ms, uma novidade na tela 0,03 ms, as listas todas juntas têm 1,8 KB, e montar um painel, 4 ms, uma vez. Cada modelo tem até 3.500 triângulos.
- **Modelos novos (`art/blender/Lideres.py`), no Roblox desde 29/12:** `PainelRicos`, `PainelLadroes`, `PainelTempo` e `PainelQuadrilha`. Com 0, aparece a versão redonda em peças. O `PainelRanking` continua no Roblox por causa da versão no ar: nunca atualizar por cima.
- **Nunca mudar depois de publicar:** `LadroesSemana_v1_<semana>`, `TempoDeJogo_v1` e o campo `Week.Heists`.
- **Não conferido:** jogador de verdade, celular de verdade, o retrato das contas nas telas e o Top 10 com os placares cheios de verdade.

## A LOJA NOVA: o 4x, as malas de dinheiro e dar de presente (feito em 29/12/2026, publicado na versão 430 do lugar)

- **O pedido do dono:** "quando comprar os 2x vai dobrando o cara comprou 2x vai pra 4x", "ter como enviar como presente todos os compraveis na loja para outra pessoa" e "tambem pacotes de dinheiro". Os preços são os que ele aprovou.
- **Ligada em 29/12:** os 28 itens (2 passes e 26 produtos) foram criados no Roblox e postos à venda no dia da publicação, com os preços do dono. A loja mostra quem tem número em `Config.Store.Items` e não confere se o item está à venda: quem tirar um item de venda no Roblox tira também o número daqui.
- **O 4x** é o total: quem tem o 2x e o 4x ganha 4 vezes, não 8. É uma cartela só: 2x, depois 4x, depois É SEU. O 8x não existe, de propósito. O teto do `Config.Bonus` subiu de 10 para 14 para não cortar quem tem o 4x, o VIP, a festa, três amigos e a comunidade ao mesmo tempo.
- **As malas** pagam 20 min, 1h30, 4 h e 10 h do que a máquina da pessoa rende por minuto, com os passes dela e sem a festa. Abaixo do nível 3 da base vale o nível 3. O valor da cartela fica guardado quando a compra abre: ela nunca recebe menos. Entra só na carteira: nada de coroa, ladrões da semana, missões ou álbum. **Conta para o painel dos mais ricos**, que soma carteira e cofre. Uma mala de 10 h paga de 1,5 a 4 níveis entre o 10 e o 20 e menos de 1 perto do 30.
- **O presente:** cada item tem um produto só para isso (`Gift_<item>`), do mesmo preço. O servidor confere quem recebe antes de cobrar. A compra passa por três gravações, nesta ordem: o save de quem paga, o de quem recebe, e de novo o de quem paga (`Game/StoreGifts`). Se o servidor cair no meio, sai um presente só. Se a pessoa saiu, o presente fica guardado na LOJA.
- **O que se ganha de presente fica no save** (`Store.Got`), porque o Roblox não sabe dele. Se o Roblox devolver o dinheiro a quem pagou, o presente continua com quem recebeu: o jogo não fica sabendo. O passe comprado continua fora do save.
- **Os desenhos** `dinheiro_maco`, `dinheiro_mala` e `dinheiro_caminhao` foram enviados em 29/12.
- **Não provado:** uma compra de verdade e um celular de verdade.

## Os andares por dentro da base (feito em 29/12/2026, publicado na versão 430 do lugar)

- **O pedido do dono:** "pode ter andares pra pessoa roubar tambem", "por dentro dela [tudo cresce junto]", "o jogo nao pode ser facil de zerar", "nao quero deixar poluido".
- **O que é:** da Pedra (nível 4) em diante a base tem, por dentro, um andar por minério em cima do salão, com um elevador na parede da esquerda. No meio de cada andar, um monte daquele minério que enche em 2 horas, também com o dono fora, até um cheio.
- **O dono recolhe.** Os sete cheios dão 448 segundos da máquina dele. Quem só tem a máquina e recolhe tudo na hora faz o caminho do nível 1 ao 30 em 4% menos tempo; quem também rouba, em 2% (o teto combinado é 5%; a conta está no `floors_spec`).
- **O ladrão leva um** num malote na cor do minério, na escala dele: 2,5 vezes o caixa da loja grande da zona mais alta que ele já roubou, vezes 1,0 (Pedra) a 2,2 (Diamante), com o teto de 240 segundos da máquina dele: a metade do que um cofre cheio paga.
- **Decisão A1: um malote por ladrão em cada abertura da porta, do cofre OU de um andar.** É a regra que o cofre já tinha; e no máximo dois andares por abertura. Roubar um andar também dá à vítima os 3 minutos de proteção.
- **Decisão A2: a porta fechou com o ladrão lá em cima, ele vai para a rua SEM o malote.** No salão, quem ainda está dentro sai com ele, como sempre. Lá em cima não: senão bastava esperar a porta fechar para não passar pelo segurança.
- **Decisão A3: o segurança fica no salão.** Ele não persegue quem está num andar: o ladrão passa por ele na ida e na volta.
- **Decisão A4: a casa de um vizinho que está fora do jogo não tem andares** (os vizinhos estão desligados; a ficha deles não diz quanto há em cada um).
- **As salas de agora são de peças simples.** O modelo bonito de cada uma é o `AndarDentro2` a `AndarDentro8`: o contrato (origem, medidas, pedestal, elevador, luzes) está no alto do `Shared/FloorLayout`. Chegou o modelo, a tela usa ele sozinha.
- **O interruptor:** `On` no `Shared/FloorBook`. Desligado, o jogo é o de antes, e o save de quem já tinha andares fica como está.
- **Arquivos:** `Shared/FloorBook` (números), `FloorLayout` (medidas), `FloorRules` (contas), `FloorRooms` (as peças); `Game/Floors` (quem manda), com o elevador no `Game/Home` e o roubo no `Game/Invasion`; `Floors`, `FloorLift`, `FloorPile`, `FloorPanel` e `FloorRide` (a tela).
- **Não provado:** ninguém jogou isto. A porta correndo, a viagem, a câmera, o som e o peso num celular de verdade só se veem no jogo.

## O PACOTE DOS 30 NÍVEIS NO AR (29/12/2026, versão 430 do lugar; volta atrás: 427)

- **O que entrou:** a base de 30 níveis (só o prédio, com as sete portarias), os andares por dentro, as dez armas com oito minérios, a velocidade mínima por zona, o começo novo, os quatro painéis de líderes com o Ferro-Velho no lugar novo, a loja nova, o painel do dono, os tesouros dentro do muro, ninguém entra por cima do muro, o lembrete de favoritar e o de roubar a base dos outros, e a rua sem os postes na frente das bases.
- **Enviados ao Roblox:** 136 modelos e 5 imagens, todos com nome novo: nenhum asset da versão 427 mudou.
- **Conferido antes de publicar:** 249 regras, 148 arquivos de pytest e as conferências principais no servidor do Roblox com os modelos de verdade. Depois de publicar, o código do jogo no ar saiu igual ao testado (521 scripts).
- **Voltar para a 427:** o save não se perde (a versão antiga guarda os campos que não conhece), mas quem passou do nível 10 fica sem muro e sem portão enquanto a antiga estiver no ar, e o 4x e os presentes não valem lá. O recibo dos produtos novos espera a versão nova voltar.
- **Reiniciar todos os servidores ao publicar ou voltar:** um servidor antigo recalcularia o muro de quem comprou na versão nova.
- **Nunca mudar daqui em diante:** a ordem e o `From` de `LevelBook.Ores`, os campos `Levels`, `Floors`, `Club.Faved`, `Club.Star`, `Store.Got` e `Week.Heists`, e as DataStores `AdmVip_v1`, `LadroesSemana_v1_*` e `TempoDeJogo_v1`.
- **Antes de religar os vizinhos ou a ficha limpa:** a casa de um vizinho fora do jogo é tratada como nível 1 (`Home.stuckIn`), e `Fence = 0` pode deixar o portão sem abrir.
- **Não provado:** jogador de verdade, celular de verdade, console de verdade e uma compra de verdade.

## O nome acima da cabeça e o muro que ninguém pula (feito em 29/12/2026, publicado na versão 432 do lugar)

- **O pedido do dono, com foto:** "o nome da pessoa + cargo (vip, dono...) ficam por dentro da cabeça não acima da cabeça, mesmo se fosse acima a coroa iria atrapalhar"; "todos os tipos de muros não podem ser aceito a pessoa pular por cima do muro simplesmente pulando ou fazendo escadinha em algum amigo".
- **Por que o nome caía:** o Roblox troca a cabeça do boneco quando o visual acaba de carregar. A etiqueta ficava presa na cabeça velha e descia para o meio do corpo. Além disso o meio dela é que ficava na altura, e o tamanho era em pontos: de perto, metade entrava na cabeça.
- **Como é agora:** todo mundo tem a mesma etiqueta (DONO dourado, VIP roxo, e só o nome para os outros). O pé dela encosta no topo do que houver na cabeça: cabelo, chapéu, fantasia da loja ou a coroa da avenida. De longe ela encolhe até um terço, para os nomes não virarem um monte. Quem só tem o nome não vê o próprio, como no Roblox.
- **Arquivos do nome:** `Shared/HeadTop` (o topo da cabeça, usado também pela coroa), `Game/NameTag` (faz a etiqueta), `NameLift` (cada tela a põe por cima da coroa, que só existe na tela). Os números estão em `AdminRules.Numbers.Tag`.
- **O muro:** o erro era da versão 430: na tela do dono da base a parede invisível de cima do muro sumia na frente, para o toque dele chegar na placa da esteira, e ele pulava o próprio muro. A parede agora vale para todos, vai até 80 studs (o trampolim joga a 33) e a placa aceita o toque por trás dela (`BaseSign`).
- **Quem passa:** só o dono e quem já está dentro, e só pelo vão do portão. Ninguém sobe em cima de ninguém.
- **Provado:** `muro_check.py` no servidor do Roblox (404.712 tentativas nos 30 níveis e nos 7 terrenos, nenhuma passou), `adm_check.py` (38 de 38), e as regras `muro_spec`, `nome_spec` e `placa_toque_spec`.
- **Não provado:** um jogador de verdade pulando, e o toque na placa num celular de verdade.

## O PRIMEIRO ROUBO COM UM TOQUE (29/12/2026, publicado na versão 432 do lugar)

- **O buraco, medido na versão 430** (29/12, das 9h às 16h UTC, gente nova, de "chegou na Pastelaria" a "roubou"): celular 121 para 85 (70%), tablet 52 para 38 (73%), console 23 para 21, computador 12 para 11.
- **O que havia de errado no toque, provado no código do jogo:** um toque curto, ou sete seguidos, não roubava nada e não dizia nada; o botão tinha 48 pontos, com o desenho de uma mão tocando e a palavra ASSALTAR; e, com o celular deitado, ficava no alto da tela, embaixo da pílula, longe dos dedões. Que é isso que faz a pessoa sair é o mais provável, e não uma prova: ninguém viu alguém jogando.
- **Decisão T1: no caixa do primeiro roubo da vida, um toque basta** (`StartRules.FirstRob`). O botão enche sozinho enquanto a pessoa estiver perto. O tempo (3 s), a distância e o pagamento são os mesmos, e quem manda é o servidor. Segurar também vale, e tocar de novo não recomeça.
- **Decisão T2: ele ensina a segurar.** No toque, esse botão tem 80 pontos, fica ao alcance do dedão (fora do analógico e do pulo), diz SEGURE! e uma mão mostra como se faz. Dali em diante o botão é o de sempre, no lugar de sempre.
- **Decisão T3: nos outros lugares segurar continua sendo segurar.** Quem só dá um toque lê SEGURE! no próprio botão por 1,6 s.
- **A medida nova:** o evento `primeiro_roubo` (`Config.Analytics.FirstRob`): 1 viu o botão, 2 apertou, 3 soltou antes (e quanto segurou), 4 roubou, com o aparelho. O funil do começo não mudou.
- **Cuidado ao ler o funil:** o passo 3 ("Chegou na Pastelaria") conta quando o boneco nasce atrás da abertura, uns 5 segundos antes de o botão aparecer. Quem sai nesses segundos entra na conta de quem não roubou. O "1 viu o botao" do evento novo não tem esse erro.
- **Não provado:** um dedo num celular de verdade.

## O turbo do começo agora começa no roubo (29/12/2026, publicado na versão 432 do lugar)

- **O que mudou:** quem é novo anda no passo de sempre (80 km/h na tela) até roubar o primeiro caixa. O turbo de 147 km/h liga no roubo e dura até a primeira entrega.
- **Por quê:** a pessoa nasce ao lado do caixa, a 1,3 stud da beirada do alcance do botão. Com o turbo ligado, um esbarrão no analógico já a levava para longe, e o roubo parava.
- **Arquivos:** `StartRules.Speed` e `Game/Newcomer`. Regra: `start_spec`; no servidor do Roblox, `comeco_check.py` (35 de 35).

## A economia revisada (29/12/2026, publicado na versão 432 do lugar)

- **O pedido do dono:** "verifique o jogo veja se tem algum bug ou melhorias que podemos fazer na economia, velocidade, força dos objetos"; "tudo vai ter que acompanhar a economia".
- **Os preços de loja acompanham a base.** Pistões, decodificador, fumaça, banana, skate, fôlego, cachorro, segurança e túnel tinham preço fixo e viravam troco do nível 11 em diante. Até o nível 10 nada muda. Dali em diante custam os mesmos minutos da máquina que no 10 (`LevelRules.Price`). Quem cobra e quem mostra perguntam na mesma conta (`PurchaseRules.Price`, `TunnelRules.Price`). Quem já comprou fica com tudo.
- **Efeito na conta do caminho inteiro (simulação):** quem só sobe a base chega ao 30 nas mesmas 79 horas; quem compra tudo passa de 88 para 93.
- **Roubar vale mais que esperar do nível 3 ao 7.** Do 4 ao 7 a máquina rendia de duas a cinco vezes o caixa da melhor loja ao alcance. Quiosque de 300 para 900, Posto de 1.500 para 3.500, as lojinhas na mesma proporção (495 e 1.900) e o Museu de 1.100 para 2.600. Na simulação o nível 10 chega de 5 a 7 minutos antes e o 30 não muda.
- **Regras:** `precos_spec` (preço mostrado = preço cobrado, em minutos) e `caixas_spec` (o caixa rende pelo menos metade da máquina).
- **Ideias que ficaram para o dono:** uma compra nova por minério do nível 15 em diante (quem já tem os guardas e o túnel só tem a base e as armas para comprar) e a proteção de quem levanta do chão, de 2 para 4 segundos.
- **Não provado:** os números vêm de simulação, não de gente jogando.

## O aviso do roubo, calmo e bem feito (29/12/2026, publicado na versão 432 do lugar)

- **O pedido do dono:** "quando esta roubando aparece o negocio de assalto esta com muita cara de ia e tambem muito grande poderia ser mais tranquilo sabe?". Depois de ver uma faixa lisa: "nao um negocio mais feito", "bem mais bonito sabe". E, com a etiqueta pronta: "mas pode aparecer o assalto ali tambem ne".
- **O que saiu:** o estouro de quadrinho com ASSALTO! torto no meio da tela e a tremida.
- **O que entrou (`LootTag`):** o saco de dinheiro com uma etiqueta de couro costurada, em 3D (`toy_ficha`), amarrada nele por um cordão. Na chapinha vermelha, ASSALTO!; na janela de papel, a foto da loja, o nome dela e o dinheiro contando até o valor. A etiqueta balança uma vez, o saco dá uma enchidinha, e tudo some subindo. Com "menos movimento" ligado, nada balança. O ESCAPOU! da fuga usa a mesma peça.
- **Continuam com o estouro:** as festas (chuva de dinheiro, esteira nova, fuga da cadeia, senha) e as palavras curtas do bote do policial.
- **Medidas:** `Config.UI.LootTag`, iguais às da `FICHA` em `art/telas3d/pecas.py`. **Regra:** `loottag_spec` (três telas, duas línguas, todas as lojas abertas).
- **Enviada ao Roblox:** 1 imagem, `toy_ficha`, com nome novo.

## OS CONSERTOS DE 29/12 NO AR (versão 432 do lugar; volta atrás: 430)

- **O que entrou:** o nome acima da coroa, o muro que ninguém pula, o primeiro roubo com um toque, o turbo que começa no roubo, as armas conferidas, a economia revisada e a etiqueta do roubo.
- **Regra nova para quem joga:** quem acabou de entrar não apanha nem bate em outro jogador até a primeira entrega.
- **Conferido antes de publicar:** 258 regras, 148 arquivos de pytest e 96 conferências no servidor do Roblox. Falhas aceitas: o pombo atravessa uma divisória em um ponto da Pastelaria (já era assim na 430) e, uma vez em duas, um policial levou 45 segundos para sair da Casa de Câmbio (o jogo o leva de volta ao posto sozinho). Depois de publicar, o código no ar saiu igual ao testado (525 scripts) e os servidores foram reiniciados.
- **Voltar para a 430:** nenhum campo do save mudou; é só publicar a antiga e reiniciar os servidores.
- **Não provado:** jogador de verdade, celular de verdade e console de verdade.

## A entrega premiada: mão quente, entrega marcada e o primeiro roubo do dia (29/12/2026, publicado na versão 433 do lugar)

- **O pedido do dono:** motivos para a pessoa se animar do começo ao fim e voltar no dia seguinte. Das ideias, estas três ele aprovou. Nada se vende e nada se sorteia. Números em `Shared/HaulBook`, contas em `Shared/HaulRules`, quem manda é o `Game/Haul`.
- **Mão quente.** Cada entrega seguida paga 10% a mais, até 50% no sexto saco. São cinco sacos com fogo; depois o fogo descansa e volta no dia seguinte ou depois de 1 hora de jogo. Sem esse descanso o caminho até o 30 encurtaria de 6% a 15%. Zera se a polícia levar, se o saco cair (nocaute, morrer, resetar) ou se a pessoa sair. Cada 5 minutos sem entregar baixam um degrau, sem relógio na tela. No meio da lição ele não acende.
- **Entrega marcada.** 5ª (10 peças), 10ª (decodificador raro), 25ª (3 biscoitos de ouro), 50ª (decodificador épico), 75ª (25 peças), 100ª (arma rara), depois 150, 200, 300, 400, 500, 600, 750 e 1.000, e uma a cada 250 para sempre. Aparece antes no bilhete do próximo prêmio (faltando até 20) e no cartão da entrega (faltando até 3). Conta toda entrega, como o `Stats.Delivered` já contava.
- **Decisão H1: quem já jogava recebe só a próxima.** Na entrada, as marcas que ficaram para trás são dadas como passadas (`HaulRules.Seal`). Quem tem 137 entregas vai para a de número 150.
- **Primeiro roubo do dia em dobro.** O dia é o das missões (Brasília). Começa no segundo dia de jogo da pessoa. O bilhete do próximo prêmio avisa, e o aviso do roubo ganha um selo 2x. Se ela perder o saco, o dobro fica para o próximo.
- **O que não entra:** a casa do vizinho, os tesouros, o Banco Cofrão, o Museu e a sobra da fuga da cadeia.
- **Decisão H2: a ordem da conta.** Primeiro o que o malote já pagaria (passes, amigos, coroa e o 2x ou 4x comprado, com o teto deles, mais o álbum). Sobre esse valor, a mão quente e o dobro somam, e nunca um em cima do outro. O pior caso é 2,5 vezes (`haul_spec`).
- **Efeito na economia (simulação, 1 hora por dia):** o nível 30 chega 3,0% antes para quem é preso 3 vezes em 10 e 2,4% para quem quase nunca é. O 10 e o 20 chegam de 4,3% a 4,6% antes. Comprando tudo, 3,2% e 2,5%. Com meia hora por dia, 5,5% e 4,6%.
- **Na tela:** só nos lugares que já existiam. O fogo no saco (`HotBag`, dentro do `BagLife`) tem de uma a cinco chamas, sem brilho e sem luz, e todos veem; com gráficos leves é uma só, e com "menos movimento" ele fica parado.
- **Provado:** `haul_spec`, `haul_tela_spec` (três telas, duas línguas, com e sem os desenhos), e no servidor do Roblox `entregas_check.py` (20 de 20) e `malote_check.py` (50 de 50).
- **Enviados ao Roblox:** o modelo `FogoSaco` e as imagens `toy_chama` e `toy_dobro`, com nome novo. Se um não carregar, o jogo usa ovinhos de cor, a plaquinha sem chama e um selo feito de peças da tela.
- **Não provado:** gente jogando (os números vêm de simulação) e um celular de verdade.

## O próximo andar à vista (29/12/2026, publicado na versão 433 do lugar)

- **O pedido do dono:** uma lista de coisas para a criança querer continuar jogando e voltar no dia seguinte. Esta é a primeira das cinco que ele aprovou: olhar para casa e ver quanto falta.
- **O que faz:** no alto de cada base com dono há a obra do próximo nível, um andaime de brinquedo. Ela enche uma fileira de tijolos a cada sexto do preço, com o material do nível que vem. Todo mundo vê. Com o dinheiro inteiro na carteira, a sexta fileira entra e a obra ganha a fita de inauguração com o laço e duas bandeirinhas. Ao melhorar a base, a festa de sempre tira a obra junto com o telhado antigo, e a do nível seguinte aparece quando a festa acaba.
- **De perto, só para o dono:** um palete de tijolos do lado da porta mostra a mesma etapa, porque do quintal não se vê o alto de um prédio. Cheio, ele vira um presente de laço. Não há tela nem texto novo: o botão MELHORAR e o bilhete do próximo prêmio já mostram o número.
- **Decisão O1: o servidor publica só a etapa** (`NextFloor`, de 0 a 6, no terreno), junto do `Flow` e do `BaseLevel`, no laço de 1 segundo que já existia. Nada do dinheiro de ninguém. A conta é a do preço que o botão cobra (`LevelRules.Next`).
- **Decisão O2: não há obra** no nível 30, em terreno vago nem na casa de quem está fora do jogo (a ficha dele não tem carteira, de propósito).
- **Decisão O3: gastou, a fileira só se apaga.** Sem som, sem aviso, nada que pareça castigo. A que entra cai, dá um pulinho e faz um toque baixo, só para o dono.
- **Decisão O4: a coroa da avenida sobe um pouco em cima da obra** (`ScaffoldRules.Crown`, menos de 9 studs), para a parede pronta não a tapar de quem está no meio da praça. De muito perto, a parede cobre a borda de baixo dela.
- **As cores:** o tijolo é o tom claro do minério que vem, para se destacar do andar de baixo. A fita é vermelha, e creme no Ferro e no Rubi. Os canos são amarelos, e azuis no Ouro.
- **O peso:** 2.454 triângulos o andaime, 1.156 cada fileira, 854 a fita e 2.372 o palete. Uma base pronta tem perto de 10 mil, e o palete só existe na tela do dono. Parada, a obra não gasta quadro nenhum. A mais de 620 studs ela não existe (320 nos gráficos leves, que também tiram o guincho e as juntas).
- **Arquivos:** `Shared/ScaffoldRules` (as contas), `Shared/ScaffoldLook` (a obra em peças simples, enquanto os modelos não têm ID), `ScaffoldFX` (a tela) e `art/blender/Andaime.py`. Fora deles: três linhas no `Plots`, o segundo da festa no `BaseUp.Stage` e a altura da coroa no `CrownFX`.
- **Regras:** `obra_spec` (os 30 níveis: a etapa, o lugar, a coroa, as peças do tamanho do modelo) e `obra_tela_spec` (a tela de verdade num mundo de mentira). No servidor do Roblox: `obra_check.py`. As fotos: `tools/preview/andaime.py`.
- **Enviados ao Roblox:** `AndaimeBase`, `AndaimeFileira`, `AndaimeLaco` e `AndaimePalete`, com nome novo. Se um não carregar, o jogo usa as peças simples.
- **Não provado:** os modelos do Blender dentro do Roblox (só as peças simples rodaram lá), o som, e gente jogando.

## BOA NOITE, LADRÃO (29/12/2026, publicado na versão 433 do lugar)

- **A ideia, aprovada pelo dono:** na hora de sair, "o boneco dorme em cima do dinheiro, vê o que ganhou no dia e as 3 coisas que vão estar prontas amanhã". O cofre da noite, as malas trancadas e a senha do dia já existiam, cada um num canto.
- **Onde fica:** a plaquinha BOA NOITE na faixa do MENU, com a lua de máscara e touca. Com malote na mão, em fuga, na cela, na corrida, na lição ou na casa dos outros, ela não abre e uma linha diz por quê.
- **A cena (uns 10 segundos, com PULAR):** no salão da casa a noite cai; o ladrão da pessoa, com a roupa dela, de touca listrada e tapa-olho, se espreguiça, cai para trás num monte de dinheiro e ronca baixinho, com uma nota subindo a cada respirada. O travesseiro é o saco. O monte tem quatro tamanhos, na medida do dia: 10, 45 e 150 minutos do que a base rende. Com "menos movimento" não tem cena: o quarto parado e o cartão.
- **O cartão:** HOJE (roubos entregues, dinheiro ganho e o prédio, com quantos níveis subiu) e AMANHÃ (no máximo três: a mala que abre primeiro, o cofre da noite depois de 8 horas, a senha do dia; se faltar, o presente do dia seguinte). Nenhuma contagem correndo. "Tudo guardado. Pode fechar o jogo. Até amanhã!" fica no lugar do botão de sair, que o Roblox não deixa o jogo ter.
- **Não paga nada, de propósito:** o prêmio é ver o amanhã. E não protege ninguém: o boneco de verdade fica parado onde estava, e perseguição, briga, invasão ou dano tiram a cena e o cartão da frente na hora.
- **O convite:** um cartãozinho no canto, uma vez por dia, na primeira chegada em casa depois de 25 minutos jogados naquele dia, com a tela livre e um minuto depois de qualquer outro cartãozinho.
- **O campo novo do save, `Today`:** só lembra quanto valiam os contadores que já existiam (`Stats.Delivered` e `Week.Earned`) quando o dia de Brasília começou. Nada foi somado em dobro nem mudou na entrega.
- **"O 1º roubo vale o dobro" está ligado** (`BedtimeBook.Double = true`) desde a junção com a entrega premiada, que é quem paga o dobro. Desligou o dobro lá, desligue aqui: seria promessa falsa.
- **Analytics:** `boa_noite` (`viu`, com os roubos do dia; `voltou`, com quantos dias depois) e `boa_noite_convite`. Sem nome nem dado de ninguém.
- **Arquivos:** `Shared/BedtimeBook` (números), `BedtimeRules` (contas), `BedtimeActs` (a cena em contas); `Game/Bedtime`; `Bedtime`, `BedtimeScene` e `BedtimeCard` na tela; `art/blender/BoaNoite.py`. Prévia: `tools/preview/boanoite.py`.
- **Regras:** `boanoite_spec`, `boanoite_tela_spec`, `test_boanoite_modelo.py`; no servidor do Roblox, `boanoite_check.py` (nele, o cofre da noite pagou exatamente o que o cartão prometeu, em três casas).
- **Enviados ao Roblox:** `CamaGrana`, `CobertaLadrao`, `ToucaDormir`, `TapaOlho` e a imagem `toy_boanoite`, com nome novo. Se um não carregar, o jogo usa peças simples e a lua do amanhã.
- **Não provado:** gente de verdade usando, o som, um celular e um console de verdade, e um avatar com cabelo muito grande (a touca alarga até um terço).

## AS CINCO NOVIDADES NO AR (29/12/2026, versão 433 do lugar; volta atrás: 432)

- **O que entrou:** o próximo andar à vista, a mão quente, a entrega marcada, o primeiro roubo do dia em dobro e o boa noite, ladrão. O dono tirou da lista o carro-forte quebrado: não fazer.
- **Enviados ao Roblox:** 9 modelos e 3 imagens, todos com nome novo.
- **Conferido antes de publicar:** 264 regras, 149 arquivos de pytest e 99 conferências no servidor do Roblox, as das peças novas com os modelos de verdade. Falha aceita: o pombo atravessa uma divisória em um ponto da Pastelaria (já era assim). Depois de publicar, o código no ar saiu igual ao testado (541 scripts) e os servidores foram reiniciados.
- **Voltar para a 432:** o save guarda os campos novos (`Haul`, `Today`) sem perder nada; a versão antiga só não os usa.
- **Nunca mudar daqui em diante:** os números já passados da lista de marcas do `HaulBook` e os campos `Haul` e `Today`.
- **Não provado:** jogador de verdade, celular de verdade e console de verdade.

## O MINUTO DEPOIS DA PRIMEIRA ENTREGA (30/12/2026, publicado na versão 434 do lugar; volta atrás: 433)

Por que: muita gente nova roubava, ou até entregava, e parava ali. Olhando a tela dela, passo a passo, havia três causas.

- **A câmera voltava para o lugar errado.** Quando a cena do primeiro roubo acabava, ela olhava para o caixa vazio; o texto dizia "Siga as notas até a base!" e as notas estavam nas
  costas dela. Depois da festa da base, a mesma coisa: ela olhava para a casa, e a seta ia para a praça. Agora a cena da lição devolve a câmera (e o corpo) virada para o caminho
  (`Cutscenes.Toward`, `lead` no `Cutscenes.Film`, `RouteRules.Look`, `Config.Route.Eye`). Fora de uma cena, se o próximo lugar ficou fora da vista e ela está parada, vira uma vez
  (`Cutscenes.Face`, chamado pelo `TutorialUI`). Nunca com ela andando, nunca depois da lição, nunca dentro de casa.
- **Faltava dinheiro para a primeira arma.** O Chinelo passou de $150 para $100, que é o que a primeira entrega dá: 60 do caixa e 40 das notas. As notas que ficaram no chão também
  são pagas nessa entrega (`Newcomer.Rest`, uma vez por save), para ninguém ficar com $98.
- **A loja não dizia onde tocar, nem o que vinha depois.** Uma seta do lado do botão de comprar (do lado em que há lugar na tela), a loja fecha sozinha `Config.Tutorial.ShopClose` s
  depois da compra da lição (se a pessoa não foi olhar outra peça), e a câmera vira para o próximo golpe, que a rota já marcava.

O que se mede: o evento `depois_da_entrega` (`Config.Analytics.Later`, `Analytics.Later`), só gente nova e só na visita da primeira entrega: chegou em casa (segundos desde o roubo),
comprou a arma, roubou de novo e entregou de novo (segundos desde a entrega). O funil do painel não muda.

Provas: `depois_entrega_spec`, `route_spec`, `start_spec`, `startguide_spec`; ao vivo, `ferro_check` (a câmera, o corpo e a loja) e `guia_check` (a seta e a vez de virar). Não provado: com
uma pessoa de verdade, no celular dela. O preço dos outros degraus do Chinelo não muda (`Worth`).

**No ar desde 30/12 19:35 UTC** (o dono apertou "Publicar o conserto"): nenhum arquivo novo enviado ao Roblox, servidores reiniciados. Na versão escondida, antes de abrir: começo 35, guia 20,
Ferro-Velho 62 e o jogo inteiro 310, sem falha. Voltar para a 433 não perde nada do save: não há campo novo.

## A ENTRADA MAIS CURTA E MAIS LEVE (30/12/2026, publicada na versão 436 do lugar)

Por que: muita gente nova saía antes de começar a jogar. O filme da abertura (17 s) era só uma parte da espera; a maior era o aparelho recebendo o jogo inteiro antes de mostrar qualquer coisa.

- **O filme passou de 17 para 9 s** (`Config.Opening.Shots`): o voo por baixo do letreiro, o pulo na porta da joalheria, a casca de banana que roda a viatura, e o caixa da Pastelaria,
  em que a câmera vira a do jogo. Saíram a perseguição, o helicóptero e o bueiro. A música é a mesma, tocada a partir de `Theme.From`: a pancada da banda cai no pulo e o contrabaixo
  volta no caixa (`art/sons/entrada.py`). O PULAR continua. O boneco nasce no começo da cena, escondido atrás dela, e não no fim: ninguém espera por ele no caixa.
- **O aparelho baixa menos antes de jogar.** Todos os modelos do Blender iam para o `ReplicatedStorage`, e o cenário ia duas vezes (o modelo e a cópia no mapa). Agora:
  - o cenário (`ModelNames.Scenery`: casas, prédios, fachadas, letreiros, salas, muros, postes, arcos...) fica só no servidor, que é quem o põe no mapa;
  - o que a tela só usa mais tarde (`ModelNames.Late`: a casa dos outros níveis, cachorros, presentes, veículos, armas raras, minijogos...) chega com a pessoa já jogando, em caixas
    pequenas, uma por vez (`Game/ModelFeed` e o `ModelFeed` da tela). Se o caminho falhar para alguém, tudo volta a ir para todos, como era;
  - quem procura um modelo usa o `ModelStore.Find`: na tela, o que já chegou; no servidor, qualquer um. O salão, a bancada do Zé Gazua e o buraco do Doutor Tatu, que ficam guardados
    montados, são refeitos quando o modelo deles chega.
  - Medido no servidor do Roblox (`carga_check`): o mapa e os modelos somavam 16,9 MB e passaram a 10,0; as peças guardadas, de 10.894 para 2.947.
- **Decisão CG1: modelo novo que só o servidor põe no mapa entra numa turma do `SCENERY`** (a primeira palavra do nome). O `modelos_depois_spec` falha se uma tela pedir um deles.
- **Decisão CG2: ao guardar uma coisa montada com um modelo que pode chegar depois, guarde também o `ModelStore.Stock()`** e refaça se ele mudou.

- **Decisão CG3: nascer não é jogar.** O boneco de quem é novo nasce no primeiro segundo do filme, dentro da zona da Pastelaria, e a lição anda na mesma hora. Por isso quem diz que a
  pessoa saiu da abertura é a tela (`Remotes.FirstRob("Over")`, no `leave` do título): só então o funil passa do "1 Entrou no jogo", os tempos do primeiro roubo começam a contar e,
  2 s depois de o boneco aparecer, os modelos que faltam começam a chegar. Se o aviso se perder, roubar o caixa vale por ele.
- **Decisão CG4: caixa que não chegou inteira vai de novo** (duas vezes por modelo), e um aparelho que não responde não muda o jogo dos outros: só se nenhuma caixa voltou naquele
  servidor é que tudo vai para todos.
- O miolo do Banco (`CofraoSala`, `CofraoRelogio`, `CofraoMontanha`) continua em blocos no mapa até o golpe, como antes: ninguém o baixa na entrada.

O que se mede: o evento `tempo_de_entrada` (`Config.Analytics.Entry`), em segundos desde que a pessoa entrou no servidor (o `Main` anota antes de ligar os sistemas): o jogo carregou, o
filme começou, pulou o filme, acabou o filme, viu o botão do caixa; e em quanto tempo o resto dos modelos chegou.

Provas: `abertura_spec`, `modelos_depois_spec`, `saiu_da_abertura_spec`, `test_entrada*`; ao vivo, `entrada_check` e `carga_check`. Não provado: quanto a espera encurta num celular de verdade.

## A VIDA SOBE COM A BASE (30/12/2026, publicada na versão 436 do lugar)

O dono pediu: "a vida tambem deveria aumentar mais tambem". Ela (o fôlego) ia de 100 a 200 em cinco treinos baratos e parava ali, no começo do jogo; as armas e a polícia seguiam subindo.

| | começo | nível 5 (2 treinos) | nível 10 | nível 20 | nível 30 |
|---|---|---|---|---|---|
| Vida | 100 (igual) | 180 (era 140) | 290 (era 200) | 390 (era 200) | 490 (era 200) |
| Cassetadas da polícia da última zona | 3 (igual) | 5 (eram 4) | 6 (eram 5) | 7 (eram 5) | 8 (eram 5) |
| Tacos de alumínio de outra pessoa | 2 (igual) | 4 (eram 3) | 6 (eram 4) | 8 (eram 4) | 10 (eram 4) |

- **Decisão VI1: +10 de vida por nível da base, de graça** (`Config.Upgrades.Stamina.Level`; `Formulas.MaxStamina`). Os treinos comprados continuam valendo +20 cada, por cima. Quem já joga recebe na hora que entrar: nada novo no save.
- **Decisão VI2: quem não é gente acompanha a metade** (`Follow`, `Formulas.Blow`): polícia, seguranças, cachorro e laser batem mais em quem passou de 200. A pessoa aguenta mais, e a fuga não vira passeio.
- **Decisão VI3: trocar de arma espera 1 s, não 0,8.** Com mais golpes por briga, trocar de arma voltava a derrubar mais rápido que a melhor delas.
- A janela MINHA BASE mostra "+10 DE VIDA" entre as novidades do nível, quando sobra lugar (são no máximo quatro).

Provas das duas juntas: 267 regras, os 149 arquivos de teste e as 100 conferências no servidor do Roblox em cima da versão 436. Ficaram duas ressalvas: o pombo que atravessa uma divisória da
Pastelaria (defeito antigo, conhecido) e o `police_moves_check`, que às vezes não vê nenhum bote do cerco nos segundos que olha: acontece igual com o código da 434. Voltar para a 434 não perde
nada do save: não há campo novo.

## QUEM É NOVO NASCE MESMO NA LOJA (30/12/2026, pronto na cópia; falta publicar com o sim do dono)

O começo novo (versão 430) põe quem é novo na frente do caixa da Pastelaria (`Newcomer.Birth`). No jogo de verdade isso não acontecia: logo depois do `CharacterAdded` o Roblox leva todo
corpo novo para o ponto de nascer da praça, e a vigia do `Reset` ("resetar volta para casa") o achava ali e mandava para a base. A pessoa andava 336 studs até a loja, uns 15 s.
Nenhuma prova viu porque nenhuma tem um jogador de verdade nascendo; o que denunciou foi o evento `tempo_de_entrada`: ninguém via o botão do caixa antes de 15 s.

- **Decisão NL1: a vigia do `Reset` pergunta primeiro ao `Newcomer.Again`.** O corpo que nasceu na loja e foi levado para a praça volta para a frente do caixa, em 0,1 s. Só o primeiro corpo
  da visita, e só até a primeira entrega; todos os outros vão para casa, como antes.
- A câmera que voltava duas vezes seguidas depois da festa da base (aviso `AvenidaCinemaBack1`, desde a 434) agora solta a primeira antes de prender a segunda, e a lente acaba na certa.

Provas: `reset_spec`; ao vivo, `comeco_check` (que faz o papel do Roblox levando o corpo, e vê o defeito quando o conserto é tirado). Só o jogo no ar prova o resto: o tempo até o botão
(`tempo_de_entrada`, "4 viu o botao" menos "6 acabou o filme") tem de cair de uns 40 s para poucos segundos.
