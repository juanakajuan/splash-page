class_name HudCanvas
extends Control
## The in-game overlay, drawn by hand so it reads like comic lettering.

## Where each hero's face is on the 2048 pixel portrait.
const FACES: Dictionary[StringName, Rect2] = {
	&"halftone": Rect2(660, 190, 780, 780),
	&"ampere": Rect2(610, 280, 900, 900),
	&"moth": Rect2(700, 380, 760, 760),
	&"granite": Rect2(560, 250, 800, 800),
}

var run: Run
var drop_icon: Texture2D
var drop_message := ""
var drop_left := 0.0
var caption_text := ""
var caption_icon: Texture2D
var caption_age := 99.0
var caption_editor := false
var title_text := ""
var title_page := 0
var title_age := 99.0
var boss_name := ""
var boss_age := 99.0
var hurt := 0.0

var _hp_shown := 1.0
var _ult_shown := 0.0
var _portrait: Texture2D


func _process(delta: float) -> void:
	if get_tree().paused:
		queue_redraw()
		return
	drop_left -= delta
	caption_age += delta
	title_age += delta
	boss_age += delta
	hurt = maxf(hurt - delta * 2.5, 0.0)
	if run:
		_hp_shown = move_toward(_hp_shown, run.hero.hp / run.hero.max_hp(), delta * 0.9)
		_ult_shown = lerpf(_ult_shown, run.hero.ult, 1.0 - exp(-delta * 8.0))
	queue_redraw()


func _draw() -> void:
	if run == null:
		return
	if _portrait == null:
		_portrait = load("res://assets/portraits/%s.png" % run.hero.def.id) as Texture2D
	_edges()
	_pointers()
	_vitals()
	_clock()
	_counters()
	_loadout()
	_pins()
	_abilities()
	_boss_bar()
	if not get_tree().paused:
		_caption()
		_page_title()


func _text(font: Font, at: Vector2, text: String, size_px: int, colour: Color, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_LEFT, width: float = -1.0, outline: int = 8) -> void:
	if outline > 0:
		draw_string_outline(font, at, text, align, width, size_px, outline, Defs.INK)
	draw_string(font, at, text, align, width, size_px, colour)


func _slab(r: Rect2, colour: Color, lean: float = 10.0, border: float = 4.0) -> void:
	var points := PackedVector2Array([r.position + Vector2(lean, 0), Vector2(r.end.x + lean, r.position.y), r.end, Vector2(r.position.x, r.end.y)])
	var drop := PackedVector2Array()
	for p: Vector2 in points:
		drop.append(p + Vector2(4, 5))
	draw_colored_polygon(drop, Color(Defs.INK, 0.9))
	draw_colored_polygon(points, colour)
	points.append(points[0])
	draw_polyline(points, Defs.INK, border, true)


func _bar(r: Rect2, part: float, colour: Color, back: Color, lean: float = 10.0) -> void:
	_slab(r, back, lean)
	part = clampf(part, 0.0, 1.0)
	if part > 0.004:
		var w := r.size.x * part
		draw_colored_polygon(PackedVector2Array([r.position + Vector2(lean, 0), r.position + Vector2(w + lean, 0), Vector2(r.position.x + w, r.end.y), Vector2(r.position.x, r.end.y)]), colour)
		draw_colored_polygon(PackedVector2Array([r.position + Vector2(lean, 3), r.position + Vector2(w + lean, 3), r.position + Vector2(w + lean * 0.8, 8), r.position + Vector2(lean * 0.8, 8)]), Color(1, 1, 1, 0.4))
	var line := PackedVector2Array([r.position + Vector2(lean, 0), Vector2(r.end.x + lean, r.position.y), r.end, Vector2(r.position.x, r.end.y), r.position + Vector2(lean, 0)])
	draw_polyline(line, Defs.INK, 4.0, true)


func _edges() -> void:
	var low := clampf((0.35 - run.hero.hp / run.hero.max_hp()) / 0.35, 0.0, 1.0) * (0.6 + 0.4 * sin(run.time * 7.0))
	var red := maxf(hurt, low * 0.7)
	if red > 0.01:
		for i: int in 5:
			draw_rect(Rect2(Vector2.ZERO, size).grow(-i * 9.0), Color(Defs.RED, red * (0.5 - i * 0.09)), false, 10.0)
	if run.hero.in_gutter and run.hero.gutter_time > 0.15:
		var pulse := 0.5 + 0.5 * sin(run.time * 14.0)
		_text(Look.TITLE, Vector2(0, size.y * 0.72), "GET BACK IN THE PANEL!", 52, Defs.RED.lerp(Defs.YELLOW, pulse), HORIZONTAL_ALIGNMENT_CENTER, size.x, 14)


