extends Node
## Combat, page and ending rules, driven through the real run without saving.

var _bad := 0
var _run: Run


func _check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		print("BAD ", message)
		_bad += 1


func _ready() -> void:
	Save.persist = false
	Save.ranks.clear()
	seed(42)
	var only: PackedStringArray = []
	var shard_idx := -1
	var shard_total := 0
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--only="):
			only = arg.get_slice("=", 1).split(",", false)
		elif arg.begins_with("--shard="):
			var parts := arg.get_slice("=", 1).split("/", false)
			if parts.size() == 2 and parts[0].is_valid_int() and parts[1].is_valid_int():
				shard_idx = parts[0].to_int()
				shard_total = parts[1].to_int()
			else:
				_check(false, "Invalid --shard argument: " + arg)
	var cases: Dictionary[String, Callable] = {
		"ultimate": _ultimate,
		"ult_halftone": _ult_halftone,
		"ult_ampere": _ult_ampere,
		"ult_moth": _ult_moth,
		"ult_granite": _ult_granite,
		"powers": _powers,
		"fuse": _fuse,
		"death": _death,
		"late_win": _late_win,
		"ending": _ending,
		"page_turn": _page_turn,
		"primate": _primate,
		"beam": _beam,
	}
	var all_names: Array[String] = []
	for name: String in cases:
		all_names.append(name)
	all_names.append("controls")
	for name: String in only:
		_check(all_names.has(name), "Unknown --only case: " + name)
	if shard_total > 0:
		_check(shard_idx >= 0 and shard_idx < shard_total, "Invalid --shard index: %d/%d" % [shard_idx, shard_total])
	var run_names: Array[String] = []
	for i: int in all_names.size():
		var name := all_names[i]
		if not only.is_empty() and not only.has(name):
			continue
		if shard_total > 0 and i % shard_total != shard_idx:
			continue
		run_names.append(name)
	for name: String in run_names:
		if name == "controls":
			await _controls()
			continue
		_start()
		cases[name].call()
		_run.fx.finish(0.0)
		get_tree().paused = false
		_run.free()
	print("RULES bad=", _bad)
	get_tree().quit(_bad)


func _start(hero: StringName = &"halftone") -> void:
	Save.hero_id = hero
	_run = preload("res://run/run.tscn").instantiate() as Run
	add_child(_run)
	_run.set_process(false)
	_run.fx.begin(0.0)
	_run.swarm.clear()


## Runs the whole game for a while, with no villains but the ones already there.
func _play(seconds: float, step: float = 0.02) -> void:
	for i: int in roundi(seconds / step):
		_run._spawn_wait = 9.0
		_run._process(step)


func _boss(id: StringName, offset: Vector2) -> Foe:
	var f := _run.swarm.spawn_boss(id, _run.hero.pos + offset)
	_run.swarm._index()
	return f


func _loss(f: Foe, hit: Callable) -> float:
	var before := f.hp
	hit.call()
	return before - f.hp


## A fresh street with a hero who has no powers of their own, so only the ultimate does anything.
func _restart(hero: StringName) -> void:
	_run.free()
	_start(hero)
	_run.hero.powers.clear()
	_run.city.blockers.clear()
	_run.city._grid.clear()
	_run.hero.look(Vector2(6, 0))


## Tough enough to survive, and rooted to the spot.
func _dummy(offset: Vector2) -> Foe:
	var f := _run.swarm.spawn(&"goon", _run.hero.pos + offset)
	f.max_hp = 1.0e6
	f.hp = f.max_hp
	f.speed = 0.0
	_run.swarm._index()
	return f


## Plays an ultimate while the hero walks `steer` for each moment.
func _perform(seconds: float, steer: Callable) -> void:
	_run.ultimates.unleash()
	for i: int in roundi(seconds / 0.02):
		_run._spawn_wait = 9.0
		_run.time += 0.02
		_run.fx.begin(0.02)
		_run.hero.steer = steer.call(i * 0.02)
		_run.hero.tick(0.02)
		_run.swarm.tick(0.02)
		_run.ultimates.tick(0.02)
		_run.shots.tick(0.02)


func _stand(_t: float) -> Vector2:
	return Vector2.ZERO


