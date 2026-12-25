class_name Defs
extends RefCounted
## Every tunable thing in the game: heroes, powers, gear, villains, notes, shop.

enum Stat {
	MIGHT, HASTE, AREA, AMOUNT, SPEED, ARMOR, MAX_HP, REGEN, CRIT, MAGNET,
	GROWTH, ULT, COIN, REROLL, REVIVE,
}
enum Brain { CHASE, DASH, SHOOT, FLY, HOP, FUSE, BLANK, BOSS }
enum Shape { STATIC, SLIDE, TILT, SPLIT, SHRINK, ARENA }

const STAT_COUNT := 15
const MAX_LEVEL := 5
const POWER_SLOTS := 5
const GEAR_SLOTS := 5
const PAGES := 8
const PAPER := Color("f4ead2")
const INK := Color("14121f")
const CYAN := Color("19b5e0")
const MAGENTA := Color("e8317a")
const YELLOW := Color("ffd12e")
const RED := Color("e5322d")
const BLUE := Color("2f4fd0")
const PURPLE := Color("6b3fa0")
const GREEN := Color("9ccc3c")
const ORANGE := Color("f0802a")


class PowerStats:
	extends RefCounted
	var damage: float
	var cooldown: float
	var count: int
	var area: float
	var duration: float
	var speed: float
	var pierce: int

	func _init(p_damage: float, p_cooldown: float, p_count: int, p_area: float, p_duration: float, p_speed: float, p_pierce: int) -> void:
		damage = p_damage
		cooldown = p_cooldown
		count = p_count
		area = p_area
		duration = p_duration
		speed = p_speed
		pierce = p_pierce


class PowerDef:
	extends RefCounted
	var id: StringName
	var title: String
	var blurb: String
	var pair: StringName
	var evo_id: StringName
	var evo_title: String
	var evo_blurb: String
	## Index 0 is level 1; index MAX_LEVEL is the evolution.
	var levels: Array[PowerStats] = []
	var notes: Array[String] = []
	## When set, only that hero starts with and drafts this power.
	var exclusive: StringName = &""


class GearDef:
	extends RefCounted
	var id: StringName
	var title: String
	var blurb: String
	var stat: Stat
	var step: float


class HeroDef:
	extends RefCounted
	var id: StringName
	var title: String
	var tagline: String
	var power: StringName
	var ult_title: String
	var ult_blurb: String
	var trait_text: String
	var unlock_text: String
	var colour: Color
	var bonus: Dictionary[Stat, float] = {}
	## Fliers hover above the street, moving or not. The others walk and stand.
	var flies := false
	## Animation frames per second when moving and when still.
	var frame_rate := Vector2(13.0, 8.0)
	var dash_speed := 23.0
	var dash_time := 0.32
	var dash_cooldown := 2.4
	var dash_aims := false
	var dash_resets_on_mark := false
	var dash_slice_width := 0.0
	var dash_power: StringName = &""
	var ult_duration := 4.2

	func ult_icon() -> StringName:
		return StringName("ult_" + id)


class FoeDef:
	extends RefCounted
	var id: StringName
	var title: String
	var hp: float
	var speed: float
	var damage: float
	var radius: float
	var xp: int
	var brain: Brain
	var rows: int
	var cell: int
	var colour: Color


class PageDef:
	extends RefCounted
	var title: String
	var quota: int
	var shape: Shape
	var half: Vector2
	var foes: Dictionary[StringName, float] = {}
	var boss: StringName = &""
	var plate: bool = false


class NoteDef:
	extends RefCounted
	var id: StringName
	var title: String
	var boon: String
	var catch_text: String
	var quota: float = 1.0
	var xp_multiplier: float = 1.0
	var might: float = 0.0
	var taken: float = 1.0
	var pace: float = 1.0
	var splash: float = 1.0
	var foe_speed: float = 1.0
	var foe_hp: float = 1.0
	var coin: float = 1.0
	var civilians: int = 0
	var elites: int = 0
	var panel: float = 1.0
	var box_rolls: int = 0
	var crossover: bool = false
	var mono: bool = false


