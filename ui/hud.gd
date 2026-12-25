class_name Hud
extends CanvasLayer
## The overlay plus every screen that can interrupt a run.

var _run: Run
var _screen: Control

@onready var _canvas: HudCanvas = $Canvas


func setup(run: Run) -> void:
	_run = run
	_canvas.run = run


func tick(_delta: float) -> void:
	pass


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"pause") and _screen == null and _run:
		_run.pause_game()
		get_viewport().set_input_as_handled()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and Settings.now.pause_unfocused and _run and _screen == null and not _run.bot and not OS.has_feature("editor"):
		_run.pause_game()


func show_drop(icon: StringName, message: String) -> void:
	_canvas.drop_icon = Defs.icon(icon)
	_canvas.drop_message = message
	_canvas.drop_left = 3.5


## `icon` is drawn after the text, as the picture of what it talks about.
func caption(text: String, editor: bool = false, icon: Texture2D = null) -> void:
	_canvas.caption_text = text
	_canvas.caption_icon = icon
	_canvas.caption_editor = editor
	_canvas.caption_age = 0.0


func page_title(page: int, text: String) -> void:
	_canvas.title_page = page
	_canvas.title_text = text
	_canvas.title_age = 0.0


func boss_title(def: Defs.FoeDef) -> void:
	_canvas.boss_name = def.title.to_upper() + "!"
	_canvas.boss_age = 0.0


func hurt_flash() -> void:
	_canvas.hurt = 1.0


func _open(dim: float = 0.62, allow_hud_tips: bool = true) -> Control:
	_close()
	_canvas.tips_enabled = allow_hud_tips
	_screen = Control.new()
	_screen.theme = Look.theme()
	_screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_screen)
	var shade := ColorRect.new()
	shade.color = Color(Defs.INK, dim)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	if allow_hud_tips:
		shade.set_meta(&"_pass_hud_tips", true)
	_screen.add_child(shade)
	MouseCursor.aiming = false
	return _screen


func _close() -> void:
	if _screen:
		_screen.queue_free()
		_screen = null
		MouseCursor.aiming = true
	_canvas.tips_enabled = true


func _focus(b: Control) -> void:
	b.grab_focus.call_deferred(MenuMouse.active)


func _deal(cards: Array[Button]) -> void:
	for i: int in cards.size():
		var c := cards[i]
		c.modulate.a = 0.0
		var t := create_tween().set_parallel()
		t.tween_property(c, "modulate:a", 1.0, 0.12).set_delay(i * 0.07)


## Ignores input for a moment so a held key cannot press anything by accident, then focuses the first button.
func _unlock_soon(buttons: Array[Button]) -> void:
	for b: Button in buttons:
		b.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b.focus_mode = Control.FOCUS_NONE
	get_tree().create_timer(0.38, true, false, true).timeout.connect(func() -> void:
		for b: Button in buttons:
			if is_instance_valid(b):
				b.mouse_filter = Control.MOUSE_FILTER_STOP
				b.focus_mode = Control.FOCUS_ALL
		if is_instance_valid(buttons[0]):
			buttons[0].grab_focus(MenuMouse.active))


func _offer_card(o: Draft.Offer) -> CoverCard:
	var c := CoverCard.new()
	# Leaves room for a three-line blurb above the footer and its icon.
	c.art_part = 0.57
	c.masthead = o.tag()
	c.title = o.title()
	c.blurb = o.text()
	c.art = Defs.icon(o.icon())
	c.colour = o.colour()
	if o.kind == Draft.Kind.POWER or o.kind == Draft.Kind.GEAR:
		c.pips = Defs.MAX_LEVEL
		c.pips_full = o.level
	if o.kind == Draft.Kind.POWER:
		var def := Defs.powers[o.id]
		var has_pair := _run.hero.gear.has(def.pair)
		c.footnote = "Evolves with " + Defs.gear[def.pair].title
		c.footnote_icon = Defs.icon(def.pair)
		c.badge = Defs.icon(def.pair) if has_pair else null
		c.footer_tip = Tooltips.for_pair_footer(o, has_pair)
		if c.badge != null:
			c.badge_tip = Tooltips.for_pair_badge(o)
	elif o.kind == Draft.Kind.GEAR:
		var power := Defs.power_for_gear(o.id)
		if power != null:
			var has_pair := _run.hero.powers.has(power.id)
			c.footnote = "Evolves " + power.title
			c.footnote_icon = Defs.icon(power.id)
			c.badge = Defs.icon(power.id) if has_pair else null
			c.footer_tip = Tooltips.for_pair_footer(o, has_pair)
			if c.badge != null:
				c.badge_tip = Tooltips.for_pair_badge(o)
	return c


