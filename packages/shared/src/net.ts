import type { FxEvent, InputEvent } from './types';
import type { Snapshot } from './sim/snapshot';

// Giao thức WebSocket giữa client và Durable Object.
export type ClientMsg =
  | { m: 'join'; name: string; champ: string }
  | { m: 'input'; ev: InputEvent };

export type ServerMsg =
  | { m: 'welcome'; you: string; hz: number }
  | { m: 'state'; s: Snapshot; fx: FxEvent[] };
