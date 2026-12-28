class_name Ultimates
extends Node3D
## One ultimate per hero, each played in its own way: Halftone aims, Ampere draws, the Moth baits, Granite tramples.


## An ultimate that goes on for a while. begin() and end() always come in pairs.
class Act:
	extends RefCounted
	var left := 0.0
	var _run: Run
	var _power: float

	func _init(run: Run, power: float) -> void:
		_run = run
		_power = power

	func begin() -> void:
		pass

	func tick(_delta: float) -> void:
		pass

	## `spent` is false when the hero dies or starts another ultimate first.
	func end(_spent: bool) -> void:
		pass


## Lady Ampere runs a live wire out behind her. Bringing it back round to itself fries everyone inside.
class LiveWire:
	extends Act
	const TIME := 5.0
	const PACE := 1.6
	const GAP := 1.0
	const REACH := 0.9
	## How close to the wire she has to pass to close a loop, and the fewest points a loop can have.
	const CLOSE := 1.5
	const LOOP := 10
	const TICK := 0.25

	var wire := PackedVector2Array()
	var _tick := 0.0

	func begin() -> void:
		left = TIME
		_run.hero.shielded = maxf(_run.hero.shielded, TIME)
		_run.hero.pace = PACE
		wire.append(_run.hero.pos)

	func tick(delta: float) -> void:
		var at := _run.hero.pos
		if at.distance_to(wire[-1]) >= GAP:
			wire.append(at)
			_close_loop()
		for i: int in wire.size():
			var next := wire[i + 1] if i + 1 < wire.size() else at
			var mid := (wire[i] + next) * 0.5
			_run.fx.draw_shape(Fx.Mode.ZAP, Vector3(mid.x, 0.5, mid.y), (next - wire[i]).angle(), Vector2(wire[i].distance_to(next) + 0.3, 1.2), Defs.CYAN, 0.0)
		_tick -= delta
		if _tick <= 0.0:
			_tick = TICK
			for f: Foe in _touching(REACH):
				_shock(f, 0.12, 0.35)

	func end(spent: bool) -> void:
		_run.hero.pace = 1.0
		if not spent:
			return
		for i: int in wire.size() - 1:
			_run.fx.strip(Fx.Mode.ZAP, wire[i], wire[i + 1], 3.2, Defs.YELLOW, 0.4, 0.5)
		Sfx.play(&"zap", -2.0, 0.7)
		for f: Foe in _touching(REACH * 1.8):
			_shock(f, 1.0, 1.0)

	func _close_loop() -> void:
		var at := wire[-1]
		for i: int in wire.size() - LOOP:
			if wire[i].distance_to(at) < CLOSE:
				_fry(wire.slice(i))
				wire.resize(i + 1)
				return

	func _fry(loop: PackedVector2Array) -> void:
		var centre := Vector2.ZERO
		for i: int in loop.size():
			centre += loop[i] / loop.size()
			# Bolts leap across to the far side.
			if i % 2 == 0:
				_run.fx.strip(Fx.Mode.ZAP, loop[i], loop[(i + loop.size() / 2) % loop.size()], 2.2, Defs.YELLOW if i % 4 == 0 else Defs.CYAN, 0.45, 0.7)
		_run.fx.word(&"zap", Vector3(centre.x, 1.0, centre.y), 1.8, true)
		_run.rig.shake(0.6)
		Sfx.play(&"zap", 0.0, 0.6)
		for f: Foe in _run.swarm.foes:
			if f.alive and Geometry2D.is_point_in_polygon(f.pos, loop):
				_run.fx.pow_burst(f.pos, 1.3, Defs.CYAN)
				_shock(f, 2.0, 2.0)

	func _touching(reach: float) -> Array[Foe]:
		var found: Dictionary[Foe, bool] = {}
		for p: Vector2 in wire:
			for f: Foe in _run.swarm.in_circle(p, reach):
				found[f] = true
		return found.keys()

	func _shock(f: Foe, share: float, stun: float) -> void:
		_run.swarm.hurt(f, _power * share, SOURCE, Vector2.ZERO, true)
		if f.brain == null:
			f.stun = maxf(f.stun, stun)


