export type ParamId =
  | 'ParamAngleX'
  | 'ParamAngleY'
  | 'ParamAngleZ'
  | 'ParamEyeLOpen'
  | 'ParamEyeROpen'
  | 'ParamEyeLSmile'
  | 'ParamEyeRSmile'
  | 'ParamEyeBallX'
  | 'ParamEyeBallY'
  | 'ParamEyeStarry'
  | 'ParamEyeMoist'
  | 'ParamBrowLY'
  | 'ParamBrowRY'
  | 'ParamBrowLAngle'
  | 'ParamBrowRAngle'
  | 'ParamBrowLForm'
  | 'ParamBrowRForm'
  | 'ParamBrowInnerBias'
  | 'ParamMouthOpenY'
  | 'ParamMouthForm'
  | 'ParamMouthFunnel'
  | 'ParamMouthPucker'
  | 'ParamMouthPuffClosed'
  | 'ParamMouthSad'
  | 'ParamMouthX'
  | 'ParamCheekPuff'
  | 'ParamCheek'
  | 'ParamBlushDetail'
  | 'ParamBodyAngleX'
  | 'ParamBodyAngleY'
  | 'ParamBodyAngleZ'
  | 'ParamArmL'
  | 'ParamArmR'
  | 'ParamBreath'
  | 'ParamCatEarGlow'
  // Live2D Physics3 Multi-Stage Pendulum Outputs
  | 'ParamHairFront'
  | 'ParamHairSide1'
  | 'ParamHairSide2'
  | 'ParamHairBack1'
  | 'ParamHairBack2'
  | 'ParamAhoge'
  | 'ParamCatEarBounce'
  | 'ParamEyeJellyX'
  | 'ParamEyeJellyY'
  | 'ParamLashWiggle'
  | 'ParamSkirtSway'
  | 'ParamRibbonSway';

export type ParamGroupId = 'head' | 'eyes' | 'brows' | 'mouth' | 'body' | 'physics';

export interface ParamDefinition {
  id: ParamId;
  label: string;
  labelZh: string;
  group: ParamGroupId;
  min: number;
  max: number;
  defaultValue: number;
  step: number;
  unit?: string;
  readOnlyPhysics?: boolean;
}

export type ParamValues = Record<ParamId, number>;

export interface PartRect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface StudioCharacter {
  id: 'sunflower_gpt';
  name: string;
  studioTitle: string;
  rigUrl: string;
}

export const STUDIO_CHARACTERS: StudioCharacter[] = [
  { id: 'sunflower_gpt', name: '官设 4K 旗舰', studioTitle: 'Claude娘 Live2D Studio', rigUrl: './model/rig.json?v=v95' },
];

export interface Live2DPartMeta {
  id: string;
  name: string;
  nameZh: string;
  group: 'hair' | 'head' | 'face' | 'accessory' | 'body';
  src: string;
  zIndex: number;
  pivot: [number, number];
  bounds: PartRect;
  meshCols: number;
  meshRows: number;
  visible: boolean;
  opacity: number;
  clipBy?: string;
}

export interface RigManifest {
  modelName: string;
  version: string;
  canvasWidth: number;
  canvasHeight: number;
  headPivot: [number, number];
  neckPivot: [number, number];
  eyeLCenter: [number, number];
  eyeRCenter: [number, number];
  mouthCenter: [number, number];
  parts: Live2DPartMeta[];
}

export interface ExpressionPreset {
  id: string;
  name: string;
  nameZh: string;
  accent: string;
  description: string;
  params: Partial<ParamValues>;
}

export interface VowelPreset {
  id: 'A' | 'I' | 'U' | 'E' | 'O' | 'REST';
  label: string;
  kana: string;
  params: Partial<ParamValues>;
}

export interface PhysicsConfig {
  enabled: boolean;
  hairStiffness: number;
  hairDamping: number;
  eyeJellyIntensity: number;
  clothIntensity: number;
  earBounce: number;
  breathEnabled: boolean;
  breathSpeed: number;
  breathAmp: number;
  autoBlink: boolean;
  blinkInterval: number;
  ledPulse: boolean;
}

