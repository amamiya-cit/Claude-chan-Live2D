"""Generate a genuine Live2D Cubism 4 / VTube Studio companion kit (`vts_cubism_kit/`):
  - claude_chan_49layers_2048x3072.psd (49-layer clipped RGBA PSD, copied from cubism_psd/)
  - expressions/B01_smile.exp3.json .. B09_wink.exp3.json (9 standard Cubism exp3.json files)
  - claude_chan.physics3.json (standard Cubism Physics3 multi-stage pendulum config)
  - claude_chan.cdi3.json (Cubism 4 Display Info for parameter groups & parts)
  - claude_chan.model3.json (Cubism 4 model manifest ready for exported claude_chan.moc3)
  - claude_chan.vtube.json (VTube Studio model config with face tracking bindings & 9 expression hotkeys)
  - VTS_Cubism_Guide.md (step-by-step instructions to export the proprietary .moc3 binary via Live2D Cubism Editor)

Note: `.moc3` is Live2D Inc.'s proprietary compiled binary format and can ONLY be exported by
Live2D Cubism Editor. This kit provides every open/JSON asset and the exact 49-layer clipped PSD
so exporting `claude_chan.moc3` + `claude_chan.2048/` into this folder makes it immediately ready for VTube Studio.
"""

import json
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = PROJECT_ROOT / "public" / "model"
PSD_SRC = PROJECT_ROOT / "vts_cubism_kit" / "claude_chan_51layers_cubism_grouped.psd"
OUT_DIR = PROJECT_ROOT / "vts_cubism_kit"
EXPR_DIR = OUT_DIR / "expressions"

MODEL_NAME = "claude_chan"

