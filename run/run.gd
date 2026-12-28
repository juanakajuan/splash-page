class_name Run
extends Node3D
## One issue: eight pages, each a splash page followed by a tight panel.

enum Phase { SPLASH, WARNING, TIGHT, TURNING, OVER }

const SPLASH_TIME := 31.0
const FIRST_SPLASH := 20.0
const WARNING_TIME := 7.0
const TIGHT_TIME := 33.0
## How far away a fully tilted right stick aims.
const PAD_REACH := 9.0


class Pointer:
	extends RefCounted
	var at: Vector2
	var icon: StringName
	var colour: Color

	func _init(p_at: Vector2, p_icon: StringName, p_colour: Color) -> void:
		at = p_at
		icon = p_icon
		colour = p_colour


class Later:
	extends RefCounted
	var at: float
	var what: Callable


var phase := Phase.TURNING
var page := 0
var phase_left := 0.0
var time := 0.0
var coins := 0
var damage_dealt := 0.0
var note := Defs.NoteDef.new()
var printing_hp := 1.0
var printing_damage := 1.0
var won := false
var pointers: Array[Pointer] = []
var bot: Bot
var record: RunLog

var _pad := false
var _later: Array[Later] = []
var _modals: Array[Callable] = []
var _modal_open := false
var _spawn_wait := 0.0
var _page_time := 0.0
var _elites_due: Array[float] = []
var _coin_part := 0.0
var _rerolls := 0
var _unlock_text: Array[String] = []

@onready var panel: Panel2D = $Panel
@onready var city: City = $City
@onready var rig: CameraRig = $CameraRig
@onready var fx: Fx = $Fx
@onready var hero: Hero = $Hero
@onready var swarm: Swarm = $Swarm
@onready var shots: Shots = $Shots
@onready var powers: Powers = $Powers
@onready var ultimates: Ultimates = $Ultimates
@onready var pickups: Pickups = $Pickups
@onready var crisis: Crisis = $Crisis
@onready var hud: Hud = $Hud


func _ready() -> void:
	printing_hp = 1.0 + 0.32 * (Save.printing - 1)
	printing_damage = 1.0 + 0.16 * (Save.printing - 1)
	city.city_seed = randi() % 100000
	hud.setup(self)
	swarm.setup(self)
	shots.setup(self)
	powers.setup(self)
	ultimates.setup(self)
	pickups.setup(self)
	hero.setup(self, Defs.heroes[Save.hero_id])
	crisis.setup(self)
	_rerolls = 1 + int(hero.stat(Defs.Stat.REROLL))
	hero.level_gained.connect(_on_level)
	hero.died.connect(_on_death)
	swarm.boss_down.connect(_on_boss_down)
	Sfx.music(Sfx.RUN)
	if OS.get_cmdline_user_args().has("--bot"):
		bot = Bot.new(self)
	record = RunLog.new(self)
	MouseCursor.aiming = true
	_begin_page(1)


func _exit_tree() -> void:
	record.finish(&"quit")
	MouseCursor.aiming = false


## Whichever device was touched last does the aiming.
func _input(event: InputEvent) -> void:
	if event is InputEventMouse or event is InputEventKey:
		_pad = false
	elif event is InputEventJoypadButton:
		_pad = true
	elif event is InputEventJoypadMotion and absf((event as InputEventJoypadMotion).axis_value) > 0.4:
		_pad = true


func _process(real_delta: float) -> void:
	var delta := minf(real_delta, 0.05)
	time += delta
	_run_later()
	_read_input()
	fx.begin(delta)
	if phase != Phase.OVER:
		_tick_phase(delta)
	if hero.alive:
		hero.tick(delta)
	swarm.tick(delta)
	if hero.alive:
		powers.tick(delta)
		ultimates.tick(delta)
	shots.tick(delta)
	pickups.tick(delta)
	crisis.tick(delta)
	if phase != Phase.OVER:
		record.tick(delta)
	fx.finish(delta)
	rig.tick(delta, hero.pos, hero.steer, _nearest_boss(), phase == Phase.SPLASH)
	_point()
	if not _modal_open and not _modals.is_empty() and hero.alive and phase != Phase.OVER:
		_modal_open = true
		var open: Callable = _modals.pop_front()
		get_tree().paused = true
		open.call()


func _nearest_boss() -> Vector2:
	var best := hero.pos
	var best_d := 30.0
	for f: Foe in swarm.bosses:
		var d := f.pos.distance_to(hero.pos)
		if d < best_d:
			best_d = d
			best = f.pos
	return best


