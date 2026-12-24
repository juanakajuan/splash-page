class_name Panel2D
extends Node
## The comic panel: the part of the city that is currently inked.
## Owns the shader globals that draw it. Mirrors shaders/panel.gdshaderinc.

const NOWHERE := Vector4(0, 0, -1000, -1000)
const CITY := Vector4(0, -6, 76, 68)
const LIMIT := 40.0

var rect_a := CITY
var rect_b := NOWHERE
var rot := Vector2.ZERO
var cutting := false
var cut := Vector4.ZERO
var is_tight := false

var _shape := Defs.Shape.STATIC
var _next_a := NOWHERE
var _next_rot := 0.0
var _announced := false
var _drift := Vector2.ZERO
var _full := Vector2.ZERO
var _age := 0.0
var _life := 30.0
var _hop := 0.0
var _tween: Tween


func _ready() -> void:
	push()


func distance_to_edge(p: Vector2) -> float:
	var d := minf(_box(p, rect_a, rot.x), _box(p, rect_b, rot.y))
	if cutting:
		d = maxf(d, (p - Vector2(cut.x, cut.y)).dot(Vector2(cut.z, cut.w)))
	return d


func is_inked(p: Vector2) -> bool:
	return distance_to_edge(p) < 0.0


func centre() -> Vector2:
	return Vector2(rect_a.x, rect_a.y)


func target_centre() -> Vector2:
	return Vector2(_next_a.x, _next_a.y) if _announced else centre()


func target_half() -> Vector2:
	return Vector2(_next_a.z, _next_a.w) if _announced else Vector2(rect_a.z, rect_a.w)


func is_announced() -> bool:
	return _announced


## Distance from the panel that is coming next, or the current one if none is.
func distance_to_target(p: Vector2) -> float:
	return _box(p, _next_a, _next_rot) if _announced else distance_to_edge(p)


func random_point(margin: float) -> Vector2:
	var half := Vector2(maxf(rect_a.z - margin, 1.0), maxf(rect_a.w - margin, 1.0))
	var local := Vector2(randf_range(-half.x, half.x), randf_range(-half.y, half.y))
	return centre() + local.rotated(rot.x)


func announce(shape: Defs.Shape, half: Vector2, hero: Vector2, life: float) -> void:
	_shape = shape
	_life = life
	var reach := 16.0 if shape == Defs.Shape.ARENA else 24.0
	var spot := hero
	for i: int in 24:
		spot = hero + Vector2.from_angle(randf() * TAU) * randf_range(9.0, reach)
		if absf(spot.x) < LIMIT and absf(spot.y) < LIMIT:
			break
	_next_a = Vector4(clampf(spot.x, -LIMIT, LIMIT), clampf(spot.y, -LIMIT, LIMIT), half.x, half.y)
	_next_rot = randf_range(-0.3, 0.3) if shape == Defs.Shape.TILT else 0.0
	_announced = true
	push()


## Collapse from the whole city down to the announced panel.
func close_in(time: float) -> void:
	is_tight = true
	_age = 0.0
	_hop = 0.0
	_full = Vector2(_next_a.z, _next_a.w)
	_drift = Vector2.from_angle(randf() * TAU) * 1.7
	_announced = false
	_animate(_next_a, _next_rot, time, Tween.EASE_IN)


func open_city(time: float) -> void:
	is_tight = false
	_announced = false
	cutting = false
	rect_b = NOWHERE
	_animate(CITY, 0.0, time, Tween.EASE_OUT)


func resize(scale: float, time: float) -> void:
	_animate(Vector4(rect_a.x, rect_a.y, rect_a.z * scale, rect_a.w * scale), rot.x, time, Tween.EASE_IN_OUT)


func set_cut(point: Vector2, normal: Vector2) -> void:
	cutting = true
	cut = Vector4(point.x, point.y, normal.x, normal.y)


func clear_cut() -> void:
	cutting = false


func _process(delta: float) -> void:
	if is_tight and not (_tween and _tween.is_running()):
		_age += delta
		match _shape:
			Defs.Shape.SLIDE:
				_slide(delta)
			Defs.Shape.TILT:
				rot.x += delta * 0.13
			Defs.Shape.SHRINK:
				var k := lerpf(1.0, 0.56, clampf(_age / _life, 0.0, 1.0))
				rect_a.z = _full.x * k
				rect_a.w = _full.y * k
				_slide(delta * 0.6)
			Defs.Shape.SPLIT:
				_hop_along(delta)
	push()


func _slide(delta: float) -> void:
	rect_a.x += _drift.x * delta
	rect_a.y += _drift.y * delta
	if absf(rect_a.x) > LIMIT:
		_drift.x = -signf(rect_a.x) * absf(_drift.x)
	if absf(rect_a.y) > LIMIT:
		_drift.y = -signf(rect_a.y) * absf(_drift.y)


## SPLIT: a second panel is announced, opens beside this one, and then this one is erased.
func _hop_along(delta: float) -> void:
	_hop += delta
	if _hop > 5.0 and rect_b == NOWHERE:
		var side := Vector2.RIGHT.rotated(randi_range(0, 3) * PI * 0.5)
		var to := centre() + side * Vector2(_full.x, _full.y) * 2.0 + side * 0.9
		if absf(to.x) > LIMIT + 4.0 or absf(to.y) > LIMIT + 4.0:
			to = centre() * 2.0 - to
		rect_b = Vector4(to.x, to.y, _full.x, _full.y)
		Sfx.play(&"panel_warn", -6.0)
	elif _hop > 9.0:
		_hop = 0.0
		rect_a = rect_b
		rect_b = NOWHERE
		Sfx.play(&"panel_close", -4.0)


func _animate(to: Vector4, to_rot: float, time: float, ease_type: Tween.EaseType) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(ease_type)
	_tween.tween_property(self, "rect_a", to, time)
	_tween.tween_property(self, "rot:x", to_rot, time)


func push() -> void:
	RenderingServer.global_shader_parameter_set(&"panel_a", rect_a)
	RenderingServer.global_shader_parameter_set(&"panel_b", rect_b)
	RenderingServer.global_shader_parameter_set(&"panel_rot", rot)
	RenderingServer.global_shader_parameter_set(&"panel_cut", cut)
	RenderingServer.global_shader_parameter_set(&"panel_cut_on", 1.0 if cutting else 0.0)
	RenderingServer.global_shader_parameter_set(&"panel_next_a", _next_a)
	RenderingServer.global_shader_parameter_set(&"panel_next_b", NOWHERE)
	RenderingServer.global_shader_parameter_set(&"panel_next_rot", Vector2(_next_rot, 0.0))
	RenderingServer.global_shader_parameter_set(&"panel_next_on", 1.0 if _announced else 0.0)


static func _box(p: Vector2, r: Vector4, angle: float) -> float:
	var d := p - Vector2(r.x, r.y)
	if angle != 0.0:
		d = d.rotated(-angle)
	var qx := absf(d.x) - r.z
	var qy := absf(d.y) - r.w
	return Vector2(maxf(qx, 0.0), maxf(qy, 0.0)).length() + minf(maxf(qx, qy), 0.0)