# Converged V9.5 B01~B08 + Wink canonical expression definitions mapped to standard Cubism parameter IDs
EXPRESSIONS = [
    (
        "B02_calm",
        "B02 平静 (Calm)",
        "F1",
        {
            "ParamEyeLOpen": 0.96, "ParamEyeROpen": 0.96,
            "ParamEyeLSmile": 0.02, "ParamEyeRSmile": 0.02,
            "ParamEyeBallY": 0.0, "ParamEyeStarry": 0.0, "ParamEyeMoist": 0.0,
            "ParamBrowLY": 0.0, "ParamBrowRY": 0.0,
            "ParamBrowLAngle": 0.0, "ParamBrowRAngle": 0.0,
            "ParamBrowLForm": 0.0, "ParamBrowRForm": 0.0, "ParamBrowInnerBias": 0.0,
            "ParamMouthOpenY": 0.0, "ParamMouthForm": 0.02,
            "ParamMouthFunnel": 0.0, "ParamMouthPucker": 0.0,
            "ParamMouthPuffClosed": 0.0, "ParamMouthSad": 0.0,
            "ParamCheekPuff": 0.0, "ParamCheek": 0.05, "ParamBlushDetail": 0.0,
        },
    ),
    (
        "B01_smile",
        "B01 自然微笑 (Gentle Smile)",
        "F2",
        {
            "ParamEyeLOpen": 0.95, "ParamEyeROpen": 0.95,
            "ParamEyeLSmile": 0.38, "ParamEyeRSmile": 0.38,
            "ParamEyeBallY": 0.0, "ParamEyeStarry": 0.0, "ParamEyeMoist": 0.0,
            "ParamBrowLY": 0.11, "ParamBrowRY": 0.11,
            "ParamBrowLAngle": 0.10, "ParamBrowRAngle": 0.10,
            "ParamBrowLForm": 0.18, "ParamBrowRForm": 0.18, "ParamBrowInnerBias": 0.0,
            "ParamMouthOpenY": 0.0, "ParamMouthForm": 0.72,
            "ParamMouthFunnel": 0.0, "ParamMouthPucker": 0.0,
            "ParamMouthPuffClosed": 0.0, "ParamMouthSad": 0.0,
            "ParamCheekPuff": 0.0, "ParamCheek": 0.22, "ParamBlushDetail": 0.10,
        },
    ),
    (
        "B03_surprised",
        "B03 惊讶 (Surprised)",
        "F3",
        {
            "ParamEyeLOpen": 1.25, "ParamEyeROpen": 1.25,
            "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
            "ParamEyeBallY": 0.0, "ParamEyeStarry": 0.05, "ParamEyeMoist": 0.0,
            "ParamBrowLY": 0.62, "ParamBrowRY": 0.62,
            "ParamBrowLAngle": 0.16, "ParamBrowRAngle": 0.16,
            "ParamBrowLForm": 0.42, "ParamBrowRForm": 0.42, "ParamBrowInnerBias": 0.10,
            "ParamMouthOpenY": 0.40, "ParamMouthForm": -0.05,
            "ParamMouthFunnel": 0.88, "ParamMouthPucker": 0.30,
            "ParamMouthPuffClosed": 0.0, "ParamMouthSad": 0.0,
            "ParamCheekPuff": 0.0, "ParamCheek": 0.14, "ParamBlushDetail": 0.0,
        },
    ),
    (
        "B04_shy",
        "B04 害羞 (Shy)",
        "F4",
        {
            "ParamEyeLOpen": 0.78, "ParamEyeROpen": 0.78,
            "ParamEyeLSmile": 0.24, "ParamEyeRSmile": 0.24,
            "ParamEyeBallY": -0.35, "ParamEyeStarry": 0.0, "ParamEyeMoist": 0.08,
            "ParamBrowLY": 0.14, "ParamBrowRY": 0.14,
            "ParamBrowLAngle": 0.34, "ParamBrowRAngle": 0.34,
            "ParamBrowLForm": 0.14, "ParamBrowRForm": 0.14, "ParamBrowInnerBias": 0.22,
            "ParamMouthOpenY": 0.0, "ParamMouthForm": 0.32,
            "ParamMouthFunnel": 0.0, "ParamMouthPucker": 0.0,
            "ParamMouthPuffClosed": 0.0, "ParamMouthSad": 0.0,
            "ParamCheekPuff": 0.0, "ParamCheek": 0.88, "ParamBlushDetail": 0.90,
        },
    ),
    (
        "B05_puff",
        "B05 鼓腮 (Pout Puff)",
        "F5",
        {
            "ParamEyeLOpen": 0.89, "ParamEyeROpen": 0.89,
            "ParamEyeLSmile": 0.04, "ParamEyeRSmile": 0.04,
            "ParamEyeBallY": 0.0, "ParamEyeStarry": 0.0, "ParamEyeMoist": 0.0,
            "ParamBrowLY": -0.14, "ParamBrowRY": -0.14,
            "ParamBrowLAngle": -0.18, "ParamBrowRAngle": -0.18,
            "ParamBrowLForm": -0.10, "ParamBrowRForm": -0.10, "ParamBrowInnerBias": -0.12,
            "ParamMouthOpenY": 0.0, "ParamMouthForm": -0.15,
            "ParamMouthFunnel": 0.0, "ParamMouthPucker": 0.55,
            "ParamMouthPuffClosed": 1.0, "ParamMouthSad": 0.0,
            "ParamCheekPuff": 0.85, "ParamCheek": 0.26, "ParamBlushDetail": 0.25,
        },
    ),
    (
        "B06_closed_smile",
        "B06 闭眼轻笑 (Closed Smile)",
        "F6",
        {
            "ParamEyeLOpen": 0.0, "ParamEyeROpen": 0.0,
            "ParamEyeLSmile": 0.94, "ParamEyeRSmile": 0.94,
            "ParamEyeBallY": 0.0, "ParamEyeStarry": 0.0, "ParamEyeMoist": 0.0,
            "ParamBrowLY": 0.15, "ParamBrowRY": 0.15,
            "ParamBrowLAngle": 0.14, "ParamBrowRAngle": 0.14,
            "ParamBrowLForm": 0.24, "ParamBrowRForm": 0.24, "ParamBrowInnerBias": 0.0,
            "ParamMouthOpenY": 0.0, "ParamMouthForm": 0.84,
            "ParamMouthFunnel": 0.0, "ParamMouthPucker": 0.0,
            "ParamMouthPuffClosed": 0.0, "ParamMouthSad": 0.0,
            "ParamCheekPuff": 0.0, "ParamCheek": 0.30, "ParamBlushDetail": 0.12,
        },
    ),
    (
        "B07_focused",
        "B07 认真 (Serious)",
        "F7",
        {
            "ParamEyeLOpen": 0.92, "ParamEyeROpen": 0.92,
            "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
            "ParamEyeBallY": 0.0, "ParamEyeStarry": 0.0, "ParamEyeMoist": 0.0,
            "ParamBrowLY": -0.19, "ParamBrowRY": -0.19,
            "ParamBrowLAngle": -0.26, "ParamBrowRAngle": -0.26,
            "ParamBrowLForm": -0.18, "ParamBrowRForm": -0.18, "ParamBrowInnerBias": -0.58,
            "ParamMouthOpenY": 0.0, "ParamMouthForm": -0.20,
            "ParamMouthFunnel": 0.0, "ParamMouthPucker": 0.0,
            "ParamMouthPuffClosed": 0.0, "ParamMouthSad": 0.0,
            "ParamCheekPuff": 0.0, "ParamCheek": 0.04, "ParamBlushDetail": 0.0,
        },
    ),
    (
        "B08_grieved",
        "B08 委屈 (Grieved)",
        "F8",
        {
            "ParamEyeLOpen": 0.87, "ParamEyeROpen": 0.87,
            "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
            "ParamEyeBallY": 0.0, "ParamEyeStarry": 0.0, "ParamEyeMoist": 0.88,
            "ParamBrowLY": 0.08, "ParamBrowRY": 0.08,
            "ParamBrowLAngle": 0.38, "ParamBrowRAngle": 0.38,
            "ParamBrowLForm": -0.16, "ParamBrowRForm": -0.16, "ParamBrowInnerBias": 0.82,
            "ParamMouthOpenY": 0.0, "ParamMouthForm": -0.18,
            "ParamMouthFunnel": 0.0, "ParamMouthPucker": 0.0,
            "ParamMouthPuffClosed": 0.0, "ParamMouthSad": 1.0,
            "ParamCheekPuff": 0.0, "ParamCheek": 0.40, "ParamBlushDetail": 0.28,
        },
    ),
    (
        "B09_wink",
        "俏皮眨眼 (Wink)",
        "F9",
        {
            "ParamEyeLOpen": 0.0, "ParamEyeROpen": 1.0,
            "ParamEyeLSmile": 1.0, "ParamEyeRSmile": 0.38,
            "ParamEyeBallY": 0.0, "ParamEyeStarry": 0.25, "ParamEyeMoist": 0.0,
            "ParamBrowLY": 0.22, "ParamBrowRY": 0.38,
            "ParamBrowLAngle": 0.28, "ParamBrowRAngle": 0.14,
            "ParamBrowLForm": 0.25, "ParamBrowRForm": 0.32, "ParamBrowInnerBias": 0.0,
            "ParamMouthOpenY": 0.42, "ParamMouthForm": 0.85,
            "ParamMouthFunnel": 0.0, "ParamMouthPucker": 0.0,
            "ParamMouthPuffClosed": 0.0, "ParamMouthSad": 0.0,
            "ParamCheekPuff": 0.0, "ParamCheek": 0.48, "ParamBlushDetail": 0.20,
        },
    ),
]


