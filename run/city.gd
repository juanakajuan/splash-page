@tool
class_name City
extends Node3D
## Street furniture. Rebuilt from a seed each run, and previewed live in the editor.

const HALF := 57.0
const CELL := 4.0
const TOON := preload("res://shaders/toon.gdshader")

@export var city_seed := 7:
	set(value):
		city_seed = value
		if is_node_ready():
			build()

## x, z, radius.
var blockers: Array[Vector3] = []
var _grid: Dictionary[Vector2i, PackedInt32Array] = {}
var _toon: ShaderMaterial
var _glow: ShaderMaterial
var _headless := DisplayServer.get_name() == "headless"


func _ready() -> void:
	if not _headless:
		_toon = ShaderMaterial.new()
		_toon.shader = TOON
		_glow = ShaderMaterial.new()
		_glow.shader = TOON
		_glow.set_shader_parameter(&"glow", 1.0)
		paint($Skyline)
		paint($Statue)
	build()


func build() -> void:
	var furniture: Node3D = $Furniture
	for c: Node in furniture.get_children():
		c.free()
	blockers.clear()
	_grid.clear()
	_block(Vector2.ZERO, 3.3)
	var rng := RandomNumberGenerator.new()
	rng.seed = city_seed
	_along_streets(rng)
	_in_blocks(rng)
	if not _headless:
		paint(furniture)


## Gives a prop scene the comic material.
func paint(root: Node) -> void:
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		var m := node as MeshInstance3D
		if m.mesh == null:
			continue
		for i: int in m.mesh.get_surface_count():
			var source := m.mesh.surface_get_material(i)
			var bright := source != null and source.resource_name.contains("glow")
			m.set_surface_override_material(i, _glow if bright else _toon)


func resolve(p: Vector2, radius: float) -> Vector2:
	var hits: PackedInt32Array = _grid.get(Vector2i((p / CELL).floor()), PackedInt32Array())
	for i: int in hits:
		var b := blockers[i]
		var d := p - Vector2(b.x, b.y)
		var reach := b.z + radius
		var len_sq := d.length_squared()
		if len_sq < reach * reach and len_sq > 0.0001:
			p += d * (reach / sqrt(len_sq) - 1.0)
	return p


func is_clear(p: Vector2, radius: float) -> bool:
	for b: Vector3 in blockers:
		if p.distance_to(Vector2(b.x, b.y)) < b.z + radius:
			return false
	return absf(p.x) < HALF and absf(p.y) < HALF


func open_spot(near: Vector2, low: float, high: float) -> Vector2:
	for i: int in 40:
		var p := near + Vector2.from_angle(randf() * TAU) * randf_range(low, high)
		if absf(p.x) < HALF - 4.0 and absf(p.y) < HALF - 4.0 and is_clear(p, 2.5):
			return p
	return near.limit_length(30.0) * -0.8


func _along_streets(rng: RandomNumberGenerator) -> void:
	var cars: Array[String] = ["car", "taxi", "police", "van", "car", "taxi"]
	for axis: int in 2:
		for lane: float in [-30.0, 30.0] as Array[float]:
			var t := -54.0
			while t < 55.0:
				t += rng.randf_range(7.0, 15.0)
				if absf(absf(t) - 30.0) < 9.0 or absf(t) > 54.0:
					continue
				var side := 1.0 if rng.randf() < 0.5 else -1.0
				var at := Vector2(lane + side * 3.2, t)
				var turn := 0.0 if side > 0.0 else PI
				if axis == 1:
					at = Vector2(at.y, at.x)
					turn += PI * 0.5
				if rng.randf() < 0.62:
					_place(cars[rng.randi() % cars.size()], at, turn + rng.randf_range(-0.12, 0.12))
					var along := Vector2(0, 1.25) if axis == 0 else Vector2(1.25, 0)
					_block(at + along, 1.15)
					_block(at - along, 1.15)
			t = -52.0
			while t < 53.0:
				for side: float in [-5.4, 5.4] as Array[float]:
					if absf(absf(t) - 30.0) < 6.5:
						continue
					var at := Vector2(lane + side, t)
					if axis == 1:
						at = Vector2(at.y, at.x)
					_place_random(rng, at, ["lamp", "hydrant", "trash", "mailbox", "lamp", "planter", "bench"])
				t += rng.randf_range(8.0, 13.0)
	for x: float in [-35.2, -24.8, 24.8, 35.2] as Array[float]:
		for z: float in [-35.2, 24.8] as Array[float]:
			_place("trafficlight", Vector2(x, z), 0.0)
			_block(Vector2(x, z), 0.3)


func _in_blocks(rng: RandomNumberGenerator) -> void:
	for i: int in 46:
		var p := Vector2(rng.randf_range(-22.0, 22.0), rng.randf_range(-22.0, 22.0))
		if p.length() < 16.0 or minf(absf(p.x), absf(p.y)) < 3.5 or not is_clear(p, 2.2):
			continue
		_place("tree_a" if rng.randf() < 0.5 else "tree_b", p, rng.randf() * TAU)
		_block(p, 0.55)
	for a: int in 8:
		var p := Vector2.from_angle(a * TAU / 8.0 + PI / 8.0) * 12.4
		_place("bench" if a % 2 == 0 else "planter", p, -p.angle() - PI * 0.5)
		_block(p, 0.75)
	for bx: int in 3:
		for bz: int in 3:
			if bx == 1 and bz == 1:
				continue
			var c := Vector2(bx - 1, bz - 1) * 47.0
			for i: int in 7:
				var p := c + Vector2(rng.randf_range(-9.0, 9.0), rng.randf_range(-9.0, 9.0))
				if is_clear(p, 2.6):
					_place_random(rng, p, ["newsstand", "hotdog", "phonebooth", "dumpster", "barrier", "tree_a", "planter", "tree_b"])


func _place_random(rng: RandomNumberGenerator, at: Vector2, names: Array[String]) -> void:
	var id := names[rng.randi() % names.size()]
	if not is_clear(at, 1.0):
		return
	_place(id, at, rng.randi_range(0, 3) * PI * 0.5)
	var wide: Dictionary[String, float] = {"newsstand": 1.4, "hotdog": 1.1, "dumpster": 1.2, "phonebooth": 0.7, "barrier": 0.9, "bench": 0.8, "planter": 0.7}
	var reach: float = wide.get(id, 0.45)
	_block(at, reach)


func _place(id: String, at: Vector2, turn: float) -> void:
	if _headless:
		return
	var scene := load("res://assets/props/%s.glb" % id) as PackedScene
	if scene == null:
		return
	var n := scene.instantiate() as Node3D
	n.position = Vector3(at.x, 0, at.y)
	n.rotation.y = turn
	$Furniture.add_child(n)


func _block(at: Vector2, radius: float) -> void:
	var index := blockers.size()
	blockers.append(Vector3(at.x, at.y, radius))
	var reach := radius + 2.2
	var low := Vector2i(((at - Vector2(reach, reach)) / CELL).floor())
	var high := Vector2i(((at + Vector2(reach, reach)) / CELL).floor())
	for x: int in range(low.x, high.x + 1):
		for y: int in range(low.y, high.y + 1):
			var key := Vector2i(x, y)
			var list: PackedInt32Array = _grid.get(key, PackedInt32Array())
			list.append(index)
			_grid[key] = list
