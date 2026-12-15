import { describe, expect, it } from "vitest";
import {
  dodge,
  filterPlayers,
  formatConditions,
  normalize,
  parseConditions,
  playerPath,
  searchPlayers,
  shortName,
  sortPlayers,
  traits,
  type Filters,
} from "@/lib/players";
import type { Metric, Player } from "@/lib/types";

const METRICS = ["npxg", "yellow_cards"];

const player = (name: string, changes: Partial<Player> = {}): Player => ({
  id: `tm-${name}`,
  slug: name.toLowerCase(),
  name,
  nat: "España",
  season: 2025,
  club: "131",
  clubs: ["131"],
  league: "ESP1",
  pos: "EXT",
  age: 22,
  matches: 30,
  starts: 28,
  minutes: 2000,
  goals: 10,
  assists: 5,
  value: 20e6,
  raw: [0.5, 0.1],
  adj: [0.4, 0.12],
  pct: [90, 60],
  pct_league: [88, 55],
  rel: [0.8, 0.5],
  ...changes,
});

const ANY: Filters = {
  text: "",
  pos: null,
  league: null,
  maxAge: null,
  minMinutes: 0,
  maxValue: null,
  conditions: [],
};
const names = (players: Player[]) => players.map((p) => p.name);

describe("búsqueda por nombre", () => {
  it("ignora acentos, mayúsculas y letras especiales", () => {
    expect(normalize("Martin Ødegaard")).toBe("martin odegaard");
    expect(names(searchPlayers([player("Martin Ødegaard")], "ODEGAARD"))).toEqual(["Martin Ødegaard"]);
  });

  it("pone antes a quien empieza así y, entre iguales, al que más juega", () => {
    const list = [
      player("Ana Garcíapérez", { minutes: 3000 }),
      player("Luis García", { minutes: 100 }),
      player("García Uno", { minutes: 200 }),
      player("García Dos", { minutes: 900 }),
    ];
    expect(names(searchPlayers(list, "garcia"))).toEqual([
      "García Dos",
      "García Uno",
      "Ana Garcíapérez",
      "Luis García",
    ]);
  });

  it("no devuelve nada sin texto", () => {
    expect(searchPlayers([player("Pedri")], "  ")).toEqual([]);
  });
});

describe("filtros", () => {
  const young = player("Joven", { age: 19, value: 5e6 });
  const unknown = player("Sin datos", { age: null, value: null });
  const short = player("Suplente", { minutes: 200, pct: [null, null] });
  const all = [player("Titular"), young, unknown, short];

  it("sin filtros salen todos", () => {
    expect(filterPlayers(all, METRICS, ANY)).toHaveLength(4);
  });

  it("quien no tiene edad o valor no cumple un máximo", () => {
    expect(names(filterPlayers(all, METRICS, { ...ANY, maxAge: 20 }))).toEqual(["Joven"]);
    expect(names(filterPlayers(all, METRICS, { ...ANY, maxValue: 10e6 }))).toEqual(["Joven"]);
  });

  it("una condición de percentil deja fuera a quien no tiene percentil", () => {
    const conditions = [{ metric: "npxg", min: 80 }];
    expect(names(filterPlayers(all, METRICS, { ...ANY, conditions }))).not.toContain("Suplente");
  });
});

describe("orden", () => {
  const list = [
    player("A", { adj: [0.2, 0.3], age: 30 }),
    player("B", { adj: [0.6, 0.1], age: null }),
    player("C", { adj: [null, 0.2], age: 20 }),
  ];

  it("de mejor a peor, con los huecos al final en los dos sentidos", () => {
    expect(names(sortPlayers(list, METRICS, "npxg", false, false))).toEqual(["B", "A", "C"]);
    expect(names(sortPlayers(list, METRICS, "npxg", false, true))).toEqual(["A", "B", "C"]);
  });

  it("si menos es mejor, el primero es el menor", () => {
    expect(names(sortPlayers(list, METRICS, "yellow_cards", true, false))).toEqual(["B", "C", "A"]);
    expect(names(sortPlayers(list, METRICS, "age", true, false))).toEqual(["C", "A", "B"]);
  });
});

describe("URL", () => {
  it("guarda y recupera las condiciones, y descarta las que no valen", () => {
    const conditions = [{ metric: "npxg", min: 80 }];
    expect(parseConditions(formatConditions(conditions), METRICS)).toEqual(conditions);
    expect(parseConditions("npxg:0,robos:80,npxg:abc,", METRICS)).toEqual([]);
    expect(parseConditions(null, METRICS)).toEqual([]);
  });

  it("la dirección de la ficha lleva el nombre y el id", () => {
    expect(playerPath({ id: "tm-937958", slug: "lamine-yamal" })).toBe("/jugador/lamine-yamal-937958/");
    expect(playerPath({ id: "us-12", slug: "otro" })).toBe("/jugador/otro-us-12/");
  });
});

describe("chapas en la misma tira", () => {
  it("separa las que se pisan y respeta el orden de los jugadores", () => {
    expect(dodge([99, 98, 50], 6)).toEqual([0, 1, 0]);
    expect(dodge([97, 99, 98], 6)).toEqual([0, 1, 2]);
    expect(dodge([null, 40], 6)).toEqual([0, 0]);
  });
});

describe("resumen de la ficha", () => {
  const metric = (label: string, changes: Partial<Metric> = {}): Metric => ({
    label,
    description: "",
    category: "Finalización",
    scope: "campo",
    decimals: 2,
    lower_is_better: false,
    ...changes,
  });
  const keys = ["a", "b", "c", "d", "e"];
  const metrics = {
    a: metric("A"),
    b: metric("B"),
    c: metric("C"),
    d: metric("Amarillas", { lower_is_better: true }),
    e: metric("Paradas", { scope: "POR" }),
  };
  const season = player("Pedri", {
    pos: "MC",
    pct: [99, 95, 10, 98, 99],
    rel: [0.6, 0.1, 0.5, 0.9, 0.9],
  });

  it("solo cifras fiables, de su puesto y que digan cómo juega", () => {
    expect(traits(season, keys, metrics)).toEqual({
      best: [{ key: "a", pct: 99 }],
      worst: [{ key: "c", pct: 10 }],
    });
  });

  it("nada si todo está cerca de la media", () => {
    const average = { ...season, pct: [50, 60, 40, 50, 50] };
    expect(traits(average, keys, metrics)).toEqual({ best: [], worst: [] });
  });
});

describe("nombre corto", () => {
  it("el apellido, o el nombre entero si es una sola palabra", () => {
    expect(shortName("Lamine Yamal")).toBe("Yamal");
    expect(shortName("Virgil van Dijk")).toBe("van Dijk");
    expect(shortName("Pedri")).toBe("Pedri");
    expect(shortName("Vinicius Júnior")).toBe("Vinicius Júnior");
  });
});
