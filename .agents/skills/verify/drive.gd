extends Node

const START := "Start a new issue"
const HERO := "Captain Halftone"
const TRAINING := "Training Montage"
const NUMBERS := "Damage numbers"
const SAVE := "user://save.cfg"
const SETTINGS := "user://settings.cfg"

var proof := OS.get_environment("PROOF")
var journey := ""
var shot := 0
var _save_tasks: Array[int] = []
var _save_error := ""
var _save_lock := Mutex.new()

@onready var tree := get_tree()


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var data := OS.get_environment("XDG_DATA_HOME")
	if args.size() != 1 or proof.is_empty() or not data.is_absolute_path() or \
			OS.get_user_data_dir() != data.path_join("godot/app_userdata/Splash Page"):
		_fail("Launch through verify with an isolated profile")
		return
	journey = args[0]
	# Keep the driver under the root across ordinary game scene changes.
	tree.current_scene = null
	_drive.call_deferred()


func _drive() -> void:
	var main: String = ProjectSettings.get_setting("application/run/main_scene", "")
	if main != "res://ui/title.tscn" or tree.change_scene_to_file(main) != OK:
		_fail("Could not load Splash Page title")
		return
	await tree.scene_changed
	await _see(START, "title")
	await tree.process_frame
	if tree.root.gui_get_focus_owner() != _button(START):
		_fail("Start a new issue lacks initial focus")
		return
	print("VERIFY READY ", main, " ", OS.get_user_data_dir())
	match journey:
		"doctor":
			pass
		"help":
			await _help()
		"highlight":
			await _highlight()
		"settings":
			await _click("Settings")
			await _turn_off_numbers()
			await _click("Back")
			await _see(START, "returned")
			_check_file(SETTINGS, "gameplay", "numbers", false)
		"reload":
			await _click("Settings")
			await _click("Gameplay")
			await _see_setting(NUMBERS, "Off", "restored")
			await _key(KEY_ESCAPE)
			await _see(START, "returned")
		"shop":
			await _shop()
		"tooltips":
			await _tooltips()
		"cover", "issue":
			await _click(START)
			await _see(HERO, "roster")
			if journey == "cover":
				await _click("Watch ultimate")
				await _see("FULL BLEED!", "preview")
				await _playback()
				await _key(KEY_ESCAPE)
				await _see(HERO, "returned")
				await _click("Watch ultimate")
				await _see("FULL BLEED!", "reopened")
				await _click("Play as " + HERO)
			else:
				await _click(HERO)
			await tree.scene_changed
			await _arena()
			_check_file(SAVE, "progress", "seen_intro", true)
			if journey == "issue":
				await _issue()
		_:
			_fail("Unknown journey")
			return
	# Give the dummy mixer time to release active streams before Godot exits.
	for node: Node in tree.root.find_children("*", "AudioStreamPlayer", true, false):
		var player := node as AudioStreamPlayer
		if player:
			player.stop()
	for node: Node in tree.root.find_children("*", "AudioStreamPlayer3D", true, false):
		var player3d := node as AudioStreamPlayer3D
		if player3d:
			player3d.stop()
	_flush_saves()
	if not _save_error.is_empty():
		_fail(_save_error)
		return
	await tree.create_timer(0.25).timeout
	print("VERIFY PASS ", journey)
	tree.quit()


func _help() -> void:
	for back: bool in [true, false]:
		await _click("How to play")
		await _see("HOW TO PLAY", "instructions")
		for tip: String in ["SPLASH PAGE", "TIGHT PANEL", "POWERS", "COMIC STASHES", "EDITOR'S NOTES", "ULTIMATE"]:
			if not _visible(tip):
				_fail("Missing " + tip)
				return
		if back:
			await _click("Back")
		else:
			await _key(KEY_ESCAPE)
		await _see(START, "returned")


