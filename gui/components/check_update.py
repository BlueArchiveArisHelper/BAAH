from ..define import gui_shared_config

from nicegui import ui, run
import time
import requests
import traceback
import os
from datetime import datetime
from threading import Lock
from update import whether_has_new_version

g_result = None
g_datetime = ""
_version_check_lock = Lock()

def valid_mirror_pawd(cdk):
    """
    验证mirror,展示 i18n 结果
    """
    if not cdk or not isinstance(cdk, str):
        ui.notify(gui_shared_config.get_text("MIRROR_CHECK_WRONG_TYPE")) # cdk必须是字符串
    try:
        response = requests.get(
            f"https://mirrorchyan.com/api/resources/BAAH/latest",
            params={"os": "win", "arch": "x64", "cdk": cdk},
            timeout=3,
        )
        result = response.json()
        
        if "msg" in result:
            if "expired" in result.get("msg",""):
                ui.notify(gui_shared_config.get_text("MIRROR_CHECK_EXPIRED")) # 过期
            elif "blocked" in result.get("msg",""):
                ui.notify(gui_shared_config.get_text("MIRROR_CHECK_BLOCKED")) # 被封禁
            elif "reached" in result.get("msg",""):
                ui.notify(gui_shared_config.get_text("MIRROR_CHECK_REACH")) # 达到今日下载上限
            elif "resource" in result.get("msg",""):
                ui.notify(gui_shared_config.get_text("MIRROR_CHECK_RESOURCE_BAD")) # 未允许的资源对象
            elif "success" in result.get("msg",""):
                ui.notify(gui_shared_config.get_text("MIRROR_CHECK_OK")) # 成功
            else:
                ui.notify(result.get("msg","")) # 未知类型响应
        else:
            ui.notify(result)
    except Exception as e:
        ui.notify(gui_shared_config.get_text("MIRROR_CHECK_NET_BAD")) # 网络异常
        print(traceback.format_exc())



def only_check_version():
    """确保缓存机制在第一次触发该函数时生效，使用线程互斥锁避免多个页面同时进入此函数"""
    global g_result, g_datetime
    with _version_check_lock:
        datetime_now = datetime.now().strftime("%Y-%m-%d %H")
        if datetime_now == g_datetime and g_result is not None:
            print(f"Use cached release info: {datetime_now}")
            return g_result

        g_result = whether_has_new_version()
        g_datetime = datetime_now
        return g_result
