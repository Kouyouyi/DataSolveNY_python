#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import ctypes as c
import json
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any


CH_N = 12
GA_NUM = 5
DOR_NUM = 7
R_N = 4
ROW = 68
VALID_ROW = ROW - 2
COLUMN = 1000
FILE_HEAD_SIZE = 4096
BLOCK_HEAD_SIZE = 160
F_RLE = 0x8000000000000000

W_MAN = 0x0001
W_D_SER = 0x0002
W_D_SLI = 0x0004
W_SIG = 0x0008
W_HOL = 0x0010
W_ADD = 0x0040

MARK_FORK = 0x00020000
MARK_CURVE = 0x00040000
MARK_QIAO = 0x00080000
MARK_TUNNEL = 0x80000000

WP_UNKNOWN = 0
WP_TM = 1 << 0
WP_HEAD_IN = 1 << 1
WP_HEAD_MID = 1 << 2
WP_HEAD_OUT = 1 << 3
WP_HEAD = WP_HEAD_IN | WP_HEAD_OUT | WP_HEAD_MID
WP_ANGLE = 1 << 4
WP_JAW_IN = 1 << 5
WP_JAW_OUT = 1 << 6
WP_WAIST = 1 << 7
WP_BOTTOM = 1 << 8
WP_BOTTOM_ANGLE_IN = 1 << 9
WP_BOTTOM_ANGLE_OUT = 1 << 10

WOUND_BIT_LABELS = {
    W_MAN: "手动标伤",
    W_D_SER: "多通道组合重伤",
    W_D_SLI: "多通道组合轻伤",
    W_SIG: "自动单通道伤损",
    W_HOL: "螺孔双波/交替波伤损",
    W_ADD: "回放添加",
}

WOUND_TYPE_STANDARD_LABELS = {
    0: "非伤",
    1: "核伤",
    2: "鱼鳞伤",
    4: "水平裂纹",
    8: "轨腰水平裂纹",
    9: "轨头水平裂纹",
    5: "接头伤损",
    6: "铝热焊缝伤损",
    7: "厂焊伤损",
    10: "现场焊伤损",
    17: "螺孔一象限裂纹",
    18: "螺孔二象限裂纹",
    19: "螺孔三象限裂纹",
    20: "螺孔四象限裂纹",
    32: "螺孔右侧水平裂纹",
    33: "螺孔左侧水平裂纹",
    41: "导孔一象限裂纹",
    42: "导孔二象限裂纹",
    43: "导孔三象限裂纹",
    44: "导孔四象限裂纹",
    45: "导孔右侧水平裂纹",
    46: "导孔左侧水平裂纹",
    64: "纵向水平裂纹",
    128: "斜裂纹",
    256: "轨底横向裂纹",
    300: "轨头异常",
    310: "轨颚异常",
    320: "轨腰异常",
    330: "轨底异常",
    400: "螺孔套孔",
    410: "导孔套孔",
    420: "多孔",
    1000: "人工标记伤损",
}

WOUND_POSITION_LABELS = {
    WP_UNKNOWN: "未知",
    WP_TM: "轨头踏面中",
    WP_HEAD_IN: "轨头内侧",
    WP_HEAD_MID: "轨头中侧",
    WP_HEAD_OUT: "轨头外侧",
    WP_HEAD: "轨头",
    WP_ANGLE: "轨距角",
    WP_JAW_IN: "轨颚内侧",
    WP_JAW_OUT: "轨颚外侧",
    WP_WAIST: "轨腰",
    WP_BOTTOM: "轨底",
    WP_BOTTOM_ANGLE_IN: "轨底",
    WP_BOTTOM_ANGLE_OUT: "轨底",
}

WOUND_ALONG_PLACE = {
    0: "钢轨全长范围(或全长的大部分)",
    1: "轨身的局部区域",
    2: "夹板接头(轨端、螺栓孔和夹板长度范围的钢轨)区域",
    3: "焊补区域",
    4: "接续线焊接区域",
    5: "闪光焊接头(含电极灼伤部位)",
    6: "铝热焊接头",
    7: "气压焊接头",
    8: "",
    9: "其他形式焊接的焊缝和热影响区",
}

WOUND_VERC_PLACE = {
    0: "整个钢轨截面或外表面",
    1: "轨头表面(踏面、轨距角、轨头侧面)",
    2: "轨头内部",
    3: "轨头下颚",
    4: "轨腰",
    5: "螺栓孔",
    6: "轨底(轨底下表面、轨底边缘或轨底角侧面)",
}

