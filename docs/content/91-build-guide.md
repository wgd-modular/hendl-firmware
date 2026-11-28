# Build Guide

The hendl kit arrives with every surface-mount part already soldered. What is
left is the through-hole hardware: the power header, the socket for the Pico 2,
and everything you touch on the front panel. At a relaxed pace that is about an
hour. Read the whole chapter once before you heat up the iron.

## Bill of materials

| Ref | Qty | Part | Side |
|---|---|---|---|
| J7 | 1 | Eurorack power header, 2 × 5, 2.54 mm | Back |
| H1, H2 | 2 | Female pin header, 1 × 20, 2.54 mm | Back |
| U8 | 1 | Raspberry Pi Pico 2, with pin headers | Back |
| SW1 – SW3 | 3 | Tactile switch, 6 × 6 mm | Front |
| J1 – J6, J8 – J10 | 9 | Thonkiconn PJ301M-12 jack | Front |
| RV1 – RV6 | 6 | Alpha RD901F 9 mm pot, B100K | Front |
| D3 – D11 | 9 | LED, 3 mm | Front |

Beyond the table you need the hendl front panel with its nuts and washers, six
knobs and a 10-to-16-pin Eurorack power cable.

## Tools

- A temperature-controlled soldering iron with a small chisel tip, set to
  around 330 °C for leaded solder or 360 °C for lead-free
- Flux-core solder, 0.5 – 0.8 mm
- Flush cutters
- A multimeter for the power check
- A nut driver or box spanner for the jack and pot nuts. Pliers slip and
  scratch the panel
- Optional: isopropyl alcohol and an old toothbrush to clean off flux

## Before you start

The board has two sides. The **back** carries all the surface-mount parts and
takes the power header and the Pico 2. The **front** shows the outlines of the
jacks, pots, buttons and LEDs: everything that faces the panel. Each part sits
on one side and is soldered from the other.

One habit carries the whole build: **solder one pin, check the part, then
solder the rest.** Reheating a single joint to straighten a part takes
seconds. Once every pin is soldered, it is a rescue job.

## 1 · Power header

![Back of the board](/docs/assets/assembly/01-power-header.svg)

The power header sits on the back, at the top end of the board. It is an open
2 × 5 pin header without a shroud, so it fits either way round. The board marks
the **−12 V** end with the words **RED STRIPE**. That is where the red stripe
of the ribbon cable goes later.

Seat the header flat against the board, solder one pin from the front, check
that the header sits flush and square, then solder the other nine.

> With no shroud, nothing stops the cable from going on the wrong way round or
> shifted by a row. Every time you connect hendl, check that the red stripe
> lies on **RED STRIPE** and that the plug covers all ten pins.

## 2 · Pico 2 socket

![Back of the board](/docs/assets/assembly/02-pico-headers.svg)

The Pico 2 plugs into two 1 × 20 female headers on the back, its **USB end
towards the power header**. Use the Pico itself as the jig: push both female
headers onto the Pico's pins, set the whole stack into the board and solder the
headers from the front. The two rows end up perfectly parallel, and the Pico
will slide in and out later without force.

Solder one pin at each end of both rows, check that the headers sit flat on the
board, then do the remaining pins. Take the Pico out again. It goes back in at
step 7.

If your Pico 2 came without pins, build the same stack with two 1 × 20 male
headers in between: female headers into the board, male headers into the female
headers, Pico on top. Solder the Pico's 40 pins first, then turn the board over
and solder the female headers.

## 3 · Buttons

![Front of the board](/docs/assets/assembly/03-switches.svg)

Turn the board over. The three mode buttons are the only front parts soldered
before the panel goes on, and they need care: each one has to sit **perfectly
flush** on the board. The height of the button sets how far it stands through
the panel. A tilted one rubs on the edge of its hole and sticks.

Press each switch in until it snaps home. It fits either way round. Solder one
leg from the back, then look at the switch from the side at eye level. If you
see a gap or a tilt, reheat that one joint while pressing the switch down with a
finger. Only when it is flush, solder the other three legs.

![Sitting flush matters](/docs/assets/assembly/switch-flush.svg)