func _ult_halftone() -> void:
	_restart(&"halftone")
	var ahead := _dummy(Vector2(5, 0))
	var bystander := _dummy(Vector2(40, 0))
	var behind := _dummy(Vector2(-5, 0))
	var from := ahead.pos
	_perform(0.3, _stand)
	bystander.pos = ahead.pos + ahead.toss.vel.normalized() * 1.5 if ahead.toss else bystander.pos
	_check(ahead.toss != null and ahead.hp == ahead.max_hp, "Full Bleed should carry villains off before it hurts them")
	for i: int in 50:
		_run.swarm.tick(0.02)
	_check(ahead.pos.distance_to(from) > 8.0 and ahead.hp < ahead.max_hp, "A thrown villain should land far away, hurt")
	_check(ahead.toss == null and ahead.height == 0.0, "A thrown villain should come back down")
	_check(bystander.hp < bystander.max_hp, "A thrown villain should bowl others over")
	_check(behind.hp == behind.max_hp, "Full Bleed should only hit where the hero aims")


func _ult_ampere() -> void:
	_restart(&"ampere")
	# She runs a circle about 5 metres across the middle, starting at its left edge.
	var inside := _dummy(Vector2(0, 5))
	var outside := _dummy(Vector2(0, -6))
	_perform(3.2, func(t: float) -> Vector2: return Vector2.from_angle(t * 2.4))
	_check(inside.hp < inside.max_hp and inside.stun > 0.0, "Closing the live wire should fry villains inside")
	_check(outside.hp == outside.max_hp, "Blackout should spare villains outside the wire")
	_run.ultimates.stop()
	_check(_run.hero.pace == 1.0, "Lady Ampere should slow down after Blackout")
	_restart(&"ampere")
	inside = _dummy(Vector2(0, 5))
	_perform(5.2, func(_t: float) -> Vector2: return Vector2.RIGHT)
	_check(inside.hp == inside.max_hp, "A wire that never closes should only hurt what touches it")
	_check(_run.ultimates.act == null and _run.hero.pace == 1.0, "Blackout should end by itself")


func _ult_moth() -> void:
	_restart(&"moth")
	var goon := _run.swarm.spawn(&"goon", _run.hero.pos + Vector2(-7, 0))
	goon.max_hp = 1.0e6
	goon.hp = goon.max_hp
	var boss := _boss(&"tyrant", Vector2(0, 18))
	_perform(4.5, _stand)
	var lamp := _run.swarm.lamp
	_check(goon.pos.distance_to(lamp) < 2.5, "Lamplight should draw villains past the hero to the lamp")
	_check(goon.lured and not boss.lured, "Lamplight should not fool bosses")
	_run.hero.shielded = 0.0
	_run.hero.pos = goon.pos
	_run.swarm.tick(0.02)
	_check(_run.hero.hp == _run.hero.max_hp(), "A lured villain should not hurt a hero who brushes past")
	_run.hero.stats[Defs.Stat.CRIT] = 0.0
	_check(_loss(goon, func() -> void: _run.swarm.hurt(goon, 100.0, &"test")) >= 179.0, "Hits on a lured villain should be critical")
	_perform(7.2, _stand)
	_run.swarm.tick(0.02)
	_check(not goon.lured, "Villains should lose interest once the lamp goes out")


func _ult_granite() -> void:
	_restart(&"granite")
	var near := _dummy(Vector2(3, 0))
	var far := _dummy(Vector2(16, 0))
	_perform(3.0, _stand)
	_check(near.hp == near.max_hp and _run.hero.size > 2.0, "A giant standing still should not shake the street")
	_perform(3.0, func(_t: float) -> Vector2: return Vector2.RIGHT)
	_check(near.hp < near.max_hp and far.hp < far.max_hp, "Every step of a giant should hurt villains underfoot")
	_run.ultimates.stop()
	_check(_run.hero.size == 1.0, "Gran Granite should shrink back")


