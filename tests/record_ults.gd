extends Node
## Stages one hero's ultimate for tests/record_ults.sh, which records it with Godot's movie writer.
## Prints the first and last movie frames worth keeping.

const CROWD := 70
const LEAD_IN := 1.1
## How long each clip runs after the button press: the cut-in, the ultimate, and a moment to see what is left.
const TAIL: Dictionary[StringName, float] = {&"halftone": 2.9, &"ampere": 5.4, &"moth": 5.2, &"granite": 3.9}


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
	await _wait(TAIL[hero])
	print("CLIP %d %d" % [first, Engine.get_process_frames()])
	get_tree().quit()


## Only the ultimate should be on show: no overlay, no automatic attacks, no levelling up, no page turn.
func _stage(run: Run) -> void:
	(run.hud.get_node("Canvas") as CanvasItem).visible = false
	run.hero.level = 6
	run.hero.powers.clear()
	run.hero.stats[Defs.Stat.GROWTH] = -1.0
	run.note.quota = 0.0
	run.note.taken = 0.0
	run.phase_left = 999.0
	# Tough enough that stuns and repeat hits get to show.
	run.swarm.hp_scale = 4.0
	# Closer than in play, because the clip is shown smaller than the game.
	run.rig.camera.fov = 23.0
	# Heroes face the mouse, so rest it below them and they face the viewer.
	get_viewport().warp_mouse(get_viewport().get_visible_rect().size * Vector2(0.6, 0.85))


func _gather(run: Run) -> void:
	var ids: Array[StringName] = [&"goon", &"goon", &"ninja", &"slime", &"robot"]
	for i: int in CROWD:
		var away := Vector2.from_angle(i * 2.4) * lerpf(6.5, 19.0, float(i) / CROWD)
		run.swarm.spawn(ids[i % ids.size()], run.city.resolve(run.hero.pos + away, 0.6))


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true).timeout
