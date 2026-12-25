extends Node
## Verifies Speedline's kit: unlocked roster, Speed Tags mark, dash-reset Rend loop, whiff cooldown, and Hyper-Blitz ultimate.

var _bad := 0
var _run: Run


func _ready() -> void:
	Save.persist = false
	_check_unlocked()
	Save.hero_id = &"speedline"
	_run = (load("res://run/run.tscn") as PackedScene).instantiate() as Run
	add_child(_run)
	_run.set_process(false)
	_run.note.quota = 0.0
	_run.phase_left = 999.0
	_check_spawn()
	_check_tag_power()
	_check_dash_reset()
	_check_dash_whiff()
	_check_ultimate()
	print("SPEEDLINE bad=", _bad)
	get_tree().quit(_bad)


func _check(ok: bool, msg: String) -> void:
	if not ok:
		_bad += 1
		print("BAD ", msg)


func _step(seconds: float, dt: float = 0.02) -> void:
	var steps := ceili(seconds / dt)
	for i: int in steps:
		_run.time += dt
		_run._run_later()
		_run.fx.begin(dt)
		_run.hero.tick(dt)
		_run.swarm.tick(dt)
		_run.fx.finish(dt)


func _check_unlocked() -> void:
	var expected: Array[StringName] = [&"halftone", &"ampere", &"moth", &"granite", &"speedline"]
	for id: StringName in expected:
		_check(Defs.heroes.has(id), "missing hero def %s" % id)
		var is_open: bool = Save.unlocked.get(id, false)
		_check(is_open, "hero %s not unlocked by default" % id)


func _check_spawn() -> void:
	var hero := _run.hero
	_check(hero.def.id == &"speedline", "expected speedline hero, got %s" % hero.def.id)
	var tag_level: int = hero.powers.get(&"tag", 0)
	_check(tag_level == 1, "expected starting power tag at level 1, got %s" % [hero.powers])
	_check(hero.def.dash_resets_on_mark, "expected dash_resets_on_mark == true")
	_check(hero.def.dash_aims, "expected dash_aims == true")
	_check(hero.def.dash_slice_width > 0.0, "expected dash_slice_width > 0")


func _check_tag_power() -> void:
	var hero := _run.hero
	_run.swarm.clear()
	hero.pos = Vector2.ZERO
	hero.look(Vector2(6.0, 0.0))
	var front := _run.swarm.spawn(&"brute", Vector2(6.0, 0.0))
	var back := _run.swarm.spawn(&"brute", Vector2(-6.0, 0.0))
	_run.swarm._index()
	var fired := _run.powers._tag(Defs.powers[&"tag"].levels[0])
	_check(fired, "Speed Tags did not fire at front target")
	_check(front.hp < front.max_hp, "Speed Tags did not damage front target")
	_check(front.mark > 0.0, "Speed Tags did not mark front target")
	_check(back.hp == back.max_hp and back.mark == 0.0, "Speed Tags hit or marked target behind hero")


func _check_dash_reset() -> void:
	var hero := _run.hero
	_run.swarm.clear()
	hero.pos = Vector2.ZERO
	hero.steer = Vector2.ZERO
	hero.look(Vector2(6.0, 0.0))
	hero.hp = hero.max_hp() - 20.0
	hero.shielded = 0.0
	hero.ult = 0.0
	hero.leap_wait = 0.0
	hero.dash_chain = 0
	var foe := _run.swarm.spawn(&"brute", Vector2(3.5, 0.0))
	foe.hp = 500.0
	foe.max_hp = 500.0
	_run.swarm.mark(foe, 5.0)
	_run.swarm._index()
	var hp_before := foe.hp
	var hero_hp_before := hero.hp
	hero.leap()
	_step(hero.def.dash_time + 0.06, 0.02)
	var dealt := hp_before - foe.hp
	_check(foe.mark == 0.0, "dash through marked target did not consume mark (mark=%s)" % foe.mark)
	_check(dealt > Hero.LEAP_DAMAGE * 1.5, "dash through marked target did not apply Rend bonus (dealt=%s)" % dealt)
	_check(hero.leap_wait <= 0.0, "dash through marked target did not reset leap_wait (%s)" % hero.leap_wait)
	_check(hero.dash_chain == 1, "dash through marked target did not set dash_chain=1 (%d)" % hero.dash_chain)
	_check(hero.hp > hero_hp_before, "dash reset did not heal hero")
	_check(hero.shielded > 0.0, "dash reset did not grant brief shield")
	_check(hero.ult > 0.0, "dash reset did not grant ultimate charge")


func _check_dash_whiff() -> void:
	var hero := _run.hero
	_run.swarm.clear()
	hero.pos = Vector2.ZERO
	hero.steer = Vector2.ZERO
	hero.look(Vector2(6.0, 0.0))
	hero.leap_wait = 0.0
	var unmarked := _run.swarm.spawn(&"brute", Vector2(3.5, 0.0))
	unmarked.hp = 500.0
	unmarked.max_hp = 500.0
	_run.swarm._index()
	hero.leap()
	_step(hero.def.dash_time + 0.04, 0.02)
	_check(hero.leap_wait > 0.0, "whiffed dash unexpectedly reset leap_wait (%s)" % hero.leap_wait)


func _check_ultimate() -> void:
	var hero := _run.hero
	_run.swarm.clear()
	hero.pos = Vector2.ZERO
	hero.steer = Vector2.ZERO
	hero.leap_wait = 1.5
	var targets: Array[Foe] = []
	var hp_before := 0.0
	for i: int in 6:
		var spot := Vector2.from_angle(TAU * i / 6.0) * 8.0
		var f := _run.swarm.spawn(&"brute", spot)
		f.hp = 2000.0
		f.max_hp = 2000.0
		hp_before += f.hp
		targets.append(f)
	_run.swarm._index()
	_run.powers.ultimate()
	var moved_positions := 0
	var last_pos := hero.pos
	for step: int in 140:
		_step(0.02, 0.02)
		if hero.pos.distance_squared_to(last_pos) > 1.0:
			moved_positions += 1
			last_pos = hero.pos
	var hp_after := 0.0
	var marked_survivors := 0
	for f: Foe in targets:
		if f.alive:
			hp_after += f.hp
			if f.mark > 0.0:
				marked_survivors += 1
	_check(moved_positions >= 6, "HYPER-BLITZ did not hop across targets (hops=%d)" % moved_positions)
	_check(hp_after < hp_before, "HYPER-BLITZ did not damage targets (before=%s after=%s)" % [hp_before, hp_after])
	_check(marked_survivors > 0, "HYPER-BLITZ finale did not re-mark survivors")
	_check(hero.leap_wait <= 0.0, "HYPER-BLITZ finish did not clear leap_wait (%s)" % hero.leap_wait)
	_check(hero.alive, "hero died during HYPER-BLITZ")
	_check(absf(hero.pos.x) <= City.HALF and absf(hero.pos.y) <= City.HALF, "hero ended outside city bounds: %s" % hero.pos)
