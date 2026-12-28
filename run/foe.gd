class_name Foe
extends RefCounted
## One villain. Plain data; Swarm moves it and BossBrain thinks for the big ones.


## A flight across the street after a very big punch.
class Toss:
	extends RefCounted
	var vel: Vector2
	var damage: float
	var left: float

	func _init(p_vel: Vector2, p_damage: float, p_left: float) -> void:
		vel = p_vel
		damage = p_damage
		left = p_left


var def: Defs.FoeDef
var pos := Vector2.ZERO
var knock := Vector2.ZERO
var hp := 1.0
var max_hp := 1.0
var speed := 1.0
var damage := 1.0
## How many ordinary villains this one stands for. See PageDef.strength.
var strength := 1.0
var radius := 0.5
var size := 1.0
var height := 0.0
var elite := false
var small := false
var phase := 0.0
var flip := 1.0
var row := 0
var flash := -1.0
var stun := 0.0
var slow := 0.0
var wait := 0.0
var action := 0.0
var aim := Vector2.ZERO
var shield_wait := 0.0
var alive := true
## Under the Night Moth's lamp: walks to it, ignores the hero, and every hit is critical.
var lured := false
var toss: Toss
var brain: BossBrain
var boxes := 0


func ground() -> Vector3:
	return Vector3(pos.x, height, pos.y)


func top() -> Vector3:
	return Vector3(pos.x, height + 1.9 * size * def.cell / 192.0, pos.y)
