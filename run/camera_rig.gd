class_name CameraRig
extends Node3D
## Follows the hero, leans towards where they are going, and shakes.

const PITCH := deg_to_rad(52.0)

var _shake := 0.0
var _at := Vector2(0, 6)
var _distance := 40.0
var _time := 0.0

@onready var camera: Camera3D = $Camera


func shake(amount: float) -> void:
	_shake = minf(_shake + amount, 1.2)


func snap(at: Vector2) -> void:
	_at = at


## `foe_at` is the nearest boss, or the hero's own position when there is none.
func tick(delta: float, hero: Vector2, facing: Vector2, foe_at: Vector2, wide: bool) -> void:
	_time += delta
	var gap := foe_at - hero
	_at = _at.lerp(hero + facing * 1.3 + (gap * 0.3).limit_length(5.0), 1.0 - exp(-delta * 6.0))
	_distance = lerpf(_distance, 41.0 if wide else 38.0 + clampf(gap.length() - 6.0, 0.0, 7.0), 1.0 - exp(-delta * 1.8))
	_shake = maxf(_shake - delta * 2.4, 0.0)
	var power := _shake * _shake * Settings.now.shake
	var jolt := Vector3(sin(_time * 71.0), sin(_time * 83.0 + 1.0), 0.0) * power * 0.75
	position = Vector3(_at.x, 0, _at.y)
	camera.position = Vector3(0, sin(PITCH), cos(PITCH)) * _distance + jolt
	camera.rotation = Vector3(-PITCH, 0, sin(_time * 61.0) * power * 0.02)
