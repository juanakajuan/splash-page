class_name Bot
extends RefCounted
## Plays the game by itself for balance checks: godot --headless --fixed-fps 20 --path . res://run/run.tscn -- --bot
## --speed is for watching. Headless it only sleeps between frames, and past 0.05 seconds a frame the run slows down again.

var _run: Run
var _log: Array[String] = []
var _page := 0
## Off, the bot plays like somebody who never touches the mouse: it only faces where it walks.
var _aims := true
## The page, time and seconds of charging behind each ultimate, to check that they stay rare.
var _ults: Array[String] = []
var _ult_from := 0.0
var _ult_ready := -1.0
var _started := Time.get_ticks_msec()


func _init(run: Run) -> void:
	_run = run
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--speed="):
			Engine.time_scale = arg.get_slice("=", 1).to_float()
		elif arg == "--no-aim":
			_aims = false


func steer() -> void:
	var hero := _run.hero
	if _page != _run.page:
		_page = _run.page
		_log.append("p%d t=%d hp=%d lvl=%d kills=%d taken=%d dealt=%d" % [_page, _run.time, hero.hp, hero.level, _run.swarm.kills, hero.damage_taken, _run.damage_dealt])
	var want := Vector2.ZERO
	var crowd := 0
	for f: Foe in _run.swarm.in_circle(hero.pos, 5.5):
		var away := hero.pos - f.pos
		want += away.normalized() * (5.5 / maxf(away.length() - f.radius, 0.4)) * 0.32
		crowd += 1
	for s: Shots.Shot in _run.shots.list:
		if s.kind == Shots.Kind.ORB and s.pos.distance_to(hero.pos) < 4.0:
			var side := s.vel.normalized().orthogonal()
			want += side * signf((hero.pos - s.pos).dot(side) + 0.01) * 1.6
	want += _dodge(hero.pos)
	var goal := hero.pos
	var pull := 1.0
	if _run.panel.announced or _run.panel.is_tight:
		var edge := _run.panel.distance_to_target(hero.pos)
		goal = _run.panel.target_centre()
		pull = 6.0 if edge > -2.0 else 0.7
	elif not _run.pointers.is_empty():
		var best := INF
		for p: Run.Pointer in _run.pointers:
			var d := p.at.distance_to(hero.pos)
			if p.icon != &"skull" and d < best:
				best = d
				goal = p.at
		pull = 1.5
	if goal.distance_to(hero.pos) > 1.5:
		want += (goal - hero.pos).normalized() * pull
	var nearest_item := INF
	var item_at := hero.pos
	for item: Pickups.Item in _run.pickups.items:
		var d := item.pos.distance_to(hero.pos)
		if d < nearest_item:
			nearest_item = d
			item_at = item.pos
	if nearest_item < 12.0:
		want += (item_at - hero.pos).normalized() * 0.9
	want += Vector2.from_angle(_run.time * 0.6) * 0.3
	want = _show_off(want)
	hero.steer = hero.steer.lerp(want.limit_length(1.0), 0.25)
	_aim()
	if crowd > 9 or (hero.in_gutter and hero.gutter_time > 0.4):
		hero.leap()
	if hero.ult >= 1.0 and _ult_ready < 0.0:
		_ult_ready = _run.time
	if hero.ult >= 1.0 and (crowd > 6 or not _run.swarm.bosses.is_empty()):
		_ults.append("p%d:t%d:%ds" % [_run.page, _run.time, _ult_ready - _ult_from])
		_ult_from = _run.time
		_ult_ready = -1.0
		_run.unleash()


## Ultimates that need footwork: run a loop of live wire, or walk a giant over the nearest villain.
func _show_off(want: Vector2) -> Vector2:
	var act := _run.ultimates.act
	if act is Ultimates.LiveWire:
		return Vector2.from_angle(_run.time * 2.4)
	if act is Ultimates.Giant:
		var foe := _run.swarm.nearest(_run.hero.pos, 20.0)
		if foe:
			return foe.pos - _run.hero.pos
	return want


## Swings towards the nearest villain at a human pace rather than snapping.
func _aim() -> void:
	var hero := _run.hero
	if not _aims:
		hero.look(hero.steer)
		return
	var foe := _run.swarm.nearest(hero.pos, 15.0)
	if foe:
		var to := foe.pos - hero.pos
		var turn := rotate_toward(hero.facing.angle(), to.angle(), 7.0 * _run.get_process_delta_time())
		hero.look(Vector2.from_angle(turn) * to.length())


## Steps out of telegraphed circles, lanes and sweeping beams, as a player watching the screen would.
func _dodge(at: Vector2) -> Vector2:
	var out := Vector2.ZERO
	for m: Fx.Mark in _run.fx.marks:
		var rel := at - Vector2(m.pos.x, m.pos.z)
		if m.mode == Fx.Mode.DANGER and m.size.x > 3.0:
			var reach := m.size.x * 0.5 + 0.9
			if rel.length() < reach:
				out += (rel + Vector2(0.01, 0)).normalized() * 3.0
		elif m.mode == Fx.Mode.LANE:
			var local := rel.rotated(-m.angle)
			if absf(local.x) < m.size.x * 0.5 + 0.6 and absf(local.y) < m.size.y * 0.5 + 0.8:
				out += Vector2(0, signf(local.y + 0.001)).rotated(m.angle) * 3.0
	for f: Foe in _run.swarm.bosses:
		out += f.brain.escape(at)
	return out


func boss_event(what: String) -> void:
	_log.append("   %s t=%d hp=%d lvl=%d" % [what, _run.time, _run.hero.hp, _run.hero.level])


func choose(offers: Array[Draft.Offer]) -> Draft.Offer:
	for o: Draft.Offer in offers:
		if o.level > 1 and o.kind == Draft.Kind.POWER:
			return o
	return offers[randi() % offers.size()]


func report() -> void:
	var hero := _run.hero
	print("BOT hero=%s printing=%d won=%s page=%d time=%d level=%d kills=%d rescued=%d coins=%d wall=%ds" % [
		hero.def.id, Save.printing, _run.won, _run.page, _run.time, hero.level, _run.swarm.kills, _run.crisis.rescued, _run.coins,
		(Time.get_ticks_msec() - _started) / 1000.0])
	print("BOT powers=%s gear=%s" % [hero.powers, hero.gear])
	print("BOT ults=%d %s" % [_ults.size(), " ".join(_ults)])
	for line: String in _log:
		print("BOT   " + line)
	_run.get_tree().quit()
