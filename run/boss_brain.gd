class_name BossBrain
extends RefCounted
## Attack loop for the three bosses: stalk, telegraph, act, rest.

const BEAM_REACH := 30.0

enum Move { SLAM, NOVA, CHARGE, FAN, SWEEP, CALL, CUT, ERASE, RAIN }

const PATTERNS: Dictionary[StringName, Array] = {
	&"primate": [Move.SLAM, Move.NOVA, Move.CHARGE, Move.SLAM, Move.CHARGE, Move.NOVA],
	&"tyrant": [Move.FAN, Move.SWEEP, Move.CALL, Move.NOVA, Move.SLAM, Move.FAN],
	&"editor": [Move.CHARGE, Move.CUT, Move.RAIN, Move.FAN, Move.ERASE, Move.CUT, Move.NOVA],
}

var foe: Foe
var stage := 0

var _run: Run
var _step := 0
var _rest := 2.2
var _busy := 0.0
var _velocity := Vector2.ZERO
var _jump := 0.0
## A furious Professor Primate follows a slam with one more leap.
var _encore := false
var _jump_time := 1.0
var _jump_from := Vector2.ZERO
var _jump_to := Vector2.ZERO
var _sweep_time := 0.0
var _sweep_angle := 0.0
var _sweep_turn := 1.0
var _sweep_arms := 1


func _init(run: Run, f: Foe) -> void:
	_run = run
	foe = f


## Returns the boss's velocity for this frame.
func tick(delta: float, dir: Vector2, dist: float) -> Vector2:
	_check_stage()
	if _jump > 0.0:
		_fly(delta)
		return Vector2.ZERO
	if _sweep_time > 0.0:
		_beam(delta)
		return Vector2.ZERO
	if _busy > 0.0:
		_busy -= delta
		foe.row = 2
		return _velocity
	_velocity = Vector2.ZERO
	_rest -= delta
	if _rest <= 0.0:
		_rest = [2.0, 1.45, 0.95][stage]
		_start(dir)
		return Vector2.ZERO
	return dir * foe.speed if dist > 3.0 else Vector2.ZERO


## Which way to run from a sweeping beam. Used by the test bot.
func escape(at: Vector2) -> Vector2:
	if _sweep_time <= 0.0:
		return Vector2.ZERO
	var rel := at - foe.pos
	for i: int in _sweep_arms:
		var gap := wrapf(rel.angle() - _sweep_angle - TAU * i / _sweep_arms, -PI, PI)
		if absf(gap) < 0.7:
			return rel.normalized().orthogonal() * -_sweep_turn * 3.0 * (1.0 if gap * _sweep_turn > 0.0 else -1.0)
	return Vector2.ZERO


## The name of one of this boss's attacks in the run log. Touching the boss is just its id.
func _attack(move: String) -> StringName:
	return StringName("%s_%s" % [foe.def.id, move])


func finish() -> void:
	_run.panel.clear_cut()


func _check_stage() -> void:
	var left := foe.hp / foe.max_hp
	var now := 2 if left < 0.33 else (1 if left < 0.66 else 0)
	if now <= stage:
		return
	stage = now
	_run.fx.ring(foe.pos, 12.0, Defs.RED, 0.6)
	_run.rig.shake(0.8)
	Sfx.play(&"boss_intro", -3.0)
	if foe.def.id == &"editor":
		if stage == 1:
			_run.hud.caption("\"This panel is running long. Trim it!\"", true)
			_run.panel.resize(0.84, 2.0)
		else:
			_run.hud.caption("\"No colour. No heroes. NO SEQUELS!\"", true)
			_run.crisis.set_mono(true)
			_run.panel.resize(0.88, 2.0)
	_run.pickups.drop(Pickups.Kind.HOTDOG, _run.panel.random_point(4.0))


func _start(dir: Vector2) -> void:
	var pattern: Array = PATTERNS[foe.def.id]
	var move: Move = pattern[_step % pattern.size()]
	_step += 1
	match move:
		Move.SLAM:
			_leap_to(_run.hero.pos, 0.95)
			_encore = stage == 2 and foe.def.id == &"primate"
		Move.NOVA:
			_nova()
		Move.CHARGE:
			_charge(dir)
		Move.FAN:
			_fan(dir)
		Move.SWEEP:
			_begin_sweep(dir)
		Move.CALL:
			_call_help()
		Move.CUT:
			_cut()
		Move.ERASE:
			_erase()
		Move.RAIN:
			_rain()


