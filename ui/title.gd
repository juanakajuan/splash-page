class_name Title
extends Control
## Title screen, hero select, the comic shop and settings.

## Set before coming here to start in the comic shop instead of the main menu.
static var opens_shop := false

@onready var _main: VBoxContainer = %MainMenu
@onready var _page: Control = %Page
@onready var _logo: Control = %Logo


func _ready() -> void:
	theme = Look.theme()
	RenderingServer.global_shader_parameter_set(&"plates", Vector4.ONE)
	Sfx.music(&"menu")
	var play := Look.button("Start a new issue", show_heroes, 420)
	_main.add_child(play)
	_main.add_child(Look.button("Comic shop", show_shop, 420))
	_main.add_child(Look.button("How to play", show_help, 420))
	_main.add_child(Look.button("Settings", show_settings, 420))
	_main.add_child(Look.button("Quit", get_tree().quit, 420))
	if Save.best_page > 0:
		var best := "Best: page %d of %d, %d villains" % [Save.best_page, Defs.PAGES, Save.best_kills]
		_main.add_child(Look.label(best + (", %d %s saved" % [Save.wins, "issue" if Save.wins == 1 else "issues"] if Save.wins > 0 else ""), 20, Defs.PAPER, false, 6))
	if opens_shop:
		opens_shop = false
		show_shop()
	else:
		play.grab_focus.call_deferred(MenuMouse.active)
	# Lets an exported build be soak-tested: ./splash-page.x86_64 --headless -- --bot
	if OS.get_cmdline_user_args().has("--bot"):
		get_tree().change_scene_to_file.call_deferred("res://run/run.tscn")


func _process(_delta: float) -> void:
	var t := Time.get_ticks_msec() * 0.001
	_logo.rotation = sin(t * 1.3) * 0.008
	_logo.scale = Vector2.ONE * (1.0 + sin(t * 2.1) * 0.008)


func _back() -> void:
	for c: Node in _page.get_children():
		c.queue_free()
	_page.visible = false
	_main.visible = true
	_logo.visible = true
	(_main.get_child(0) as Control).grab_focus(MenuMouse.active)


## `back` is what Escape does; it should match the screen's own Back button.
func _open(base: Color, ink: Color, back: Callable = _back) -> VBoxContainer:
	for c: Node in _page.get_children():
		_page.remove_child(c)
		c.queue_free()
	_page.visible = true
	_main.visible = false
	_logo.visible = false
	_page.add_child(Look.dots(base, ink, Vector2(1.0, 1.0), 18.0, 1.1, 0.25))
	var v := Look.column(18)
	Look.centred(_page, v)
	var esc := EscapeListener.new()
	esc.action = back
	_page.add_child(esc)
	return v