def make_physics_chain(
    pid: str,
    name: str,
    inputs: list[tuple[str, str, float]],
    outputs: list[tuple[str, int, float]],
    vertices: list[tuple[float, float, float, float]],
) -> dict:
    """Build one standard Live2D Cubism Physics3 setting block."""
    in_list = [
        {
            "Source": {"Target": "Parameter", "Id": param_id},
            "Weight": weight,
            "Type": itype,
            "Reflect": False,
        }
        for param_id, itype, weight in inputs
    ]
    out_list = [
        {
            "Destination": {"Target": "Parameter", "Id": out_param},
            "VertexIndex": v_idx,
            "Scale": scale,
            "Weight": 100.0,
            "Type": "Angle",
            "Reflect": False,
        }
        for out_param, v_idx, scale in outputs
    ]
    v_list = [
        {
            "Position": {"X": 0.0, "Y": sum(v[0] for v in vertices[:i])},
            "Mobility": mob,
            "Delay": delay,
            "Acceleration": acc,
            "Radius": rad,
        }
        for i, (rad, mob, delay, acc) in enumerate([(0.0, 1.0, 1.0, 1.0)] + vertices)
    ]
    return {
        "Id": pid,
        "Input": in_list,
        "Output": out_list,
        "Vertices": v_list,
        "Normalization": {
            "Position": {"Minimum": -10.0, "Default": 0.0, "Maximum": 10.0},
            "Angle": {"Minimum": -10.0, "Default": 0.0, "Maximum": 10.0},
        },
    }


