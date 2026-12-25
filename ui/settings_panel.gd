class_name SettingsPanel
extends VBoxContainer
## Every option, sorted into tabs. Used by both the title and the pause menu. Changes apply at once and are
## written to disk when the panel closes.

const WIDTH := 640.0
const CONTROL_WIDTH := 360.0
const TABS: Array[String] = ["Display", "Audio", "Gameplay", "Controls"]
const ACTION_NAMES: Dictionary[StringName, String] = {
	&"up": "Move up", &"down": "Move down", &"left": "Move left", &"right": "Move right", &"leap": "Leap",
	&"ult": "Ultimate", &"reroll": "Reroll", &"pause": "Pause", &"fullscreen": "Fullscreen",
}

var _tab := 0
var _tabs: Array[Button] = []
var _rows := GridContainer.new()
## The action waiting for a key, or empty.
var _waiting: StringName = &""


func _init() -> void:
	add_theme_constant_override("separation", 12)
	custom_minimum_size.x = WIDTH
	var bar := Look.row(10)
	for i: int in TABS.size():
		var b := Look.button(TABS[i], _show.bind(i), 150)
		b.toggle_mode = true
		_tabs.append(b)
		bar.add_child(b)
	add_child(bar)
	# Tall enough for the longest tab, so nothing jumps when switching.
	var room := MarginContainer.new()
	room.custom_minimum_size.y = 392
	_rows.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	_rows.add_theme_constant_override("h_separation", 20)
	_rows.add_theme_constant_override("v_separation", 5)
	room.add_child(_rows)
	add_child(room)
	add_child(_reset_button())


func _ready() -> void:
	Settings.replaced.connect(_rebuild)
	_show(0)


func _exit_tree() -> void:
	MouseCursor.previewing = false
	Settings.store()


func _show(tab: int) -> void:
	_tab = tab
	_waiting = &""
	for i: int in _tabs.size():
		_tabs[i].set_pressed_no_signal(i == tab)
	for c: Node in _rows.get_children():
		_rows.remove_child(c)
		c.queue_free()
	_rows.columns = 4 if tab == 3 else 2
	match tab:
		0: _display()
		1: _audio()
		2: _gameplay()
		3: _controls()


## Draws the tab again with focus on the same row.
func _rebuild() -> void:
	var focused := get_viewport().gui_get_focus_owner()
	var in_slider := focused is HSlider
	var cell := focused.get_parent() if in_slider else focused
	var row := cell.get_index() if cell and cell.get_parent() == _rows else -1
	_show(_tab)
	if row >= 0 and row < _rows.get_child_count():
		var next := _rows.get_child(row)
		((next.get_child(0) if in_slider else next) as Control).grab_focus(MenuMouse.active)


func _display() -> void:
	var now := Settings.now
	_choice("Window mode", ["Fullscreen", "Borderless", "Windowed"], now.window_mode, func(i: int) -> void:
		now.window_mode = i as Settings.WindowMode
		Settings.apply_window()
		# The resolutions on offer depend on the mode. Later, because this row is still handling its input.
		_rebuild.call_deferred())
	var heights := Settings.heights()
	var sizes: PackedStringArray = []
	for h: int in heights:
		var s := Settings.size_for(h)
		sizes.append("%d x %d%s" % [s.x, s.y, " (native)" if h == 0 else ""])
	_choice("Resolution", sizes, heights.find(Settings.height()), func(i: int) -> void:
		now.height = heights[i]
		Settings.apply_window())
	_switch("V-Sync", now.vsync, func(on: bool) -> void:
		now.vsync = on
		Settings.apply_picture())
	var limits: PackedStringArray = []
	for limit: int in Settings.FPS_LIMITS:
		limits.append("Unlimited" if limit == 0 else "%d FPS" % limit)
	_choice("Frame rate limit", limits, Settings.FPS_LIMITS.find(now.fps_limit), func(i: int) -> void:
		now.fps_limit = Settings.FPS_LIMITS[i]
		Settings.apply_picture())
	_choice("Anti-aliasing", ["Off", "SMAA", "MSAA 2x", "MSAA 4x"], now.smoothing, func(i: int) -> void:
		now.smoothing = i as Settings.Smoothing
		Settings.apply_picture())
	_choice("Shadow quality", ["Low", "Medium", "High"], now.shadows, func(i: int) -> void:
		now.shadows = i as Settings.Shadows
		Settings.apply_picture())
	_slider("Brightness", now.brightness, func(x: float) -> void:
		now.brightness = x
		Settings.apply_picture(), 0.5, 1.5)
	_switch("Show frame rate", now.show_fps, func(on: bool) -> void:
		now.show_fps = on
		Settings.apply_picture())


