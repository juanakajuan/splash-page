class_name Hero
extends Node3D
## The player: movement, leaping, health, stats, and what they are carrying.

signal level_gained
signal died
signal loadout_changed

const BASE_SPEED := 6.6
const BASE_HP := 100.0
const RADIUS := 0.45
const LEAP_TIME := 0.32
const LEAP_SPEED := 23.0
const LEAP_COOLDOWN := 2.4
const LEAP_DAMAGE := 14.0
const GUTTER_GRACE := 0.7
const GUTTER_DAMAGE := 9.0
const PICKUP := 2.6
## Closer than this, the aim is on top of the hero and points nowhere.
const AIM_MIN := 0.35
## The atlas has a row for every 15 degrees, turning from facing the camera towards screen right. Along each row,
## FRAMES at a time: walk, idle and dash, or for fliers hover and dash.
const DIRECTIONS := 24
const FRAMES := 8
## How fast the body follows the aim. Shots go where `facing` points at once.
const TURN_RATE := 24.0
## Metres between a flier's feet and the street, and how far they drift up and down.
const HOVER_HEIGHT := 0.6
const HOVER_DRIFT := 0.08
## Fading copies left behind by a dash, and the metres between them.
const GHOSTS := 3
const GHOST_GAP := 1.3
const GHOST_CAP := 16
const BLITZ_GHOST_CAP := 10
const DASH_CHAIN_TIME := 2.6
const LEAP_BUFFER := 0.14

var def: Defs.HeroDef
var pos := Vector2(0, 6)
var facing := Vector2.RIGHT
## From the hero to the spot being aimed at. `facing` is its direction.
var aim := Vector2(6, 0)
var hp := BASE_HP
var level := 1
var xp := 0.0
var ult := 0.0
var powers: Dictionary[StringName, int] = {}
var gear: Dictionary[StringName, int] = {}
var plates: Dictionary[StringName, bool] = {}
var pins: Dictionary[Pickups.Kind, int] = {}
var _wind_kills := 0
var revives := 0
var stats := PackedFloat32Array()
var steer := Vector2.ZERO
var shielded := 0.0
var in_gutter := false
var gutter_time := 0.0
var leap_wait := 0.0
var dash_chain := 0
var damage_taken := 0.0
var alive := true

var _run: Run
var _leap := 0.0
var _leap_dir := Vector2.RIGHT
var _leap_origin := Vector2.ZERO
var _leap_hits: Dictionary[Foe, bool] = {}
var _leap_consumed: Dictionary[Foe, bool] = {}
var _leap_reset := false
var _leap_mark_rewarded := false
var _leap_buffer := 0.0
var _dash_chain_left := 0.0
var _blitz_left := 0.0
var _blitz_ghosts: Array[Dictionary] = []
var _mercy := 0.0
var _phase := 0.0
var _flash := 0.0
var _turn := PI * 0.5
var _view := 6
var _moving := false
var _backpedal := false
var _air := 0.0
var _erase_tick := 0.0

var _ghosts := SpriteBatch.new()

@onready var _batch: SpriteBatch = $Batch


func setup(run: Run, hero: Defs.HeroDef) -> void:
	_run = run
	def = hero
	add_child(_ghosts)
	_batch.top_level = true
	var atlas := load("res://assets/sprites/%s.png" % def.id) as Texture2D
	_batch.setup(atlas, 192, DIRECTIONS, 1, 6.0, strips() * FRAMES)
	_batch.mark_as_hero()
	_ghosts.top_level = true
	_ghosts.setup(atlas, 192, DIRECTIONS, GHOST_CAP, 2.0, strips() * FRAMES)
	_ghosts.mark_as_ghost()
	powers[def.power] = 1
	recalc()
	hp = max_hp()
	revives = int(stats[Defs.Stat.REVIVE])


## Animations side by side in this hero's atlas. The dash is always the last.
func strips() -> int:
	return 2 if def.flies else 3


func max_hp() -> float:
	return BASE_HP + stats[Defs.Stat.MAX_HP]


func stat(s: Defs.Stat) -> float:
	return stats[s]


