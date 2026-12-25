extends Node
## The player's options: kept in their own file, applied to the window, the renderer and the input map.

## Everything on show may be out of date: the window mode changed or the defaults came back.
signal replaced

enum WindowMode { FULLSCREEN, BORDERLESS, WINDOWED }
enum Smoothing { OFF, SMAA, MSAA_2X, MSAA_4X }
enum Shadows { LOW, MEDIUM, HIGH }

const PATH := "user://settings.cfg"
const HEIGHTS: Array[int] = [2160, 1440, 1080, 900, 720, 540]
const FPS_LIMITS: Array[int] = [0, 30, 60, 90, 120, 144, 165, 240]
## Frames a second for a menu nobody is looking at.
const BACKGROUND_FPS := 30
## The smallest and largest crosshair and cursor, as a share of their usual size.
const CURSOR_MIN := 0.5
const CURSOR_MAX := 2.0
const ACTIONS: Array[StringName] = [&"up", &"down", &"left", &"right", &"leap", &"ult", &"reroll", &"pause", &"fullscreen"]
const MOUSE_NAMES: Dictionary[int, String] = {
	MOUSE_BUTTON_LEFT: "Left click", MOUSE_BUTTON_RIGHT: "Right click", MOUSE_BUTTON_MIDDLE: "Middle click",
	MOUSE_BUTTON_XBUTTON1: "Mouse 4", MOUSE_BUTTON_XBUTTON2: "Mouse 5",
}


## A plain set of values, so the defaults are written down once and a reset is just a new one.
class Values:
	var window_mode := WindowMode.FULLSCREEN
	## Lines on screen. 0 is whatever the monitor has.
	var height := 0
	var vsync := false
	## 0 is no limit.
	var fps_limit := 0
	var show_fps := false
	var brightness := 1.0
	var smoothing := Smoothing.MSAA_4X
	var shadows := Shadows.HIGH
	var master_volume := 0.5
	var music_volume := 1.0
	var sfx_volume := 1.0
	var ui_volume := 1.0
	var mute_unfocused := false
	var shake := 1.0
	var numbers := true
	var crosshair_size := 1.0
	var cursor_size := 1.0
	var pause_unfocused := true


var now := Values.new()

var _default_keys: Dictionary[StringName, PackedStringArray] = {}
var _overlay: ScreenOverlay


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for action: StringName in ACTIONS:
		_default_keys[action] = _codes(action)
	if Save.persist:
		_load()
	_overlay = ScreenOverlay.new()
	add_child(_overlay)
	get_window().size_changed.connect(_scale_world)
	apply_window()
	apply_picture()


func _process(_delta: float) -> void:
	var playing := MouseCursor.aiming or DisplayServer.get_name() == "headless"
	Engine.max_fps = _frame_cap(playing, get_window().has_focus(), DisplayServer.screen_get_refresh_rate(get_window().current_screen))


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"fullscreen"):
		now.window_mode = WindowMode.FULLSCREEN if now.window_mode == WindowMode.WINDOWED else WindowMode.WINDOWED
		apply_window()
		store()
		replaced.emit()


func reset() -> void:
	now = Values.new()
	for action: StringName in ACTIONS:
		_set_codes(action, _default_keys[action])
	apply_window()
	apply_picture()
	Sfx.apply_volume()
	store()
	replaced.emit()


# --- Window and picture ---

## The heights the player can pick in the current window mode.
func heights() -> Array[int]:
	var screen := DisplayServer.screen_get_size(get_window().current_screen).y
	var smaller: Array[int] = HEIGHTS.filter(func(h: int) -> bool: return h < screen)
	if now.window_mode != WindowMode.WINDOWED:
		smaller.push_front(0)
	elif smaller.is_empty():
		smaller.append(HEIGHTS[-1])
	return smaller


## The chosen height, or the largest that fits when the choice does not suit this monitor or window mode.
func height() -> int:
	var options := heights()
	return now.height if options.has(now.height) else options[0]


## A height in pixels, at the monitor's own shape.
func size_for(lines: int) -> Vector2i:
	var screen := DisplayServer.screen_get_size(get_window().current_screen)
	if lines == 0:
		return screen
	return Vector2i(roundi(float(lines) * screen.x / maxi(screen.y, 1)), lines)


func apply_window() -> void:
	if DisplayServer.get_name() == "headless" or not Save.persist:
		return
	var window := get_window()
	var mode := Window.MODE_WINDOWED
	match now.window_mode:
		WindowMode.FULLSCREEN: mode = Window.MODE_EXCLUSIVE_FULLSCREEN
		WindowMode.BORDERLESS: mode = Window.MODE_FULLSCREEN
	if window.mode != mode:
		window.mode = mode
	if mode == Window.MODE_WINDOWED:
		window.size = size_for(height())
		window.move_to_center()
	_scale_world()