func _highlight() -> void:
	_expect_lit("")
	await _point(_centre("Comic shop"), "hovered")
	_expect_lit("Comic shop")
	await _point(Vector2(800, 20), "left")
	_expect_lit("")
	# The first key only reveals focus, which stayed where the mouse last was.
	await _key(KEY_DOWN)
	await _snap("revealed")
	_expect_lit("Comic shop")
	await _key(KEY_DOWN)
	await _snap("moved")
	_expect_lit("How to play")
	await _point(Vector2(810, 30), "mouse-again")
	_expect_lit("")
	await _key(KEY_UP)
	await _key(KEY_UP)
	await _key(KEY_UP)
	_expect_lit(START)
	await _key(KEY_ENTER)
	await _see(HERO, "roster-by-key")
	_expect_lit(HERO)
	await _point(Vector2(800, 20), "roster-by-mouse")
	_expect_lit("")
	await _point(_centre(HERO), "roster-hovered")
	_expect_lit(HERO)


func _centre(text: String) -> Vector2:
	var button := _button(text)
	return button.get_global_transform_with_canvas() * (button.size / 2.0)


func _point(at: Vector2, name: String) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.relative = Vector2.ONE
	print("VERIFY point ", at)
	tree.root.push_input(motion, true)
	await tree.process_frame
	await tree.process_frame
	await _snap(name)


## Checks that the named button is the only highlighted one, or that none is.
func _expect_lit(text: String) -> void:
	var lit: Array[String] = []
	for node: Node in tree.root.find_children("*", "Button", true, false):
		var button := node as Button
		if button and button.is_visible_in_tree() and not button.disabled:
			var card := button as CoverCard
			var is_lit := card._lit() if card else (button.is_hovered() or button.has_focus(true))
			if is_lit:
				lit.append(card.title if card else button.text)
	var expected: Array[String] = []
	if text != "":
		expected.append(text)
	if lit != expected:
		_fail("Expected highlight %s, got %s" % [expected, lit])
		return
	print("VERIFY highlight ", lit)


func _tooltips() -> void:
	await _click(START)
	await _see(HERO, "roster")
	var card := _button(HERO) as CoverCard
	var badge_pt := card.get_global_transform_with_canvas() * card._badge_rect().get_center()
	await _hover_tip(badge_pt, "Power Punch", "hero-badge")
	var footer_pt := card.get_global_transform_with_canvas() * card._footer_rect().get_center()
	await _hover_tip(footer_pt, "FULL BLEED!", "hero-footer")
	await _hover_tip(_centre("Watch ultimate"), "FULL BLEED!", "watch-ultimate")
	await _hover_tip(_centre(HERO), "", "hero-portrait-clear")
	await _hover_tip(badge_pt, "Power Punch", "hero-badge-again")
	await _key(KEY_RIGHT)
	await tree.process_frame
	await _snap("hero-keys-hide")
	_expect_tip("")
	await _click(HERO)
	await tree.scene_changed
	await _arena()
	var canvas := tree.root.find_children("*", "HudCanvas", true, false)[0] as HudCanvas
	var leap_pt := canvas.get_global_transform_with_canvas() * Vector2(canvas.size.x - 196.0, canvas.size.y - 68.0)
	var ult_pt := canvas.get_global_transform_with_canvas() * Vector2(canvas.size.x - 84.0, canvas.size.y - 84.0)
	var power_pt := canvas.get_global_transform_with_canvas() * Vector2(45.0, canvas.size.y - 124.0)
	var plate_pt := canvas.get_global_transform_with_canvas() * Vector2(canvas.size.x - 180.0, 88.0)
	await _hover_tip(leap_pt, "Leap", "hud-leap")
	await _hover_tip(ult_pt, "FULL BLEED!", "hud-ult")
	await _hover_tip(power_pt, "Power Punch", "hud-power")
	await _hover_tip(plate_pt, "Cyan Plate", "hud-plate")
	await _key(KEY_P)
	await _see("TO BE CONTINUED...", "pause")
	await _hover_tip(power_pt, "Power Punch", "pause-hud-power")
	await _hover_tip(_centre("Display"), "", "pause-panel-clear")
	await _click("End this issue")
	await _see("CANCELLED!", "results")
	var kit_icon: Control = null
	for node: Node in tree.root.find_children("*", "TextureRect", true, false):
		var ctrl := node as Control
		if ctrl and ctrl.is_visible_in_tree() and ctrl.has_meta(&"_tip"):
			kit_icon = ctrl
			break
	if kit_icon == null:
		_fail("Missing results kit icon with tooltip")
		return
	var kit_pt := kit_icon.get_global_transform_with_canvas() * (kit_icon.size / 2.0)
	await _hover_tip(kit_pt, "Power Punch", "results-kit")
	await _hover_tip(plate_pt, "", "results-hud-blocked")