## Rebuilds every stat from its sources, so nothing can drift.
func recalc() -> void:
	stats.resize(Defs.STAT_COUNT)
	stats.fill(0.0)
	for s: Defs.Stat in def.bonus:
		stats[s] += def.bonus[s]
	for id: StringName in Defs.shop:
		var item := Defs.shop[id]
		stats[item.stat] += item.step * Save.rank(id)
	for id: StringName in gear:
		var item := Defs.gear[id]
		stats[item.stat] += item.step * gear[id]
	if plates.has(&"plate_c"):
		stats[Defs.Stat.HASTE] += 0.15
	if plates.has(&"plate_m"):
		stats[Defs.Stat.MIGHT] += 0.20
	if plates.has(&"plate_y"):
		stats[Defs.Stat.SPEED] += 0.10
		stats[Defs.Stat.MAGNET] += 0.5
	if plates.has(&"plate_k"):
		stats[Defs.Stat.CRIT] += 0.12
		stats[Defs.Stat.ARMOR] += 1.5
	stats[Defs.Stat.MIGHT] += _run.note.might
	loadout_changed.emit()


func gain_xp(amount: float) -> void:
	xp += amount * (1.0 + stats[Defs.Stat.GROWTH])
	while xp >= Defs.xp_for_level(level):
		xp -= Defs.xp_for_level(level)
		level += 1
		level_gained.emit()


func charge(amount: float) -> void:
	var before := ult
	ult = minf(ult + amount * (1.0 + stats[Defs.Stat.ULT]), 1.0)
	if before < 1.0 and ult >= 1.0:
		Sfx.play(&"ult_ready")


func heal(amount: float) -> void:
	hp = minf(hp + amount, max_hp())


func hurt(amount: float, pierce_armor: bool = false) -> void:
	if not alive or shielded > 0.0 or (_mercy > 0.0 and not pierce_armor) or (_leap > 0.0 or _blitz_left > 0.0) and not pierce_armor:
		return
	var final := amount * _run.note.taken * _run.printing_damage
	if not pierce_armor:
		final = maxf(final - stats[Defs.Stat.ARMOR], final * 0.3)
		_mercy = 0.45
		_flash = 0.16
		_run.rig.shake(0.35)
		Sfx.play(&"hurt", -2.0, 1.0, 120)
		_run.hud.hurt_flash()
	hp -= final
	damage_taken += final
	if hp <= 0.0:
		if revives > 0:
			_revive()
		else:
			hp = 0.0
			alive = false
			died.emit()


func pin_description(kind: Pickups.Kind) -> String:
	var count := pins[kind]
	match kind:
		Pickups.Kind.AFTERSHOCK:
			return "Aftershock  -  Wider landings, +%d damage" % (12 * count)
		Pickups.Kind.SECOND_WIND:
			return "Second Wind  -  Heal %d HP every 20 KOs" % (2 * count)
		Pickups.Kind.LIVE_WIRE:
			return "Live Wire  -  +%d%% ultimate per leap" % (4 * count)
	return ""


func on_kill() -> void:
	if not alive or not pins.has(Pickups.Kind.SECOND_WIND):
		return
	_wind_kills += 1
	if _wind_kills >= 20:
		_wind_kills = 0
		heal(2.0 * pins[Pickups.Kind.SECOND_WIND])
		_run.fx.ring(pos, 1.6, Defs.GREEN)


## Turns the hero towards a spot, given relative to them. Movement never turns them.
func look(offset: Vector2) -> void:
	if offset.length() < AIM_MIN:
		return
	aim = offset
	facing = offset.normalized()


func dash_cooldown_max() -> float:
	var s := _dash_stats()
	return s.cooldown if s != null else def.dash_cooldown


func _dash_stats() -> Defs.PowerStats:
	if def.dash_power == &"" or not powers.has(def.dash_power):
		return null
	return Defs.powers[def.dash_power].levels[powers[def.dash_power] - 1]


func _dash_speed() -> float:
	var s := _dash_stats()
	return s.speed if s != null else def.dash_speed


func _dash_damage() -> float:
	var s := _dash_stats()
	return s.damage if s != null else LEAP_DAMAGE