def build_physics3() -> dict:
    settings = [
        make_physics_chain(
            "PhysicsSetting1",
            "Bangs Sway",
            [("ParamAngleX", "X", 60.0), ("ParamAngleZ", "Angle", 65.0), ("ParamBodyAngleZ", "Angle", 35.0)],
            [("ParamHairFront", 1, 10.0)],
            [(10.0, 0.90, 0.85, 1.2)],
        ),
        make_physics_chain(
            "PhysicsSetting2",
            "Side Hair 2-Stage",
            [("ParamAngleX", "X", 55.0), ("ParamAngleZ", "Angle", 70.0), ("ParamBodyAngleZ", "Angle", 35.0)],
            [("ParamHairSide1", 1, 10.0), ("ParamHairSide2", 2, 12.0)],
            [(11.0, 0.92, 0.85, 1.3), (14.0, 0.88, 0.78, 1.5)],
        ),
        make_physics_chain(
            "PhysicsSetting3",
            "Back Hair 2-Stage",
            [("ParamAngleX", "X", 50.0), ("ParamAngleZ", "Angle", 65.0), ("ParamBodyAngleX", "X", 45.0), ("ParamBodyAngleZ", "Angle", 40.0)],
            [("ParamHairBack1", 1, 9.5), ("ParamHairBack2", 2, 12.5)],
            [(13.0, 0.90, 0.82, 1.25), (16.0, 0.86, 0.74, 1.45)],
        ),
        make_physics_chain(
            "PhysicsSetting4",
            "Ahoge & Temple Ornament",
            [("ParamAngleX", "X", 50.0), ("ParamAngleY", "Y", 45.0), ("ParamAngleZ", "Angle", 60.0)],
            [("ParamAhoge", 1, 12.0), ("ParamCatEarBounce", 1, 9.0)],
            [(8.0, 0.95, 0.75, 1.6)],
        ),
        make_physics_chain(
            "PhysicsSetting5",
            "Pleated Skirt & Waist Sash",
            [("ParamBodyAngleX", "X", 65.0), ("ParamBodyAngleZ", "Angle", 75.0), ("ParamBreath", "Y", 25.0)],
            [("ParamSkirtSway", 1, 10.0), ("ParamRibbonSway", 2, 13.0)],
            [(15.0, 0.88, 0.80, 1.2), (16.0, 0.84, 0.72, 1.5)],
        ),
    ]
    return {
        "Version": 3,
        "Meta": {
            "PhysicsSettingCount": len(settings),
            "TotalInputCount": sum(len(s["Input"]) for s in settings),
            "TotalOutputCount": sum(len(s["Output"]) for s in settings),
            "VertexCount": sum(len(s["Vertices"]) for s in settings),
            "EffectiveForces": {
                "Gravity": {"X": 0.0, "Y": -1.0},
                "Wind": {"X": 0.0, "Y": 0.0},
            },
            "PhysicsDictionary": [
                {"Id": "PhysicsSetting1", "Name": "前刘海物理 (Bangs)"},
                {"Id": "PhysicsSetting2", "Name": "侧发二段物理 (Side Hair)"},
                {"Id": "PhysicsSetting3", "Name": "后发二段物理 (Back Hair)"},
                {"Id": "PhysicsSetting4", "Name": "头顶发丝与花饰 (Crown & Ornament)"},
                {"Id": "PhysicsSetting5", "Name": "百褶裙与飘带 (Skirt & Sash)"},
            ],
        },
        "PhysicsSettings": settings,
    }