func _pointers() -> void:
	var cam := run.rig.camera
	var middle := size * 0.5
	var bounds := Rect2(Vector2(70, 110), size - Vector2(140, 250))
	for p: Run.Pointer in run.pointers:
		var at := cam.unproject_position(Vector3(p.at.x, 1.0, p.at.y))
		if bounds.has_point(at):
			continue
		var d := at - middle
		if d.length_squared() < 1.0:
			continue
		var k := minf(bounds.size.x * 0.5 / maxf(absf(d.x), 0.01), bounds.size.y * 0.5 / maxf(absf(d.y), 0.01))
		var spot := bounds.get_center() + d * k
		var dir := d.normalized()
		var bob := dir * sin(run.time * 7.0) * 5.0
		var tip := spot + dir * 44.0 + bob
		var side := dir.orthogonal() * 17.0
		var root := spot + dir * 20.0 + bob
		draw_colored_polygon(PackedVector2Array([tip + dir * 7.0, root + side * 1.45, root - side * 1.45]), Defs.INK)
		draw_colored_polygon(PackedVector2Array([tip, root + side, root - side]), p.colour)
		draw_circle(spot + bob, 28.0, Defs.INK)
		draw_circle(spot + bob, 24.0, p.colour)
		draw_texture_rect(Defs.icon(p.icon), Rect2(spot + bob - Vector2(21, 21), Vector2(42, 42)), false)
		_text(Look.TITLE, spot + bob + Vector2(-40, 46), "%dm" % p.at.distance_to(run.hero.pos), 20, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 80, 6)


func _vitals() -> void:
	var h := run.hero
	draw_rect(Rect2(0, 0, size.x, 15), Defs.INK)
	draw_rect(Rect2(0, 0, size.x * clampf(h.ink / Defs.ink_for_level(h.level), 0.0, 1.0), 11), Defs.CYAN)
	draw_rect(Rect2(0, 0, size.x * clampf(h.ink / Defs.ink_for_level(h.level), 0.0, 1.0), 4), Color(1, 1, 1, 0.45))
	var back := Color("4a2230")
	var r := Rect2(100, 38, 300, 32)
	_bar(r, _hp_shown, Color.WHITE, back)
	var part := clampf(h.hp / h.max_hp(), 0.0, 1.0)
	_bar(r, minf(part, _hp_shown), Defs.RED if h.shielded <= 0.0 else Defs.YELLOW, Color(back, 0.0) if _hp_shown > part else back)
	_text(Look.TITLE, Vector2(104, 63), "%d / %d" % [ceili(h.hp), roundi(h.max_hp())], 24, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 300, 7)
	var face := Rect2(16, 26, 76, 76)
	draw_rect(Rect2(face.position + Vector2(5, 6), face.size), Defs.INK)
	draw_rect(face, h.def.colour.lightened(0.45))
	draw_texture_rect_region(_portrait, face, FACES[h.def.id])
	draw_rect(face, Defs.INK, false, 4.0)
	_slab(Rect2(98, 78, 88, 26), h.def.colour, 6, 3.0)
	_text(Look.TITLE, Vector2(100, 98), "LEVEL %d" % h.level, 20, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 90, 6)
	for i: int in h.revives:
		draw_texture_rect(Defs.icon(&"sequel"), Rect2(418 + i * 36, 36, 36, 36), false)


func _clock() -> void:
	var w := 330.0
	var x := size.x * 0.5 - w * 0.5
	var urgent := run.phase == Run.Phase.WARNING
	var fill := Defs.PAPER
	if urgent and fmod(run.time, 0.5) < 0.25:
		fill = Defs.YELLOW
	_slab(Rect2(x, 26, w, 58), fill)
	var name_text := "PAGE %d OF %d" % [run.page, Defs.PAGES]
	draw_string(Look.TITLE, Vector2(x + 18, 54), name_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Defs.INK)
	var states: Array[String] = ["SPLASH PAGE", "PANEL CLOSING!", "TIGHT PANEL", "PAGE TURN", "THE END"]
	var state := states[run.phase]
	if run.phase == Run.Phase.TIGHT and run.phase_left <= 0.0:
		state = "BEAT THE BOSS!"
	draw_string(Look.BODY, Vector2(x + 18, 75), state, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Defs.RED if urgent else Defs.BLUE)
	var left := maxi(ceili(run.phase_left), 0)
	if run.phase <= Run.Phase.TIGHT and run.phase_left > 0.0:
		draw_string(Look.TITLE, Vector2(x + w - 92, 71), str(left), HORIZONTAL_ALIGNMENT_RIGHT, 84, 46, Defs.RED if left <= 5 or urgent else Defs.INK)