## Runs `what` after `wait` seconds of game time. Pausing pauses it.
func after(wait: float, what: Callable) -> void:
	var l := Later.new()
	l.at = time + wait
	l.what = what
	_later.append(l)


func add_coins(amount: int) -> void:
	_coin_part += amount * note.coin * (1.0 + hero.stat(Defs.Stat.COIN))
	coins = int(_coin_part)


func open_box(fan_mail: bool) -> void:
	var rolls := 1 + note.box_rolls
	if randf() < 0.12:
		rolls += 2
	_modals.append(func() -> void:
		var offers := Draft.box(hero, rolls)
		record.offered(&"box", offers)
		for o: Draft.Offer in offers:
			Draft.apply(self, o)
		if bot:
			_close_modal()
		else:
			hud.show_box(offers, _close_modal, fan_mail))


func pause_game() -> void:
	if _modal_open or phase == Phase.OVER or not hero.alive:
		return
	_modal_open = true
	get_tree().paused = true
	hud.show_pause(_close_modal, _give_up)


func _run_later() -> void:
	var due: Array[Later] = []
	var keep := 0
	for l: Later in _later:
		if l.at <= time:
			due.append(l)
		else:
			_later[keep] = l
			keep += 1
	_later.resize(keep)
	for l: Later in due:
		l.what.call()


func _read_input() -> void:
	if not hero.alive:
		return
	if bot:
		bot.steer()
		return
	hero.steer = Input.get_vector(&"left", &"right", &"up", &"down")
	if _pad:
		var stick := Input.get_vector(&"aim_left", &"aim_right", &"aim_up", &"aim_down")
		hero.look((stick if stick != Vector2.ZERO else hero.steer) * PAD_REACH)
	else:
		hero.look(rig.ground_at(get_viewport().get_mouse_position()) - hero.pos)
	if Input.is_action_just_pressed(&"leap"):
		hero.leap()
	if Input.is_action_just_pressed(&"ult"):
		unleash()


func unleash() -> void:
	if hero.ult < 1.0 or _modal_open or phase == Phase.OVER:
		return
	hero.ult = 0.0
	record.event(&"ult", {"foes": swarm.foes.size()})
	if bot:
		ultimates.unleash()
		return
	_modal_open = true
	get_tree().paused = true
	hud.cut_in(func() -> void:
		_close_modal()
		ultimates.unleash())


func _close_modal() -> void:
	_modal_open = false
	get_tree().paused = false


func _begin_page(number: int) -> void:
	page = number
	var def := Defs.pages[page - 1]
	_page_time = 0.0
	pickups.vacuum = false
	pickups.flash_cell_due = true
	var n := float(page - 1)
	swarm.hp_scale = (1.0 + 0.45 * n + 0.17 * n * n) * printing_hp * note.foe_hp
	swarm.strength = def.strength
	swarm.damage_scale = 1.0 + 0.15 * n
	swarm.speed_scale = (1.0 + 0.03 * n) * note.foe_speed
	hero.recalc()
	crisis.set_mono(note.mono)
	panel.open_city(1.1)
	Sfx.play(&"panel_open", -3.0)
	Sfx.set_tension(false)
	hud.page_title(page, def.title)
	crisis.open_page((1 if page == 1 else 2) + note.civilians, def.plate or crisis.plate_id != &"")
	record.open_page()
	_elites_due.clear()
	for i: int in (1 if page >= 2 else 0) + note.elites:
		_elites_due.append(8.0 + i * 6.0)
	if note.crossover:
		after(6.0, func() -> void: _enter_boss(&"primate" if page < 7 else &"tyrant", 0.3 + 0.06 * page))
	_enter(Phase.SPLASH, (FIRST_SPLASH if page == 1 else SPLASH_TIME) * note.splash * note.pace)
	if page == 1 and Save.best_page < 3:
		after(1.6, func() -> void: hud.caption("Move with %s. Aim with the mouse: your powers fire where you point." % Settings.steer_names()))
		after(7.0, func() -> void: hud.caption("Somebody needs help! Follow the cyan arrow and stand close to rescue them."))
		after(14.0, func() -> void: hud.caption("%s leaps over trouble. %s is your ultimate, once it's charged." % [Settings.key_name(&"leap").to_upper(), Settings.key_name(&"ult").to_upper()], false, Defs.icon(hero.def.ult_icon())))


func _enter(next: Phase, length: float) -> void:
	phase = next
	phase_left = length


func _tick_phase(delta: float) -> void:
	phase_left -= delta
	_page_time += delta
	_spawn(delta)
	if phase_left > 0.0:
		return
	match phase:
		Phase.SPLASH:
			_warn()
		Phase.WARNING:
			_close_panel()
		Phase.TIGHT:
			if swarm.bosses.is_empty():
				_turn_page()
		Phase.TURNING:
			_offer_note()


