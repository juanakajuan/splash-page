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
	_check(not Defs.gear.has(&"magnet"), "Magnet Gloves should stay out of the gear pool")
	for power: Defs.PowerDef in Defs.powers.values():
		_check(Defs.gear.has(power.pair), "Missing evolution gear for " + power.title)
	var far := hero.pos + Vector2(15, 0)
	for kind: Pickups.Kind in Pickups.PINS:
		drops.drop(kind, hero.pos)
		drops.drop(kind, hero.pos)
	drops.tick(0.01)
	_check(drops.items.is_empty() and hero.pins.size() == 3, "Each pin should collect once")
	hero.hp = 50
	for i: int in Hero.WIND_KILLS - 1:
		hero.on_kill()
	_check(hero.hp == 50, "Second Wind triggered early")
	hero.on_kill()
	_check(hero.hp == 54, "Second Wind should heal twice the base amount")
	hero.ult = 0.0
	hero.leap()
	hero.leap()
	_check(is_equal_approx(hero.ult, 0.01), "Live Wire should only charge on successful leaps")
	var target := run.swarm.spawn(&"goon", hero.pos + Vector2(4.2, 0), true)
	run.swarm.tick(0.0)
	var before := target.hp
	hero.tick(Hero.LEAP_TIME)
	_check(before - target.hp >= 34.0, "Aftershock should extend and strengthen the landing")
	drops.drop(Pickups.Kind.FLASH_CELL, hero.pos)
	drops.drop_scrap(far + Vector2(1, 0), 1.0)
	drops.drop(Pickups.Kind.COLLECTORS_EDITION, hero.pos)
	drops.drop_scrap(far, 1.0)
	drops.drop(Pickups.Kind.BOX, far)
	drops.drop(Pickups.Kind.MAIL, far)
	drops.tick(0.01)
	_check(is_equal_approx(hero.ult, 0.21), "Flash Cell should charge the ultimate")
	for item: Pickups.Item in drops.items:
		_check(item.pulled == (item.kind == Pickups.Kind.SCRAP), "Collector's Edition should pull only comic scraps")
	drops.drop_scrap(far, 1.0)
	drops.tick(0.01)
	_check(not drops.items[-1].pulled, "Collector's Edition should skip future drops")
	for i: int in 120:
		drops.tick(1.0 / 60.0)
	_check(is_equal_approx(hero.xp, 2.0), "Both loose scraps should grant XP exactly once")
	run.swarm.kills = Pickups.FIRST_PIN_KILL - 1
	run.swarm.hurt(run.swarm.spawn(&"goon", far), 10000, &"test")
	run.swarm.hurt(target, 10000, &"test")
	var count := 0
	var boxes := 0
	for item: Pickups.Item in drops.items:
		if item.kind in Pickups.PINS:
			count += 1
		elif item.kind == Pickups.Kind.BOX:
			boxes += 1
	_check(count == 2, "First milestone and elite should each drop a pin")
	_check(boxes == 2, "Elite should still drop a stash")
	hero.ult = 0.0
	var cells := 0
	drops.items.clear()
	for i: int in 1500:
		hero.tick(0.02)
		run.swarm.kills += 1
		hero.on_kill()
		drops.drop_special(far, false, run.swarm.kills)
	for item: Pickups.Item in drops.items:
		cells += int(item.kind == Pickups.Kind.FLASH_CELL)
	_check(hero.ult > 0.3 and hero.ult < 0.4, "50 KOs a second for 30 seconds should charge about a third of an ultimate, not %.2f" % hero.ult)
	_check(cells == 1, "A page should drop one Flash Cell at most, not %d" % cells)
	run.fx.finish(0.0)
	print("DROPS bad=", _bad)
	get_tree().quit(_bad)
