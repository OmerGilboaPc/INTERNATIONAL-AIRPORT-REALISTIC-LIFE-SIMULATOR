// Lighting model shared by every material: baked lightmaps, an irradiance volume, parallax corrected reflections,
// planar floor reflections, a two cascade sun and aerial perspective. Built by patching three's standard shader.
import * as THREE from 'three';

const one3D = () => { const t = new THREE.Data3DTexture(new Uint8Array([128, 128, 128, 255]), 1, 1, 1); t.needsUpdate = true; return t; };
const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); black.needsUpdate = true;

/** Uniforms shared by reference between all programs. */
export const G = {
  uTime: { value: 0 }, uLampE: { value: 1 },
  uDay: { value: new THREE.Color(1, 1, 1) },           // multiplier of the baked daylight set
  uLamp: { value: new THREE.Color(1, 1, 1) },          // multiplier of the baked lamp set
  uSkyUp: { value: new THREE.Color(0.6, 0.8, 1) },     // open air ambient from above / horizon / ground
  uSkyHz: { value: new THREE.Color(0.8, 0.9, 1) },
  uGround: { value: new THREE.Color(0.3, 0.3, 0.3) },
  uVolA: { value: one3D() as THREE.Data3DTexture }, uVolB: { value: one3D() as THREE.Data3DTexture },
  uVolMin: { value: new THREE.Vector3() }, uVolSize: { value: new THREE.Vector3(1, 1, 1) }, uVolN: { value: new THREE.Vector3(1, 1, 1) },
  uFog: { value: new THREE.Vector4(0.6, 0.7, 0.8, 0.00012) },
  uFogSun: { value: new THREE.Vector4(1, 0.8, 0.6, 0) }, uSunDir: { value: new THREE.Vector3(0, 1, 0) },
  uRefl: { value: black as THREE.Texture }, uReflOn: { value: 0 }, uReflY: { value: 0 }, uReflPass: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) }, uReflLod: { value: 7 },
  uCab: { value: new THREE.Matrix4() }, uCabOn: { value: 0 }, uCVolA: { value: one3D() as THREE.Data3DTexture }, uCVolB: { value: one3D() as THREE.Data3DTexture }, uCVolMin: { value: new THREE.Vector3() }, uCVolSize: { value: new THREE.Vector3(1, 1, 1) }, uCVolN: { value: new THREE.Vector3(1, 1, 1) },   // cabin of the aircraft the player is in or next to
  uApron: { value: black as THREE.Texture }, uApronR: { value: new THREE.Vector4(0, 0, 1, 1) }, uApronOn: { value: 0 },
};

export interface ShadeOpts {
  lm?: { day: THREE.Texture; lamp: THREE.Texture };  // lightmap page
  floor?: boolean;                                     // planar reflections
  nr?: boolean;                                        // normal map packs roughness in blue
  vary?: number;                                       // large scale albedo variation for tiling ground
  glass?: boolean;
  surf?: boolean;                                      // colour, roughness, metalness, tint and glow per vertex
  env?: ZoneEnv;                                       // reflection probe
  outdoor?: boolean;                                   // skip the volume: open air ambient only
  volBias?: number;
  cabin?: boolean;                                     // volume in the moving frame of an aircraft (uniform uCab)
  cabinMix?: boolean;                                  // people and props that may stand in the terminal or in that cabin
  extraVertPars?: string; extraVert?: string; extraFragPars?: string; extraColor?: string; extraEnd?: string; extraNormal?: string;
  uniforms?: Record<string, THREE.IUniform>;
  key?: string;
}
/** A reflection probe: box for parallax correction and mean luminance for specular occlusion. */
export interface ZoneEnv { tex: { value: THREE.Texture | null }; lum: { value: number }; pos: { value: THREE.Vector3 }; min: { value: THREE.Vector3 }; max: { value: THREE.Vector3 }; }
export const makeEnv = (): ZoneEnv => ({ tex: { value: null }, lum: { value: 1 }, pos: { value: new THREE.Vector3() }, min: { value: new THREE.Vector3(-1e5, -1e5, -1e5) }, max: { value: new THREE.Vector3(1e5, 1e5, 1e5) } });

