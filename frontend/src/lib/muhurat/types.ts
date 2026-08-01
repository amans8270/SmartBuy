export type City = {
  id: string;
  name: string;
  lat: number;
  lng: number; // decimal degrees, positive east
};

export type Planet =
  | "Sun"
  | "Moon"
  | "Mars"
  | "Mercury"
  | "Jupiter"
  | "Venus"
  | "Saturn";

export type Favor = "favorable" | "neutral" | "caution";

export type Span = { start: Date; end: Date };

export type Hora = Span & { planet: Planet; favor: Favor };

export type BlockKind = "best" | "ok" | "caution" | "avoid";

export type TimeBlock = Span & {
  kind: BlockKind;
  label: string;
  detail?: string;
};

export type MuhuratStatus = {
  kind: BlockKind;
  label: string;
  detail: string;
  until: Date;
};

export type PanchangDay = {
  /** IST calendar date this panchang describes, e.g. 2026-08-03. */
  date: string;
  city: City;
  sunrise: Date;
  sunset: Date;
  /** Length of daylight in minutes. */
  dayLengthMin: number;
  vara: { weekday: number; lord: Planet; name: string };
  tithi: { index: number; name: string; paksha: "Shukla" | "Krishna" };
  nakshatra: { index: number; name: string };
  rahu: Span;
  yama: Span;
  gulika: Span;
  abhijit: Span;
  /** 24 planetary hours from today's sunrise to tomorrow's sunrise. */
  horas: Hora[];
  /** Colour-classified segments across market session 09:15–15:30 IST. */
  marketTimeline: TimeBlock[];
};

export const MURAT_DISCLAIMER =
  "For cultural insight only. SmartBuy's engine trades on its own logic and does not use muhurat timing.";