func _counters() -> void:
	var x := size.x - 200.0
	draw_texture_rect(Defs.icon(&"skull"), Rect2(x, 26, 34, 34), false)
	_text(Look.TITLE, Vector2(x + 40, 53), str(run.swarm.kills), 28, Color.WHITE)
	draw_texture_rect(Defs.icon(&"coin"), Rect2(x + 104, 26, 34, 34), false)
	_text(Look.TITLE, Vector2(x + 142, 53), str(run.coins), 28, Defs.YELLOW)
	for i: int in 4:
		var id := Crisis.PLATE_ORDER[i]
		var have := run.hero.plates.has(id)
		draw_texture_rect(Defs.icon(id), Rect2(x + i * 44.0, 68, 40, 40), false, Color.WHITE if have else Color(0.1, 0.1, 0.16, 0.45))


func _loadout() -> void:
	var x := 18.0
	for line: int in 2:
		var owned: Dictionary[StringName, int] = run.hero.powers if line == 0 else run.hero.gear
		var side := 54.0 if line == 0 else 42.0
		var strip := 19.0 if line == 0 else 16.0
		var y := size.y - (160.0 if line == 0 else 78.0)
		var i := 0
		for id: StringName in owned:
			var level: int = owned[id]
			var evolved := line == 0 and level > Defs.MAX_LEVEL
			var r := Rect2(x + i * (side + 8.0), y, side, side + strip)
			draw_rect(Rect2(r.position + Vector2(3, 4), r.size), Defs.INK)
			draw_rect(r, Defs.YELLOW if evolved else (Defs.PAPER if line == 0 else Color("bfe3ee")))
			draw_texture_rect(Defs.icon(Defs.powers[id].evo_id if evolved else id), Rect2(x + i * (side + 8.0), y + (strip * 0.5 if evolved else 0.0), side, side).grow(-3), false)
			draw_rect(r, Defs.INK, false, 3.0)
			if not evolved:
				draw_rect(Rect2(r.position.x, y + side, side, strip), Defs.INK)
				_text(Look.TITLE, Vector2(r.position.x, r.end.y - 3), "LEVEL %d" % level, 18 if line == 0 else 14, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, side, 0)
			i += 1


