class_name CoverCard
extends Button
## A choice drawn as a small comic cover: masthead, art on dots, title, blurb.

const FOOT := 36.0
const FOOT_WITH_ICON := 50.0
const FOOT_ICON := 44.0
const FOOT_TEXT := 18

var masthead := "NEW!"
var masthead_icon: Texture2D
## Left transparent, the masthead takes a darker shade of the card colour.
var masthead_colour := Color.TRANSPARENT
var title := ""
var blurb := ""
var catch_text := ""
var art: Texture2D
var colour := Defs.RED
var pips := 0
var pips_full := 0
var footnote := ""
## Drawn right after the footnote, as the picture of whatever it names.
var footnote_icon: Texture2D
var badge: Texture2D
var badge_tip: Tooltips.Tip
var footer_tip: Tooltips.Tip
var art_part := 0.6

var _dots: ColorRect
var _stock: ColorRect
var _lift := 0.0


func _init() -> void:
	custom_minimum_size = Vector2(300, 460)
	for s: String in ["normal", "hover", "pressed", "hover_pressed", "focus", "disabled"] as Array[String]:
		add_theme_stylebox_override(s, StyleBoxEmpty.new())


func _ready() -> void:
	_dots = Look.dots(colour.lightened(0.45), colour, Vector2(0.5, 1.15), 15.0, 1.25, 0.35)
	_dots.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_dots.show_behind_parent = true
	add_child(_dots)
	_stock = Look.dots(Defs.PAPER, Defs.PAPER, Vector2(0.5, 1.5), 9.0, 0.8)
	_stock.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_stock.show_behind_parent = true
	add_child(_stock)
	pivot_offset = custom_minimum_size * 0.5


func _lit() -> bool:
	return is_hovered() and not disabled if MenuMouse.active else has_focus()


func _process(delta: float) -> void:
	var goal := 1.0 if _lit() else 0.0
	_lift = lerpf(_lift, goal, 1.0 - exp(-delta * 16.0))
	scale = Vector2.ONE * (1.0 + _lift * 0.06)
	rotation = _lift * -0.018
	pivot_offset = size * 0.5
	_dots.position = Vector2(10, 46)
	_dots.size = Vector2(size.x - 20, size.y * art_part - 40)
	_stock.position = Vector2(0, _dots.position.y + _dots.size.y)
	_stock.size = Vector2(size.x, size.y - _stock.position.y)
	var paper := Defs.YELLOW if _lit() else Defs.PAPER
	var stock := _stock.material as ShaderMaterial
	stock.set_shader_parameter(&"base", paper)
	stock.set_shader_parameter(&"ink", paper.lerp(colour, 0.35))
	queue_redraw()


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	var drop := 8.0 + _lift * 8.0
	var frame := Defs.YELLOW if _lit() else Defs.PAPER
	# The dots sit behind this control, so leave holes where the art and the text go.
	draw_rect(Rect2(r.position + Vector2(size.x, drop), Vector2(drop, size.y)), Defs.INK)
	draw_rect(Rect2(Vector2(drop, size.y), Vector2(size.x, drop)), Defs.INK)
	var hole := Rect2(_dots.position, _dots.size)
	draw_rect(Rect2(0, 0, size.x, hole.position.y), frame)
	draw_rect(Rect2(0, 0, hole.position.x, hole.end.y), frame)
	draw_rect(Rect2(hole.end.x, 0, size.x - hole.end.x, hole.end.y), frame)
	if footnote != "":
		_draw_footer()
	draw_rect(r, Defs.INK, false, 5.0)
	draw_rect(hole, Defs.INK, false, 4.0)
	var text_x := 14.0
	if masthead_icon:
		draw_texture_rect(masthead_icon, Rect2(10, 8, 34, 34), false)
		text_x = 50.0
	var masthead_ink := masthead_colour if masthead_colour.a > 0.0 else _shade()
	draw_string(Look.TITLE, Vector2(text_x, 35), masthead, HORIZONTAL_ALIGNMENT_LEFT, size.x - text_x - 14, 28, masthead_ink)
	if art:
		var side := minf(hole.size.y - 8.0, hole.size.x) * (1.0 + _lift * 0.08)
		draw_texture_rect(art, Rect2(hole.get_center() - Vector2(side, side) * 0.5, Vector2(side, side)), false)
	if badge:
		draw_texture_rect(badge, _badge_rect(), false)
	for i: int in pips:
		var at := Vector2(size.x - 20 - (pips - 1 - i) * 20.0, 26)
		draw_circle(at, 8.0, Defs.INK)
		draw_circle(at, 5.0, colour if i < pips_full else Defs.PAPER)
	var y := hole.end.y + 38.0
	var title_size := 32
	while Look.TITLE.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, title_size).x > size.x - 26 and title_size > 18:
		title_size -= 1
	draw_string(Look.TITLE, Vector2(8, y), title, HORIZONTAL_ALIGNMENT_CENTER, size.x - 16, title_size, Defs.INK)
	var body_size := 19 if size.x < 280.0 else 22
	draw_multiline_string(Look.BODY, Vector2(16, y + 32), blurb, HORIZONTAL_ALIGNMENT_CENTER, size.x - 32, body_size, 5, Defs.INK)
	if catch_text != "":
		draw_multiline_string(Look.BODY, Vector2(16, y + 98), "BUT: " + catch_text, HORIZONTAL_ALIGNMENT_CENTER, size.x - 32, body_size, 4, Defs.RED.darkened(0.15))


func _badge_rect() -> Rect2:
	if badge == null or _dots == null:
		return Rect2()
	var hole := Rect2(_dots.position, _dots.size)
	return Rect2(hole.end - Vector2(66, 62), Vector2(60, 60))


func _footer_rect() -> Rect2:
	if footnote == "":
		return Rect2()
	var tall := FOOT_WITH_ICON if footnote_icon else FOOT
	return Rect2(0, size.y - tall, size.x, tall)


func tip_at(local: Vector2) -> Tooltips.Tip:
	if badge_tip != null and badge != null and _badge_rect().has_point(local):
		return badge_tip
	if footer_tip != null and footnote != "" and _footer_rect().has_point(local):
		return footer_tip
	return null


## The card's colour, dark enough to read against paper.
func _shade() -> Color:
	return colour.darkened(0.5 if colour.get_luminance() > 0.5 else 0.25)


func _draw_footer() -> void:
	var rect := _footer_rect()
	var tall := rect.size.y
	var top := rect.position.y
	draw_rect(rect, _shade())
	draw_line(Vector2(0, top), Vector2(size.x, top), Defs.INK, 4.0)
	var icon_room := FOOT_ICON + 6.0 if footnote_icon else 0.0
	var room := size.x - 24.0 - icon_room
	var text_size := FOOT_TEXT
	while Look.BODY.get_string_size(footnote, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x > room and text_size > 14:
		text_size -= 1
	var text_w := minf(Look.BODY.get_string_size(footnote, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x, room)
	var x := (size.x - text_w - icon_room) * 0.5
	draw_string(Look.BODY, Vector2(x, top + tall * 0.5 + 7.0), footnote, HORIZONTAL_ALIGNMENT_LEFT, room, text_size, Defs.PAPER)
	if footnote_icon:
		draw_texture_rect(footnote_icon, Rect2(x + text_w + 6.0, top + (tall - FOOT_ICON) * 0.5, FOOT_ICON, FOOT_ICON), false)