func _warn() -> void:
	var def := Defs.pages[page - 1]
	_enter(Phase.WARNING, WARNING_TIME)
	panel.announce(def.shape, def.half * note.panel, hero.pos, TIGHT_TIME * note.pace)
	Sfx.play(&"panel_warn", -2.0)
	var lines: Array[String] = [
		"The page is being cut! Get inside the yellow panel!",
		"Next panel, over there! Outside it, you get erased.",
		"\"Tighter! Nobody reads the backgrounds!\"",
	]
	hud.caption(lines[mini(page - 1, 2)] if page <= 2 else lines[randi_range(1, 2)], page > 2)


func _close_panel() -> void:
	var def := Defs.pages[page - 1]
	_enter(Phase.TIGHT, TIGHT_TIME * note.pace)
	panel.close_in(0.75)
	crisis.close_page()
	Sfx.play(&"panel_close")
	Sfx.set_tension(true)
	rig.shake(0.5)
	fx.word(&"wham", Vector3(panel.target_centre().x, 1.0, panel.target_centre().y), 1.4)
	if def.boss != &"":
		after(1.4, func() -> void: _enter_boss(def.boss, 1.0))


func _enter_boss(id: StringName, strength: float) -> void:
	var at := panel.centre() + Vector2(0, -minf(panel.rect_a.w, 12.0) * 0.6) if panel.is_tight else hero.pos + Vector2(0, -14)
	var boss := swarm.spawn_boss(id, at, strength)
	record.event(&"boss_enter", {"id": id, "boss_hp": roundi(boss.max_hp), "hp": roundi(hero.hp)})
	fx.ring(at, 9.0, Defs.RED, 0.7)
	rig.shake(1.0)
	Sfx.play(&"boss_intro")
	hud.boss_title(Defs.foes[id])
	if bot:
		bot.boss_event("enter " + id)
	if id == &"editor":
		Sfx.music(&"boss")


func _spawn(delta: float) -> void:
	if phase == Phase.TURNING:
		return
	if not _elites_due.is_empty() and _page_time > _elites_due[0]:
		_elites_due.pop_front()
		var ids := Defs.pages[page - 1].foes.keys()
		var pick: StringName = ids[randi() % ids.size()]
		swarm.spawn(&"goon" if pick == &"fuse" else pick, swarm.edge_point(), true)
	_spawn_wait -= delta
	if _spawn_wait > 0.0:
		return
	_spawn_wait = 0.3
	var def := Defs.pages[page - 1]
	var quota := def.quota * note.quota * clampf((_page_time + 3.0) / 11.0, 0.0, 1.0)
	if not swarm.bosses.is_empty():
		quota *= 0.42
	elif phase == Phase.TIGHT:
		quota *= 1.12
	var room := mini(int(quota), 290) - swarm.foes.size()
	for i: int in clampi(ceili(room / 7.0), 0, 14):
		swarm.spawn(_pick_foe(def), swarm.edge_point())


func _pick_foe(def: Defs.PageDef) -> StringName:
	return def.foes.keys()[Draft.weighted(PackedFloat32Array(def.foes.values()))]


func _turn_page() -> void:
	shots.clear_orbs()
	swarm.clear()
	pickups.vacuum = true
	hero.heal(hero.max_hp() * 0.12, &"page_turn")
	Sfx.play(&"page_turn")
	fx.ring(hero.pos, 30.0, Color.WHITE, 0.6)
	_enter(Phase.TURNING, 1.5)


func _offer_note() -> void:
	_enter(Phase.TURNING, 999.0)
	var pool := Defs.notes.keys()
	if page < 3:
		pool.erase(&"crossover")
	pool.shuffle()
	var picks: Array[Defs.NoteDef] = [Defs.notes[pool[0]], Defs.notes[pool[1]]]
	var choose := func(d: Defs.NoteDef) -> void:
		_close_modal()
		record.event(&"note", {"offers": [picks[0].id, picks[1].id], "picked": d.id})
		note = d
		_begin_page(page + 1)
	_modals.append(func() -> void:
		if bot:
			choose.call(picks[randi() % 2])
		else:
			hud.show_notes(page + 1, picks, choose))


func _on_level() -> void:
	Sfx.play(&"levelup", -3.0)
	fx.ring(hero.pos, 4.0, Defs.YELLOW)
	_modals.append(func() -> void:
		var offers := Draft.options(hero, 3)
		if bot:
			var choice := bot.choose(offers)
			record.offered(&"draft", offers, choice)
			Draft.apply(self, choice)
			_close_modal()
		else:
			_show_draft(offers))


