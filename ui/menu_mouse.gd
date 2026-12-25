extends Node
## Knows whether menus are being driven by the mouse or by keys and gamepad. The mouse highlights only what it
## hovers, so menus hide keyboard focus while it is in use: `grab_focus(MenuMouse.active)`.

const NAVIGATION: Array[StringName] = [
	&"ui_up", &"ui_down", &"ui_left", &"ui_right", &"ui_focus_next", &"ui_focus_prev", &"ui_accept",
]
const STICK_PUSH := 0.5

var active := true


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		# The engine also sends motion when the window changes under a still mouse.
		if not (event as InputEventMouseMotion).relative.is_zero_approx():
			_switch(true)
	elif event is InputEventMouseButton:
		_switch(true)
	elif active:
		_leave_mouse(event)


func _leave_mouse(event: InputEvent) -> void:
	var owner_now := get_viewport().gui_get_focus_owner()
	var navigates := owner_now != null and NAVIGATION.any(func(action: StringName) -> bool: return event.is_action_pressed(action))
	var pad := event is InputEventJoypadButton or \
			(event is InputEventJoypadMotion and absf((event as InputEventJoypadMotion).axis_value) > STICK_PUSH)
	# Keys pressed during a run steer the hero, so they only count once a menu has focus.
	if not navigates and not pad:
		return
	_switch(false)
	# The first press shows where focus is, rather than moving or pressing something the player could not see.
	if navigates and get_viewport().gui_get_hovered_control() != owner_now:
		get_viewport().set_input_as_handled()


func _switch(to_mouse: bool) -> void:
	if active == to_mouse:
		return
	active = to_mouse
	var focused := get_viewport().gui_get_focus_owner()
	if focused:
		focused.grab_focus(active)