func _audio() -> void:
	var now := Settings.now
	_slider("Master volume", now.master_volume, func(x: float) -> void:
		now.master_volume = x
		Sfx.apply_volume()
		Sfx.play(&"coin", -4.0, 1.0, 120))
	_slider("Music", now.music_volume, func(x: float) -> void:
		now.music_volume = x
		Sfx.apply_volume())
	_slider("Sound effects", now.sfx_volume, func(x: float) -> void:
		now.sfx_volume = x
		Sfx.apply_volume()
		Sfx.play(&"coin", -4.0, 1.0, 120))
	_slider("Menu sounds", now.ui_volume, func(x: float) -> void:
		now.ui_volume = x
		Sfx.apply_volume()
		Sfx.play(&"ui_select", -6.0, 1.0, 120))
	_switch("Mute in background", now.mute_unfocused, func(on: bool) -> void: now.mute_unfocused = on)


func _gameplay() -> void:
	var now := Settings.now
	var crosshair := _slider("Crosshair size", now.crosshair_size, func(x: float) -> void:
		now.crosshair_size = x
		MouseCursor.refresh(), Settings.CURSOR_MIN, Settings.CURSOR_MAX)
	# The mouse wears the crosshair while dragging, so the player sees the size they are picking.
	crosshair.drag_started.connect(func() -> void: MouseCursor.previewing = true)
	crosshair.drag_ended.connect(func(_changed: bool) -> void: MouseCursor.previewing = false)
	_slider("Menu cursor size", now.cursor_size, func(x: float) -> void:
		now.cursor_size = x
		MouseCursor.refresh(), Settings.CURSOR_MIN, Settings.CURSOR_MAX)
	_slider("Screen shake", now.shake, func(x: float) -> void: now.shake = x)
	_switch("Damage numbers", now.numbers, func(on: bool) -> void: now.numbers = on)
	_switch("Pause in background", now.pause_unfocused, func(on: bool) -> void: now.pause_unfocused = on)


func _controls() -> void:
	for action: StringName in Settings.ACTIONS:
		var b := Button.new()
		b.text = Settings.key_name(action)
		Look.wire(b, func() -> void:
			_waiting = action
			b.text = "Press a key")
		_row(ACTION_NAMES[action], b, 170.0)


func _input(event: InputEvent) -> void:
	if _waiting.is_empty() or not event.is_pressed() or event.is_echo():
		return
	if not (event is InputEventKey or event is InputEventMouseButton or event is InputEventJoypadButton):
		return
	get_viewport().set_input_as_handled()
	# Escape backs out, except for Pause, which it is the usual key for.
	var escape := event is InputEventKey and (event as InputEventKey).keycode == KEY_ESCAPE
	if event is InputEventJoypadButton or (escape and _waiting != &"pause"):
		_rebuild()
	elif Settings.rebind(_waiting, event):
		_rebuild()


func _row(text: String, control: Control, width: float = CONTROL_WIDTH) -> void:
	var l := Look.label(text, 24, Defs.INK, false)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_rows.add_child(l)
	control.custom_minimum_size = Vector2(width, 44)
	if control is Button:
		control.add_theme_font_size_override("font_size", 23)
	_rows.add_child(control)


func _choice(text: String, options: PackedStringArray, at: int, changed: Callable) -> void:
	_row(text, Stepper.make(options, at, changed))


func _switch(text: String, on: bool, changed: Callable) -> void:
	_choice(text, ["Off", "On"], int(on), func(i: int) -> void: changed.call(i == 1))


func _slider(text: String, value: float, changed: Callable, low: float = 0.0, high: float = 1.0) -> HSlider:
	var s := HSlider.new()
	s.min_value = low
	s.max_value = high
	s.step = 0.05
	s.value = value
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var amount := Look.label("%d%%" % roundi(value * 100.0), 24, Defs.INK)
	amount.custom_minimum_size.x = 64
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	s.value_changed.connect(func(x: float) -> void:
		amount.text = "%d%%" % roundi(x * 100.0)
		changed.call(x))
	var r := Look.row(10)
	r.add_child(s)
	r.add_child(amount)
	_row(text, r)
	return s


## Asks once more before throwing the player's choices away.
func _reset_button() -> Button:
	var b := Look.button("Reset to defaults", func() -> void: pass)
	b.pressed.connect(func() -> void:
		if b.text == "Reset to defaults":
			b.text = "Reset everything? Press again"
		else:
			b.text = "Reset to defaults"
			Settings.reset())
	b.focus_exited.connect(func() -> void: b.text = "Reset to defaults")
	return b