func _show_draft(offers: Array[Draft.Offer]) -> void:
	var pick := func(o: Draft.Offer) -> void:
		record.offered(&"draft", offers, o)
		Draft.apply(self, o)
		_close_modal()
	var again := func() -> void:
		record.offered(&"reroll", offers)
		_rerolls -= 1
		_show_draft(Draft.options(hero, 3))
	hud.show_draft(offers, _rerolls, pick, again)


func _on_boss_down(def: Defs.FoeDef) -> void:
	rig.shake(1.2)
	Sfx.play(&"ult", -4.0, 0.8)
	fx.word(&"kaboom", Vector3(hero.pos.x, 1.0, hero.pos.y - 5.0), 2.4, true)
	shots.clear_orbs()
	record.event(&"boss_down", {"id": def.id, "hp": roundi(hero.hp)})
	if bot:
		bot.boss_event("beat " + def.id)
	if def.id == &"primate":
		_unlock(&"granite")
	if def.id == &"editor" and hero.alive:
		won = true
		record.finish(&"won")
		# This runs from inside the swarm's own loop, so empty it on the next frame.
		after(0.0, swarm.clear)
		pickups.vacuum = true
		crisis.set_mono(false)
		panel.open_city(2.0)
		phase = Phase.OVER
		hero.shielded = 99.0
		hud.caption("\"You... you can't cancel ME...\"", true)
		Sfx.sting(&"victory")
		after(3.8, _finish)


func _on_death() -> void:
	record.finish(&"died")
	phase = Phase.OVER
	fx.debris(Vector3(hero.pos.x, 1.0, hero.pos.y), Defs.PAPER, 60, 6.0)
	fx.ring(hero.pos, 8.0, Defs.RED, 0.8)
	hero.visible = false
	powers.visible = false
	ultimates.stop()
	Sfx.sting(&"defeat")
	after(2.4, _finish)


func _give_up() -> void:
	record.finish(&"gave_up")
	_close_modal()
	hero.hp = 0.0
	hero.alive = false
	hero.died.emit()


func _unlock(id: StringName) -> void:
	var title := Save.unlock(id)
	if title != "":
		_unlock_text.append(title + " joins the roster!")


func _finish() -> void:
	var bonus := (page - 1) * 12 + (150 if won else 0)
	var pay := roundi((coins + bonus * (1.0 + hero.stat(Defs.Stat.COIN))) * (1.0 + 0.25 * (Save.printing - 1)))
	Save.coins += pay
	Save.best_page = maxi(Save.best_page, page)
	Save.best_kills = maxi(Save.best_kills, swarm.kills)
	Save.total_rescues += crisis.rescued
	if page >= 4:
		_unlock(&"ampere")
	if Save.total_rescues >= 8:
		_unlock(&"moth")
	if won:
		Save.wins += 1
		if Save.printing == Save.top_printing and Save.top_printing < Save.MAX_PRINTING:
			Save.top_printing += 1
			_unlock_text.append("Printing %d unlocked. Tougher villains, better royalties." % Save.top_printing)
	Save.store()
	if bot:
		bot.report()
		return
	get_tree().paused = true
	hud.show_results(pay, _unlock_text)


func _point() -> void:
	pointers.clear()
	if panel.announced and panel.distance_to_target(hero.pos) > 0.0:
		pointers.append(Pointer.new(panel.target_centre(), &"bigpanel", Defs.YELLOW))
	elif hero.in_gutter:
		pointers.append(Pointer.new(panel.centre(), &"bigpanel", Defs.RED))
	for c: Crisis.Civilian in crisis.civilians:
		if c.cheer <= 0.0:
			pointers.append(Pointer.new(c.pos, &"civilian", Defs.CYAN))
	if crisis.plate_active():
		pointers.append(Pointer.new(crisis.plate_pos, crisis.plate_id, Color.WHITE))
	for item: Pickups.Item in pickups.items:
		if item.kind == Pickups.Kind.BOX or item.kind == Pickups.Kind.MAIL:
			pointers.append(Pointer.new(item.pos, Pickups.ICONS[item.kind], Defs.ORANGE))
		elif item.kind in Pickups.PINS:
			pointers.append(Pointer.new(item.pos, Pickups.ICONS[item.kind], Defs.MAGENTA))
	for f: Foe in swarm.foes:
		if f.elite or f.brain:
			pointers.append(Pointer.new(f.pos, &"skull", Defs.RED))
