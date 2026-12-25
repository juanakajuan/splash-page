class_name Pickups
extends Node3D
## Comic scraps, coins, hot dogs, comic stashes, fan mail, pins and instant boosts.
## Fan mail comes from rescued civilians and holds the same upgrades as a comic stash.

enum Kind { SCRAP, COIN, HOTDOG, BOX, MAIL, AFTERSHOCK, SECOND_WIND, LIVE_WIRE, COLLECTORS_EDITION, FLASH_CELL }

const PINS: Array[Kind] = [Kind.AFTERSHOCK, Kind.SECOND_WIND, Kind.LIVE_WIRE]
const SPECIAL_CHANCE := 0.008
const FIRST_PIN_KILL := 12

const SCRAP_CAP := 420
const STRIDE := 16
## XP value at which a scrap becomes a whole panel, then a foil cover.
const PANEL_VALUE := 3.0
const COVER_VALUE := 8.0
const KRAK_WAIT := 0.6
## Square of the speed, in metres a second, below which a dropped scrap counts as lying still.
const STILL := 0.0001
## Fan mail falls, then rests, so the player sees it before it flies to the hero.
const MAIL_HOLD := 1.2
const MAIL_FALL := 0.3
const MAIL_HEIGHT := 4.0
const ICONS: Dictionary[Kind, StringName] = {Kind.COIN: &"coin", Kind.HOTDOG: &"hotdog", Kind.BOX: &"longbox", Kind.MAIL: &"fan_mail",
	Kind.AFTERSHOCK: &"aftershock", Kind.SECOND_WIND: &"heart", Kind.LIVE_WIRE: &"live_wire",
	Kind.COLLECTORS_EDITION: &"collectors_edition", Kind.FLASH_CELL: &"flash_cell"}
## Width in metres.
const SIZES: Dictionary[Kind, float] = {Kind.COIN: 0.92, Kind.HOTDOG: 1.6, Kind.BOX: 2.1, Kind.MAIL: 1.9,
	Kind.AFTERSHOCK: 1.9, Kind.SECOND_WIND: 1.9, Kind.LIVE_WIRE: 1.9,
	Kind.COLLECTORS_EDITION: 1.6, Kind.FLASH_CELL: 1.6}


class Item:
	extends RefCounted
	var kind: Kind
	var pos: Vector2
	var vel := Vector2.ZERO
	var value := 1.0
	var phase := 0.0
	var age := 0.0
	## Seconds since it started flying to the hero.
	var flight := 0.0
	var pulled := false
	var node: Sprite3D
	## A scrap lying still, already written to this place in the buffer. Only its age changes from there.
	var settled := -1


var items: Array[Item] = []
var vacuum := false

var _run: Run
var _drops: MultiMeshInstance3D
var _data := PackedFloat32Array()
var _scrap_count := 0
var _pitch := 0.0
var _krak_wait := 0.0


func setup(run: Run) -> void:
	_run = run
	_drops = MultiMeshInstance3D.new()
	var quad := QuadMesh.new()
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/scrap.gdshader")
	mat.set_shader_parameter(&"sheet", preload("res://assets/drops/scraps.png"))
	quad.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = SCRAP_CAP
	mm.visible_instance_count = 0
	_drops.multimesh = mm
	_drops.custom_aabb = AABB(Vector3(-200, -5, -200), Vector3(400, 20, 400))
	_drops.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_drops)
	_data.resize(SCRAP_CAP * STRIDE)


func drop_scrap(at: Vector2, value: float) -> void:
	if value <= 0.0:
		return
	if _scrap_count >= SCRAP_CAP - 1:
		for i: Item in items:
			if i.kind == Kind.SCRAP:
				i.value += value
				i.settled = -1
				return
	var item := _add(Kind.SCRAP, at)
	item.value = value
	_scrap_count += 1


func drop(kind: Kind, at: Vector2) -> void:
	var item := _add(kind, at)
	var s := Sprite3D.new()
	s.texture = Defs.icon(ICONS[kind])
	s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	s.pixel_size = SIZES[kind] / s.texture.get_width()
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	s.position = Vector3(at.x, MAIL_HEIGHT if kind == Kind.MAIL else 1.0, at.y)
	add_child(s)
	item.node = s


func drop_special(at: Vector2, elite: bool, kills: int) -> void:
	if elite or kills == FIRST_PIN_KILL:
		# Leave the elite's stash visible beside the pin.
		var offset := Vector2(-2.3 if at.x > 0.0 else 2.3, 0.0) if elite else Vector2.ZERO
		drop(PINS[randi() % PINS.size()], at + offset)
	elif randf() < SPECIAL_CHANCE:
		drop(Kind.COLLECTORS_EDITION if randf() < 0.5 else Kind.FLASH_CELL, at)


func _add(kind: Kind, at: Vector2) -> Item:
	var item := Item.new()
	item.kind = kind
	item.pos = at.clamp(Vector2(-City.HALF, -City.HALF), Vector2(City.HALF, City.HALF))
	item.vel = Vector2.from_angle(randf() * TAU) * randf_range(1.0, 4.0)
	item.phase = randf()
	items.append(item)
	return item