const FRAG_PARS = /* glsl */`
varying vec3 vWPos;
uniform vec3 uDay, uLamp, uSkyUp, uSkyHz, uGround, uVolMin, uVolSize, uVolN, uEnvPos, uEnvMin, uEnvMax, uSunDir;
uniform float uEnvLum, uReflOn, uReflY, uReflPass, uReflLod, uApronOn;
uniform vec4 uFog, uFogSun, uApronR; uniform vec2 uRes;
uniform mediump sampler3D uVolA; uniform mediump sampler3D uVolB;
uniform sampler2D uRefl; uniform sampler2D uApron;
#if defined(CABIN) || defined(CABMIX)
uniform mat4 uCab; uniform float uCabOn; uniform vec3 uCVolMin, uCVolSize, uCVolN; uniform mediump sampler3D uCVolA; uniform mediump sampler3D uCVolB;
vec3 cabVol(vec3 lp, vec3 ln){ vec3 p = clamp((lp + ln * .25 - uCVolMin) / uCVolSize, 0., 1.); vec3 t = (p * (uCVolN - 1.) + .5) / uCVolN; vec4 a = texture(uCVolA, t); vec3 d = texture(uCVolB, t).xyz * 2. - 1.; return a.rgb * max(.12, 1. + dot(d, ln)); }
#endif
#ifdef LM
varying vec2 vLm; uniform sampler2D uLmDay; uniform sampler2D uLmLamp;
#endif
float lum3(vec3 c){ return dot(c, vec3(.2126,.7152,.0722)); }
vec3 openAir(vec3 n){
  vec3 up = mix(uSkyHz, uSkyUp, clamp(n.y, 0., 1.)); vec3 a = mix(up, uGround, clamp(.5 - n.y * .5, 0., 1.));
  if (uApronOn > .001) { vec2 q = (vWPos.xz - uApronR.xy) * uApronR.zw; if (q.x > 0. && q.x < 1. && q.y > 0. && q.y < 1.) { vec3 l = texture2D(uApron, q).rgb; l *= l * 2.; a += l * uApronOn * (.55 + .45 * n.y) * exp(-max(0., vWPos.y - 4.) * .07); } }
  return a;
}
vec3 volume(vec3 n){
  #ifdef OUTDOOR
    return openAir(n);
  #elif defined(CABIN)
    return cabVol((uCab * vec4(vWPos, 1.)).xyz, mat3(uCab) * n);
  #else
  #ifdef CABMIX
    if (uCabOn > .5) { vec3 lp = (uCab * vec4(vWPos, 1.)).xyz, q = (lp - uCVolMin) / uCVolSize; if (q.x > -.08 && q.x < 1.08 && q.y > -.2 && q.y < 1.1 && q.z > -.02 && q.z < 1.02) return cabVol(lp, mat3(uCab) * n); }
  #endif
  vec3 p = (vWPos + n * VOLBIAS - uVolMin) / uVolSize; vec3 e = min(p, 1. - p) * uVolSize;
  float w = smoothstep(0., 2.5, min(min(e.x, e.z), e.y + 1.5));
  vec3 o = openAir(n); if (w <= 0.) return o;
  vec3 t = (p * (uVolN - 1.) + .5) / uVolN; vec4 a = texture(uVolA, t); vec3 d = texture(uVolB, t).xyz * 2. - 1.;
  vec3 v = a.rgb * max(.12, 1. + dot(d, n));
  return mix(o, v, w);
  #endif
}
#ifdef USE_ENVMAP
vec3 envBox(vec3 r){   // parallax corrected lookup inside the probe box
#ifdef CABIN
  { vec3 lp = (uCab * vec4(vWPos, 1.)).xyz; r = mat3(uCab) * r; vec3 a = (uEnvMax - lp) / r, b = (uEnvMin - lp) / r; vec3 m = max(a, b); return normalize(lp + r * max(min(min(m.x, m.y), m.z), .05) - uEnvPos); }
#endif
  vec3 a = (uEnvMax - vWPos) / r, b = (uEnvMin - vWPos) / r; vec3 m = max(a, b); float d = min(min(m.x, m.y), m.z);
  bool inside = all(greaterThan(vWPos, uEnvMin - .4)) && all(lessThan(vWPos, uEnvMax + .4));
  return inside ? normalize(vWPos + r * max(d, .05) - uEnvPos) : r;
}
#endif
`;