func _leap_to(target: Vector2, time: float) -> void:
	_jump_from = foe.pos
	_jump_to = target
	_jump_time = time
	_jump = time
	_run.fx.mark(Fx.Mode.DANGER, target, Vector2(9.0, 9.0), Defs.RED, time)
	Sfx.play(&"leap", -2.0, 0.7)


func _fly(delta: float) -> void:
	_jump -= delta
	var t := clampf(1.0 - _jump / _jump_time, 0.0, 1.0)
	foe.pos = _jump_from.lerp(_jump_to, t)
	foe.height = sin(t * PI) * 5.0
	foe.row = 2
	if _jump > 0.0:
		return
	foe.height = 0.0
	_impact(foe.pos, 4.5)
	if stage >= 1:
		_ring_of_shots(10 + stage * 4, 6.0)
	if _encore:
		_encore = false
		_run.after(0.35, func() -> void:
			if foe.alive and _jump <= 0.0:
				_leap_to(_run.hero.pos, 0.7))


func _impact(at: Vector2, reach: float) -> void:
	_run.fx.ring(at, reach * 1.5, Defs.YELLOW, 0.4)
	_run.fx.pow_burst(at, reach, Defs.ORANGE, 0.3)
	_run.fx.word(&"thoom", Vector3(at.x, 0.8, at.y), 1.5, true)
	_run.rig.shake(0.9)
	Sfx.play(&"boss_slam")
	if _run.hero.pos.distance_to(at) < reach + Hero.RADIUS:
		_run.hero.hurt(foe.damage, _attack("slam"))


func _ring_of_shots(amount: int, pace: float, offset: float = 0.0) -> void:
	for i: int in amount:
		var d := Vector2.from_angle(TAU * i / amount + offset)
		_run.shots.orb(foe.pos + d * foe.radius, d * pace, foe.damage * 0.6, 0.38, foe.def.colour, _attack("shot"))
	Sfx.play(&"boss_shot", -3.0)


func _nova() -> void:
	_busy = 1.1 + stage * 0.35
	_run.fx.mark(Fx.Mode.DANGER, foe.pos, Vector2(5.0, 5.0), Defs.MAGENTA, 0.5)
	for wave: int in 2 + stage:
		_run.after(0.5 + wave * 0.38, func() -> void:
			if foe.alive:
				_ring_of_shots(14 + stage * 3, 5.6 + wave * 0.5, wave * 0.2))


func _charge(dir: Vector2) -> void:
	var reach := 15.0
	var from := foe.pos
	var to := from + dir * reach
	var editor := foe.def.id == &"editor"
	_run.fx.strip(Fx.Mode.LANE, from, to, foe.radius * 2.0, Defs.BLUE if editor else Defs.RED, 0.75, 0.05)
	_busy = 1.25
	_run.after(0.75, func() -> void:
		if not foe.alive:
			return
		_velocity = dir * reach / 0.45
		_busy = 0.45
		_run.rig.shake(0.4)
		Sfx.play(&"pencil" if editor else &"boss_slam", -1.0)
		_run.fx.strip(Fx.Mode.STREAK, from, to, foe.radius * 2.6, Defs.BLUE if editor else Color.WHITE, 0.5, 0.3)
		if editor and stage >= 1:
			for i: int in 7:
				var at := from.lerp(to, i / 6.0)
				_run.after(0.3 + i * 0.05, func() -> void:
					for s: float in [-1.0, 1.0] as Array[float]:
						_run.shots.orb(at, dir.orthogonal() * s * 5.0, foe.damage * 0.5, 0.32, Defs.BLUE, _attack("shot"))))


func _fan(dir: Vector2) -> void:
	_busy = 1.4
	for volley: int in 3 + stage:
		_run.after(0.35 + volley * 0.26, func() -> void:
			if not foe.alive:
				return
			var aim := (_run.hero.pos - foe.pos).angle()
			var amount := 5 + (volley % 2)
			for i: int in amount:
				var d := Vector2.from_angle(aim + (i - (amount - 1) * 0.5) * 0.22)
				_run.shots.orb(foe.pos + d * foe.radius, d * 8.5, foe.damage * 0.55, 0.34, foe.def.colour, _attack("shot"))
			Sfx.play(&"boss_shot", -4.0))
	if stage == 2:
		_run.after(1.3, func() -> void:
			if foe.alive:
				_ring_of_shots(16, 5.0))