export type TrackingMode = 'manual' | 'cursor' | 'demo' | 'webcam';
export type TrackingSource = 'webcam' | 'iphone';

export interface IPhoneBridgeStatus {
  connected: boolean;
  receiving: boolean;
  iphoneIp: string;
  iphonePort: number;
  listenPort: number;
  pps: number;
  pcIps: string[];
  lastError: string | null;
}

export interface SharedStudioControl {
  characterId?: StudioCharacter['id'];
  expressionId?: string;
  partVisibility?: Record<string, boolean>;
  calibrateSeq?: number;
  trackingConfig?: Partial<FaceTrackingConfig>;
}

export interface FaceTrackingConfig {
  mode: TrackingMode;
  mirror: boolean;
  privacyMode: boolean;
  smoothing: number;
  headSensitivity: number;
  eyeSensitivity: number;
  mouthSensitivity: number;
  showLandmarks: boolean;
  audioLipSync: boolean;
}

export interface TrackingTelemetry {
  active: boolean;
  fps: number;
  faceDetected: boolean;
  confidence: number;
  headYaw: number;
  headPitch: number;
  headRoll: number;
  jawOpen: number;
  eyeBlinkL: number;
  eyeBlinkR: number;
  error?: string;
}

export interface RenderOptions {
  showMeshWireframe: boolean;
  showPivots: boolean;
  showBounds: boolean;
  backgroundStyle: 'studio' | 'transparent' | 'dark' | 'chroma';
  zoom: number;
  panX: number;
  panY: number;
}

