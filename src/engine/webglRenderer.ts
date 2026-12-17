import type { Live2DPartMeta, ParamValues, RenderOptions, RigManifest } from '../types/live2d';
import { evalBezierPath1D, evalCubicWarpDelta } from './bezierWarp';

interface LoadedPart {
  meta: Live2DPartMeta;
  texture: WebGLTexture;
  vertexBuffer: WebGLBuffer;
  uvBuffer: WebGLBuffer;
  indexBuffer: WebGLBuffer;
  wireIndexBuffer: WebGLBuffer;
  indexCount: number;
  wireIndexCount: number;
  basePositions: Float32Array;
  deformedPositions: Float32Array;
  uvs: Float32Array;
}

const VERT_SRC = `#version 300 es
precision highp float;
layout(location = 0) in vec2 a_pos;
layout(location = 1) in vec2 a_uv;

uniform vec2 u_canvasSize;
uniform vec2 u_viewportSize;
uniform float u_zoom;
uniform vec2 u_pan;
uniform vec2 u_offsetPx;

out vec2 v_uv;

void main() {
  v_uv = a_uv;
  float modelAspect = u_canvasSize.x / u_canvasSize.y;
  float viewAspect = u_viewportSize.x / u_viewportSize.y;

  float scaleX = 1.0;
  float scaleY = 1.0;
  if (viewAspect > modelAspect) {
    scaleX = modelAspect / viewAspect;
  } else {
    scaleY = viewAspect / modelAspect;
  }

  vec2 norm = ((a_pos + u_offsetPx) / u_canvasSize) * 2.0 - 1.0;
  norm.y = -norm.y;

  vec2 fitted = vec2(norm.x * scaleX, norm.y * scaleY) * u_zoom + u_pan;
  gl_Position = vec4(fitted, 0.0, 1.0);
}
`;

const FRAG_SRC = `#version 300 es
precision highp float;
in vec2 v_uv;

uniform sampler2D u_tex;
uniform float u_opacity;
uniform float u_alphaCutoff;
uniform float u_ledGlow;
uniform float u_cheekBlush;
uniform float u_sparkleBoost;
uniform int u_mode; // 0 = normal, 1 = wireframe, 2 = stencil-mask, 3 = cast-shadow

out vec4 outColor;

void main() {
  if (u_mode == 1) {
    outColor = vec4(0.98, 0.44, 0.56, 0.46);
    return;
  }

  vec4 c = texture(u_tex, v_uv);
  if (u_mode == 2) {
    if (c.a < u_alphaCutoff) discard;
    outColor = vec4(1.0);
    return;
  }

  if (c.a <= 0.002) discard;
  // Texels are uploaded premultiplied so filtering never blends in the RGB of
  // fully transparent texels; recover the straight colour for the passes below.
  c.rgb /= c.a;

  // Dynamic anime bangs cast shadow (soft warm peach-amber skin tint for Sunflower Lady)
  if (u_mode == 3) {
    float sa = c.a * u_opacity;
    vec3 shadowCol = vec3(0.76, 0.48, 0.38);
    outColor = vec4(shadowCol * sa, sa);
    return;
  }

  // Sakura blossom & gold filigree warm shimmer glow
  if (u_ledGlow > 0.001) {
    float pinkMask = smoothstep(0.45, 0.92, c.r) * smoothstep(0.28, 0.78, c.b);
    float goldMask = smoothstep(0.55, 0.95, c.r) * smoothstep(0.40, 0.85, c.g) * (1.0 - smoothstep(0.45, 0.80, c.b));
    c.rgb += vec3(0.34, 0.14, 0.22) * pinkMask * u_ledGlow * 0.52;
    c.rgb += vec3(0.28, 0.20, 0.06) * goldMask * u_ledGlow * 0.45;
    c.rgb = min(c.rgb, vec3(1.0));
  }

  // Glossy Eye Jelly & LangCore Starry specular boost
  if (u_sparkleBoost > 0.001) {
    c.rgb = min(vec3(1.0), c.rgb * (1.0 + u_sparkleBoost * 0.32));
  }

  // V9.5 3-Zone Gaussian Peach-Rose Blush (cheeks + delicate nose-bridge flush matching B04_表情_害羞!)
  if (u_cheekBlush > 0.001) {
    vec2 leftCheek = vec2(0.22, 0.645);
    vec2 rightCheek = vec2(0.78, 0.645);
    vec2 noseBridge = vec2(0.50, 0.635);
    vec2 dl = (v_uv - leftCheek) * vec2(5.2, 8.6);
    vec2 dr = (v_uv - rightCheek) * vec2(5.2, 8.6);
    vec2 dn = (v_uv - noseBridge) * vec2(7.5, 11.0);
    float gL = exp(-dot(dl, dl));
    float gR = exp(-dot(dr, dr));
    float gN = exp(-dot(dn, dn)) * 0.22;
    float blush = (gL + gR + gN) * u_cheekBlush * 0.34;
    c.rgb = mix(c.rgb, vec3(0.98, 0.56, 0.58), clamp(blush, 0.0, 0.36));
  }

  float finalA = c.a * u_opacity;
  outColor = vec4(c.rgb * finalA, finalA);
}
`;

function compileShader(gl: WebGL2RenderingContext, type: number, src: string): WebGLShader {
  const sh = gl.createShader(type);
  if (!sh) throw new Error('Failed to create shader');
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(sh);
    gl.deleteShader(sh);
    throw new Error(`Shader compile error: ${log}`);
  }
  return sh;
}

function createProgram(gl: WebGL2RenderingContext): WebGLProgram {
  const vs = compileShader(gl, gl.VERTEX_SHADER, VERT_SRC);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAG_SRC);
  const prog = gl.createProgram();
  if (!prog) throw new Error('Failed to create program');
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    throw new Error(`Program link error: ${gl.getProgramInfoLog(prog)}`);
  }
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  return prog;
}

function loadImage(url: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => resolve(img);
    img.onerror = (e) => reject(new Error(`Failed to load ${url}: ${String(e)}`));
    img.src = url;
  });
}