class ShopDef:
	extends RefCounted
	var id: StringName
	var title: String
	var blurb: String
	var stat: Stat
	var step: float
	var ranks: int
	var cost: int


class PlateDef:
	extends RefCounted
	var id: StringName
	var title: String
	var blurb: String
	var caption: String
	var colour: Color


static var powers: Dictionary[StringName, PowerDef] = _powers()
static var gear: Dictionary[StringName, GearDef] = _gear()
static var heroes: Dictionary[StringName, HeroDef] = _heroes()
static var foes: Dictionary[StringName, FoeDef] = _foes()
static var pages: Array[PageDef] = _pages()
static var notes: Dictionary[StringName, NoteDef] = _notes()
static var shop: Dictionary[StringName, ShopDef] = _shop()
static var plates: Dictionary[StringName, PlateDef] = _plates()


static var _icons: Dictionary[StringName, Texture2D] = {}


## Icons stay loaded: a texture drawn from _draw() must outlive the frame.
static func icon(id: StringName) -> Texture2D:
	if not _icons.has(id):
		_icons[id] = load("res://assets/icons/%s.png" % id) as Texture2D
	return _icons[id]


static func xp_for_level(level: int) -> int:
	return roundi(4.0 + level * 6.0 + pow(level, 2.15))


static func power_for_gear(gear_id: StringName, owned: Dictionary[StringName, int] = {}) -> PowerDef:
	var fallback: PowerDef = null
	for id: StringName in powers:
		var def := powers[id]
		if def.pair == gear_id:
			if owned.has(id):
				return def
			if fallback == null:
				fallback = def
	return fallback


static func _s(damage: float, cooldown: float, count: int, area: float, duration: float, speed: float, pierce: int) -> PowerStats:
	return PowerStats.new(damage, cooldown, count, area, duration, speed, pierce)


static func _power(id: StringName, title: String, blurb: String, pair: StringName, evo_id: StringName, evo_title: String, evo_blurb: String, levels: Array[PowerStats], level_notes: Array[String]) -> PowerDef:
	var d := PowerDef.new()
	d.id = id
	d.title = title
	d.blurb = blurb
	d.pair = pair
	d.evo_id = evo_id
	d.evo_title = evo_title
	d.evo_blurb = evo_blurb
	d.levels = levels
	d.notes = level_notes
	return d