const LIGHT_MAPS = /* glsl */`
#if defined( RE_IndirectDiffuse )
  vec3 wN = inverseTransformDirection(geometryNormal, viewMatrix);
  vec3 localE;
  #ifdef LM
    vec3 ld = texture2D(uLmDay, vLm).rgb, ll = texture2D(uLmLamp, vLm).rgb; ld *= ld; ll *= ll; localE = ld * ld * 4. * uDay + ll * ll * 4. * uLamp;
    // micro relief: modulate by how the volume's dominant direction meets the bumped normal
    #ifdef USE_NORMALMAP
      { vec3 gN = inverseTransformDirection(normalize(vNormal) * faceDirection, viewMatrix); localE *= clamp(1. + (dot(wN, vec3(.25,.9,.3)) - dot(gN, vec3(.25,.9,.3))) * .55, .4, 1.6); }
    #endif
  #else
    localE = volume(wN);
  #endif
  irradiance += localE * PI;
#endif
#ifdef OUTDOOR
  { // Foliage: real leaves reflect about two thirds as much red as green, and lose their colour under street lamps.
    vec3 dc = material.diffuseColor; float gr = smoothstep(.04, .5, (dc.g - max(dc.r, dc.b)) / max(dc.g, 1e-3) + .12); dc = mix(dc, dc.g * vec3(.70, .96, .33), gr * .62);
    material.diffuseColor = mix(dc, vec3(.92, 1., .78) * lum3(dc) * .62, gr * .72 * (1. - smoothstep(.02, .22, uDay.g))); }
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
  {
    vec3 rV = reflect(-geometryViewDir, geometryNormal); rV = normalize(mix(rV, geometryNormal, pow4(material.roughness))); vec3 rW = inverseTransformDirection(rV, viewMatrix);
    vec3 er = textureCubeUV(envMap, envMapRotation * envBox(rW), material.roughness).rgb * envMapIntensity;
    float so = clamp(lum3(localE) / max(uEnvLum, .02), 0., 1.); so = mix(1., min(1., so * 1.25), .85 - .35 * (1. - material.roughness)); er *= so;
    #ifdef FLOOR
      if (uReflOn > .5 && uReflPass < .5 && abs(vWPos.y - uReflY) < .06) {
        vec2 suv = gl_FragCoord.xy / uRes; { vec3 dn = geometryNormal - normalize(vNormal); suv = vec2(1. - suv.x, suv.y) + vec2(-dn.x, dn.y) * .036; } // a mirrored camera sees left and right swapped
        vec2 hp = 7. / uRes; float hgt = min(textureLod(uRefl, suv - vec2(0., hp.y), 1.5).a, min(textureLod(uRefl, suv + vec2(hp.x, -hp.y), 1.5).a, textureLod(uRefl, suv - hp, 1.5).a)); // lowest nearby, so the blur stays tight where things touch the floor
        float dist = length(vViewPosition);
        float cone = material.roughness * material.roughness * 26. * clamp(hgt, 0.02, 12.) / (1. + dist * .22) + material.roughness * .7; float lod = clamp(log2(1. + cone * uRes.y / 1080. * 4.), 0., uReflLod);
        vec2 px = exp2(lod) / uRes; suv.y -= px.y * .8; vec4 pr = textureLod(uRefl, suv, lod); pr.rgb += textureLod(uRefl, suv + vec2(px.x, px.y * .6), lod).rgb + textureLod(uRefl, suv - vec2(px.x, px.y * .6), lod).rgb; pr.rgb /= 3.;
        er = mix(er, pr.rgb, 1. - smoothstep(.55, .8, material.roughness));
      }
    #endif
    radiance += er;
    #ifdef USE_CLEARCOAT
      vec3 cW = inverseTransformDirection(reflect(-geometryViewDir, geometryClearcoatNormal), viewMatrix); clearcoatRadiance += textureCubeUV(envMap, envMapRotation * envBox(cW), material.clearcoatRoughness).rgb * envMapIntensity * so;
    #endif
  }
#endif
`;

const FOG = /* glsl */`
{ vec3 fv = vWPos - cameraPosition; float fd = length(fv); vec3 fr = fv / max(fd, 1e-3); float hf = exp(-max(0., cameraPosition.y) * .002); float fa = 1. - exp(-pow(fd * uFog.w * hf, 1.15)); 
  vec3 fc = uFog.rgb + uFogSun.rgb * pow(max(0., dot(fr, uSunDir)), 8.) * uFogSun.w; gl_FragColor.rgb = mix(gl_FragColor.rgb, fc, clamp(fa, 0., 1.)); }
if (!(dot(gl_FragColor.rgb, vec3(1.)) < 6e4)) gl_FragColor.rgb = vec3(0.);   // one bad texel must never spread through probes or bloom
if (uReflPass > .5) gl_FragColor.a = clamp(vWPos.y - uReflY, 0., 40.);
`;