function rotate2D(x: number, y: number, px: number, py: number, rad: number): [number, number] {
  const dx = x - px;
  const dy = y - py;
  const c = Math.cos(rad);
  const s = Math.sin(rad);
  return [px + dx * c - dy * s, py + dx * s + dy * c];
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

export class Live2DWebGLRenderer {
  private canvas: HTMLCanvasElement;
  private gl: WebGL2RenderingContext;
  private program: WebGLProgram;
  private manifest: RigManifest | null = null;
  private parts: LoadedPart[] = [];
  private partMap = new Map<string, LoadedPart>();
  private disposed = false;

  private warpDx = new Float32Array(16);
  private warpDy = new Float32Array(16);

  private uCanvasSize: WebGLUniformLocation | null = null;
  private uViewportSize: WebGLUniformLocation | null = null;
  private uZoom: WebGLUniformLocation | null = null;
  private uPan: WebGLUniformLocation | null = null;
  private uOffsetPx: WebGLUniformLocation | null = null;
  private uTex: WebGLUniformLocation | null = null;
  private uOpacity: WebGLUniformLocation | null = null;
  private uAlphaCutoff: WebGLUniformLocation | null = null;
  private uLedGlow: WebGLUniformLocation | null = null;
  private uCheekBlush: WebGLUniformLocation | null = null;
  private uSparkleBoost: WebGLUniformLocation | null = null;
  private uMode: WebGLUniformLocation | null = null;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    const gl = canvas.getContext('webgl2', {
      alpha: true,
      antialias: true,
      premultipliedAlpha: true,
      stencil: true,
      preserveDrawingBuffer: true,
    });
    if (!gl) throw new Error('WebGL2 is not supported in this browser.');
    this.gl = gl;
    this.program = createProgram(gl);

    this.uCanvasSize = gl.getUniformLocation(this.program, 'u_canvasSize');
    this.uViewportSize = gl.getUniformLocation(this.program, 'u_viewportSize');
    this.uZoom = gl.getUniformLocation(this.program, 'u_zoom');
    this.uPan = gl.getUniformLocation(this.program, 'u_pan');
    this.uOffsetPx = gl.getUniformLocation(this.program, 'u_offsetPx');
    this.uTex = gl.getUniformLocation(this.program, 'u_tex');
    this.uOpacity = gl.getUniformLocation(this.program, 'u_opacity');
    this.uAlphaCutoff = gl.getUniformLocation(this.program, 'u_alphaCutoff');
    this.uLedGlow = gl.getUniformLocation(this.program, 'u_ledGlow');
    this.uCheekBlush = gl.getUniformLocation(this.program, 'u_cheekBlush');
    this.uSparkleBoost = gl.getUniformLocation(this.program, 'u_sparkleBoost');
    this.uMode = gl.getUniformLocation(this.program, 'u_mode');
  }

  public async loadRig(manifest: RigManifest): Promise<void> {
    const gl = this.gl;
    // Cleanly release GPU resources from any previous character before hot-swapping
    for (const old of this.parts) {
      gl.deleteTexture(old.texture);
      gl.deleteBuffer(old.vertexBuffer);
      gl.deleteBuffer(old.uvBuffer);
      gl.deleteBuffer(old.indexBuffer);
      gl.deleteBuffer(old.wireIndexBuffer);
    }
    this.manifest = manifest;
    this.parts = [];
    this.partMap.clear();

    const sorted = [...manifest.parts].sort((a, b) => a.zIndex - b.zIndex);
    const images = await Promise.all(sorted.map((p) => loadImage(p.src)));
    if (this.disposed) return;

    for (let i = 0; i < sorted.length; i++) {
      const meta = sorted[i];
      const img = images[i];

      const tex = gl.createTexture()!;
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.generateMipmap(gl.TEXTURE_2D);

      const cols = Math.max(2, meta.meshCols);
      const rows = Math.max(2, meta.meshRows);
      const vertCount = (cols + 1) * (rows + 1);
      const basePositions = new Float32Array(vertCount * 2);
      const deformedPositions = new Float32Array(vertCount * 2);
      const uvs = new Float32Array(vertCount * 2);

      let vi = 0;
      for (let r = 0; r <= rows; r++) {
        const v = r / rows;
        const py = meta.bounds.y + v * meta.bounds.h;
        for (let c = 0; c <= cols; c++) {
          const u = c / cols;
          const px = meta.bounds.x + u * meta.bounds.w;
          basePositions[vi] = px;
          basePositions[vi + 1] = py;
          deformedPositions[vi] = px;
          deformedPositions[vi + 1] = py;
          uvs[vi] = u;
          uvs[vi + 1] = v;
          vi += 2;
        }
      }

      const indices: number[] = [];
      const wireIndices: number[] = [];
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const tl = r * (cols + 1) + c;
          const tr = tl + 1;
          const bl = tl + (cols + 1);
          const br = bl + 1;
          indices.push(tl, bl, tr, tr, bl, br);
          wireIndices.push(tl, tr, tr, br, br, bl, bl, tl, tl, br);
        }
      }

      const vertexBuffer = gl.createBuffer()!;
      gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
      gl.bufferData(gl.ARRAY_BUFFER, deformedPositions, gl.DYNAMIC_DRAW);

      const uvBuffer = gl.createBuffer()!;
      gl.bindBuffer(gl.ARRAY_BUFFER, uvBuffer);
      gl.bufferData(gl.ARRAY_BUFFER, uvs, gl.STATIC_DRAW);

      const indexBuffer = gl.createBuffer()!;
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, indexBuffer);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);

      const wireIndexBuffer = gl.createBuffer()!;
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, wireIndexBuffer);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(wireIndices), gl.STATIC_DRAW);

      const loaded: LoadedPart = {
        meta: { ...meta },
        texture: tex,
        vertexBuffer,
        uvBuffer,
        indexBuffer,
        wireIndexBuffer,
        indexCount: indices.length,
        wireIndexCount: wireIndices.length,
        basePositions,
        deformedPositions,
        uvs,
      };
      this.parts.push(loaded);
      this.partMap.set(meta.id, loaded);
    }
  }

  public updatePartState(partStates: Record<string, { visible: boolean; opacity: number }>): void {
    for (const p of this.parts) {
      const st = partStates[p.meta.id];
      if (st) {
        p.meta.visible = st.visible;
        p.meta.opacity = st.opacity;
      }
    }
  }

  private deformPart(
    part: LoadedPart,
    p: ParamValues,
    manifest: RigManifest,
    timeSec: number
  ): { opacity: number; ledGlow: number; cheekBlush: number; sparkleBoost: number } {
    const W = manifest.canvasWidth;
    const H = manifest.canvasHeight;
    const id = part.meta.id;

    const ax = p.ParamAngleX / 30;
    const ay = p.ParamAngleY / 30;
    const azRad = (p.ParamAngleZ * Math.PI) / 180;
    const bx = p.ParamBodyAngleX / 15;
    const by = p.ParamBodyAngleY / 10;
    const bzRad = (p.ParamBodyAngleZ * Math.PI) / 180;
    const breath = p.ParamBreath;

    const bodyPivotX = W * 0.5;
    const bodyPivotY = H * 0.88;
    const neckBase0X = manifest.neckPivot[0] * W;
    const neckBase0Y = manifest.neckPivot[1] * H;
    const headBase0X = manifest.headPivot[0] * W;
    const headBase0Y = manifest.headPivot[1] * H;

    // ------------------------------------------------------------------
    // 1. UNIFIED BODY FORWARD KINEMATICS (shared identically by body_inner,
    //    jacket_torso, skirt_pleated, arms, straps, neckBase & head!)
    // ------------------------------------------------------------------
    const calcUpperW = (canvasY: number): number =>
      Math.max(0, Math.min(1.05, (bodyPivotY - canvasY) / (bodyPivotY - headBase0Y)));

    const evalBodyPoint = (
      xIn: number,
      yIn: number,
      depthParallax = 1.0,
      applyBreathLift = true
    ): [number, number] => {
      const uw = calcUpperW(yIn);
      let nx = xIn + bx * 16 * uw * depthParallax;
      let ny = yIn - by * 8.5 * uw * depthParallax - (applyBreathLift ? breath * 7.2 * uw : 0);
      const relX = nx - bodyPivotX;
      nx = bodyPivotX + relX * (1 - Math.abs(bx) * 0.05 * uw);
      const rollTheta = bzRad * 0.52 * Math.min(1, 0.32 + 0.68 * uw);
      return rotate2D(nx, ny, bodyPivotX, bodyPivotY, rollTheta);
    };

    // Exact live position & roll of the Neck Base (collarbone / turtleneck top)
    const [liveNeckBaseX, liveNeckBaseY] = evalBodyPoint(neckBase0X, neckBase0Y, 1.0, true);
    const neckBaseUW = calcUpperW(neckBase0Y);
    const liveBodyRollAtNeck = bzRad * 0.52 * Math.min(1, 0.32 + 0.68 * neckBaseUW);

    // ------------------------------------------------------------------
    // 2. TWO-TIER NECK → HEAD FORWARD KINEMATICS
    //    Neck takes 32% of Head Z Roll + smooth X follow + Y throat stretch.
    //    Head pivots strictly at the live top of the neck -> 0.00px detachment!
    // ------------------------------------------------------------------
    const neckRoll = azRad * 0.34;
    const neckFollowX = ax * 7.2;
    const neckLenScale = 1 + ay * 0.14;
    const neckVecX = headBase0X - neckBase0X + neckFollowX;
    const neckVecY = (headBase0Y - neckBase0Y) * neckLenScale;
    const [liveHeadPivotX, liveHeadPivotY] = rotate2D(
      liveNeckBaseX + neckVecX,
      liveNeckBaseY + neckVecY,
      liveNeckBaseX,
      liveNeckBaseY,
      liveBodyRollAtNeck + neckRoll
    );
    const totalHeadRoll = liveBodyRollAtNeck + azRad * 0.94;

    const base = part.basePositions;
    const dst = part.deformedPositions;
    const uvs = part.uvs;
    const b = part.meta.bounds;

    let opacity = part.meta.opacity;
    let ledGlow = 0;
    let cheekBlush = 0;
    let sparkleBoost = 0;

    const openL = Math.max(0, Math.min(1.25, p.ParamEyeLOpen));
    const openR = Math.max(0, Math.min(1.25, p.ParamEyeROpen));
    const smileL = Math.max(0, Math.min(1, p.ParamEyeLSmile));
    const smileR = Math.max(0, Math.min(1, p.ParamEyeRSmile));
    const starry = Math.max(0, Math.min(1, p.ParamEyeStarry));
    const eyeMoist = Math.max(0, Math.min(1, p.ParamEyeMoist ?? 0));
    const browInnerBias = Math.max(-1, Math.min(1, p.ParamBrowInnerBias ?? 0));
    const mouthOpen = Math.max(0, Math.min(1, p.ParamMouthOpenY));
    const mouthForm = Math.max(-1, Math.min(1, p.ParamMouthForm));
    const mouthFunnel = Math.max(0, Math.min(1, p.ParamMouthFunnel));
    const mouthPucker = Math.max(0, Math.min(1, p.ParamMouthPucker));
    const mouthPuffClosed = Math.max(0, Math.min(1, p.ParamMouthPuffClosed ?? 0));
    const mouthSad = Math.max(0, Math.min(1, p.ParamMouthSad ?? 0));
    const mouthX = Math.max(-1, Math.min(1, p.ParamMouthX));
    const cheekPuff = Math.max(0, Math.min(1, p.ParamCheekPuff));
    const blushDetail = Math.max(0, Math.min(1, p.ParamBlushDetail ?? 0));

    // V9.5 Zero-Ghosting Complementary Eye Crossfade (openWeight + closedWeight === 1.0!)
    const openWeightL = smoothstep(0.10, 0.36, openL);
    const openWeightR = smoothstep(0.10, 0.36, openR);
    const closedWeightL = 1 - openWeightL;
    const closedWeightR = 1 - openWeightR;

    if (id === 'eye_L_closed') opacity *= closedWeightL;
    if (id === 'eye_R_closed') opacity *= closedWeightR;
    if (
      id === 'eye_L_sclera' ||
      id === 'eye_L_iris' ||
      id === 'eye_L_highlight_main' ||
      id === 'eye_L_highlight_sub' ||
      id === 'eye_L_lashes_upper' ||
      id === 'eye_L_lashes_lower'
    ) {
      opacity *= openWeightL;
    }
    if (
      id === 'eye_R_sclera' ||
      id === 'eye_R_iris' ||
      id === 'eye_R_highlight_main' ||
      id === 'eye_R_highlight_sub' ||
      id === 'eye_R_lashes_upper' ||
      id === 'eye_R_lashes_lower'
    ) {
      opacity *= openWeightR;
    }
    if (id === 'eye_L_starry') opacity *= starry * openWeightL;
    if (id === 'eye_R_starry') opacity *= starry * openWeightR;
    if (id === 'eye_L_moist') opacity *= eyeMoist * openWeightL;
    if (id === 'eye_R_moist') opacity *= eyeMoist * openWeightR;
    if (id === 'eye_L_crease') opacity *= Math.max(0.28, 1 - closedWeightL * 0.72);
    if (id === 'eye_R_crease') opacity *= Math.max(0.28, 1 - closedWeightR * 0.72);
    if (id === 'face_blush_detail') opacity *= blushDetail;

    // V9.5 5-Mode Mouth State Machine (sum of all 5 mode weights === 1.0 identically!):
    // 1) wO      : mouth_pout (open + funnel ONLY; closed mouthPucker NEVER leaks open O-mouth!)
    // 2) wSpeech : mouth_cavity / tongue / teeth / lip_open (open + non-funnel speech/smile)
    // 3) wPuff   : mouth_puff_closed (B05 tight pursed puff closed lip)
    // 4) wSad    : mouth_grieved (B08 tender downturned grieved closed lip)
    // 5) wClosed : mouth_closed (B01/B02/B04/B06/B07 canonical closed lip with Bezier corner lift/drop)
    const openW = smoothstep(0.025, 0.14, mouthOpen);
    const funnelW = smoothstep(0.35, 0.75, mouthFunnel);
    const puffW = smoothstep(0.28, 0.72, mouthPuffClosed);
    const sadW = smoothstep(0.28, 0.72, mouthSad);
    const wO = openW * funnelW;
    const wSpeech = openW * (1 - funnelW);
    const wPuff = (1 - openW) * puffW;
    const wSad = (1 - openW) * (1 - puffW) * sadW;
    const wClosed = (1 - openW) * (1 - puffW) * (1 - sadW);

    if (id === 'mouth_closed') opacity *= wClosed;
    if (id === 'mouth_puff_closed') opacity *= wPuff;
    if (id === 'mouth_grieved') opacity *= wSad;
    if (id === 'mouth_pout') opacity *= wO;
    if (
      id === 'mouth_cavity' ||
      id === 'mouth_tongue' ||
      id === 'mouth_teeth' ||
      id === 'mouth_lip_open'
    ) {
      opacity *= wSpeech;
    }
    // Keep teeth & tongue 100% hidden during micro-parted rest mouth (0.08..0.18), smoothly appearing for speech/smile!
    if (id === 'mouth_teeth') {
      const teethT = Math.max(0, Math.min(1, (mouthOpen - 0.20) / 0.14));
      opacity *= teethT * Math.max(0.18, 1 - mouthPucker * 0.65 - mouthFunnel * 0.35);
    }
    if (id === 'mouth_tongue') {
      const tongueT = Math.max(0, Math.min(1, (mouthOpen - 0.24) / 0.14));
      opacity *= tongueT;
    }

    if (id === 'cat_ear_L' || id === 'cat_ear_R' || id === 'flower_ornament_L') {
      ledGlow = Math.max(0, (p.ParamCatEarGlow - 0.45) * 0.85);
    }
    if (id === 'tassel_chest' || id === 'tassel_skirt' || id === 'bodice_overlay') {
      ledGlow = Math.max(0, (p.ParamCatEarGlow - 0.60) * 0.42);
    }
    if (id === 'butterfly_L' || id === 'butterfly_R') {
      sparkleBoost = 0.25 + (smileL + smileR) * 0.2 + Math.abs(p.ParamCatEarBounce) * 0.35;
    }
    if (id === 'face_base') cheekBlush = Math.max(0, p.ParamCheek);
    if (id.includes('highlight_main') || id.includes('highlight_sub') || id.includes('starry') || id.includes('_moist')) {
      sparkleBoost = 0.65 + (smileL + smileR) * 0.30 + starry * 0.45 + eyeMoist * 0.35;
    }
    if (id === 'neck_shadow') {
      opacity *= Math.max(0.35, Math.min(1.0, 0.72 - ay * 0.35));
    }

    // Helper: 2.5D head-space transform anchored strictly to (liveHeadPivotX, liveHeadPivotY)
    // Uses balanced commercial Cubism parallax (no artificial linear tilt-shear that slants eyes!)
    const applyHeadTransform = (
      x: number,
      y: number,
      depthParallaxX: number,
      depthParallaxY: number,
      perspScale = 0.052
    ): [number, number] => {
      // Cohesive anatomical 2.5D head transform (keeps eyes, bangs, ornament & skull 100% locked inside face silhouette!)
      let rx = x - headBase0X + ax * 12.0 * depthParallaxX;
      let ry = y - headBase0Y - ay * 9.0 * depthParallaxY;

      // Clean symmetric 3D horizontal foreshortening (eyes stay strictly level on pitch!)
      const shrinkX = 1 - Math.abs(ax) * perspScale;
      const symCurveY = -Math.pow(rx / 180, 2) * ay * 2.0 * depthParallaxX;
      rx = rx * shrinkX;
      ry = ry + symCurveY;

      // Rotate around the EXACT live skull-base joint at top of neck (0.00px disconnect!)
      const [rotX, rotY] = rotate2D(rx, ry, 0, 0, totalHeadRoll);
      return [liveHeadPivotX + rotX, liveHeadPivotY + rotY];
    };

    // Helper: 3-tier anatomical neck deformation (manifest-driven collar Y so every character aligns seamlessly!)
    const neckCollarY = neckBase0Y + 8;
    const applyNeckDeform = (xIn: number, yIn: number): [number, number] => {
      // neckT = 0 at neck/collar base, 1.0 at chin joint, up to 1.4 on hidden upper overlap tab
      const neckSpan = Math.max(24, neckCollarY - headBase0Y);
      const neckT = Math.max(0, Math.min(1.4, (neckCollarY - yIn) / neckSpan));
      if (neckT <= 0.0001) {
        return evalBodyPoint(xIn, yIn, 1.0, true);
      }
      const clampedT = Math.min(1, neckT);
      const smoothW = clampedT * clampedT * (3 - 2 * clampedT);
      const overTab = Math.max(0, neckT - 1); // 0..0.4 hidden tab behind chin

      // Local vector from anatomical neck base (432, 412)
      let lx = xIn - neckBase0X;
      let ly = yIn - neckBase0Y;

      // Slightly taper hidden top tab width on extreme head turns so corners never poke past cheek
      const tabTaper = 1 - overTab * (0.14 + Math.abs(ax) * 0.16);
      lx *= tabTaper;

      // Vertical stretch on look-up / compression on look-down
      ly *= 1 + ay * 0.14 * clampedT;

      // Smooth cervical lateral lean following Head AngleX
      lx += neckFollowX * smoothW;

      // Two-tier cervical bend: mid-neck bends 32% of AngleZ, upper hidden tab follows smoothly toward Head Z
      const localBend = neckRoll * smoothW + (azRad * 0.36) * overTab;
      const [bxLocal, byLocal] = rotate2D(lx, ly, 0, 0, localBend);

      // Transform the bent neck point through the EXACT unified body FK
      const [rootX, rootY] = evalBodyPoint(neckBase0X, neckBase0Y, 1.0, true);
      const [finalDx, finalDy] = rotate2D(bxLocal, byLocal, 0, 0, liveBodyRollAtNeck);
      return [rootX + finalDx, rootY + finalDy];
    };

    // Precompute 4x4 Cubic Bezier Warp Grids for face_base, face_blush_detail, back_hair & skirt_pleated!
    if (id === 'face_base' || id === 'face_blush_detail') {
      this.warpDx.fill(0);
      this.warpDy.fill(0);
      const jawDrop = mouthOpen * 5.8;
      const turnCheek = ax * 5.6;
      // Row 2 (mid-cheeks turn only — localized cheek puff is applied analytically per-vertex below so eyes/nose NEVER drift!)
      this.warpDx[8] = turnCheek * 0.65;
      this.warpDx[9] = turnCheek;
      this.warpDx[10] = turnCheek;
      this.warpDx[11] = turnCheek * 0.65;
      // Row 3 (chin tip anchored tightly near neck pivot so chin never slides off throat!)
      this.warpDx[12] = turnCheek * 0.22;
      this.warpDx[13] = turnCheek * 0.18;
      this.warpDx[14] = turnCheek * 0.18;
      this.warpDx[15] = turnCheek * 0.22;
      this.warpDy[13] = jawDrop;
      this.warpDy[14] = jawDrop;
    } else if (id === 'back_hair') {
      this.warpDx.fill(0);
      this.warpDy.fill(0);
      const s1 = p.ParamHairBack1 * 19;
      const s2 = p.ParamHairBack2 * 36;
      const breathSpread = breath * 5.2;
      for (let c = 0; c < 4; c++) {
        const side = (c - 1.5) / 1.5;
        this.warpDx[4 + c] = s1 * 0.5;
        this.warpDx[8 + c] = s1 * 0.95 + side * breathSpread * 0.5;
        this.warpDx[12 + c] = s2 + side * breathSpread;
        this.warpDy[8 + c] = -Math.abs(s1) * 0.14;
        this.warpDy[12 + c] = -Math.abs(s2) * 0.19;
      }
    } else if (id === 'skirt_pleated') {
      // Independent Pleated Skirt 4x4 Cubic Bezier Cloth Deformer!
      // Row 0 = waist belt (locked to body), Row 1..3 = progressively billowing pleats!
      this.warpDx.fill(0);
      this.warpDy.fill(0);
      const sway1 = p.ParamSkirtSway * 16;
      const sway2 = p.ParamSkirtSway * 34;
      const flare = Math.abs(p.ParamSkirtSway) * 15 + breath * 4.0;
      for (let c = 0; c < 4; c++) {
        const side = (c - 1.5) / 1.5; // -1..1
        this.warpDx[4 + c] = sway1 * 0.45 + side * flare * 0.25;
        this.warpDx[8 + c] = sway1 * 0.95 + side * flare * 0.65;
        this.warpDx[12 + c] = sway2 + side * flare;
        this.warpDy[8 + c] = -Math.abs(sway1) * 0.12 - side * p.ParamSkirtSway * 3.5;
        this.warpDy[12 + c] = -Math.abs(sway2) * 0.18 - side * p.ParamSkirtSway * 6.0;
      }
    }

    // Smooth petite rosebud sizing at micro-parted rest (mouthOpen≈0.10 -> ~14.5x6.5px lips / ~6x1.8px cavity!),
    // expanding organically into full expressive smile at mouthOpen=0.95!
    const restPartT = Math.max(0, Math.min(1, (mouthOpen - 0.10) / 0.28));
    const mouthScaleX = Math.max(
      0.52,
      (0.64 + restPartT * 0.24) + mouthForm * 0.26 - mouthFunnel * 0.24 - mouthPucker * 0.28
    );
    const mouthScaleY = Math.max(
      0.16,
      0.14 + mouthOpen * 1.04 + mouthFunnel * 0.20 - mouthPucker * 0.10
    );
    const mouthShiftX = mouthX * 7.5;

    // V9.4 CONSENSUS FIX: Elliptical Hard-Clamped Eyeball Gaze Envelope (0.00px inner-corner overflow!)
    const gazeRxMax = 1.75;
    const gazeRyMax = p.ParamEyeBallY >= 0 ? 1.25 : 1.55;
    let clampedGazeX = p.ParamEyeBallX * gazeRxMax + p.ParamEyeJellyX * 0.35;
    let clampedGazeY = -p.ParamEyeBallY * gazeRyMax + p.ParamEyeJellyY * 0.28;
    const gazeEllipR = Math.hypot(clampedGazeX / gazeRxMax, clampedGazeY / gazeRyMax);
    if (gazeEllipR > 1.0) {
      clampedGazeX /= gazeEllipR;
      clampedGazeY /= gazeEllipR;
    }
    const irisSphereScaleX = 1 - Math.abs(clampedGazeX / gazeRxMax) * 0.04;
    const faceBasePart = this.partMap.get('face_base');
    const fbBounds = faceBasePart ? faceBasePart.meta.bounds : b;

    for (let i = 0; i < base.length; i += 2) {
      const bx0 = base[i];
      const by0 = base[i + 1];
      const u = uvs[i];
      const v = uvs[i + 1];

      let x = bx0;
      let y = by0;

      if (id === 'coffin_bg') {
        // Gothic velvet coffin backdrop with subtle counter-parallax depth
        x -= bx * 7.0 + ax * 4.0;
        y += by * 4.0 + ay * 2.5;
      } else if (id === 'body_inner') {
        if (by0 < neckCollarY) {
          // 3-tier anatomical neck deformation seamlessly bridging torso -> skull joint!
          [x, y] = applyNeckDeform(x, y);
        } else {
          const chestBell = Math.sin(Math.min(1, Math.max(0, (by0 - neckCollarY) / 240)) * Math.PI);
          x += (u - 0.5) * chestBell * breath * 4.8;
          [x, y] = evalBodyPoint(x, y, 1.0, true);
        }
      } else if (id === 'jacket_torso') {
        const lapelSpread = (u - 0.5) * (breath * 7.2 + Math.abs(bx) * 3.2) * (0.35 + v * 0.65);
        const hemFloat = p.ParamSkirtSway * 5.0 * Math.pow(v, 1.5);
        x += lapelSpread + hemFloat;
        [x, y] = evalBodyPoint(x, y, 1.09, true);
      } else if (id === 'bodice_overlay') {
        // Fitted qipao collar, crossed cords & corset locked 1:1 to body_inner FK (ZERO drift on breath/turn!)
        if (by0 < neckCollarY) {
          [x, y] = applyNeckDeform(x, y);
        } else {
          const chestBell = Math.sin(Math.min(1, Math.max(0, (by0 - neckCollarY) / 240)) * Math.PI);
          x += (u - 0.5) * chestBell * breath * 4.2;
          [x, y] = evalBodyPoint(x, y, 1.0, true);
        }
      } else if (id === 'tassel_chest' || id === 'tassel_skirt') {
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const isLong = id === 'tassel_skirt';
        const tipPow = Math.pow(v, isLong ? 1.45 : 1.55);
        const amp = isLong ? 34 : 18;
        x += p.ParamRibbonSway * amp * tipPow + p.ParamSkirtSway * (isLong ? 10 : 4) * v;
        y -= Math.abs(p.ParamRibbonSway) * (isLong ? 6.0 : 2.8) * tipPow;
        [x, y] = rotate2D(x, y, rootX, rootY, p.ParamRibbonSway * (isLong ? 0.16 : 0.12));
        [x, y] = evalBodyPoint(x, y, isLong ? 1.08 : 1.14, true);
      } else if (id === 'flower_ornament_L') {
        // Left-side sakura blossom cluster + dangling pink petal tassels
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const tasselW = Math.pow(Math.max(0, (v - 0.25) / 0.75), 1.5);
        x += p.ParamHairSide1 * 10 * tasselW + p.ParamHairSide2 * 18 * tasselW;
        y -= Math.abs(p.ParamHairSide2) * 3.5 * tasselW;
        const bounceRot = p.ParamCatEarBounce * 0.12 + ((smileL + smileR) * 0.5) * 0.05;
        [x, y] = rotate2D(x, y, rootX, rootY, bounceRot);
        // Pin sunflower tightly to crown hair parallax (0.48) so it NEVER peels off temple on 30-deg turns!
        [x, y] = applyHeadTransform(x, y, 0.48, 0.50, 0.045);
      } else if (id === 'skirt_back') {
        const tipPow = Math.pow(v, 1.35);
        x += p.ParamSkirtSway * 16 * tipPow;
        y -= Math.abs(p.ParamSkirtSway) * 3.0 * tipPow;
        [x, y] = evalBodyPoint(x, y, 0.94, true);
      } else if (id === 'fx_blush_psd' || id === 'fx_gloom' || id === 'fx_tears') {
        [x, y] = applyHeadTransform(x, y, 0.72, 0.68, 0.05);
      } else if (id === 'fx_happy_flowers') {
        const bob = Math.sin(timeSec * 3.4) * 4.5 + p.ParamCatEarBounce * 6.0;
        y += bob;
        [x, y] = applyHeadTransform(x, y, 0.85, 0.82, 0.04);
      } else if (id === 'skirt_pleated') {
        const [wdx, wdy] = evalCubicWarpDelta(u, v, this.warpDx, this.warpDy);
        x += wdx;
        y += wdy;
        [x, y] = evalBodyPoint(x, y, 1.05, true);
      } else if (id === 'strap_R' || id === 'strap_L') {
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const isLeft = id === 'strap_L';
        const tipPow = Math.pow(v, 1.55);
        x += p.ParamRibbonSway * 22 * tipPow + (isLeft ? 1 : -1) * breath * 2.2 * tipPow;
        y -= Math.abs(p.ParamRibbonSway) * 4.5 * tipPow;
        [x, y] = rotate2D(x, y, rootX, rootY, p.ParamRibbonSway * 0.12);
        [x, y] = evalBodyPoint(x, y, 1.14, true);
      } else if (id === 'hip_pouch_ribbon_L') {
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const pouchWeight = Math.min(1, v / 0.42);
        const ribbonExtra = Math.pow(Math.max(0, (v - 0.32) / 0.68), 1.45);
        x += p.ParamSkirtSway * 14 * pouchWeight + p.ParamRibbonSway * 32 * ribbonExtra;
        y -= Math.abs(p.ParamRibbonSway) * 5.5 * ribbonExtra;
        [x, y] = rotate2D(x, y, rootX, rootY, p.ParamSkirtSway * 0.08 + p.ParamRibbonSway * 0.09);
        [x, y] = evalBodyPoint(x, y, 1.12, true);
      } else if (id === 'waist_ribbon') {
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const midW = Math.sin(v * Math.PI * 0.85);
        const tipPow = Math.pow(Math.max(0, (v - 0.16) / 0.84), 1.45);
        x += p.ParamSkirtSway * 16 * midW + p.ParamRibbonSway * 38 * tipPow + breath * 3.0 * tipPow;
        y -= Math.abs(p.ParamRibbonSway) * 7.5 * tipPow;
        [x, y] = rotate2D(x, y, rootX, rootY, p.ParamSkirtSway * 0.06 + p.ParamRibbonSway * 0.13);
        [x, y] = evalBodyPoint(x, y, 1.09, true);
      } else if (id === 'ribbon_R') {
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const tipPow = Math.pow(v, 1.35);
        x += Math.sin(v * Math.PI) * p.ParamSkirtSway * 10 + p.ParamRibbonSway * 34 * tipPow;
        y -= Math.abs(p.ParamRibbonSway) * 6.5 * tipPow;
        [x, y] = rotate2D(x, y, rootX, rootY, p.ParamRibbonSway * 0.16);
        [x, y] = evalBodyPoint(x, y, 0.96, true);
      } else if (id === 'arm_R' || id === 'arm_L') {
        const isLeft = id === 'arm_L';
        const shoulderX = part.meta.pivot[0] * W;
        const shoulderY = part.meta.pivot[1] * H;
        const armParam = isLeft ? p.ParamArmL : p.ParamArmR;

        const breathSwing = (breath - 0.5) * 0.048 * (isLeft ? -1 : 1);
        const physicsSwing = p.ParamSkirtSway * 0.058 + bzRad * 0.25;
        const manualSwing = armParam * 0.25 * (isLeft ? -1 : 1);

        const cuffWeight = Math.pow(v, 1.65);
        x += p.ParamRibbonSway * 9.5 * cuffWeight;

        [x, y] = rotate2D(x, y, shoulderX, shoulderY, breathSwing + physicsSwing + manualSwing);
        // Pin shoulder cleanly to exact unified body FK!
        const [liveShX, liveShY] = evalBodyPoint(shoulderX, shoulderY, 1.0, true);
        const shRoll = bzRad * 0.52 * Math.min(1, 0.32 + 0.68 * calcUpperW(shoulderY));
        const [rxArm, ryArm] = rotate2D(x - shoulderX, y - shoulderY, 0, 0, shRoll);
        x = liveShX + rxArm;
        y = liveShY + ryArm;
      } else if (id === 'neck_shadow') {
        // Follows exact 3-tier neck deform + subtle chin cast offset, Stencil-clipped to body_inner!
        [x, y] = applyNeckDeform(x + ax * 4.5, y - ay * 4.5);
      } else if (id === 'twintail_L' || id === 'twintail_R') {
        // Exquisite 3-step coupled S-wave long twin-tail physics anchored at crystal butterfly tie!
        const isLeft = id === 'twintail_L';
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const sideSign = isLeft ? 1 : -1;
        const midW = Math.sin(v * Math.PI * 0.9);
        const tipW = Math.pow(v, 1.65);
        const asym = isLeft ? 1.06 : 0.94;
        // Gravity counter-drape so long twin-tails hang naturally downward when tilting head
        const gravSwing = -azRad * 0.36;
        const sway1 = (p.ParamHairBack1 * 22 + p.ParamHairSide1 * 10) * asym;
        const sway2 = (p.ParamHairBack2 * 48 + p.ParamHairSide2 * 18) * asym;
        const outwardBreath = sideSign * (breath * 5.5 + Math.abs(p.ParamHairBack2) * 8.0) * tipW;
        x += sway1 * midW + sway2 * tipW + outwardBreath;
        y -= Math.abs(sway2) * 0.14 * tipW;
        [x, y] = rotate2D(x, y, rootX, rootY, p.ParamHairBack1 * 0.11 + gravSwing * Math.min(1, v * 1.4));
        const parallaxX = -0.34 + ax * sideSign * 0.08;
        [x, y] = applyHeadTransform(x, y, parallaxX, -0.22, 0.045);
      } else if (id === 'butterfly_L' || id === 'butterfly_R') {
        const isLeft = id === 'butterfly_L';
        const bPivotX = part.meta.pivot[0] * W;
        const bPivotY = part.meta.pivot[1] * H;
        const sideSign = isLeft ? 1 : -1;
        const flutter = ((smileL + smileR) * 0.5 * 0.1 + p.ParamCatEarBounce * 0.19) * sideSign;
        const wingStretch = 1 + p.ParamCatEarBounce * 0.06;
        x = bPivotX + (x - bPivotX) * wingStretch;
        y = bPivotY + (y - bPivotY) * (1 + Math.abs(p.ParamCatEarBounce) * 0.04);
        [x, y] = rotate2D(x, y, bPivotX, bPivotY, flutter);
        [x, y] = applyHeadTransform(x, y, -0.22, 0.06, 0.05);
      } else if (id === 'back_hair') {
        const [wdx, wdy] = evalCubicWarpDelta(u, v, this.warpDx, this.warpDy);
        x += wdx;
        y += wdy;
        // Cohesive rear parallax (-0.22) so crown stays sealed behind bangs with ZERO white gap on turn!
        [x, y] = applyHeadTransform(x, y, -0.22, -0.18, 0.04);
      } else if (id === 'cat_ear_L' || id === 'cat_ear_R') {
        const isLeft = id === 'cat_ear_L';
        const earPivotX = part.meta.pivot[0] * W;
        const earPivotY = part.meta.pivot[1] * H;
        const perk = ((smileL + smileR) * 0.5 * 0.12 + p.ParamCatEarBounce * 0.17) * (isLeft ? 1 : -1);
        const squash = 1 + p.ParamCatEarBounce * 0.055;
        y = earPivotY + (y - earPivotY) * squash;
        [x, y] = rotate2D(x, y, earPivotX, earPivotY, perk);

        const sideFactor = isLeft ? 1 : -1;
        x = earPivotX + (x - earPivotX) * (1 + ax * sideFactor * 0.09);
        [x, y] = applyHeadTransform(x, y, -0.14, 0.1, 0.05);
      } else if (id === 'ear_L' || id === 'ear_R') {
        const isLeft = id === 'ear_L';
        const sideSign = isLeft ? 1 : -1;
        const epX = part.meta.pivot[0] * W;
        x = epX + (x - epX) * Math.max(0.62, 1 + ax * sideSign * 0.2);
        [x, y] = applyHeadTransform(x, y, -0.32, -0.18, 0.04);
      } else if (id === 'face_base' || id === 'face_blush_detail') {
        const fu = Math.max(0, Math.min(1, (bx0 - fbBounds.x) / Math.max(1, fbBounds.w)));
        const fv = Math.max(0, Math.min(1, (by0 - fbBounds.y) / Math.max(1, fbBounds.h)));
        const [wdx, wdy] = evalCubicWarpDelta(fu, fv, this.warpDx, this.warpDy);
        x += wdx;
        y += wdy;
        // V9.5 Localized Lower-Cheek Puff Bulge (strictly around v≈0.685 outer cheeks — ZERO eye/nose/chin drift!)
        if (cheekPuff > 0.001) {
          const cyW = Math.exp(-Math.pow((fv - 0.685) / 0.145, 2));
          const cxDist = Math.abs(fu * 2 - 1);
          const edgeW = smoothstep(0.34, 0.96, cxDist);
          const signX = fu >= 0.5 ? 1 : -1;
          x += signX * cheekPuff * 5.6 * cyW * edgeW;
          y += cheekPuff * 1.4 * cyW * edgeW;
        }
        // Smooth cohesive cheek-to-chin turn (chin stays grounded without distorting face into banana!)
        const chinLock = 1 - Math.pow(Math.max(0, (fv - 0.68) / 0.32), 1.6) * 0.42;
        [x, y] = applyHeadTransform(x, y, 0.46 * chinLock, 0.38 * chinLock, 0.045);
      } else if (id === 'nose') {
        [x, y] = applyHeadTransform(x, y, 0.78, 0.70, 0.04);
      } else if (id === 'eye_L_sclera' || id === 'eye_R_sclera') {
        const isLeft = id === 'eye_L_sclera';
        const open = isLeft ? openL : openR;
        const smile = isLeft ? smileL : smileR;
        const eyeCx = b.x + b.w * 0.5;

        // Sclera top descends slightly faster than upper lash so ZERO white top rim ever leaks;
        // smooth wide-open surprised lift (> 1.0) raises upper lid & drops lower lid slightly!
        const closeAmt = Math.max(0, 1 - open);
        const wide = smoothstep(1.0, 1.25, open);
        const dropCurve = evalBezierPath1D(u, 0.45, 1.05, 1.05, 0.45);
        const upperWeight = Math.max(0, Math.min(1, 1 - v * 1.06));
        const lidTravel = b.h * 0.80;
        y += (closeAmt * lidTravel - wide * 3.8) * dropCurve * upperWeight;

        if (v > 0.50) {
          const arch = evalBezierPath1D(u, 0, 1.0, 1.0, 0);
          const lowerW = (v - 0.50) / 0.50;
          y += (-smile * 3.6 + wide * 0.65) * arch * lowerW;
        }

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.10);
        [x, y] = applyHeadTransform(x, y, 0.64, 0.60, 0.045);
      } else if (id === 'eye_L_iris' || id === 'eye_R_iris') {
        const isLeft = id === 'eye_L_iris';
        const open = isLeft ? openL : openR;
        const eyeCx = b.x + b.w * 0.5;
        const eyeCy = b.y + b.h * 0.5;

        const wide = smoothstep(1.0, 1.25, open);
        const pupilScale = 1 - 0.095 * wide;
        const jellySquashX = 1 + p.ParamEyeJellyX * 0.024 - p.ParamEyeJellyY * 0.018;
        const jellySquashY = 1 - p.ParamEyeJellyX * 0.018 + p.ParamEyeJellyY * 0.028;

        x = eyeCx + (x - eyeCx) * pupilScale * irisSphereScaleX * jellySquashX + clampedGazeX;
        y = eyeCy + (y - eyeCy) * pupilScale * jellySquashY + clampedGazeY;

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.09);
        [x, y] = applyHeadTransform(x, y, 0.66, 0.61, 0.045);
      } else if (id === 'eye_L_highlight_main' || id === 'eye_R_highlight_main') {
        const isLeft = id === 'eye_L_highlight_main';
        const open = isLeft ? openL : openR;
        const eyeCx = b.x + b.w * 0.5;
        const eyeCy = b.y + b.h * 0.5;

        // Restrained specular parallax (0.55x clamped gaze + subtle EyeJelly <= 0.45px -> stays cleanly on iris!)
        const hlX = clampedGazeX * 0.55 + Math.max(-0.45, Math.min(0.45, p.ParamEyeJellyX * 0.45));
        const hlY = clampedGazeY * 0.55 + Math.max(-0.40, Math.min(0.40, p.ParamEyeJellyY * 0.40));
        const blinkSquishY = 0.80 + Math.min(1, open) * 0.20;
        const blinkSpreadX = 1 + (1 - Math.min(1, open)) * 0.08;

        x = eyeCx + (x - eyeCx) * blinkSpreadX + hlX;
        y = eyeCy + (y - eyeCy) * blinkSquishY + hlY;

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.09);
        [x, y] = applyHeadTransform(x, y, 0.67, 0.62, 0.045);
      } else if (id === 'eye_L_highlight_sub' || id === 'eye_R_highlight_sub') {
        const isLeft = id === 'eye_L_highlight_sub';
        const eyeCx = b.x + b.w * 0.5;
        x += clampedGazeX * 0.55 - Math.max(-0.35, Math.min(0.35, p.ParamEyeJellyX * 0.35));
        y += clampedGazeY * 0.55 + Math.max(-0.35, Math.min(0.35, p.ParamEyeJellyY * 0.35));

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.09);
        [x, y] = applyHeadTransform(x, y, 0.66, 0.62, 0.045);
      } else if (id === 'eye_L_starry' || id === 'eye_R_starry') {
        const isLeft = id === 'eye_L_starry';
        const eyeCx = b.x + b.w * 0.5;
        const eyeCy = b.y + b.h * 0.5;
        const twinkle = 0.62 + 0.08 * Math.sin(timeSec * 5.2 + (isLeft ? 0.8 : 0));
        const starRot = Math.sin(timeSec * 2.4 + (isLeft ? 0.5 : 0)) * 0.07;

        x = eyeCx + (x - eyeCx) * twinkle;
        y = eyeCy + (y - eyeCy) * twinkle;
        [x, y] = rotate2D(x, y, eyeCx, eyeCy, starRot);
        x += clampedGazeX;
        y += clampedGazeY;

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.09);
        [x, y] = applyHeadTransform(x, y, 0.67, 0.62, 0.045);
      } else if (id === 'eye_L_moist' || id === 'eye_R_moist') {
        const isLeft = id === 'eye_L_moist';
        const open = isLeft ? openL : openR;
        const smile = isLeft ? smileL : smileR;
        const eyeCx = b.x + b.w * 0.5;
        const wide = smoothstep(1.0, 1.25, open);
        const arch = evalBezierPath1D(u, 0.1, 1.0, 1.0, 0.1);
        // Subtle glistening ripple synchronized with lower eyelid rim!
        const shimmerY = Math.sin(timeSec * 3.2 + (isLeft ? 0.9 : 0)) * 0.25;
        y += (-smile * 3.6 + wide * 0.65) * arch + shimmerY;

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.10);
        [x, y] = applyHeadTransform(x, y, 0.65, 0.61, 0.045);
      } else if (id === 'eye_L_lashes_upper' || id === 'eye_R_lashes_upper') {
        const isLeft = id === 'eye_L_lashes_upper';
        const open = isLeft ? openL : openR;
        const smile = isLeft ? smileL : smileR;
        const eyeCx = b.x + b.w * 0.5;
        const scleraPart = this.partMap.get(isLeft ? 'eye_L_sclera' : 'eye_R_sclera');
        const lidTravel = (scleraPart ? scleraPart.meta.bounds.h : 26) * 0.72;

        // 1:1 mathematically locked to eye_sclera upper arch so ZERO white gap ever opens on blink/squint/surprise!
        const closeAmt = Math.max(0, 1 - open);
        const wide = smoothstep(1.0, 1.25, open);
        const dropCurve = evalBezierPath1D(u, 0.45, 1.05, 1.05, 0.45);
        y += (closeAmt * lidTravel - wide * 3.8) * dropCurve;

        if (smile > 0.01) {
          const smileArc = evalBezierPath1D(u, 0.15, -0.45, -0.45, 0.15);
          y += smile * 2.8 * smileArc;
        }

        const wingWeight = isLeft ? Math.pow(u, 2.2) : Math.pow(1 - u, 2.2);
        y += p.ParamLashWiggle * 2.4 * wingWeight;
        x += p.ParamLashWiggle * 0.9 * wingWeight * (isLeft ? 1 : -1);

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.10);
        [x, y] = applyHeadTransform(x, y, 0.65, 0.61, 0.045);
      } else if (id === 'eye_L_lashes_lower' || id === 'eye_R_lashes_lower') {
        const isLeft = id === 'eye_L_lashes_lower';
        const open = isLeft ? openL : openR;
        const smile = isLeft ? smileL : smileR;
        const eyeCx = b.x + b.w * 0.5;
        const wide = smoothstep(1.0, 1.25, open);
        // Locked 1:1 to sclera lower arch (-3.6px smile / +0.65px wide surprise)!
        const arch = evalBezierPath1D(u, 0.1, 1.0, 1.0, 0.1);
        y += (-smile * 3.6 + wide * 0.65) * arch;

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.10);
        [x, y] = applyHeadTransform(x, y, 0.64, 0.60, 0.045);
      } else if (id === 'eye_L_crease' || id === 'eye_R_crease') {
        const isLeft = id === 'eye_L_crease';
        const open = isLeft ? openL : openR;
        const smile = isLeft ? smileL : smileR;
        const eyeCx = b.x + b.w * 0.5;
        const closeAmt = Math.max(0, 1 - open);
        const wide = smoothstep(1.0, 1.25, open);
        const curve = evalBezierPath1D(u, 0.5, 1.08, 1.08, 0.5);
        y += closeAmt * 11.0 * curve - wide * 4.8 * curve - smile * 1.8 * curve;

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.10);
        [x, y] = applyHeadTransform(x, y, 0.66, 0.62, 0.045);
      } else if (id === 'eye_L_closed' || id === 'eye_R_closed') {
        const isLeft = id === 'eye_L_closed';
        const smile = isLeft ? smileL : smileR;
        const eyeCx = b.x + b.w * 0.5;
        const arch = 4 * u * (1 - u);
        y += (-2.35 * smile + 0.85 * (1 - smile)) * arch;

        const sideSign = isLeft ? 1 : -1;
        x = eyeCx + (x - eyeCx) * (1 - Math.max(0, -ax * sideSign) * 0.10);
        [x, y] = applyHeadTransform(x, y, 0.65, 0.61, 0.045);
      } else if (id === 'brow_L' || id === 'brow_R') {
        const isLeft = id === 'brow_L';
        const browY = isLeft ? p.ParamBrowLY : p.ParamBrowRY;
        const browAngle = isLeft ? p.ParamBrowLAngle : p.ParamBrowRAngle;
        const browForm = isLeft ? p.ParamBrowLForm : p.ParamBrowRForm;
        const cx = b.x + b.w * 0.5;
        const cy = b.y + b.h * 0.5;

        const archCurve = evalBezierPath1D(u, -0.3, 1.0, 1.0, -0.3);
        y -= browForm * 3.8 * archCurve;

        // V9.5 Local Inner/Outer Brow S-Shape Bias (inner=1 near glabella, 0 at outer tail; + raises inner for B08/B04, - furrows for B07!)
        const inner = isLeft ? 1 - u : u;
        y += browInnerBias * (-3.6 * Math.pow(inner, 1.7) + 1.4 * Math.pow(1 - inner, 1.5));

        // FIXED Cubism-standard polarity: +browAngle raises inner brow (/ \ worried/gentle), -browAngle lowers inner (\ / focused)!
        const angleRad = browAngle * 0.22 * (isLeft ? 1 : -1);
        [x, y] = rotate2D(x, y, cx, cy, angleRad);
        y -= browY * 10.5;

        [x, y] = applyHeadTransform(x, y, 0.66, 0.64, 0.045);
      } else if (id === 'mouth_closed') {
        const cx = b.x + b.w * 0.5;
        const t = Math.abs(u * 2 - 1);
        const corner = Math.pow(t, 1.65);
        const widthFactor = Math.max(0.76, 1.0 + Math.max(0, mouthForm) * 0.06 - mouthPucker * 0.14);

        x = cx + (x - cx) * widthFactor + mouthShiftX;
        y -= mouthForm * (mouthForm >= 0 ? 2.65 : 2.9) * corner;
        y -= mouthX * (u - 0.5) * 3.2;

        [x, y] = applyHeadTransform(x, y, 0.65, 0.60, 0.045);
      } else if (id === 'mouth_puff_closed' || id === 'mouth_grieved') {
        const cx = b.x + b.w * 0.5;
        const t = Math.abs(u * 2 - 1);
        const corner = Math.pow(t, 1.65);
        // Gentle 0.25x follow so dedicated hand-painted B05/B08 lip sprites stay sculptural without double-bending!
        x = cx + (x - cx) * (1.0 - mouthPucker * 0.06) + mouthShiftX * 0.8;
        y -= mouthForm * 0.65 * corner;
        y -= mouthX * (u - 0.5) * 2.0;

        [x, y] = applyHeadTransform(x, y, 0.65, 0.60, 0.045);
      } else if (id === 'mouth_pout') {
        const cx = b.x + b.w * 0.5;
        const cy = b.y + b.h * 0.5;
        const poutScaleX = Math.max(0.78, 0.86 + mouthFunnel * 0.22 - mouthPucker * 0.10);
        const poutScaleY = Math.max(0.74, 0.74 + mouthOpen * 0.42 + mouthFunnel * 0.12 - mouthPucker * 0.06);
        x = cx + (x - cx) * poutScaleX + mouthShiftX * 0.85;
        y = cy + (y - cy) * poutScaleY;
        [x, y] = applyHeadTransform(x, y, 0.66, 0.61, 0.045);
      } else if (id === 'mouth_cavity' || id === 'mouth_lip_open') {
        const cx = b.x + b.w * 0.5;
        const topY = b.y + b.h * 0.24;
        const cornerLift = evalBezierPath1D(u, 1.0, 0.0, 0.0, 1.0) * (1 - v * 0.65);
        x = cx + (x - cx) * Math.max(0.42, mouthScaleX) + mouthShiftX;
        y = topY + (y - topY) * mouthScaleY - mouthForm * 4.2 * cornerLift;
        y -= mouthX * (u - 0.5) * 4.8;

        [x, y] = applyHeadTransform(x, y, 0.65, 0.60, 0.045);
      } else if (id === 'mouth_teeth') {
        const cx = b.x + b.w * 0.5;
        const topY = b.y + b.h * 0.22;
        x = cx + (x - cx) * Math.max(0.55, mouthScaleX * 0.92) + mouthShiftX * 0.85;
        y = topY + (y - topY) * (0.55 + mouthOpen * 0.45) - mouthForm * 1.5;

        [x, y] = applyHeadTransform(x, y, 0.65, 0.60, 0.045);
      } else if (id === 'mouth_tongue') {
        const cx = b.x + b.w * 0.5;
        const topY = b.y + b.h * 0.15;
        x = cx + (x - cx) * Math.max(0.5, mouthScaleX * 0.95) + mouthShiftX * 0.8;
        y = topY + (y - topY) * (0.38 + mouthOpen * 0.8) + mouthOpen * 3.2 + mouthPucker * 2.2;

        [x, y] = applyHeadTransform(x, y, 0.65, 0.60, 0.045);
      } else if (id === 'hair_side_R' || id === 'hair_side_L') {
        const isLeft = id === 'hair_side_L';
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const midW = Math.sin(v * Math.PI * 0.85);
        const tipW = Math.pow(v, 1.75);
        const asym = isLeft ? 1.05 : 0.95;
        const swayX = (p.ParamHairSide1 * 15 * midW + p.ParamHairSide2 * 30 * tipW) * asym;
        const liftY = -Math.abs(p.ParamHairSide2) * 6.0 * tipW;
        x += swayX;
        y += liftY;
        [x, y] = rotate2D(x, y, rootX, rootY, p.ParamHairSide1 * 0.07);

        const sideSign = isLeft ? 1 : -1;
        const parallaxX = 0.50 + ax * sideSign * 0.08;
        [x, y] = applyHeadTransform(x, y, parallaxX, 0.52, 0.045);
      } else if (id === 'hair_bangs') {
        const tipW = Math.pow(Math.max(0, (v - 0.18) / 0.82), 1.65);
        x += p.ParamHairFront * 15 * tipW;
        y -= Math.abs(p.ParamHairFront) * 2.8 * tipW;
        // Cohesive crown-to-bangs parallax (0.60) so bangs stay seamlessly welded to crown & eyes!
        [x, y] = applyHeadTransform(x, y, 0.60, 0.58, 0.045);
      } else if (id === 'ahoge') {
        const rootX = part.meta.pivot[0] * W;
        const rootY = part.meta.pivot[1] * H;
        const tipFlex = 1 - v;
        y = rootY + (y - rootY) * (1 + p.ParamCatEarBounce * 0.085);
        x += p.ParamAhoge * 11 * tipFlex * tipFlex;
        [x, y] = rotate2D(x, y, rootX, rootY, p.ParamAhoge * 0.36);
        [x, y] = applyHeadTransform(x, y, 0.72, 0.88, 0.04);
      }

      dst[i] = x;
      dst[i + 1] = y;
    }

    return { opacity, ledGlow, cheekBlush, sparkleBoost };
  }

  private drawPartMesh(
    part: LoadedPart,
    opacity: number,
    ledGlow: number,
    cheekBlush: number,
    sparkleBoost: number,
    mode: 0 | 1 | 2 | 3,
    offsetX = 0,
    offsetY = 0
  ): void {
    const gl = this.gl;

    gl.bindBuffer(gl.ARRAY_BUFFER, part.vertexBuffer);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, part.deformedPositions);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

    gl.bindBuffer(gl.ARRAY_BUFFER, part.uvBuffer);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 0, 0);

    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, part.texture);
    gl.uniform1i(this.uTex, 0);
    gl.uniform2f(this.uOffsetPx, offsetX, offsetY);
    gl.uniform1f(this.uOpacity, opacity);
    gl.uniform1f(this.uAlphaCutoff, 0.32);
    gl.uniform1f(this.uLedGlow, ledGlow);
    gl.uniform1f(this.uCheekBlush, cheekBlush);
    gl.uniform1f(this.uSparkleBoost, sparkleBoost);
    gl.uniform1i(this.uMode, mode);

    if (mode === 1) {
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, part.wireIndexBuffer);
      gl.drawElements(gl.LINES, part.wireIndexCount, gl.UNSIGNED_SHORT, 0);
    } else {
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, part.indexBuffer);
      gl.drawElements(gl.TRIANGLES, part.indexCount, gl.UNSIGNED_SHORT, 0);
    }
  }

  public render(params: ParamValues, options: RenderOptions): void {
    const gl = this.gl;
    const manifest = this.manifest;
    if (!manifest || this.parts.length === 0) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const displayW = Math.max(1, Math.floor(this.canvas.clientWidth * dpr));
    const displayH = Math.max(1, Math.floor(this.canvas.clientHeight * dpr));
    if (this.canvas.width !== displayW || this.canvas.height !== displayH) {
      this.canvas.width = displayW;
      this.canvas.height = displayH;
    }

    gl.viewport(0, 0, displayW, displayH);
    gl.clearStencil(0);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.STENCIL_BUFFER_BIT);

    gl.useProgram(this.program);
    gl.uniform2f(this.uCanvasSize, manifest.canvasWidth, manifest.canvasHeight);
    gl.uniform2f(this.uViewportSize, displayW, displayH);
    gl.uniform1f(this.uZoom, options.zoom);
    gl.uniform2f(this.uPan, options.panX, options.panY);

    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);

    const timeSec = performance.now() / 1000;
    const states = new Map<
      string,
      { opacity: number; ledGlow: number; cheekBlush: number; sparkleBoost: number }
    >();
    for (const part of this.parts) {
      states.set(part.meta.id, this.deformPart(part, params, manifest, timeSec));
    }

    const axNorm = params.ParamAngleX / 30;
    const bangsPart = this.partMap.get('hair_bangs');

    for (const part of this.parts) {
      if (!part.meta.visible) continue;
      const st = states.get(part.meta.id)!;
      if (st.opacity <= 0.004) continue;

      if (part.meta.clipBy) {
        const maskPart = this.partMap.get(part.meta.clipBy);
        const maskState = maskPart ? states.get(maskPart.meta.id) : null;
        if (maskPart && maskPart.meta.visible && maskState && maskState.opacity > 0.01) {
          gl.enable(gl.STENCIL_TEST);
          gl.clear(gl.STENCIL_BUFFER_BIT);
          gl.colorMask(false, false, false, false);
          gl.stencilFunc(gl.ALWAYS, 1, 0xff);
          gl.stencilOp(gl.KEEP, gl.KEEP, gl.REPLACE);
          this.drawPartMesh(maskPart, 1, 0, 0, 0, 2);

          gl.colorMask(true, true, true, true);
          gl.stencilFunc(gl.EQUAL, 1, 0xff);
          gl.stencilOp(gl.KEEP, gl.KEEP, gl.KEEP);
          this.drawPartMesh(part, st.opacity, st.ledGlow, st.cheekBlush, st.sparkleBoost, 0);
          gl.disable(gl.STENCIL_TEST);
        }
      } else {
        this.drawPartMesh(part, st.opacity, st.ledGlow, st.cheekBlush, st.sparkleBoost, 0);
      }

      // Anime Pass 1: Dynamic Forehead Cast Shadow from Bangs (clipped strictly inside face_base!)
      if (part.meta.id === 'face_base' && bangsPart && bangsPart.meta.visible) {
        gl.enable(gl.STENCIL_TEST);
        gl.clear(gl.STENCIL_BUFFER_BIT);
        gl.colorMask(false, false, false, false);
        gl.stencilFunc(gl.ALWAYS, 1, 0xff);
        gl.stencilOp(gl.KEEP, gl.KEEP, gl.REPLACE);
        this.drawPartMesh(part, 1, 0, 0, 0, 2);

        gl.colorMask(true, true, true, true);
        gl.stencilFunc(gl.EQUAL, 1, 0xff);
        gl.stencilOp(gl.KEEP, gl.KEEP, gl.KEEP);
        this.drawPartMesh(bangsPart, 0.10 * bangsPart.meta.opacity, 0, 0, 0, 3, -axNorm * 2.8, 4.5);
        gl.disable(gl.STENCIL_TEST);
      }

      // Anime Pass 2: Translucent "透眉 & 透眼" Over-Bangs Pass (clipped strictly inside hair_bangs!)
      // Gives authentic Japanese anime expressiveness: eyebrows & upper lash silhouettes softly peek through bangs!
      if (part.meta.id === 'hair_bangs') {
        gl.enable(gl.STENCIL_TEST);
        gl.clear(gl.STENCIL_BUFFER_BIT);
        gl.colorMask(false, false, false, false);
        gl.stencilFunc(gl.ALWAYS, 1, 0xff);
        gl.stencilOp(gl.KEEP, gl.KEEP, gl.REPLACE);
        this.drawPartMesh(part, 1, 0, 0, 0, 2);

        gl.colorMask(true, true, true, true);
        gl.stencilFunc(gl.EQUAL, 1, 0xff);
        gl.stencilOp(gl.KEEP, gl.KEEP, gl.KEEP);

        // Subtle upper eyelashes & eyelid crease peeking through lower bang tips (26% translucency)
        const lashThroughIds = [
          'eye_R_lashes_upper',
          'eye_L_lashes_upper',
          'eye_R_crease',
          'eye_L_crease',
          'eye_R_closed',
          'eye_L_closed',
        ];
        // V9.4 Restrained over-bangs translucent pass (lashes 8%, brows 26%) so silky bangs stay crisp & natural!
        for (const tid of lashThroughIds) {
          const tp = this.partMap.get(tid);
          const tst = tp ? states.get(tid) : null;
          if (tp && tp.meta.visible && tst && tst.opacity > 0.02) {
            this.drawPartMesh(tp, tst.opacity * 0.08, 0, 0, 0, 0);
          }
        }

        // Anime "透眉" eyebrows subtly peeking through bangs (26% refined translucency)
        for (const bid of ['brow_R', 'brow_L']) {
          const bp = this.partMap.get(bid);
          const bst = bp ? states.get(bid) : null;
          if (bp && bp.meta.visible && bst && bst.opacity > 0.02) {
            this.drawPartMesh(bp, bst.opacity * 0.26, 0, 0, 0, 0);
          }
        }

        gl.disable(gl.STENCIL_TEST);
      }
    }

    if (options.showMeshWireframe) {
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      for (const part of this.parts) {
        if (!part.meta.visible) continue;
        const st = states.get(part.meta.id)!;
        if (st.opacity <= 0.05) continue;
        this.drawPartMesh(part, 0.45, 0, 0, 0, 1);
      }
    }
  }

  public captureSnapshot(): string {
    return this.canvas.toDataURL('image/png');
  }

  public dispose(): void {
    this.disposed = true;
    const gl = this.gl;
    for (const p of this.parts) {
      gl.deleteTexture(p.texture);
      gl.deleteBuffer(p.vertexBuffer);
      gl.deleteBuffer(p.uvBuffer);
      gl.deleteBuffer(p.indexBuffer);
      gl.deleteBuffer(p.wireIndexBuffer);
    }
    gl.deleteProgram(this.program);
  }
}

// Never allow Vite HMR to keep an older Live2DWebGLRenderer class instance in React useRef
// when new rig parts or deformation formulas are introduced.
const viteHot = (import.meta as unknown as { hot?: { decline: () => void } }).hot;
if (viteHot) {
  viteHot.decline();
}
