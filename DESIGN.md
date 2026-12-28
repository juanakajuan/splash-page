# Splash Page

A 2.5D superhero survivors roguelike that takes place inside a comic book.
Your comic is being cancelled. The Editor is cutting it panel by panel, and he has filled the last issue with villains.

## The twist: the panel is the arena

A run is one issue of eight pages (about ten minutes). Every page has two halves.

- **Splash page** (about 35 s): the whole city is inked. Go far: rescue civilians, find comic stashes, find colour plates.
- **Tight panel** (about 35 s): the page is cut down to one small panel somewhere in the city. Everything outside it
  is the **gutter**: blank paper and pencil lines. Standing in the gutter erases you. Panels slide, shrink, tilt and split.

Between pages you pick one of two **Editor's Notes**, each a boon with a catch.
The world starts badly printed, with washed-out colour. Four hidden **colour plates** (cyan, magenta, yellow, key) each
give a permanent boost for the run and put that ink back into the whole picture.
On page eight The Editor steps into the panel himself.

Controls: move, aim, leap (dash), and an ultimate that charges with kills and rescues.
The hero always faces the cursor, never the way they walk. Powers fire on their own timers but go where the hero aims,
and miss if nobody is there. Every hero but Gran Granite starts with an aimed power. Orbit Shields, Ground Pound
and Sidekicks need no aim: they cover your back.

## Look

2.5D: flat, crisp, ink-outlined cut-out characters standing in a real-time 3D city with toon shading, Ben-Day dot
shadows and ink lines. Silver-age superhero comic, 1960s print, bold primaries, slightly funny, all ages.
All characters are original. Nothing may resemble a Marvel, DC or other existing character (no bat, spider, S-shield,
star-spangled shield, green-skinned bruiser, red/blue web suit, and so on).

| Role | Colour |
|---|---|
| Ink (outlines) | `#14121f` |
| Paper (gutter, UI) | `#f4ead2` |
| Cyan / Magenta / Yellow | `#19b5e0` / `#e8317a` / `#ffd12e` |
| Hero red / hero blue | `#e5322d` / `#2f4fd0` |
| Street / sidewalk / park | `#5b6078` / `#a9a6b4` / `#5fa35a` |
| Villain purple / villain green / villain orange | `#6b3fa0` / `#9ccc3c` / `#f0802a` |

Readability rule: heroes are red, gold, cyan and white and carry an extra white sticker outline outside the ink line.
Villains are purple, acid green and orange, with no white outline.
In a crowd the eye should find, in order: the hero and their aim, villains and their warnings, then everything else.
Later pages get harder through stronger villains, not bigger crowds: `PageDef.quota` stays at 60 or below, and
`PageDef.strength` sets how many ordinary villains each one stands for in health, damage and drops.
The city keeps its full colour: make room by fading effects, never by dulling the world.
A villain under constant fire blinks instead of staying white. Red belongs to warnings.
Magenta edged in white and ink is the aim: the crosshair, and an arrow by the hero with dots out to it, drawn over
everything. Whatever is not a warning stays faint: the hero's shots, shields, beams, swooshes, shock rings and bursts are
see-through (`Fx.SHOW_ALPHA`, `power.gdshader`) and ink splats barely show. Scraps are small and stack when they fall close
together, and at most 12 small damage numbers show at once. Villains and shots cast no long shadow. Warnings and enemy fire
stay fully opaque. `tests/gallery.sh <folder> 1600 900 clutter_moth` measures how much of the picture effects cover.

World scale: 1 unit = 1 m. The camera looks down at about 50 degrees; roughly 40 m of street is visible across a 1600 px screen.

## Asset contracts

### Sprites: `assets/sprites/<name>.png`

RGBA atlas, 128 px per metre (one 4K screen pixel or better at play distance), smooth antialiased edges, straight alpha, colour bled under transparent edge pixels
(no dark or white fringes when mipmapped). 8 columns = 8 looping frames, rows as listed.
Except for the four playable heroes, the character always faces screen-RIGHT; the game mirrors for left. "front" = 3/4 view moving right and towards the
camera; "back" = 3/4 view moving right and away. Orthographic render pitched 35 degrees down. The ground contact point is
at pixel (cell/2, cell-32) in every frame. Shading is baked: flat two- or three-tone cel shading, light from the upper
left, ink outlines about 5 px outside and thinner inside lines. No cast shadow in the image.
Heroes also get a 6 px white sticker outline outside the ink.
The four playable heroes turn with the mouse, so their atlas has 24 rows, one view every 15 degrees: row 0 faces the
camera, row 6 screen right, row 12 away, row 18 screen left. They are never mirrored. Along each row, 8 columns
at a time: walk, idle, dash. Captain Halftone and The Night Moth fly, so theirs are hover, dash: upright with legs hanging, whether
moving or not. The dash (leap) plays once and turns the whole body the way it goes: Halftone flat out behind one fist, the Moth a
flat glider with wings raked back, Ampere a lunge with arms thrown back, Granite a battering ram behind both fists. The game adds the height above the street.

