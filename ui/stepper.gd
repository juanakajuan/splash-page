class_name Stepper
extends Button
## A button that steps through a short list: left and right move, a click moves towards the side it lands on.

var _options: PackedStringArray
var _at := 0
var _changed: Callable
## Which way a press goes. Only a click on the left half goes back.
var _towards := 1


## `changed` gets the index of the new choice.
static func make(options: PackedStringArray, at: int, changed: Callable) -> Stepper:
	var s := Stepper.new()
	s._options = options
	s._at = clampi(at, 0, options.size() - 1)
	s._changed = changed
	s._write()
	Look.wire(s, s._press)
	return s


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		_towards = -1 if (event as InputEventMouseButton).position.x < size.x * 0.5 else 1
	elif event.is_action(&"ui_accept"):
		_towards = 1
	for by: int in [-1, 1] as Array[int]:
		var action := &"ui_left" if by < 0 else &"ui_right"
		if event.is_action_pressed(action, true):
			accept_event()
			# A stick reports every small movement of one push, so only the first counts.
			if not event is InputEventJoypadMotion or Input.is_action_just_pressed_by_event(action, event):
				_step(by)


func _press() -> void:
	_step(_towards)


func _step(by: int) -> void:
	_at = posmod(_at + by, _options.size())
	_write()
	_changed.call(_at)


func _write() -> void:
	text = "<   %s   >" % _options[_at]
