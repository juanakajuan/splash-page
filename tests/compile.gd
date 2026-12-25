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
		if Defs.icon(Defs.heroes[id].ult_icon()) == null:
			bad += 1
			print("NO ULTIMATE ICON ", id)
	print("COMPILE bad=", bad)
	get_tree().quit(bad)
