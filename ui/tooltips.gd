extends CanvasLayer
## Comic-styled hover tooltips for icons and abilities that need explanation.

const DWELL_MENU := 0.10
const DWELL_COMBAT := 0.22
const FADE_TIME := 0.08
const OFFSET := Vector2(22.0, 24.0)
const FLIP_GAP := 18.0
const MARGIN := 14.0
const MAX_WIDTH := 310.0


class Tip:
	extends RefCounted
	var key: String
	var title: String
	var subtitle: String
	var body: String
	var detail: String
	var colour: Color = Defs.YELLOW
	var icon: Texture2D

	func _init(
		p_title: String = "",
		p_subtitle: String = "",
		p_body: String = "",
		p_detail: String = "",
		p_colour: Color = Defs.YELLOW,
		p_icon: Texture2D = null,
		p_key: String = ""
	) -> void:
		title = p_title
		subtitle = p_subtitle
		body = p_body
		detail = p_detail
		colour = p_colour
		icon = p_icon
		key = p_key if p_key != "" else p_title


var _canvas: HudCanvas
var _mouse_outside := false
var _has_mouse := false
var _mouse_pos := Vector2.ZERO
var _hover_key := ""
var _dwell := 0.0
var _fade := 0.0
var _current: Tip

var _panel: PanelContainer
var _strip: ColorRect
var _icon: TextureRect
var _title: Label
var _subtitle: Label
var _body: Label
var _detail: Label


func _init() -> void:
	layer = 90
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	_build_ui()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_MOUSE_EXIT:
		_mouse_outside = true
		_hide()
	elif what == NOTIFICATION_WM_MOUSE_ENTER:
		_mouse_outside = false


func _input(event: InputEvent) -> void:
	if event is InputEventMouse:
		_mouse_pos = (event as InputEventMouse).position
		_has_mouse = true
		_mouse_outside = false


func _process(delta: float) -> void:
	if _mouse_outside or not _has_mouse or (not MenuMouse.active and not MouseCursor.aiming):
		_hide()
		return
	var mouse_pos := _mouse_pos
	var tip := _resolve(mouse_pos)
	if tip == null:
		_hide()
		return
	var key := tip.key if tip.key != "" else tip.title
	if key != _hover_key:
		_hover_key = key
		_dwell = 0.0
		_fade = 0.0
		_current = null
		_panel.visible = false
	_dwell += delta
	var delay := DWELL_COMBAT if MouseCursor.aiming else DWELL_MENU
	if _dwell < delay:
		return
	if _current == null or _changed(_current, tip):
		_apply(tip)
		_current = tip
	if not _panel.visible:
		_panel.visible = true
		_fade = 0.0
	_fade = minf(_fade + delta / FADE_TIME, 1.0)
	_panel.modulate.a = _fade
	_position_panel(mouse_pos)


func attach(control: Control, tip: Tip) -> void:
	if tip == null:
		control.remove_meta(&"_tip")
		return
	if control.mouse_filter == Control.MOUSE_FILTER_IGNORE:
		control.mouse_filter = Control.MOUSE_FILTER_PASS
	control.set_meta(&"_tip", tip)


func set_canvas(canvas: HudCanvas) -> void:
	_canvas = canvas


func clear_canvas(canvas: HudCanvas) -> void:
	if _canvas == canvas:
		_canvas = null


func current_tip() -> Tip:
	return _current


func is_showing() -> bool:
	return _panel != null and _panel.visible


static func for_power(id: StringName, level: int, has_pair: bool = false, show_level: bool = true) -> Tip:
	var def := Defs.powers[id]
	if level > Defs.MAX_LEVEL:
		return Tip.new(def.evo_title, "EVOLVED POWER", def.evo_blurb, "", Defs.MAGENTA, Defs.icon(def.evo_id), "power:" + String(id))
	var gear_def := Defs.gear[def.pair]
	var subtitle := "POWER  •  LEVEL %d OF %d" % [level, Defs.MAX_LEVEL] if show_level else "STARTING POWER"
	var detail := "Evolves with %s%s" % [gear_def.title, " (owned)" if has_pair else ""]
	return Tip.new(def.title, subtitle, def.blurb, detail, Defs.RED, Defs.icon(id), "power:" + String(id))


static func for_gear(id: StringName, level: int, has_pair: bool = false, show_level: bool = true, owned: Dictionary[StringName, int] = {}) -> Tip:
	var def := Defs.gear[id]
	var power := Defs.power_for_gear(id, owned)
	var subtitle := "GEAR  •  LEVEL %d OF %d" % [level, Defs.MAX_LEVEL] if show_level else "GEAR"
	var detail := "Evolves %s%s" % [power.title, " (owned)" if has_pair else ""] if power != null else ""
	return Tip.new(def.title, subtitle, def.blurb, detail, Defs.BLUE, Defs.icon(id), "gear:" + String(id))