func show_heroes(focus_id: StringName = Save.hero_id) -> void:
	var v := _open(Color("8fd6ea"), Defs.CYAN)
	v.add_child(Look.label("WHO'S ON THE COVER?", 66, Defs.PAPER, true, 16))
	var r := Look.row(26)
	var first: CoverCard = null
	for id: StringName in Defs.heroes:
		var def := Defs.heroes[id]
		var open: bool = Save.unlocked.get(id, false)
		var c := CoverCard.new()
		c.custom_minimum_size = Vector2(340, 590)
		c.art_part = 0.6
		c.masthead = "FEATURING" if open else "COMING SOON"
		c.title = def.title if open else "???"
		c.blurb = def.tagline + "\n" + def.trait_text if open else "To unlock: " + def.unlock_text
		c.colour = def.colour if open else Color("77727f")
		c.art = load("res://assets/portraits/%s.png" % id) as Texture2D if open else Defs.icon(&"lock")
		c.badge = Defs.icon(def.power) if open else null
		c.footnote = Defs.powers[def.power].title + "  /  " + def.ult_title if open else ""
		c.footnote_icon = Defs.icon(def.ult_icon()) if open else null
		c.disabled = not open
		c.focus_mode = Control.FOCUS_ALL if open else Control.FOCUS_NONE
		if open:
			c.badge_tip = Tooltips.for_power(def.power, 1, false, false)
			c.footer_tip = Tooltips.for_ultimate(def)
			Look.wire(c, _play_as.bind(id))
			if first == null or id == focus_id:
				first = c
		var stack := Look.column(24)
		stack.add_child(c)
		var watch := Look.button("Watch ultimate" if open else "???", show_ultimate.bind(id), 300)
		watch.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		watch.disabled = not open
		if open:
			watch.icon = Defs.icon(def.ult_icon())
			watch.add_theme_constant_override("icon_max_width", 40)
			Tooltips.attach(watch, Tooltips.for_ultimate(def))
		watch.focus_mode = Control.FOCUS_ALL if open else Control.FOCUS_NONE
		stack.add_child(watch)
		r.add_child(stack)
	v.add_child(r)
	var bottom := Look.row(20)
	if Save.top_printing > 1:
		var print_button := Look.button("", func() -> void: pass, 420)
		print_button.icon = Defs.icon(&"coin")
		print_button.add_theme_constant_override("icon_max_width", 36)
		var refresh := func() -> void:
			print_button.text = "Printing %d  (+%d%% royalties)" % [Save.printing, (Save.printing - 1) * 25]
		refresh.call()
		print_button.pressed.connect(func() -> void:
			Save.printing = Save.printing % Save.top_printing + 1
			refresh.call())
		bottom.add_child(print_button)
	bottom.add_child(Look.button("Back", _back, 200))
	v.add_child(bottom)
	first.grab_focus.call_deferred(MenuMouse.active)


func _play_as(id: StringName) -> void:
	Save.hero_id = id
	Save.seen_intro = true
	Save.store()
	get_tree().change_scene_to_file("res://run/run.tscn")


## A looping clip of the hero's ultimate and what it does. tests/record_ults.sh records the clips.
func show_ultimate(id: StringName) -> void:
	var def := Defs.heroes[id]
	var back := show_heroes.bind(id)
	var v := _open(def.colour.lightened(0.45), def.colour, back)
	var heading := Look.row(18)
	heading.add_child(Look.picture(def.ult_icon(), 104))
	heading.add_child(Look.label(def.ult_title, 66, Defs.YELLOW, true, 16))
	v.add_child(heading)
	var frame := PanelContainer.new()
	frame.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var inner := Look.column(12)
	var clip := VideoStreamPlayer.new()
	clip.stream = load("res://assets/clips/%s.ogv" % id) as VideoStream
	clip.expand = true
	clip.loop = true
	clip.autoplay = true
	clip.bus = &"SFX"
	clip.custom_minimum_size = Vector2(912, 513)
	inner.add_child(clip)
	var words := Look.label(def.ult_blurb, 26, Defs.INK, false)
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	inner.add_child(words)
	inner.add_child(Look.label("Beat villains and rescue civilians to charge it, then press %s, or X on a gamepad" % Settings.key_name(&"ult").to_upper(), 24, Defs.BLUE))
	frame.add_child(inner)
	v.add_child(frame)
	var bottom := Look.row(20)
	var play := Look.button("Play as " + def.title, _play_as.bind(id), 420)
	bottom.add_child(play)
	bottom.add_child(Look.button("Back", back, 200))
	v.add_child(bottom)
	play.grab_focus.call_deferred(MenuMouse.active)


