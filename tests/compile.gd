extends Node
## Loads every script and scene, and every hero's ultimate clip and icon, so anything broken or missing fails loudly.


func _ready() -> void:
	var bad := 0
	for dir: String in ["core", "run", "ui"] as Array[String]:
		for file: String in DirAccess.get_files_at("res://" + dir):
			if file.ends_with(".gd") or file.ends_with(".tscn"):
				var r := load("res://%s/%s" % [dir, file])
				if r == null or (r is GDScript and not (r as GDScript).can_instantiate()):
					bad += 1
					print("BAD ", dir, "/", file)
	for id: StringName in Defs.heroes:
		if not load("res://assets/clips/%s.ogv" % id) is VideoStream:
			bad += 1
			print("NO CLIP ", id)
	bad += _check_icons()
	print("COMPILE bad=", bad)
	get_tree().quit(bad)


func _check_icons() -> int:
	var ids: Array[StringName] = [&"leap"]
	ids.append_array(Crisis.PLATE_ORDER)
	for hero: Defs.HeroDef in Defs.heroes.values():
		ids.append(hero.ult_icon())
	for power: Defs.PowerDef in Defs.powers.values():
		ids.append(power.id)
		ids.append(power.evo_id)
	ids.append_array(Defs.gear.keys())
	ids.append_array(Defs.notes.keys())
	ids.append_array(Defs.shop.keys())
	var bad := 0
	for kind: Pickups.Kind in Pickups.Kind.values():
		if kind == Pickups.Kind.SCRAP:
			continue  # Scraps use a separate sprite sheet.
		if not Pickups.ICONS.has(kind):
			print("MISSING PICKUP ICON ", Pickups.Kind.find_key(kind))
			bad += 1
		else:
			ids.append(Pickups.ICONS[kind])
	var seen: Dictionary[StringName, bool] = {}
	for id: StringName in ids:
		if seen.has(id) or Defs.icon(id) == null:
			print("REUSED OR MISSING ICON ", id)
			bad += 1
		seen[id] = true
	print("Checked ", ids.size(), " gameplay icons")
	return bad