static func for_ultimate(hero: Defs.HeroDef, charge: float = -1.0) -> Tip:
	var bind := Settings.key_name(&"ult").to_upper()
	var subtitle := "ULTIMATE  •  %s" % bind
	var detail := ""
	if charge >= 1.0:
		subtitle = "ULTIMATE  •  READY (%s)" % bind
	elif charge >= 0.0:
		subtitle = "ULTIMATE  •  %d%% CHARGED" % int(charge * 100.0)
		detail = "Beat villains and rescue civilians to charge."
	return Tip.new(hero.ult_title, subtitle, hero.ult_blurb, detail, Defs.YELLOW, Defs.icon(hero.ult_icon()), "ult:" + String(hero.id))


static func for_leap(wait: float = 0.0, hero: Defs.HeroDef = null) -> Tip:
	var bind := Settings.key_name(&"leap").to_upper()
	var subtitle := "READY  •  %s" % bind if wait <= 0.0 else "RECHARGING  •  %.1fs" % wait
	if hero != null and hero.dash_power != &"":
		var power := Defs.powers[hero.dash_power]
		return Tip.new(power.title, subtitle, power.blurb, "", Defs.CYAN, Defs.icon(hero.dash_power), "leap")
	return Tip.new("Leap", subtitle, "Dash over trouble and slam villains where you land. Briefly untouchable.", "", Defs.CYAN, Defs.icon(&"leap"), "leap")


static func for_plate(id: StringName, collected: bool) -> Tip:
	var plate := Defs.plates[id]
	var subtitle := "COLOUR PLATE  •  COLLECTED" if collected else "COLOUR PLATE  •  NOT FOUND"
	var detail := "" if collected else "Find it out in the city during splash pages."
	return Tip.new(plate.title, subtitle, plate.blurb, detail, plate.colour, Defs.icon(id), "plate:" + String(id))


static func for_pair_badge(offer: Draft.Offer, owned: Dictionary[StringName, int] = {}) -> Tip:
	if offer.kind == Draft.Kind.POWER:
		var power := Defs.powers[offer.id]
		var gear := Defs.gear[power.pair]
		var body := "You carry %s. Reach level %d with %s and open a comic stash to evolve it into %s." % [
			gear.title, Defs.MAX_LEVEL, power.title, power.evo_title]
		return Tip.new(gear.title, "EVOLUTION PAIR OWNED", body, gear.blurb, Defs.YELLOW, Defs.icon(power.pair), "pair_badge:" + String(offer.id))
	var power := Defs.power_for_gear(offer.id, owned)
	if power == null:
		return null
	var gear := Defs.gear[offer.id]
	var body := "You carry %s. Take it to level %d with %s and open a comic stash to evolve it into %s." % [
		power.title, Defs.MAX_LEVEL, gear.title, power.evo_title]
	return Tip.new(power.title, "EVOLUTION PAIR OWNED", body, power.blurb, Defs.YELLOW, Defs.icon(power.id), "pair_badge:" + String(offer.id))


static func for_pair_footer(offer: Draft.Offer, owned_pair: bool, owned: Dictionary[StringName, int] = {}) -> Tip:
	if offer.kind == Draft.Kind.POWER:
		var power := Defs.powers[offer.id]
		var gear := Defs.gear[power.pair]
		var detail := "%s%s: %s" % [gear.title, " (owned)" if owned_pair else "", gear.blurb]
		return Tip.new(power.evo_title, "EVOLUTION  •  NEEDS %s" % gear.title.to_upper(), power.evo_blurb, detail, Defs.MAGENTA, Defs.icon(power.evo_id), "pair_footer:" + String(offer.id))
	var power := Defs.power_for_gear(offer.id, owned)
	if power == null:
		return null
	var detail := "%s%s: %s" % [power.title, " (owned)" if owned_pair else "", power.blurb]
	return Tip.new(power.evo_title, "EVOLVES %s" % power.title.to_upper(), power.evo_blurb, detail, Defs.MAGENTA, Defs.icon(power.evo_id), "pair_footer:" + String(offer.id))


