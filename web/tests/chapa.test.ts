import { describe, expect, it } from "vitest";
import { darken, initials, lettering, luminance } from "@/lib/chapa";
import type { Club } from "@/lib/types";

const club = (kit: Club["kit"], ...colors: string[]): Club => ({ name: "Club", kit, colors });

describe("chapa", () => {
  it("saca las iniciales", () => {
    expect(initials("Lamine Yamal")).toBe("LY");
    expect(initials("Virgil van Dijk")).toBe("VD");
    expect(initials("Pedri")).toBe("PE");
  });

  it("calcula la luminancia entre 0 y 1", () => {
    expect(luminance("#000000")).toBe(0);
    expect(luminance("#FFFFFF")).toBeCloseTo(1);
    expect(darken("#FFFFFF", 0.5)).toBe("#808080");
  });

  it("escribe en oscuro sobre camisetas claras y en blanco sobre oscuras", () => {
    expect(lettering(club("solid", "#FFFFFF", "#C5A85A")).fill).toBe("#14231B");
    expect(lettering(club("stripes", "#004D98", "#A50044")).fill).toBe("#FFFFFF");
  });

  it("en una camiseta lisa no cuenta el ribete", () => {
    expect(lettering(club("solid", "#DC052D", "#FFFFFF")).fill).toBe("#FFFFFF");
  });
});
