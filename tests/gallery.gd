extends Node
## Photographs every screen and a staged moment of each kind, for judging the art by eye:
##   tests/gallery.sh <out folder> [width] [height] [only,these,names]

const SETTLE := 0.7

var _out := ""
var _only: PackedStringArray = []
var _run: Run


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",", false)
	Save.persist = false
	Save.top_printing = 3
	Save.coins = 420
	Save.best_page = 5
	Save.best_kills = 1204
	for id: StringName in Defs.heroes:
		Save.unlocked[id] = true
	AudioServer.set_bus_mute(0, true)
	seed(11)
	await _menus()
	await _pages()
	await _interrupts()
	get_tree().quit()


func _wanted(id: String) -> bool:
	return _only.is_empty() or _only.has(id)


func _any(ids: Array[String]) -> bool:
	return ids.any(_wanted)


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, false, true).timeout


func _snap(id: String) -> void:
	if not _wanted(id):
		return
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var err := image.save_png("%s/%s.png" % [_out, id])
	print("GALLERY %s %s %s" % [id, image.get_size(), error_string(err)])


func _menus() -> void:
	if not _any(["title", "heroes", "ultimate", "shop", "help", "settings", "settings_audio", "settings_gameplay", "settings_controls"]):
		return
	var title := (load("res://ui/title.tscn") as PackedScene).instantiate() as Title
	add_child(title)
	await _wait(SETTLE)
	await _snap("title")
	var screens: Dictionary[String, Callable] = {
		"heroes": title.show_heroes, "ultimate": title.show_ultimate.bind(&"granite"),
		"shop": title.show_shop, "help": title.show_help, "settings": title.show_settings,
	}
	for id: String in screens:
		if _wanted(id):
			screens[id].call()
			await _wait(SETTLE)
			await _snap(id)
	for i: int in range(1, SettingsPanel.TABS.size()):
		var id := "settings_" + SettingsPanel.TABS[i].to_lower()
		if _wanted(id):
			title.show_settings()
			var panel := title.find_children("*", "SettingsPanel", true, false)[0] as SettingsPanel
			panel._show(i)
			await _wait(SETTLE)
			await _snap(id)
	title.queue_free()
	await _wait(0.1)


## A fresh run on `page`, played by the bot, with a loadout that suits it.
func _start(hero: StringName, page: int, plates: int) -> void:
	if _run:
		_run.queue_free()
		await _wait(0.05)
	get_tree().paused = false
	Save.hero_id = hero
	_run = (load("res://run/run.tscn") as PackedScene).instantiate() as Run
	add_child(_run)
	_run.city.city_seed = 7
	_run.bot = Bot.new(_run)
	_run.hero.stats[Defs.Stat.REVIVE] = 0.0
	var ids := Defs.powers.keys()
	for i: int in mini(page, Defs.POWER_SLOTS):
		_run.hero.powers[ids[i]] = mini(page, Defs.MAX_LEVEL)
	var gear := Defs.gear.keys()
	for i: int in mini(page - 1, Defs.GEAR_SLOTS):
		_run.hero.gear[gear[i]] = 3
	var ink := Vector4(0.12, 0.12, 0.12, 0.0)
	for i: int in plates:
		_run.hero.plates[Crisis.PLATE_ORDER[i]] = true
		ink[i] = 1.0
	_run.crisis._ink = ink
	_run.crisis._push_ink()
	_run.hero.recalc()
	if page > 1:
		_run._begin_page(page)


func _play(seconds: float) -> void:
	Engine.time_scale = 3.0
	await _wait(seconds / 3.0)
	Engine.time_scale = 1.0
	await _wait(0.2)


