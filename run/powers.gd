class_name Powers
extends Node3D
## The hero's attacks and the four ultimates. Attacks time themselves, but all except the shields and
## sidekicks go where the hero is aiming, and miss if nobody is there.


class Puddle:
	extends RefCounted
	var pos: Vector2
	var radius: float
	var damage: float
	var age := 0.0
	var life: float
	var tick := 0.0
	var pull := false


class Sweep:
	extends RefCounted
	var side: float
	var width: float
	var reach: float
	var damage: float
	var left: float
	var tick := 0.0


class Kid:
	extends RefCounted
	var pos := Vector2.ZERO
	var wait := 0.0
	var phase := 0.0
	var flip := 1.0
	var row := 0


const BOLT_REACH := 13.0
const BOLT_SPREAD := 0.35
const BOMB_REACH := 11.0
const DISC_CURVE := 1.9
## How far ahead a ground pound lands, as a part of its own radius. Under 1, so it always covers the hero.
const STOMP_LEAN := 0.6

var _run: Run
var _wait: Dictionary[StringName, float] = {}
var _puddles: Array[Puddle] = []
var _sweeps: Array[Sweep] = []
var _kids: Array[Kid] = []
var _ring := 0.0
var _ring_spin := 0.0
var _shields: PropBatch
var _kid_batch: SpriteBatch
var _ult_until := 0.0


func setup(run: Run) -> void:
	_run = run
	_shields = PropBatch.create("shield", 14)
	add_child(_shields)
	_kid_batch = SpriteBatch.new()
	add_child(_kid_batch)
	_kid_batch.setup(load("res://assets/sprites/sidekick.png") as Texture2D, 128, 2, 8)


func _stats(id: StringName) -> Defs.PowerStats:
	return Defs.powers[id].levels[_run.hero.powers[id] - 1]


func _evolved(id: StringName) -> bool:
	return _run.hero.powers[id] > Defs.MAX_LEVEL


func _might() -> float:
	return 1.0 + _run.hero.stat(Defs.Stat.MIGHT)


func _area() -> float:
	return 1.0 + _run.hero.stat(Defs.Stat.AREA)


func _count(s: Defs.PowerStats) -> int:
	return s.count + int(_run.hero.stat(Defs.Stat.AMOUNT) + 0.01)


func tick(delta: float) -> void:
	for id: StringName in _run.hero.powers:
		if id == &"sidekick":
			_tick_kids(delta)
			continue
		var left: float = _wait.get(id, 0.35) - delta
		if left <= 0.0:
			var s := _stats(id)
			left = s.cooldown / (1.0 + _run.hero.stat(Defs.Stat.HASTE)) if _use(id, s) else 0.15
		_wait[id] = left
	_tick_puddles(delta)
	_tick_sweeps(delta)
	_tick_ring(delta)


## Returns false if there was nothing to hit, so the power stays ready.
func _use(id: StringName, s: Defs.PowerStats) -> bool:
	match id:
		&"punch":
			return _punch(s)
		&"laser":
			return _laser(s)
		&"bolt":
			return _bolt(s)
		&"disc":
			return _disc(s)
		&"shield":
			_ring = s.duration
			Sfx.play(&"shield", -8.0, 1.0, 900)
			return true
		&"stomp":
			return _stomp(s)
		&"inkbomb":
			return _inkbomb(s)
		&"tag":
			return _tag(s)
	return true


func _punch(s: Defs.PowerStats) -> bool:
	var reach := s.area * _area()
	if _run.swarm.nearest(_run.hero.pos, reach + 1.2, false) == null:
		return false
	var total := _count(s)
	for i: int in total:
		_run.after(i * 0.13, func() -> void:
			_swing(_run.hero.facing.angle(), reach, s))
	if _evolved(&"punch"):
		for i: int in total * 2:
			var d := Vector2.from_angle(_fan(i, total * 2, 0.2))
			var shot := _run.shots.fire(Shots.Kind.FIST, _run.hero.pos + d, d * s.speed, s.damage * _might(), 1.0 * _area(), 1.0, 99)
			shot.knock = 22.0
	return true


