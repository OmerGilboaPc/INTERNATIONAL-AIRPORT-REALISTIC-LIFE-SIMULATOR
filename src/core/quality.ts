// Graphics presets and device detection.
export type Tier = 'low' | 'medium' | 'high' | 'ultra';
export interface Quality { tier: Tier; dpr: number; scale: number; msaa: number; ao: 0 | 1 | 2; bloom: boolean; grain: boolean; shadow: number; nearR: number; far: boolean; mirror: number; probe: number; tex: number; aniso: number; people: number; lod: number; view: number; }
export const PRESETS: Record<Tier, Quality> = {
  low: { tier: 'low', dpr: 1, scale: .8, msaa: 0, ao: 0, bloom: true, grain: false, shadow: 1024, nearR: 22, far: false, mirror: 0, probe: 64, tex: .5, aniso: 2, people: 90, lod: .55, view: 1500 },
  medium: { tier: 'medium', dpr: 1.25, scale: .9, msaa: 2, ao: 1, bloom: true, grain: true, shadow: 1536, nearR: 26, far: true, mirror: .34, probe: 128, tex: 1, aniso: 4, people: 160, lod: .8, view: 2600 },
  high: { tier: 'high', dpr: 1.5, scale: 1, msaa: 4, ao: 2, bloom: true, grain: true, shadow: 2048, nearR: 30, far: true, mirror: .5, probe: 128, tex: 1, aniso: 8, people: 240, lod: 1, view: 4000 },
  ultra: { tier: 'ultra', dpr: 2, scale: 1, msaa: 4, ao: 2, bloom: true, grain: true, shadow: 4096, nearR: 34, far: true, mirror: .75, probe: 256, tex: 1, aniso: 16, people: 320, lod: 1.5, view: 6000 },
};
export const isTouch = () => matchMedia('(pointer: coarse)').matches || navigator.maxTouchPoints > 1 && !matchMedia('(pointer: fine)').matches;
export function detect(): Tier {
  const g = document.createElement('canvas').getContext('webgl2'); let n = ''; if (g) { const e = g.getExtension('WEBGL_debug_renderer_info'); n = String(e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER)).toLowerCase(); g.getExtension('WEBGL_lose_context')?.loseContext(); }
  if (/swiftshader|llvmpipe|software|basic render/.test(n)) return 'low'; if (isTouch()) return /apple|adreno \(tm\) [78]|mali-g7[1-9]|immortalis/.test(n) ? 'medium' : 'low';
  if (/rtx|radeon rx [67]|radeon pro|apple m[1-9]|arc\(tm\) a7/.test(n)) return 'high'; if (/intel|uhd|iris|vega|mali|adreno/.test(n)) return 'medium'; return 'high';
}
