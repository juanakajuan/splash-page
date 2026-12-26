class_name Draft
extends RefCounted
## Works out what a level-up or a comic stash can offer.

enum Kind { POWER, GEAR, EVOLVE, HEAL, COINS }


class Offer:
	extends RefCounted
	var kind: Kind
	var id: StringName
	var level := 1

	func _init(p_kind: Kind, p_id: StringName, p_level: int) -> void:
		kind = p_kind
		id = p_id
		level = p_level

	func icon() -> StringName:
		return Defs.powers[id].evo_id if kind == Kind.EVOLVE else id

	func title() -> String:
		match kind:
			Kind.POWER:
				return Defs.powers[id].title
			Kind.GEAR:
				return Defs.gear[id].title
			Kind.EVOLVE:
				return Defs.powers[id].evo_title
			Kind.HEAL:
				return "Hot Dog"
		return "Back Pay"

	func text() -> String:
		match kind:
			Kind.POWER:
				return Defs.powers[id].blurb if level == 1 else Defs.powers[id].notes[level - 2]
			Kind.GEAR:
				return Defs.gear[id].blurb
			Kind.EVOLVE:
				return Defs.powers[id].evo_blurb
			Kind.HEAL:
				return "Restores 30 health. Street food, no questions."
		return "15 royalties, straight to your account."

	func tag() -> String:
		match kind:
			Kind.POWER, Kind.GEAR:
				return "NEW!" if level == 1 else "LEVEL %d" % level
			Kind.EVOLVE:
				return "EVOLVED!"
		return "BONUS"

	func colour() -> Color:
		match kind:
			Kind.POWER:
				return Defs.RED
			Kind.GEAR:
				return Defs.BLUE
			Kind.EVOLVE:
				return Defs.MAGENTA
		return Defs.GREEN.darkened(0.25)


static func options(hero: Hero, amount: int) -> Array[Offer]:
	var pool: Array[Offer] = []
	var weights: Array[float] = []
	for id: StringName in Defs.powers:
		var level: int = hero.powers.get(id, 0)
		if level == 0 and hero.powers.size() >= Defs.POWER_SLOTS or level >= Defs.MAX_LEVEL:
			continue
		pool.append(Offer.new(Kind.POWER, id, level + 1))
		weights.append(1.5 if level > 0 else 1.0)
	for id: StringName in Defs.gear:
		var level: int = hero.gear.get(id, 0)
		if level == 0 and hero.gear.size() >= Defs.GEAR_SLOTS or level >= Defs.MAX_LEVEL:
			continue
		pool.append(Offer.new(Kind.GEAR, id, level + 1))
		weights.append(1.5 if _pairs_with_owned(hero, id) and level == 0 else 0.8)
	var out: Array[Offer] = []
	while out.size() < amount and not pool.is_empty():
		var pick_weights := weights
		if out.size() == amount - 1 and not out.any(func(o: Offer) -> bool: return o.kind == Kind.POWER):
			if pool.any(func(o: Offer) -> bool: return o.kind == Kind.POWER):
				pick_weights = []
				for j: int in pool.size():
					pick_weights.append(weights[j] if pool[j].kind == Kind.POWER else 0.0)
		var i := _weighted(pick_weights)
		out.append(pool[i])
		pool.remove_at(i)
		weights.remove_at(i)
	if out.is_empty():
		out = [Offer.new(Kind.HEAL, &"hotdog", 1), Offer.new(Kind.COINS, &"coin", 1)]
	return out


## Comic stashes only improve what you already own, unless something is ready to evolve.
static func box(hero: Hero, amount: int) -> Array[Offer]:
	var out: Array[Offer] = []
	for id: StringName in hero.powers:
		if hero.powers[id] == Defs.MAX_LEVEL and hero.gear.has(Defs.powers[id].pair):
			out.append(Offer.new(Kind.EVOLVE, id, Defs.MAX_LEVEL + 1))
			break
	var powers: Dictionary[StringName, int] = hero.powers.duplicate()
	var gear: Dictionary[StringName, int] = hero.gear.duplicate()
	while out.size() < amount:
		var pool: Array[Offer] = []
		for id: StringName in powers:
			if powers[id] < Defs.MAX_LEVEL:
				pool.append(Offer.new(Kind.POWER, id, powers[id] + 1))
		for id: StringName in gear:
			if gear[id] < Defs.MAX_LEVEL:
				pool.append(Offer.new(Kind.GEAR, id, gear[id] + 1))
		if pool.is_empty():
			break
		var pick: Offer = pool[randi() % pool.size()]
		out.append(pick)
		if pick.kind == Kind.POWER:
			powers[pick.id] = pick.level
		else:
			gear[pick.id] = pick.level
	if out.is_empty():
		out.append(Offer.new(Kind.COINS, &"coin", 1))
	return out


static func apply(run: Run, offer: Offer) -> void:
	match offer.kind:
		Kind.POWER, Kind.EVOLVE:
			run.hero.powers[offer.id] = offer.level
		Kind.GEAR:
			run.hero.gear[offer.id] = offer.level
		Kind.HEAL:
			run.hero.heal(30.0)
		Kind.COINS:
			run.add_coins(15)
	run.hero.recalc()


static func _pairs_with_owned(hero: Hero, gear_id: StringName) -> bool:
	for id: StringName in hero.powers:
		if Defs.powers[id].pair == gear_id:
			return true
	return false


static func _weighted(weights: Array[float]) -> int:
	var total := 0.0
	for w: float in weights:
		total += w
	var roll := randf() * total
	for i: int in weights.size():
		roll -= weights[i]
		if roll <= 0.0:
			return i
	return weights.size() - 1