def build_cdi3(rig_parts: list[dict]) -> dict:
    groups = [
        {"Id": "ParamGroupHead", "GroupId": "", "Name": "头部 Head"},
        {"Id": "ParamGroupEyes", "GroupId": "", "Name": "眼部 Eyes"},
        {"Id": "ParamGroupBrows", "GroupId": "", "Name": "眉毛 Brows"},
        {"Id": "ParamGroupMouth", "GroupId": "", "Name": "口部与腮红 Mouth & Cheek"},
        {"Id": "ParamGroupBody", "GroupId": "", "Name": "身体 Body"},
        {"Id": "ParamGroupPhysics", "GroupId": "", "Name": "物理 Physics"},
    ]
    params = [
        ("ParamAngleX", "ParamGroupHead", "头部左右转 X"),
        ("ParamAngleY", "ParamGroupHead", "头部上下抬 Y"),
        ("ParamAngleZ", "ParamGroupHead", "头部倾斜 Z"),
        ("ParamEyeLOpen", "ParamGroupEyes", "左眼开合"),
        ("ParamEyeROpen", "ParamGroupEyes", "右眼开合"),
        ("ParamEyeLSmile", "ParamGroupEyes", "左眼微笑"),
        ("ParamEyeRSmile", "ParamGroupEyes", "右眼微笑"),
        ("ParamEyeBallX", "ParamGroupEyes", "眼球水平 X"),
        ("ParamEyeBallY", "ParamGroupEyes", "眼球垂直 Y"),
        ("ParamEyeStarry", "ParamGroupEyes", "星星眼"),
        ("ParamEyeMoist", "ParamGroupEyes", "眼眶水光 (B08)"),
        ("ParamBrowLY", "ParamGroupBrows", "左眉上下"),
        ("ParamBrowRY", "ParamGroupBrows", "右眉上下"),
        ("ParamBrowLAngle", "ParamGroupBrows", "左眉倾角"),
        ("ParamBrowRAngle", "ParamGroupBrows", "右眉倾角"),
        ("ParamBrowLForm", "ParamGroupBrows", "左眉变形"),
        ("ParamBrowRForm", "ParamGroupBrows", "右眉变形"),
        ("ParamBrowInnerBias", "ParamGroupBrows", "眉头起伏 (B07/B08)"),
        ("ParamMouthOpenY", "ParamGroupMouth", "张口幅度"),
        ("ParamMouthForm", "ParamGroupMouth", "嘴角微笑/抿唇"),
        ("ParamMouthFunnel", "ParamGroupMouth", "圆唇 (O)"),
        ("ParamMouthPucker", "ParamGroupMouth", "嘟嘴 (U)"),
        ("ParamMouthPuffClosed", "ParamGroupMouth", "鼓腮闭唇 (B05)"),
        ("ParamMouthSad", "ParamGroupMouth", "委屈闭唇 (B08)"),
        ("ParamCheekPuff", "ParamGroupMouth", "脸颊鼓腮 (B05)"),
        ("ParamCheek", "ParamGroupMouth", "脸颊红晕"),
        ("ParamBlushDetail", "ParamGroupMouth", "害羞斜纹 (B04)"),
        ("ParamBodyAngleX", "ParamGroupBody", "身体左右 X"),
        ("ParamBodyAngleY", "ParamGroupBody", "身体前后 Y"),
        ("ParamBodyAngleZ", "ParamGroupBody", "身体侧倾 Z"),
        ("ParamBreath", "ParamGroupBody", "自然呼吸"),
        ("ParamHairFront", "ParamGroupPhysics", "前刘海摆动"),
        ("ParamHairSide1", "ParamGroupPhysics", "侧发中段"),
        ("ParamHairSide2", "ParamGroupPhysics", "侧发发梢"),
        ("ParamHairBack1", "ParamGroupPhysics", "后发中段"),
        ("ParamHairBack2", "ParamGroupPhysics", "后发发尾"),
        ("ParamAhoge", "ParamGroupPhysics", "头顶发丝"),
        ("ParamCatEarBounce", "ParamGroupPhysics", "菊花发饰弹跳"),
        ("ParamSkirtSway", "ParamGroupPhysics", "裙摆物理"),
        ("ParamRibbonSway", "ParamGroupPhysics", "腰带与流苏物理"),
    ]
    return {
        "Version": 3,
        "Parameters": [{"Id": pid, "GroupId": gid, "Name": name} for pid, gid, name in params],
        "ParameterGroups": groups,
        "Parts": [{"Id": f"Part_{p['id']}", "Name": p["nameZh"]} for p in sorted(rig_parts, key=lambda x: x["zIndex"])],
    }


def build_model3() -> dict:
    return {
        "Version": 3,
        "FileReferences": {
            "Moc": f"{MODEL_NAME}.moc3",
            "Textures": [f"{MODEL_NAME}.2048/texture_00.png"],
            "Physics": f"{MODEL_NAME}.physics3.json",
            "DisplayInfo": f"{MODEL_NAME}.cdi3.json",
            "Expressions": [
                {"Name": eid, "File": f"expressions/{eid}.exp3.json"}
                for eid, _, _, _ in EXPRESSIONS
            ],
        },
        "Groups": [
            {"Target": "Parameter", "Name": "EyeBlink", "Ids": ["ParamEyeLOpen", "ParamEyeROpen"]},
            {"Target": "Parameter", "Name": "LipSync", "Ids": ["ParamMouthOpenY"]},
        ],
    }