func tick(delta: float) -> void:
	_pitch = maxf(_pitch - delta * 1.2, 0.0)
	_krak_wait -= delta
	var hero := _run.hero.pos
	var reach := Hero.PICKUP * (1.0 + _run.hero.stat(Defs.Stat.MAGNET))
	var keep := 0
	var n := 0
	var still := _run.hero.alive and not vacuum
	var reach_sq := reach * reach
	for item: Item in items:
		if item.settled == n and still and not item.pulled and hero.distance_squared_to(item.pos) >= reach_sq:
			item.age += delta
			_data[n * STRIDE + 14] = item.age
			n += 1
			items[keep] = item
			keep += 1
			continue
		var to := hero - item.pos
		var dist := to.length()
		item.age += delta
		var held := not _run.hero.alive or item.kind == Kind.MAIL and item.age < MAIL_HOLD and not vacuum
		if not held and (dist < reach or vacuum):
			item.pulled = true
		if item.pulled and _run.hero.alive:
			item.flight += delta
			item.vel = item.vel.lerp(to / maxf(dist, 0.01) * 19.0, minf(delta * 7.0, 1.0))
			if vacuum:
				item.vel = item.vel.normalized() * maxf(item.vel.length(), dist * 3.5)
		else:
			item.vel *= maxf(1.0 - delta * 5.0, 0.0)
		item.pos += item.vel * delta
		if not held and (dist < 0.9 or vacuum and dist < item.vel.length() * delta * 1.5):
			_collect(item)
			continue
		items[keep] = item
		keep += 1
		if item.kind == Kind.SCRAP:
			if n < SCRAP_CAP:
				_write_scrap(n, item)
				if not item.pulled and item.vel.length_squared() < STILL:
					item.vel = Vector2.ZERO
					item.settled = n
				n += 1
		else:
			item.phase += delta
			var fall := maxf(1.0 - pow(item.age / MAIL_FALL, 2.0), 0.0) * MAIL_HEIGHT if item.kind == Kind.MAIL else 0.0
			item.node.position = Vector3(item.pos.x, 0.9 + fall + sin(item.phase * 3.5) * 0.12, item.pos.y)
			var special := item.kind in PINS or item.kind == Kind.COLLECTORS_EDITION or item.kind == Kind.FLASH_CELL
			var big := item.kind == Kind.BOX or item.kind == Kind.MAIL or special
			var size := 2.6 if big else 1.1
			_run.fx.draw_shape(Fx.Mode.SHADOW, Vector3(item.pos.x, 0.035, item.pos.y), 0.0, Vector2(size, size * 0.6) * 0.7, Color.BLACK, 0.0)
			if big:
				_run.fx.draw_shape(Fx.Mode.AURA, Vector3(item.pos.x, 0.05, item.pos.y), 0.0, Vector2(3.4, 3.4) * (1.0 + sin(item.phase * 5.0) * 0.08), Defs.MAGENTA if special else Defs.YELLOW, 0.0)
	items.resize(keep)
	_scrap_count = n
	_drops.multimesh.buffer = _data
	_drops.multimesh.visible_instance_count = n


func _write_scrap(index: int, item: Item) -> void:
	var i := index * STRIDE
	# Cells of scraps.png: four scraps, two panels, two covers.
	var cell := int(item.phase * 3.99)
	var size := 0.95
	if item.value >= COVER_VALUE:
		cell = 6 + int(item.phase * 1.99)
		size = 1.7
	elif item.value >= PANEL_VALUE:
		cell = 4 + int(item.phase * 1.99)
		size = 1.25
	_data[i] = size
	_data[i + 3] = item.pos.x
	_data[i + 5] = size
	_data[i + 7] = 0.15
	_data[i + 10] = size
	_data[i + 11] = item.pos.y
	_data[i + 12] = item.phase
	_data[i + 13] = float(cell)
	_data[i + 14] = item.age
	_data[i + 15] = item.flight


func _collect(item: Item) -> void:
	match item.kind:
		Kind.SCRAP:
			_run.hero.gain_xp(item.value * _run.note.xp_multiplier)
			_pitch = minf(_pitch + 0.06, 0.9)
			Sfx.play(&"ink", -13.0, 0.85 + _pitch, 35, 0.0)
			if item.value >= COVER_VALUE and _krak_wait <= 0.0:
				_krak_wait = KRAK_WAIT
				_run.fx.word(&"krak", Vector3(item.pos.x, 1.4, item.pos.y), 0.7, true)
		Kind.COIN:
			_run.add_coins(1)
			Sfx.play(&"coin", -9.0, 1.0, 50)
		Kind.HOTDOG:
			_run.hero.heal(30.0)
			Sfx.play(&"heal", -4.0)
			_run.fx.ring(_run.hero.pos, 2.0, Defs.GREEN)
		Kind.BOX:
			_run.open_box(false)
		Kind.MAIL:
			_run.open_box(true)
		Kind.AFTERSHOCK, Kind.SECOND_WIND, Kind.LIVE_WIRE:
			var pins := _run.hero.pins
			pins[item.kind] = pins.get(item.kind, 0) + 1
			_announce(item.kind, _run.hero.pin_description(item.kind))
		Kind.COLLECTORS_EDITION:
			for scrap: Item in items:
				if scrap.kind == Kind.SCRAP:
					scrap.pulled = true
			_announce(item.kind, "Collector's Edition!  Pulling in all comic scraps")
		Kind.FLASH_CELL:
			_run.hero.charge(0.3)
			_announce(item.kind, "Flash Cell!  +30% ultimate charge")
	if item.node:
		item.node.queue_free()


func _announce(kind: Kind, message: String) -> void:
	Sfx.play(&"coin", -4.0, 1.4)
	_run.fx.ring(_run.hero.pos, 3.5, Defs.MAGENTA)
	_run.hud.show_drop(ICONS[kind], message)
