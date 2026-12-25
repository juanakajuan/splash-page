class_name Foe
extends RefCounted
## One villain. Plain data; Swarm moves it and BossBrain thinks for the big ones.

var def: Defs.FoeDef
var pos := Vector2.ZERO
var knock := Vector2.ZERO
var hp := 1.0
var max_hp := 1.0
var speed := 1.0
var damage := 1.0
var radius := 0.5
var size := 1.0
var height := 0.0
var elite := false
var small := false
var phase := 0.0
var flip := 1.0
var row := 0
var flash := 0.0
var stun := 0.0
var slow := 0.0
var mark := 0.0
var mark_max := 5.0
var wait := 0.0
var action := 0.0
var aim := Vector2.ZERO
var shield_wait := 0.0
var alive := true
var brain: BossBrain
var boxes := 0


func ground() -> Vector3:
	return Vector3(pos.x, height, pos.y)


func top() -> Vector3:
	return Vector3(pos.x, height + 1.9 * size * def.cell / 192.0, pos.y)
