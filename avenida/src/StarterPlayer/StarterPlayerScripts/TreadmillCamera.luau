--[[
	TreadmillCamera (ModuleScript em StarterPlayer > StarterPlayerScripts): a câmera dos mini-jogos da esteira. Ela roda logo depois da câmera do Roblox, por
	cima dela: vira macio para o lugar do jogo e, no fim, volta para onde a pessoa estava olhando. Só a conta: quem escolhe o lugar é o TreadmillGames, e o
	relógio, a câmera e o passo de desenho vêm de fora (testado no Lune, com câmera de mentira: tests/treadmill_camera_spec).
	  local ride = TreadmillCamera.Make({ Camera = () -> Camera?, Bind = (step) -> (), Unbind = () -> () })
	  ride.Take({ Frame, Yaw, Lift, Far, Lens, At, Rate })   vai para lá: Yaw e Lift = de que lado do centro At ela fica (radianos, no frame da esteira); Far =
	                                         a distância; Lens = a lente; Rate = 1 / o tempo de virar
	  ride.Rise(studs)                       o centro sobe (a PILHA! crescendo)
	  ride.Back()                            devolve macio
	  ride.Let(rate)                         a pessoa mexeu na câmera: ela é dela, sem tranco
	  ride.Drop()                            solta na hora, como a câmera estiver: a pessoa foi levada para outro lugar (a corrida, por exemplo). Se ela
	                                         sumiu dali (mais de FAR studs do jogo), solta sozinha
	  ride.On() -> boolean                   tem um jogo com a câmera
	  TreadmillCamera.SideOf(frame, olhar) -> (giro, subida)   de que lado do centro está quem olha para lá: giro 0 = atrás do corredor
]]

local TreadmillCamera = {}

local LENS = 70 -- a lente de sempre do Roblox
local FAR = 40

export type Seat = { Frame: CFrame, Yaw: number, Lift: number, Far: number, Lens: number, At: Vector3, Rate: number }
export type World = { Camera: () -> any, Bind: ((dt: number) -> ()) -> (), Unbind: () -> () }

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

function TreadmillCamera.SideOf(frame: CFrame, look: Vector3): (number, number)
	local back = frame:VectorToObjectSpace(-look)
	return math.atan2(back.Z, back.X), math.asin(math.clamp(back.Y, -1, 1))
end

function TreadmillCamera.Make(world: World)
	local ride = {}
	local seat: Seat? = nil
	local w, goal, up = 0, 0, 0 -- w = quanto a câmera já é do jogo, de 0 a 1
	local home: { number }? = nil -- para onde a pessoa olhava
	local last: Vector3?, center, dist = nil, Vector3.zero, 0
	local lost = false

	local function finish(camera: any)
		seat, home, last, lost = nil, nil, nil, false
		camera.FieldOfView = LENS
		world.Unbind()
	end

	local function step(dt: number)
		local r, camera = seat, world.Camera()
		if not (r and camera) then
			return
		end
		if camera.CameraType ~= Enum.CameraType.Custom then -- uma cena no meio: a volta (e a lente) continua quando ela acabar
			last = nil
			return
		end
		local look, focus = camera.CFrame.LookVector, camera.Focus.Position
		if lost or (focus - r.At).Magnitude > FAR then -- a pessoa não está mais ali
			finish(camera)
			return
		end
		w = if goal > w then math.min(goal, w + dt * r.Rate) else math.max(goal, w - dt * r.Rate)
		local u = smooth(w)
		local yaw, lift = TreadmillCamera.SideOf(r.Frame, look)
		if home and (not last or look:Dot(last) > 0.999) then -- a câmera do Roblox continuou da nossa: a volta é para onde a pessoa olhava
			yaw, lift = home[1], home[2]
		end
		yaw += ((r.Yaw - yaw + math.pi) % (2 * math.pi) - math.pi) * u
		lift += (r.Lift - lift) * u
		local far = (camera.CFrame.Position - focus).Magnitude
		center, dist = focus:Lerp(r.At + Vector3.new(0, up, 0), u), far + (r.Far - far) * u
		local back = r.Frame:VectorToWorldSpace(Vector3.new(math.cos(lift) * math.cos(yaw), math.sin(lift), math.cos(lift) * math.sin(yaw)))
		camera.CFrame = CFrame.lookAt(center + back * dist, center)
		camera.FieldOfView = LENS + (r.Lens - LENS) * u
		last = camera.CFrame.LookVector
		if goal == 0 and w <= 0 then
			finish(camera)
		end
	end

	function ride.Take(new: Seat)
		local camera, fresh = world.Camera(), seat == nil
		if fresh then
			local yaw, lift = TreadmillCamera.SideOf(new.Frame, camera.CFrame.LookVector)
			home, w = { yaw, lift }, 0
		end
		seat, goal, up, last, lost = new, 1, 0, nil, false
		if fresh then
			world.Bind(step)
		end
	end

	function ride.Rise(studs: number)
		if goal == 1 then
			up = studs
		end
	end

	function ride.Back()
		goal = 0
	end

	function ride.Let(rate: number)
		local r, camera = seat, world.Camera()
		if r and camera and home and last then
			local yaw, lift = TreadmillCamera.SideOf(r.Frame, last)
			seat = { Frame = r.Frame, Yaw = yaw, Lift = lift, Far = dist, Lens = camera.FieldOfView, At = center, Rate = rate }
			home, w, goal, up = nil, 1, 0, 0
		end
	end

	function ride.Drop()
		local camera = world.Camera()
		if seat and camera then
			lost = true
			if camera.CameraType == Enum.CameraType.Custom then
				finish(camera)
			end -- no meio de uma cena, a lente volta quando ela acabar
		end
	end

	function ride.On(): boolean
		return seat ~= nil
	end

	return ride
end

return TreadmillCamera