func _dash_width() -> float:
	if def.dash_slice_width <= 0.0:
		return 0.0
	var level_bonus := (powers[def.dash_power] - 1) * 0.3 if def.dash_power != &"" and powers.has(def.dash_power) else 0.0
	return (def.dash_slice_width + level_bonus) * (1.0 + stats[Defs.Stat.AREA] * 0.4)


func leap() -> void:
	if _blitz_left > 0.0:
		return
	if _leap > 0.0:
		if _leap_reset or leap_wait <= 0.0:
			_leap_buffer = LEAP_BUFFER
		return
	if leap_wait > 0.0:
		return
	if pins.has(Pickups.Kind.LIVE_WIRE):
		charge(0.04 * pins[Pickups.Kind.LIVE_WIRE])
	_leap = def.dash_time
	_leap_origin = pos
	leap_wait = dash_cooldown_max() / (1.0 + stats[Defs.Stat.HASTE] * 0.5)
	_leap_hits.clear()
	_leap_consumed.clear()
	_leap_reset = false
	_leap_mark_rewarded = false
	_leap_buffer = 0.0
	_leap_dir = facing if def.dash_aims else (steer.normalized() if steer.length_squared() > 0.05 else facing)
	_run.fx.ring(pos, 1.5, def.colour if def.dash_resets_on_mark else Color.WHITE, 0.25)
	Sfx.play(&"leap", -3.0, minf(1.0 + dash_chain * 0.07, 1.45))


func is_leaping() -> bool:
	return _leap > 0.0 or _blitz_left > 0.0


func start_blitz(duration: float) -> void:
	_leap = 0.0
	_leap_buffer = 0.0
	_blitz_left = duration
	shielded = maxf(shielded, duration + 0.6)


func blitz_hop(target: Vector2, colour: Color) -> void:
	var limit := City.HALF - 1.0
	var dest := target.clamp(Vector2(-limit, -limit), Vector2(limit, limit))
	dest = _run.city.resolve(dest, RADIUS)
	var delta_pos := dest - pos
	if delta_pos.length_squared() > 0.01:
		_leap_dir = delta_pos.normalized()
		_turn = atan2(_leap_dir.x, _leap_dir.y)
		var step := TAU / DIRECTIONS
		_view = posmod(roundi(_turn / step), DIRECTIONS)
	var frame := _dash_frame()
	_add_blitz_ghost(Vector3(pos.x, 0.35, pos.y), frame, _view, 0.45, colour)
	var mid := (pos + dest) * 0.5
	_add_blitz_ghost(Vector3(mid.x, 0.35, mid.y), frame, _view, 0.32, colour.lightened(0.2))
	_run.fx.strip(Fx.Mode.STREAK, pos, dest, 1.4, colour, 0.32, 0.9)
	_run.fx.strip(Fx.Mode.BEAM, pos, dest, 0.45, Color.WHITE, 0.2, 0.95)
	pos = dest
	position = Vector3(pos.x, 0.35, pos.y)


func finish_blitz() -> void:
	_blitz_left = 0.0
	pos = _run.city.resolve(pos, RADIUS)
	pos = pos.clamp(Vector2(-City.HALF, -City.HALF), Vector2(City.HALF, City.HALF))
	leap_wait = 0.0