func _begin_sweep(dir: Vector2) -> void:
	_sweep_turn = 1.0 if randf() < 0.5 else -1.0
	_sweep_angle = dir.angle() - _sweep_turn * 0.9
	_sweep_arms = 1 + stage
	for i: int in _sweep_arms:
		var d := Vector2.from_angle(_sweep_angle + TAU * i / _sweep_arms)
		_run.fx.strip(Fx.Mode.LANE, foe.pos, foe.pos + d * BEAM_REACH, 1.3, Defs.RED, 0.8, 0.05)
	_busy = 0.8
	_run.after(0.8, func() -> void:
		if foe.alive:
			_sweep_time = 3.0
			Sfx.play(&"laser", 0.0, 0.6))


func _beam(delta: float) -> void:
	_sweep_time -= delta
	_sweep_angle += _sweep_turn * delta * (0.75 + stage * 0.12)
	foe.row = 2
	for i: int in _sweep_arms:
		var d := Vector2.from_angle(_sweep_angle + TAU * i / _sweep_arms)
		var to := foe.pos + d * BEAM_REACH
		var mid := (foe.pos + to) * 0.5
		_run.fx.draw_shape(Fx.Mode.BEAM, Vector3(mid.x, 1.0, mid.y), d.angle(), Vector2(BEAM_REACH, 1.5), Defs.RED, 0.15)
		var rel := _run.hero.pos - foe.pos
		if rel.dot(d) > 0.0 and rel.dot(d) < BEAM_REACH and absf(rel.dot(d.orthogonal())) < 0.85 + Hero.RADIUS * 0.6:
			_run.hero.hurt(foe.damage * 0.8, _attack("beam"))


func _call_help() -> void:
	_busy = 0.9
	Sfx.play(&"boss_intro", -6.0, 1.2)
	for i: int in 6 + stage * 2:
		_run.after(0.3 + i * 0.08, func() -> void:
			if not foe.alive:
				return
			var at := foe.pos + Vector2.from_angle(randf() * TAU) * randf_range(3.0, 6.0)
			_run.swarm.spawn(&"robot" if randf() < 0.6 else &"fuse", at)
			_run.fx.ring(at, 1.5, Defs.ORANGE))


## A red line crosses the panel, then everything on the far side of it is thrown away.
func _cut() -> void:
	var hero := _run.hero.pos
	var middle := _run.panel.centre()
	var along := Vector2.from_angle(randf() * TAU)
	var point := hero.lerp(middle, 0.55)
	var side := along.orthogonal()
	if (hero - point).dot(side) < 0.0:
		side = -side
	var warn: float = [1.7, 1.45, 1.2][stage]
	_run.fx.strip(Fx.Mode.CUT, point - along * 60.0, point + along * 60.0, 0.6, Defs.RED, warn, 0.08)
	var doomed := point + side * 9.0
	_run.fx.strip(Fx.Mode.LANE, doomed - along * 40.0, doomed + along * 40.0, 18.0, Defs.RED, warn, 0.05)
	_run.hud.caption("\"CUT!\"", true)
	Sfx.play(&"panel_warn", -3.0)
	_busy = warn + 0.2
	_run.after(warn, func() -> void:
		if not foe.alive:
			return
		_run.panel.set_cut(point, side)
		_run.rig.shake(0.7)
		Sfx.play(&"pencil", 0.0, 0.8)
		Sfx.play(&"panel_close", -5.0)
		_run.after(3.2, _run.panel.clear_cut))


func _erase() -> void:
	_leap_to(_run.hero.pos, 0.9)
	for i: int in 2 + stage:
		var at := _run.hero.pos + Vector2.from_angle(randf() * TAU) * randf_range(3.0, 8.0)
		var wait := 0.9 + i * 0.3
		_run.fx.mark(Fx.Mode.DANGER, at, Vector2(7.0, 7.0), Defs.MAGENTA, wait)
		_run.after(wait, func() -> void:
			if foe.alive:
				_impact(at, 3.5))


func _rain() -> void:
	_busy = 0.8
	_run.hud.caption("\"Red ink. ALL of it.\"", true)
	for i: int in 12 + stage * 6:
		_run.after(0.15 + i * 0.11, func() -> void:
			if not foe.alive:
				return
			var at := _run.hero.pos if i % 4 == 0 else _run.panel.random_point(1.0)
			_run.fx.mark(Fx.Mode.DANGER, at, Vector2(4.4, 4.4), Defs.RED, 0.9)
			_run.after(0.9, func() -> void:
				_run.fx.pow_burst(at, 2.4, Defs.RED)
				_run.fx.splat(at, 4.0, Defs.RED)
				Sfx.play(&"inkbomb_splat", -8.0, 1.0, 60)
				if _run.hero.pos.distance_to(at) < 2.2 + Hero.RADIUS:
					_run.hero.hurt(foe.damage * 0.7, _attack("rain"))))