## Angle of shot `i` out of `total`, spread evenly around the aim.
func _fan(i: int, total: int, gap: float) -> float:
	return _run.hero.facing.angle() + (i - (total - 1) * 0.5) * gap


func _swing(angle: float, reach: float, s: Defs.PowerStats) -> void:
	var at := _run.hero.pos
	_run.fx.mark(Fx.Mode.ARC, at, Vector2(reach, reach) * 2.0, Defs.YELLOW, 0.24, angle, 1.15, 0.9)
	Sfx.play(&"punch", -6.0, 1.0, 60, 0.1)
	var d := Vector2.from_angle(angle)
	for f: Foe in _run.swarm.in_circle(at, reach):
		var to := f.pos - at
		if absf(d.angle_to(to)) < 1.15 or to.length() < f.radius + 0.6:
			_run.swarm.hurt(f, s.damage * _might(), d * 15.0)


func _laser(s: Defs.PowerStats) -> bool:
	if _run.swarm.nearest(_run.hero.pos, s.speed) == null:
		return false
	if _evolved(&"laser"):
		for i: int in _count(s):
			var w := Sweep.new()
			w.side = i - (_count(s) - 1) * 0.5
			w.width = s.area * _area()
			w.reach = s.speed
			w.damage = s.damage * _might()
			w.left = s.duration
			_sweeps.append(w)
		Sfx.play(&"laser", -4.0, 0.7)
		return true
	for i: int in _count(s):
		_run.after(i * 0.14, func() -> void:
			_shoot_beam(_run.hero.facing.angle(), s))
	return true


func _shoot_beam(angle: float, s: Defs.PowerStats) -> void:
	var from := _run.hero.pos
	var to := from + Vector2.from_angle(angle) * s.speed
	var width := s.area * _area()
	_run.fx.strip(Fx.Mode.BEAM, from, to, width * 1.5, Defs.RED, 0.26, 1.3)
	Sfx.play(&"laser", -9.0, 1.0, 60, 0.08)
	for f: Foe in _run.swarm.in_strip(from, to, width):
		_run.swarm.hurt(f, s.damage * _might(), Vector2.from_angle(angle) * 3.0)


func _bolt(s: Defs.PowerStats) -> bool:
	var hero := _run.hero
	if _run.swarm.nearest(hero.pos, BOLT_REACH) == null:
		return false
	Sfx.play(&"zap", -7.0, 1.0, 70, 0.1)
	var picks := _run.swarm.in_cone(hero.pos, hero.facing, BOLT_SPREAD, BOLT_REACH)
	if picks.is_empty():
		_run.fx.strip(Fx.Mode.ZAP, hero.pos, hero.pos + hero.facing * BOLT_REACH * 0.6, 1.5, Defs.CYAN, 0.24, 1.2)
		return true
	var taken: Dictionary[Foe, bool] = {}
	for i: int in _count(s):
		chain(hero.pos, picks[i % picks.size()], s.pierce, s.area, s.damage * _might(), taken)
	if randf() < 0.05:
		_run.fx.word(&"zap", picks[0].ground(), 0.8)
	return true


func chain(from: Vector2, first: Foe, jumps: int, reach: float, damage: float, taken: Dictionary[Foe, bool]) -> void:
	var at := from
	var foe := first
	for j: int in jumps + 1:
		if foe == null:
			return
		taken[foe] = true
		_run.fx.strip(Fx.Mode.ZAP, at, foe.pos, 1.5, Defs.CYAN, 0.24, 1.2)
		at = foe.pos
		_run.swarm.hurt(foe, damage, Vector2.ZERO)
		foe.stun = maxf(foe.stun, 0.12) if foe.brain == null else 0.0
		var next: Foe = null
		var best := INF
		for f: Foe in _run.swarm.in_circle(at, reach):
			var d := f.pos.distance_squared_to(at)
			if not taken.has(f) and d < best:
				best = d
				next = f
		foe = next


func _disc(s: Defs.PowerStats) -> bool:
	if _run.swarm.nearest(_run.hero.pos, 15.0) == null:
		return false
	var total := _count(s)
	for i: int in total:
		throw_disc(_fan(i, total, 0.3), s.speed, s.damage * _might(), s.area * 0.5 * _area(), s.duration)
	Sfx.play(&"disc", -8.0, 1.0, 80)
	return true


