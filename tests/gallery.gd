extends Node
## Photographs every screen and a staged moment of each kind, for judging the art by eye:
##   tests/gallery.sh <out folder> [width] [height] [only,these,names]

const FAST_SCALE := 10.0


## Holds its ground and aims at whoever is closest, so the fight stays in the middle of the picture.
class Stander:
	extends Bot

	func steer() -> void:
		_run.hero.steer = Vector2.ZERO
		var foe := _run.swarm.nearest(_run.hero.pos, 30.0)
		if foe:
			_run.hero.look(foe.pos - _run.hero.pos)


var _out := ""
var _only: PackedStringArray = []
var _run: Run
var _save_tasks: Array[int] = []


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
	for task: int in _save_tasks:
		WorkerThreadPool.wait_for_task_completion(task)
	get_tree().quit()


func _wanted(id: String) -> bool:
	return _only.is_empty() or _only.has(id)


func _any(ids: Array[String]) -> bool:
	return ids.any(_wanted)


func _frames(count: int = 2) -> void:
	for i: int in count:
		await get_tree().process_frame


## Advances scaled time (tweens and game timers) quickly without sleeping in real time.
func _settle(seconds: float) -> void:
	Engine.time_scale = FAST_SCALE
	await get_tree().create_timer(seconds, true, false, false).timeout
	Engine.time_scale = 1.0
	await _frames(2)


func _snap(id: String) -> void:
	if not _wanted(id):
		return
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var path := "%s/%s.png" % [_out, id]
	var task := WorkerThreadPool.add_task(func() -> void:
		var err := image.save_png(path)
		print("GALLERY %s %s %s" % [id, image.get_size(), error_string(err)]))
	_save_tasks.append(task)


func _menus() -> void:
	if not _any(["title", "heroes", "ultimate", "shop", "help", "settings", "settings_audio", "settings_gameplay", "settings_controls"]):
		return
	var title := (load("res://ui/title.tscn") as PackedScene).instantiate() as Title
	add_child(title)
	await _frames(3)
	await _snap("title")
	var screens: Dictionary[String, Callable] = {
		"heroes": title.show_heroes, "ultimate": title.show_ultimate.bind(&"granite"),
		"shop": title.show_shop, "help": title.show_help, "settings": title.show_settings,
	}
	for id: String in screens:
		if _wanted(id):
			screens[id].call()
			if id == "ultimate":
				await _wait_video(title)
			else:
				await _frames(3)
			await _snap(id)
	for i: int in range(1, SettingsPanel.TABS.size()):
		var id := "settings_" + SettingsPanel.TABS[i].to_lower()
		if _wanted(id):
			title.show_settings()
			var panel := title.find_children("*", "SettingsPanel", true, false)[0] as SettingsPanel
			panel._show(i)
			await _frames(3)
			await _snap(id)
	title.queue_free()
	await _frames(1)


func _wait_video(root: Node) -> void:
	var players := root.find_children("*", "VideoStreamPlayer", true, false)
	var player := players[0] as VideoStreamPlayer if players.size() == 1 else null
	var deadline := Time.get_ticks_msec() + 2000
	while player and player.stream_position <= 0.15 and Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
	await _frames(2)


## A fresh run on `page`, played by the bot, with a loadout that suits it.
func _start(hero: StringName, page: int, plates: int) -> void:
	if _run:
		_run.queue_free()
		await _frames(1)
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
	var canvas := _run.hud.get_node("Canvas") as HudCanvas
	var steps := roundi(seconds / 0.05)
	_run.set_process(false)
	for i: int in steps:
		_run._process(0.05)
		_run.panel._process(0.05)
		canvas._process(0.05)
		if get_tree().paused:
			get_tree().paused = false
	_run.set_process(true)
	await _frames(2)


func _clear_banners() -> void:
	var canvas := _run.hud.get_node("Canvas") as HudCanvas
	canvas.title_age = 99.0
	canvas.caption_age = 99.0
	canvas.boss_age = 99.0
	canvas.queue_redraw()