func _pages() -> void:
	if _any(["open", "early"]):
		await _start(&"halftone", 1, 0)
		await _wait(0.9)
		await _snap("open")
		await _play(9.0)
		await _snap("early")
	if _any(["warning", "tight"]):
		await _start(&"ampere", 3, 1)
		await _play(10.0)
		_run.phase_left = 0.0
		await _wait(1.6)
		await _snap("warning")
		_run.phase_left = 0.0
		await _wait(0.4)
		_run.phase_left = 25.0
		await _play(7.0)
		await _snap("tight")
	if _wanted("crowd"):
		await _start(&"moth", 6, 4)
		await _play(18.0)
		await _snap("crowd")
	if _wanted("lineup"):
		await _lineup()
	if _any(["pins", "pins_pause"]):
		await _start(&"halftone", 1, 1)
		_run.set_process(false)
		await _wait(3.0)
		for kind: Pickups.Kind in Pickups.PINS:
			_run.pickups.drop(kind, _run.hero.pos)
		_run.pickups.drop(Pickups.Kind.AFTERSHOCK, _run.hero.pos)
		_run.pickups.drop(Pickups.Kind.COLLECTORS_EDITION, _run.hero.pos + Vector2(-5, 1))
		_run.pickups.drop(Pickups.Kind.FLASH_CELL, _run.hero.pos + Vector2(5, 1))
		_run.pickups.drop(Pickups.Kind.LIVE_WIRE, _run.hero.pos + Vector2(1, -5))
		await _step_drops(30)
		await _snap("pins")
		_run.hud.show_pause(func() -> void: pass, func() -> void: pass)
		await _snap("pins_pause")
	if _any(["drops", "drops_krak"]):
		await _drops(false)
	if _wanted("collectors_edition"):
		await _drops(true)
	for id: StringName in [&"primate", &"tyrant", &"editor"] as Array[StringName]:
		if _wanted(id):
			await _start(&"granite", 5, 4)
			_run._enter_boss(id, 1.0)
			await _play(5.0)
			await _snap(id)


## Every villain and prop-sized pickup standing still around the hero, for close inspection.
func _lineup() -> void:
	await _start(&"halftone", 1, 4)
	_run.set_process(false)
	_run.fx.begin(0.0)
	var i := 0
	for id: StringName in Defs.foes:
		if Defs.foes[id].brain == Defs.Brain.BOSS:
			continue
		var f := _run.swarm.spawn(id, _run.hero.pos + Vector2((i % 4 - 1.5) * 4.0, floorf(i / 4.0) * 5.0 - 3.6))
		f.stun = 1.0
		i += 1
	_run.swarm.tick(0.0)
	for f: Foe in _run.swarm.foes:
		f.stun = 0.0
	_run.swarm._draw()
	_run.hero.tick(0.0)
	_run.fx.finish(0.0)
	await _wait(0.2)
	await _snap("lineup")


## Every size of comic scrap lying around the hero, then the moment they are all swept up.
func _drops(collectors_edition: bool) -> void:
	await _start(&"halftone", 1, 4)
	_run.set_process(false)
	await _wait(3.0)
	for i: int in 36:
		var value: float = [1.0, 1.0, 3.0, 8.0][i % 4]
		_run.pickups.drop_scrap(_run.hero.pos + Vector2.from_angle(i * 0.7) * (3.6 + i * 0.16), value)
	await _step_drops(60)
	if collectors_edition:
		_run.pickups.drop(Pickups.Kind.COLLECTORS_EDITION, _run.hero.pos)
		await _step_drops(15)
		await _snap("collectors_edition")
		return
	await _snap("drops")
	_run.pickups.vacuum = true
	await _step_drops(22)
	await _snap("drops_krak")


func _step_drops(frames: int) -> void:
	for i: int in frames:
		_run.fx.begin(1.0 / 60.0)
		_run.pickups.tick(1.0 / 60.0)
		_run.hero.tick(0.0)
		_run.fx.finish(1.0 / 60.0)
		await get_tree().process_frame


func _interrupts() -> void:
	if not _any(["draft", "box", "notes", "pause", "cut_in", "results", "won"]):
		return
	await _start(&"halftone", 4, 3)
	await _play(4.0)
	get_tree().paused = true
	var none := func(_x: Variant = null) -> void: pass
	var hud := _run.hud
	var picks: Array[Defs.NoteDef] = [Defs.notes[&"villains"], Defs.notes[&"rushed"]]
	var news: Array[String] = ["The Night Moth joins the roster!"]
	var screens: Dictionary[String, Callable] = {
		"draft": func() -> void: hud.show_draft(Draft.options(_run.hero, 3), 1, none, none),
		"box": func() -> void: hud.show_box(Draft.box(_run.hero, 5), none),
		"notes": func() -> void: hud.show_notes(5, picks, none),
		"pause": func() -> void: hud.show_pause(none, none),
		"results": func() -> void: hud.show_results(214, news),
		"won": func() -> void:
			_run.won = true
			hud.show_results(214, news),
	}
	for id: String in screens:
		if _wanted(id):
			screens[id].call()
			await _wait(SETTLE + 0.2)
			await _snap(id)
	if _wanted("cut_in"):
		hud.cut_in(func() -> void: pass)
		await _wait(0.42)
		await _snap("cut_in")
