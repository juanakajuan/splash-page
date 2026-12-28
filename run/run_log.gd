class_name RunLog
extends RefCounted
## Writes what happened in a run, one JSON object per line, for balance checks. `tools/runs.py` reads it.
## Runs that do not save, such as tests and bots, write nothing unless given --runs=FOLDER.

const FOLDER := "user://runs"
## Raise this when a line changes meaning, so tools/runs.py can tell old logs apart.
const VERSION := 1
const SAMPLE_EVERY := 5.0


## What one source of damage did to the villains, at one level.
class Tally:
	extends RefCounted
	## Health actually removed. A hit for 100 on a villain with 10 left counts as 10.
	var damage := 0.0
	var boss_damage := 0.0
	var kills := 0
	## Seconds the hero has carried this power at this level. Stays 0 for anything that is not a power.
	var held := 0.0


var _run: Run
var _file: FileAccess
var _sample_wait := 0.0
var _started := Time.get_ticks_msec()
## Everything below covers one page and starts again on the next.
var _page := 0
var _page_from := 0.0
## By source, then by level. Anything that is not a power has level 0.
var _dealt: Dictionary[StringName, Dictionary] = {}
var _healed: Dictionary[StringName, float] = {}
var _leaps := 0


func _init(run: Run) -> void:
	_run = run
	var folder := FOLDER if Save.persist else ""
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--runs="):
			folder = arg.get_slice("=", 1)
	if folder == "":
		return
	var err := DirAccess.make_dir_recursive_absolute(folder)
	var stamp := Time.get_datetime_string_from_system().replace(":", "-")
	var path := folder.path_join("%s_%s_%d.jsonl" % [stamp, run.hero.def.id, OS.get_process_id()])
	if err == OK:
		_file = FileAccess.open(path, FileAccess.WRITE)
		err = FileAccess.get_open_error()
	if err != OK:
		push_error("Could not write %s: %s" % [path, error_string(err)])
		return
	event(&"start", {
		"version": VERSION, "at": Time.get_datetime_string_from_system(), "build": _build(), "bot": run.bot != null,
		"hero": run.hero.def.id, "printing": Save.printing, "shop": Save.ranks,
	})


## Which numbers were in force: the commit when run from the project, or the date of an exported build.
func _build() -> String:
	if not OS.has_feature("editor"):
		return "export " + Time.get_datetime_string_from_unix_time(FileAccess.get_modified_time(OS.get_executable_path()))
	var out: Array = []
	var code := OS.execute("git", ["-C", ProjectSettings.globalize_path("res://"), "describe", "--always", "--dirty", "--exclude=*"], out)
	return str(out[0]).strip_edges() if code == 0 else "unknown"


func event(kind: StringName, data: Dictionary) -> void:
	if _file == null:
		return
	var line := {"event": kind, "t": snappedf(_run.time, 0.01), "page": _page}
	line.merge(data)
	_file.store_line(JSON.stringify(line, "", false))
	# So a crash loses nothing. There are only a few lines a second.
	_file.flush()


func tick(delta: float) -> void:
	if _file == null:
		return
	for id: StringName in _run.hero.powers:
		_tally(id).held += delta
	_sample_wait -= delta
	if _sample_wait <= 0.0:
		_sample_wait = SAMPLE_EVERY
		event(&"sample", _state().merged({"foes": _run.swarm.foes.size(), "phase": Run.Phase.keys()[_run.phase]}))


func open_page() -> void:
	_close_page()
	_page = _run.page
	_page_from = _run.time
	var hero := _run.hero
	var pins := {}
	for kind: Pickups.Kind in hero.pins:
		pins[Pickups.name_of(kind)] = hero.pins[kind]
	event(&"page", _state().merged({
		"note": _run.note.id, "powers": hero.powers, "gear": hero.gear, "plates": hero.plates.keys(), "pins": pins,
		"civilians": _run.crisis.civilians.size(),
	}))


## Only the first call counts: a run that was won, lost or given up is over.
func finish(outcome: StringName) -> void:
	if _file == null:
		return
	_close_page()
	event(&"end", _state().merged({
		"outcome": outcome, "powers": _run.hero.powers, "gear": _run.hero.gear, "coins": _run.coins,
		"rescued": _run.crisis.rescued, "taken": snappedf(_run.hero.damage_taken, 0.1),
		"real_seconds": (Time.get_ticks_msec() - _started) / 1000,
	}))
	_file = null


## Call it before taking the damage off, so overkill can be left out.
func dealt(f: Foe, amount: float, source: StringName) -> void:
	if _file == null:
		return
	var tally := _tally(source)
	var real := minf(amount, f.hp)
	tally.damage += real
	if f.brain:
		tally.boss_damage += real
	tally.kills += int(amount >= f.hp)


func healed(amount: float, source: StringName) -> void:
	_healed[source] = _healed.get(source, 0.0) + amount


func leaped() -> void:
	_leaps += 1


func offered(kind: StringName, offers: Array[Draft.Offer], picked: Draft.Offer = null) -> void:
	var names := offers.map(func(o: Draft.Offer) -> String: return _name(o))
	event(kind, {"offers": names, "picked": _name(picked) if picked else ""})


func _name(o: Draft.Offer) -> String:
	return "%s@%d" % [o.id, o.level]


func _tally(source: StringName) -> Tally:
	var levels: Dictionary = _dealt.get_or_add(source, {})
	return levels.get_or_add(_run.hero.powers.get(source, 0), Tally.new())


func _state() -> Dictionary:
	var hero := _run.hero
	return {
		"hp": snappedf(hero.hp, 0.1), "max_hp": hero.max_hp(), "level": hero.level, "ult": snappedf(hero.ult, 0.01),
		"kills": _run.swarm.kills,
	}


func _close_page() -> void:
	if _page == 0:
		return
	var out := {}
	for source: StringName in _dealt:
		var levels := {}
		for level: int in _dealt[source]:
			var t: Tally = _dealt[source][level]
			levels[level] = {"damage": roundi(t.damage), "boss": roundi(t.boss_damage), "kills": t.kills, "held": snappedf(t.held, 0.1)}
		out[source] = levels
	var healing := {}
	for source: StringName in _healed:
		healing[source] = snappedf(_healed[source], 0.1)
	event(&"page_end", _state().merged({"seconds": snappedf(_run.time - _page_from, 0.1), "dealt": out, "healed": healing, "leaps": _leaps}))
	_dealt.clear()
	_healed.clear()
	_leaps = 0