func show_draft(offers: Array[Draft.Offer], rerolls: int, pick: Callable, again: Callable) -> void:
	var root := _open()
	var v := Look.column(26)
	v.add_child(Look.label("LEVEL UP! PICK A COVER", 60, Defs.YELLOW, true, 16))
	var r := Look.row(34)
	var cards: Array[Button] = []
	for o: Draft.Offer in offers:
		var c := _offer_card(o)
		Look.wire(c, func() -> void:
			_close()
			pick.call(o))
		cards.append(c)
		r.add_child(c)
	v.add_child(r)
	var b := Look.button("Reroll (%d left)" % rerolls, func() -> void: again.call(), 260)
	b.disabled = rerolls <= 0
	var key := InputEventAction.new()
	key.action = &"reroll"
	b.shortcut = Shortcut.new()
	b.shortcut.events = [key]
	b.shortcut_in_tooltip = false
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(b)
	Look.centred(root, v)
	_deal(cards)
	_unlock_soon(cards + ([b] as Array[Button]))


## Everything in a comic stash or fan mail is already the hero's, so the covers only show it and one button claims the lot.
func show_box(offers: Array[Draft.Offer], done: Callable, fan_mail: bool = false) -> void:
	var root := _open(0.7)
	var evolved := offers[0].kind == Draft.Kind.EVOLVE
	Sfx.play(&"evolve" if evolved else &"longbox_open")
	var heading := "FAN MAIL!" if fan_mail else "COMIC STASH!"
	if evolved:
		heading = "A POWER HAS EVOLVED!"
	var v := Look.column(26)
	v.add_child(Look.label(heading, 66, Defs.YELLOW, true, 16))
	var r := Look.row(16)
	var cards: Array[Button] = []
	for o: Draft.Offer in offers:
		var c := _offer_card(o)
		c.disabled = true
		c.mouse_filter = Control.MOUSE_FILTER_PASS
		c.focus_mode = Control.FOCUS_NONE
		cards.append(c)
		r.add_child(c)
	v.add_child(r)
	var claim := Look.button("Claim all" if offers.size() > 1 else "Claim", func() -> void:
		_close()
		done.call(), 320)
	claim.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(claim)
	Look.centred(root, v)
	_deal(cards)
	_unlock_soon([claim])


func show_notes(page: int, notes: Array[Defs.NoteDef], pick: Callable) -> void:
	var root := _open(0.75)
	Sfx.play(&"page_turn", -4.0)
	var v := Look.column(20)
	v.add_child(Look.label("EDITOR'S NOTES", 62, Defs.RED, true, 16))
	v.add_child(Look.label("\"Page %d needs changes. Pick one.\"" % page, 28, Defs.PAPER, false, 6))
	var r := Look.row(60)
	var cards: Array[Button] = []
	for n: Defs.NoteDef in notes:
		var c := CoverCard.new()
		c.custom_minimum_size = Vector2(350, 480)
		c.art_part = 0.55
		c.masthead = "PAGE %d" % page
		c.title = n.title
		c.blurb = n.boon
		c.catch_text = n.catch_text
		c.art = Defs.icon(n.id)
		c.badge = Defs.icon(&"coin") if n.coin != 1.0 else null
		if c.badge != null:
			c.badge_tip = Tooltips.Tip.new("Double Royalties", "BONUS", "Earn double royalties on this page.", "", Defs.YELLOW, Defs.icon(&"coin"), "note_royalties")
		c.colour = Defs.BLUE
		Look.wire(c, func() -> void:
			_close()
			pick.call(n))
		cards.append(c)
		r.add_child(c)
	v.add_child(r)
	Look.centred(root, v)
	_deal(cards)
	_unlock_soon(cards)


func show_pause(resume: Callable, quit: Callable) -> void:
	var root := _open()
	var p := PanelContainer.new()
	var v := Look.column(14)
	v.add_child(Look.label("TO BE CONTINUED...", 54, Defs.RED))
	v.add_child(SettingsPanel.new())
	var go := func() -> void:
		_close()
		resume.call()
	var b := Look.button("Back to the action", go, 520)
	v.add_child(b)
	v.add_child(Look.button("End this issue", func() -> void:
		_close()
		quit.call(), 520))
	p.add_child(v)
	var panels := Look.row(28)
	panels.add_child(p)
	if not _run.hero.pins.is_empty():
		var card := PanelContainer.new()
		card.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var list := Look.column()
		list.add_child(Look.label("Pins this issue", 38, Defs.MAGENTA))
		for kind: Pickups.Kind in _run.hero.pins:
			var row := Look.row(8)
			row.add_child(Look.picture(Pickups.ICONS[kind], 44))
			row.add_child(Look.label(_run.hero.pin_description(kind), 24, Defs.INK, false))
			list.add_child(row)
		card.add_child(list)
		panels.add_child(card)
	Look.centred(root, panels)
	_focus(b)
	var back := EscapeListener.new()
	back.action = go
	root.add_child(back)


