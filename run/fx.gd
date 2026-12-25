class_name Fx
extends Node3D
## Every flat effect, sound-effect word, damage number and debris particle.

enum Mode { RING, ARC, PUDDLE, DANGER, LANE, BEAM, ZAP, SPLAT, ORB, AURA, CUT, STREAK, POW, SHADOW, AIM }

const CAP := 900
const SPLATS := 160
const STRIDE := 20
const WORDS: Array[StringName] = [&"pow", &"bam", &"zap", &"krak", &"wham", &"thoom", &"biff", &"splat", &"fwoosh", &"crunch", &"kaboom", &"rescued"]


class Mark:
	extends RefCounted
	var mode: Mode
	var pos: Vector3
	var angle: float
	var size: Vector2
	var colour: Color
	var param: float
	var age: float
	var life: float
	var spin: float
	## Where a splat was last drawn in the buffer. Splats never move, so in the same place only their age is new.
	var slot := -1


var _marks: Array[Mark] = []
var _splats: Array[Mark] = []
var _data := PackedFloat32Array()
var _count := 0
var _numbers: Array[Label3D] = []
var _number_age := PackedFloat32Array()
var _number_next := 0
var _words: Array[Sprite3D] = []
var _word_age := PackedFloat32Array()
var _word_size := PackedFloat32Array()
var _word_next := 0
var _word_wait := 0.0
var _textures: Dictionary[StringName, Texture2D] = {}

@onready var _shapes: MultiMeshInstance3D = $Shapes
@onready var _debris: GPUParticles3D = $Debris


func _ready() -> void:
	var quad := PlaneMesh.new()
	quad.size = Vector2.ONE
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/shape.gdshader")
	quad.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = CAP
	_shapes.multimesh = mm
	_shapes.custom_aabb = AABB(Vector3(-200, -5, -200), Vector3(400, 20, 400))
	_data.resize(CAP * STRIDE)
	for id: StringName in WORDS:
		_textures[id] = load("res://assets/words/%s.png" % id) as Texture2D
	var font := preload("res://assets/fonts/Bangers-Regular.ttf")
	for i: int in 90:
		var l := Label3D.new()
		l.font = font
		l.font_size = 72
		l.outline_size = 26
		l.outline_modulate = Defs.INK
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.no_depth_test = true
		l.render_priority = 4
		l.outline_render_priority = 3
		l.visible = false
		add_child(l)
		_numbers.append(l)
		_number_age.append(9.0)
	for i: int in 10:
		var s := Sprite3D.new()
		s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		s.no_depth_test = true
		s.render_priority = 6
		s.visible = false
		s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		add_child(s)
		_words.append(s)
		_word_age.append(9.0)
		_word_size.append(1.0)


func mark(mode: Mode, pos: Vector2, size: Vector2, colour: Color, life: float, angle: float = 0.0, param: float = 0.0, height: float = 0.06) -> Mark:
	var m := Mark.new()
	m.mode = mode
	m.pos = Vector3(pos.x, height, pos.y)
	m.size = size
	m.colour = colour
	m.life = life
	m.angle = angle
	m.param = param
	m.spin = randf()
	_marks.append(m)
	return m


func marks() -> Array[Mark]:
	return _marks


func ring(pos: Vector2, radius: float, colour: Color, life: float = 0.35) -> void:
	mark(Mode.RING, pos, Vector2(radius, radius) * 2.0, colour, life)


func pow_burst(pos: Vector2, radius: float, colour: Color, life: float = 0.28) -> void:
	mark(Mode.POW, pos, Vector2(radius, radius) * 2.0, colour, life, 0.0, 0.0, 0.8)


## A strip from a to b: beams, lightning, lanes, streaks, cut lines.
func strip(mode: Mode, a: Vector2, b: Vector2, width: float, colour: Color, life: float, height: float = 0.9) -> Mark:
	var d := b - a
	return mark(mode, (a + b) * 0.5, Vector2(maxf(d.length(), 0.01), width), colour, life, d.angle(), 0.0, height)


func splat(pos: Vector2, size: float, colour: Color) -> void:
	var m := Mark.new()
	m.mode = Mode.SPLAT
	m.pos = Vector3(pos.x, 0.02, pos.y)
	m.size = Vector2(size, size)
	m.colour = colour
	m.colour.a = 0.92
	m.life = 9.0
	m.spin = randf()
	m.angle = randf() * TAU
	_splats.append(m)
	if _splats.size() > SPLATS:
		_splats.pop_front()


func debris(pos: Vector3, colour: Color, amount: int, force: float) -> void:
	for i: int in amount:
		var v := Vector3(randf_range(-1, 1), randf_range(0.6, 1.8), randf_range(-1, 1)) * force
		var flags := GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY | GPUParticles3D.EMIT_FLAG_COLOR
		_debris.emit_particle(Transform3D(Basis.IDENTITY, pos), v, colour, Color.WHITE, flags)