static func _powers() -> Dictionary[StringName, PowerDef]:
	var list: Array[PowerDef] = [
		_power(&"punch", "Power Punch", "A haymaker where you aim. Knocks villains back.", &"muscle",
			&"knockout", "One-Panel Knockout", "A volley of giant fists flies where you aim.",
			[_s(18, 1.0, 1, 4.6, 0, 0, 0), _s(23, 0.98, 1, 4.8, 0, 0, 0), _s(24, 0.95, 2, 4.8, 0, 0, 0),
			_s(33, 0.88, 2, 5.4, 0, 0, 0), _s(42, 0.8, 3, 5.8, 0, 0, 0), _s(62, 0.75, 4, 6.8, 0, 17, 99)],
			["Hits harder and reaches further.", "Follows up with a second punch.", "Much bigger shockwave.", "Three-hit combo."]),
		_power(&"laser", "Heat Vision", "A piercing beam along your aim.", &"goggles",
			&"redeye", "Red-Eye Special", "Two beams burn wherever you look.",
			[_s(12, 1.5, 1, 0.9, 0.18, 17, 99), _s(17, 1.4, 1, 1.0, 0.18, 18, 99), _s(18, 1.35, 2, 1.0, 0.18, 19, 99),
			_s(26, 1.25, 2, 1.25, 0.18, 21, 99), _s(32, 1.1, 3, 1.4, 0.18, 22, 99), _s(19, 2.4, 2, 1.25, 1.5, 25, 99)],
			["Burns hotter.", "Fires a second beam.", "Wider beams.", "Fires a third beam."]),
		_power(&"bolt", "Chain Lightning", "Strikes where you aim, then leaps on.", &"battery",
			&"thunderhead", "Thunderhead", "A storm that never stops striking.",
			[_s(13, 1.35, 1, 6.5, 0, 0, 3), _s(17, 1.3, 1, 7.0, 0, 0, 4), _s(20, 1.2, 1, 7.5, 0, 0, 6),
			_s(24, 1.1, 2, 7.5, 0, 0, 6), _s(30, 1.0, 2, 8.5, 0, 0, 8), _s(38, 0.6, 3, 10, 0, 0, 10)],
			["Stronger, and jumps once more.", "Jumps to six villains.", "Strikes twice.", "Jumps to eight villains."]),
		_power(&"disc", "Moth Discs", "Discs curve out along your aim and come back.", &"cape",
			&"swarm", "The Swarm", "A wide cloud of discs, out and home.",
			[_s(9, 1.6, 1, 0.9, 1.3, 15, 99), _s(12, 1.55, 2, 0.95, 1.3, 15, 99), _s(14, 1.45, 3, 1.0, 1.35, 16, 99),
			_s(19, 1.35, 3, 1.15, 1.4, 17, 99), _s(23, 1.2, 4, 1.25, 1.5, 18, 99), _s(28, 0.85, 7, 1.5, 1.7, 20, 99)],
			["Throws two.", "Throws three.", "Bigger, sharper discs.", "Throws four."]),
		_power(&"shield", "Orbit Shields", "Shields circle you by themselves and block shots.", &"armor",
			&"bulwark", "The Bulwark", "A permanent ring that nothing gets through.",
			[_s(9, 5.2, 2, 3.0, 3.4, 3.0, 0), _s(12, 5.0, 3, 3.1, 3.6, 3.1, 0), _s(15, 4.7, 3, 3.4, 4.0, 3.3, 0),
			_s(18, 4.5, 4, 3.6, 4.2, 3.4, 0), _s(24, 4.2, 5, 3.8, 4.4, 3.6, 0), _s(34, 1.0, 7, 4.4, 1.05, 3.9, 0)],
			["Adds a third shield.", "Wider orbit, lasts longer.", "Adds a fourth shield.", "Adds a fifth shield."]),
		_power(&"stomp", "Ground Pound", "The street jumps, just ahead of you.", &"healing",
			&"tectonic", "Tectonic Slam", "Aftershocks roll outwards and stun.",
			[_s(20, 3.1, 1, 4.6, 0, 0, 0), _s(27, 3.0, 1, 5.2, 0, 0, 0), _s(34, 2.7, 1, 5.7, 0, 0, 0),
			_s(42, 2.5, 2, 6.2, 0, 0, 0), _s(54, 2.2, 2, 7.0, 0, 0, 0), _s(76, 2.0, 3, 9.0, 0, 0, 0)],
			["Harder and wider.", "Pounds more often.", "Adds an aftershock.", "Shakes the whole block."]),
		_power(&"inkbomb", "Ink Bombs", "Bottles land on your cursor and leave burning puddles.", &"magnifier",
			&"blackflood", "Black Flood", "Enormous puddles that drag villains in.",
			[_s(7, 2.7, 1, 2.5, 3.0, 0, 0), _s(9, 2.6, 2, 2.6, 3.2, 0, 0), _s(11, 2.4, 2, 3.0, 3.6, 0, 0),
			_s(14, 2.3, 3, 3.1, 3.8, 0, 0), _s(18, 2.1, 3, 3.6, 4.4, 0, 0), _s(30, 1.9, 4, 4.2, 4.6, 0, 0)],
			["Throws two bottles.", "Bigger, longer puddles.", "Throws three bottles.", "Much stronger ink."]),
		_power(&"sidekick", "Sidekick", "A small, determined child who aims for himself.", &"multiverse",
			&"duo", "Dynamic Duo-Duo", "Four sidekicks. Homing stars that burst.",
			[_s(11, 0.85, 1, 0.7, 2.0, 18, 0), _s(14, 0.75, 1, 0.7, 2.0, 18, 1), _s(16, 0.8, 2, 0.75, 2.0, 19, 1),
			_s(21, 0.68, 2, 0.8, 2.0, 20, 2), _s(24, 0.66, 3, 0.85, 2.0, 21, 2), _s(34, 0.55, 4, 1.0, 2.2, 23, 4)],
			["Quicker, and stars pierce.", "A second sidekick joins.", "Stars hit much harder.", "A third sidekick joins."]),
		_power(&"tag", "Speed Dash", "Leap rockets along your aim, slicing villains and marking survivors. Marked hits and KOs reset Leap.", &"cape",
			&"afterburn", "Afterburn", "Blistering dash cooldown. Every leap leaves a blazing afterimage echo that slashes again and chains blasts.",
			[_s(26, 1.15, 1, 3.4, 5.0, 34.0, 0), _s(36, 0.95, 1, 3.8, 5.0, 35.0, 0), _s(48, 0.80, 1, 4.2, 5.5, 36.0, 0),
			_s(62, 0.65, 1, 4.6, 5.5, 38.0, 0), _s(80, 0.52, 1, 5.0, 6.0, 40.0, 0), _s(105, 0.35, 2, 5.8, 6.5, 44.0, 0)],
			["Hits harder, slices wider, and recharges faster.", "Faster dash with a wider marking shockwave.", "Much shorter cooldown and stronger Rend bursts.", "Blistering dash speed and rapid recharge."]),
	]
	var out: Dictionary[StringName, PowerDef] = {}
	for d: PowerDef in list:
		out[d.id] = d
	out[&"tag"].exclusive = &"speedline"
	return out


