class_name Crisis
extends Node3D
## Reasons to leave the safe part of the page: civilians in trouble and the four colour plates.

const RESCUE_TIME := 2.2
const RESCUE_REACH := 3.4
const CALL_DELAY := 1.5  # lets the page-opening fanfare finish first
const PLATE_ORDER: Array[StringName] = [&"plate_c", &"plate_m", &"plate_y", &"plate_k"]
const PLATE_TEXT: Dictionary[StringName, String] = {
	&"plate_c": "CYAN PLATE! +15% attack speed. The blues are back!",
	&"plate_m": "MAGENTA PLATE! +20% damage. Everything looks angrier!",
	&"plate_y": "YELLOW PLATE! +10% speed, +50% pickup range. Sunshine!",
	&"plate_k": "KEY PLATE! +12% crits, +1.5 armour. Proper black ink!",
}


class Civilian:
	extends RefCounted
	var pos: Vector2
	var progress := 0.0
	var cheer := 0.0
	var phase := 0.0
	var gone := false


var civilians: Array[Civilian] = []
var plate_id: StringName = &""
var plate_pos := Vector2.ZERO
var rescued := 0

var _run: Run
var _batch: SpriteBatch
var _plate: Sprite3D
var _ink := Vector4(0.12, 0.12, 0.12, 0.0)
var _mono := false
var _voice: AudioStreamPlayer3D
var _ear: AudioListener3D
var _call_in := INF


func setup(run: Run) -> void:
	_run = run
	_batch = SpriteBatch.new()
	add_child(_batch)
	_batch.setup(load("res://assets/sprites/civilian.png") as Texture2D, 192, 2, 12, 5.0)
	_plate = Sprite3D.new()
	_plate.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_plate.visible = false
	_plate.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(_plate)
	_voice = AudioStreamPlayer3D.new()
	_voice.stream = load("res://assets/audio/sfx/help.wav") as AudioStream
	_voice.bus = &"SFX"
	_voice.unit_size = 24.0
	_voice.volume_db = -9.0
	_voice.max_db = -3.0
	_voice.panning_strength = 1.8  # times the project's 0.5, so nearly hard left and right
	_voice.attenuation_filter_cutoff_hz = 20500.0  # off: distance must not muffle the words
	add_child(_voice)
	_ear = AudioListener3D.new()  # at the hero, not the camera, so left and right are the hero's
	add_child(_ear)
	_ear.make_current()
	_push_ink()


func open_page(amount: int, with_plate: bool) -> void:
	civilians.clear()
	_call_in = CALL_DELAY
	for i: int in amount:
		var c := Civilian.new()
		c.pos = _run.city.open_spot(_run.hero.pos, 17.0, 36.0)
		c.phase = randf() * 8.0
		civilians.append(c)
	if with_plate and plate_id == &"":
		for id: StringName in PLATE_ORDER:
			if not _run.hero.plates.has(id):
				plate_id = id
				break
	if plate_id != &"":
		plate_pos = _run.city.open_spot(_run.hero.pos, 26.0, 44.0)
		_plate.texture = Defs.icon(plate_id)
		_plate.pixel_size = 2.2 / _plate.texture.get_width()
		_plate.visible = true
		for i: int in 5:
			_run.swarm.spawn(&"goon" if _run.page < 4 else &"robot", plate_pos + Vector2.from_angle(i * TAU / 5.0) * 3.5)


## The panel is closing. Anyone not rescued slips out between the pages.
func close_page() -> void:
	for c: Civilian in civilians:
		if c.cheer <= 0.0:
			c.gone = true
			_run.fx.debris(Vector3(c.pos.x, 1, c.pos.y), Defs.PAPER, 10, 3.0)
	_plate.visible = false
	_voice.stop()


func set_mono(on: bool) -> void:
	_mono = on
	_push_ink()


func plate_active() -> bool:
	return _plate.visible


