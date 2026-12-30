class_name Swarm
extends Node3D
## Every villain on the page: spawning, moving, fighting, and dying.

signal boss_down(def: Defs.FoeDef)

const CELL := 2.0
const SIDE := 72
const HALF := SIDE * CELL * 0.5
const CAP := 320
const TOSS_TIME := 0.7
## Powers that hit a whole crowd find fewer villains to hit, so health grows a little more slowly than strength.
const STRENGTH_HP := 0.8
## Damage grows more slowly than strength: the hero can only be hit so often, however many villains there are.
const STRENGTH_DAMAGE := 0.6
const FLASH_TIME := 0.09
## A villain under constant fire blinks this many seconds apart, instead of staying white.
const FLASH_REST := 0.35
const VIEW := Vector2(24.0, 17.0)

var foes: Array[Foe] = []
var kills := 0
var hp_scale := 1.0
## See PageDef.strength. Elites and bosses are strong already, and there are no fewer of them.
var strength := 1.0
var damage_scale := 1.0
var speed_scale := 1.0
var bosses: Array[Foe] = []
## A light that villains within `lamp_reach` walk to instead of the hero. Bosses know better.
var lamp := Vector2.ZERO
var lamp_reach := 0.0

var _run: Run
var _batches: Dictionary[StringName, SpriteBatch] = {}
var _head := PackedInt32Array()
var _next := PackedInt32Array()
var _odd := false


func setup(run: Run) -> void:
	_run = run
	_head.resize(SIDE * SIDE)
	_head.fill(-1)
	for id: StringName in Defs.foes:
		var def := Defs.foes[id]
		var b := SpriteBatch.new()
		b.name = String(id)
		add_child(b)
		b.setup(load("res://assets/sprites/%s.png" % id) as Texture2D, def.cell, def.rows, CAP if def.brain != Defs.Brain.BOSS else 3)
		# A crowd's long shadows tangle together. The round one under each villain is enough.
		if def.brain != Defs.Brain.BOSS:
			b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_batches[id] = b


func spawn(id: StringName, at: Vector2, elite: bool = false) -> Foe:
	var f := Foe.new()
	f.def = Defs.foes[id]
	f.pos = at
	f.strength = 1.0 if elite or f.def.brain == Defs.Brain.BOSS else strength
	f.max_hp = f.def.hp * hp_scale * pow(f.strength, STRENGTH_HP) * (11.0 if elite else 1.0)
	f.hp = f.max_hp
	f.speed = f.def.speed * randf_range(0.88, 1.12) * (0.92 if elite else 1.0)
	f.damage = f.def.damage * damage_scale * pow(f.strength, STRENGTH_DAMAGE) * (1.4 if elite else 1.0)
	f.size = 1.65 if elite else randf_range(0.95, 1.06)
	f.radius = f.def.radius * f.size
	f.elite = elite
	f.boxes = 1 if elite else 0
	f.phase = randf() * 8.0
	f.wait = randf_range(0.5, 2.5)
	foes.append(f)
	return f


func spawn_boss(id: StringName, at: Vector2, strength: float = 1.0) -> Foe:
	var f := spawn(id, at)
	f.max_hp = f.def.hp * _run.printing_hp * _run.note.foe_hp * strength
	f.hp = f.max_hp
	f.size = 1.0
	f.radius = f.def.radius
	f.boxes = 2
	f.brain = BossBrain.new(_run, f)
	bosses.append(f)
	return f


## A point just off screen, inside the city limits.
func edge_point() -> Vector2:
	var hero := _run.hero.pos
	for i: int in 12:
		var p := Vector2.ZERO
		if randf() < 0.55:
			p = Vector2(VIEW.x * (1.0 if randf() < 0.5 else -1.0), randf_range(-VIEW.y, VIEW.y))
		else:
			p = Vector2(randf_range(-VIEW.x, VIEW.x), VIEW.y * (1.0 if randf() < 0.5 else -1.0))
		p += hero
		if absf(p.x) < 60.0 and absf(p.y) < 60.0:
			return p
	return -hero.normalized() * 30.0