static func _gear() -> Dictionary[StringName, GearDef]:
	var out: Dictionary[StringName, GearDef] = {}
	var add := func(id: StringName, title: String, blurb: String, stat: Stat, step: float) -> void:
		var d := GearDef.new()
		d.id = id
		d.title = title
		d.blurb = blurb
		d.stat = stat
		d.step = step
		out[id] = d
	add.call(&"muscle", "Protein Shake", "+12% damage", Stat.MIGHT, 0.12)
	add.call(&"goggles", "X-Ray Specs", "+8% critical hit chance", Stat.CRIT, 0.08)
	add.call(&"battery", "Atomic Battery", "+10% attack speed", Stat.HASTE, 0.10)
	add.call(&"cape", "Silk Cape", "+7% move speed", Stat.SPEED, 0.07)
	add.call(&"armor", "Padded Tights", "-1.5 damage from every hit", Stat.ARMOR, 1.5)
	add.call(&"healing", "Healing Factor", "+0.5 health per second", Stat.REGEN, 0.5)
	add.call(&"magnifier", "Magnifier", "+11% area", Stat.AREA, 0.11)
	add.call(&"multiverse", "Multiverse Map", "+1 projectile at levels 2 and 4", Stat.AMOUNT, 0.5)
	return out


static func _heroes() -> Dictionary[StringName, HeroDef]:
	var out: Dictionary[StringName, HeroDef] = {}
	var add := func(id: StringName, title: String, tagline: String, power: StringName, ult: String, ult_blurb: String, trait_text: String, unlock: String, colour: Color, bonus: Dictionary[Stat, float]) -> void:
		var d := HeroDef.new()
		d.id = id
		d.title = title
		d.tagline = tagline
		d.power = power
		d.ult_title = ult
		d.ult_blurb = ult_blurb
		d.trait_text = trait_text
		d.unlock_text = unlock
		d.colour = colour
		d.bonus = bonus
		out[id] = d
	add.call(&"halftone", "Captain Halftone", "He's ninety percent dots and a hundred percent chin.", &"punch",
		"FULL BLEED!", "One huge shockwave. It hits every villain on screen at once and throws back any that survive.", "+10% damage, +1 armour", "", RED,
		{Stat.MIGHT: 0.10, Stat.ARMOR: 1.0} as Dictionary[Stat, float])
	add.call(&"ampere", "Lady Ampere", "Certified electrician. Uncertified everything else.", &"bolt",
		"BLACKOUT!", "Lightning hammers random villains around you for four seconds. Each bolt also hits and stuns whoever is standing close.", "+12% move speed, +10% attack speed, -15 health",
		"Reach page 4.", CYAN,
		{Stat.SPEED: 0.12, Stat.HASTE: 0.10, Stat.MAX_HP: -15.0} as Dictionary[Stat, float])
	add.call(&"moth", "The Night Moth", "Drawn to crime. Also to porch lights.", &"disc",
		"LAMPLIGHT!", "Sixty moth discs spiral out and cut through everything. Nothing can hurt you for four seconds.", "+15% critical hits, ultimate charges 25% faster",
		"Rescue 8 civilians.", Color("d98a4a"),
		{Stat.CRIT: 0.15, Stat.ULT: 0.25} as Dictionary[Stat, float])
	add.call(&"granite", "Gran Granite", "Four hundred million years old and not in the mood.", &"stomp",
		"GET OFF MY STREET!", "Three quakes, each wider than the last. Any survivors are stunned.", "+50 health, +2 armour, -10% move speed",
		"Beat Professor Primate.", YELLOW,
		{Stat.MAX_HP: 50.0, Stat.ARMOR: 2.0, Stat.SPEED: -0.10} as Dictionary[Stat, float])
	add.call(&"speedline", "Speedline", "Faster than wet ink. Draws his own motion lines.", &"tag",
		"HYPER-BLITZ!", "Time slows while Speedline zig-zags through the whole crowd, marking every villain before a simultaneous sonic-boom detonation.",
		"+18% speed, -15 health. Leap is his primary attack.",
		"Beat The Tin Tyrant.", BLUE,
		{Stat.SPEED: 0.18, Stat.MAX_HP: -15.0} as Dictionary[Stat, float])
	out[&"halftone"].flies = true
	out[&"halftone"].frame_rate = Vector2(11.0, 8.0)
	out[&"halftone"].ult_duration = 0.1
	out[&"moth"].flies = true
	out[&"moth"].frame_rate = Vector2(18.0, 14.0)
	out[&"speedline"].dash_speed = 34.0
	out[&"speedline"].dash_time = 0.21
	out[&"speedline"].dash_cooldown = 1.15
	out[&"speedline"].dash_aims = true
	out[&"speedline"].dash_resets_on_mark = true
	out[&"speedline"].dash_slice_width = 1.8
	out[&"speedline"].dash_power = &"tag"
	out[&"speedline"].ult_duration = 3.2
	out[&"speedline"].frame_rate = Vector2(17.0, 9.0)
	return out