export const PARAM_DEFINITIONS: ParamDefinition[] = [
  // Head
  { id: 'ParamAngleX', label: 'Angle X', labelZh: '左右转 (X)', group: 'head', min: -30, max: 30, defaultValue: 0, step: 0.5, unit: '°' },
  { id: 'ParamAngleY', label: 'Angle Y', labelZh: '上下抬 (Y)', group: 'head', min: -30, max: 30, defaultValue: 0, step: 0.5, unit: '°' },
  { id: 'ParamAngleZ', label: 'Angle Z', labelZh: '倾斜 (Z)', group: 'head', min: -30, max: 30, defaultValue: 0, step: 0.5, unit: '°' },

  // Eyes (V9.5 Canonical B02 poised serene amber gaze + watery lower-lid tear film for B08!)
  { id: 'ParamEyeLOpen', label: 'Left Eye Open', labelZh: '左眼开合', group: 'eyes', min: 0, max: 1.25, defaultValue: 0.96, step: 0.01 },
  { id: 'ParamEyeROpen', label: 'Right Eye Open', labelZh: '右眼开合', group: 'eyes', min: 0, max: 1.25, defaultValue: 0.96, step: 0.01 },
  { id: 'ParamEyeLSmile', label: 'Left Eye Smile', labelZh: '左眼微笑', group: 'eyes', min: 0, max: 1, defaultValue: 0.02, step: 0.01 },
  { id: 'ParamEyeRSmile', label: 'Right Eye Smile', labelZh: '右眼微笑', group: 'eyes', min: 0, max: 1, defaultValue: 0.02, step: 0.01 },
  { id: 'ParamEyeBallX', label: 'Gaze X', labelZh: '视线水平', group: 'eyes', min: -1, max: 1, defaultValue: 0, step: 0.01 },
  { id: 'ParamEyeBallY', label: 'Gaze Y', labelZh: '视线垂直', group: 'eyes', min: -1, max: 1, defaultValue: 0.0, step: 0.01 },
  { id: 'ParamEyeStarry', label: 'Starry Eyes', labelZh: '星星眼', group: 'eyes', min: 0, max: 1, defaultValue: 0, step: 0.01 },
  { id: 'ParamEyeMoist', label: 'Eye Moisture', labelZh: '眼眶水光', group: 'eyes', min: 0, max: 1, defaultValue: 0, step: 0.01 },

  // Brows
  { id: 'ParamBrowLY', label: 'Left Brow Y', labelZh: '左眉高低', group: 'brows', min: -1, max: 1, defaultValue: 0.0, step: 0.01 },
  { id: 'ParamBrowRY', label: 'Right Brow Y', labelZh: '右眉高低', group: 'brows', min: -1, max: 1, defaultValue: 0.0, step: 0.01 },
  { id: 'ParamBrowLAngle', label: 'Left Brow Angle', labelZh: '左眉倾角', group: 'brows', min: -1, max: 1, defaultValue: 0.0, step: 0.01 },
  { id: 'ParamBrowRAngle', label: 'Right Brow Angle', labelZh: '右眉倾角', group: 'brows', min: -1, max: 1, defaultValue: 0.0, step: 0.01 },
  { id: 'ParamBrowLForm', label: 'Left Brow Arch', labelZh: '左眉弯曲', group: 'brows', min: -1, max: 1, defaultValue: 0.0, step: 0.01 },
  { id: 'ParamBrowRForm', label: 'Right Brow Arch', labelZh: '右眉弯曲', group: 'brows', min: -1, max: 1, defaultValue: 0.0, step: 0.01 },
  { id: 'ParamBrowInnerBias', label: 'Inner Brow Bias', labelZh: '眉头起伏', group: 'brows', min: -1, max: 1, defaultValue: 0.0, step: 0.01 },

  // Mouth (V9.5 5-Mode Mouth State Machine: Serene / Smile / O-Funnel / Puff Closed B05 / Grieved B08!)
  { id: 'ParamMouthOpenY', label: 'Mouth Open', labelZh: '张口幅度', group: 'mouth', min: 0, max: 1, defaultValue: 0.0, step: 0.01 },
  { id: 'ParamMouthForm', label: 'Mouth Form', labelZh: '嘴角弧度', group: 'mouth', min: -1, max: 1, defaultValue: 0.02, step: 0.01 },
  { id: 'ParamMouthFunnel', label: 'Mouth Funnel', labelZh: '圆唇 (O)', group: 'mouth', min: 0, max: 1, defaultValue: 0, step: 0.01 },
  { id: 'ParamMouthPucker', label: 'Mouth Pucker', labelZh: '嘟嘴 (U)', group: 'mouth', min: 0, max: 1, defaultValue: 0, step: 0.01 },
  { id: 'ParamMouthPuffClosed', label: 'Puff Closed Lip', labelZh: '鼓腮闭唇', group: 'mouth', min: 0, max: 1, defaultValue: 0, step: 0.01 },
  { id: 'ParamMouthSad', label: 'Grieved Lip', labelZh: '委屈闭唇', group: 'mouth', min: 0, max: 1, defaultValue: 0, step: 0.01 },
  { id: 'ParamMouthX', label: 'Mouth X', labelZh: '嘴角偏移', group: 'mouth', min: -1, max: 1, defaultValue: 0, step: 0.01 },
  { id: 'ParamCheekPuff', label: 'Cheek Puff', labelZh: '鼓腮', group: 'mouth', min: 0, max: 1, defaultValue: 0, step: 0.01 },
  { id: 'ParamCheek', label: 'Cheek Blush', labelZh: '脸颊红晕', group: 'mouth', min: 0, max: 1, defaultValue: 0.05, step: 0.01 },
  { id: 'ParamBlushDetail', label: 'Blush Hatching', labelZh: '害羞斜纹', group: 'mouth', min: 0, max: 1, defaultValue: 0, step: 0.01 },

  // Body & FX
  { id: 'ParamBodyAngleX', label: 'Body X', labelZh: '身体左右转', group: 'body', min: -15, max: 15, defaultValue: 0, step: 0.5, unit: '°' },
  { id: 'ParamBodyAngleY', label: 'Body Y', labelZh: '身体前后仰', group: 'body', min: -10, max: 10, defaultValue: 0, step: 0.5, unit: '°' },
  { id: 'ParamBodyAngleZ', label: 'Body Z', labelZh: '身体倾斜', group: 'body', min: -12, max: 12, defaultValue: 0, step: 0.5, unit: '°' },
  { id: 'ParamArmL', label: 'Left Arm', labelZh: '左臂摆动', group: 'body', min: -1, max: 1, defaultValue: 0, step: 0.02 },
  { id: 'ParamArmR', label: 'Right Arm', labelZh: '右臂摆动', group: 'body', min: -1, max: 1, defaultValue: 0, step: 0.02 },
  { id: 'ParamBreath', label: 'Breath', labelZh: '呼吸', group: 'body', min: 0, max: 1, defaultValue: 0.5, step: 0.01 },
  { id: 'ParamCatEarGlow', label: 'Amber Shimmer', labelZh: '向日葵微光', group: 'body', min: 0, max: 1.5, defaultValue: 0.35, step: 0.01 },

  // Physics Outputs
  { id: 'ParamHairFront', label: 'Bangs', labelZh: '前刘海', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamHairSide1', label: 'Side Hair Mid', labelZh: '侧发中段', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamHairSide2', label: 'Side Hair Tip', labelZh: '侧发发梢', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamHairBack1', label: 'Back Hair Mid', labelZh: '后发中段', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamHairBack2', label: 'Back Hair Tip', labelZh: '后发发尾', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamAhoge', label: 'Ahoge', labelZh: '呆毛', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamCatEarBounce', label: 'Sunflower Ornament', labelZh: '向日葵发饰', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamEyeJellyX', label: 'Eye Jelly X', labelZh: '眼部高光 X', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamEyeJellyY', label: 'Eye Jelly Y', labelZh: '眼部高光 Y', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamLashWiggle', label: 'Lash Wiggle', labelZh: '睫毛微颤', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamSkirtSway', label: 'Skirt', labelZh: '裙摆', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
  { id: 'ParamRibbonSway', label: 'Tassels', labelZh: '双流苏摆动', group: 'physics', min: -1.2, max: 1.2, defaultValue: 0, step: 0.01, readOnlyPhysics: true },
];

export function createDefaultParams(): ParamValues {
  const out = {} as ParamValues;
  for (const def of PARAM_DEFINITIONS) {
    out[def.id] = def.defaultValue;
  }
  return out;
}

export const VOWEL_PRESETS: VowelPreset[] = [
  { id: 'REST', label: '闭', kana: '–', params: { ParamMouthOpenY: 0, ParamMouthForm: 0.05, ParamMouthFunnel: 0, ParamMouthPucker: 0, ParamMouthPuffClosed: 0, ParamMouthSad: 0, ParamMouthX: 0 } },
  { id: 'A', label: 'A', kana: 'あ', params: { ParamMouthOpenY: 0.95, ParamMouthForm: 0.45, ParamMouthFunnel: 0.15, ParamMouthPucker: 0, ParamMouthPuffClosed: 0, ParamMouthSad: 0, ParamMouthX: 0 } },
  { id: 'I', label: 'I', kana: 'い', params: { ParamMouthOpenY: 0.34, ParamMouthForm: 1.0, ParamMouthFunnel: 0, ParamMouthPucker: 0, ParamMouthPuffClosed: 0, ParamMouthSad: 0, ParamMouthX: 0 } },
  { id: 'U', label: 'U', kana: 'う', params: { ParamMouthOpenY: 0.42, ParamMouthForm: -0.45, ParamMouthFunnel: 0.65, ParamMouthPucker: 0.92, ParamMouthPuffClosed: 0, ParamMouthSad: 0, ParamMouthX: 0 } },
  { id: 'E', label: 'E', kana: 'え', params: { ParamMouthOpenY: 0.62, ParamMouthForm: 0.65, ParamMouthFunnel: 0.05, ParamMouthPucker: 0, ParamMouthPuffClosed: 0, ParamMouthSad: 0, ParamMouthX: 0 } },
  { id: 'O', label: 'O', kana: 'お', params: { ParamMouthOpenY: 0.82, ParamMouthForm: -0.35, ParamMouthFunnel: 0.95, ParamMouthPucker: 0.48, ParamMouthPuffClosed: 0, ParamMouthSad: 0, ParamMouthX: 0 } },
];

export const EXPRESSION_PRESETS: ExpressionPreset[] = [
  {
    id: 'default',
    name: 'Calm',
    nameZh: '平静',
    accent: '#C4622D',
    description: '官设 B02 平静 · 琥珀金清冷凝视',
    params: {
      ParamEyeLOpen: 0.96,
      ParamEyeROpen: 0.96,
      ParamEyeLSmile: 0.02,
      ParamEyeRSmile: 0.02,
      ParamEyeBallY: 0.0,
      ParamEyeStarry: 0,
      ParamEyeMoist: 0,
      ParamBrowLY: 0.0,
      ParamBrowRY: 0.0,
      ParamBrowLAngle: 0.0,
      ParamBrowRAngle: 0.0,
      ParamBrowLForm: 0.0,
      ParamBrowRForm: 0.0,
      ParamBrowInnerBias: 0.0,
      ParamMouthOpenY: 0.0,
      ParamMouthForm: 0.02,
      ParamMouthFunnel: 0,
      ParamMouthPucker: 0,
      ParamMouthPuffClosed: 0,
      ParamMouthSad: 0,
      ParamMouthX: 0,
      ParamCheekPuff: 0,
      ParamCheek: 0.05,
      ParamBlushDetail: 0,
      ParamCatEarGlow: 0.35,
    },
  },
  {
    id: 'happy',
    name: 'Gentle Smile',
    nameZh: '微笑',
    accent: '#E07A38',
    description: '官设 B01 自然微笑 · 闭唇含笑眉眼微弯',
    params: {
      ParamEyeLOpen: 0.95,
      ParamEyeROpen: 0.95,
      ParamEyeLSmile: 0.38,
      ParamEyeRSmile: 0.38,
      ParamEyeBallY: 0.0,
      ParamEyeStarry: 0,
      ParamEyeMoist: 0,
      ParamBrowLY: 0.11,
      ParamBrowRY: 0.11,
      ParamBrowLAngle: 0.10,
      ParamBrowRAngle: 0.10,
      ParamBrowLForm: 0.18,
      ParamBrowRForm: 0.18,
      ParamBrowInnerBias: 0.0,
      ParamMouthOpenY: 0.0,
      ParamMouthForm: 0.72,
      ParamMouthFunnel: 0,
      ParamMouthPucker: 0,
      ParamMouthPuffClosed: 0,
      ParamMouthSad: 0,
      ParamMouthX: 0.03,
      ParamCheekPuff: 0,
      ParamCheek: 0.22,
      ParamBlushDetail: 0.10,
      ParamCatEarGlow: 0.45,
    },
  },
  {
    id: 'surprised',
    name: 'Surprised',
    nameZh: '惊讶',
    accent: '#E8A54B',
    description: '官设 B03 惊讶 · 睁大双眸微张小圆唇',
    params: {
      ParamEyeLOpen: 1.25,
      ParamEyeROpen: 1.25,
      ParamEyeLSmile: 0.0,
      ParamEyeRSmile: 0.0,
      ParamEyeBallY: 0.0,
      ParamEyeStarry: 0.05,
      ParamEyeMoist: 0,
      ParamBrowLY: 0.62,
      ParamBrowRY: 0.62,
      ParamBrowLAngle: 0.16,
      ParamBrowRAngle: 0.16,
      ParamBrowLForm: 0.42,
      ParamBrowRForm: 0.42,
      ParamBrowInnerBias: 0.10,
      ParamMouthOpenY: 0.40,
      ParamMouthForm: -0.05,
      ParamMouthFunnel: 0.88,
      ParamMouthPucker: 0.30,
      ParamMouthPuffClosed: 0,
      ParamMouthSad: 0,
      ParamMouthX: 0,
      ParamCheekPuff: 0,
      ParamCheek: 0.14,
      ParamBlushDetail: 0,
      ParamCatEarGlow: 0.35,
    },
  },
  {
    id: 'shy',
    name: 'Shy',
    nameZh: '害羞',
    accent: '#F07586',
    description: '官设 B04 害羞 · 半垂柔眸与双颊斜纹泛红',
    params: {
      ParamEyeLOpen: 0.78,
      ParamEyeROpen: 0.78,
      ParamEyeLSmile: 0.24,
      ParamEyeRSmile: 0.24,
      ParamEyeBallY: -0.35,
      ParamEyeStarry: 0,
      ParamEyeMoist: 0.08,
      ParamBrowLY: 0.14,
      ParamBrowRY: 0.14,
      ParamBrowLAngle: 0.34,
      ParamBrowRAngle: 0.34,
      ParamBrowLForm: 0.14,
      ParamBrowRForm: 0.14,
      ParamBrowInnerBias: 0.22,
      ParamMouthOpenY: 0.0,
      ParamMouthForm: 0.32,
      ParamMouthFunnel: 0,
      ParamMouthPucker: 0,
      ParamMouthPuffClosed: 0,
      ParamMouthSad: 0,
      ParamMouthX: 0,
      ParamCheekPuff: 0,
      ParamCheek: 0.88,
      ParamBlushDetail: 0.90,
      ParamCatEarGlow: 0.35,
    },
  },
  {
    id: 'puff',
    name: 'Pout Puff',
    nameZh: '鼓腮',
    accent: '#E88B6A',
    description: '官设 B05 鼓腮 · 气鼓鼓抿紧小嘴与局部鼓颊',
    params: {
      ParamEyeLOpen: 0.89,
      ParamEyeROpen: 0.89,
      ParamEyeLSmile: 0.04,
      ParamEyeRSmile: 0.04,
      ParamEyeBallY: 0.0,
      ParamEyeStarry: 0,
      ParamEyeMoist: 0,
      ParamBrowLY: -0.14,
      ParamBrowRY: -0.14,
      ParamBrowLAngle: -0.18,
      ParamBrowRAngle: -0.18,
      ParamBrowLForm: -0.10,
      ParamBrowRForm: -0.10,
      ParamBrowInnerBias: -0.12,
      ParamMouthOpenY: 0.0,
      ParamMouthForm: -0.15,
      ParamMouthFunnel: 0,
      ParamMouthPucker: 0.55,
      ParamMouthPuffClosed: 1.0,
      ParamMouthSad: 0,
      ParamMouthX: 0,
      ParamCheekPuff: 0.85,
      ParamCheek: 0.26,
      ParamBlushDetail: 0.25,
      ParamCatEarGlow: 0.35,
    },
  },
  {
    id: 'sleepy',
    name: 'Closed Smile',
    nameZh: '闭眼轻笑',
    accent: '#D9824B',
    description: '官设 B06 闭眼轻笑 · 弯月羽睫温柔含笑',
    params: {
      ParamEyeLOpen: 0.0,
      ParamEyeROpen: 0.0,
      ParamEyeLSmile: 0.94,
      ParamEyeRSmile: 0.94,
      ParamEyeBallY: 0.0,
      ParamEyeStarry: 0,
      ParamEyeMoist: 0,
      ParamBrowLY: 0.15,
      ParamBrowRY: 0.15,
      ParamBrowLAngle: 0.14,
      ParamBrowRAngle: 0.14,
      ParamBrowLForm: 0.24,
      ParamBrowRForm: 0.24,
      ParamBrowInnerBias: 0.0,
      ParamMouthOpenY: 0.0,
      ParamMouthForm: 0.84,
      ParamMouthFunnel: 0,
      ParamMouthPucker: 0,
      ParamMouthPuffClosed: 0,
      ParamMouthSad: 0,
      ParamMouthX: 0,
      ParamCheekPuff: 0,
      ParamCheek: 0.30,
      ParamBlushDetail: 0.12,
      ParamCatEarGlow: 0.40,
    },
  },
  {
    id: 'focused',
    name: 'Serious',
    nameZh: '认真',
    accent: '#2B2420',
    description: '官设 B07 认真 · 眉头微锁冷静专注',
    params: {
      ParamEyeLOpen: 0.92,
      ParamEyeROpen: 0.92,
      ParamEyeLSmile: 0,
      ParamEyeRSmile: 0,
      ParamEyeBallY: 0.0,
      ParamEyeStarry: 0,
      ParamEyeMoist: 0,
      ParamBrowLY: -0.19,
      ParamBrowRY: -0.19,
      ParamBrowLAngle: -0.26,
      ParamBrowRAngle: -0.26,
      ParamBrowLForm: -0.18,
      ParamBrowRForm: -0.18,
      ParamBrowInnerBias: -0.58,
      ParamMouthOpenY: 0,
      ParamMouthForm: -0.20,
      ParamMouthFunnel: 0,
      ParamMouthPucker: 0,
      ParamMouthPuffClosed: 0,
      ParamMouthSad: 0,
      ParamMouthX: 0,
      ParamCheekPuff: 0,
      ParamCheek: 0.04,
      ParamBlushDetail: 0,
      ParamCatEarGlow: 0.35,
    },
  },
  {
    id: 'grieved',
    name: 'Grieved',
    nameZh: '委屈',
    accent: '#A78BFA',
    description: '官设 B08 委屈 · 八字柔眉、下睑水雾与委屈小嘴',
    params: {
      ParamEyeLOpen: 0.87,
      ParamEyeROpen: 0.87,
      ParamEyeLSmile: 0.0,
      ParamEyeRSmile: 0.0,
      ParamEyeBallY: 0.0,
      ParamEyeStarry: 0,
      ParamEyeMoist: 0.88,
      ParamBrowLY: 0.08,
      ParamBrowRY: 0.08,
      ParamBrowLAngle: 0.38,
      ParamBrowRAngle: 0.38,
      ParamBrowLForm: -0.16,
      ParamBrowRForm: -0.16,
      ParamBrowInnerBias: 0.82,
      ParamMouthOpenY: 0,
      ParamMouthForm: -0.18,
      ParamMouthFunnel: 0,
      ParamMouthPucker: 0,
      ParamMouthPuffClosed: 0,
      ParamMouthSad: 1.0,
      ParamMouthX: 0,
      ParamCheekPuff: 0,
      ParamCheek: 0.40,
      ParamBlushDetail: 0.28,
      ParamCatEarGlow: 0.35,
    },
  },
  {
    id: 'amused',
    name: 'Wink',
    nameZh: '俏皮眨眼',
    accent: '#D8963B',
    description: '单眼 Wink + 俏皮微扬嘴角 · 彩蛋表情',
    params: {
      ParamEyeLOpen: 0.0,
      ParamEyeROpen: 1.0,
      ParamEyeLSmile: 1.0,
      ParamEyeRSmile: 0.38,
      ParamEyeBallY: 0.0,
      ParamEyeStarry: 0.25,
      ParamEyeMoist: 0,
      ParamBrowLY: 0.22,
      ParamBrowRY: 0.38,
      ParamBrowLAngle: 0.28,
      ParamBrowRAngle: 0.14,
      ParamBrowLForm: 0.25,
      ParamBrowRForm: 0.32,
      ParamBrowInnerBias: 0.0,
      ParamMouthOpenY: 0.42,
      ParamMouthForm: 0.85,
      ParamMouthFunnel: 0,
      ParamMouthPucker: 0,
      ParamMouthPuffClosed: 0,
      ParamMouthSad: 0,
      ParamMouthX: 0.32,
      ParamCheekPuff: 0,
      ParamCheek: 0.48,
      ParamBlushDetail: 0.20,
      ParamCatEarGlow: 0.50,
    },
  },
];