func _hover_tip(at: Vector2, expected: String, name: String) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.relative = Vector2.ONE
	print("VERIFY hover ", at)
	tree.root.push_input(motion, true)
	Engine.time_scale = 4.0
	await tree.create_timer(0.38, true, false, false).timeout
	Engine.time_scale = 1.0
	await tree.process_frame
	await _snap(name)
	_expect_tip(expected)


func _expect_tip(expected: String) -> void:
	var showing := Tooltips.is_showing()
	var tip := Tooltips.current_tip()
	var actual := tip.title if showing and tip != null else ""
	if actual != expected:
		_fail("Expected tooltip '%s', got '%s'" % [expected, actual])
		return
	print("VERIFY tip ", actual if actual != "" else "(none)")


func _shop() -> void:
	await _click("Comic shop")
	await _see("60 ROYALTIES", "funded")
	await _click(TRAINING)
	await _see("0 ROYALTIES", "purchased")
	_check_shop(0, 1)
	if DirAccess.copy_absolute(ProjectSettings.globalize_path(SAVE), proof.path_join("purchased.cfg")) != OK:
		_fail("Cannot capture purchased rank")
		return
	await _click(TRAINING)
	await _see("0 ROYALTIES", "unaffordable")
	_check_shop(0, 1)
	await _click("Refund everything")
	await _see("60 ROYALTIES", "refunded")
	_check_shop(60, 0)
	await _click("Back")
	await _see(START, "returned")


func _playback() -> void:
	var players := tree.root.find_children("*", "VideoStreamPlayer", true, false)
	var clip := players[0] as VideoStreamPlayer if players.size() == 1 else null
	if not clip or not clip.is_playing() or not clip.is_visible_in_tree():
		_fail("Expected a playing ultimate preview")
		return
	var start := clip.stream_position
	await tree.create_timer(0.4).timeout
	if clip.stream_position <= start:
		_fail("Ultimate preview stalled")
		return
	print("VERIFY playback ", start, " -> ", clip.stream_position)
	await _snap("playing")


func _issue() -> void:
	await _key(KEY_P)
	await _see("TO BE CONTINUED...", "pause")
	await _turn_off_numbers()
	await _click("Back to the action")
	await _arena()
	_check_file(SETTINGS, "gameplay", "numbers", false)
	await _key(KEY_ESCAPE)
	await _see("TO BE CONTINUED...", "pause-again")
	await _click("Gameplay")
	await _see_setting(NUMBERS, "Off", "retained")
	await _click("End this issue")
	await _see("CANCELLED!", "results")
	_check_file(SAVE, "progress", "best_page", 1)
	await _click("Next issue")
	await tree.scene_changed
	await _arena()
	await _key(KEY_ESCAPE)
	await _see("TO BE CONTINUED...", "second-pause")
	await _click("End this issue")
	await _see("CANCELLED!", "second-results")
	await _click("Back to the comic shop")
	await tree.scene_changed
	await _see("THE COMIC SHOP", "post-issue-shop")
	await _click("Back")
	await _see(START, "returned")


func _turn_off_numbers() -> void:
	await _click("Gameplay")
	await _see_setting(NUMBERS, "On", "defaults")
	_click_button(_setting(NUMBERS), NUMBERS)
	await _see_setting(NUMBERS, "Off", "changed")


func _arena() -> void:
	await tree.process_frame
	if tree.current_scene == null or tree.current_scene.scene_file_path != "res://run/run.tscn" or \
			tree.paused or _visible("TO BE CONTINUED..."):
		_fail("Expected a live issue")
		return
	await _snap("arena")


