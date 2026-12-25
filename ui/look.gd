class_name Look
extends RefCounted
## Shared comic styling for every menu.

const TITLE := preload("res://assets/fonts/Bangers-Regular.ttf")
const BODY := preload("res://assets/fonts/ComicNeue-Bold.ttf")
const DOTS := preload("res://shaders/ui_dots.gdshader")


static func box(fill: Color, border: int = 4, shadow: int = 6, skew: float = 0.0, pad: int = 14) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = Defs.INK
	s.set_border_width_all(border)
	s.shadow_color = Defs.INK
	s.shadow_size = 1 if shadow > 0 else 0
	s.shadow_offset = Vector2(shadow, shadow)
	s.skew = Vector2(skew, 0)
	s.content_margin_left = pad + 6
	s.content_margin_right = pad + 6
	s.content_margin_top = pad * 0.6
	s.content_margin_bottom = pad * 0.6
	return s


static func theme() -> Theme:
	var t := Theme.new()
	t.default_font = BODY
	t.default_font_size = 22
	t.set_color("font_color", "Label", Defs.INK)
	t.set_font("font", "Button", TITLE)
	t.set_font_size("font_size", "Button", 30)
	t.set_stylebox("normal", "Button", box(Defs.PAPER, 4, 5, 0.12))
	t.set_stylebox("hover", "Button", box(Defs.YELLOW, 4, 7, 0.12))
	t.set_stylebox("focus", "Button", box(Defs.YELLOW, 5, 7, 0.12))
	t.set_stylebox("pressed", "Button", box(Defs.ORANGE, 4, 2, 0.12))
	t.set_stylebox("disabled", "Button", box(Color("b9b2a6"), 4, 3, 0.12))
	for state: String in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"] as Array[String]:
		t.set_color(state, "Button", Defs.INK)
	t.set_color("font_disabled_color", "Button", Color("5d5866"))
	t.set_stylebox("panel", "PanelContainer", box(Defs.PAPER, 5, 8, 0.0, 22))
	var track := box(Color("8d8794"), 3, 0, 0.0, 0)
	track.content_margin_top = 8
	track.content_margin_bottom = 8
	t.set_stylebox("slider", "HSlider", track)
	var fill := box(Defs.CYAN, 3, 0, 0.0, 0)
	fill.content_margin_top = 8
	fill.content_margin_bottom = 8
	t.set_stylebox("grabber_area", "HSlider", fill)
	var fill_hot := fill.duplicate() as StyleBoxFlat
	fill_hot.bg_color = Defs.YELLOW
	t.set_stylebox("grabber_area_highlight", "HSlider", fill_hot)
	# Drawn as a vector at four times its size, so the handle stays sharp on a 4K screen.
	var knob := Image.new()
	knob.load_svg_from_string("<svg xmlns='http://www.w3.org/2000/svg' width='24' height='34'><rect x='2' y='2' width='20' height='30' rx='3' fill='#%s' stroke='#%s' stroke-width='4'/></svg>" % [Defs.YELLOW.to_html(false), Defs.INK.to_html(false)], 4.0)
	knob.generate_mipmaps()
	var handle := ImageTexture.create_from_image(knob)
	handle.set_size_override(Vector2i(24, 34))
	for state: String in ["grabber", "grabber_highlight", "grabber_disabled"] as Array[String]:
		t.set_icon(state, "HSlider", handle)
	return t


static func label(text: String, size: int, colour: Color = Defs.INK, title: bool = true, outline: int = 0) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", TITLE if title else BODY)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", colour)
	if outline > 0:
		l.add_theme_constant_override("outline_size", outline)
		l.add_theme_color_override("font_outline_color", Defs.INK)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l


## An amount of royalties beside the coin the hero picks up during a run, so the number always reads as money.
static func royalties(text: String, size: int, colour: Color = Defs.INK) -> HBoxContainer:
	var r := row(roundi(size * 0.25))
	var coin := TextureRect.new()
	coin.texture = Defs.icon(&"coin")
	coin.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	coin.custom_minimum_size = Vector2.ONE * size * 1.15
	coin.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	r.add_child(coin)
	r.add_child(label(text, size, colour))
	return r


static func button(text: String, action: Callable, width: float = 0.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(width, 52)
	wire(b, action)
	return b


static func wire(b: Button, action: Callable) -> void:
	b.focus_entered.connect(func() -> void: Sfx.play(&"ui_move", -10.0))
	b.mouse_entered.connect(func() -> void:
		if not b.disabled:
			b.grab_focus())
	b.pressed.connect(func() -> void:
		Sfx.play(&"ui_select", -6.0)
		action.call())


static func dots(base: Color, ink: Color, heavy: Vector2, pitch: float = 14.0, amount: float = 1.0, rays: float = 0.0) -> ColorRect:
	var r := ColorRect.new()
	var m := ShaderMaterial.new()
	m.shader = DOTS
	m.set_shader_parameter(&"base", base)
	m.set_shader_parameter(&"ink", ink)
	m.set_shader_parameter(&"heavy", heavy)
	m.set_shader_parameter(&"pitch", pitch)
	m.set_shader_parameter(&"amount", amount)
	m.set_shader_parameter(&"rays", rays)
	r.material = m
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	return r


static func column(gap: int = 12) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", gap)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	return v


static func row(gap: int = 16) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", gap)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	return h


static func centred(root: Control, child: Control) -> void:
	var c := CenterContainer.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(c)
	c.add_child(child)


## The sound, screen and accessibility options, used by both the title and the pause menu.
static func settings() -> VBoxContainer:
	var v := column(10)
	v.custom_minimum_size.x = 520
	v.add_child(_slider("Music", Save.music_volume, func(x: float) -> void:
		Save.music_volume = x
		Sfx.apply_volume()))
	v.add_child(_slider("Sound effects", Save.sfx_volume, func(x: float) -> void:
		Save.sfx_volume = x
		Sfx.apply_volume()
		Sfx.play(&"coin", -4.0, 1.0, 120)))
	v.add_child(_slider("Screen shake", Save.shake, func(x: float) -> void: Save.shake = x))
	var r := row()
	var numbers := button("", func() -> void: pass, 290)
	numbers.text = "Damage numbers: " + ("On" if Save.numbers else "Off")
	numbers.pressed.connect(func() -> void:
		Save.numbers = not Save.numbers
		numbers.text = "Damage numbers: " + ("On" if Save.numbers else "Off"))
	var full := button("", func() -> void: pass, 214)
	full.text = "Fullscreen: " + ("On" if Save.fullscreen else "Off")
	full.pressed.connect(func() -> void:
		Save.fullscreen = not Save.fullscreen
		Save.apply_window()
		full.text = "Fullscreen: " + ("On" if Save.fullscreen else "Off"))
	r.add_child(numbers)
	r.add_child(full)
	v.add_child(r)
	return v


static func _slider(text: String, value: float, changed: Callable) -> HBoxContainer:
	var r := row(20)
	var l := label(text, 24, Defs.INK, false)
	l.custom_minimum_size.x = 170
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	var s := HSlider.new()
	s.min_value = 0.0
	s.max_value = 1.0
	s.step = 0.05
	s.value = value
	s.custom_minimum_size = Vector2(320, 34)
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.value_changed.connect(changed)
	r.add_child(l)
	r.add_child(s)
	return r