func throw_disc(angle: float, pace: float, damage: float, radius: float, life: float) -> void:
	# Start off to one side, so the curve carries the disc through the line it was thrown along.
	var start := angle - DISC_CURVE * life * Shots.DISC_OUT * 0.5
	var shot := _run.shots.fire(Shots.Kind.DISC, _run.hero.pos, Vector2.from_angle(start) * pace, damage, radius, life, 9999)
	shot.curve = DISC_CURVE
	shot.knock = 3.0


func _stomp(s: Defs.PowerStats) -> bool:
	var reach := s.area * _area()
	if _run.swarm.nearest(_run.hero.pos, reach * 1.3, false) == null:
		return false
	for i: int in s.count:
		_run.after(i * 0.34, func() -> void:
			var at := _run.hero.pos + _run.hero.aim.limit_length(reach * STOMP_LEAN)
			quake(at, reach * (1.0 + i * 0.28), s.damage * _might() * (1.0 - i * 0.2), 0.8 if _evolved(&"stomp") else 0.0))
	return true


func quake(at: Vector2, reach: float, damage: float, stun: float) -> void:
	_run.fx.ring(at, reach, Defs.ORANGE, 0.42)
	_run.fx.ring(at, reach * 0.66, Defs.PAPER, 0.34)
	_run.rig.shake(0.22)
	Sfx.play(&"stomp", -5.0, 1.0, 120)
	if randf() < 0.12:
		_run.fx.word(&"thoom", Vector3(at.x, 0.5, at.y), 0.8)
	for f: Foe in _run.swarm.in_circle(at, reach):
		_run.swarm.hurt(f, damage, (f.pos - at).normalized() * 13.0, true)
		if stun > 0.0 and f.brain == null:
			f.stun = stun


func _inkbomb(s: Defs.PowerStats) -> bool:
	if _run.swarm.nearest(_run.hero.pos, BOMB_REACH + 3.0) == null:
		return false
	var centre := _run.hero.pos + _run.hero.aim.limit_length(BOMB_REACH)
	var ring := s.area * _area() * 1.1
	var turn := randf() * TAU
	var extra := _count(s) - 1
	Sfx.play(&"inkbomb_throw", -8.0)
	for i: int in _count(s):
		var to := centre if i == 0 else centre + Vector2.from_angle(turn + TAU * i / extra) * ring
		_run.shots.lob(_run.hero.pos, to, 0.55, func(at: Vector2) -> void:
			var p := Puddle.new()
			p.pos = at
			p.radius = s.area * _area()
			p.damage = s.damage * _might()
			p.life = s.duration
			p.pull = _evolved(&"inkbomb")
			_puddles.append(p)
			Sfx.play(&"inkbomb_splat", -8.0, 1.0, 80))
	return true


func _tag(s: Defs.PowerStats) -> bool:
	var hero := _run.hero
	if _run.swarm.nearest(hero.pos, s.speed + 2.0) == null:
		return false
	var total := _count(s)
	var blast := s.area * _area()
	var evolved := _evolved(&"tag")
	for i: int in total:
		var dir := Vector2.from_angle(_fan(i, total, 0.22))
		var picks := _run.swarm.in_cone(hero.pos, dir, 0.24, s.speed)
		var at := picks[0].pos if not picks.is_empty() else hero.pos + dir * minf(hero.aim.length(), s.speed)
		_run.fx.strip(Fx.Mode.STREAK, hero.pos, at, 0.7 if evolved else 0.55, Defs.YELLOW if evolved else Defs.CYAN, 0.2, 1.0)
		_run.fx.strip(Fx.Mode.BEAM, hero.pos, at, 0.28, Color.WHITE, 0.14, 1.05)
		_run.fx.ring(at, blast, Defs.CYAN, 0.28)
		_run.fx.pow_burst(at, blast * 0.75, Defs.YELLOW, 0.22)
		for f: Foe in _run.swarm.in_circle(at, blast):
			_run.swarm.hurt(f, s.damage * _might(), dir * 4.0, true)
			_run.swarm.mark(f, s.duration)
	Sfx.play(&"disc", -8.0, 1.35, 65, 0.08)
	return true


