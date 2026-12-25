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

var def: Defs.HeroDef
var pos := Vector2(0, 6)
var facing := Vector2.RIGHT
var hp := BASE_HP
var level := 1
var ink := 0.0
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
var damage_taken := 0.0
var alive := true

var _run: Run
var _leap := 0.0
var _leap_dir := Vector2.RIGHT
var _mercy := 0.0
var _phase := 0.0
var _flash := 0.0
var _flip := 1.0
var _back := false
var _moving := false
var _erase_tick := 0.0

@onready var _batch: SpriteBatch = $Batch


func setup(run: Run, hero: Defs.HeroDef) -> void:
	_run = run
	def = hero
	_batch.top_level = true
	_batch.setup(load("res://assets/sprites/%s.png" % def.id) as Texture2D, 192, 4, 1, 6.0)
	_batch.mark_as_hero()
	powers[def.power] = 1
	recalc()
	hp = max_hp()
	revives = int(stats[Defs.Stat.REVIVE])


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


func gain_ink(amount: float) -> void:
	ink += amount * (1.0 + stats[Defs.Stat.GROWTH])
	while ink >= Defs.ink_for_level(level):
		ink -= Defs.ink_for_level(level)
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


func leap() -> void:
	if leap_wait > 0.0 or _leap > 0.0:
		return
	if pins.has(Pickups.Kind.LIVE_WIRE):
		charge(0.04 * pins[Pickups.Kind.LIVE_WIRE])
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
	heal(stats[Defs.Stat.REGEN] * delta)
	var velocity := Vector2.ZERO
	if _leap > 0.0:
		_leap -= delta
		velocity = _leap_dir * LEAP_SPEED
		var tail := pos - _leap_dir * 1.8
		_run.fx.strip(Fx.Mode.STREAK, tail, pos, 0.9, Color.WHITE, 0.2, 0.7)
		if _leap <= 0.0:
			_land()
	else:
		velocity = steer.limit_length(1.0) * BASE_SPEED * (1.0 + stats[Defs.Stat.SPEED])
		if in_gutter:
			velocity *= 0.74
	_moving = velocity.length_squared() > 0.2
	if _moving:
		facing = velocity.normalized()
		if absf(facing.x) > 0.15:
			_flip = signf(facing.x)
		_back = facing.y < -0.35
	pos += velocity * delta
	if _leap <= 0.0:
		pos = _run.city.resolve(pos, RADIUS)
	pos = pos.clamp(Vector2(-City.HALF, -City.HALF), Vector2(City.HALF, City.HALF))
	_erode(delta)
	_draw(delta)


func _land() -> void:
	var stacks: int = pins.get(Pickups.Kind.AFTERSHOCK, 0)
	var radius := 2.8 + 0.8 * stacks
	_run.fx.ring(pos, radius, Defs.MAGENTA if stacks > 0 else Defs.PAPER, 0.3)
	for f: Foe in _run.swarm.in_circle(pos, radius):
		_run.swarm.hurt(f, (LEAP_DAMAGE + 12.0 * stacks) * (1.0 + stats[Defs.Stat.MIGHT]), (f.pos - pos).normalized() * 9.0)
	pos = _run.city.resolve(pos, RADIUS)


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


func _draw(delta: float) -> void:
	_phase += delta * (13.0 if _moving else 8.0) * (0.8 + stats[Defs.Stat.SPEED] * 0.6 if _moving else 1.0)
	var row := (1 if _back else 0) + (0 if _moving else 2)
	var y := 0.0
	var squash := 1.0
	if _leap > 0.0:
		var t := 1.0 - _leap / LEAP_TIME
		y = sin(t * PI) * 1.5
		squash = 1.12
	position = Vector3(pos.x, y, pos.y)
	var tint := Color.WHITE
	if _mercy > 0.0 and fmod(_mercy, 0.14) < 0.06:
		tint = Color(1.0, 0.45, 0.4)
	if shielded > 0.0:
		tint = Color(1.0, 0.95, 0.55)
	_batch.begin()
	_batch.push(Vector3(pos.x, y, pos.y), 1.0, int(_phase) % 8, row, _flip, 1.0 if _flash > 0.0 else 0.0, tint, squash)
	_batch.finish()
	_run.fx.draw_shape(Fx.Mode.AURA, Vector3(pos.x, 0.05, pos.y), 0.0, Vector2(1.9, 1.9), Color(1, 1, 1, 0.9), 0.0, 0.0)
	_run.fx.draw_shape(Fx.Mode.SHADOW, Vector3(pos.x, 0.04, pos.y), 0.0, Vector2(0.95, 0.62) * (1.0 - y * 0.2), Color.BLACK, 0.0)
