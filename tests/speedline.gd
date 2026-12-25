extends Node
## Verifies Speedline's interactive Shift-dash kit: no auto-fire, upgradeable dash damage/cooldown,
## landing marks, Mark Rend reset, dash KO reset, whiff cooldown, Afterburn echo, exclusive draft, and HYPER-BLITZ.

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
	_check_no_auto_fire()
	_check_dash_upgrade_scaling()
	_check_dash_ko_reset_and_landing_mark()
	_check_dash_mark_reset()
	_check_dash_whiff()
	_check_afterburn_echo()
	_check_exclusive_draft()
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
		_run.powers.tick(dt)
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
	_check(hero.def.dash_power == &"tag", "expected dash_power == tag")
	_check(hero.def.dash_resets_on_mark, "expected dash_resets_on_mark == true")
	_check(hero.def.dash_aims, "expected dash_aims == true")


func _check_no_auto_fire() -> void:
	var hero := _run.hero
	_run.swarm.clear()
	hero.pos = Vector2.ZERO
	hero.steer = Vector2.ZERO
	hero.look(Vector2(6.0, 0.0))
	var foe := _run.swarm.spawn(&"brute", Vector2(5.0, 0.0))
	foe.hp = 500.0
	foe.max_hp = 500.0
	_run.swarm._index()
	_step(2.0, 0.05)
	_check(foe.hp == 500.0 and foe.mark == 0.0, "Speed Dash auto-fired without pressing Leap (hp=%s mark=%s)" % [foe.hp, foe.mark])


func _check_dash_upgrade_scaling() -> void:
	var hero := _run.hero
	hero.powers[&"tag"] = 1
	var cd_lv1 := hero.dash_cooldown_max()
	var dmg_lv1 := _dash_damage_against_brute()
	hero.powers[&"tag"] = 5
	var cd_lv5 := hero.dash_cooldown_max()
	var dmg_lv5 := _dash_damage_against_brute()
	hero.powers[&"tag"] = 1
	_check(cd_lv5 < cd_lv1 * 0.6, "Speed Dash cooldown did not drop with upgrades (lv1=%s lv5=%s)" % [cd_lv1, cd_lv5])
	_check(dmg_lv5 > dmg_lv1 * 2.0, "Speed Dash damage did not scale with upgrades (lv1=%s lv5=%s)" % [dmg_lv1, dmg_lv5])


func _dash_damage_against_brute() -> float:
	var hero := _run.hero
	_run.swarm.clear()
	hero.pos = Vector2.ZERO
	hero.steer = Vector2.ZERO
	hero.look(Vector2(6.0, 0.0))
	hero.leap_wait = 0.0
	var foe := _run.swarm.spawn(&"brute", Vector2(3.5, 0.0))
	foe.hp = 1000.0
	foe.max_hp = 1000.0
	_run.swarm._index()
	hero.leap()
	_step(hero.def.dash_time + 0.04, 0.02)
	return 1000.0 - foe.hp


func _check_dash_ko_reset_and_landing_mark() -> void:
	var hero := _run.hero
	_run.swarm.clear()
	hero.pos = Vector2.ZERO
	hero.steer = Vector2.ZERO
	hero.look(Vector2(6.0, 0.0))
	hero.leap_wait = 0.0
	hero.dash_chain = 0
	var goon := _run.swarm.spawn(&"goon", Vector2(3.5, 0.0))
	goon.hp = 16.0
	goon.max_hp = 16.0
	var landing_spot := Vector2(hero.def.dash_time * Defs.powers[&"tag"].levels[0].speed, 0.0)
	var bystander := _run.swarm.spawn(&"brute", landing_spot + Vector2(0.0, 2.2))
	bystander.hp = 500.0
	bystander.max_hp = 500.0
	_run.swarm._index()
	hero.leap()
	_step(hero.def.dash_time + 0.04, 0.02)
	_check(not goon.alive, "Speed Dash did not KO goon in path")
	_check(hero.leap_wait <= 0.0, "Dash KO did not reset leap_wait (%s)" % hero.leap_wait)
	_check(bystander.mark > 0.0, "Landing shockwave did not mark surviving nearby villain")


func _check_dash_mark_reset() -> void:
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
	_check(dealt > Defs.powers[&"tag"].levels[0].damage * 1.3, "dash through marked target did not apply Rend bonus (dealt=%s)" % dealt)
	_check(hero.leap_wait <= 0.0, "dash through marked target did not reset leap_wait (%s)" % hero.leap_wait)
	_check(hero.dash_chain == 1, "dash through marked target did not set dash_chain=1 (%d)" % hero.dash_chain)
	_check(hero.hp > hero_hp_before, "dash mark reset did not heal hero")
	_check(hero.shielded > 0.0, "dash mark reset did not grant brief shield")
	_check(hero.ult > 0.0, "dash mark reset did not grant ultimate charge")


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


func _check_afterburn_echo() -> void:
	var hero := _run.hero
	hero.powers[&"tag"] = Defs.MAX_LEVEL + 1
	_run.swarm.clear()
	hero.pos = Vector2.ZERO
	hero.steer = Vector2.ZERO
	hero.look(Vector2(6.0, 0.0))
	hero.leap_wait = 0.0
	var foe := _run.swarm.spawn(&"brute", Vector2(3.5, 0.0))
	foe.hp = 1000.0
	foe.max_hp = 1000.0
	_run.swarm._index()
	hero.leap()
	_step(hero.def.dash_time + 0.02, 0.02)
	var hp_after_dash := foe.hp
	_step(0.24, 0.02)
	_check(foe.hp < hp_after_dash, "Afterburn delayed afterimage echo did not hit corridor (after_dash=%s after_echo=%s)" % [hp_after_dash, foe.hp])
	hero.powers[&"tag"] = 1


func _check_exclusive_draft() -> void:
	var dummy := Hero.new()
	dummy.def = Defs.heroes[&"halftone"]
	dummy.powers[&"punch"] = 1
	for i: int in 25:
		for o: Draft.Offer in Draft.options(dummy, 3):
			_check(not (o.kind == Draft.Kind.POWER and o.id == &"tag"), "Halftone was offered Speedline-exclusive Speed Dash")
	dummy.free()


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
