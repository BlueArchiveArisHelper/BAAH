"""Japanese cafe UI, in BAAH's normalized 1280 x 720 coordinates."""
from functools import lru_cache
from enum import Enum
import re
import unicodedata

import cv2
import numpy as np


class InviteKind(Enum):
    NORMAL = "普通邀请"
    CHANGE = "本馆换装"
    TRANSFER = "跨馆邀请"
    TRANSFER_CHANGE = "跨馆换装"


@lru_cache(maxsize=1)
def _japanese():
    from pponnxcr import TextSystem
    return TextSystem("ja")


def _line(image):
    """Trim the light margins before passing one dark text line to the recognizer."""
    if image is None or not image.size:
        return ""
    mask = cv2.inRange(image[:, :, :3], (0, 0, 0), (160, 140, 135))
    x, y, w, h = cv2.boundingRect(mask)
    if w < 6 or h < 6:
        return ""
    crop = image[max(0, y-3):y+h+3, max(0, x-4):x+w+4, :3]
    value, score = _japanese().ocr_single_line(np.ascontiguousarray(crop))
    if not score >= 0.8:
        return ""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", value))


def current_room(image):
    # 左上角显示的是切换目标，例如「1号店に移動」表示当前在二号店。
    if image is None:
        return None
    title = _line(image[87:121, 82:207])
    if title in ("1号店に移動", "2号店に移動"):
        return 3 - int(title[0])
    return None


def invitation_cooling_down(image):
    if image is None:
        return False
    return bool(re.fullmatch(r"\d{1,2}:\d{2}:\d{2}", _line(image[588:617, 845:933])))


def row_center(index):
    return 770, 225 + 78 * index


def invite_row_ready(image, index):
    # 本馆同衣装不会出现在列表里。不要因缺行或搜索框挤动列表而改邀下一位。
    if image is None or not 0 <= index < 5:
        return False
    for y in {row_center(0)[1], row_center(index)[1]}:
        button = image[y-17:y+17, 711:829, :3]
        if not button.size:
            return False
        blue = cv2.inRange(button, (200, 155, 50), (255, 248, 185))
        if np.mean(blue > 0) < 0.65:
            return False
    return True


def dialog_title(image):
    """Locate the yellow underline instead of assuming a fixed popup height."""
    if image is None:
        return ""
    band = image[100:300, 446:834, :3]
    if not band.size:
        return ""
    yellow = cv2.inRange(band, (25, 180, 200), (175, 255, 255))
    for contour in cv2.findContours(yellow, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(contour)
        if 35 <= w <= 385 and h <= 9 and abs(x + w/2 - 194) < 16:
            bottom = 100 + y
            return _line(image[bottom-43:bottom, 445:835])
    return ""


def invitation_kind(image):
    """日服跨馆时两种衣装共用标题，只有换装布局显示两个头像间的黄箭头。"""
    title = dialog_title(image)
    if title == "通知":
        # 购买、次数不足等也可使用“通知”，只接受普通邀请的完整句尾。
        text = _line(image[304:366, 378:902])
        if re.fullmatch(r".+をカフェに招待します[。.]?", text):
            return InviteKind.NORMAL
        return None
    if title not in ("衣装替え", "隣のカフェの生徒を招待"):
        return None
    arrow = cv2.inRange(image[313:365, 607:673, :3], (20, 175, 210), (155, 255, 255))
    has_arrow = 270 <= cv2.countNonZero(arrow) <= 1200
    if title == "衣装替え":
        return InviteKind.CHANGE if has_arrow else None
    return InviteKind.TRANSFER_CHANGE if has_arrow else InviteKind.TRANSFER
