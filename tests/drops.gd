extends Node
## Exercise the real collection loop with a fixed loadout and no player save writes.

var _bad := 0


func _check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		_bad += 1


func _ready() -> void:
	Save.persist = false
	Save.ranks.clear()
	seed(42)
	var run := preload("res://run/run.tscn").instantiate() as Run
	add_child(run)
	run.set_process(false)
	run.fx.begin(0.0)
	var hero := run.hero
	var drops := run.pickups
	var far := hero.pos + Vector2(15, 0)
	for kind: Pickups.Kind in Pickups.PINS:
		drops.drop(kind, hero.pos)
		drops.drop(kind, hero.pos)
	drops.tick(0.01)
	_check(drops.items.is_empty() and hero.pins.size() == 3, "Each pin should collect once")
	hero.hp = 50
	for i: int in 19:
		hero.on_kill()
	_check(hero.hp == 50, "Second Wind triggered early")
	hero.on_kill()
	_check(hero.hp == 54, "Second Wind should heal twice the base amount")
	hero.leap()
	hero.leap()
	_check(is_equal_approx(hero.ult, 0.08), "Live Wire should only charge on successful leaps")
	var target := run.swarm.spawn(&"goon", hero.pos + Vector2(4.2, 0), true)
	run.swarm.tick(0.0)
	var before := target.hp
	hero.tick(Hero.LEAP_TIME)
	_check(before - target.hp >= 34.0, "Aftershock should extend and strengthen the landing")
	drops.drop(Pickups.Kind.FLASH_CELL, hero.pos)
	drops.drop(Pickups.Kind.INK_RUSH, hero.pos)
	drops.drop_ink(far, 1.0)
	drops.drop(Pickups.Kind.BOX, far)
	drops.drop(Pickups.Kind.MAIL, far)
	drops.tick(0.01)
	_check(is_equal_approx(hero.ult, 0.38), "Flash Cell should charge the ultimate")
	for item: Pickups.Item in drops.items:
		_check(item.pulled == (item.kind == Pickups.Kind.INK), "Ink Rush should pull only ink")
	drops.drop_ink(far, 1.0)
	drops.tick(0.01)
	_check(not drops.items[-1].pulled, "Ink Rush should skip future drops")
	run.swarm.kills = Pickups.FIRST_PIN_KILL - 1
	run.swarm.hurt(run.swarm.spawn(&"goon", far), 10000)
	run.swarm.hurt(target, 10000)
	var count := 0
	var boxes := 0
	for item: Pickups.Item in drops.items:
		if item.kind in Pickups.PINS:
			count += 1
		elif item.kind == Pickups.Kind.BOX:
			boxes += 1
	_check(count == 2, "First milestone and elite should each drop a pin")
	_check(boxes == 2, "Elite should still drop a stash")
	run.fx.finish(0.0)
	print("DROPS bad=", _bad)
	get_tree().quit(_bad)