func nearest(at: Vector2, reach: float, inked_only: bool = true, skip: Dictionary[Foe, bool] = {}) -> Foe:
	var best: Foe = null
	var best_d := reach * reach
	for f: Foe in foes:
		var d := f.pos.distance_squared_to(at)
		if d < best_d and f.alive and not skip.has(f) and (not inked_only or _run.panel.is_inked(f.pos) or d < 36.0):
			best = f
			best_d = d
	return best


## The foes closest to an aimed line first, within `spread` radians of it. Big or close foes count from their edge.
func in_cone(at: Vector2, dir: Vector2, spread: float, reach: float) -> Array[Foe]:
	var out: Array[Foe] = []
	var score: Dictionary[Foe, float] = {}
	for f: Foe in in_circle(at, reach):
		var to := f.pos - at
		var dist := maxf(to.length(), 0.01)
		var off := maxf(absf(dir.angle_to(to)) - asin(minf(f.radius / dist, 1.0)), 0.0)
		if off <= spread:
			score[f] = dist * (1.0 + off * 3.0)
			out.append(f)
	out.sort_custom(func(a: Foe, b: Foe) -> bool: return score[a] < score[b])
	return out


func in_circle(at: Vector2, reach: float) -> Array[Foe]:
	var out: Array[Foe] = []
	var wide := reach + 2.2
	var x0 := clampi(int((at.x - wide + HALF) / CELL), 0, SIDE - 1)
	var x1 := clampi(int((at.x + wide + HALF) / CELL), 0, SIDE - 1)
	var y0 := clampi(int((at.y - wide + HALF) / CELL), 0, SIDE - 1)
	var y1 := clampi(int((at.y + wide + HALF) / CELL), 0, SIDE - 1)
	for y: int in range(y0, y1 + 1):
		for x: int in range(x0, x1 + 1):
			var i := _head[y * SIDE + x]
			while i >= 0:
				var f := foes[i]
				var r := reach + f.radius
				if f.alive and f.pos.distance_squared_to(at) < r * r:
					out.append(f)
				i = _next[i]
	return out


func in_strip(a: Vector2, b: Vector2, width: float) -> Array[Foe]:
	var out: Array[Foe] = []
	var d := b - a
	var len_sq := maxf(d.length_squared(), 0.001)
	for f: Foe in foes:
		if not f.alive:
			continue
		var t := clampf((f.pos - a).dot(d) / len_sq, 0.0, 1.0)
		var r := width * 0.5 + f.radius
		if (a + d * t).distance_squared_to(f.pos) < r * r:
			out.append(f)
	return out


## Bosses shrug off most of an ultimate. `source` is a power's id, or another name for the run log.
func hurt(f: Foe, amount: float, source: StringName, knock: Vector2 = Vector2.ZERO, quiet: bool = false) -> void:
	if not f.alive:
		return
	if f.brain and source == Ultimates.SOURCE:
		amount *= 0.4
	var crit := f.lured or randf() < _run.hero.stat(Defs.Stat.CRIT)
	var final := amount * randf_range(0.9, 1.1) * (2.0 if crit else 1.0)
	_run.record.dealt(f, final, source)
	f.hp -= final
	_run.damage_dealt += final
	if f.flash < -FLASH_REST:
		f.flash = FLASH_TIME
	if f.brain == null:
		f.knock += knock * (0.3 if f.elite or f.def.radius > 1.0 else 1.0)
	_run.fx.number(f, final, crit)
	if not quiet:
		Sfx.play(&"hit", -9.0, 1.0, 40, 0.12)
	if f.hp <= 0.0:
		_die(f, knock)