WOUND_STATE = {
    0: "弯曲变形",
    1: "磨耗、压溃、压陷(或凹陷)",
    2: "波浪磨耗",
    3: "接触疲劳裂纹(剥离裂纹)及其引起的掉块和疲劳断裂",
    4: "内部裂纹或内部缺陷(白点、夹杂物、成分偏析、淬火缺陷、焊接缺陷、焊补缺陷等)及其引起的疲劳断裂",
    5: "表面缺陷及其引起的疲劳断裂",
    6: "外伤(擦伤、碰伤等)及其引起的疲劳断裂",
    7: "锈蚀及其引起的疲劳断裂",
    8: "没有明显疲劳裂纹的脆性断裂",
    9: "其他",
}

WOUND_THINNING = {
    0: "没有细化",
    1: "曲线上股轨头磨耗超限",
    2: "曲线下股轨头全长压溃和辗边",
    3: "直线钢轨交替不均匀侧面磨耗",
    4: "曲线上股轨头磨耗超限",
    5: "轨头踏面处斜线状裂纹、局部凹陷和疲劳断裂",
    6: "曲线下股轨头踏面剥离裂纹和浅层剥离掉块",
}

RAW_WOUND_DEGREE = {
    1: "不到轻伤",
    2: "轻伤",
    3: "重伤",
    4: "折断",
}

WOUND4_DEGREE_LABELS = {
    0: "疑似",
    1: "不到轻伤",
    2: "轻伤",
    3: "轻发",
    4: "重伤",
    5: "折断",
    100: "正常",
}

WOUND_DEAL = {
    0: "未处理",
    1: "钻孔上夹板",
    2: "鼓包上夹",
    3: "原位复焊",
}


class FILE_TIME(c.Structure):
    _fields_ = [("dwLowDateTime", c.c_uint32), ("dwHighDateTime", c.c_uint32)]


class DGC(c.Structure):
    _fields_ = [("h", c.c_int16 * 6), ("gS", c.c_int16 * 6), ("gE", c.c_int16 * 6)]


class STATUS(c.Structure):
    _fields_ = [
        ("creatT", FILE_TIME),
        ("ExitT", FILE_TIME),
        ("ExitKm", c.c_int16),
        ("CreatKm", c.c_int16),
    ]


class W_D(c.Structure):
    _fields_ = [("m", c.c_int32), ("mm", c.c_int16), ("Km", c.c_int16)]


class STD(c.Structure):
    _fields_ = [
        ("speed", c.c_uint8),
        ("speed_D", c.c_uint8),
        ("coup", c.c_uint8),
        ("coup_D", c.c_uint8),
        ("abrasion", c.c_uint8),
        ("QAB_M", c.c_uint8),
        ("QDE_M", c.c_uint8),
        ("QDE1_Al", c.c_uint8),
        ("QDE1_D", c.c_uint8),
        ("QF1_D", c.c_uint8),
        ("QF1_AL", c.c_uint8),
        ("wDouble0_D", c.c_uint8),
        ("wDouble37_D", c.c_uint8),
        ("rev1", c.c_uint8),
        ("rev2", c.c_uint8),
        ("rev3", c.c_uint8),
        ("revS", c.c_uint8 * 4),
        ("rev4", c.c_uint8),
        ("lose_Step", c.c_uint8),
        ("rev5", c.c_uint16),
    ]


class DETECT(c.Structure):
    _fields_ = [("Alarm", c.c_uint16), ("Identify", c.c_uint16)]


class ANGLE(c.Structure):
    _fields_ = [("Refrac", c.c_int16), ("Angle", c.c_int16)]


class TRACK_P(c.Structure):
    _fields_ = [
        ("lineType", c.c_uint8),
        ("lineWay", c.c_uint8),
        ("leftRight", c.c_uint8),
        ("WalkWay", c.c_uint8),
        ("railType", c.c_uint8),
        ("rev1", c.c_uint8),
        ("rev2", c.c_uint8),
        ("rev3", c.c_uint8),
        ("railNum", c.c_uint16),
        ("plyNum", c.c_uint16),
        ("KMm", c.c_uint16 * 2),
        ("stationNum", c.c_uint32),
        ("sectionNum", c.c_uint32),
        ("regionNum", c.c_uint16),
        ("lineNum", c.c_uint16),
        ("teamNum", c.c_uint16),
        ("workerNum", c.c_uint16),
    ]


class DOOR(c.Structure):
    _fields_ = [("start", c.c_int16), ("end", c.c_int16), ("isOn", c.c_int16)]


