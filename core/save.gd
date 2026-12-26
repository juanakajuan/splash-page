extends Node
## Progress on disk, plus the choices that carry from the menu into a run.

const PATH := "user://save.cfg"
const MAX_PRINTING := 5

var coins := 0
var ranks: Dictionary[StringName, int] = {}
var unlocked: Dictionary[StringName, bool] = {&"halftone": true}
var best_page := 0
var best_kills := 0
var total_rescues := 0
var wins := 0
var top_printing := 1
var seen_intro := false

var hero_id: StringName = &"halftone"
var printing := 1
## Tests and bots switch this off so they never touch the player's save.
var persist := true


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.get_cmdline_user_args().has("--bot"):
		persist = false
		for arg: String in OS.get_cmdline_user_args():
			if arg.begins_with("--hero="):
				hero_id = StringName(arg.get_slice("=", 1))
			elif arg.begins_with("--printing="):
				printing = arg.get_slice("=", 1).to_int()
	else:
		_load()
	_bind_pad(&"ui_accept", JOY_BUTTON_A)
	_bind_pad(&"ui_cancel", JOY_BUTTON_B)


## Godot's built-in menu actions have no face buttons on a gamepad.
func _bind_pad(action: StringName, button: JoyButton) -> void:
	var event := InputEventJoypadButton.new()
	event.button_index = button
	event.device = -1
	if not InputMap.action_has_event(action, event):
		InputMap.action_add_event(action, event)


func rank(id: StringName) -> int:
	return ranks.get(id, 0)


func price(def: Defs.ShopDef) -> int:
	return roundi(def.cost * pow(1.6, rank(def.id)))


func buy(def: Defs.ShopDef) -> bool:
	var cost := price(def)
	if rank(def.id) >= def.ranks or coins < cost:
		return false
	coins -= cost
	ranks[def.id] = rank(def.id) + 1
	store()
	return true


func refund() -> void:
	for id: StringName in Defs.shop:
		var def := Defs.shop[id]
		while rank(id) > 0:
			ranks[id] = rank(id) - 1
			coins += price(def)
	store()


## Returns the title of the hero if this call is what unlocked them.
func unlock(id: StringName) -> String:
	if unlocked.get(id, false):
		return ""
	unlocked[id] = true
	store()
	return Defs.heroes[id].title


func store() -> void:
	if not persist:
		return
	var c := ConfigFile.new()
	c.set_value("progress", "coins", coins)
	for id: StringName in ranks:
		c.set_value("shop", String(id), ranks[id])
	for id: StringName in unlocked:
		c.set_value("heroes", String(id), unlocked[id])
	c.set_value("progress", "best_page", best_page)
	c.set_value("progress", "best_kills", best_kills)
	c.set_value("progress", "total_rescues", total_rescues)
	c.set_value("progress", "wins", wins)
	c.set_value("progress", "top_printing", top_printing)
	c.set_value("progress", "seen_intro", seen_intro)
	var err := c.save(PATH)
	if err != OK:
		push_error("Could not write %s: %s" % [PATH, error_string(err)])


func _load() -> void:
	var c := ConfigFile.new()
	var err := c.load(PATH)
	if err != OK:
		if err != ERR_FILE_NOT_FOUND:
			var backup := PATH + ".bad"
			var copy_err := DirAccess.copy_absolute(
				ProjectSettings.globalize_path(PATH),
				ProjectSettings.globalize_path(backup),
			)
			if copy_err != OK:
				push_error("Could not load %s (%s) and could not back it up to %s (%s)" % [
					PATH, error_string(err), backup, error_string(copy_err),
				])
			else:
				push_error("Could not load %s (%s); backed up to %s" % [PATH, error_string(err), backup])
		return
	coins = read_int(c, "progress", "coins", 0, 0, 9999999)
	best_page = read_int(c, "progress", "best_page", 0, 0, Defs.PAGES)
	best_kills = read_int(c, "progress", "best_kills", 0, 0, 9999999)
	total_rescues = read_int(c, "progress", "total_rescues", 0, 0, 9999999)
	wins = read_int(c, "progress", "wins", 0, 0, 9999999)
	top_printing = read_int(c, "progress", "top_printing", 1, 1, MAX_PRINTING)
	seen_intro = read_bool(c, "progress", "seen_intro", false)
	for id: StringName in Defs.shop:
		ranks[id] = read_int(c, "shop", String(id), 0, 0, Defs.shop[id].ranks)
	for id: StringName in Defs.heroes:
		if read_bool(c, "heroes", String(id), false):
			unlocked[id] = true


func read_int(c: ConfigFile, section: String, key: String, fallback: int, low: int, high: int) -> int:
	var v: Variant = c.get_value(section, key, fallback)
	if v is int:
		var n: int = v
		return clampi(n, low, high)
	return fallback


func read_float(c: ConfigFile, section: String, key: String, fallback: float, low: float = 0.0, high: float = 1.0) -> float:
	var v: Variant = c.get_value(section, key, fallback)
	if v is float:
		var n: float = v
		return clampf(n, low, high)
	return fallback


func read_bool(c: ConfigFile, section: String, key: String, fallback: bool) -> bool:
	var v: Variant = c.get_value(section, key, fallback)
	if v is bool:
		var b: bool = v
		return b
	return fallback