static func _foes() -> Dictionary[StringName, FoeDef]:
	var out: Dictionary[StringName, FoeDef] = {}
	var add := func(id: StringName, title: String, hp: float, speed: float, damage: float, radius: float, xp: int, brain: Brain, rows: int, cell: int, colour: Color) -> void:
		var d := FoeDef.new()
		d.id = id
		d.title = title
		d.hp = hp
		d.speed = speed
		d.damage = damage
		d.radius = radius
		d.xp = xp
		d.brain = brain
		d.rows = rows
		d.cell = cell
		d.colour = colour
		out[id] = d
	add.call(&"goon", "Goon", 16.0, 3.0, 10.0, 0.55, 1, Brain.CHASE, 2, 192, PURPLE)
	add.call(&"ninja", "Ninja", 12.0, 4.3, 8.0, 0.45, 1, Brain.DASH, 2, 160, GREEN)
	add.call(&"slime", "Slime", 36.0, 2.6, 11.0, 0.6, 2, Brain.HOP, 2, 160, GREEN)
	add.call(&"robot", "Henchbot", 50.0, 2.3, 13.0, 0.65, 3, Brain.SHOOT, 2, 192, ORANGE)
	add.call(&"jetgoon", "Jet Goon", 30.0, 3.9, 11.0, 0.55, 2, Brain.FLY, 2, 192, ORANGE)
	add.call(&"fuse", "Fuse", 20.0, 3.9, 24.0, 0.55, 2, Brain.FUSE, 2, 160, ORANGE)
	add.call(&"brute", "Bruiser", 190.0, 2.6, 22.0, 1.1, 8, Brain.CHASE, 2, 256, PURPLE)
	add.call(&"blank", "Blank", 42.0, 3.3, 13.0, 0.55, 3, Brain.BLANK, 2, 192, PAPER)
	add.call(&"primate", "Professor Primate", 4800.0, 3.4, 15.0, 1.9, 60, Brain.BOSS, 3, 384, PURPLE)
	add.call(&"tyrant", "The Tin Tyrant", 38000.0, 2.7, 20.0, 2.1, 120, Brain.BOSS, 3, 384, ORANGE)
	add.call(&"editor", "The Editor", 85000.0, 3.6, 23.0, 2.1, 0, Brain.BOSS, 3, 448, RED)
	return out