class ALL_P(c.Structure):
    _fields_ = [
        ("Doors", DOOR * (4 * DOR_NUM)),
        ("Gain", c.c_uint8 * CH_N),
        ("DetectSet", DETECT),
        ("Standard", STD),
        ("fork", c.c_uint16),
        ("rev16", c.c_uint16),
        ("disMode", c.c_uint8),
        ("volume", c.c_uint8),
        ("autoGain", c.c_uint8),
        ("BitState", c.c_uint8),
    ]


class ALL_P2(c.Structure):
    _fields_ = [
        ("Angle", ANGLE * CH_N),
        ("Place", c.c_int16 * CH_N),
        ("Zero", c.c_int16 * CH_N),
        ("Restr", c.c_int16 * CH_N),
        ("Trig", c.c_int16 * CH_N),
        ("Gate", DOOR * (4 * GA_NUM)),
        ("Dgc", DGC * (4 * 4)),
        ("TrackSet", TRACK_P),
        ("dev_S", STATUS),
        ("S_factor", c.c_int16),
        ("rev", c.c_uint16),
    ]


class F_HEAD(c.Structure):
    _fields_ = [
        ("CheckSum", c.c_uint32),
        ("Name", c.c_char * 32),
        ("DataVerS", c.c_char * 8),
        ("SoftVerS", c.c_char * 8),
        ("FPGAVerS", c.c_char * 8),
        ("DeviceNum", c.c_char * 8),
        ("Reserved", c.c_uint32 * 30),
        ("startKm", W_D),
        ("startT", c.c_uint32),
        ("startD", c.c_uint32),
        ("endT", c.c_uint32),
        ("endD", c.c_uint32),
        ("distance", c.c_int32),
        ("block", c.c_uint32),
        ("alarm", c.c_uint32),
        ("wound", c.c_uint32),
        ("run", c.c_uint32),
        ("orderNum", c.c_uint32),
        ("step", c.c_float),
        ("endKm", W_D),
        ("deviceP", ALL_P),
        ("deviceP2", ALL_P2),
        ("DGC_Sd", DGC * (R_N * 4)),
        ("DGC_St", DGC * (R_N * 4)),
        ("zero_AD", c.c_uint8 * 2),
        ("rev8", c.c_uint8 * 12),
        ("IsAddition", c.c_uint8),
        ("FileType", c.c_uint8),
        ("AdditionPosition", c.c_uint32),
        ("ReplayRecardPosition", c.c_uint32),
        ("rev32", c.c_uint32 * 390),
    ]


class BLOCK(c.Structure):
    _fields_ = [
        ("symbol", c.c_uint32),
        ("checkSum", c.c_uint16),
        ("checkD", c.c_uint16),
        ("indexL", c.c_int32),
        ("len", c.c_uint32),
        ("time", c.c_uint32),
        ("row", c.c_uint16),
        ("railNum", c.c_uint16),
        ("swNum", c.c_uint16),
        ("user", c.c_uint16),
        ("detectSet", DETECT),
        ("door", c.c_uint16 * (DOR_NUM * 2)),
        ("addVal", c.c_uint16 * CH_N),
        ("probOff", c.c_int8 * CH_N),
        ("walk", W_D),
        ("speed", c.c_int16),
        ("gpsInfor", c.c_uint8 * 32),
        ("gain", c.c_uint8 * CH_N),
        ("railType", c.c_uint8),
        ("railH", c.c_uint8),
        ("autoGain", c.c_uint8),
        ("log", c.c_uint8),
        ("volume", c.c_uint8),
        ("BitS", c.c_uint8),
        ("plyNum", c.c_uint16),
    ]


assert c.sizeof(F_HEAD) == FILE_HEAD_SIZE
assert c.sizeof(BLOCK) == BLOCK_HEAD_SIZE


@dataclass
class BPoint:
    draw1: int
    draw2: int
    alarm: int
    weight: int
    wound: int


@dataclass
class BMark:
    mark: int
    couple: int
    rev: int


@dataclass
class BWound:
    w_mark: int
    w_code: int
    other: int


def cstr(raw: bytes) -> str:
    return raw.split(b"\x00", 1)[0].decode("ascii", errors="ignore")


def decode_b_point(value: int) -> BPoint:
    return BPoint(
        draw1=value & 0xFFFF,
        draw2=(value >> 16) & 0xFFFF,
        alarm=(value >> 32) & 0xFFFF,
        weight=(value >> 48) & 0xFF,
        wound=(value >> 56) & 0xFF,
    )


def decode_b_mark(value: int) -> BMark:
    return BMark(
        mark=value & 0xFFFFFFFF,
        couple=(value >> 32) & 0xFFFF,
        rev=(value >> 48) & 0xFFFF,
    )


