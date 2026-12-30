class_name Shots
extends Node3D
## Everything that flies: stars, discs, fists and ink bottles for the hero, orbs for the villains.

enum Kind { STAR, DISC, FIST, BOTTLE, ORB }

## The part of its life a disc flies outwards before it turns for home.
const DISC_OUT := 0.42


class Shot:
	extends RefCounted
	var kind: Kind
	var pos: Vector2
	var vel: Vector2
	var age := 0.0
	var life := 1.0
	var damage := 1.0
	var radius := 0.4
	var pierce := 0
	var burst := 0.0
	var knock := 0.0
	var spin := 0.0
	var curve := 0.0
	var homing := false
	## Who gets the credit in the run log: a power's id, or a villain's attack.
	var source: StringName
	## Sends villains flying instead of hurting them on the spot. The damage waits for the landing.
	var toss := false
	var colour := Color.WHITE
	var hits: Dictionary[Foe, bool] = {}
	var from := Vector2.ZERO
	var target := Vector2.ZERO
	var landed: Callable


var list: Array[Shot] = []

var _run: Run
var _batches: Dictionary[Kind, PropBatch] = {}


func setup(run: Run) -> void:
	_run = run
	_batches[Kind.STAR] = PropBatch.create("star", 200, true)
	_batches[Kind.DISC] = PropBatch.create("disc", 120, true)
	_batches[Kind.FIST] = PropBatch.create("fist", 60, true)
	_batches[Kind.BOTTLE] = PropBatch.create("inkbomb", 40, true)
	for k: Kind in _batches:
		add_child(_batches[k])


func fire(kind: Kind, source: StringName, at: Vector2, vel: Vector2, damage: float, radius: float, life: float, pierce: int) -> Shot:
	var s := Shot.new()
	s.kind = kind
	s.source = source
	s.pos = at
	s.vel = vel
	s.damage = damage
	s.radius = radius
	s.life = life
	s.pierce = pierce
	s.spin = randf() * TAU
	list.append(s)
	return s


func orb(at: Vector2, vel: Vector2, damage: float, radius: float, colour: Color, source: StringName) -> void:
	var s := fire(Kind.ORB, source, at, vel, damage, radius, 7.0, 0)
	s.colour = colour


func lob(from: Vector2, to: Vector2, time: float, landed: Callable) -> void:
	var s := fire(Kind.BOTTLE, &"inkbomb", from, Vector2.ZERO, 0.0, 0.3, time, 0)
	s.from = from
	s.target = to
	s.landed = landed


func block(at: Vector2, reach: float) -> void:
	for s: Shot in list:
		if s.kind == Kind.ORB and s.pos.distance_squared_to(at) < (reach + s.radius) * (reach + s.radius):
			s.age = s.life
			_run.fx.pow_burst(s.pos, 0.8, Defs.CYAN, 0.2)


func clear_orbs() -> void:
	for s: Shot in list:
		if s.kind == Kind.ORB:
			s.age = s.life


func tick(delta: float) -> void:
	for k: Kind in _batches:
		_batches[k].begin()
	var keep := 0
	for s: Shot in list:
		s.age += delta
		if s.age < s.life and _step(s, delta):
			list[keep] = s
			keep += 1
		elif s.kind == Kind.BOTTLE:
			s.landed.call(s.target)
	list.resize(keep)
	for k: Kind in _batches:
		_batches[k].finish()


## Returns false when the shot is spent.
func _step(s: Shot, delta: float) -> bool:
	match s.kind:
		Kind.ORB:
			s.pos += s.vel * delta
			if not _run.panel.is_inked(s.pos) and _run.panel.distance_to_edge(s.pos) > 2.0:
				return false
			if s.pos.distance_to(_run.hero.pos) < s.radius + 0.38:
				_run.hero.hurt(s.damage, s.source)
				return _run.hero.is_leaping()
			_run.fx.draw_shape(Fx.Mode.ORB, Vector3(s.pos.x, 0.95, s.pos.y), 0.0, Vector2(s.radius, s.radius) * 2.7, s.colour, 0.0, 0.0, s.spin)
			return true
		Kind.BOTTLE:
			var t := s.age / s.life
			var p := s.from.lerp(s.target, t)
			var turn := Basis(Vector3(0.6, 0.2, 0.8).normalized(), s.spin + s.age * 11.0)
			_batches[Kind.BOTTLE].push(Vector3(p.x, 1.0 + sin(t * PI) * 3.4, p.y), turn * 1.5)
			return true
		Kind.DISC:
			if s.age > s.life * DISC_OUT:
				var home := _run.hero.pos - s.pos
				if s.curve != 0.0:
					s.curve = 0.0
					s.hits.clear()
				if home.length() < 1.3:
					return false
				s.vel = s.vel.lerp(home.normalized() * s.vel.length() * 1.02, minf(delta * (6.0 + s.age * 7.0), 1.0)).limit_length(26.0)
				s.life = maxf(s.life, s.age + 0.2) if s.age < s.life * 4.0 else s.life
			else:
				s.vel = s.vel.rotated(s.curve * delta)
			s.spin += delta * 20.0
			_batches[Kind.DISC].push(Vector3(s.pos.x, 0.9, s.pos.y), Basis(Vector3.UP, s.spin) * (s.radius * 2.0))
		Kind.STAR:
			if s.homing:
				var foe := _run.swarm.nearest(s.pos, 9.0, true, s.hits)
				if foe:
					s.vel = s.vel.lerp((foe.pos - s.pos).normalized() * s.vel.length(), minf(delta * 12.0, 1.0)).normalized() * s.vel.length()
			s.spin += delta * 14.0
			_batches[Kind.STAR].push(Vector3(s.pos.x, 1.0, s.pos.y), Basis(Vector3.UP, s.spin) * (s.radius * 2.6))
		Kind.FIST:
			_batches[Kind.FIST].push(Vector3(s.pos.x, maxf(1.0, s.radius * 0.6), s.pos.y), Basis(Vector3.UP, -s.vel.angle() - PI * 0.5) * (s.radius * 1.7))
	s.pos += s.vel * delta
	for f: Foe in _run.swarm.in_circle(s.pos, s.radius):
		if s.hits.has(f):
			continue
		s.hits[f] = true
		if s.toss:
			_run.swarm.toss(f, s.vel.rotated(randf_range(-0.35, 0.35)) * 0.8, s.damage)
			continue
		_run.swarm.hurt(f, s.damage, s.source, s.vel.normalized() * s.knock)
		if s.burst > 0.0:
			_run.fx.pow_burst(s.pos, s.burst, Defs.YELLOW, 0.22)
			for near: Foe in _run.swarm.in_circle(s.pos, s.burst):
				if not s.hits.has(near):
					_run.swarm.hurt(near, s.damage * 0.5, s.source, Vector2.ZERO, true)
		s.pierce -= 1
		if s.pierce < 0:
			return false
	return true