// One sun, two shadow cascades: directional light 1 only carries the far shadow map.
const SUN = /* glsl */`
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
  { DirectionalLight dl = directionalLights[ 0 ]; getDirectionalLightInfo( dl, directLight );
  #if defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 0 )
    if (directLight.visible && receiveShadow && dl.color.r + dl.color.g > .001) {
      vec3 c0 = vDirectionalShadowCoord[ 0 ].xyz / vDirectionalShadowCoord[ 0 ].w; vec2 e0 = abs(c0.xy - .5); float w0 = smoothstep(.47, .43, max(e0.x, e0.y)); float sh = 1.;
      DirectionalLightShadow ds = directionalLightShadows[ 0 ];
      if (w0 > 0.) sh = getShadow( directionalShadowMap[ 0 ], ds.shadowMapSize, ds.shadowIntensity, ds.shadowBias, ds.shadowRadius, vDirectionalShadowCoord[ 0 ] );
      #if NUM_DIR_LIGHT_SHADOWS > 1
        if (w0 < 1.) { DirectionalLightShadow d1 = directionalLightShadows[ 1 ]; vec3 c1 = vDirectionalShadowCoord[ 1 ].xyz / vDirectionalShadowCoord[ 1 ].w; vec2 e1 = abs(c1.xy - .5); float s1 = max(e1.x, e1.y) < .495 ? getShadow( directionalShadowMap[ 1 ], d1.shadowMapSize, d1.shadowIntensity, d1.shadowBias, d1.shadowRadius, vDirectionalShadowCoord[ 1 ] ) : 1.; sh = mix(s1, sh, w0); }
      #endif
      directLight.color *= sh;
    }
  #endif
  if (dl.color.r + dl.color.g > .001) RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight ); }
#endif
`;

/** Patch three's shared chunks once: only the directional light block changes. */
export function patchChunks() {
  const c = THREE.ShaderChunk as Record<string, string>;
  const s = c.lights_fragment_begin; const a = s.indexOf('#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )'); const b = s.indexOf('#if ( NUM_RECT_AREA_LIGHTS > 0 )');
  if (a < 0 || b < 0) throw new Error('three shader layout changed'); c.lights_fragment_begin = s.slice(0, a) + SUN + s.slice(b);
}

