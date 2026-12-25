# Steal a Critter v29: o que mudou

Arquivo para abrir no Studio: `place/StealACritter-v29.rbxlx`

## Corrigido
- **Game pass comprado dentro do jogo podia não ser entregue na hora:** depois da compra, o jogo só perguntava ao Roblox duas vezes, em cerca de 2 segundos, e desistia. Agora ele tenta por até 2 minutos, avisa o jogador que está confirmando e entrega assim que o Roblox responde.
- A conferência com o Roblox continua obrigatória, então isso não abre brecha para compra falsa.

## Como foi testado
- `python3 tests/gamepass_test.py`: roda o código real da entrega com um Roblox de mentira. 9 situações, todas passando.
- **Falta testar no jogo de verdade:** compra real com Robux em um servidor publicado.