func _die(f: Foe, knock: Vector2) -> void:
	f.alive = false
	kills += 1
	var colour := f.def.colour
	_run.fx.splat(f.pos, 2.0 * f.radius / 0.5 * randf_range(0.8, 1.2), colour if f.def.id != &"blank" else Defs.INK)
	_run.fx.debris(Vector3(f.pos.x, 0.9, f.pos.y), colour, 1 if f.brain == null else 30, 4.0 if f.brain == null else 9.0)
	Sfx.play(&"kill", -7.0, 1.0, 45, 0.15)
	if randf() < 0.05 or f.elite:
		var words: Array[StringName] = [&"pow", &"bam", &"wham", &"biff", &"krak", &"crunch"]
		_run.fx.word(words[randi() % words.size()], f.ground(), 1.3 if f.elite else 0.8, f.elite)
	_run.pickups.drop_scrap(f.pos, f.def.xp * f.strength * (8 if f.elite else 1))
	if randf() < 0.045 * f.strength or f.elite:
		_run.pickups.drop(Pickups.Kind.COIN, f.pos)
	elif randf() < 0.006 * f.strength:
		_run.pickups.drop(Pickups.Kind.HOTDOG, f.pos)
	_run.hero.on_kill(f.strength)
	_run.pickups.drop_special(f.pos, f.elite, kills, f.strength)
	for i: int in f.boxes:
		_run.pickups.drop(Pickups.Kind.BOX, f.pos + Vector2.from_angle(i * 2.4) * (i * 1.6))
	if f.def.brain == Defs.Brain.HOP and not f.small:
		for i: int in 2:
			var kid := spawn(f.def.id, f.pos + Vector2(randf_range(-0.6, 0.6), randf_range(-0.6, 0.6)))
			kid.small = true
			kid.size = 0.62
			kid.radius = 0.38
			kid.hp = f.max_hp * 0.3
			kid.max_hp = kid.hp
			kid.speed *= 1.35
			kid.knock = knock.rotated(randf_range(-1, 1)) * 0.6
	if f.brain:
		_run.hero.charge(Hero.REWARD_CHARGE)
		for i: int in 14:
			_run.pickups.drop(Pickups.Kind.COIN, f.pos + Vector2.from_angle(randf() * TAU) * randf_range(1.0, 4.0))
		f.brain.finish()
		bosses.erase(f)
		boss_down.emit(f.def)


func clear() -> void:
	for f: Foe in foes:
		f.alive = false
		_run.fx.debris(Vector3(f.pos.x, 0.9, f.pos.y), Defs.PAPER, 2, 3.0)
	bosses.clear()
	_sweep()
	_index()


func tick(delta: float) -> void:
	_sweep()
	_index()
	_odd = not _odd
	var hero := _run.hero.pos
	var limit := Vector2(68.0, 68.0)
	for i: int in foes.size():
		var f := foes[i]
		f.flash -= delta
		f.shield_wait -= delta
		if f.toss:
			_fly(f, delta)
			continue
		var to := hero - f.pos
		var dist := to.length()
		var dir := to / maxf(dist, 0.001)
		f.lured = f.brain == null and f.pos.distance_to(lamp) < lamp_reach
		var v := Vector2.ZERO
		var lit := _is_lit(f)
		if lit:
			# Its warning is already on the street, so nothing delays or moves the blast.
			f.knock = Vector2.ZERO
		if f.stun > 0.0 and not lit:
			f.stun -= delta
		elif f.brain:
			v = f.brain.tick(delta, dir, dist)
		elif f.lured:
			var there := lamp - f.pos
			if f.def.brain == Defs.Brain.SHOOT:
				# Too dazzled to keep its distance or shoot.
				v = there.normalized() * f.speed * speed_scale
			else:
				v = _think(f, delta, there.normalized(), there.length())
			if there.length() < 1.0:
				v = Vector2.ZERO
		else:
			v = _think(f, delta, dir, dist)
		if f.slow > 0.0:
			f.slow -= delta
			v *= 0.45
		if (i & 1 == 1) == _odd and f.brain == null and not lit:
			_separate(f, i)
		f.pos += (v + f.knock) * delta
		f.knock *= maxf(1.0 - delta * 7.0, 0.0)
		if f.def.brain != Defs.Brain.FLY and f.brain == null:
			f.pos = _run.city.resolve(f.pos, f.radius * 0.7)
		f.pos = f.pos.clamp(-limit, limit)
		if v.length_squared() > 0.05:
			if absf(v.x) > 0.3:
				f.flip = signf(v.x)
			f.row = 1 if v.y < -0.5 * absf(v.x) - 0.3 else 0
		f.phase += delta * (4.5 + f.speed * 2.0) * (0.0 if f.stun > 0.0 else 1.0)
		if dist < f.radius + Hero.RADIUS and f.height < 1.4 and f.def.brain != Defs.Brain.FUSE and not f.lured:
			_run.hero.hurt(f.damage, f.def.id)
		if dist > 46.0 and f.brain == null and not f.elite:
			f.pos = edge_point()
	_draw()


