// ============================================================================
//  led_dither.h -- delta-sigma dithering for the WS2812/SK6812 colon LEDs
//
//  Turns a 0..1 level into 8-bit R, G, B and carries the rounding error to the
//  next frame, so levels between two steps come out right on average. Call it
//  once per LED per frame, about 1000 frames a second.
//
//  Every LED and colour rounds at its own point (its phase). With a shared
//  phase, equal LEDs flash in the same frame: at R = 0.2 of a step, two amber
//  dots at 500 Hz gave a 40 Hz flicker about as strong as the light itself.
//  At 1 kHz with phases it is a few per cent (simulated).
// ============================================================================
//
//  The lowest steps of these LEDs don't give exactly their share of light, and
//  red, green and blue are off by different amounts, so a colour shifts as it
//  gets dim. loss[] is how much light a lit step falls short by, as a fraction
//  of one step (negative = too much). The carried error counts the light really
//  given, so the average comes out right. Set by eye with calibrate().
#pragma once
#include <Arduino.h>

template <int N> struct LedDither {
  // Phase difference from one LED to the next. Pick it so the two colon dots
  // end up half a cycle apart: 0.5 for neighbours, 0.25 if one LED is between.
  const float step;
  float err[N][3] = {};
  explicit LedDither(float phaseStep) : step(phaseStep) {}

  void set(int i, float k, const uint8_t rgb[3], const float loss[3], uint8_t out[3]) {
    const float peak = k * max(max(rgb[0], rgb[1]), rgb[2]);
    if (peak < 0.05f) {      // under 50 flashes a second: dark instead
      for (int c = 0; c < 3; c++) { out[c] = 0; err[i][c] = 0; }
      return;
    }
    for (int c = 0; c < 3; c++) {
      // A trace colour would flash too slowly on its own, so leave it out.
      if (rgb[c] * k < 0.018f) { out[c] = 0; err[i][c] = 0; continue; }
      float phase = i * step + c / 3.0f;
      phase -= (int)phase;
      const float ideal = rgb[c] * k + err[i][c];
      const float v = ideal + phase;
      out[c] = (v <= 0) ? 0 : (v >= 255) ? 255 : (uint8_t)v;
      // At full scale there is nothing to carry; keep the error bounded.
      const float light = out[c] ? out[c] - loss[c] : 0.0f;
      err[i][c] = constrain(ideal - light, -2.0f, 2.0f);
    }
  }

  // Calibration view, both LEDs at the same very low average light. dim gets it
  // the normal way, from steps 0 and 1. ref gets rarer, brighter flashes, where
  // the same loss shows less. The loss is right when the two look alike.
  // which: 0-2 = red, green, blue; 3 = the colour in rgb. level: average light
  // of the strongest colour, in steps; below 0.3 ref shows no difference.
  // The LEDs pulse at a rate of their own (about 1.2 kHz for the SK6812), so a
  // flash one frame long holds one pulse or two and visibly wobbles. Two frames
  // at 100-125 Hz were the steadiest in simulation; one frame at 62 Hz flickered.
  void calibrate(int ref, int dim, int which, float level, const uint8_t rgb[3],
                 const float loss[3], uint8_t out[][3]) {
    static uint8_t frame = 0;
    uint8_t c[3];
    for (int j = 0; j < 3; j++) c[j] = (which == 3) ? rgb[j] : (which == j) ? 255 : 0;
    const uint8_t peak = max(max(c[0], c[1]), c[2]);
    if (!peak) return;
    const float k = level / peak;
    for (int j = 0; j < 3; j++) if (c[j] * k < 0.018f) c[j] = 0;   // same colours in both
    const uint8_t every = (level < 0.4f) ? 10 : 8, wide = 2;
    set(dim, k, c, loss, out[dim]);
    if (++frame >= every) frame = 0;
    if (frame < wide) set(ref, k * every / wide, c, loss, out[ref]);
  }
};