| name | cell px | rows | subject |
|---|---|---|---|
| halftone | 384 | 24 directions | Captain Halftone: classic caped powerhouse, big chin, red suit, gold gloves, boots and belt, white cape printed with cyan Ben-Day dots, solid block "H" on the chest |
| ampere | 384 | same 24 | Lady Ampere: electric hero, cyan and white suit with yellow bolt lines, swept-up lightning-shaped yellow hair, crackling fists |
| moth | 384 | same 24 | The Night Moth: masked detective in cream and rust, feathery antennae, scalloped moth-wing cape with eyespots, glowing goggles |
| granite | 384 | same 24 | Gran Granite: tiny old lady made of stone, huge rocky fists, hair bun, cardigan in gold, reading glasses, slippers |
| goon | 384 | walk front, walk back | hired thug, domino mask, purple striped shirt, flat cap, club |
| ninja | 320 | 2 | small fast acid-green ninja, trailing scarf, running lean |
| robot | 384 | 2 | boxy tin henchbot, one orange eye, stompy, ray-gun arm |
| jetgoon | 384 | 2 | goon in orange helmet with a jetpack, hovering 0.8 m up, flame flicker |
| slime | 320 | 2 | acid-green toxic blob with grumpy eyes, hopping squash and stretch |
| fuse | 320 | 2 | round walking bomb-man, orange and black, lit fuse, panicked eyes |
| brute | 512 | 2 | 3 m purple mutant wrestler, tiny head, giant arms, orange trunks and mask |
| blank | 384 | 2 | unfinished pencil-sketch humanoid: paper white, blue construction lines, scribbled hatching, no face, only an X-guideline |
| civilian | 384 | cower loop front, cheer loop front | ordinary citizen in a hat and coat, waving for help / cheering |
| sidekick | 256 | walk front, walk back | tiny caped kid hero, too-big helmet, slingshot |
| primate | 768 | walk front, walk back, attack front | Professor Primate, boss: 4.5 m cyborg gorilla in a lab coat, glass brain dome, tesla gauntlets |
| tyrant | 768 | same 3 | The Tin Tyrant, boss: 5 m art-deco robot king, riveted purple and brass, crown of antennae, furnace grin |
| editor | 896 | same 3 | The Editor, final boss: 6 m towering gaunt man in a black suit and visor, sleeve garters, giant blue pencil as a lance, pink eraser block in the other hand, red ink stains, cruel smile |

### Portraits: `assets/portraits/<name>.png`

2048x2048 RGBA, transparent background, dramatic three-quarter hero or villain bust-to-thigh pose from the same models,
same cel shading and ink, for: halftone, ampere, moth, granite, primate, tyrant, editor.
Plus `cover.png`, 3840x2160, opaque: title-screen key art. Captain Halftone leaping towards the viewer with cape out,
the other three heroes behind, The Editor looming huge above the skyline, radiating sunburst and Ben-Day dots.
Leave the left 40 percent calmer for the title and menu. No text in the image.

### Brand: `assets/brand/<name>.png`

RGBA, transparent, white sticker outline. Built by `tools/props/logo.py`.
- `logo` (1600x980): SPLASH in yellow bursting out of a comic panel, PAGE in red on the paper below it, a turning page
  corner and a magenta ink splash behind.
- `cursor_aim`, `cursor_glove` (256x256): the mouse cursor during play (a hollow magenta crosshair) and in every menu (a hero's
  glove). `ui/mouse_cursor.gd` sizes them to the window, times the player's own setting for each. Built by `tools/props/cursors.py`.
- `icon` (512x512): the same page with only the S. App and window icon.

### Props: `assets/props/<name>.glb`

Low poly, flat shaded, vertex colours only (exported as COLOR_0), no textures, origin at ground contact centre, front
facing +Z, +Y up in Godot. The game applies its own toon and dot shader and draws the ink lines, so model clean shapes with
bold colour blocking and no fine noise. Materials whose name contains `glow` are emissive.