static func _pages() -> Array[PageDef]:
	var out: Array[PageDef] = []
	var add := func(title: String, quota: int, shape: Shape, half: Vector2, foe_mix: Dictionary[StringName, float], boss: StringName, plate: bool) -> void:
		var d := PageDef.new()
		d.title = title
		d.quota = quota
		d.shape = shape
		d.half = half
		d.foes = foe_mix
		d.boss = boss
		d.plate = plate
		out.append(d)
	add.call("Trouble Downtown!", 26, Shape.STATIC, Vector2(15, 10),
		{&"goon": 1.0} as Dictionary[StringName, float], &"", false)
	add.call("The Green Hand Strikes!", 46, Shape.SLIDE, Vector2(14, 9.5),
		{&"goon": 1.0, &"ninja": 0.8} as Dictionary[StringName, float], &"", true)
	add.call("Monkey Business!", 58, Shape.ARENA, Vector2(19, 13),
		{&"goon": 0.8, &"ninja": 0.7, &"slime": 0.5} as Dictionary[StringName, float], &"primate", false)
	add.call("The World Turns Against Us!", 92, Shape.TILT, Vector2(15, 9),
		{&"goon": 0.7, &"slime": 0.6, &"robot": 0.35, &"blank": 0.4} as Dictionary[StringName, float], &"", true)
	add.call("Meanwhile... Meanwhile!", 120, Shape.SPLIT, Vector2(10, 9),
		{&"ninja": 0.9, &"robot": 0.4, &"jetgoon": 0.5, &"fuse": 0.4, &"blank": 0.4} as Dictionary[StringName, float], &"", true)
	add.call("March of the Tin Tyrant!", 130, Shape.ARENA, Vector2(20, 13.5),
		{&"robot": 0.7, &"goon": 0.9, &"fuse": 0.4, &"jetgoon": 0.4} as Dictionary[StringName, float], &"tyrant", false)
	add.call("Running Out of Room!", 180, Shape.SHRINK, Vector2(17, 11.5),
		{&"brute": 0.16, &"ninja": 1.0, &"slime": 0.6, &"jetgoon": 0.5, &"fuse": 0.4, &"blank": 0.6} as Dictionary[StringName, float], &"", true)
	add.call("The Final Edit!", 150, Shape.ARENA, Vector2(22, 14),
		{&"blank": 1.0, &"brute": 0.12, &"ninja": 0.6, &"robot": 0.35} as Dictionary[StringName, float], &"editor", false)
	return out


static func _note(id: StringName, title: String, boon: String, catch_text: String) -> NoteDef:
	var d := NoteDef.new()
	d.id = id
	d.title = title
	d.boon = boon
	d.catch_text = catch_text
	return d