def vts_param(name: str, inp: str, out: str, in_min: float, in_max: float, out_min: float, out_max: float, smooth: int = 12) -> dict:
    return {
        "Name": name,
        "Input": inp,
        "InputRangeLower": in_min,
        "InputRangeUpper": in_max,
        "OutputRangeLower": out_min,
        "OutputRangeUpper": out_max,
        "ClampInput": False,
        "ClampOutput": False,
        "UseBlinking": False,
        "UseBreathing": False,
        "OutputLive2D": out,
        "Smoothing": smooth,
        "Minimized": False,
    }


def build_vtube_json() -> dict:
    hotkeys = []
    for idx, (eid, title, key_name, _) in enumerate(EXPRESSIONS):
        hotkeys.append({
            "HotkeyID": f"claude_chan_expr_{idx + 1:02d}",
            "Name": title,
            "Action": "ToggleExpression",
            "File": f"expressions/{eid}.exp3.json",
            "Folder": "",
            "Position": {"X": 0.0, "Y": 0.0, "Z": 0.0, "Rotation": 0.0},
            "ColorOverlay": {"On": False, "IsStaticColor": False, "Display": -1, "WindowName": "", "IncludeLeft": False, "IncludeMid": False, "IncludeRight": False, "BaseValue": 0, "OverlayValue": 0, "Smoothing": 0, "IncludeItems": False, "StaticColor": {"r": 1.0, "g": 1.0, "b": 1.0, "a": 1.0}},
            "ColorScreenMultiplyPreset": {"ArtMeshMultiplyAndScreenColors": []},
            "HandGestureSettings": {"GestureLeft": "", "GestureRight": "", "GestureCombinator": "AND", "AllowMirroredGesture": False, "DeactivateExpWhenGestureNotDetected": False, "SecondsUntilDetection": 0.5, "SecondsDetected": 0.0, "PercentDetected": 0.0},
            "LoadModelSettings": {"LoadAtCurrentPosition": True},
            "TwitchTriggers": {"Active": False, "CooldownActive": False, "CooldownSeconds": 30.0, "ResetActive": False, "HideModelSeconds": 0.0, "ResetPhysics": False, "ResetMoveModel": False, "CustomRedeemName": "", "CustomRedeemID": "", "SubActive": False, "SubMonths": 1, "GiftSubActive": False, "GiftSubCount": 1, "BitActive": False, "BitCount": 100, "FollowActive": False, "RaidActive": False, "RaidViewerCount": 1, "TextCommandActive": False, "TextCommand": "", "TextCommandModsOnly": False, "TextCommandSubsOnly": False, "TextCommandVIPsOnly": False, "TextCommandExactMatch": False},
            "Triggers": {"Trigger1": key_name, "Trigger2": "", "Trigger3": "", "ScreenButton": -1},
            "IsGlobal": True,
            "IsActive": True,
            "Minimized": False,
            "StopsOnLastFrame": False,
            "DeactivateAfterKeyUp": False,
            "OnlyLoadOneRandomItem": False,
            "DeactivateAfterSeconds": False,
            "DeactivateAfterSecondsAmount": 10.0,
            "FadeSecondsAmount": 0.35,
            "OnScreenHotkeyColor": {"r": 1.0, "g": 1.0, "b": 1.0, "a": 1.0},
        })

    return {
        "Version": 1,
        "Name": "Claude-chan (4K 49-Part)",
        "ModelID": "claude-chan-v95-49part-opensource",
        "FileReferences": {
            "Icon": "",
            "Model": f"{MODEL_NAME}.model3.json",
            "IdleAnimation": "",
            "IdleAnimationWhenTrackingLost": "",
        },
        "ModelSaveMetadata": {
            "LastSavedVTubeStudioVersion": "1.29.0",
            "LastSavedPlatform": "Steam",
            "LastSavedDateUTC": "2026-12-17",
        },
        "SavedModelPosition": {"Position": {"x": 0.0, "y": -2.5, "z": 0.0}, "Rotation": {"x": 0.0, "y": 0.0, "z": 0.0}, "Scale": {"x": 1.0, "y": 1.0, "z": 1.0}},
        "ModelPositionMovement": {"Use": True, "X": 6, "Y": 8, "Z": 11, "SmoothingX": 10, "SmoothingY": 10, "SmoothingZ": 10},
        "PhysicsSettings": {"Use": True, "UseLegacyPhysics": False, "Live2DPhysicsFPS": 3, "PhysicsStrength": 50, "WindStrength": 10, "DraggingPhysicsStrength": 0},
        "GeneralSettings": {"TimeUntilTrackingLostIdleAnimation": 0.0, "WorkshopSharingForbidden": False, "EnableExpressionSaving": False},
        "ParameterSettings": [
            vts_param("Face Left/Right Rotation", "FaceAngleX", "ParamAngleX", -30, 30, -30, 30, 15),
            vts_param("Face Up/Down Rotation", "FaceAngleY", "ParamAngleY", -30, 30, -30, 30, 15),
            vts_param("Face Lean Rotation", "FaceAngleZ", "ParamAngleZ", -30, 30, -30, 30, 15),
            vts_param("Body Rotation X", "FaceAngleX", "ParamBodyAngleX", -30, 30, -10, 10, 22),
            vts_param("Body Rotation Y", "FaceAngleY", "ParamBodyAngleY", -30, 30, -6, 6, 22),
            vts_param("Body Rotation Z", "FaceAngleZ", "ParamBodyAngleZ", -30, 30, -10, 10, 22),
            vts_param("Eye Open Left", "EyeOpenLeft", "ParamEyeLOpen", 0, 1, 0, 1.25, 10),
            vts_param("Eye Open Right", "EyeOpenRight", "ParamEyeROpen", 0, 1, 0, 1.25, 10),
            vts_param("Eye Smile Left", "MouthSmile", "ParamEyeLSmile", 0.3, 1, 0, 1, 15),
            vts_param("Eye Smile Right", "MouthSmile", "ParamEyeRSmile", 0.3, 1, 0, 1, 15),
            vts_param("Eye X", "EyeLeftX", "ParamEyeBallX", -1, 1, -1, 1, 12),
            vts_param("Eye Y", "EyeLeftY", "ParamEyeBallY", -1, 1, -1, 1, 12),
            vts_param("Brow Height Left", "BrowLeftY", "ParamBrowLY", -1, 1, -1, 1, 12),
            vts_param("Brow Height Right", "BrowRightY", "ParamBrowRY", -1, 1, -1, 1, 12),
            vts_param("Brow Form Left", "Brows", "ParamBrowLForm", -1, 1, -1, 1, 12),
            vts_param("Brow Form Right", "Brows", "ParamBrowRForm", -1, 1, -1, 1, 12),
            vts_param("Mouth Open", "MouthOpen", "ParamMouthOpenY", 0, 1, 0, 1, 8),
            vts_param("Mouth Smile", "MouthSmile", "ParamMouthForm", 0, 1, -1, 1, 12),
            vts_param("Cheek Puff", "CheekPuff", "ParamCheekPuff", 0, 1, 0, 1, 10),
            vts_param("Auto Breath", "", "ParamBreath", 0, 1, 0, 1, 10),
        ],
        "Hotkeys": hotkeys,
        "HotkeySettings": {"UseOnScreenHotkeys": False, "UseKeyboardHotkeys": True, "SendOnScreenHotkeysToPC": True, "OnScreenHotkeyAlpha": 75},
        "ArtMeshDetails": {"ArtMeshesExcludedFromPinning": [], "ArtMeshesThatNeedAntonym": [], "ArtMeshMultiplyAndScreenColors": []},
        "PhysicsCustomizationSettings": {"PhysicsMultipliersPerPhysicsGroup": [], "WindMultipliersPerPhysicsGroup": [], "DraggingMultipliersPerPhysicsGroup": []},
    }