func _button(text: String) -> Button:
	for node: Node in tree.root.find_children("*", "Button", true, false):
		var button := node as Button
		if button and button.is_visible_in_tree() and not button.disabled:
			var card := button as CoverCard
			if button.text == text or (card and card.title == text):
				return button
	return null


## The stepper beside a setting's label on the open tab.
func _setting(text: String) -> Stepper:
	for node: Node in tree.root.find_children("*", "Label", true, false):
		var label := node as Label
		if label and label.is_visible_in_tree() and label.text == text:
			return label.get_parent().get_child(label.get_index() + 1) as Stepper
	return null


func _visible(text: String) -> bool:
	if _button(text):
		return true
	for node: Node in tree.root.find_children("*", "Label", true, false):
		var label := node as Label
		if label and label.is_visible_in_tree() and label.text == text:
			return true
	return false


func _see(text: String, name: String) -> void:
	var fast := text == "CANCELLED!"
	if fast:
		Engine.time_scale = 12.0
	var deadline := Time.get_ticks_msec() + 10000
	while not _visible(text):
		if Time.get_ticks_msec() > deadline:
			Engine.time_scale = 1.0
			_fail("Missing " + text)
			return
		await tree.process_frame
	if fast:
		Engine.time_scale = 1.0
	print("VERIFY visible ", text)
	await _snap(name)


func _see_setting(text: String, value: String, name: String) -> void:
	await _see(text, name)
	var stepper := _setting(text)
	if not stepper or stepper.text != "<   %s   >" % value:
		_fail("Expected %s to be %s" % [text, value])
		return
	print("VERIFY setting ", text, " = ", value)


func _click(text: String) -> void:
	await tree.process_frame
	var button := _button(text)
	# Screens that open mid-fight ignore input for a moment.
	while is_instance_valid(button) and button.mouse_filter == Control.MOUSE_FILTER_IGNORE:
		await tree.process_frame
	_click_button(button, text)


func _click_button(button: Button, text: String) -> void:
	if not button:
		_fail("No enabled button " + text)
		return
	var point := button.get_global_transform_with_canvas() * (button.size / 2.0)
	print("VERIFY click ", text, " ", point)
	var motion := InputEventMouseMotion.new()
	motion.position = point
	tree.root.push_input(motion, true)
	if tree.root.gui_get_hovered_control() != button:
		_fail("Pointer did not reach " + text)
		return
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = point
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = down
		tree.root.push_input(event, true)


func _key(key: Key) -> void:
	await tree.process_frame
	print("VERIFY key ", OS.get_keycode_string(key))
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.pressed = down
		tree.root.push_input(event, true)


func _snap(name: String) -> void:
	await tree.process_frame
	await RenderingServer.frame_post_draw
	shot += 1
	var file := "%s-%02d-%s.png" % [journey, shot, name]
	var path := proof.path_join(file)
	var image := tree.root.get_texture().get_image()
	print("VERIFY frame ", file)
	var task := WorkerThreadPool.add_task(func() -> void:
		if image.save_png(path) != OK:
			_save_lock.lock()
			if _save_error.is_empty():
				_save_error = "Cannot save " + file
			_save_lock.unlock())
	_save_tasks.append(task)


func _flush_saves() -> void:
	for task: int in _save_tasks:
		WorkerThreadPool.wait_for_task_completion(task)
	_save_tasks.clear()


func _check_shop(coins: int, rank: int) -> void:
	_check_file(SAVE, "progress", "coins", coins)
	_check_file(SAVE, "shop", "training", rank)
	var card := _button(TRAINING) as CoverCard
	if not card or card.pips_full != rank or card.masthead != ("60" if rank == 0 else "96"):
		_fail("Training Montage price or rank mismatch")


func _check_file(path: String, section: String, key: String, expected: Variant) -> void:
	var cfg := ConfigFile.new()
	if cfg.load(path) != OK or not cfg.has_section_key(section, key) or \
			not is_same(cfg.get_value(section, key), expected):
		_fail("Unexpected value for %s in %s" % [key, path])
		return
	print("VERIFY saved ", path, " ", section, "/", key, " = ", expected)


func _fail(reason: String) -> void:
	push_error(reason)
	tree.quit(1)