func _build_ui() -> void:
	_panel = PanelContainer.new()
	_panel.visible = false
	_panel.add_theme_stylebox_override("panel", Look.box(Defs.PAPER, 4, 6, 0.0, 12))
	add_child(_panel)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 6)
	_panel.add_child(root)

	var band := VBoxContainer.new()
	band.add_theme_constant_override("separation", 0)
	_strip = ColorRect.new()
	_strip.custom_minimum_size = Vector2(0, 6)
	band.add_child(_strip)
	var rule := ColorRect.new()
	rule.color = Defs.INK
	rule.custom_minimum_size = Vector2(0, 2)
	band.add_child(rule)
	root.add_child(band)

	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 10)
	header.alignment = BoxContainer.ALIGNMENT_BEGIN
	_icon = TextureRect.new()
	_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_icon.custom_minimum_size = Vector2(40, 40)
	_icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(_icon)

	var titles := VBoxContainer.new()
	titles.add_theme_constant_override("separation", 0)
	titles.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_title = Look.label("", 26, Defs.INK, true)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	titles.add_child(_title)
	_subtitle = Look.label("", 16, Defs.BLUE, false)
	_subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	titles.add_child(_subtitle)
	header.add_child(titles)
	root.add_child(header)

	_body = Look.label("", 19, Defs.INK, false)
	_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	root.add_child(_body)

	_detail = Look.label("", 17, Defs.BLUE, false)
	_detail.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	root.add_child(_detail)

	_ignore_mouse(_panel)


func _ignore_mouse(node: Node) -> void:
	if node is Control:
		(node as Control).mouse_filter = Control.MOUSE_FILTER_IGNORE
	for child: Node in node.get_children():
		_ignore_mouse(child)


func _resolve(mouse_pos: Vector2) -> Tip:
	var hovered := get_viewport().gui_get_hovered_control()
	var node: Node = hovered
	while node != null:
		if node is CoverCard:
			var card := node as CoverCard
			var local := card.get_global_transform_with_canvas().affine_inverse() * mouse_pos
			var card_tip := card.tip_at(local)
			if card_tip != null:
				return card_tip
		if node.has_meta(&"_tip"):
			var meta: Variant = node.get_meta(&"_tip")
			if meta is Tip:
				var tip: Tip = meta
				return tip
		node = node.get_parent()
	if hovered == null or hovered.has_meta(&"_pass_hud_tips"):
		if is_instance_valid(_canvas) and _canvas.tips_enabled and _canvas.is_visible_in_tree():
			return _canvas.tip_at(mouse_pos)
	return null


func _changed(a: Tip, b: Tip) -> bool:
	return (
		a.title != b.title
		or a.subtitle != b.subtitle
		or a.body != b.body
		or a.detail != b.detail
		or a.colour != b.colour
		or a.icon != b.icon
	)


func _apply(tip: Tip) -> void:
	_strip.color = tip.colour
	_icon.texture = tip.icon
	_icon.visible = tip.icon != null
	var sub_colour := tip.colour.darkened(0.42) if tip.colour.get_luminance() > 0.45 else tip.colour.darkened(0.12)
	_subtitle.add_theme_color_override("font_color", sub_colour)
	var header_max := MAX_WIDTH - (50.0 if tip.icon != null else 0.0)
	_fit_label(_title, tip.title, Look.TITLE, 26, header_max)
	_subtitle.visible = tip.subtitle != ""
	if _subtitle.visible:
		_fit_label(_subtitle, tip.subtitle, Look.BODY, 16, header_max)
	_body.visible = tip.body != ""
	if _body.visible:
		_fit_label(_body, tip.body, Look.BODY, 19, MAX_WIDTH)
	_detail.visible = tip.detail != ""
	if _detail.visible:
		_fit_label(_detail, tip.detail, Look.BODY, 17, MAX_WIDTH)
	_panel.reset_size()


func _fit_label(l: Label, text: String, font: Font, px: int, max_w: float) -> void:
	var width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	if width > max_w:
		l.custom_minimum_size.x = max_w
		l.size.x = max_w
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	else:
		l.autowrap_mode = TextServer.AUTOWRAP_OFF
		l.custom_minimum_size.x = 0.0
		l.size.x = width
	l.text = text


func _position_panel(mouse_pos: Vector2) -> void:
	_panel.reset_size()
	var vp := get_viewport().get_visible_rect().size
	var box_size := _panel.size
	var pos := mouse_pos + OFFSET
	if pos.x + box_size.x > vp.x - MARGIN:
		pos.x = mouse_pos.x - box_size.x - FLIP_GAP
	if pos.y + box_size.y > vp.y - MARGIN:
		pos.y = mouse_pos.y - box_size.y - FLIP_GAP
	pos.x = clampf(pos.x, MARGIN, maxf(MARGIN, vp.x - box_size.x - MARGIN))
	pos.y = clampf(pos.y, MARGIN, maxf(MARGIN, vp.y - box_size.y - MARGIN))
	_panel.position = pos.round()


func _hide() -> void:
	_hover_key = ""
	_dwell = 0.0
	_fade = 0.0
	_current = null
	if _panel != null:
		_panel.visible = false