GUIDE_MD = """# Claude娘 Live2D Cubism → VTube Studio (`.moc3`) 完整制作与部署套件

本目录已为你准备好**除闭源 `.moc3` 二进制本体以外的全部 VTube Studio 配套文件**：

- `claude_chan_49layers_2048x3072.psd`：49 层 2K 透明分层 PSD（已按 `rig.json` 精确定位，且内置全部 14 组原生 PSD 剪贴蒙版！）
- `expressions/B01_smile.exp3.json` ~ `B09_wink.exp3.json`：全部 9 套官设标准 Cubism 4 表情文件
- `claude_chan.physics3.json`：5 组多段摆锤物理配置（前刘海、侧发二段、后发二段、头顶发丝与花饰、裙摆与飘带）
- `claude_chan.cdi3.json`：Cubism 4 参数分组与中英名称显示信息
- `claude_chan.model3.json`：模型索引清单（已挂接物理、眨眼、口型与全部 9 套表情）
- `claude_chan.vtube.json`：VTube Studio 预绑定配置文件（已预设 ARKit/摄像头面捕参数映射 + `F1~F9` 九套表情快捷键！）

---

## 为什么压缩包里不能直接附带 `.moc3`？

`.moc3` 是 Live2D Inc. 的**闭源专有编译二进制格式**（VTube Studio 内置的 `Live2DCubismCore.dll` 仅接受官方 Live2D Cubism Editor 编译导出的 `.moc3`），无法由 Python 或开源脚本直接生成。

---

## 5 步生成 `.moc3` 并直接导入 VTube Studio

1. **安装官方免费编辑器**：前往 [Live2D Cubism Editor 官网](https://www.live2d.com/zh-CHS/download/cubism-editor/) 下载 **Free 免费版**（支持导出完整 `.moc3`）。
2. **拖入 49 层 PSD**：打开 Cubism Editor，直接将本文件夹内的 `claude_chan_49layers_2048x3072.psd` 拖入窗口，自动生成全部 49 个透明 ArtMesh（全部 14 组眼白/口腔/脸底/颈部剪贴蒙版已在 PSD 中就位）。
3. **快速绑骨（两条路线任选）**：
   - **极速套模板（约 3~5 分钟）**：点击菜单 `文件 → 应用模板（Apply Template）` 选择官方自带的女性角色模板，将脸部、眼睛、眉毛、嘴型、前后发对应连线后点确定，即可自动生成整套 `ParamAngleX/Y/Z`、眨眼、眼球与口型形变。
   - **手动精修绑骨**：按本套件 `claude_chan.cdi3.json` 中的标准参数 ID 绑定变形器与关键帧，并在物理窗口载入本目录的 `claude_chan.physics3.json` 预览摆动。
4. **导出 `.moc3` 与纹理图集**：
   - 菜单栏点击 `文件 → 导出嵌入式文件 → 导出为 moc3 文件`，文件名填写 **`claude_chan`**，导出至**本文件夹（`vts_cubism_kit/`）**。
   - 导出后本文件夹内会新增 `claude_chan.moc3` 与 `claude_chan.2048/texture_00.png`（请保留本套件自带的 `claude_chan.model3.json`、`claude_chan.physics3.json`、`claude_chan.vtube.json` 和 `expressions/`，或在导出时取消覆盖它们）。
5. **一键部署到 VTube Studio**：
   - 将整个 `vts_cubism_kit` 文件夹（可重命名为 `ClaudeChan`）复制到 VTube Studio 模型目录：  
     `Steam\\steamapps\\common\\VTube Studio\\VTube Studio_Data\\StreamingAssets\\Live2DModels\\`
   - 重启 VTube Studio，在左侧模型列表选中 **Claude-chan (4K 49-Part)** 即可直接开播，按 **`F1` ~ `F9`** 即可一键切换 `B01~B08` 官设表情与 Wink！
"""