def decode_b_wound(value: int) -> BWound:
    return BWound(
        w_mark=value & 0xFFFF,
        w_code=(value >> 16) & 0xFFFF,
        other=(value >> 32) & 0xFFFFFFFF,
    )


def checksum_fold(sum_value: int) -> int:
    while sum_value >> 16:
        sum_value = (sum_value & 0xFFFF) + (sum_value >> 16)
    if sum_value & 0x8000:
        sum_value = (sum_value & 0x0FFF) + (sum_value >> 12)
    return sum_value & 0xFFFF


def rle64_decompress_loop2loop(
    block_index: int,
    compressed: bytes,
    width: int,
    height: int,
    logical_cols: int,
) -> tuple[list[int], int]:
    expanded_bytes = bytearray()
    running_sum = 0
    i = 0
    total_buffer_size = width * height * 8
    total_compressed_size = 1024 * 12 * 8

    if len(compressed) > total_compressed_size or logical_cols > 1000:
        raise ValueError(f"block {block_index}: invalid block size")

    while i < len(compressed):
        current = compressed[i]
        if current:
            expanded_bytes.append(current)
            running_sum += current
            i += 1
        else:
            i += 1
            if i >= len(compressed):
                break
            zero_count = compressed[i]
            expanded_bytes.extend(b"\x00" * zero_count)
            i += 1
        if len(expanded_bytes) > total_buffer_size:
            raise ValueError(f"block {block_index}: expanded byte stream overflow")

    checksum = checksum_fold(running_sum)
    word_count = len(expanded_bytes) // 8
    words = [int.from_bytes(expanded_bytes[j * 8 : j * 8 + 8], "little") for j in range(word_count)]
    if not words:
        return [0] * (width * height), checksum

    dest = [0] * (width * height)
    row = 0
    band = 0
    write_index = 0
    last_value = words[0]

    for word in words:
        if (word & F_RLE) == 0:
            last_value = word
            if band >= height:
                break
            write_index = band * width + row
            dest[write_index] = last_value
            row += 1
            if row >= logical_cols:
                row = 0
                band += 1
        else:
            repeat = word & (~F_RLE)
            for _ in range(repeat):
                if band >= height:
                    break
                write_index = band * width + row
                dest[write_index] = last_value
                row += 1
                if row >= logical_cols:
                    row = 0
                    band += 1
            if band >= height:
                break

    return dest, checksum


def decode_wound_bits(bits: int) -> list[str]:
    labels = [label for flag, label in WOUND_BIT_LABELS.items() if bits & flag]
    return labels


def decode_line_wound_fields(wound: BWound) -> dict[str, Any]:
    along = wound.w_code & 0x0F
    verc = (wound.w_code >> 4) & 0x0F
    state = (wound.w_code >> 8) & 0x0F
    thinning = (wound.w_code >> 12) & 0x0F
    degree = (wound.w_mark >> 8) & 0x0F
    deal = wound.other & 0xFF
    return {
        "mark_bits": wound.w_mark,
        "mark_labels": decode_wound_bits(wound.w_mark & 0x00FF),
        "code": wound.w_code,
        "other": wound.other,
        "along_place": {"value": along, "label": WOUND_ALONG_PLACE.get(along, "")},
        "verc_place": {"value": verc, "label": WOUND_VERC_PLACE.get(verc, "")},
        "state": {"value": state, "label": WOUND_STATE.get(state, "")},
        "thinning": {"value": thinning, "label": WOUND_THINNING.get(thinning, "")},
        "degree": {"value": degree, "label": RAW_WOUND_DEGREE.get(degree, "")},
        "deal": {"value": deal, "label": WOUND_DEAL.get(deal, "")},
    }


def map_manual_mark_degree_to_wound4(raw_degree: int | None) -> int | None:
    return {
        1: 2,
        2: 3,
        3: 4,
        4: 5,
    }.get(raw_degree)


def infer_manual_place(verc_place: int) -> tuple[int, bool]:
    if verc_place in (0, 1):
        return WP_TM, False
    if verc_place == 2:
        return WP_HEAD_IN, False
    if verc_place == 3:
        return WP_JAW_IN, False
    if verc_place == 4:
        return WP_WAIST, False
    if verc_place == 5:
        return WP_WAIST, True
    if verc_place == 6:
        return WP_BOTTOM, False
    return WP_UNKNOWN, False


