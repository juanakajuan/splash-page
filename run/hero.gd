class_name Hero
extends Node3D
## The player: movement, leaping, health, stats, and what they are carrying.

signal level_gained
signal died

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
## Ultimate charge from one KO, and the fastest that KOs can add up each second. Big crowds hit that limit, so an
## ultimate stays rare however strong the build gets.
const KO_CHARGE := 0.0042
const KO_CHARGE_RATE := 1.0 / 90.0
## The most charge a sudden pile of KOs can add at once.
const KO_CHARGE_BURST := 0.04
## Ultimate charge for a rescue, a beaten boss or a Flash Cell.
const REWARD_CHARGE := 0.2
## KOs between Second Wind heals.
const WIND_KILLS := 8
const LIVE_WIRE_CHARGE := 0.005
## Closer than this, the aim is on top of the hero and points nowhere.
const AIM_MIN := 0.35
## Metres from the hero to the arrow that shows the aim. Clears their head when they aim up the screen.
const AIM_ARROW := 3.0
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
var _ko_room := KO_CHARGE_BURST
var revives := 0
var stats := PackedFloat32Array()
var steer := Vector2.ZERO
var shielded := 0.0
var in_gutter := false
var gutter_time := 0.0
var leap_wait := 0.0
var damage_taken := 0.0
var alive := true
## Ultimates change these for a while.
var pace := 1.0
var size := 1.0

var _run: Run
var _leap := 0.0
var _leap_dir := Vector2.RIGHT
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
var _aim_mark := MeshInstance3D.new()
var _aim_ink := ShaderMaterial.new()

@onready var _batch: SpriteBatch = $Batch


func setup(run: Run, hero: Defs.HeroDef) -> void:
	_run = run
	def = hero
	add_child(_ghosts)
	var atlas := load("res://assets/sprites/%s.png" % def.id) as Texture2D
	_batch.setup(atlas, 192, DIRECTIONS, 1, 6.0, strips() * FRAMES)
	_batch.mark_as_hero()
	_ghosts.setup(atlas, 192, DIRECTIONS, GHOSTS, 2.0, strips() * FRAMES)
	_ghosts.mark_as_ghost()
	var quad := PlaneMesh.new()
	quad.size = Vector2.ONE
	_aim_ink.shader = preload("res://shaders/aim.gdshader")
	_aim_ink.set_shader_parameter(&"colour", Defs.MAGENTA)
	# Above the numbers and sound-effect words.
	_aim_ink.render_priority = 10
	quad.material = _aim_ink
	_aim_mark.mesh = quad
	add_child(_aim_mark)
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
	stats.resize(Defs.Stat.size())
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


func heal(amount: float, source: StringName) -> void:
	if not alive:
		return
	var before := hp
	hp = minf(hp + amount, max_hp())
	_run.record.healed(hp - before, source)


## `source` names the attack in the run log.
func hurt(amount: float, source: StringName, pierce_armor: bool = false) -> void:
	if not alive or shielded > 0.0 or (_mercy > 0.0 and not pierce_armor) or _leap > 0.0 and not pierce_armor:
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
	_run.record.event(&"hit", {"source": source, "damage": snappedf(final, 0.1), "hp": snappedf(maxf(hp, 0.0), 0.1)})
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
			return "Second Wind  -  Heal %d HP every %d KOs" % [2 * count, WIND_KILLS]
		Pickups.Kind.LIVE_WIRE:
			return "Live Wire  -  +%.1f%% ultimate per leap" % (LIVE_WIRE_CHARGE * 100.0 * count)
	return ""


func on_kill(strength: float = 1.0) -> void:
	if not alive:
		return
	var gain := minf(KO_CHARGE * strength, _ko_room)
	_ko_room -= gain
	charge(gain)
	if not pins.has(Pickups.Kind.SECOND_WIND):
		return
	_wind_kills += 1
	if _wind_kills >= WIND_KILLS:
		_wind_kills = 0
		heal(2.0 * pins[Pickups.Kind.SECOND_WIND], &"second_wind")
		_run.fx.ring(pos, 1.6, Defs.GREEN)