## Fullscreen always covers the monitor, so there a lower resolution means drawing the 3D world with fewer pixels.
## Menus and the overlay stay sharp.
func _scale_world() -> void:
	var window := get_window()
	var lines := 0 if now.window_mode == WindowMode.WINDOWED else height()
	window.scaling_3d_scale = 1.0 if lines == 0 else clampf(float(lines) / window.size.y, 0.25, 1.0)


## Play runs as fast as the player's limit allows. Menus have no use for frames the monitor cannot show, and drawing
## them keeps the graphics card at full power behind a pause screen. 0 is no limit.
func _frame_cap(playing: bool, focused: bool, refresh: float) -> int:
	if playing:
		return now.fps_limit
	# The refresh rate is -1 where the system does not say.
	var useful := BACKGROUND_FPS if not focused else ceili(refresh) if refresh > 0.0 else 60
	return useful if now.fps_limit == 0 else mini(useful, now.fps_limit)


func apply_picture() -> void:
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if now.vsync else DisplayServer.VSYNC_DISABLED)
	var window := get_window()
	window.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if now.smoothing == Smoothing.OFF else Viewport.SCREEN_SPACE_AA_SMAA
	match now.smoothing:
		Smoothing.MSAA_2X: window.msaa_3d = Viewport.MSAA_2X
		Smoothing.MSAA_4X: window.msaa_3d = Viewport.MSAA_4X
		_: window.msaa_3d = Viewport.MSAA_DISABLED
	match now.shadows:
		Shadows.LOW: _shadows(2048, RenderingServer.SHADOW_QUALITY_SOFT_LOW)
		Shadows.MEDIUM: _shadows(4096, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM)
		Shadows.HIGH: _shadows(8192, RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
	_overlay.show_fps(now.show_fps)
	_overlay.brighten(now.brightness)


func _shadows(atlas: int, quality: RenderingServer.ShadowQuality) -> void:
	RenderingServer.directional_shadow_atlas_set_size(atlas, true)
	RenderingServer.directional_soft_shadow_filter_set_quality(quality)


# --- Keys ---

## The first key or mouse button bound to an action, as the player would say it.
func key_name(action: StringName) -> String:
	for event: InputEvent in InputMap.action_get_events(action):
		if event is InputEventKey:
			return OS.get_keycode_string((event as InputEventKey).keycode)
		if event is InputEventMouseButton:
			return MOUSE_NAMES.get((event as InputEventMouseButton).button_index, "Mouse")
	return "None"


## The four movement keys: "WASD", or spaced out when their names are longer.
func steer_names() -> String:
	var names: PackedStringArray = []
	for action: StringName in [&"up", &"left", &"down", &"right"] as Array[StringName]:
		names.append(key_name(action))
	var joined := "".join(names)
	return joined if joined.length() == 4 else " ".join(names)


## Makes `event` the only key or mouse button for an action. Gamepad buttons stay as they are.
## An action that loses its last key to this one takes the old key in exchange. False if the event cannot be bound.
func rebind(action: StringName, event: InputEvent) -> bool:
	var code := _code(event)
	if code.is_empty():
		return false
	var old := _codes(action)
	for other: StringName in ACTIONS:
		var codes := _codes(other)
		if other == action or not codes.has(code):
			continue
		codes.remove_at(codes.find(code))
		if codes.is_empty() and not old.is_empty():
			codes.append(old[0])
		_set_codes(other, codes)
	_set_codes(action, [code])
	return true


## "key:65" or "mouse:1". Empty for anything else.
func _code(event: InputEvent) -> String:
	if event is InputEventKey and (event as InputEventKey).keycode != KEY_NONE:
		return "key:%d" % (event as InputEventKey).keycode
	if event is InputEventMouseButton and MOUSE_NAMES.has((event as InputEventMouseButton).button_index):
		return "mouse:%d" % (event as InputEventMouseButton).button_index
	return ""


## Null if the text, which may come from a file, is not a code.
func _event(code: String) -> InputEvent:
	var number := code.get_slice(":", 1).to_int()
	if code.begins_with("key:") and number > 0:
		var key := InputEventKey.new()
		key.device = -1
		key.keycode = number as Key
		return key
	if code.begins_with("mouse:") and MOUSE_NAMES.has(number):
		var button := InputEventMouseButton.new()
		button.device = -1
		button.button_index = number as MouseButton
		return button
	return null


func _codes(action: StringName) -> PackedStringArray:
	var codes: PackedStringArray = []
	for event: InputEvent in InputMap.action_get_events(action):
		var code := _code(event)
		if not code.is_empty():
			codes.append(code)
	return codes


func _set_codes(action: StringName, codes: PackedStringArray) -> void:
	for event: InputEvent in InputMap.action_get_events(action):
		if event is InputEventKey or event is InputEventMouseButton:
			InputMap.action_erase_event(action, event)
	for code: String in codes:
		var event := _event(code)
		if event:
			InputMap.action_add_event(action, event)


# --- Disk ---

func store() -> void:
	if not Save.persist:
		return
	var c := ConfigFile.new()
	c.set_value("display", "window_mode", now.window_mode)
	c.set_value("display", "height", now.height)
	c.set_value("display", "vsync", now.vsync)
	c.set_value("display", "fps_limit", now.fps_limit)
	c.set_value("display", "show_fps", now.show_fps)
	c.set_value("display", "brightness", now.brightness)
	c.set_value("display", "smoothing", now.smoothing)
	c.set_value("display", "shadows", now.shadows)
	c.set_value("audio", "master", now.master_volume)
	c.set_value("audio", "music", now.music_volume)
	c.set_value("audio", "sfx", now.sfx_volume)
	c.set_value("audio", "ui", now.ui_volume)
	c.set_value("audio", "mute_unfocused", now.mute_unfocused)
	c.set_value("gameplay", "shake", now.shake)
	c.set_value("gameplay", "numbers", now.numbers)
	c.set_value("gameplay", "pause_unfocused", now.pause_unfocused)
	c.set_value("gameplay", "crosshair_size", now.crosshair_size)
	c.set_value("gameplay", "cursor_size", now.cursor_size)
	for action: StringName in ACTIONS:
		var codes := _codes(action)
		if codes != _default_keys[action]:
			c.set_value("keys", String(action), codes)
	var err := c.save(PATH)
	if err != OK:
		push_error("Could not write %s: %s" % [PATH, error_string(err)])


func _load() -> void:
	var c := ConfigFile.new()
	if c.load(PATH) != OK:
		_import()
		return
	now.window_mode = Save.read_int(c, "display", "window_mode", now.window_mode, 0, WindowMode.size() - 1) as WindowMode
	now.height = Save.read_int(c, "display", "height", now.height, 0, HEIGHTS[0])
	now.vsync = Save.read_bool(c, "display", "vsync", now.vsync)
	var limit := Save.read_int(c, "display", "fps_limit", now.fps_limit, 0, FPS_LIMITS[-1])
	now.fps_limit = limit if FPS_LIMITS.has(limit) else 0
	now.show_fps = Save.read_bool(c, "display", "show_fps", now.show_fps)
	now.brightness = Save.read_float(c, "display", "brightness", now.brightness, 0.5, 1.5)
	now.smoothing = Save.read_int(c, "display", "smoothing", now.smoothing, 0, Smoothing.size() - 1) as Smoothing
	now.shadows = Save.read_int(c, "display", "shadows", now.shadows, 0, Shadows.size() - 1) as Shadows
	now.master_volume = Save.read_float(c, "audio", "master", now.master_volume)
	now.music_volume = Save.read_float(c, "audio", "music", now.music_volume)
	now.sfx_volume = Save.read_float(c, "audio", "sfx", now.sfx_volume)
	now.ui_volume = Save.read_float(c, "audio", "ui", now.ui_volume)
	now.mute_unfocused = Save.read_bool(c, "audio", "mute_unfocused", now.mute_unfocused)
	now.shake = Save.read_float(c, "gameplay", "shake", now.shake)
	now.numbers = Save.read_bool(c, "gameplay", "numbers", now.numbers)
	now.pause_unfocused = Save.read_bool(c, "gameplay", "pause_unfocused", now.pause_unfocused)
	now.crosshair_size = Save.read_float(c, "gameplay", "crosshair_size", now.crosshair_size, CURSOR_MIN, CURSOR_MAX)
	now.cursor_size = Save.read_float(c, "gameplay", "cursor_size", now.cursor_size, CURSOR_MIN, CURSOR_MAX)
	for action: StringName in ACTIONS:
		var codes: Variant = c.get_value("keys", String(action), "")
		if codes is PackedStringArray:
			var typed: PackedStringArray = codes
			if Array(typed).any(func(code: String) -> bool: return _event(code) != null):
				_set_codes(action, typed)


## Options used to live in the save. The old fullscreen switch is left behind, because it was off unless you found it.
func _import() -> void:
	var c := ConfigFile.new()
	if c.load(Save.PATH) != OK or not c.has_section("settings"):
		return
	now.music_volume = Save.read_float(c, "settings", "music", now.music_volume)
	now.sfx_volume = Save.read_float(c, "settings", "sfx", now.sfx_volume)
	now.shake = Save.read_float(c, "settings", "shake", now.shake)
	now.numbers = Save.read_bool(c, "settings", "numbers", now.numbers)
	store()
