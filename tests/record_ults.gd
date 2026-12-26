extends Node
## Stages one hero's ultimate for tests/record_ults.sh, which records it with Godot's movie writer.
## Prints the first and last movie frames worth keeping.

const CROWD := 70
## Where on the screen the hero aims, as a part of its size. The rest aim below themselves and so face the viewer.
const AIM: Dictionary[StringName, Vector2] = {&"halftone": Vector2(0.85, 0.62), &"moth": Vector2(0.68, 0.62)}
const LEAD_IN := 1.1
## How long each clip runs after the button press: the cut-in, the ultimate, and a moment to see what is left.
const TAIL: Dictionary[StringName, float] = {&"halftone": 3.2, &"ampere": 6.2, &"moth": 7.9, &"granite": 7.0}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	# record_ults.sh enlarges the project's window to record more pixels. The layout stays the size it is in play.
	get_window().content_scale_size = Vector2i(1600, 900)
	var hero: StringName = &""
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--hero="):
			hero = StringName(arg.get_slice("=", 1))
	if not TAIL.has(hero):
		push_error("No clip length for a hero called '%s'" % hero)
		get_tree().quit(1)
		return
	Save.persist = false
	Save.hero_id = hero
	Save.best_page = Defs.pages.size()
	AudioServer.set_bus_mute(AudioServer.get_bus_index(&"Music"), true)
	# Clips are recorded loud: the game turns them down again when it plays them.
	Settings.now.master_volume = 1.0
	Settings.now.sfx_volume = 0.8
	Sfx.apply_volume()
	seed(5)
	var run := (load("res://run/run.tscn") as PackedScene).instantiate() as Run
	add_child(run)
	_stage(run)
	# Stop the page-opening fanfare so the clip can start immediately without 50 discarded lead-in frames.
	for child: Node in Sfx.get_children():
		if child is AudioStreamPlayer:
			(child as AudioStreamPlayer).stop()
	_gather(run)
	await _wait(0.1)
	var first := Engine.get_process_frames()
	await _wait(LEAD_IN)
	run.hero.ult = 1.0
	run.unleash()
	await _perform(run, TAIL[hero])
	print("CLIP %d %d" % [first, Engine.get_process_frames()])
	get_tree().quit()


## Walks the hero the way each ultimate wants, through the same keys a player uses.
func _perform(run: Run, seconds: float) -> void:
	var left := seconds
	var began := -1.0
	while left > 0.0:
		left -= get_process_delta_time()
		# A comic stash picked up on the way would stop the show.
		run._modals.clear()
		var act := run.ultimates.act
		var steer := Vector2.ZERO
		if act:
			began = run.time if began < 0.0 else began
			if act is Ultimates.LiveWire:
				steer = Vector2.from_angle((run.time - began) * 2.0 - PI * 0.5)
			elif act is Ultimates.Giant:
				steer = Vector2.from_angle((run.time - began) * 1.0)
		_steer(steer)
		await get_tree().process_frame


func _steer(to: Vector2) -> void:
	for action: StringName in [&"left", &"right", &"up", &"down"] as Array[StringName]:
		Input.action_release(action)
	Input.action_press(&"right" if to.x > 0.0 else &"left", absf(to.x))
	Input.action_press(&"down" if to.y > 0.0 else &"up", absf(to.y))


## Only the ultimate should be on show: no overlay, no automatic attacks, no levelling up, no page turn.
func _stage(run: Run) -> void:
	(run.hud.get_node("Canvas") as CanvasItem).visible = false
	run.hero.level = 6
	run.hero.powers.clear()
	# Lamplight sets villains up for the Moth's own discs, so let those fly.
	if run.hero.def.id == &"moth":
		run.hero.powers[&"disc"] = 3
	run.hero.stats[Defs.Stat.GROWTH] = -1.0
	run.note.quota = 0.0
	run.note.taken = 0.0
	run.phase_left = 999.0
	# Tough enough that stuns and repeat hits get to show.
	run.swarm.hp_scale = 4.0
	# Closer than in play, because the clip is shown smaller than the game.
	run.rig.camera.fov = 23.0
	var aim: Vector2 = AIM.get(run.hero.def.id, Vector2(0.6, 0.85))
	get_viewport().warp_mouse(get_viewport().get_visible_rect().size * aim)


func _gather(run: Run) -> void:
	var ids: Array[StringName] = [&"goon", &"goon", &"ninja", &"slime", &"robot"]
	for i: int in CROWD:
		var away := Vector2.from_angle(i * 2.4) * lerpf(6.5, 19.0, float(i) / CROWD)
		# Full Bleed needs a mob to punch.
		if run.hero.def.id == &"halftone" and i % 2 == 0:
			away = Vector2.from_angle(0.35 + sin(i * 1.7) * 0.3) * lerpf(6.5, 15.0, float(i) / CROWD)
		run.swarm.spawn(ids[i % ids.size()], run.city.resolve(run.hero.pos + away, 0.6))


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true).timeout