func number(pos: Vector3, amount: float, crit: bool) -> void:
	if not Settings.now.numbers:
		return
	var l := _numbers[_number_next]
	_number_age[_number_next] = 0.0
	_number_next = (_number_next + 1) % _numbers.size()
	l.text = str(maxi(roundi(amount), 1)) + ("!" if crit else "")
	l.modulate = Defs.YELLOW if crit else Color.WHITE
	l.outline_modulate = Defs.RED if crit else Defs.INK
	l.pixel_size = 0.0125 if crit else 0.0082
	l.position = pos + Vector3(randf_range(-0.4, 0.4), 0.0, 0.0)
	l.visible = true


## A big hand-lettered sound effect. Rate limited unless forced.
func word(id: StringName, pos: Vector3, size: float = 1.0, forced: bool = false) -> void:
	if _word_wait > 0.0 and not forced:
		return
	_word_wait = 0.55
	var s := _words[_word_next]
	_word_age[_word_next] = 0.0
	_word_size[_word_next] = size
	_word_next = (_word_next + 1) % _words.size()
	s.texture = _textures[id]
	s.position = pos + Vector3(randf_range(-0.7, 0.7), 1.6, 0)
	s.rotation.z = randf_range(-0.2, 0.2)
	s.visible = true


## Immediate-mode shape for things that are redrawn every frame.
func draw_shape(mode: Mode, pos: Vector3, angle: float, size: Vector2, colour: Color, t: float, param: float = 0.0, spin: float = 0.0) -> void:
	if _count >= CAP:
		return
	var i := _count * STRIDE
	_count += 1
	var c := cos(angle)
	var s := sin(angle)
	_data[i] = c * size.x
	_data[i + 1] = 0.0
	_data[i + 2] = -s * size.y
	_data[i + 3] = pos.x
	_data[i + 4] = 0.0
	_data[i + 5] = 1.0
	_data[i + 6] = 0.0
	_data[i + 7] = pos.y
	_data[i + 8] = s * size.x
	_data[i + 9] = 0.0
	_data[i + 10] = c * size.y
	_data[i + 11] = pos.z
	var linear := colour.srgb_to_linear()
	_data[i + 12] = linear.r
	_data[i + 13] = linear.g
	_data[i + 14] = linear.b
	_data[i + 15] = colour.a
	_data[i + 16] = float(mode)
	_data[i + 17] = t
	_data[i + 18] = param
	_data[i + 19] = spin


func begin(delta: float) -> void:
	_count = 0
	_draw_splats(delta)


## Called last each frame, after everything else has queued its shapes.
func finish(delta: float) -> void:
	_word_wait -= delta
	_draw_marks(_marks, delta)
	_shapes.multimesh.buffer = _data
	_shapes.multimesh.visible_instance_count = _count
	for i: int in _numbers.size():
		if _number_age[i] < 0.6:
			_number_age[i] += delta
			_numbers[i].position.y += delta * 2.6 * (1.0 - _number_age[i] / 0.6)
			if _number_age[i] >= 0.6:
				_numbers[i].visible = false
	for i: int in _words.size():
		if _word_age[i] < 0.75:
			_word_age[i] += delta
			var t := _word_age[i] / 0.75
			var pop := 1.0 + 0.35 * maxf(1.0 - t * 5.0, 0.0) if t > 0.06 else t * 22.0
			_words[i].pixel_size = 4.0 / _words[i].texture.get_width() * _word_size[i] * pop
			_words[i].modulate.a = 1.0 - smoothstep(0.75, 1.0, t)
			if t >= 1.0:
				_words[i].visible = false


## Splats come first in the buffer, so nothing else ever writes to their places.
func _draw_splats(delta: float) -> void:
	var keep := 0
	for m: Mark in _splats:
		m.age += delta
		if m.age >= m.life:
			continue
		if m.slot == keep:
			_data[keep * STRIDE + 17] = m.age / m.life
			_count += 1
		else:
			m.slot = keep
			draw_shape(m.mode, m.pos, m.angle, m.size, m.colour, m.age / m.life, m.param, m.spin)
		_splats[keep] = m
		keep += 1
	_splats.resize(keep)


func _draw_marks(list: Array[Mark], delta: float) -> void:
	var keep := 0
	for m: Mark in list:
		m.age += delta
		if m.age < m.life:
			draw_shape(m.mode, m.pos, m.angle, m.size, m.colour, m.age / m.life, m.param, m.spin)
			list[keep] = m
			keep += 1
	list.resize(keep)