func _ultimate() -> void:
	var boss := _boss(&"tyrant", Vector2(4, 0))
	_run.hero.shielded = 3.0
	var power := 74.0 * (1.0 + _run.hero.stat(Defs.Stat.MIGHT))
	var punch := _loss(boss, func() -> void:
		_run.ultimates.unleash()
		_run.shots.tick(0.05))
	_check(punch > 0.0 and punch < power * 3.0 * 0.4 * 2.21 and boss.toss == null, "Bosses should shrug off most of an ultimate and stay put")
	_check(_run.hero.shielded == 3.0, "An ultimate should not shorten a longer shield")
	_run.hero.stats[Defs.Stat.CRIT] = 0.0
	_check(_loss(boss, func() -> void: _run.swarm.hurt(boss, 100.0, &"test")) > 89.0, "Ordinary hits should land in full during an ultimate")
	var goon := _run.swarm.spawn(&"brute", _run.hero.pos + Vector2(2, 0))
	goon.stun = 2.5
	_run.swarm._index()
	_run.powers.quake(_run.hero.pos, 5.0, 1.0, &"stomp", 0.8)
	_check(goon.stun == 2.5, "A short stun should not cut a long one short")


func _powers() -> void:
	var hero := _run.hero
	hero.powers = {&"bolt": 1} as Dictionary[StringName, int]
	hero.gear[&"magnifier"] = 5
	hero.recalc()
	hero.look(Vector2(6, 0))
	_run.swarm.spawn(&"brute", hero.pos + Vector2(6, 0))
	var far := _run.swarm.spawn(&"brute", hero.pos + Vector2(15, 0))
	_run.swarm._index()
	_check(_loss(far, func() -> void: _run.powers.tick(0.4)) > 0.0, "Area should stretch Chain Lightning's jumps")
	_run.swarm.clear()
	var first := _run.swarm.spawn(&"brute", hero.pos + Vector2(3, 0))
	var second := _run.swarm.spawn(&"brute", hero.pos + Vector2(3, 6))
	_run.swarm._index()
	var star := _run.shots.fire(Shots.Kind.STAR, &"test", hero.pos, Vector2(23, 0), 1.0, 0.4, 1.32, 4)
	star.homing = true
	for i: int in 80:
		_run.shots.tick(0.016)
	_check(first.hp < first.max_hp and second.hp < second.max_hp, "A homing star should move on to a fresh villain")


func _fuse() -> void:
	var fuse := _run.swarm.spawn(&"fuse", _run.hero.pos + Vector2(1.8, 0))
	_run.swarm.tick(0.02)
	_check(fuse.action > 0.0, "A fuse beside the hero should light")
	var lit := fuse.pos
	fuse.stun = 2.5
	fuse.knock = Vector2(20, 0)
	for i: int in 45:
		_run.swarm.tick(0.02)
	_check(not fuse.alive, "A stunned fuse should still blow when its warning ends")
	_check(fuse.pos.distance_to(lit) < 0.6, "A lit fuse should blow inside its warning")
	_check(_run.swarm.kills == 0, "A fuse blowing itself up is not a KO")


func _death() -> void:
	var hero := _run.hero
	_run.crisis.civilians[0].pos = hero.pos + Vector2(1, 0)
	_run.crisis.civilians[0].progress = 0.9
	_run._give_up()
	_run.pickups.drop(Pickups.Kind.HOTDOG, hero.pos)
	_play(1.0)
	_check(hero.hp == 0.0, "A dead hero should not heal")
	_check(_run.crisis.rescued == 0, "A dead hero should not rescue anyone")
	_check(_run.pickups.items.any(func(i: Pickups.Item) -> bool: return i.kind == Pickups.Kind.HOTDOG), "A dead hero should not collect anything")
	_check(not _run.powers.visible, "Shields and sidekicks should go with the hero")


func _late_win() -> void:
	var editor := _boss(&"editor", Vector2(6, 0))
	_run._give_up()
	_run.swarm.hurt(editor, 1.0e9, &"test")
	_check(not _run.won, "A dead hero should not win")


func _ending() -> void:
	var guest := _boss(&"tyrant", Vector2(-9, 0))
	var editor := _boss(&"editor", Vector2(4, 0))
	_run.hero.gain_xp(500.0)
	_run.swarm.hurt(editor, 1.0e9, &"test")
	_play(3.0)
	_check(_run.won and not guest.alive, "Beating The Editor should end the issue")
	_check(_run.swarm.bosses.is_empty(), "No boss bar should outlive the issue")
	_check(not _run._modal_open, "Nothing should interrupt the ending")


