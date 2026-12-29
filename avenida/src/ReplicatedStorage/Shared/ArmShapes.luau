--[[
	ArmShapes (ModuleScript em ReplicatedStorage > Shared): o tamanho e o centro do modelo de cada degrau das armas, para ele entrar na mão exatamente onde foi desenhado.
	  [nome do modelo] = { o maior lado, o centro da caixa em x, y, z }, em studs, com a pega na origem
	NÃO MEXER À MÃO: sai da ficha dos modelos (art/blender/out/models.json) com python3 avenida/art/blender/arm_shapes.py. Vazio = os modelos ainda não chegaram.
]]
return {
} :: { [string]: { number } }
