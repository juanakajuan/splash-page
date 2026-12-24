class_name CoverCard
extends Button
## A choice drawn as a small comic cover: masthead, art on dots, title, blurb.

var masthead := "NEW!"
var title := ""
var blurb := ""
var catch_text := ""
var art: Texture2D
var colour := Defs.RED
var pips := 0
var pips_full := 0
var footnote := ""
var badge: Texture2D
var art_part := 0.5

var _dots: ColorRect
var _lift := 0.0


func _init() -> void:
	custom_minimum_size = Vector2(300, 430)
	for s: String in ["normal", "hover", "pressed", "focus", "disabled"] as Array[String]:
		add_theme_stylebox_override(s, StyleBoxEmpty.new())


func _ready() -> void:
	_dots = Look.dots(colour.lightened(0.45), colour, Vector2(0.5, 1.15), 15.0, 1.25, 0.35)
	_dots.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_dots.show_behind_parent = true
	add_child(_dots)
	pivot_offset = custom_minimum_size * 0.5


func _process(delta: float) -> void:
	var goal := 1.0 if has_focus() else 0.0
	_lift = lerpf(_lift, goal, 1.0 - exp(-delta * 16.0))
	scale = Vector2.ONE * (1.0 + _lift * 0.06)
	rotation = _lift * -0.018
	pivot_offset = size * 0.5
	_dots.position = Vector2(10, 46)
	_dots.size = Vector2(size.x - 20, size.y * art_part - 40)
	queue_redraw()


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	var drop := 8.0 + _lift * 8.0
	var frame := Defs.YELLOW if has_focus() else Defs.PAPER
	# The dots sit behind this control, so leave a hole where the art goes.
	draw_rect(Rect2(r.position + Vector2(size.x, drop), Vector2(drop, size.y)), Defs.INK)
	draw_rect(Rect2(Vector2(drop, size.y), Vector2(size.x, drop)), Defs.INK)
	var hole := Rect2(_dots.position, _dots.size)
	draw_rect(Rect2(0, 0, size.x, hole.position.y), frame)
	draw_rect(Rect2(0, hole.end.y, size.x, size.y - hole.end.y), frame)
	draw_rect(Rect2(0, 0, hole.position.x, size.y), frame)
	draw_rect(Rect2(hole.end.x, 0, size.x - hole.end.x, size.y), frame)
	draw_rect(r, Defs.INK, false, 5.0)
	draw_rect(hole, Defs.INK, false, 4.0)
	draw_string(Look.TITLE, Vector2(14, 35), masthead, HORIZONTAL_ALIGNMENT_LEFT, size.x - 28, 28, colour.darkened(0.15))
	if art:
		var side := minf(hole.size.y - 8.0, hole.size.x) * (1.0 + _lift * 0.08)
		draw_texture_rect(art, Rect2(hole.get_center() - Vector2(side, side) * 0.5, Vector2(side, side)), false)
	if badge:
		draw_texture_rect(badge, Rect2(hole.end - Vector2(66, 62), Vector2(60, 60)), false)
	for i: int in pips:
		var at := Vector2(size.x - 20 - (pips - 1 - i) * 20.0, 26)
		draw_circle(at, 8.0, Defs.INK)
		draw_circle(at, 5.0, colour if i < pips_full else Defs.PAPER)
	var y := hole.end.y + 38.0
	var title_size := 32
	while Look.TITLE.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, title_size).x > size.x - 26 and title_size > 18:
		title_size -= 1
	draw_string(Look.TITLE, Vector2(8, y), title, HORIZONTAL_ALIGNMENT_CENTER, size.x - 16, title_size, Defs.INK)
	draw_multiline_string(Look.BODY, Vector2(18, y + 32), blurb, HORIZONTAL_ALIGNMENT_CENTER, size.x - 36, 20, 4, Defs.INK)
	if catch_text != "":
		draw_multiline_string(Look.BODY, Vector2(18, y + 98), "BUT: " + catch_text, HORIZONTAL_ALIGNMENT_CENTER, size.x - 36, 20, 4, Defs.RED.darkened(0.15))
	if footnote != "":
		draw_string(Look.BODY, Vector2(12, size.y - 14), footnote, HORIZONTAL_ALIGNMENT_CENTER, size.x - 24, 17, Defs.BLUE)