func _pages() -> void:
	if _any(["open", "early"]):
		await _start(&"halftone", 1, 0)
		await _play(0.9)
		await _snap("open")
		await _play(9.0)
		await _snap("early")
	if _any(["warning", "tight"]):
		await _start(&"ampere", 3, 1)
		await _play(10.0)
		_run.phase_left = 0.0
		await _play(1.6)
		await _snap("warning")
		_run.phase_left = 0.0
		await _play(0.05)
		await _settle(0.8)
		_run.phase_left = 25.0
		await _play(7.0)
		await _snap("tight")
	if _wanted("crowd"):
		await _start(&"moth", 6, 4)
		await _play(18.0)
		await _snap("crowd")
	if _wanted("melee"):
		await _melee()
	if _only.has("clutter_halftone"):
		await _clutter(&"halftone", Defs.MAX_LEVEL)
	if _only.has("clutter_moth"):
		await _clutter(&"moth", Defs.MAX_LEVEL + 1)
	if _wanted("lineup"):
		await _lineup()
	if _any(["pins", "pins_pause"]):
		await _start(&"halftone", 1, 1)
		_run.set_process(false)
		_clear_banners()
		for kind: Pickups.Kind in Pickups.PINS:
			_run.pickups.drop(kind, _run.hero.pos)
		_run.pickups.drop(Pickups.Kind.AFTERSHOCK, _run.hero.pos)
		_run.pickups.drop(Pickups.Kind.COLLECTORS_EDITION, _run.hero.pos + Vector2(-5, 1))
		_run.pickups.drop(Pickups.Kind.FLASH_CELL, _run.hero.pos + Vector2(5, 1))
		_run.pickups.drop(Pickups.Kind.LIVE_WIRE, _run.hero.pos + Vector2(1, -5))
		await _step_drops(30)
		await _snap("pins")
		_run.hud.show_pause(func() -> void: pass, func() -> void: pass)
		await _frames(2)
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


## The busiest a page gets, for judging what can be told apart.
func _melee() -> void:
	await _brawl(&"halftone")
	for i: int in 210:
		await _brawl_frame()
	Settings.now.fps_limit = 0
	await _snap("melee")


func _brawl(hero: StringName) -> void:
	await _start(hero, 6, 4)
	_run.bot = Stander.new(_run)
	_run.set_process(false)
	_clear_banners()
	var ids: Array[StringName] = [&"goon", &"ninja", &"robot", &"jetgoon", &"slime", &"fuse", &"goon", &"brute"]
	for i: int in 110:
		_run.swarm.spawn(ids[i % ids.size()], _run.hero.pos + Vector2.from_angle(i * 2.4) * (6.0 + i * 0.11), i == 50)
	# Debris moves in real time, so the frames have to keep pace with the 1/60 steps.
	Settings.now.fps_limit = 60


## Every frame is drawn, so debris moves as it does in play.
func _brawl_frame() -> void:
	_run.hero.hp = _run.hero.max_hp()
	_run._process(1.0 / 60.0)
	get_tree().paused = false
	await get_tree().process_frame


## Prints how much of the picture effects, shots and drops change, averaged over a brawl: the same frames with and
## without them. Run it before and after a change to the effects:  tests/gallery.sh <folder> 1600 900 clutter_moth
func _clutter(hero: StringName, level: int) -> void:
	seed(11)
	await _brawl(hero)
	for id: StringName in _run.hero.powers:
		_run.hero.powers[id] = level
	_run.hud.visible = false
	var layers: Array[Node3D] = [_run.fx, _run.shots, _run.powers, _run.pickups]
	var total := 0.0
	var samples := 0
	for i: int in 300:
		await _brawl_frame()
		if i < 60 or i % 12 != 0:
			continue
		var pictures: Array[Image] = []
		for shown: bool in [true, false] as Array[bool]:
			for layer: Node3D in layers:
				layer.visible = shown
			await RenderingServer.frame_post_draw
			var image := get_viewport().get_texture().get_image()
			image.convert(Image.FORMAT_RGB8)
			pictures.append(image)
		for layer: Node3D in layers:
			layer.visible = true
		var change: float = pictures[0].compute_image_metrics(pictures[1], false)["mean"]
		total += change / 255.0
		samples += 1
	Settings.now.fps_limit = 0
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/clutter_%s.png" % [_out, hero])
	print("GALLERY clutter_%s level %d: %.2f%% OK" % [hero, level, total / samples * 100.0])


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
	await _frames(2)
	await _snap("lineup")


## Every size of comic scrap lying around the hero, then the moment they are all swept up.
func _drops(collectors_edition: bool) -> void:
	await _start(&"halftone", 1, 4)
	_run.set_process(false)
	_clear_banners()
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
	await _frames(2)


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
			await _settle(0.9)
			await _snap(id)
	if _wanted("cut_in"):
		hud.cut_in(func() -> void: pass)
		await get_tree().create_timer(0.42, true, false, true).timeout
		await _snap("cut_in")