| name | size | notes |
|---|---|---|
| building_a .. building_f | 12 m wide, 10 m deep, 12 to 30 m tall | six varied silver-age city buildings: brownstone, art-deco tower, brick walk-up with fire escape and water tower, glass bank, theatre with blank marquee, newspaper office with a globe |
| car, taxi, police, van | 4.2 to 5 m | 1950s to 60s shapes |
| statue | 5 m | fountain with a heroic statue, centrepiece of the plaza |
| hydrant, bench, lamp, trash, mailbox, phonebooth, newsstand, hotdog, barrier, dumpster, trafficlight, planter | real size | street furniture |
| tree_a, tree_b | 3 to 4 m | chunky cartoon trees |
| longbox | 1.4 m | white cardboard comic long box with colourful comics inside, separate child node `lid` hinged at the back |
| disc | 0.7 m | moth-shaped throwing disc lying flat, origin at centre |
| shield | 1 m | upright round energy shield, facing +Z, origin at centre; a sunburst design |
| inkbomb | 0.5 m | round glass ink bottle bomb, origin at centre |
| star | 0.4 m | slingshot star, flat, origin at centre |
| fist | 1.2 m | giant glove fist flying towards -Z, origin at centre |

### Icons: `assets/icons/<name>.png`

512x512 RGBA, transparent, comic style: bold ink outline, flat cel colours, thin white sticker border, readable at 44 px.

- weapons: punch, laser, bolt, disc, shield, stomp, inkbomb, sidekick
- evolutions (a grander version of the same thing): knockout, redeye, thunderhead, swarm, bulwark, tectonic, blackflood, duo
- passives: muscle (protein shake), cape, armor (padded tights), battery, magnifier, multiverse (folded map with portals),
  healing (glowing heart cell), goggles
- pins: aftershock, heart (Second Wind), live_wire
- drops: collectors_edition, flash_cell, fan_mail
- shop: training, vitamins, spandex, coffee, sneakers, glove, reroll, sequel (resurrection), agent (Fan Club pennant), royalty
- notes: villains, monochrome, rushed, crowd, bigpanel, doubleink, foil, crossover
- plates: plate_c, plate_m, plate_y, plate_k (printing plates in their colour)
- misc: ink, hotdog, longbox, skull, lock, coin, leap, ult, civilian, star_full, star_empty
- ultimates, one per hero on the same jagged blast as `ult`: ult_halftone (inks bursting off the page), ult_ampere (dead bulb with a
  bolt in it), ult_moth (street lantern ringed by moth discs), ult_granite (stone fist cracking the street)

### Drops: `assets/drops/scraps.png`

1024x512 RGBA atlas of 256 px cells: the torn bits of comic that villains leave behind, worth ink (experience).
Top row: four small cyan scraps. Bottom row: two magenta panels, two yellow foil covers. White ripped paper edge inside a
bold ink outline, no white border outside it. Must read at 40 px. Built by `tools/props/scraps.py`; the shader adds the foil.
Picking up a foil cover pops a small KRAK!

### Words: `assets/words/<name>.png`

1024x640 RGBA, transparent: hand-lettered comic sound effects on a jagged burst, using `assets/fonts/Bangers-Regular.ttf`
warped, skewed and outlined, each different: pow, bam, zap, krak, wham, thoom, biff, splat, fwoosh, crunch, kaboom, rescued.

### Audio: `assets/audio/music/*.ogg`, `assets/audio/sfx/*.wav`

Music (seamless loops, 44.1 kHz stereo, about -16 LUFS). Style: 1960s superhero TV theme and spy jazz. Surf guitar, brass
stabs, walking bass, bongos, Hammond organ, drum kit.
- `menu`: swaggering mid-tempo theme that states the main motif
- `run_splash` and `run_tight`: SAME tempo, key, bar count and exact sample length, played together and crossfaded.
  splash = groovy and open, bass, bongos, vibes, sparse guitar. tight = full kit, driving bass, brass, urgency.
  Each must work alone and in sync. 90 s or longer.
- `boss`: fastest and heaviest, organ and low brass, menace. 60 s or longer.
- `victory`, `defeat`: 6 to 10 s stings, no loop.

SFX (mono 44.1 kHz 16-bit, peak -3 dBFS, trimmed, no clicks; short sounds that fire often must be soft and unfatiguing):
punch, laser, zap, disc, shield, stomp, inkbomb_throw, inkbomb_splat, star, hit (enemy hit, very short), kill (soft pop),
hurt (player), leap (cape whoosh), ult_ready, ult (huge), ink (pickup, pitched up in code), coin, heal, levelup,
longbox_open, evolve (grand), plate (printing press thunk and shimmer), rescue (crowd cheer), help (recorded voice shouting "Help! Help me!"),
panel_warn (tense three-hit stab, 1.5 s), panel_close (heavy paper slam), panel_open (big paper whoosh and brass),
page_turn, erase (rubbing, loopable 1 s), explosion, boss_intro (brass sting), boss_slam, boss_shot, pencil (scratch slash),
ui_move, ui_select, ui_back, buy, revive