## 4 · Jacks, pots and LEDs

![Front of the board](/docs/assets/assembly/04-front-parts.svg)

Fit the rest of the front parts, but **do not solder them yet**. The panel
holds them in place in the next step, and that is what lines them up.

- **Jacks:** drop all nine into their footprints.
- **Pots:** if your pots have a small anti-rotation tab on the front face,
  snap it off with pliers. The panel has no hole for it. Push each pot in until
  its two side lugs click into the board.
- **LEDs:** the **short leg** goes into the **square pad**. It is the
  cathode, and the LED's rim is flat on that side. The long leg goes into the
  round pad. Leave the LEDs loose for now. They find their height in the next
  step.

![LED polarity](/docs/assets/assembly/led-polarity.svg)

## 5 · Panel on, then solder the front

Lay the panel over the parts so every jack, shaft and button comes through its
hole. Put the washers and nuts on the pots and the nuts on the jacks,
finger-tight first, then snug them with the nut driver. Do not overtighten.

Press each button. It should click and spring back freely. If one rubs, loosen
the nuts, nudge the panel until the button runs clear, and tighten again.

Now lay the module face down on the table. Push each LED up into its panel hole
until its rim stops against the back of the panel. The dome then sits just
proud of the front.

![Panel, parts and board](/docs/assets/assembly/panel-stack.svg)

Solder everything from the back: three pins per jack, three pins and two lugs
per pot, two legs per LED. The pot lugs are big and take a little longer to
heat. Trim the LED legs with the flush cutters.

## 6 · Clean and check

If you used flux, clean it off with isopropyl alcohol and let the board dry.

Look over every joint in good light. A good joint is shiny and shaped like a
small volcano. Look hardest at the 40 socket pins and at the power header,
where neighbouring pins sit close together.

Then measure on the power header with the multimeter in continuity or
resistance mode. On the header, the two pins at each end are the supply rails
and the six in the middle are ground. Neither rail may show a short to ground,
and the two rails may not show a short to each other. A reading that starts low
and climbs is just the capacitors charging, and that is fine.

## 7 · Firmware and Pico 2

A brand-new Pico 2 shows up as a drive named **RP2350** as soon as you plug it
into USB, no button needed. Open the web flasher at
[wgd-modular.github.io/hendl-firmware](https://wgd-modular.github.io/hendl-firmware/)
in Chrome or Edge and click **Flash hendl**, or drag `hendl.uf2` from the
releases page onto the drive (see *Updating the Firmware*).

Unplug the USB cable and push the Pico 2 into its socket on the back of the
board, **USB end towards the power header**. Check that every pin went into a
socket and that nothing is offset by a row.

## 8 · First power-up

With the case switched off, connect the ribbon cable: **red stripe to −12 V**
on both the module and the bus board, with the plug covering all ten pins of
the header. Switch on.

On a fresh firmware every channel starts in **LFO**, looping, with both mode
LEDs off. The output LEDs next to the three outputs start to glow and fade with
the LFOs. Now go through each channel:

1. Turn **Pot 1**. The output LED pulses faster or slower.
2. Turn **Pot 2**. The waveform changes.
3. **Short-press** the button. The two mode LEDs count through the modes.
4. **Long-press** the button. The LEDs flash to confirm the switch to
   triggered.
5. Patch a clock into the **trigger input** and a CV into the **CV input**.
   The channel follows both.

When all three channels pass, put the knobs on and screw the module into your
case. hendl is ready.

## Troubleshooting

| Symptom | Check |
|---|---|
| Nothing lights up | Ribbon cable orientation, Pico 2 seated with its USB end towards the power header, firmware flashed |
| One LED stays dark | LED in the wrong way round. The short leg goes into the square pad |
| A button sticks or does not click | Switch not flush on the board, or the panel pulled sideways. Loosen the nuts and re-seat |
| A pot, jack or input does nothing, or jumps | A pin without solder or a dull, grainy joint on that part. Reheat it |
| The module gets warm | Switch off at once and check the ribbon cable: red stripe on RED STRIPE, all ten pins covered |