func tick(delta: float) -> void:
	_batch.begin()
	var keep := 0
	var caller: Civilian = null
	var caller_d := INF
	for c: Civilian in civilians:
		if c.gone:
			continue
		c.phase += delta * 9.0
		var row := 0
		if c.cheer > 0.0:
			row = 1
			c.cheer -= delta
			c.gone = c.cheer <= 0.0
		else:
			var d := _run.hero.pos.distance_to(c.pos)
			var close := d < RESCUE_REACH
			c.progress = clampf(c.progress + (delta if close else -delta * 0.4) / RESCUE_TIME, 0.0, 1.0)
			var wide := RESCUE_REACH * 2.0
			_run.fx.draw_shape(Fx.Mode.AURA, Vector3(c.pos.x, 0.05, c.pos.y), 0.0, Vector2(wide, wide), Defs.CYAN, 0.0, c.progress)
			if c.progress >= 1.0:
				_rescue(c)
			elif not close and d < caller_d:
				caller = c
				caller_d = d
		_batch.push(Vector3(c.pos.x, 0, c.pos.y), 1.0, int(c.phase) % 8, row, 1.0, 0.0, Color.WHITE)
		_run.fx.draw_shape(Fx.Mode.SHADOW, Vector3(c.pos.x, 0.035, c.pos.y), 0.0, Vector2(0.95, 0.62), Color.BLACK, 0.0)
		civilians[keep] = c
		keep += 1
	civilians.resize(keep)
	_batch.finish()
	_call(delta, caller)
	if _plate.visible:
		var t := _run.time
		_plate.position = Vector3(plate_pos.x, 1.3 + sin(t * 3.0) * 0.15, plate_pos.y)
		_run.fx.draw_shape(Fx.Mode.AURA, Vector3(plate_pos.x, 0.05, plate_pos.y), 0.0, Vector2(4, 4) * (1.0 + sin(t * 5.0) * 0.06), Color.WHITE, 0.0)
		if _run.hero.pos.distance_to(plate_pos) < 1.7:
			_take_plate()


## One shout per page, however many civilians there are. It comes from the nearest, so the sound leads the hero to them.
func _call(delta: float, caller: Civilian) -> void:
	_ear.position = Vector3(_run.hero.pos.x, 1.0, _run.hero.pos.y)
	_call_in -= delta
	if _call_in > 0.0:
		return
	_call_in = INF
	if caller == null:
		return
	_voice.position = Vector3(caller.pos.x, 1.0, caller.pos.y)
	_voice.pitch_scale = randf_range(0.95, 1.05)
	_voice.play()


func _rescue(c: Civilian) -> void:
	c.cheer = 1.6
	rescued += 1
	_run.fx.word(&"rescued", Vector3(c.pos.x, 1.6, c.pos.y), 1.2, true)
	_run.fx.ring(c.pos, 5.0, Defs.CYAN, 0.5)
	Sfx.play(&"rescue", -4.0)
	_run.hero.heal(12.0)
	_run.hero.charge(0.3)
	_run.add_coins(3)
	_run.pickups.drop(Pickups.Kind.BOX, c.pos + (_run.hero.pos - c.pos) * 0.4, true)


func _take_plate() -> void:
	var id := plate_id
	plate_id = &""
	_plate.visible = false
	_run.hero.plates[id] = true
	_run.hero.recalc()
	_run.hud.caption(PLATE_TEXT[id])
	_run.fx.ring(_run.hero.pos, 16.0, Color.WHITE, 0.8)
	_run.rig.shake(0.5)
	Sfx.play(&"plate")
	var goal := _ink
	goal[PLATE_ORDER.find(id)] = 1.0
	var tween := create_tween()
	tween.tween_method(func(v: Vector4) -> void:
		_ink = v
		_push_ink(), _ink, goal, 1.1).set_trans(Tween.TRANS_BACK)


func _push_ink() -> void:
	RenderingServer.global_shader_parameter_set(&"plates", Vector4(-1, -1, -1, -1) if _mono else _ink)
