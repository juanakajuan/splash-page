extends Node
## Drives a run with real input events and checks that the hero faces the cursor, whatever the feet are doing.

const SPOTS: Array[Vector2] = [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1), Vector2(0.7, -0.7)]

var _bad := 0
var _run: Run


func _ready() -> void:
	Save.persist = false
	_run = (load("res://run/run.tscn") as PackedScene).instantiate() as Run
	add_child(_run)
	_run.hero.shielded = 999.0
	for walk: Key in [KEY_NONE, KEY_A, KEY_D] as Array[Key]:
		_key(walk, true)
		for spot: Vector2 in SPOTS:
			await _point_at(spot * 220.0)
			_expect("mouse %s, walking %s" % [spot, OS.get_keycode_string(walk)], _run.hero.facing, spot)
		_key(walk, false)
	_stick(JOY_AXIS_RIGHT_X, -1.0)
	await _frames(3)
	_expect("right stick left", _run.hero.facing, Vector2.LEFT)
	_stick(JOY_AXIS_RIGHT_X, 0.0)
	_stick(JOY_AXIS_LEFT_X, 1.0)
	await _frames(3)
	_expect("left stick alone", _run.hero.facing, Vector2.RIGHT)
	_stick(JOY_AXIS_LEFT_X, 0.0)
	_turnaround()
	await _beam()
	await _cursor()
	print("AIM bad=", _bad)
	get_tree().quit(_bad)


## Swinging the aim once round shows every drawn direction in order, each the right way up the atlas.
func _turnaround() -> void:
	var hero := _run.hero
	var seen: Array[int] = []
	for degree: int in 360:
		# 0 is towards the camera, 90 is screen right.
		hero.look(Vector2(0, 5).rotated(-deg_to_rad(degree)))
		hero._turn_body(1.0)
		if seen.is_empty() or seen[-1] != hero._view:
			seen.append(hero._view)
		var off := absf(angle_difference(deg_to_rad(degree), hero._view * TAU / Hero.DIRECTIONS))
		if off > TAU / Hero.DIRECTIONS * 0.61:
			_bad += 1
			print("BAD turn: %d degrees shows view %d" % [degree, hero._view])
	var want: Array[int] = []
	want.assign(range(Hero.DIRECTIONS))
	want.append(0)
	if seen != want:
		_bad += 1
		print("BAD turn: views came in the order ", seen)
	for id: StringName in Defs.heroes:
		var atlas := load("res://assets/sprites/%s.png" % id) as Texture2D
		if atlas.get_size() != Vector2(384 * Hero.FRAMES * (2 if Defs.heroes[id].flies else 3), 384 * Hero.DIRECTIONS):
			_bad += 1
			print("BAD atlas: %s is %s" % [id, atlas.get_size()])


## The bullseye is for play and the glove for anything with buttons.
func _cursor() -> void:
	_expect_bullseye("in play", true)
	_run.pause_game()
	_expect_bullseye("paused", false)
	_run.hud._close()
	_expect_bullseye("back in play", true)
	_run.queue_free()
	await _run.tree_exited
	_expect_bullseye("after the run", false)


func _expect_bullseye(when: String, want: bool) -> void:
	if MouseCursor.aiming != want:
		_bad += 1
		print("BAD cursor %s: bullseye is %s" % [when, MouseCursor.aiming])


## A beam hurts the villain in front and leaves the closer one behind alone.
func _beam() -> void:
	await _point_at(Vector2(220, 0))
	_run.swarm.clear()
	var front := _run.swarm.spawn(&"brute", _run.hero.pos + Vector2(8, 0))
	var back := _run.swarm.spawn(&"brute", _run.hero.pos - Vector2(5, 0))
	_run.powers._shoot_beam(_run.hero.facing.angle(), Defs.powers[&"laser"].levels[0])
	if front.hp >= front.max_hp or back.hp < back.max_hp:
		_bad += 1
		print("BAD beam: front %s, back %s of %s" % [front.hp, back.hp, back.max_hp])


## Puts the cursor `offset` pixels from where the hero stands on screen, at the height shots fly.
func _point_at(offset: Vector2) -> void:
	for i: int in 3:
		var p := _run.hero.pos
		var event := InputEventMouseMotion.new()
		var spot := _run.rig.camera.unproject_position(Vector3(p.x, CameraRig.AIM_HEIGHT, p.y)) + offset
		# Events arrive in window pixels, which the stretch mode scales to the canvas.
		event.position = get_viewport().get_screen_transform() * spot
		event.global_position = event.position
		Input.parse_input_event(event)
		# With a real display Godot asks the pointer itself, so move that as well.
		get_viewport().warp_mouse(spot)
		await _frames(2)


func _expect(what: String, got: Vector2, want: Vector2) -> void:
	# The camera looks down at a slant, so a diagonal on screen is a steeper one on the ground.
	var ground := Vector2(want.x, want.y / sin(CameraRig.PITCH)).normalized() if what.begins_with("mouse") else want
	if absf(got.angle_to(ground)) > 0.15:
		_bad += 1
		print("BAD %s: faces %s, not %s" % [what, got, ground])


func _key(key: Key, down: bool) -> void:
	if key == KEY_NONE:
		return
	var event := InputEventKey.new()
	event.keycode = key
	event.pressed = down
	Input.parse_input_event(event)


func _stick(axis: JoyAxis, value: float) -> void:
	var event := InputEventJoypadMotion.new()
	event.axis = axis
	event.axis_value = value
	Input.parse_input_event(event)


func _frames(count: int) -> void:
	for i: int in count:
		await get_tree().process_frame