static func _notes() -> Dictionary[StringName, NoteDef]:
	var villains := _note(&"villains", "More Villains!", "Comic scraps are worth 40% more.", "40% more villains.")
	villains.quota = 1.4
	villains.xp_multiplier = 1.4
	var mono := _note(&"monochrome", "Cut the Colour Budget", "You deal 30% more damage.", "Printed in black and white. You take 25% more damage.")
	mono.mono = true
	mono.might = 0.3
	mono.taken = 1.25
	var rushed := _note(&"rushed", "Rush Job", "Royalties are doubled. The page ends sooner.", "Villains move 20% faster.")
	rushed.pace = 0.78
	rushed.coin = 2.0
	rushed.foe_speed = 1.2
	var crowd := _note(&"crowd", "Crowd Scene", "Two more civilians to rescue.", "Two extra elite villains.")
	crowd.civilians = 2
	crowd.elites = 2
	var big := _note(&"bigpanel", "Extra-Wide Panel", "The tight panel is a third bigger.", "Villains are 25% tougher.")
	big.panel = 1.33
	big.foe_hp = 1.25
	var scraps := _note(&"doubleink", "Double Scraps", "Comic scraps are worth double.", "The splash page is 40% shorter.")
	scraps.xp_multiplier = 2.0
	scraps.splash = 0.6
	var foil := _note(&"foil", "Foil Cover", "Comic stashes hold 3 upgrades instead of 1. You keep them all.", "The tight panel is a fifth smaller.")
	foil.box_rolls = 2
	foil.panel = 0.8
	var cross := _note(&"crossover", "Crossover Event", "A guest villain carries a comic stash.", "It's a guest villain.")
	cross.crossover = true
	var out: Dictionary[StringName, NoteDef] = {}
	for d: NoteDef in [villains, mono, rushed, crowd, big, scraps, foil, cross] as Array[NoteDef]:
		out[d.id] = d
	return out


static func _shop() -> Dictionary[StringName, ShopDef]:
	var out: Dictionary[StringName, ShopDef] = {}
	var add := func(id: StringName, title: String, blurb: String, stat: Stat, step: float, ranks: int, cost: int) -> void:
		var d := ShopDef.new()
		d.id = id
		d.title = title
		d.blurb = blurb
		d.stat = stat
		d.step = step
		d.ranks = ranks
		d.cost = cost
		out[id] = d
	add.call(&"training", "Training Montage", "+5% damage", Stat.MIGHT, 0.05, 5, 60)
	add.call(&"vitamins", "Vitamins", "+10 health", Stat.MAX_HP, 10.0, 5, 50)
	add.call(&"spandex", "Reinforced Spandex", "+0.5 armour", Stat.ARMOR, 0.5, 4, 80)
	add.call(&"coffee", "Newsroom Coffee", "+4% attack speed", Stat.HASTE, 0.04, 4, 80)
	add.call(&"sneakers", "Sensible Boots", "+3% move speed", Stat.SPEED, 0.03, 4, 60)
	add.call(&"glove", "Sticky Gloves", "+15% pickup range", Stat.MAGNET, 0.15, 4, 40)
	add.call(&"agent", "Fan Club", "Ultimate charges 8% faster", Stat.ULT, 0.08, 4, 70)
	add.call(&"royalty", "Better Contract", "+12% royalties", Stat.COIN, 0.12, 5, 50)
	add.call(&"reroll", "Script Doctor", "+1 reroll per run", Stat.REROLL, 1.0, 4, 90)
	add.call(&"sequel", "Surprise Return", "Come back from the dead once per run", Stat.REVIVE, 1.0, 1, 500)
	return out


static func _plates() -> Dictionary[StringName, PlateDef]:
	var out: Dictionary[StringName, PlateDef] = {}
	var add := func(id: StringName, title: String, blurb: String, caption: String, colour: Color) -> void:
		var d := PlateDef.new()
		d.id = id
		d.title = title
		d.blurb = blurb
		d.caption = caption
		d.colour = colour
		out[id] = d
	add.call(&"plate_c", "Cyan Plate", "+15% attack speed.", "CYAN PLATE! +15% attack speed. The blues are back!", CYAN)
	add.call(&"plate_m", "Magenta Plate", "+20% damage.", "MAGENTA PLATE! +20% damage. Everything looks angrier!", MAGENTA)
	add.call(&"plate_y", "Yellow Plate", "+10% move speed, +50% pickup range.", "YELLOW PLATE! +10% speed, +50% pickup range. Sunshine!", YELLOW)
	add.call(&"plate_k", "Key Plate", "+12% critical hit chance, +1.5 armour.", "KEY PLATE! +12% crits, +1.5 armour. Proper black ink!", INK)
	return out
