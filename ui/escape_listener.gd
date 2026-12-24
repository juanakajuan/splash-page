class_name EscapeListener
extends Node
## Runs an action when the player backs out of a screen.

var action: Callable


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"pause") or event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		Sfx.play(&"ui_back", -6.0)
		action.call()