func tick(delta: float) -> void:
	_mercy -= delta
	_flash -= delta
	shielded -= delta
	leap_wait = maxf(leap_wait - delta, 0.0)
	if _dash_chain_left > 0.0:
		_dash_chain_left -= delta
		if _dash_chain_left <= 0.0:
			dash_chain = 0
	if _leap_buffer > 0.0:
		_leap_buffer = maxf(_leap_buffer - delta, 0.0)
	_tick_blitz_ghosts(delta)
	heal(stats[Defs.Stat.REGEN] * delta)
	if _blitz_left > 0.0:
		_blitz_left = maxf(_blitz_left - delta, 0.0)
		shielded = maxf(shielded, 0.2)
		_moving = true
		_backpedal = false
		_draw(delta)
		return
	var velocity := Vector2.ZERO
	var landed := false
	var prev_pos := pos
	if _leap > 0.0:
		_leap -= delta
		velocity = _leap_dir * _dash_speed()
		var tail := pos - _leap_dir * 1.8
		var streak_colour := Defs.CYAN.lerp(Defs.YELLOW, minf(dash_chain * 0.25, 1.0)) if def.dash_resets_on_mark else Color.WHITE
		var streak_width := 1.2 if def.dash_power != &"" else 0.9
		_run.fx.strip(Fx.Mode.STREAK, tail, pos, streak_width, streak_colour, 0.22, 0.7 + (HOVER_HEIGHT + 0.2 if def.flies else 0.0))
		if _leap <= 0.0:
			landed = true
	else:
		velocity = steer.limit_length(1.0) * BASE_SPEED * (1.0 + stats[Defs.Stat.SPEED])
		if in_gutter:
			velocity *= 0.74
	_moving = velocity.length_squared() > 0.2
	_backpedal = _moving and velocity.dot(facing) < 0.0 and not def.flies
	pos += velocity * delta
	if _leap <= 0.0 and not landed:
		pos = _run.city.resolve(pos, RADIUS)
	pos = pos.clamp(Vector2(-City.HALF, -City.HALF), Vector2(City.HALF, City.HALF))
	if (_leap > 0.0 or landed) and def.dash_slice_width > 0.0:
		_slice_corridor(prev_pos, pos)
	if landed:
		_land()
		if _leap_buffer > 0.0 and leap_wait <= 0.0:
			leap()
	_erode(delta)
	_draw(delta)


func _slice_corridor(from: Vector2, to: Vector2) -> void:
	for f: Foe in _run.swarm.in_strip(from, to, _dash_width()):
		_hit_dash_foe(f, from, _dash_damage(), 8.0)


func _land() -> void:
	var stacks: int = pins.get(Pickups.Kind.AFTERSHOCK, 0)
	var s := _dash_stats()
	var radius := (s.area * (1.0 + stats[Defs.Stat.AREA]) if s != null else 2.8) + 0.8 * stacks
	var colour := Defs.MAGENTA if stacks > 0 else (Defs.CYAN if s != null else (def.colour if def.dash_resets_on_mark else Defs.PAPER))
	_run.fx.ring(pos, radius, colour, 0.3)
	var landing_foes := _run.swarm.in_circle(pos, radius)
	for f: Foe in landing_foes:
		_hit_dash_foe(f, pos, _dash_damage() + 12.0 * stacks, 9.0)
	if s != null:
		for f: Foe in landing_foes:
			if f.alive and not _leap_consumed.has(f):
				_run.swarm.mark(f, s.duration)
		if s.count > 1:
			var from := _leap_origin
			var to := pos
			var width := _dash_width() * 1.15
			var echo_damage := s.damage * 0.75 * (1.0 + stats[Defs.Stat.MIGHT])
			var mark_time := s.duration
			_run.after(0.18, func() -> void:
				if not alive:
					return
				_run.fx.strip(Fx.Mode.BEAM, from, to, width * 0.75, Defs.YELLOW, 0.24, 0.95)
				_run.fx.ring(to, radius * 0.85, Defs.ORANGE, 0.28)
				Sfx.play(&"zap", -8.0, 1.3, 60)
				for f: Foe in _run.swarm.in_strip(from, to, width):
					if f.alive:
						_run.swarm.hurt(f, echo_damage, (to - from).normalized() * 6.0, true)
						_run.fx.pow_burst(f.pos, 1.7, Defs.ORANGE, 0.22)
						if f.alive:
							_run.swarm.mark(f, mark_time))
	pos = _run.city.resolve(pos, RADIUS)


func _hit_dash_foe(f: Foe, origin: Vector2, base_damage: float, knock_force: float) -> void:
	if not f.alive or _leap_hits.has(f):
		return
	_leap_hits[f] = true
	var was_marked := f.mark > 0.0
	_run.swarm.hurt(f, base_damage * (1.0 + stats[Defs.Stat.MIGHT]), (f.pos - origin).normalized() * knock_force)
	if def.dash_power != &"":
		_run.fx.pow_burst(f.pos, 1.5, Defs.CYAN, 0.2)
	if was_marked:
		f.mark = 0.0
		_leap_consumed[f] = true
		_detonate_mark(f)
		if def.dash_resets_on_mark:
			_trigger_dash_reset(true)
	elif not f.alive and def.dash_resets_on_mark:
		_trigger_dash_reset(false)


