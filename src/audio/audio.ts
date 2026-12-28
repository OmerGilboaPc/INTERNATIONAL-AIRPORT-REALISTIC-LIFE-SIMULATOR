import * as THREE from 'three';
import type { Game } from '../game';
export class Sound { constructor(private g: Game) { } start() { void this.g; } volume(_v: number, _voice: boolean) { } play(_k: string, _p?: { x: number; y: number; z: number }) { } speak(_s: string, _f: boolean, _clip: string) { } update(_dt: number) { void THREE; } }