export function enhance<T extends THREE.Material>(mat: T, o: ShadeOpts = {}): T {
  const m = mat as unknown as THREE.MeshStandardMaterial; const std = (m as any).isMeshStandardMaterial === true; const env = o.env;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, G, o.uniforms || {});
    if (env) { sh.uniforms.uEnvLum = env.lum; sh.uniforms.uEnvPos = env.pos; sh.uniforms.uEnvMin = env.min; sh.uniforms.uEnvMax = env.max; }
    else { sh.uniforms.uEnvLum = { value: 0.0001 }; sh.uniforms.uEnvPos = { value: new THREE.Vector3() }; sh.uniforms.uEnvMin = { value: new THREE.Vector3(1e6, 1e6, 1e6) }; sh.uniforms.uEnvMax = { value: new THREE.Vector3(-1e6, -1e6, -1e6) }; }
    if (o.lm) { sh.uniforms.uLmDay = { value: o.lm.day }; sh.uniforms.uLmLamp = { value: o.lm.lamp }; }
    const def = `${o.lm ? '#define LM\n' : ''}${o.floor ? '#define FLOOR\n' : ''}${o.outdoor ? '#define OUTDOOR\n' : ''}${o.cabin ? '#define CABIN\n' : ''}${o.cabinMix ? '#define CABMIX\n' : ''}#define VOLBIAS ${(o.volBias ?? 0.45).toFixed(2)}\n`;
    let v = sh.vertexShader, f = sh.fragmentShader;
    v = v.replace('#include <common>', `#include <common>\nvarying vec3 vWPos;\n${o.lm ? 'attribute vec2 lmuv; varying vec2 vLm;\n' : ''}${o.extraVertPars || ''}`);
    if (o.extraVert) v = v.replace('#include <begin_vertex>', `#include <begin_vertex>\n${o.extraVert}`);
    v = v.replace('#include <project_vertex>', `#include <project_vertex>\n{ vec4 wp_ = vec4(transformed, 1.);\n#ifdef USE_INSTANCING\n wp_ = instanceMatrix * wp_;\n#endif\n vWPos = (modelMatrix * wp_).xyz; }\n${o.lm ? 'vLm = lmuv;' : ''}`);
    f = f.replace('#include <common>', `#include <common>\n${def}${o.extraFragPars || ''}`);
    if (std) {
      f = f.replace('#include <lights_pars_begin>', `#include <lights_pars_begin>\n`).replace('#include <envmap_physical_pars_fragment>', `#include <envmap_physical_pars_fragment>\n${FRAG_PARS}`).replace('#include <lights_fragment_maps>', LIGHT_MAPS);
      if (o.surf) {
        v = v.replace('#include <common>', '#include <common>\nattribute vec4 aSurf; varying vec4 vSurf; uniform vec3 uTintA, uTintB;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSurf = aSurf; { vec3 t_ = aSurf.z > .75 ? uTintA : aSurf.z > .25 ? uTintB : vec3(1.);\n#ifdef USE_INSTANCING_COLOR\n if (aSurf.z > .75) t_ = instanceColor.xyz;\n#endif\n vColor = color * t_; }');
        f = f.replace('#include <common>', '#include <common>\nvarying vec4 vSurf; uniform float uLampE;').replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vSurf.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vSurf.y;').replace('#include <fog_fragment>', 'if (vSurf.w > .01) gl_FragColor.rgb = vColor * vSurf.w * 8. * uLampE;\n#include <fog_fragment>');
        sh.uniforms.uTintA ??= { value: new THREE.Color(1, 1, 1) }; sh.uniforms.uTintB ??= { value: new THREE.Color(1, 1, 1) };
      }
      if (o.nr) {
        f = f.replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness;\n#ifdef USE_NORMALMAP\nvec3 nrTex = texture2D(normalMap, vNormalMapUv).xyz; roughnessFactor = clamp(roughnessFactor * nrTex.b * 2., .04, 1.);\n#endif');
        f = f.replace('#include <normal_fragment_maps>', '#ifdef USE_NORMALMAP\nvec3 mapN; mapN.xy = (nrTex.xy * 2. - 1.) * normalScale; mapN.z = sqrt(max(.05, 1. - dot(mapN.xy, mapN.xy))); normal = normalize(tbn * mapN);\n#endif');
      }
    } else f = f.replace('#include <fog_pars_fragment>', `#include <fog_pars_fragment>\nvarying vec3 vWPos; uniform vec4 uFog, uFogSun; uniform vec3 uSunDir; uniform float uReflPass, uReflY;`);
    if (o.vary) f = f.replace('#include <map_fragment>', `#include <map_fragment>\n#ifdef USE_MAP\n{ float q = texture2D(map, vMapUv * .083 + .37).g, q2 = texture2D(map, vMapUv * .0171 + .11).g; diffuseColor.rgb *= mix(1., (.35 + q * 1.3) * (.35 + q2 * 1.3) / (.9), ${o.vary.toFixed(2)}); }\n#endif`);
    if (o.extraColor) f = f.replace('#include <color_fragment>', `#include <color_fragment>\n${o.extraColor}`);
    if (o.extraNormal) f = f.replace('#include <emissivemap_fragment>', `${o.extraNormal}\n#include <emissivemap_fragment>`);
    if (o.glass) f = f.replace('#include <opaque_fragment>', `float sp_ = lum3(reflectedLight.directSpecular + reflectedLight.indirectSpecular); float fr_ = pow(1. - clamp(abs(dot(normalize(vViewPosition), normal)), 0., 1.), 4.); diffuseColor.a = clamp(diffuseColor.a + fr_ * .55, 0., 1.);\n#include <opaque_fragment>\ngl_FragColor = vec4(totalDiffuse * diffuseColor.a + reflectedLight.directSpecular + reflectedLight.indirectSpecular, diffuseColor.a);`);
    f = f.replace('#include <fog_fragment>', `${o.extraEnd || ''}\n${o.glass ? 'if (uReflPass > .5) gl_FragColor.a *= .5;' : FOG}`);
    sh.vertexShader = v; sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => `air:${std ? 1 : 0}${o.lm ? 'L' : ''}${o.floor ? 'F' : ''}${o.nr ? 'N' : ''}${o.glass ? 'G' : ''}${o.surf ? 'S' : ''}${o.outdoor ? 'O' : ''}${o.cabin ? 'C' : ''}${o.cabinMix ? 'X' : ''}v${o.vary || 0}b${o.volBias ?? .45}:${o.key || ''}`;
  if (o.glass) { m.transparent = true; m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor; m.blendSrcAlpha = THREE.OneFactor; m.blendDstAlpha = THREE.OneMinusSrcAlphaFactor; m.depthWrite = false; }
  return mat;
}
