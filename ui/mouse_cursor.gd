extends Node
## The mouse cursor: a bullseye while the hero is being aimed, a hero's glove in every menu.

# Paths, not preloads: a fresh checkout compiles this before it has imported the pictures.
const AIM := "res://assets/brand/cursor_aim.png"
const GLOVE := "res://assets/brand/cursor_glove.png"
## The system draws the cursor in screen pixels, so it is sized to the window to look the same on every monitor.
const WINDOW_SHARE := 48.0 / 900.0
const SMALLEST := 32
const LARGEST := 128
## Where each picture points, as a part of its size.
const AIM_TIP := Vector2(0.5, 0.5)
const GLOVE_TIP := Vector2(0.15, 0.06)

var aiming := false:
	set(value):
		if aiming != value:
			aiming = value
			_show()


func _ready() -> void:
	get_window().size_changed.connect(_show)
	_show()


func _show() -> void:
	var pixels := clampi(roundi(get_window().size.y * WINDOW_SHARE), SMALLEST, LARGEST)
	var picture := (load(AIM if aiming else GLOVE) as Texture2D).get_image()
	picture.resize(pixels, pixels, Image.INTERPOLATE_LANCZOS)
	Input.set_custom_mouse_cursor(ImageTexture.create_from_image(picture), Input.CURSOR_ARROW, (AIM_TIP if aiming else GLOVE_TIP) * pixels)