func _page_turn() -> void:
	_run.page = 5
	var tyrant := _boss(&"tyrant", Vector2(9, 0))
	tyrant.brain._call_help()
	_run.swarm.hurt(tyrant, 1.0e9, &"test")
	_run.pickups.items.clear()
	_run.panel.rect_a = Vector4(_run.hero.pos.x + 30.0, _run.hero.pos.y, 5, 5)
	_run.hero.hp = 5.0
	_run.hero.gutter_time = 2.0
	_run._turn_page()
	var hp := _run.hero.hp
	for i: int in 70:
		_run.time += 0.02
		_run._run_later()
		_run.hero.tick(0.02)
	_check(_run.hero.hp >= hp, "The gutter should not hurt while the page turns")
	_check(_run.swarm.foes.is_empty(), "A beaten boss should not call for help")


func _primate() -> void:
	var boss := _boss(&"primate", Vector2(0, -8))
	boss.hp = boss.max_hp * 0.3
	_run.hero.shielded = 999.0
	boss.brain._check_stage()
	boss.brain._start(Vector2.DOWN)
	var leaps := 0
	var up := true
	for i: int in 200:
		_run.time += 0.02
		_run._run_later()
		boss.brain._rest = 9.0
		boss.brain.tick(0.02, Vector2.RIGHT, 1.0)
		if boss.brain._jump > 0.0 and not up:
			leaps += 1
		up = boss.brain._jump > 0.0
	_check(leaps == 1, "An angry Professor should leap once more, not forever (%d)" % leaps)


func _beam() -> void:
	var boss := _boss(&"tyrant", Vector2(-35, 0))
	boss.brain._sweep_time = 1.0
	boss.brain._sweep_angle = 0.0
	boss.brain._beam(0.0)
	_check(_run.hero.hp == _run.hero.max_hp(), "The beam should not hurt past its end")
	boss.pos.x += 10.0
	boss.brain._beam(0.0)
	_check(_run.hero.hp < _run.hero.max_hp(), "The beam should hurt along its length")


func _controls() -> void:
	var pad_actions: Array[StringName] = []
	pad_actions.append_array(Settings.ACTIONS)
	pad_actions.append_array([&"aim_left", &"aim_right", &"aim_up", &"aim_down"] as Array[StringName])
	for action: StringName in pad_actions:
		var has_pad := false
		for e: InputEvent in InputMap.action_get_events(action):
			if e is InputEventJoypadButton or e is InputEventJoypadMotion:
				has_pad = true
				_check(e.device == -1, "Any gamepad should work for " + action)
		if action != &"fullscreen":
			_check(has_pad, "Gamepad binding should exist for " + action)
	_start()
	var rerolled: Array[int] = [0]
	var offers: Array[Draft.Offer] = Draft.options(_run.hero, 3)
	_run.hud.show_draft(offers, 1, func(_o: Draft.Offer) -> void: pass, func() -> void: rerolled[0] += 1)
	await get_tree().process_frame
	_press(KEY_R)
	await get_tree().process_frame
	_check(rerolled[0] == 1, "The Reroll key should reroll")
	_run.hud.show_draft(offers, 0, func(_o: Draft.Offer) -> void: pass, func() -> void: rerolled[0] += 1)
	await get_tree().process_frame
	_press(KEY_R)
	await get_tree().process_frame
	_check(rerolled[0] == 1, "The Reroll key should do nothing with no rerolls left")
	_run.hud._close()
	MenuMouse.active = false
	var steps: Array[int] = []
	var stepper := Stepper.make(["A", "B", "C", "D", "E", "F", "G", "H"], 0, func(i: int) -> void: steps.append(i))
	add_child(stepper)
	stepper.grab_focus()
	for push: float in [0.55, 0.7, 0.85, 1.0, 0.9, 0.0] as Array[float]:
		var e := InputEventJoypadMotion.new()
		e.axis = JOY_AXIS_LEFT_X
		e.axis_value = push
		Input.parse_input_event(e)
		await get_tree().process_frame
	_check(steps == ([1] as Array[int]), "One flick of the stick should move one step (%s)" % [steps])
	_run.free()


func _press(code: Key) -> void:
	for down: bool in [true, false] as Array[bool]:
		var e := InputEventKey.new()
		e.keycode = code
		e.pressed = down
		Input.parse_input_event(e)
