extends Node
## Checks the options against a throwaway save folder: tests/settings.sh

var _bad := 0


func _ready() -> void:
	if OS.get_environment("SPLASH_PAGE_SETTINGS_TEST") != "1":
		push_error("Run tests/settings.sh so this check uses a throwaway save folder.")
		get_tree().quit(1)
		return
	# The script left a save from before options had their own file, with quiet music and fullscreen off.
	var now := Settings.now
	_check("old volume is kept", is_equal_approx(now.music_volume, 0.25))
	_check("old fullscreen switch is not", now.window_mode == Settings.WindowMode.FULLSCREEN)
	_check("master starts at half", is_equal_approx(db_to_linear(AudioServer.get_bus_volume_db(0)), 0.5))
	Settings.reset()
	now = Settings.now
	_check("other volumes start full", now.music_volume == 1.0 and now.sfx_volume == 1.0 and now.ui_volume == 1.0)
	_check("v-sync starts off", not now.vsync)

	_check("bind leap to Q", Settings.rebind(&"leap", _key(KEY_Q)) and Settings.key_name(&"leap") == "Q")
	_check("Q leaps, Shift does not", _key(KEY_Q).is_action(&"leap") and not _key(KEY_SHIFT).is_action(&"leap"))
	_check("gamepad still leaps", InputMap.action_get_events(&"leap").any(func(e: InputEvent) -> bool: return e is InputEventJoypadButton))
	Settings.rebind(&"reroll", _key(KEY_Q))
	_check("taking a last key swaps", Settings.key_name(&"reroll") == "Q" and Settings.key_name(&"leap") == "R")

	now.vsync = true
	now.fps_limit = 144
	now.master_volume = 0.3
	now.crosshair_size = 1.5
	now.cursor_size = 0.6
	_check("crosshair and cursor size apply apart", MouseCursor.pixels_for(true, 900) == 72 and MouseCursor.pixels_for(false, 900) == 22)
	Settings.store()
	Settings.now = Settings.Values.new()
	Settings._set_codes(&"leap", Settings._default_keys[&"leap"])
	Settings._load()
	now = Settings.now
	_check("options survive a restart", now.vsync and now.fps_limit == 144 and is_equal_approx(now.master_volume, 0.3))
	_check("cursor sizes survive a restart", is_equal_approx(now.crosshair_size, 1.5) and is_equal_approx(now.cursor_size, 0.6))
	_check("keys survive a restart", Settings.key_name(&"leap") == "R")

	now.fps_limit = 0
	_check("play has no frame cap of its own", Settings._frame_cap(true, true, 165.0) == 0 and Settings._frame_cap(true, false, 165.0) == 0)
	_check("menus stop at the refresh rate", Settings._frame_cap(false, true, 164.8) == 165 and Settings._frame_cap(false, true, -1.0) == 60)
	_check("menus in the background slow down", Settings._frame_cap(false, false, 165.0) == Settings.BACKGROUND_FPS)
	now.fps_limit = 24
	_check("a lower limit still wins", Settings._frame_cap(false, true, 165.0) == 24 and Settings._frame_cap(false, false, 165.0) == 24)

	var broken := ConfigFile.new()
	broken.set_value("display", "window_mode", 99)
	broken.set_value("display", "fps_limit", 7)
	broken.set_value("audio", "master", "loud")
	broken.set_value("gameplay", "cursor_size", 50.0)
	broken.set_value("keys", "leap", PackedStringArray(["nonsense"]))
	broken.save(Settings.PATH)
	Settings.now = Settings.Values.new()
	Settings._load()
	now = Settings.now
	_check("a giant cursor is held back", now.cursor_size == Settings.CURSOR_MAX)
	_check("a broken file is survivable", now.window_mode == Settings.WindowMode.WINDOWED and now.fps_limit == 0 and now.master_volume == 0.5 and Settings.key_name(&"leap") == "R")

	Settings.reset()
	_check("reset brings keys back", Settings.key_name(&"leap") == "Shift" and Settings.key_name(&"reroll") == "R")
	_check("reset brings cursor sizes back", Settings.now.crosshair_size == 1.0 and Settings.now.cursor_size == 1.0)

	var corrupt := "[progress\ncoins=1000\n"
	var f := FileAccess.open(Save.PATH, FileAccess.WRITE)
	if f != null:
		f.store_string(corrupt)
		f.close()
	Save._load()
	var backup_path := Save.PATH + ".bad"
	_check("corrupt save is backed up before overwrite", FileAccess.file_exists(backup_path) and FileAccess.get_file_as_string(backup_path) == corrupt)

	print("SETTINGS bad=", _bad)
	get_tree().quit(_bad)


func _key(code: Key) -> InputEventKey:
	var e := InputEventKey.new()
	e.keycode = code
	e.pressed = true
	return e


func _check(what: String, ok: bool) -> void:
	if not ok:
		_bad += 1
		print("BAD ", what)
