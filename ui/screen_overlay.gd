class_name ScreenOverlay
extends CanvasLayer
## Sits over every scene: the brightness setting and the frame counter.

const BRIGHTNESS := preload("res://shaders/brightness.gdshader")

var _light := ColorRect.new()
var _material := ShaderMaterial.new()
var _fps := Look.label("", 22, Color.WHITE, true, 8)


func _init() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_material.shader = BRIGHTNESS
	_light.material = _material
	_light.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_light.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_light)
	# Under the hero's level, the one corner of the overlay with nothing in it.
	_fps.position = Vector2(16, 112)
	add_child(_fps)


func _process(_delta: float) -> void:
	_fps.text = "%d FPS" % roundi(Engine.get_frames_per_second())


func show_fps(on: bool) -> void:
	_fps.visible = on
	set_process(on)


func brighten(amount: float) -> void:
	_material.set_shader_parameter(&"brightness", amount)
	_light.visible = not is_equal_approx(amount, 1.0)