def infer_place_from_type_code(type_code: int) -> tuple[int | None, str]:
    if type_code in {8, 17, 18, 19, 20, 32, 33, 41, 42, 43, 44, 45, 46, 320}:
        return WP_WAIST, "type_exact"
    if type_code in {9, 300}:
        return WP_HEAD, "type_exact"
    if type_code in {64}:
        return WP_HEAD_MID, "judge_rule"
    if type_code in {256, 330}:
        return WP_BOTTOM, "type_exact"
    if type_code in {310}:
        return WP_JAW_IN, "judge_rule"
    if type_code == 1:
        return WP_HEAD, "type_coarse"
    if type_code == 2:
        return WP_TM, "type_coarse"
    return None, "unknown"


def build_export_fields(line_wound: BWound, line_wound2: BWound, is_pt: bool) -> dict[str, Any]:
    if line_wound2.w_mark:
        type_code = line_wound2.w_code
        type_label = WOUND_TYPE_STANDARD_LABELS.get(type_code, "")
        degree_code = line_wound2.other & 0xFF
        if degree_code not in WOUND4_DEGREE_LABELS:
            degree_code = None
        place_code, place_source = infer_place_from_type_code(type_code)
        return {
            "place_code": place_code,
            "place_label": WOUND_POSITION_LABELS.get(place_code, "未知") if place_code is not None else "未知",
            "place_source": f"pt_wound2_{place_source}",
            "type_code": type_code,
            "type_label": type_label,
            "type_source": "pt_wound2_w_code",
            "degree_code": degree_code,
            "degree_label": WOUND4_DEGREE_LABELS.get(degree_code, "未知") if degree_code is not None else "未知",
            "degree_source": "pt_wound2_other_low8" if degree_code is not None else "unknown",
        }

    if line_wound.w_mark:
        raw_degree = (line_wound.w_mark >> 8) & 0x0F
        degree_code = map_manual_mark_degree_to_wound4(raw_degree)
        along_place = line_wound.w_code & 0x0F
        verc_place = (line_wound.w_code >> 4) & 0x0F
        place_code, _ = infer_manual_place(verc_place)
        type_code = 1000
        if along_place == 2:
            type_code = 5
        elif along_place in {3, 4, 5, 6, 7, 9}:
            type_code = 6
        return {
            "place_code": place_code,
            "place_label": WOUND_POSITION_LABELS.get(place_code, "未知"),
            "place_source": "manual_w_code_verc_place",
            "type_code": type_code,
            "type_label": WOUND_TYPE_STANDARD_LABELS.get(type_code, ""),
            "type_source": "manual_mark_rule",
            "degree_code": degree_code,
            "degree_label": WOUND4_DEGREE_LABELS.get(degree_code, "未知") if degree_code is not None else "未知",
            "degree_source": "manual_w_mark_high_nibble" if degree_code is not None else "unknown",
        }

    if is_pt:
        return {
            "place_code": None,
            "place_label": "未知",
            "place_source": "unknown",
            "type_code": None,
            "type_label": "",
            "type_source": "unknown",
            "degree_code": None,
            "degree_label": "未知",
            "degree_source": "unknown",
        }

    return {
        "place_code": None,
        "place_label": "未知",
        "place_source": "unknown",
        "type_code": None,
        "type_label": "",
        "type_source": "unknown",
        "degree_code": None,
        "degree_label": "未知",
        "degree_source": "unknown",
    }


def classify_line_wound(wound: BWound) -> tuple[str | None, int | None]:
    flags = wound.w_mark & 0x00FF
    if flags & W_MAN:
        return "手动标伤", (wound.w_mark >> 8) & 0x0F
    if flags & W_ADD:
        return "回放标伤", (wound.w_mark >> 8) & 0x0F
    if flags & (W_D_SER | W_D_SLI | W_SIG | W_HOL):
        if flags & W_D_SER:
            return "疑似标伤", 3
        if flags & W_HOL:
            return "疑似标伤", 1
        return "疑似标伤", 2
    return None, None


def classify_point_wound(bits: int) -> tuple[str | None, int | None]:
    if bits & W_MAN:
        return "手动标伤", None
    if bits & W_ADD:
        return "回放标伤", None
    if bits & (W_D_SER | W_D_SLI | W_SIG | W_HOL):
        if bits & W_D_SER:
            return "疑似标伤", 3
        if bits & W_HOL:
            return "疑似标伤", 1
        return "疑似标伤", 2
    return None, None


def wd_to_float(wd: W_D) -> float:
    return wd.Km + 0.001 * wd.m + 0.000001 * wd.mm


