extends Node
## Sound effects and music. The two run tracks play in lockstep and crossfade with the panel.

const VOICES := 28
const RUN := &"run"

var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _streams: Dictionary[StringName, AudioStream] = {}
var _last: Dictionary[StringName, int] = {}
var _music: AudioStreamPlayer
var _track: StringName = &""
var _run_mix: AudioStreamSynchronized
var _tension := 0.0
var _tension_goal := 0.0
## True while the game is silent because the player is in another window.
var _muted := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for bus: String in ["Music", "SFX", "UI"] as Array[String]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
	for i: int in VOICES:
		var v := AudioStreamPlayer.new()
		add_child(v)
		_voices.append(v)
	_music = AudioStreamPlayer.new()
	_music.bus = &"Music"
	add_child(_music)
	for file: String in ResourceLoader.list_directory("res://assets/audio/sfx"):
		if file.ends_with(".wav"):
			_streams[StringName(file.get_basename())] = load("res://assets/audio/sfx/" + file) as AudioStream
	_run_mix = AudioStreamSynchronized.new()
	_run_mix.stream_count = 2
	_run_mix.set_sync_stream(0, _loop("run_splash"))
	_run_mix.set_sync_stream(1, _loop("run_tight"))
	apply_volume()


func apply_volume() -> void:
	_set_bus(&"Master", Settings.now.master_volume)
	_set_bus(&"Music", Settings.now.music_volume * 0.7)
	_set_bus(&"SFX", Settings.now.sfx_volume)
	_set_bus(&"UI", Settings.now.ui_volume)


func _set_bus(bus: StringName, volume: float) -> void:
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index(bus), linear_to_db(maxf(volume, 0.0001)))


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and Settings.now.mute_unfocused:
		_muted = true
		AudioServer.set_bus_mute(0, true)
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN and _muted:
		_muted = false
		AudioServer.set_bus_mute(0, false)


## Plays a sound. Repeats of the same sound closer than `gap` ms are dropped.
func play(id: StringName, volume_db: float = 0.0, pitch: float = 1.0, gap: int = 45, wobble: float = 0.05) -> void:
	var now := Time.get_ticks_msec()
	var before: int = _last.get(id, -9999)
	if now - before < gap:
		return
	var stream: AudioStream = _streams.get(id)
	if stream == null:
		push_warning("No sound called %s" % id)
		_last[id] = now + 600000
		return
	_last[id] = now
	var v := _voices[_next]
	_next = (_next + 1) % VOICES
	v.stream = stream
	v.bus = &"UI" if id.begins_with("ui_") else &"SFX"
	v.volume_db = volume_db
	v.pitch_scale = pitch * randf_range(1.0 - wobble, 1.0 + wobble)
	v.play()


func music(track: StringName) -> void:
	if track == _track:
		return
	_track = track
	_music.stream = _run_mix if track == RUN else _loop(track)
	_music.volume_db = 0.0
	_music.play()


func sting(track: StringName) -> void:
	_track = track
	_music.stream = load("res://assets/audio/music/%s.ogg" % track) as AudioStream
	_music.play()


func set_tension(tight: bool) -> void:
	_tension_goal = 1.0 if tight else 0.0


func _process(delta: float) -> void:
	_tension = move_toward(_tension, _tension_goal, delta * 0.7)
	_run_mix.set_sync_stream_volume(0, linear_to_db(maxf(cos(_tension * PI * 0.5), 0.001)))
	_run_mix.set_sync_stream_volume(1, linear_to_db(maxf(sin(_tension * PI * 0.5), 0.001)))


func _loop(track: StringName) -> AudioStream:
	var s := load("res://assets/audio/music/%s.ogg" % track) as AudioStreamOggVorbis
	if s:
		s.loop = true
	return s