## Turns the hero towards a spot, given relative to them. Movement never turns them.
func look(offset: Vector2) -> void:
	if offset.length() < AIM_MIN:
		return
	aim = offset
	facing = offset.normalized()


func leap() -> void:
	if leap_wait > 0.0 or _leap > 0.0:
		return
	if pins.has(Pickups.Kind.LIVE_WIRE):
		charge(LIVE_WIRE_CHARGE * pins[Pickups.Kind.LIVE_WIRE])
	_run.record.leaped()
	_leap = LEAP_TIME
	leap_wait = LEAP_COOLDOWN / (1.0 + stats[Defs.Stat.HASTE] * 0.5)
	_leap_dir = steer.normalized() if steer.length_squared() > 0.05 else facing
	_run.fx.ring(pos, 1.5, Color.WHITE, 0.25)
	Sfx.play(&"leap", -3.0)


func is_leaping() -> bool:
	return _leap > 0.0


func tick(delta: float) -> void:
	_mercy -= delta
	_flash -= delta
	shielded -= delta
	leap_wait -= delta
	_ko_room = minf(_ko_room + KO_CHARGE_RATE * delta, KO_CHARGE_BURST)
	heal(stats[Defs.Stat.REGEN] * delta, &"regen")
	var velocity := Vector2.ZERO
	if _leap > 0.0:
		_leap -= delta
		velocity = _leap_dir * LEAP_SPEED
		var tail := pos - _leap_dir * 1.8
		_run.fx.strip(Fx.Mode.STREAK, tail, pos, 0.9, Color.WHITE, 0.2, 0.7 + (HOVER_HEIGHT + 0.2 if def.flies else 0.0))
		if _leap <= 0.0:
			_land()
	else:
		velocity = steer.limit_length(1.0) * BASE_SPEED * (1.0 + stats[Defs.Stat.SPEED]) * pace
		if in_gutter:
			velocity *= 0.74
	_moving = velocity.length_squared() > 0.2
	_backpedal = _moving and velocity.dot(facing) < 0.0 and not def.flies
	pos += velocity * delta
	if _leap <= 0.0:
		pos = _run.city.resolve(pos, RADIUS)
	pos = pos.clamp(Vector2(-City.HALF, -City.HALF), Vector2(City.HALF, City.HALF))
	_erode(delta)
	_draw(delta)


func _land() -> void:
	var stacks: int = pins.get(Pickups.Kind.AFTERSHOCK, 0)
	var radius := (2.8 + 0.8 * stacks) * size
	_run.fx.ring(pos, radius, Defs.MAGENTA if stacks > 0 else Defs.PAPER, 0.3)
	for f: Foe in _run.swarm.in_circle(pos, radius):
		_run.swarm.hurt(f, (LEAP_DAMAGE + 12.0 * stacks) * (1.0 + stats[Defs.Stat.MIGHT]), &"leap", (f.pos - pos).normalized() * 9.0)
	pos = _run.city.resolve(pos, RADIUS)


func _erode(delta: float) -> void:
	in_gutter = _run.phase != Run.Phase.TURNING and not _run.panel.is_inked(pos)
	if not in_gutter or _leap > 0.0:
		gutter_time = maxf(gutter_time - delta * 3.0, 0.0)
		return
	gutter_time += delta
	if gutter_time < GUTTER_GRACE:
		return
	_erase_tick -= delta
	if _erase_tick <= 0.0:
		_erase_tick = 0.25
		hurt((GUTTER_DAMAGE + _run.page * 1.4) * 0.25 * (1.0 + gutter_time * 0.25), &"gutter", true)
		_run.fx.debris(Vector3(pos.x, 1.0, pos.y), Defs.PAPER, 3, 2.0)
		Sfx.play(&"erase", -8.0, 1.0, 900)