func _is_lit(f: Foe) -> bool:
	return f.def.brain == Defs.Brain.FUSE and f.action > 0.0


## Throws a villain across the street. Bosses and lit fuses stay put and take the damage at once.
func toss(f: Foe, vel: Vector2, damage: float, time: float = TOSS_TIME) -> void:
	if f.brain or _is_lit(f):
		hurt(f, damage, Ultimates.SOURCE, Vector2.ZERO, true)
	elif f.alive and f.toss == null:
		f.lured = false
		f.toss = Foe.Toss.new(vel * (0.6 if f.elite else 1.0), damage, time)


## Carries a thrown villain along, bowling over whoever is in the way, until they land or hit something solid.
func _fly(f: Foe, delta: float) -> void:
	var t := f.toss
	t.left -= delta
	f.phase += delta * 30.0
	f.height = sin(clampf(t.left / TOSS_TIME, 0.0, 1.0) * PI) * 1.2
	var to := f.pos + t.vel * delta
	f.pos = _run.city.resolve(to, f.radius * 0.7).clamp(Vector2(-68, -68), Vector2(68, 68))
	for o: Foe in in_circle(f.pos, f.radius):
		if o != f and o.toss == null:
			hurt(o, t.damage * 0.4, Ultimates.SOURCE, Vector2.ZERO, true)
			if o.brain == null:
				toss(o, t.vel.rotated(randf_range(-0.6, 0.6)) * 0.8, t.damage * 0.6, t.left)
	if t.left > 0.0 and f.pos.is_equal_approx(to):
		return
	f.toss = null
	f.height = 0.0
	f.stun = maxf(f.stun, 1.0)
	_run.fx.pow_burst(f.pos, 1.4, Defs.YELLOW, 0.25)
	hurt(f, t.damage, Ultimates.SOURCE, t.vel * 0.3)


func _think(f: Foe, delta: float, dir: Vector2, dist: float) -> Vector2:
	var pace := f.speed * speed_scale
	f.wait -= delta
	match f.def.brain:
		Defs.Brain.DASH:
			if f.action > 0.0:
				f.action -= delta
				return f.aim * 13.5 if f.action < 0.42 else Vector2.ZERO
			if f.wait <= 0.0 and dist < 7.0:
				f.wait = randf_range(2.8, 4.5)
				f.action = 0.78
				f.aim = dir
				_run.fx.strip(Fx.Mode.LANE, f.pos, f.pos + dir * 5.8, 0.7, Defs.GREEN, 0.4, 0.05)
			return dir * pace
		Defs.Brain.SHOOT:
			if f.wait <= 0.0 and dist < 15.0 and _run.panel.is_inked(f.pos):
				f.wait = randf_range(2.8, 4.2)
				f.action = 0.35
				_run.shots.orb(f.pos + dir * 0.9, dir * 6.5, f.damage, 0.34, Defs.ORANGE, &"robot_shot")
				Sfx.play(&"boss_shot", -14.0, 1.4, 120)
			f.action -= delta
			if f.action > 0.0 or (dist < 8.0 and dist > 6.0):
				return Vector2.ZERO
			return dir * pace * (1.0 if dist > 7.0 else -0.7)
		Defs.Brain.FLY:
			if f.wait <= 0.0:
				f.wait = randf_range(1.6, 2.8)
				f.aim = (dir + dir.orthogonal() * randf_range(-0.6, 0.6)).normalized()
			return f.aim * pace * 1.25
		Defs.Brain.HOP:
			var hop := fposmod(f.phase / 8.0, 1.0)
			return dir * pace * 1.9 * maxf(sin(hop * TAU), 0.0)
		Defs.Brain.FUSE:
			if f.action > 0.0:
				f.action -= delta
				f.flash = 0.05 if fmod(f.action, 0.16) < 0.08 else 0.0
				if f.action <= 0.0:
					f.alive = false
					explode(f.pos, 3.2, f.damage, 90.0)
				return Vector2.ZERO
			if dist < 2.0:
				f.action = 0.75
				_run.fx.mark(Fx.Mode.DANGER, f.pos, Vector2(6.4, 6.4), Defs.RED, 0.75)
			return dir * pace
		Defs.Brain.BLANK:
			return dir * pace * (0.85 if _run.panel.is_inked(f.pos) else 1.8)
	return dir * pace


