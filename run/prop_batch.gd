class_name PropBatch
extends MultiMeshInstance3D
## Instanced copies of one prop mesh, refilled every frame.

var _count := 0


## `faint` is for the hero's own attacks, which must not hide what they hit.
static func create(id: String, capacity: int, faint: bool = false) -> PropBatch:
	var b := PropBatch.new()
	b.name = id
	b.multimesh = MultiMesh.new()
	b.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	b.multimesh.mesh = _mesh(id)
	b.multimesh.instance_count = capacity
	b.multimesh.visible_instance_count = 0
	b.custom_aabb = AABB(Vector3(-200, -20, -200), Vector3(400, 60, 400))
	var mat := ShaderMaterial.new()
	if faint:
		mat.shader = preload("res://shaders/power.gdshader")
	else:
		mat.shader = preload("res://shaders/toon.gdshader")
		mat.set_shader_parameter(&"glow", 0.6)
	b.material_override = mat
	b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return b


static func _mesh(id: String) -> Mesh:
	var scene := load("res://assets/props/%s.glb" % id) as PackedScene
	var root := scene.instantiate()
	var found := (root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	root.free()
	return found


func begin() -> void:
	_count = 0


func push(at: Vector3, basis_in: Basis) -> void:
	if _count < multimesh.instance_count:
		multimesh.set_instance_transform(_count, Transform3D(basis_in, at))
		_count += 1


func finish() -> void:
	multimesh.visible_instance_count = _count