func _tick_puddles(delta: float) -> void:
	var keep := 0
	for p: Puddle in _puddles:
		p.age += delta
		p.tick -= delta
		if p.age >= p.life:
			continue
		var colour := Color(Color("2a1f66") if p.pull else Color("4a37a0"), 0.62)
		_run.fx.draw_shape(Fx.Mode.PUDDLE, Vector3(p.pos.x, 0.045, p.pos.y), 0.0, Vector2(p.radius, p.radius) * 2.15, colour, p.age / p.life, 0.0, fposmod(p.pos.x, 1.0))
		if p.tick <= 0.0:
			p.tick = 0.4
			for f: Foe in _run.swarm.in_circle(p.pos, p.radius):
				_run.swarm.hurt(f, p.damage, (p.pos - f.pos).limit_length(1.0) * (6.0 if p.pull else 0.0), true)
				if f.brain == null:
					f.slow = 0.5
		_puddles[keep] = p
		keep += 1
	_puddles.resize(keep)


func _tick_sweeps(delta: float) -> void:
	var keep := 0
	for w: Sweep in _sweeps:
		w.left -= delta
		if w.left <= 0.0:
			continue
		w.tick -= delta
		var angle := _run.hero.facing.angle() + w.side * (0.35 + 0.2 * sin(w.left * 9.0))
		var d := Vector2.from_angle(angle)
		var from := _run.hero.pos
		var mid := from + d * w.reach * 0.5
		_run.fx.draw_shape(Fx.Mode.BEAM, Vector3(mid.x, 1.3, mid.y), angle, Vector2(w.reach, w.width * 1.6), Defs.RED, clampf(0.75 - w.left * 2.0, 0.0, 1.0))
		if w.tick <= 0.0:
			w.tick = 0.1
			for f: Foe in _run.swarm.in_strip(from, from + d * w.reach, w.width):
				_run.swarm.hurt(f, w.damage, d * 2.0)
		_sweeps[keep] = w
		keep += 1
	_sweeps.resize(keep)


func _tick_ring(delta: float) -> void:
	_shields.begin()
	if _ring > 0.0 and _run.hero.powers.has(&"shield"):
		_ring -= delta
		var s := _stats(&"shield")
		_ring_spin += delta * s.speed
		var total := _count(s)
		var orbit := s.area * (1.0 + (_area() - 1.0) * 0.6)
		for i: int in total:
			var a := _ring_spin + TAU * i / total
			var at := _run.hero.pos + Vector2.from_angle(a) * orbit
			_shields.push(Vector3(at.x, 0.95, at.y), Basis(Vector3.UP, -a + PI * 0.5) * (1.15 * _area()))
			_run.shots.block(at, 0.7)
			for f: Foe in _run.swarm.in_circle(at, 0.75 * _area()):
				if f.shield_wait <= 0.0:
					f.shield_wait = 0.35
					_run.swarm.hurt(f, s.damage * _might(), Vector2.from_angle(a) * 12.0)
	_shields.finish()


