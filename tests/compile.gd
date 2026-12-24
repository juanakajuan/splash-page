extends Node
## Loads every script and scene so a parse error anywhere fails loudly.


func _ready() -> void:
	var bad := 0
	for dir: String in ["core", "run", "ui"] as Array[String]:
		for file: String in DirAccess.get_files_at("res://" + dir):
			if file.ends_with(".gd") or file.ends_with(".tscn"):
				var r := load("res://%s/%s" % [dir, file])
				if r == null or (r is GDScript and not (r as GDScript).can_instantiate()):
					bad += 1
					print("BAD ", dir, "/", file)
	print("COMPILE bad=", bad)
	get_tree().quit(bad)