func show_results(pay: int, news: Array[String]) -> void:
	var root := _open(0.0, false)
	var hero := _run.hero
	root.add_child(Look.dots(Defs.YELLOW if _run.won else Color("8a86a0"), Defs.ORANGE if _run.won else Color("5a5672"), Vector2(0.75, 0.6), 20.0, 1.2, 0.5))
	var art := TextureRect.new()
	art.texture = load("res://assets/portraits/%s.png" % (hero.def.id if _run.won else &"editor")) as Texture2D
	art.set_anchors_preset(Control.PRESET_RIGHT_WIDE)
	art.anchor_left = 0.46
	# Capes run off the left of a portrait. Turned round, they run off the screen instead.
	art.flip_h = _run.won
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	root.add_child(art)
	var p := PanelContainer.new()
	p.custom_minimum_size.x = 640
	var v := Look.column(9)
	v.add_child(Look.label("ISSUE SAVED!" if _run.won else "CANCELLED!", 88, Defs.RED))
	v.add_child(Look.label("The Editor is out of a job." if _run.won else "%s made it to page %d of %d." % [hero.def.title, _run.page, Defs.PAGES], 26, Defs.INK, false))
	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 26)
	grid.add_theme_constant_override("v_separation", 4)
	grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var minutes := int(_run.time) / 60
	var facts: Array[String] = [
		"Time", "%d:%02d" % [minutes, int(_run.time) % 60], "Level", str(hero.level),
		"Villains", str(_run.swarm.kills), "Rescued", str(_run.crisis.rescued),
		"Damage", str(int(_run.damage_dealt)), "Plates", "%d of 4" % hero.plates.size(),
	]
	for i: int in facts.size():
		var l := Look.label(facts[i], 26, Defs.INK if i % 2 == 0 else Defs.BLUE, i % 2 == 1)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		grid.add_child(l)
	v.add_child(grid)
	var kit := Look.row(6)
	for id: StringName in hero.powers:
		var pic := Look.picture(Defs.powers[id].evo_id if hero.powers[id] > Defs.MAX_LEVEL else id, 48)
		Tooltips.attach(pic, Tooltips.for_power(id, hero.powers[id], hero.gear.has(Defs.powers[id].pair)))
		kit.add_child(pic)
	for id: StringName in hero.gear:
		var pic := Look.picture(id, 48)
		var power := Defs.power_for_gear(id)
		var has_pair := power != null and hero.powers.has(power.id)
		Tooltips.attach(pic, Tooltips.for_gear(id, hero.gear[id], has_pair))
		kit.add_child(pic)
	v.add_child(kit)
	v.add_child(Look.royalties("+%d ROYALTIES" % pay, 46, Defs.ORANGE.darkened(0.12)))
	for line: String in news:
		v.add_child(Look.label(line, 24, Defs.MAGENTA.darkened(0.15), false))
	var again := Look.button("Next issue", func() -> void: _leave("res://run/run.tscn"), 520)
	v.add_child(again)
	var shop := Look.button("Back to the comic shop", func() -> void:
		Title.opens_shop = true
		_leave("res://ui/title.tscn"), 520)
	v.add_child(shop)
	p.add_child(v)
	var c := CenterContainer.new()
	c.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	c.anchor_right = 0.52
	root.add_child(c)
	c.add_child(p)
	_unlock_soon([again, shop])


func _leave(scene: String) -> void:
	get_tree().paused = false
	get_tree().change_scene_to_file(scene)


## The hero's portrait slams across the screen before an ultimate.
func cut_in(done: Callable) -> void:
	var root := _open(0.25, false)
	# Nothing to click here, and it is over in a moment.
	MouseCursor.aiming = true
	var hero := _run.hero.def
	var band := Control.new()
	band.set_anchors_preset(Control.PRESET_FULL_RECT)
	band.clip_contents = true
	band.anchor_top = 0.24
	band.anchor_bottom = 0.76
	root.add_child(band)
	band.add_child(Look.dots(hero.colour.lightened(0.35), hero.colour, Vector2(0.2, 0.5), 18.0, 1.3, 0.55))
	var art := TextureRect.new()
	art.texture = load("res://assets/portraits/%s.png" % hero.id) as Texture2D
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.size = Vector2(900, 900)
	band.add_child(art)
	var text := Look.row(20)
	text.add_child(Look.picture(hero.ult_icon(), 160))
	text.add_child(Look.label(hero.ult_title, 120, Defs.YELLOW, true, 30))
	text.rotation = -0.06
	band.add_child(text)
	var frame := ReferenceRect.new()
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	frame.border_color = Defs.INK
	frame.border_width = 10.0
	frame.editor_only = false
	band.add_child(frame)
	var w := get_viewport().get_visible_rect().size
	art.position = Vector2(-900, -210)
	text.position = Vector2(w.x, w.y * 0.26 - 80)
	Sfx.play(&"boss_intro", -4.0, 1.25)
	var t := create_tween().set_parallel()
	t.tween_property(art, "position:x", w.x * 0.05, 0.16).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_EXPO)
	# The longest names start further left so they end on the screen.
	var text_x := minf(w.x * 0.44, w.x - text.get_combined_minimum_size().x - 40.0)
	t.tween_property(text, "position:x", text_x, 0.2).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BACK)
	t.chain().tween_property(art, "position:x", w.x * 0.09, 0.5)
	t.chain().tween_callback(func() -> void:
		_close()
		done.call())