def load_tpb_layout(raw: bytes) -> tuple[F_HEAD, str, bool, int]:
    if len(raw) < FILE_HEAD_SIZE:
        raise ValueError("tpB file smaller than file header")

    head = F_HEAD.from_buffer_copy(raw[:FILE_HEAD_SIZE])
    device_num = cstr(bytes(head.DeviceNum))
    is_pt = (len(device_num) >= 3 and device_num[2] == "P") or (device_num[:1] == "P")
    height = ROW + 1 if is_pt else ROW
    return head, device_num, is_pt, height


def iter_blocks(raw: bytes) -> tuple[tuple[int, int, BLOCK, int, int], ...]:
    head, _, _, _ = load_tpb_layout(raw)
    items: list[tuple[int, int, BLOCK, int, int]] = []
    logical_begin_step = 0
    offset = FILE_HEAD_SIZE
    block_index = 0

    while offset + BLOCK_HEAD_SIZE <= len(raw):
        block = BLOCK.from_buffer_copy(raw[offset : offset + BLOCK_HEAD_SIZE])
        if block.symbol != 0xFFFFFFFF:
            break

        data_begin = offset + BLOCK_HEAD_SIZE
        data_end = data_begin + block.len
        if data_end > len(raw):
            break

        items.append((block_index, logical_begin_step, block, data_begin, data_end))
        logical_begin_step += block.row
        offset = data_end
        block_index += 1

    return tuple(items)


def get_block_context(raw: bytes, target_block_index: int) -> dict[str, Any]:
    head, device_num, is_pt, height = load_tpb_layout(raw)
    for block_index, logical_begin_step, block, data_begin, data_end in iter_blocks(raw):
        if block_index != target_block_index:
            continue
        grid, data_checksum = rle64_decompress_loop2loop(
            block_index=block_index,
            compressed=raw[data_begin:data_end],
            width=COLUMN,
            height=height,
            logical_cols=block.row,
        )
        return {
            "head": head,
            "device_num": device_num,
            "is_pt": is_pt,
            "height": height,
            "block_index": block_index,
            "logical_begin_step": logical_begin_step,
            "block": block,
            "file_offset": data_begin - BLOCK_HEAD_SIZE,
            "data_begin": data_begin,
            "data_end": data_end,
            "data_checksum": data_checksum,
            "grid": grid,
        }
    raise IndexError(f"block {target_block_index} out of range")