## The Night Moth lights a street lamp at the cursor. Villains cannot resist it, and never see the next hit coming.
class Lamplight:
	extends Act
	const TIME := 7.0
	const THROW := 9.0
	const LURE := 22.0
	const POOL := 4.2
	const DISCS := 12
	const TICK := 0.5

	var at := Vector2.ZERO
	var _tick := 0.0
	var _spin := 0.0
	var _lamp: PropBatch
	var _discs: PropBatch

	func _init(run: Run, power: float, lamp: PropBatch, discs: PropBatch) -> void:
		super(run, power)
		_lamp = lamp
		_discs = discs

	func begin() -> void:
		left = TIME
		at = _run.city.resolve(_run.hero.pos + _run.hero.aim.limit_length(THROW), 0.5)
		_run.swarm.lamp = at
		_run.swarm.lamp_reach = LURE
		_run.fx.ring(at, POOL * 1.5, Defs.YELLOW, 0.5)
		_run.fx.word(&"fwoosh", Vector3(at.x, 1.0, at.y - 1.5), 1.4, true)

	func tick(delta: float) -> void:
		var flicker := 1.0 + 0.05 * sin(left * 23.0)
		_run.fx.draw_shape(Fx.Mode.AURA, Vector3(at.x, 0.05, at.y), 0.0, Vector2.ONE * POOL * 2.0 * flicker, Defs.YELLOW, 0.0, 1.0)
		_lamp.begin()
		_lamp.push(Vector3(at.x, 0.0, at.y), Basis.IDENTITY * 1.4)
		_lamp.finish()
		_spin += delta * 3.4
		_discs.begin()
		for i: int in DISCS:
			var turn := _spin * (1.0 if i % 2 == 0 else -0.8) + TAU * i / DISCS
			var out := POOL * (0.45 + 0.4 * (0.5 + 0.5 * sin(_spin * 0.9 + i * 1.7)))
			var p := at + Vector2.from_angle(turn) * out
			_discs.push(Vector3(p.x, 0.9 + 0.12 * (i % 5), p.y), Basis(Vector3.UP, _spin * 5.0 + i) * 1.1)
		_discs.finish()
		_tick -= delta
		if _tick <= 0.0:
			_tick = TICK
			Sfx.play(&"disc", -12.0, 1.2, 80, 0.1)
			for f: Foe in _run.swarm.in_circle(at, POOL):
				_run.swarm.hurt(f, _power * 0.17, SOURCE, Vector2.ZERO, true)

	func end(_spent: bool) -> void:
		_run.swarm.lamp_reach = 0.0
		for batch: PropBatch in [_lamp, _discs] as Array[PropBatch]:
			batch.begin()
			batch.finish()


## Gran Granite grows as tall as a house. Standing still does nothing: every step is an earthquake.
class Giant:
	extends Act
	const TIME := 6.0
	const SIZE := 2.6
	const GROW := 0.35
	const STRIDE := 2.4
	const REACH := 3.4

	var _was := Vector2.ZERO
	var _walked := STRIDE
	var _side := 1.0
	var _wait := GROW

	func begin() -> void:
		left = TIME
		_was = _run.hero.pos
		_run.hero.shielded = maxf(_run.hero.shielded, TIME)

	func tick(delta: float) -> void:
		var hero := _run.hero
		hero.size = lerpf(1.0, SIZE, smoothstep(0.0, 1.0, minf(TIME - left, left) / GROW))
		var step := hero.pos - _was
		_was = hero.pos
		_walked += step.length()
		_wait -= delta
		if _walked < STRIDE or _wait > 0.0 or step.is_zero_approx() or hero.is_leaping():
			return
		_walked = 0.0
		_wait = 0.2
		_side = -_side
		var ahead := step.normalized()
		var foot := hero.pos + ahead * 0.9 + ahead.orthogonal() * _side * 0.9
		_run.powers.quake(foot, REACH * (1.0 + hero.stat(Defs.Stat.AREA)), _power * 0.85, SOURCE, 1.2)
		_run.fx.debris(Vector3(foot.x, 0.2, foot.y), Defs.ORANGE, 6, 3.5)

	func end(_spent: bool) -> void:
		_run.hero.size = 1.0


## Every ultimate's damage carries this name, which is how bosses know to shrug it off.
const SOURCE := &"ult"
const FIST_SPEED := 27.0
const FIST_TIME := 0.9
const FIST_RADIUS := 3.8

var act: Act

var _run: Run
var _lamp: PropBatch
var _discs: PropBatch


func setup(run: Run) -> void:
	_run = run
	_lamp = PropBatch.create("lamp", 1)
	_discs = PropBatch.create("disc", Lamplight.DISCS)
	add_child(_lamp)
	add_child(_discs)


func unleash() -> void:
	stop()
	var hero := _run.hero
	var power := (60.0 + hero.level * 14.0) * (1.0 + hero.stat(Defs.Stat.MIGHT))
	hero.shielded = maxf(hero.shielded, 1.6)
	Sfx.play(&"ult")
	_run.rig.shake(0.7)
	_run.shots.clear_orbs()
	match hero.def.id:
		&"halftone":
			_haymaker(power)
		&"ampere":
			act = LiveWire.new(_run, power)
		&"moth":
			act = Lamplight.new(_run, power, _lamp, _discs)
		&"granite":
			act = Giant.new(_run, power)
	if act:
		act.begin()


func tick(delta: float) -> void:
	if act == null:
		return
	act.left -= delta
	if act.left > 0.0:
		act.tick(delta)
		return
	act.end(true)
	act = null


func stop() -> void:
	if act:
		act.end(false)
		act = null


## One enormous fist, thrown where the hero aims. It carries villains off, and they flatten whoever they land on.
func _haymaker(power: float) -> void:
	var from := _run.hero.pos
	var dir := _run.hero.facing
	var shot := _run.shots.fire(Shots.Kind.FIST, SOURCE, from, dir * FIST_SPEED, power * 3.0, FIST_RADIUS, FIST_TIME, 9999)
	shot.toss = true
	var inks: Array[Color] = [Defs.CYAN, Defs.MAGENTA, Defs.YELLOW]
	for i: int in inks.size():
		var side := dir.orthogonal() * (i - 1) * 1.7
		_run.fx.strip(Fx.Mode.STREAK, from + side, from + side + dir * FIST_SPEED * FIST_TIME, 2.0, inks[i], 0.8, 0.1)
	_run.fx.mark(Fx.Mode.ARC, from, Vector2(12, 12), Defs.YELLOW, 0.4, dir.angle(), 1.0, 0.9)
	_run.fx.word(&"wham", Vector3(from.x + dir.x * 4.0, 1.0, from.y + dir.y * 4.0), 2.2, true)
	Sfx.play(&"punch", 0.0, 0.6)