func _tick_kids(delta: float) -> void:
	var s := _stats(&"sidekick")
	while _kids.size() < s.count:
		var k := Kid.new()
		k.pos = _run.hero.pos + Vector2.from_angle(randf() * TAU) * 1.5
		k.wait = randf()
		_kids.append(k)
	_kid_batch.begin()
	for i: int in _kids.size():
		var k := _kids[i]
		var spot := _run.hero.pos + Vector2.from_angle(TAU * i / _kids.size() + 0.7) * 2.1
		var to := spot - k.pos
		var moving := to.length() > 0.25
		k.pos += to * minf(delta * 4.5, 1.0)
		k.phase += delta * (14.0 if moving else 5.0)
		k.wait -= delta
		if absf(to.x) > 0.3:
			k.flip = signf(to.x)
		k.row = 1 if to.y < -0.4 else 0
		if k.wait <= 0.0:
			var foe := _run.swarm.nearest(k.pos, 14.0)
			if foe:
				k.wait = s.cooldown / (1.0 + _run.hero.stat(Defs.Stat.HASTE))
				k.flip = signf(foe.pos.x - k.pos.x)
				var aim := (foe.pos - k.pos).angle()
				var extra := int(_run.hero.stat(Defs.Stat.AMOUNT) + 0.01)
				for n: int in 1 + extra:
					var shot := _run.shots.fire(Shots.Kind.STAR, k.pos, Vector2.from_angle(aim + (n - extra * 0.5) * 0.24) * s.speed, s.damage * _might(), s.area * 0.42 * _area(), s.duration * 0.6, s.pierce)
					shot.homing = _evolved(&"sidekick")
					shot.burst = 1.9 * _area() if _evolved(&"sidekick") else 0.0
					shot.knock = 5.0
				Sfx.play(&"star", -11.0, 1.0, 60, 0.1)
		_kid_batch.push(Vector3(k.pos.x, 0, k.pos.y), 1.0, int(k.phase) % 8, k.row, k.flip, 0.0, Color.WHITE)
		_run.fx.draw_shape(Fx.Mode.SHADOW, Vector3(k.pos.x, 0.035, k.pos.y), 0.0, Vector2(0.6, 0.4), Color.BLACK, 0.0)
	_kid_batch.finish()


## True while an ultimate is landing. Bosses shrug most of it off.
func unleashed() -> bool:
	return _run.time < _ult_until


func ultimate() -> void:
	_ult_until = _run.time + _run.hero.def.ult_duration
	var hero := _run.hero
	var power := (60.0 + hero.level * 14.0) * _might()
	hero.shielded = 1.6
	Sfx.play(&"ult")
	_run.rig.shake(1.0)
	_run.shots.clear_orbs()
	match hero.def.id:
		&"halftone":
			var inks: Array[Color] = [Defs.CYAN, Defs.MAGENTA, Defs.YELLOW]
			for i: int in 3:
				_run.after(i * 0.12, func() -> void: _run.fx.ring(hero.pos, 26.0 - i * 5.0, inks[i], 0.7))
			_run.fx.word(&"kaboom", Vector3(hero.pos.x, 1, hero.pos.y - 3.0), 2.2, true)
			for f: Foe in _run.swarm.in_circle(hero.pos, 25.0):
				_run.swarm.hurt(f, power * 2.4, (f.pos - hero.pos).normalized() * 24.0, true)
		&"ampere":
			for i: int in 40:
				_run.after(i * 0.1, func() -> void:
					var picks := _run.swarm.random_foes(hero.pos, 20.0, 1)
					if not picks.is_empty():
						var at := picks[0].pos
						_run.fx.strip(Fx.Mode.ZAP, at + Vector2(randf_range(-3, 3), -16.0), at, 2.6, Defs.YELLOW, 0.3, 1.5)
						_run.fx.pow_burst(at, 2.4, Defs.CYAN)
						Sfx.play(&"zap", -3.0, 0.8, 70)
						for f: Foe in _run.swarm.in_circle(at, 2.8):
							_run.swarm.hurt(f, power * 0.7, Vector2.ZERO, true)
							if f.brain == null:
								f.stun = 0.6)
		&"moth":
			hero.shielded = 4.0
			for i: int in 60:
				_run.after(i * 0.06, func() -> void:
					throw_disc(i * 0.72, 17.0, power * 0.36, 0.75 * _area(), 1.6))
		&"granite":
			for i: int in 3:
				_run.after(i * 0.55, func() -> void:
					_run.fx.word(&"thoom", Vector3(hero.pos.x, 1, hero.pos.y - 2.0), 1.7, true)
					_run.rig.shake(1.0)
					quake(hero.pos, 13.0 + i * 5.0, power * 1.2, 2.5))
		&"speedline":
			_speedline_ult(power)