func _pins() -> void:
	var x := 20.0
	var y := size.y - 220.0
	for kind: Pickups.Kind in run.hero.pins:
		_slab(Rect2(x, y, 44, 44), Defs.MAGENTA, 4, 3)
		draw_texture_rect(Defs.icon(Pickups.ICONS[kind]), Rect2(x + 4, y + 2, 38, 38), false)
		_text(Look.TITLE, Vector2(x + 29, y + 45), "x%d" % run.hero.pins[kind], 21, Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT, -1, 6)
		x += 58
	if drop_left > 0.0 and not get_tree().paused:
		var w := Look.BODY.get_string_size(drop_message, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x
		_slab(Rect2(x, y, w + 70, 44), Defs.PAPER, 5, 3)
		draw_texture_rect(drop_icon, Rect2(x + 6, y + 1, 42, 42), false)
		draw_string(Look.BODY, Vector2(x + 54, y + 30), drop_message, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Defs.INK)


func _abilities() -> void:
	var at := Vector2(size.x - 84, size.y - 84)
	var full := run.hero.ult >= 1.0
	var r := 54.0 + (sin(run.time * 9.0) * 4.0 if full else 0.0)
	draw_circle(at + Vector2(4, 5), r + 4, Defs.INK)
	draw_circle(at, r + 3, Defs.INK)
	draw_circle(at, r, Color("3a3450"))
	if _ult_shown > 0.01:
		var pts := PackedVector2Array([at])
		for i: int in 41:
			pts.append(at + Vector2.UP.rotated(TAU * _ult_shown * i / 40.0) * r)
		if _ult_shown > 0.995:
			draw_circle(at, r, Defs.YELLOW)
		else:
			draw_colored_polygon(pts, Defs.ORANGE)
	draw_texture_rect(Defs.icon(run.hero.def.ult_icon()), Rect2(at - Vector2(34, 34), Vector2(68, 68)), false, Color.WHITE if full else Color(1, 1, 1, 0.75))
	_text(Look.TITLE, at + Vector2(-60, 70), Settings.key_name(&"ult").to_upper() + "!" if full else "%d%%" % int(run.hero.ult * 100.0), 26, Defs.YELLOW if full else Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 120)
	var leap_at := at + Vector2(-112, 16)
	var wait := clampf(run.hero.leap_wait / Hero.LEAP_COOLDOWN, 0.0, 1.0)
	draw_circle(leap_at + Vector2(3, 4), 36, Defs.INK)
	draw_circle(leap_at, 35, Defs.INK)
	draw_circle(leap_at, 32, Defs.CYAN if wait <= 0.0 else Color("3a3450"))
	draw_texture_rect(Defs.icon(&"leap"), Rect2(leap_at - Vector2(23, 23), Vector2(46, 46)), false, Color(1, 1, 1, 1.0 - wait * 0.7))
	_text(Look.TITLE, leap_at + Vector2(-50, 54), Settings.key_name(&"leap").to_upper(), 20, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 100)


func _boss_bar() -> void:
	var y := size.y - 58.0
	for f: Foe in run.swarm.bosses:
		var w := minf(size.x * 0.42, 720.0)
		var x := (size.x - w) * 0.5
		_bar(Rect2(x, y, w, 26), f.hp / f.max_hp, Defs.MAGENTA, Color("2b1f3a"))
		_text(Look.TITLE, Vector2(x + 6, y - 8), f.def.title.to_upper(), 30, Color.WHITE)
		y -= 74.0


func _caption() -> void:
	if caption_age > 5.2:
		return
	var enter := 1.0 - pow(1.0 - clampf(caption_age / 0.25, 0.0, 1.0), 3.0)
	var leave := smoothstep(4.8, 5.2, caption_age)
	var icon_room := 60.0 if caption_icon else 0.0
	var w := minf(Look.BODY.get_string_size(caption_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26).x + 56.0 + icon_room, size.x - 80.0)
	var r := Rect2((size.x - w) * 0.5 - (1.0 - enter) * 160.0, 126, w, 52)
	r.position.y -= leave * 200.0
	_slab(r, Defs.PAPER if caption_editor else Color("ffe27a"), 0.0)
	draw_string(Look.BODY, r.position + Vector2(0, 35), caption_text, HORIZONTAL_ALIGNMENT_CENTER, w - icon_room, 26, Defs.RED.darkened(0.1) if caption_editor else Defs.INK)
	if caption_icon:
		draw_texture_rect(caption_icon, Rect2(r.end.x - icon_room - 14.0, r.position.y - 6.0, 64, 64), false)


func _page_title() -> void:
	if title_age < 2.6:
		var enter := 1.0 - pow(1.0 - clampf(title_age / 0.3, 0.0, 1.0), 4.0)
		var leave := pow(clampf((title_age - 2.2) / 0.4, 0.0, 1.0), 2.0)
		var y := size.y * 0.33
		var x := (enter - 1.0) * size.x + leave * size.x * 1.2
		_slab(Rect2(x - 40, y - 74, size.x + 80, 128), Defs.RED, 0.0, 6.0)
		_text(Look.TITLE, Vector2(x, y - 22), "PAGE %d" % title_page, 38, Defs.YELLOW, HORIZONTAL_ALIGNMENT_CENTER, size.x)
		_text(Look.TITLE, Vector2(x, y + 38), title_text.to_upper(), 62, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, size.x, 14)
	if boss_age < 2.4:
		var pop := 1.0 + maxf(0.18 - boss_age, 0.0) * 5.0
		var fade := 1.0 - smoothstep(2.0, 2.4, boss_age)
		var px := int(84 * pop)
		var at := Vector2(0, size.y * 0.62)
		draw_string_outline(Look.TITLE, at, boss_name, HORIZONTAL_ALIGNMENT_CENTER, size.x, px, 22, Color(Defs.INK, fade))
		draw_string(Look.TITLE, at, boss_name, HORIZONTAL_ALIGNMENT_CENTER, size.x, px, Color(Defs.YELLOW, fade))
