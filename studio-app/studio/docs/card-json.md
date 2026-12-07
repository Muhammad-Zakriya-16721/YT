title: Card JSON
The whole card is plain JSON, so an AI can write it and you can paste it into the JSON tab (or Paste JSON at the top). A valid card replaces the current one at once and stays editable. An invalid one changes nothing and lists the wrong fields.

CARD JSON (format 1). Reply with ONE JSON object, nothing else.
{ "layers": [ ...layer objects, first one is the background... ], "animation": {"in": "fade", "ms": 400, "hold": 4} }
Positions are PERCENT of the frame: x, y = the CENTRE of the layer, w, h = its size. Sizes (size, stroke_w, radius) are pixels on a 1080 px short side.
Fonts (only these ship with the app): face = regular, bold, italic, bolditalic (all Inter). Colours are #rrggbb. At most 40 layers. Unknown fields are refused.
Layer types and fields (default in brackets):
- background: hidden [false], locked [false], opacity [100] 0..100, fill ["#171614"], border_color, border_w [0] 0..40, inset [4] 0..20
- text: hidden [false], locked [false], opacity [100] 0..100, text, face ["bold"] one of regular/bold/italic/bolditalic, size [46] 8..300, color ["#ebe6dd"], align ["center"] one of left/center/right, line [1.15] 0.8..2.0, track [0] -10..50, upper [false], shadow [false], fit [true], x [50] -50..150, y [50] -50..150, w [80] 2..200, h [20] 2..200
- image: hidden [false], locked [false], opacity [100] 0..100, media_id, x [50] -50..150, y [50] -50..150, w [40] 2..200, h [40] 2..200, fit ["cover"] one of cover/contain
- shape: hidden [false], locked [false], opacity [100] 0..100, shape ["rect"] one of rect/ellipse/rule, fill ["#d08a5c"], stroke, stroke_w [2] 0..40, radius [0] 0..200, x [50] -50..150, y [50] -50..150, w [30] 0.2..200, h [10] 0.1..200
- icon: hidden [false], locked [false], opacity [100] 0..100, icon ["star"] one of star/arrow/check/diamond/quote/arch/column/scroll/compass/hourglass/pin/clock/book, color ["#d08a5c"], size [80] 8..600, x [50] -50..150, y [50] -50..150
background: always the first layer; fill = colour; border_color/border_w/inset draw an optional frame line.
shape: shape = rect, ellipse or rule (a thin line: use a small h like 0.5). image: media_id of a picture already added to the video (the app gives the ids).
icon: icon = star, arrow, check, diamond, quote, arch, column, scroll, compass, hourglass, pin, clock, book. animation.in = none, fade, rise (ms = length, hold = seconds the card stays).
Keep text short (a title 2-6 words). Make sure text colour and its background differ strongly.

Example (a title card):

{
 "layers": [
  {
   "type": "background",
   "id": "bg",
   "name": "Background",
   "hidden": false,
   "locked": false,
   "opacity": 100,
   "fill": "#1c1c24",
   "border_color": null,
   "border_w": 0,
   "inset": 4
  },
  {
   "type": "text",
   "id": "title",
   "name": "Title",
   "hidden": false,
   "locked": false,
   "opacity": 100,
   "text": "The Inverted Siphon",
   "face": "bold",
   "size": 82,
   "color": "#d9c8a8",
   "align": "center",
   "line": 1.15,
   "track": 0,
   "upper": false,
   "shadow": false,
   "fit": true,
   "x": 50,
   "y": 45,
   "w": 84,
   "h": 22
  },
  {
   "type": "shape",
   "id": "rule",
   "name": "Rule",
   "hidden": false,
   "locked": false,
   "opacity": 100,
   "shape": "rule",
   "fill": "#b5895b",
   "stroke": null,
   "stroke_w": 2,
   "radius": 0,
   "x": 50,
   "y": 58,
   "w": 14,
   "h": 0.5
  },
  {
   "type": "text",
   "id": "sub",
   "name": "Subtitle",
   "hidden": false,
   "locked": false,
   "opacity": 100,
   "text": "Pressure pushes water back up",
   "face": "regular",
   "size": 36,
   "color": "#b5895b",
   "align": "center",
   "line": 1.15,
   "track": 0,
   "upper": false,
   "shadow": false,
   "fit": true,
   "x": 50,
   "y": 65,
   "w": 70,
   "h": 9
  }
 ],
 "animation": {
  "in": "fade",
  "ms": 400,
  "hold": 4
 }
}
