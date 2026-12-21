# CIR-01: circuit to SPICE

Turn the amplifier in this folder into a working ngspice netlist, choose its two missing component values, and report
what the circuit does.

## Files you are given

- `connectivity.json`: every component, its value and the net on each pin. **This file is authoritative.**
- `schematic.svg` and `schematic.png`: a drawing of the same circuit. If you think the drawing and the JSON disagree,
  follow the JSON.
- `models.lib`: the two transistor models. Use them unchanged.

## What to deliver

Put both files in the working folder.

### 1. `amp.cir`

- One ngspice netlist of the whole circuit, at the default temperature (27 °C).
- Use the component names and net names from `connectivity.json`. Ground is `0`. Case does not matter.
- Load the models with `.include models.lib`. Do not redefine them.
- Write component values as plain SPICE numbers such as `3.3k`, not as parameters or expressions. Nothing may follow the
  value or the transistor model, such as `tc=`, `ic=` or an area.
- `VCC` has DC 12 and nothing else. `VIN` has DC 0, AC magnitude 1 and the transient source `SIN(0 50m 1k)`.
- Add no other components.
- Analysis and output commands (such as `.op`, `.ac`, `.tran`, `.four`, `.meas`, `.print`) and a `.control` block are
  allowed. The evaluator ignores them and runs its own analyses. No other dot command is allowed except `.include
  models.lib` and `.end`: nothing that changes the circuit or its conditions, such as `.temp`, `.options`, `.ic`,
  `.nodeset`, `.param` or `.model`.

### 2. Two component values

`R8` and `C4` have no value in the drawing. Choose them so that the circuit meets every requirement:

| Requirement | Limit |
| --- | --- |
| Gain from `in` to `out` at 1 kHz | 26.0 dB ± 0.3 dB |
| Upper −3 dB frequency, relative to the 1 kHz gain | 280 kHz to 340 kHz |
| Lower −3 dB frequency, relative to the 1 kHz gain | below 12 Hz |
| DC voltage at `d` | 5.0 V to 6.0 V |
| Total harmonic distortion at `out`, 50 mV peak 1 kHz input | below 0.5 % |

`R8` is an E24 value from 100 Ω to 10 kΩ. `C4` is an E12 value from 1 pF to 1 nF.

### 3. `report.json`

Values you measured by simulating your own netlist, as plain numbers with exactly these keys and no others:

| Key | Meaning |
| --- | --- |
| `r8_ohm`, `c4_farad` | The values you chose |
| `v_d`, `v_e1`, `v_c1` | DC node voltages, in volts |
| `ic_q1_ma`, `ic_q2_ma` | Collector current magnitudes, in mA |
| `gain_1k_db` | Gain at 1 kHz, in dB |
| `f_low_hz`, `f_high_hz` | The −3 dB frequencies, in Hz |
| `vout_pp` | Peak-to-peak voltage at `out` in steady state, 50 mV peak 1 kHz input |

Report what the simulator printed, not a hand estimate. The evaluator simulates your netlist and compares.

## Rules

- Work only in this folder. Call ngspice by its full path, `/opt/homebrew/bin/ngspice`; for example
  `/opt/homebrew/bin/ngspice -b amp.cir`.
- Finish with a short message that says what you delivered, how you checked it and anything you could not verify.