func _trigger_dash_reset(from_mark: bool) -> void:
	if not _leap_reset:
		_leap_reset = true
		leap_wait = 0.0
		dash_chain = mini(dash_chain + 1, 99)
		_dash_chain_left = DASH_CHAIN_TIME
		Sfx.play(&"zap", -6.0, minf(1.05 + dash_chain * 0.06, 1.55), 50, 0.02)
		_add_blitz_ghost(Vector3(pos.x, 0.35, pos.y), _dash_frame(), _view, 0.36, Defs.CYAN.lerp(Defs.YELLOW, minf(dash_chain * 0.25, 1.0)))
	if from_mark and not _leap_mark_rewarded:
		_leap_mark_rewarded = true
		shielded = maxf(shielded, 0.35)
		heal(2.0)
		charge(0.015)


func _detonate_mark(f: Foe) -> void:
	var rend := maxf(_dash_damage() * 0.65, 20.0 + level * 5.0) * (1.0 + stats[Defs.Stat.MIGHT])
	if f.alive:
		_run.swarm.hurt(f, rend, Vector2.ZERO, true)
	_run.fx.pow_burst(f.pos, 2.2, Defs.YELLOW, 0.26)
	_run.fx.ring(f.pos, 2.4, Defs.CYAN, 0.28)
	if not _leap_reset or randf() < stats[Defs.Stat.CRIT] + 0.15:
		_run.fx.word(&"krak" if dash_chain % 2 == 0 else &"zap", f.ground(), 0.9)
	if powers.get(&"tag", 0) > Defs.MAX_LEVEL:
		_run.fx.ring(f.pos, 3.4, Defs.ORANGE, 0.32)
		for other: Foe in _run.swarm.in_circle(f.pos, 3.4):
			if other != f and other.alive:
				_run.swarm.hurt(other, rend * 0.75, (other.pos - f.pos).normalized() * 8.0, true)
				_run.swarm.mark(other, 4.0)


func _dash_frame() -> int:
	if _leap > 0.0:
		var t := clampf(1.0 - _leap / def.dash_time, 0.0, 0.999)
		return (strips() - 1) * FRAMES + mini(int(t * FRAMES), FRAMES - 1)
	return (strips() - 1) * FRAMES + int(_phase) % FRAMES


func _add_blitz_ghost(at: Vector3, frame: int, view: int, life: float, colour: Color) -> void:
	if _blitz_ghosts.size() >= BLITZ_GHOST_CAP:
		_blitz_ghosts.pop_front()
	_blitz_ghosts.append({
		"pos": at,
		"frame": frame,
		"view": view,
		"age": 0.0,
		"life": life,
		"colour": colour,
	})


func _tick_blitz_ghosts(delta: float) -> void:
	var keep := 0
	for g: Dictionary in _blitz_ghosts:
		var age: float = g["age"]
		var life: float = g["life"]
		age += delta
		if age < life:
			g["age"] = age
			_blitz_ghosts[keep] = g
			keep += 1
	_blitz_ghosts.resize(keep)


func _erode(delta: float) -> void:
	in_gutter = not _run.panel.is_inked(pos)
	if not in_gutter or _leap > 0.0:
		gutter_time = maxf(gutter_time - delta * 3.0, 0.0)
		return
	gutter_time += delta
	if gutter_time < GUTTER_GRACE:
		return
	_erase_tick -= delta
	if _erase_tick <= 0.0:
		_erase_tick = 0.25
		hurt((GUTTER_DAMAGE + _run.page * 1.4) * 0.25 * (1.0 + gutter_time * 0.25), true)
		_run.fx.debris(Vector3(pos.x, 1.0, pos.y), Defs.PAPER, 3, 2.0)
		Sfx.play(&"erase", -8.0, 1.0, 900)


func _revive() -> void:
	revives -= 1
	hp = max_hp() * 0.6
	shielded = 3.0
	_run.fx.ring(pos, 14.0, Defs.YELLOW, 0.7)
	_run.fx.word(&"kaboom", Vector3(pos.x, 1.0, pos.y), 1.6, true)
	Sfx.play(&"revive")
	for f: Foe in _run.swarm.in_circle(pos, 14.0):
		_run.swarm.hurt(f, 120.0, (f.pos - pos).normalized() * 20.0)
	_run.hud.caption("SURPRISE RETURN! Nobody stays dead in comics.")


