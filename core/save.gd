extends Node
## Progress and settings on disk, plus the choices that carry from the menu into a run.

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

var music_volume := 0.7
var sfx_volume := 0.8
var shake := 1.0
var numbers := true
var fullscreen := false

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
	apply_window()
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


func apply_window() -> void:
	if DisplayServer.get_name() == "headless" or not persist:
		return
	var mode := DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
	if DisplayServer.window_get_mode() != mode:
		DisplayServer.window_set_mode(mode)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"fullscreen"):
		fullscreen = not fullscreen
		apply_window()
		store()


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
	c.set_value("settings", "music", music_volume)
	c.set_value("settings", "sfx", sfx_volume)
	c.set_value("settings", "shake", shake)
	c.set_value("settings", "numbers", numbers)
	c.set_value("settings", "fullscreen", fullscreen)
	var err := c.save(PATH)
	if err != OK:
		push_error("Could not write %s: %s" % [PATH, error_string(err)])


func _load() -> void:
	var c := ConfigFile.new()
	if c.load(PATH) != OK:
		return
	coins = _int(c, "progress", "coins", 0, 0, 9999999)
	best_page = _int(c, "progress", "best_page", 0, 0, Defs.PAGES)
	best_kills = _int(c, "progress", "best_kills", 0, 0, 9999999)
	total_rescues = _int(c, "progress", "total_rescues", 0, 0, 9999999)
	wins = _int(c, "progress", "wins", 0, 0, 9999999)
	top_printing = _int(c, "progress", "top_printing", 1, 1, MAX_PRINTING)
	seen_intro = _bool(c, "progress", "seen_intro", false)
	music_volume = _float(c, "settings", "music", music_volume)
	sfx_volume = _float(c, "settings", "sfx", sfx_volume)
	shake = _float(c, "settings", "shake", shake)
	numbers = _bool(c, "settings", "numbers", numbers)
	fullscreen = _bool(c, "settings", "fullscreen", fullscreen)
	for id: StringName in Defs.shop:
		ranks[id] = _int(c, "shop", String(id), 0, 0, Defs.shop[id].ranks)
	for id: StringName in Defs.heroes:
		if _bool(c, "heroes", String(id), false):
			unlocked[id] = true


func _int(c: ConfigFile, section: String, key: String, fallback: int, low: int, high: int) -> int:
	var v: Variant = c.get_value(section, key, fallback)
	if v is int:
		var n: int = v
		return clampi(n, low, high)
	return fallback


func _float(c: ConfigFile, section: String, key: String, fallback: float) -> float:
	var v: Variant = c.get_value(section, key, fallback)
	if v is float:
		var n: float = v
		return clampf(n, 0.0, 1.0)
	return fallback


func _bool(c: ConfigFile, section: String, key: String, fallback: bool) -> bool:
	var v: Variant = c.get_value(section, key, fallback)
	if v is bool:
		var b: bool = v
		return b
	return fallback
