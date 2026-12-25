class_name SpriteBatch
extends MultiMeshInstance3D
## Draws many paper cut-outs that share one atlas. Refilled every frame: begin(), push(), finish().

const STRIDE := 20
const PX_PER_M := 64.0
const SHADER := preload("res://shaders/sprite.gdshader")

var _data := PackedFloat32Array()
var _count := 0
var _capacity := 0


func setup(atlas: Texture2D, cell: int, rows: int, capacity: int, bias: float = 1.2, columns: int = 8) -> void:
	_capacity = capacity
	_data.resize(capacity * STRIDE)
	var mesh := QuadMesh.new()
	mesh.size = Vector2.ONE
	var mat := ShaderMaterial.new()
	mat.shader = SHADER
	mat.set_shader_parameter(&"atlas", atlas)
	mat.set_shader_parameter(&"grid", Vector2(columns, rows))
	mat.set_shader_parameter(&"size", cell / PX_PER_M)
	mat.set_shader_parameter(&"bias", bias)
	mesh.material = mat
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true
	multimesh.use_custom_data = true
	multimesh.mesh = mesh
	multimesh.instance_count = capacity
	multimesh.visible_instance_count = 0
	custom_aabb = AABB(Vector3(-200, -20, -200), Vector3(400, 60, 400))


func mark_as_hero() -> void:
	((multimesh.mesh as QuadMesh).material as ShaderMaterial).set_shader_parameter(&"is_hero", 1.0)


func mark_as_ghost() -> void:
	((multimesh.mesh as QuadMesh).material as ShaderMaterial).set_shader_parameter(&"ghost", 1.0)


func begin() -> void:
	_count = 0


func push(pos: Vector3, size: float, frame: int, row: int, flip: float, flash: float, tint: Color, squash: float = 1.0) -> void:
	if _count >= _capacity:
		return
	var i := _count * STRIDE
	_count += 1
	_data[i] = size
	_data[i + 3] = pos.x
	_data[i + 5] = size * squash
	_data[i + 7] = pos.y
	_data[i + 10] = size
	_data[i + 11] = pos.z
	_data[i + 12] = tint.r
	_data[i + 13] = tint.g
	_data[i + 14] = tint.b
	_data[i + 15] = tint.a
	_data[i + 16] = frame
	_data[i + 17] = row
	_data[i + 18] = flip
	_data[i + 19] = flash


func finish() -> void:
	multimesh.buffer = _data
	multimesh.visible_instance_count = _count