## Hurts the hero, and villains too: standing near a Fuse is everyone's problem.
func explode(at: Vector2, reach: float, hero_damage: float, foe_damage: float) -> void:
	_run.fx.pow_burst(at, reach * 1.15, Defs.ORANGE, 0.35)
	_run.fx.ring(at, reach * 1.4, Defs.YELLOW)
	_run.fx.word(&"kaboom", Vector3(at.x, 0.8, at.y), 0.9)
	_run.rig.shake(0.3)
	Sfx.play(&"explosion", -5.0, 1.0, 80)
	if _run.hero.pos.distance_to(at) < reach + Hero.RADIUS:
		_run.hero.hurt(hero_damage, &"fuse")
	for f: Foe in in_circle(at, reach):
		hurt(f, foe_damage, &"fuse", (f.pos - at).normalized() * 14.0, true)


func _separate(f: Foe, index: int) -> void:
	var cx := clampi(int((f.pos.x + HALF) / CELL), 0, SIDE - 1)
	var cy := clampi(int((f.pos.y + HALF) / CELL), 0, SIDE - 1)
	var push := Vector2.ZERO
	for y: int in range(maxi(cy - 1, 0), mini(cy + 2, SIDE)):
		for x: int in range(maxi(cx - 1, 0), mini(cx + 2, SIDE)):
			var i := _head[y * SIDE + x]
			while i >= 0:
				if i != index:
					var o := foes[i]
					var d := f.pos - o.pos
					var r := f.radius + o.radius
					var len_sq := d.length_squared()
					if len_sq < r * r and len_sq > 0.00001:
						var length := sqrt(len_sq)
						push += d * ((r - length) / length)
				i = _next[i]
	f.pos += push.limit_length(0.5) * 0.45


func _index() -> void:
	_head.fill(-1)
	_next.resize(foes.size())
	for i: int in foes.size():
		var p := foes[i].pos
		var c := clampi(int((p.y + HALF) / CELL), 0, SIDE - 1) * SIDE + clampi(int((p.x + HALF) / CELL), 0, SIDE - 1)
		_next[i] = _head[c]
		_head[c] = i


func _sweep() -> void:
	var keep := 0
	for f: Foe in foes:
		if f.alive:
			foes[keep] = f
			keep += 1
	foes.resize(keep)


func _draw() -> void:
	for id: StringName in _batches:
		_batches[id].begin()
	for f: Foe in foes:
		if not f.alive:
			continue
		var tint := Color.WHITE
		if f.slow > 0.0:
			tint = Color(0.62, 0.62, 0.95)
		if f.stun > 0.0:
			tint = Color(1.0, 0.95, 0.55)
		# Softer for a hit than for a lit fuse, so a crowd under fire keeps its colours.
		var flash := 0.0 if f.flash <= 0.03 else 0.6 if _is_lit(f) else 0.2
		var squash := 1.0 + clampf(f.flash, 0.0, 0.1) * 1.6
		_batches[f.def.id].push(f.ground(), f.size, int(f.phase) % 8, f.row, f.flip, flash, tint, squash)
		var wide := f.radius * 1.7 * (1.0 if f.def.brain != Defs.Brain.FLY else 0.7)
		_run.fx.draw_shape(Fx.Mode.SHADOW, Vector3(f.pos.x, 0.035, f.pos.y), 0.0, Vector2(wide, wide * 0.66), Color.BLACK, 0.0)
		if f.elite or f.brain:
			_run.fx.draw_shape(Fx.Mode.AURA, Vector3(f.pos.x, 0.05, f.pos.y), 0.0, Vector2(f.radius, f.radius) * 3.4, Defs.RED, 0.0, clampf(f.hp / f.max_hp, 0.0, 1.0) if f.elite else 0.0)
	for id: StringName in _batches:
		_batches[id].finish()