def build_brief_rows(result: dict[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for wound in result["wounds"]:
        line_wound2 = wound["line_wound2"] or {}
        export_fields = wound.get("wound_export", {})
        rows.append(
            [
                wound["indexL"],
                wound["walk"],
                export_fields.get("place_label", "未知"),
                export_fields.get("type_label", ""),
                export_fields.get("degree_label", "未知"),
                export_fields.get("place_code", ""),
                wound["block"],
                wound["step_in_block"],
                wound["raw_step"],
                export_fields.get("type_code", ""),
                export_fields.get("degree_code", ""),
                export_fields.get("place_source", "unknown"),
                export_fields.get("type_source", "unknown"),
                export_fields.get("degree_source", "unknown"),
                line_wound2.get("type_code", ""),
                line_wound2.get("other", ""),
                int(wound["is_curve"]),
                int(wound["is_bridge"]),
                int(wound["is_tunnel"]),
                int(wound["is_fork"]),
            ]
        )
    return rows


def format_brief_csv(result: dict[str, Any]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "indexL",
            "walk",
            "伤损位置",
            "伤损类型",
            "伤损程度",
            "place_code",
            "block",
            "step_in_block",
            "raw_step",
            "type_code",
            "degree_code",
            "place_source",
            "type_source",
            "degree_source",
            "embedded_type_code",
            "embedded_other",
            "is_curve",
            "is_bridge",
            "is_tunnel",
            "is_fork",
        ]
    )
    writer.writerows(build_brief_rows(result))
    return output.getvalue()


def extract_wound_window(tpb_path: Path, block_index: int, step_in_block: int, step_radius: int = 48) -> dict[str, Any]:
    raw = tpb_path.read_bytes()
    context = get_block_context(raw, block_index)
    head: F_HEAD = context["head"]
    block: BLOCK = context["block"]
    grid: list[int] = context["grid"]
    logical_begin_step = context["logical_begin_step"]
    is_pt = context["is_pt"]

    if step_in_block < 0 or step_in_block >= block.row:
        raise IndexError(f"step {step_in_block} out of range for block {block_index}")

    start_step = max(0, step_in_block - step_radius)
    end_step = min(block.row - 1, step_in_block + step_radius)
    visible_step_count = end_step - start_step + 1

    draw1_matrix: list[list[int]] = []
    draw2_matrix: list[list[int]] = []
    alarm_matrix: list[list[int]] = []
    weight_matrix: list[list[int]] = []
    wound_bits_matrix: list[list[int]] = []
    max_draw1 = 0
    max_draw2 = 0
    max_alarm = 0
    row_hit_count = 0

    for row in range(VALID_ROW):
        draw1_row: list[int] = []
        draw2_row: list[int] = []
        alarm_row: list[int] = []
        weight_row: list[int] = []
        wound_row: list[int] = []
        for q in range(start_step, end_step + 1):
            point = decode_b_point(grid[row * COLUMN + q])
            draw1_row.append(point.draw1)
            draw2_row.append(point.draw2)
            alarm_row.append(point.alarm)
            weight_row.append(point.weight)
            wound_row.append(point.wound)
            max_draw1 = max(max_draw1, point.draw1)
            max_draw2 = max(max_draw2, point.draw2)
            max_alarm = max(max_alarm, point.alarm)
            if point.wound:
                row_hit_count += 1
        draw1_matrix.append(draw1_row)
        draw2_matrix.append(draw2_row)
        alarm_matrix.append(alarm_row)
        weight_matrix.append(weight_row)
        wound_bits_matrix.append(wound_row)

    steps: list[dict[str, Any]] = []
    for q in range(start_step, end_step + 1):
        logical_step = logical_begin_step + q
        raw_step = block.indexL + q
        mark = decode_b_mark(grid[VALID_ROW * COLUMN + q])
        line_wound = decode_b_wound(grid[(ROW - 1) * COLUMN + q])
        line_wound2 = decode_b_wound(grid[ROW * COLUMN + q]) if is_pt else BWound(0, 0, 0)
        export_fields = build_export_fields(line_wound, line_wound2, is_pt)
        steps.append(
            {
                "step_in_block": q,
                "logical_step": logical_step,
                "raw_step": raw_step,
                "walk": wd_to_float(block.walk) + q * float(head.step) * 1e-6,
                "is_curve": bool(mark.mark & MARK_CURVE),
                "is_bridge": bool(mark.mark & MARK_QIAO),
                "is_tunnel": bool(mark.mark & MARK_TUNNEL),
                "is_fork": bool(mark.mark & MARK_FORK),
                "mark_flags": mark.mark,
                "line_wound": decode_line_wound_fields(line_wound),
                "line_wound2": (
                    {
                        "mark_bits": line_wound2.w_mark,
                        "type_code": line_wound2.w_code,
                        "type_label": WOUND_TYPE_STANDARD_LABELS.get(line_wound2.w_code, ""),
                        "other": line_wound2.other,
                    }
                    if is_pt
                    else None
                ),
                "wound_export": export_fields,
            }
        )

    center_index = step_in_block - start_step
    center_step_data = steps[center_index]

    return {
        "tpb": str(tpb_path),
        "device_num": context["device_num"],
        "is_pt": is_pt,
        "block": block_index,
        "block_row_count": block.row,
        "visible_step_count": visible_step_count,
        "step_in_block_center": step_in_block,
        "step_in_block_start": start_step,
        "step_in_block_end": end_step,
        "logical_step_start": logical_begin_step + start_step,
        "logical_step_end": logical_begin_step + end_step,
        "row_count": VALID_ROW,
        "max_draw1": max_draw1,
        "max_draw2": max_draw2,
        "max_alarm": max_alarm,
        "row_hit_count": row_hit_count,
        "center_step": center_step_data,
        "steps": steps,
        "matrices": {
            "draw1": draw1_matrix,
            "draw2": draw2_matrix,
            "alarm": alarm_matrix,
            "weight": weight_matrix,
            "wound_bits": wound_bits_matrix,
        },
    }


def parse_tpb(tpb_path: Path, include_row_wounds: bool = False) -> dict[str, Any]:
    raw = tpb_path.read_bytes()
    head, device_num, is_pt, height = load_tpb_layout(raw)

    blocks: list[dict[str, Any]] = []
    wounds: list[dict[str, Any]] = []
    block_index = 0

    for block_index, logical_begin_step, block, data_begin, data_end in iter_blocks(raw):
        grid, data_checksum = rle64_decompress_loop2loop(
            block_index=block_index,
            compressed=raw[data_begin:data_end],
            width=COLUMN,
            height=height,
            logical_cols=block.row,
        )

        block_info = {
            "block": block_index,
            "file_offset": data_begin - BLOCK_HEAD_SIZE,
            "compressed_len": block.len,
            "raw_indexL": block.indexL,
            "indexL": logical_begin_step,
            "row_count": block.row,
            "walk": wd_to_float(block.walk),
            "checksum_head": block.checkD,
            "checksum_data": data_checksum,
            "checksum_ok": block.checkD == data_checksum,
            "sw_num": block.swNum,
            "is_fork": False,
        }

        for q in range(block.row):
            logical_step = logical_begin_step + q
            raw_step = block.indexL + q
            mark = decode_b_mark(grid[VALID_ROW * COLUMN + q])
            line_wound = decode_b_wound(grid[(ROW - 1) * COLUMN + q])
            line_wound2 = decode_b_wound(grid[ROW * COLUMN + q]) if is_pt else BWound(0, 0, 0)

            if mark.mark & MARK_FORK:
                block_info["is_fork"] = True

            row_hits = []
            if include_row_wounds:
                for row in range(VALID_ROW):
                    point = decode_b_point(grid[row * COLUMN + q])
                    if point.wound:
                        kind, degree = classify_point_wound(point.wound)
                        row_hits.append(
                            {
                                "row": row,
                                "draw1": point.draw1,
                                "draw2": point.draw2,
                                "alarm": point.alarm,
                                "weight": point.weight,
                                "wound_bits": point.wound,
                                "wound_labels": decode_wound_bits(point.wound),
                                "defect_type": kind,
                                "defect_degree_value": degree,
                                "defect_degree_label": RAW_WOUND_DEGREE.get(degree, "") if degree else "",
                            }
                        )

            line_kind, line_degree = classify_line_wound(line_wound)
            line2_kind, line2_degree = classify_line_wound(line_wound2)
            export_fields = build_export_fields(line_wound, line_wound2, is_pt)

            if line_wound.w_mark or line_wound2.w_mark or row_hits:
                wounds.append(
                    {
                        "indexL": logical_step,
                        "raw_step": raw_step,
                        "block": block_index,
                        "step_in_block": q,
                        "walk": wd_to_float(block.walk) + q * float(head.step) * 1e-6,
                        "mark_flags": mark.mark,
                        "is_curve": bool(mark.mark & MARK_CURVE),
                        "is_bridge": bool(mark.mark & MARK_QIAO),
                        "is_tunnel": bool(mark.mark & MARK_TUNNEL),
                        "is_fork": bool(mark.mark & MARK_FORK),
                        "line_wound": {
                            **decode_line_wound_fields(line_wound),
                            "defect_type": line_kind,
                            "defect_degree_value": line_degree,
                            "defect_degree_label": RAW_WOUND_DEGREE.get(line_degree, "") if line_degree else "",
                        },
                        "line_wound2": (
                            {
                                "mark_bits": line_wound2.w_mark,
                                "mark_labels": decode_wound_bits(line_wound2.w_mark & 0x00FF),
                                "type_code": line_wound2.w_code,
                                "type_label": WOUND_TYPE_STANDARD_LABELS.get(line_wound2.w_code, ""),
                                "other": line_wound2.other,
                                "defect_type": line2_kind or ("实时算法判伤" if line_wound2.w_mark else None),
                                "defect_degree_value": line2_degree,
                                "defect_degree_label": RAW_WOUND_DEGREE.get(line2_degree, "") if line2_degree else "",
                            }
                            if is_pt
                            else None
                        ),
                        "wound_export": export_fields,
                        "row_wounds": row_hits if include_row_wounds else None,
                    }
                )

        blocks.append(block_info)

    return {
        "tpb": str(tpb_path),
        "device_num": device_num,
        "is_pt": is_pt,
        "step_mm": head.step,
        "block_count": len(blocks),
        "logical_step_count": sum(block["row_count"] for block in blocks),
        "embedded_wound_count": len(wounds),
        "blocks": blocks,
        "wounds": wounds,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse tpB embedded wound marks.")
    parser.add_argument("tpb", type=Path, help="tpB/ptB file path")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="output json path; default prints to stdout",
    )
    parser.add_argument(
        "--include-row-wounds",
        action="store_true",
        help="include per-row B_POINT wound hits; slower and much larger output",
    )
    parser.add_argument(
        "--brief-csv",
        type=Path,
        default=None,
        help="optional brief CSV output path",
    )
    args = parser.parse_args()

    result = parse_tpb(args.tpb, include_row_wounds=args.include_row_wounds)
    payload = json.dumps(result, ensure_ascii=False, indent=2)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload)

    if args.brief_csv:
        args.brief_csv.parent.mkdir(parents=True, exist_ok=True)
        args.brief_csv.write_text(format_brief_csv(result), encoding="utf-8")


if __name__ == "__main__":
    main()