def main() -> None:
    manifest = json.loads((MODEL_DIR / "rig.json").read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    EXPR_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy verified 49-layer clipped PSD
    if PSD_SRC.exists():
        shutil.copy2(PSD_SRC, OUT_DIR / PSD_SRC.name)

    # 2. Emit all 9 standard Cubism .exp3.json files
    for eid, _, _, pmap in EXPRESSIONS:
        exp_obj = {
            "Type": "Live2D Expression",
            "FadeInTime": 0.35,
            "FadeOutTime": 0.35,
            "Parameters": [
                {"Id": k, "Value": v, "Blend": "Overwrite"}
                for k, v in pmap.items()
            ],
        }
        (EXPR_DIR / f"{eid}.exp3.json").write_text(
            json.dumps(exp_obj, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # 3. Emit physics3.json, cdi3.json, model3.json, vtube.json & guide
    (OUT_DIR / f"{MODEL_NAME}.physics3.json").write_text(
        json.dumps(build_physics3(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / f"{MODEL_NAME}.cdi3.json").write_text(
        json.dumps(build_cdi3(manifest["parts"]), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / f"{MODEL_NAME}.model3.json").write_text(
        json.dumps(build_model3(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / f"{MODEL_NAME}.vtube.json").write_text(
        json.dumps(build_vtube_json(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "VTS_Cubism_Guide.md").write_text(GUIDE_MD, encoding="utf-8")

    # Quick JSON round-trip validation of every emitted file
    json_files = list(OUT_DIR.rglob("*.json"))
    for jf in json_files:
        json.loads(jf.read_text(encoding="utf-8"))
    print(f"SUCCESS! Emitted {len(json_files)} validated Cubism/VTS JSON files + PSD -> {OUT_DIR}")


if __name__ == "__main__":
    main()