func _revive() -> void:
	revives -= 1
	_run.record.event(&"revive", {})
	hp = max_hp() * 0.6
	shielded = 3.0
	_run.fx.ring(pos, 14.0, Defs.YELLOW, 0.7)
	_run.fx.word(&"kaboom", Vector3(pos.x, 1.0, pos.y), 1.6, true)
	Sfx.play(&"revive")
	for f: Foe in _run.swarm.in_circle(pos, 14.0):
		_run.swarm.hurt(f, 120.0, &"revive", (f.pos - pos).normalized() * 20.0)
	_run.hud.caption("SURPRISE RETURN! Nobody stays dead in comics.")


## Swings the body round the short way and picks the nearest drawn direction. A dash throws the whole body the way
## it goes; the aim stays on the cursor.
func _turn_body(delta: float) -> void:
	var to := _leap_dir if _leap > 0.0 else facing
	_turn = atan2(to.x, to.y) if _leap > 0.0 else lerp_angle(_turn, atan2(to.x, to.y), 1.0 - exp(-delta * TURN_RATE))
	var step := TAU / DIRECTIONS
	# Holding on a little past halfway stops the picture flickering between two neighbours.
	if absf(angle_difference(_view * step, _turn)) > step * 0.6:
		_view = posmod(roundi(_turn / step), DIRECTIONS)


func _draw(delta: float) -> void:
	var fps := def.frame_rate.x * (0.8 + stats[Defs.Stat.SPEED] * 0.6) * pace / sqrt(size) if _moving else def.frame_rate.y
	_turn_body(delta)
	_phase = fposmod(_phase + delta * (-fps if _backpedal else fps), float(FRAMES))
	_air += delta
	var y := HOVER_HEIGHT + sin(_air * 2.4) * HOVER_DRIFT if def.flies else 0.0
	var frame := int(_phase) % FRAMES + (FRAMES if not _moving and not def.flies else 0)
	if _leap > 0.0:
		var t := 1.0 - _leap / LEAP_TIME
		y += sin(t * PI) * (0.4 if def.flies else 1.0)
		frame = (strips() - 1) * FRAMES + mini(int(t * FRAMES), FRAMES - 1)
	var tint := Color.WHITE
	if _mercy > 0.0 and fmod(_mercy, 0.14) < 0.06:
		tint = Color(1.0, 0.45, 0.4)
	if shielded > 0.0:
		tint = Color(1.0, 0.95, 0.55)
	_batch.begin()
	_batch.push(Vector3(pos.x, y, pos.y), size, frame, _view, 1.0, 1.0 if _flash > 0.0 else 0.0, tint)
	_batch.finish()
	_ghosts.begin()
	if _leap > 0.0:
		# No further back than where the dash began.
		var gone := (LEAP_TIME - _leap) * LEAP_SPEED
		for i: int in GHOSTS:
			var back := (i + 1) * GHOST_GAP
			if back < gone:
				var at := pos - _leap_dir * back
				_ghosts.push(Vector3(at.x, y, at.y), size, frame, _view, 1.0, 0.0, Color(def.colour, 0.85 - i * 0.22))
	_ghosts.finish()
	_run.fx.draw_shape(Fx.Mode.AURA, Vector3(pos.x, 0.05, pos.y), 0.0, Vector2(1.9, 1.9) * size, Color(1, 1, 1, 0.9), 0.0, 0.0)
	_draw_aim()
	_run.fx.draw_shape(Fx.Mode.SHADOW, Vector3(pos.x, 0.04, pos.y), 0.0, Vector2(0.95, 0.62) * size * (1.0 - y * 0.25), Color.BLACK, 0.0)


## At the height shots fly, so the line meets the cursor.
func _draw_aim() -> void:
	var arrow_at := AIM_ARROW * size
	var area := Vector2(maxf(aim.length(), arrow_at + 1.5), 2.6)
	var middle := pos + facing * area.x * 0.5
	_aim_mark.transform = Transform3D(Basis(Vector3.UP, -facing.angle()) * Basis.from_scale(Vector3(area.x, 1.0, area.y)), Vector3(middle.x, CameraRig.AIM_HEIGHT, middle.y))
	_aim_ink.set_shader_parameter(&"size", area)
	_aim_ink.set_shader_parameter(&"arrow_at", arrow_at)