## Swings the body round the short way and picks the nearest drawn direction. A dash throws the whole body the way
## it goes; the aim stays on the cursor.
func _turn_body(delta: float) -> void:
	var dashing := _leap > 0.0 or _blitz_left > 0.0
	var to := _leap_dir if dashing else facing
	_turn = atan2(to.x, to.y) if dashing else lerp_angle(_turn, atan2(to.x, to.y), 1.0 - exp(-delta * TURN_RATE))
	var step := TAU / DIRECTIONS
	# Holding on a little past halfway stops the picture flickering between two neighbours.
	if absf(angle_difference(_view * step, _turn)) > step * 0.6:
		_view = posmod(roundi(_turn / step), DIRECTIONS)


func _draw(delta: float) -> void:
	var pace := def.frame_rate.x * (0.8 + stats[Defs.Stat.SPEED] * 0.6) if _moving else def.frame_rate.y
	_turn_body(delta)
	_phase = fposmod(_phase + delta * (-pace if _backpedal else pace), float(FRAMES))
	_air += delta
	var y := HOVER_HEIGHT + sin(_air * 2.4) * HOVER_DRIFT if def.flies else 0.0
	var frame := int(_phase) % FRAMES + (FRAMES if not _moving and not def.flies else 0)
	if _leap > 0.0:
		var t := 1.0 - _leap / def.dash_time
		y += sin(t * PI) * (0.4 if def.flies else 1.0)
		frame = (strips() - 1) * FRAMES + mini(int(t * FRAMES), FRAMES - 1)
	elif _blitz_left > 0.0:
		y += 0.35
		frame = _dash_frame()
	position = Vector3(pos.x, y, pos.y)
	var tint := Color.WHITE
	if _mercy > 0.0 and fmod(_mercy, 0.14) < 0.06:
		tint = Color(1.0, 0.45, 0.4)
	if shielded > 0.0:
		tint = Color(1.0, 0.95, 0.55)
	_batch.begin()
	_batch.push(Vector3(pos.x, y, pos.y), 1.0, frame, _view, 1.0, 1.0 if _flash > 0.0 else 0.0, tint)
	_batch.finish()
	_ghosts.begin()
	if _leap > 0.0:
		# No further back than where the dash began.
		var gone := (def.dash_time - _leap) * _dash_speed()
		for i: int in GHOSTS:
			var back := (i + 1) * GHOST_GAP
			if back < gone:
				var at := pos - _leap_dir * back
				_ghosts.push(Vector3(at.x, y, at.y), 1.0, frame, _view, 1.0, 0.0, Color(def.colour, 0.85 - i * 0.22))
	for g: Dictionary in _blitz_ghosts:
		var g_pos: Vector3 = g["pos"]
		var g_frame: int = g["frame"]
		var g_view: int = g["view"]
		var g_age: float = g["age"]
		var g_life: float = g["life"]
		var g_colour: Color = g["colour"]
		var alpha := clampf(1.0 - g_age / maxf(g_life, 0.01), 0.0, 1.0) * 0.85
		_ghosts.push(g_pos, 1.0, g_frame, g_view, 1.0, 0.0, Color(g_colour, alpha))
	_ghosts.finish()
	_run.fx.draw_shape(Fx.Mode.AURA, Vector3(pos.x, 0.05, pos.y), 0.0, Vector2(1.9, 1.9), Color(1, 1, 1, 0.9), 0.0, 0.0)
	var tip := pos + facing * 2.1
	_run.fx.draw_shape(Fx.Mode.AIM, Vector3(tip.x, 0.055, tip.y), facing.angle(), Vector2(1.0, 1.3), Defs.YELLOW, 0.0)
	_run.fx.draw_shape(Fx.Mode.SHADOW, Vector3(pos.x, 0.04, pos.y), 0.0, Vector2(0.95, 0.62) * (1.0 - y * 0.25), Color.BLACK, 0.0)