func show_shop(focus_id: StringName = &"training") -> void:
	var v := _open(Color("ffd98a"), Defs.ORANGE)
	v.add_child(Look.label("THE COMIC SHOP", 66, Defs.PAPER, true, 16))
	var purse := PanelContainer.new()
	purse.add_theme_stylebox_override("panel", Look.box(Defs.PAPER, 4, 5))
	purse.add_child(Look.royalties("%d ROYALTIES" % Save.coins, 36))
	var top := Look.row(28)
	top.add_child(purse)
	top.add_child(Look.label("Grab coins and finish pages to earn royalties.\nUpgrades last forever.", 24, Defs.INK, false))
	v.add_child(top)
	var grid := GridContainer.new()
	grid.columns = 5
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 22)
	for id: StringName in Defs.shop:
		var def := Defs.shop[id]
		var c := CoverCard.new()
		c.custom_minimum_size = Vector2(250, 290)
		var full := Save.rank(id) >= def.ranks
		c.masthead = "SOLD OUT" if full else "%d" % Save.price(def)
		c.masthead_icon = null if full else Defs.icon(&"coin")
		c.title = def.title
		c.blurb = def.blurb
		c.art = Defs.icon(id)
		c.pips = def.ranks
		c.pips_full = Save.rank(id)
		c.colour = Color("77727f") if full else Defs.BLUE
		if not full:
			c.masthead_colour = Defs.INK if Save.coins >= Save.price(def) else Defs.RED
		Look.wire(c, func() -> void:
			if Save.buy(def):
				Sfx.play(&"buy")
				show_shop(id))
		grid.add_child(c)
		if id == focus_id:
			c.grab_focus.call_deferred(MenuMouse.active)
	v.add_child(grid)
	var r := Look.row(20)
	r.add_child(Look.button("Refund everything", func() -> void:
		Save.refund()
		show_shop(), 340))
	r.add_child(Look.button("Back", _back, 200))
	v.add_child(r)


func show_settings() -> void:
	var v := _open(Color("b8a5dd"), Defs.PURPLE)
	var p := PanelContainer.new()
	var inner := Look.column(16)
	inner.add_child(Look.label("SETTINGS", 60, Defs.RED))
	inner.add_child(SettingsPanel.new())
	var b := Look.button("Back", _back, 520)
	inner.add_child(b)
	p.add_child(inner)
	v.add_child(p)
	b.grab_focus.call_deferred(MenuMouse.active)


func show_help() -> void:
	var v := _open(Color("f3a5c4"), Defs.MAGENTA)
	var p := PanelContainer.new()
	var inner := Look.column(10)
	inner.add_child(Look.label("HOW TO PLAY", 60, Defs.RED))
	inner.add_child(Look.label("The Editor is cancelling your comic. Survive all eight pages and beat him.", 26, Defs.INK, false))
	var tips := GridContainer.new()
	tips.columns = 2
	tips.add_theme_constant_override("h_separation", 34)
	tips.add_theme_constant_override("v_separation", 14)
	tips.add_child(_tip(&"civilian", "Splash page", "The whole city is open. Rescue civilians, find comic stashes and colour plates."))
	tips.add_child(_tip(&"tectonic", "Tight panel", "The page is cut to one small panel. Outside it you are erased."))
	tips.add_child(_tip(&"punch", "Powers", "They fire by themselves, but only where you aim. Collect comic scraps to level up."))
	tips.add_child(_tip(&"longbox", "Comic stashes", "You keep every upgrade inside. A level 5 power evolves in one if you carry its matching gear."))
	tips.add_child(_tip(&"villains", "Editor's Notes", "They change the next page. Each one has a catch."))
	tips.add_child(_tip(&"ult", "Ultimate", "Fills up as you fight. Let it go when the page gets crowded."))
	inner.add_child(tips)
	inner.add_child(Look.label(_keys(), 26, Defs.BLUE))
	var b := Look.button("Back", _back, 300)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	inner.add_child(b)
	p.add_child(inner)
	v.add_child(p)
	b.grab_focus.call_deferred(MenuMouse.active)


func _keys() -> String:
	return "MOVE  %s / left stick    AIM  Mouse / right stick    LEAP  %s / A    ULTIMATE  %s / X    PAUSE  %s / Start" % [
		Settings.steer_names(), Settings.key_name(&"leap"), Settings.key_name(&"ult"), Settings.key_name(&"pause")]


func _tip(icon: StringName, heading: String, text: String) -> HBoxContainer:
	var r := Look.row(16)
	r.add_child(Look.picture(icon, 96))
	var words := Look.column(0)
	var head := Look.label(heading.to_upper(), 32, Defs.BLUE)
	var body := Look.label(text, 22, Defs.INK, false)
	for l: Label in [head, body] as Array[Label]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		words.add_child(l)
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.custom_minimum_size.x = 430
	r.add_child(words)
	return r
