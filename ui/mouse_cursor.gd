extends Node
## The mouse cursor: a crosshair while the hero is being aimed, a hero's glove in every menu.

# Paths, not preloads: a fresh checkout compiles this before it has imported the pictures.
const AIM := "res://assets/brand/cursor_aim.png"
const GLOVE := "res://assets/brand/cursor_glove.png"
## The system draws the cursor in screen pixels, so it is sized to the window to look the same on every monitor.
## These are the parts of the window's height at 100%.
const AIM_SHARE := 56.0 / 900.0
const GLOVE_SHARE := 36.0 / 900.0
const SMALLEST := 16
const LARGEST := 256
## Where each picture points, as a part of its size.
const AIM_TIP := Vector2(0.5, 0.5)
const GLOVE_TIP := Vector2(0.15, 0.06)

var aiming := false:
	set(value):
		if aiming != value:
			aiming = value
			refresh()
## Shows the crosshair in a menu, while the player is choosing its size.
var previewing := false:
	set(value):
		if previewing != value:
			previewing = value
			refresh()


func _ready() -> void:
	get_window().size_changed.connect(refresh)
	Settings.replaced.connect(refresh)
	refresh()


func refresh() -> void:
	var bullseye := aiming or previewing
	var pixels := pixels_for(bullseye, get_window().size.y)
	var picture := (load(AIM if bullseye else GLOVE) as Texture2D).get_image()
	picture.resize(pixels, pixels, Image.INTERPOLATE_LANCZOS)
	Input.set_custom_mouse_cursor(ImageTexture.create_from_image(picture), Input.CURSOR_ARROW, (AIM_TIP if bullseye else GLOVE_TIP) * pixels)


func pixels_for(bullseye: bool, window_height: int) -> int:
	var share := AIM_SHARE * Settings.now.crosshair_size if bullseye else GLOVE_SHARE * Settings.now.cursor_size
	return clampi(roundi(window_height * share), SMALLEST, LARGEST)