func _speedline_ult(power: float) -> void:
	var hero := _run.hero
	var anchor := hero.pos
	hero.start_blitz(2.55)
	_run.fx.ring(anchor, 22.0, Defs.BLUE, 0.55)
	_run.fx.ring(anchor, 14.0, Defs.CYAN, 0.42)
	Sfx.play(&"leap", -2.0, 1.3)
	for f: Foe in _run.swarm.in_circle(anchor, 22.0):
		f.slow = maxf(f.slow, 2.6)
		_run.swarm.mark(f, 5.5)
	var visited: Dictionary[Foe, bool] = {}
	for i: int in 16:
		_run.after(i * 0.145, func() -> void:
			if not hero.alive:
				return
			var prev := hero.pos
			var dest := _blitz_pick(anchor, i, visited)
			var colour := Defs.CYAN if i % 2 == 0 else Defs.YELLOW
			hero.blitz_hop(dest, colour)
			for f: Foe in _run.swarm.in_strip(prev, hero.pos, 2.2):
				_run.swarm.hurt(f, power * 0.38, Vector2.ZERO, true)
				_run.swarm.mark(f, 5.5)
				_run.fx.pow_burst(f.pos, 1.6, colour, 0.2)
			if i % 4 == 1:
				_run.fx.word(&"zap" if i % 8 == 1 else &"krak", Vector3(hero.pos.x, 0.9, hero.pos.y), 0.95)
			Sfx.play(&"leap", -7.0, 1.1 + i * 0.03, 50))
	_run.after(2.45, func() -> void:
		if not hero.alive:
			return
		hero.blitz_hop(_clamp_to_panel(anchor), Defs.BLUE)
		hero.finish_blitz()
		_run.fx.word(&"fwoosh", Vector3(hero.pos.x, 1.0, hero.pos.y - 2.5), 2.1, true)
		_run.rig.shake(0.9)
		Sfx.play(&"explosion", -3.0, 1.2)
		_run.fx.ring(hero.pos, 24.0, Defs.BLUE, 0.55)
		_run.fx.ring(hero.pos, 18.0, Defs.YELLOW, 0.45)
		for f: Foe in _run.swarm.in_circle(hero.pos, 24.0):
			if f.mark > 0.0:
				f.mark = 0.0
				_run.fx.pow_burst(f.pos, 2.3, Defs.YELLOW, 0.3)
				_run.swarm.hurt(f, power * 1.15, (f.pos - hero.pos).normalized() * 14.0, true)
		for f: Foe in _run.swarm.in_circle(hero.pos, 20.0):
			if f.alive:
				_run.swarm.mark(f, 4.5))


func _blitz_pick(anchor: Vector2, step: int, visited: Dictionary[Foe, bool]) -> Vector2:
	var hero := _run.hero
	var candidates := _run.swarm.in_circle(anchor, 19.0)
	if _run.panel.is_tight:
		var inked: Array[Foe] = []
		for f: Foe in candidates:
			if _run.panel.is_inked(f.pos):
				inked.append(f)
		if not inked.is_empty():
			candidates = inked
	var fresh: Array[Foe] = []
	for f: Foe in candidates:
		if not visited.has(f):
			fresh.append(f)
	if fresh.is_empty() and not candidates.is_empty():
		visited.clear()
		fresh = candidates
	if not fresh.is_empty():
		var target := fresh[0]
		var best_d := hero.pos.distance_squared_to(target.pos)
		for f: Foe in fresh:
			var d := hero.pos.distance_squared_to(f.pos)
			if d > best_d:
				best_d = d
				target = f
		visited[target] = true
		var to := target.pos - hero.pos
		var dir := to.normalized() if to.length_squared() > 0.01 else Vector2.from_angle(step * 2.399)
		return _clamp_to_panel(target.pos + dir * 2.2)
	var center := _clamp_to_panel(anchor)
	return _clamp_to_panel(center + Vector2.from_angle(step * TAU * 3.0 / 8.0) * 8.0)


func _clamp_to_panel(p: Vector2) -> Vector2:
	var limit := City.HALF - 2.0
	p = p.clamp(Vector2(-limit, -limit), Vector2(limit, limit))
	if not _run.panel.is_tight or _run.panel.is_inked(p):
		return p
	var c := _run.panel.centre()
	var half := Vector2(maxf(_run.panel.rect_a.z - 1.5, 1.0), maxf(_run.panel.rect_a.w - 1.5, 1.0))
	var local := (p - c).rotated(-_run.panel.rot.x).clamp(-half, half)
	return (c + local.rotated(_run.panel.rot.x)).clamp(Vector2(-limit, -limit), Vector2(limit, limit))
