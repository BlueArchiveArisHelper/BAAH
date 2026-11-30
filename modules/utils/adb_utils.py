import os
import subprocess
import traceback
from modules.configs.MyConfig import config
from modules.utils.log_utils import logging, istr, CN, EN
from modules.utils.subprocess_helper import subprocess_run
import time
import numpy as np
import cv2
import platform
from .screen_geometry import REFERENCE_WIDTH, REFERENCE_HEIGHT, is_169ratio, is_720p, to_native_point, is_horizontal_screen
if platform.system() == "Windows":
    from .win32_utils import _get_hwnd, check_esc_is_pressed, capture_program_window_precise, click_program_window_precise, scroll_program_window_precise

def _is_PC_app(server_type):
    return "PC" in server_type.upper()

def _is_STEAM_app(server_type):
    return "STEAM" in server_type.upper()

def getNewestSeialNumber(use_config=None):
    # 如果传入指定的配置文件，就使用指定的配置文件
    target_config = config
    if use_config:
        target_config = use_config

    if target_config.userconfigdict["ADB_DIRECT_USE_SERIAL_NUMBER"]:
        # 得到完整的序列号，emulator-5554
        return target_config.userconfigdict["ADB_SEIAL_NUMBER"]
    elif target_config.userconfigdict["TARGET_PORT"] and target_config.userconfigdict["TARGET_IP_PATH"]:
        # 从配置文件里得到模拟器IP和端口
        return "{}:{}".format(target_config.userconfigdict["TARGET_IP_PATH"],
                              target_config.userconfigdict["TARGET_PORT"])
    else:
        logging.error({"zh_CN": "TARGET_IP_PATH或TARGET_PORT未设置", "en_US": "TARGET_IP_PATH or TARGET_PORT not set"})
        logging.warn({"zh_CN": "使用默认值：127.0.0.1:5555", "en_US": "127.0.0.1:5555 is used as default value"})
        return "127.0.0.1:5555"


def get_config_adb_path(use_config=None):
    target_config = config
    # 如果传入指定的配置文件，就使用指定的配置文件
    if use_config:
        target_config = use_config
    return target_config.userconfigdict['ADB_PATH']


def enter_PC_APP_edit_mode(use_config = None):
    """控制进入其他PC应用截图模式，截图或操控时不再自动锁定到PC上的BA"""
    if not use_config:
        use_config = config
    use_config.sessiondict["AUTO_CONTROL_PC_WINDOW_NAME"] = False
    use_config.sessiondict["CONTROL_PC_WINDOW_NAME"] = use_config.userconfigdict["PC_GAME_ACC_WINDOW_NAME"]

def quit_PC_APP_edit_mode(use_config = None):
    """控制退出其他PC应用截图模式，截图或操控时自动锁定到PC上的BA"""
    if not use_config:
        use_config = config
    use_config.sessiondict["AUTO_CONTROL_PC_WINDOW_NAME"] = True

# 判断是否有TARGET_PORT这个配置项
def disconnect_this_device():
    """Disconnect this device."""
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        return
    subprocess_run([get_config_adb_path(), "disconnect", getNewestSeialNumber()])

def reconnect_offline():
    """Reconnect to the device that was disconnected, or remove the offline status of the device."""
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        return
    subprocess_run([get_config_adb_path(), "reconnect", "offline"])

def kill_adb_server():
    """Kill the adb server."""
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        return
    subprocess_run([get_config_adb_path(), "kill-server"])


def connect_to_device(use_config=None):
    """Connect to a device with the given device port."""
    target_config = config if not use_config else use_config
    if _is_PC_app(target_config.userconfigdict["SERVER_TYPE"]):
        return
    subprocess_run([get_config_adb_path(target_config), "connect", getNewestSeialNumber(target_config)])

def get_all_devices(use_config=None):
    result = subprocess_run([get_config_adb_path(use_config), "devices"])
    return [line for line in result.stdout.splitlines()[1:] if line]

def click_on_screen(x, y):
    """Click on the given coordinates."""
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        click_program_window_precise(x, y)
        return
    x, y = to_native_point(x, y)
    subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), "shell", "input", "tap", str(int(x)), str(int(y))])

def swipe_on_screen(x1, y1, x2, y2, ms):
    """Swipe from the given coordinates to the other given coordinates."""
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        scroll_program_window_precise(x1, y1, x2, y2, ms)
        return
    x1, y1 = to_native_point(x1, y1)
    x2, y2 = to_native_point(x2, y2)
    subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), "shell", "input", "swipe", str(int(x1)), str(int(y1)), str(int(x2)), str(int(y2)), str(int(ms))])



def _normalize_game_screenshot(image, target_config):
    if image is None:
        return None
    height, width = image.shape[:2]
    # 更新当前session截图数据的原始图像宽和高
    target_config.sessiondict["NATIVE_SCREENSHOT_WIDTH"] = width
    target_config.sessiondict["NATIVE_SCREENSHOT_HEIGHT"] = height
    if _is_PC_app(target_config.userconfigdict["SERVER_TYPE"]) or not target_config.sessiondict["AUTO_CONTROL_PC_WINDOW_NAME"]:
        # 如果是PC端ba，或者当前处于PC应用截图模式，就不进行720p缩放
        return image
    if is_720p(width, height, rotate_free=True):
        # 如果图像已经是旋转无关的720p分辨率，就不进行缩放
        return image
    if is_169ratio(width, height, rotate_free=True):
        # 只对16:9分辨率进行缩放，其他分辨率直接返回原图
        if is_horizontal_screen(width, height):
            return cv2.resize(image, (REFERENCE_WIDTH, REFERENCE_HEIGHT), interpolation=cv2.INTER_AREA)
        else:
            # 竖屏，交换逻辑宽高，缩放后的宽720（REFERENCE_HEIGHT），高1280（REFERENCE_WIDTH）
            return cv2.resize(image, (REFERENCE_HEIGHT, REFERENCE_WIDTH), interpolation=cv2.INTER_AREA)
    return image


def convert_img(path):
    with open(path, "rb") as f:
        bys = f.read()
        bys_ = bys.replace(b"\r\n", b"\n")  # 二进制流中的"\r\n" 替换为"\n"
    with open(path, "wb") as f:
        f.write(bys_)


def screen_shot_to_global(use_config=None, output_png=False):
    """
    Take a screenshot and save it to the GlobalState.
    
    Params
    ------
    use_config: 期望使用的config对象，为None则使用全局导入的config
    output_png: 使用pipe截图方法时是否保存png图片。截图方法为png时永远会输出png
    """
    target_config = config
    if use_config:
        target_config = use_config
    whether_pipe = target_config.userconfigdict["SCREENSHOT_METHOD"] == "pipe"
    if not whether_pipe:
        # 方法一，重定向输出到文件
        filename = target_config.userconfigdict['SCREENSHOT_NAME']
        if _is_PC_app(target_config.userconfigdict["SERVER_TYPE"]):
            img_array = capture_program_window_precise(use_config=target_config)
            try:
                cv2.imwrite("./{}".format(filename), _normalize_game_screenshot(img_array, target_config))
            except Exception as e:
                logging.warn(istr({
                    CN: f"保存opencv图像出错：{e}",
                    EN: f"Error when saving cv pic: {e}"
                }))
        else:
            with open("./{}".format(filename),"wb") as out:
                subprocess_run([get_config_adb_path(target_config), "-s", getNewestSeialNumber(target_config), "shell", "screencap", "-p"], stdout=out)
        #adb 命令有时直接截图保存到电脑出错的解决办法-加下面一段即可
        if not _is_PC_app(target_config.userconfigdict["SERVER_TYPE"]) and platform.system() not in ["Linux", "Darwin"]:
            convert_img("./{}".format(filename))
        if not _is_PC_app(target_config.userconfigdict["SERVER_TYPE"]):
            image = cv2.imread("./{}".format(filename))
            normalized_img = _normalize_game_screenshot(image, target_config)
            if normalized_img is None or not cv2.imwrite("./{}".format(filename), normalized_img):
                logging.warn(istr({
                    CN: f"保存opencv图像时, {'图像回读为空' if normalized_img is None else '无法保存归一化后的图像'}",
                    EN: f"Error when saving cv pic, {'read back as None' if normalized_img is None else 'failed to save back'}"
                }))
    else:
        # 方法二，使用cv2提取PIPE管道中的数据
        # 使用subprocess的Popen调用adb shell命令，并将结果保存到PIPE管道中
        if _is_PC_app(target_config.userconfigdict["SERVER_TYPE"]):
            img_array = capture_program_window_precise(use_config=target_config)
            img_screenshot = img_array
        else:
            process = subprocess.run([get_config_adb_path(target_config), "-s", getNewestSeialNumber(target_config), "shell", "screencap", "-p"], stdout=subprocess.PIPE)
            # 读取管道中的数据
            screenshot = process.stdout
            # 将读取的字节流数据的回车换行替换成'\n'
            if platform.system() not in ["Linux", "Darwin"]:
                binary_screenshot = screenshot.replace(b'\r\n', b'\n')
            else:
                # Linux和Macos系统不需要替换
                binary_screenshot = screenshot
            # 使用numpy和imdecode将二进制数据转换成cv2的mat图片格式
            if (binary_screenshot == b''):
                logging.error({"zh_CN": "pipe截图失败", "en_US": "Failed to take pipe screenshot"})
                target_config.sessiondict["SCREENSHOT_DATA"] = None
                return
            img_screenshot = cv2.imdecode(np.frombuffer(binary_screenshot, np.uint8), cv2.IMREAD_COLOR)
        img_screenshot = _normalize_game_screenshot(img_screenshot, target_config)
        target_config.sessiondict["SCREENSHOT_DATA"] = img_screenshot
        if output_png:
            # 保存截图到本地，如果截图异常，那么图片也会异常，方便排查问题
            cv2.imwrite("./{}".format(target_config.userconfigdict['SCREENSHOT_NAME']), img_screenshot)

def get_now_running_app(use_config=None):
    """
    获取当前运行的app的前台activity
    """
    target_config = config if not use_config else use_config
    if _is_PC_app(target_config.userconfigdict["SERVER_TYPE"]):
        # 如果已经启动 PC ba 窗口，返回包名
        window_title = config.userconfigdict["ACTIVITY_PATH"].split("/")[0]
        hwnd = _get_hwnd(window_title)
        if hwnd != 0:
            return config.userconfigdict["ACTIVITY_PATH"]
        else:
            return ""
    output = subprocess_run([get_config_adb_path(target_config), "-s", getNewestSeialNumber(target_config), 'shell', 'dumpsys', 'window']).stdout
    # adb shell "dumpsys window | grep mCurrentFocus"
    # 有时候启动器排前，应用排后，这里逆序排序
    for sentence in output.split("\n")[::-1]:
        if "mCurrentFocus" in sentence:
            # 找到当前运行的app activity
            # 判断是否有null，是null就继续查看后面的mCurrentFocus行
            if "null" in sentence:
                logging.warn({"zh_CN": ">>> MUMU模拟器需要设置里关闭保活！ <<<",
                              "en_US": "If you are using MUMU emulator, please turn off the keep alive in the settings!"})
                continue
            else:
                # 找到第一行不是null的app activity
                # 截取app activity
                try:
                    app_activity = sentence.split(" ")[-1].split("}")[0]
                    return app_activity
                except Exception as e:
                    logging.warn({"zh_CN": "截取当前运行的app名失败：{}".format(output),
                                "en_US": "Failed to get the current running app name:{}".format(output)})
                    break
    logging.debug(f"get now running app:\n{output}")
    return ""


def get_now_running_app_entrance_activity(use_config=None):
    """
    得到当前app的入口activity

    https://stackoverflow.com/questions/12698814/get-launchable-activity-name-of-package-from-adb/41325792#41325792
    """
    target_config = config if not use_config else use_config
    if _is_PC_app(target_config.userconfigdict["SERVER_TYPE"]):
        return target_config.userconfigdict["ACTIVITY_PATH"]
    # 先获取当前运行的app的前台activity
    front_activity = get_now_running_app(target_config)
    logging.info({"zh_CN": "当前运行的app的前台activity是：{}".format(front_activity),
                  "en_US": "The foreground activity of the currently running app is: {}" .format (front_activity)})
    # 提取出包名
    package_name = front_activity.split("/")[0]
    output = subprocess_run([get_config_adb_path(target_config), "-s", getNewestSeialNumber(target_config), 'shell', 'cmd', 'package', 'resolve-activity', '--brief', package_name]).stdout
    # 提取出入口activity
    strlist = output.split()
    entrance_activity = strlist[-1]
    if "/" not in entrance_activity:
        logging.error({"zh_CN": f"获取入口activity失败：{output}",
                       "en_US":f"Failing to get entrance activity: {output}"})
        return entrance_activity
    return entrance_activity


def check_app_running(activity_path: str, printit = True) -> bool:
    """
    检查app是否在运行，不校验app的activity,只校验app的名字
    """
    # 靠 get_now_running_app 来识别有没有打开 PC ba
    try:
        app_name = activity_path.split("/")[0]
    except Exception as e:
        logging.error({"zh_CN": "activity_path格式错误", "en_US": "The format of activity_path is wrong"})
        return False
    # 获取当前运行的app
    output = get_now_running_app()
    if printit:
        logging.info({"zh_CN": "运行中...当前运行的app是：{}".format(output),
                  "en_US": "Running...The currently running app is: {}".format(output)})
    if app_name in output:
        return True
    else:
        return False


def open_app(activity_path: str):
    """
    使用adb打开app
    """
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        # PC端打开游戏交给 打开模拟器 那一步操作
        return
    brand_waydroid = False
    try:
        # https://github.com/MaaXYZ/MaaFramework/issues/548
        # check waydroid, open in full screen
        check_brand = subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), 'shell', 'getprop', 'ro.product.brand']).stdout
        if "waydroid" in check_brand.lower():
            brand_waydroid = True
            logging.info("waydroid detected")
    except Exception as e:
        logging.error(f"Error when check brand: {e}")
        pass
    # ==============================
    if brand_waydroid:
        subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), 'shell', 'am', 'start', '--windowingMode', '4', activity_path], isasync=True)
    else:
        subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), 'shell', 'am', 'start', activity_path], isasync=True)
    time.sleep(1)
    # 加-n参数，可以在已经启动的时候，切换activity而不只是包
    subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), 'shell', 'am', 'start', '-n', activity_path], isasync=True)
    time.sleep(1)
    appname = activity_path.split("/")[0]
    subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), 'shell', 'monkey', '-p', appname, '1'], isasync=True)

def close_app(activity_path: str):
    """
    使用adb关闭app
    """
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        return True
    appname = activity_path.split("/")[0]
    subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), 'shell', 'am', 'force-stop', appname], isasync=True)

def get_wm_size(use_config=None):
    """
    获取屏幕分辨率结果，例如 Physical size: 720x1280
    """
    if not use_config:
        use_config = config
    if _is_PC_app(use_config.userconfigdict["SERVER_TYPE"]):
        return "Physical size: 720x1280"
    # only focus on last line
    wmres = subprocess_run([get_config_adb_path(use_config), "-s", getNewestSeialNumber(use_config), "shell", "wm", "size"]).stdout.strip().split("\n")[-1]
    return wmres

def get_dpi(use_config=None):
    """
    获取屏幕dpi结果，例如 Physical density: 320
    """
    if not use_config:
        use_config = config
    if _is_PC_app(use_config.userconfigdict["SERVER_TYPE"]):
        return "Physical density: 240"
    # only focus on last line (Physical density, Override density)
    dpires = subprocess_run([get_config_adb_path(use_config), "-s", getNewestSeialNumber(use_config), "shell", "wm", "density"]).stdout.strip().split("\n")[-1]
    return dpires

def set_dpi(target_dpi, use_config=None):
    """
    set DPI
    """
    if not use_config:
        use_config = config
    if _is_PC_app(use_config.userconfigdict["SERVER_TYPE"]):
        return
    if isinstance(target_dpi, float):
        target_dpi = int(target_dpi)
    subprocess_run([get_config_adb_path(use_config), "-s", getNewestSeialNumber(use_config), "shell", "wm", "density", str(target_dpi)], isasync=True)
    
def install_apk(filepath):
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        return
    status = subprocess_run([get_config_adb_path(), "-s", getNewestSeialNumber(), "install", filepath])
    logging.debug(status.stdout)
    if status.returncode != 0:
        raise(Exception(istr({"zh_CN": "安装失败", "en_US": "Installation failed"})))
    
# def install_dir(dir):
#     command = f"{get_config_adb_path()} -s {getNewestSeialNumber()} install-multiple"
#     for filename in os.listdir(dir):
#         if filename.endswith(".apk"):
#             command = command + f" {dir}/{filename}"
#     status = os.system(command)
#     if status != 0:
#         raise(Exception(istr({"zh_CN": "安装失败", "en_US": "Installation failed"})))

def install_dir(dir):
    if _is_PC_app(config.userconfigdict["SERVER_TYPE"]):
        return
    command = [get_config_adb_path(), "-s", getNewestSeialNumber(), "install-multiple"]
    for filename in os.listdir(dir):
        if filename.endswith(".apk"):
            command.append(f"{dir}/{filename}")
    status = subprocess_run(command)
    logging.debug(status.stdout)
    if status.returncode != 0:
        raise(Exception(istr({"zh_CN": "安装失败", "en_US": "Installation failed"})))

# NO_NEED = "NO_NEED"
# ERROR = "ERROR"
# FAILED = "FAILED"
# SUCCESS = "SUCCESS"
# NO_FILE = "NO_FILE"
# def mumu_rm_mu(use_config=None) -> str:
#     """删除mumu的mu_bak文件，需要mumu开启root且读写系统文件权限"""

    
#     if use_config:
#         this_config = use_config
#     else:
#         this_config = config
#     try:
#         # 获取屏幕分辨率
#         output = subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "wm", "size"]).stdout
#         height = int(output.split(":")[1].split("x")[0])
#         width = int(output.split(":")[1].split("x")[1])
#         print(width, height)
#         # 检查mumu是否有mu_bak文件
#         # adb -s 127.0.0.1:16416 shell "cd /system/xbin && ls"
#         logging.info({"zh_CN": "检查mu_bak文件", "en_US": "Checking mu_bak file"})
#         output = subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "cd /system/xbin && ls"]).stdout
#         logging.info(output.split())
#         if ("mu_bak" in output.split()):
#             logging.info({"zh_CN": "模拟器检测到mu_bak文件", "en_US": "mu_bak file detected in the emulator"})
#         else:
#             return NO_NEED
#         # 将mu_bak文件保存到DATA文件夹下，如果已经在文件夹里了就跳过
#         if not os.path.exists("DATA/mu_bak"):
#             logging.info({"zh_CN": "保存mu_bak文件至本地", "en_US": "Saving mu_bak file to local"})
#             # adb -s
#             subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "pull", "/system/xbin/mu_bak", "DATA/mu_bak"])
#         # 解锁
#         # adb -s 127.0.0.1:16416 shell pm unsuspend com.nemu.superuser
#         output = subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "pm", "unsuspend", "com.nemu.superuser"]).stdout
#         logging.info(output)
#         # 删除mu_bak文件
#         logging.info({"zh_CN": "删除模拟器mu_bak文件", "en_US": "Deleting mu_bak file in the emulator"})
#         # adb -s 127.0.0.1:16416 shell "su & rm -rf /system/xbin/mu_bak"
#         subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "su", "-c", "\"rm -rf /system/xbin/mu_bak\""], isasync=True)
#         time.sleep(1)
#         # adb点击 (761, 629)
#         subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "input", "tap", str(int(width*761/1280)), str(int(height*629/720))])
#         time.sleep(2)
#         # 检测是否删除成功
#         logging.info({"zh_CN": "检查mu_bak文件", "en_US": "Checking mu_bak file"})
#         output = subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "cd /system/xbin && ls"]).stdout
#         logging.info(output.split())
#         if ("mu_bak" in output.split()):
#             logging.info({"zh_CN": "检查ROOT权限开启，以及磁盘共享可写系统盘", "en_US": "check if ROOT permission is enabled and disk sharing is writable"})
#             return FAILED
#         return SUCCESS
#     except Exception as e:
#         logging.error({"zh_CN": "删除mu_bak文件失败：{}".format(e), "en_US": "Failed to delete mu_bak file:{}".format(e)})
#         traceback.print_exc()
#         return ERROR
    
# def mumu_bak_mu(use_config=None) -> str:
#     """将mu_bak文件还原，需要mumu开启root且读写系统文件权限"""
    
#     if use_config:
#         this_config = use_config
#     else:
#         this_config = config
#     try:
#         # 检查mumu是否有mu_bak文件
#         # adb -s 127.0.0.1:16416 shell "cd /system/xbin && ls"
#         logging.info({"zh_CN": "检查mu_bak文件", "en_US": "Checking mu_bak file"})
#         output = subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "cd /system/xbin && ls"]).stdout
#         logging.info(output.split())
#         if ("mu_bak" not in output.split()):
#             logging.info({"zh_CN": "模拟器没有检测到mu_bak文件", "en_US": "no mu_bak file detected in the emulator"})
#         else:
#             return NO_NEED
#         # 解锁
#         # adb -s 127.0.0.1:16416 shell pm unsuspend com.nemu.superuser
#         output = subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "pm", "unsuspend", "com.nemu.superuser"]).stdout
#         logging.info(output)
#         # 粘贴mu_bak文件
#         if not os.path.exists("DATA/mu_bak"):
#             logging.info({"zh_CN": "DATA/mu_bak文件不存在", "en_US": "DATA/mu_bak file not found"})
#             return NO_FILE
#         logging.info({"zh_CN": "粘贴mu_bak文件", "en_US": "Add mu_bak file"})
#         # adb push DATA/mu_bak /data/local/tmp/mu_bak
#         # adb shell su -c "cp /data/local/tmp/mu_bak /system/xbin/mu_bak"
#         subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "push", "DATA/mu_bak", "/data/local/tmp/mu_bak"])
#         subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "su", "-c", "\"cp /data/local/tmp/mu_bak /system/xbin/mu_bak\""], isasync=True)
#         time.sleep(1)
#         # adb点击 (761, 629)
#         subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "input", "tap", str(761), str(629)])
#         time.sleep(2)
#         # 检测是否粘贴成功
#         logging.info({"zh_CN": "检查mu_bak文件", "en_US": "Checking mu_bak file"})
#         output = subprocess_run([get_config_adb_path(this_config), "-s", getNewestSeialNumber(this_config), "shell", "cd /system/xbin && ls"]).stdout
#         logging.info(output.split())
#         if ("mu_bak" not in output.split()):
#             logging.info({"zh_CN": "检查ROOT权限开启，以及磁盘共享可写系统盘", "en_US": "check if ROOT permission is enabled and disk sharing is writable"})
#             return FAILED
#         return SUCCESS
#     except Exception as e:
#         logging.error({"zh_CN": "mu_bak文件还原失败：{}".format(e), "en_US": "Failed to restore mu_bak file:{}".format(e)})
#         traceback.print_exc()
#         return ERROR

# ========================================
# minitouch：https://github.com/openstf/minitouch
# adb shell getprop ro.product.cpu.abi
# adb push minitouch /data/local/tmp
# adb shell chmod 755 /data/local/tmp/minitouch
# adb forward tcp:1111 localabstract:minitouch
# adb shell /data/local/tmp/minitouch
# 创建socket连接到localhost:1111，然后发送"m 0 20 40 50\n"，即可模拟点击事件

# maatouch：https://github.com/MaaAssistantArknights/MaaTouch
# adb push touch.zip /data/local/tmp/touch.jar
# adb shell chmod 755 /data/local/tmp/touch.jar
# adb shell export CLASSPATH=/data/local/tmp/touch.jar; app_process /data/local/tmp com.shxyke.touchevent.App
# 启动后直接交互
# ========================================

class MaaTouchUtils:
    """
    使用maatouch的工具类，初始化后需要call load_config()方法
    """
    def __init__(self):
        self.config = None
        self.adb_path = None
        self.adb_serial = None
        self.maatouch_process = None
        self.fail_init = False
        self.time_step = 20 # 细粒度20ms

    def load_config(self, config):
        self.config = config
        self.adb_path = get_config_adb_path(config)
        self.adb_serial = getNewestSeialNumber(config)
        
    def _initialize(self):
        """初始化maatouch，如果已经初始化过了就不再初始化，返回MaaTouch控制进程是否可用"""
        if self.maatouch_process and self.maatouch_process.poll() is None:
            # 运行中
            return True
        if self.fail_init:
            # 初始化失败过，不再初始化
            return False
        # 检查在/data/local/tmp是否有touch.jar
        jar_name = "_touch.jar"
        completed_process = subprocess_run([self.adb_path, "-s", self.adb_serial, "shell", "ls", "/data/local/tmp"])
        if jar_name not in completed_process.stdout:
            # 没有的话，需要推送
            logging.info({"zh_CN": "没有touch.jar，需要推送", "en_US": "No touch.jar found, need to push."})
            # 检查本地是否有touch.zip
            if not os.path.exists("./DATA/touch.zip"):
                logging.error({"zh_CN": "本地没有touch.zip", "en_US": "No touch.zip found locally"})
                self.fail_init = True
                return False
            # 推送touch.zip
            completed_process = subprocess_run([self.adb_path, "-s", self.adb_serial, "push", "./DATA/touch.zip", f"/data/local/tmp/{jar_name}"])
            logging.info(completed_process.stdout)
        # 给予执行权限
        completed_process = subprocess_run([self.adb_path, "-s", self.adb_serial, "shell", "chmod", "755", f"/data/local/tmp/{jar_name}"])
        # 启动maatouch
        self.maatouch_process = subprocess_run([self.adb_path, "-s", self.adb_serial, "shell", f'export CLASSPATH=/data/local/tmp/{jar_name}; app_process /data/local/tmp com.shxyke.touchevent.App'], isasync=True)
        logging.info(f"maatouch pid: {self.maatouch_process.pid}")
        time.sleep(0.5)
        # 检查是否启动成功
        if self.maatouch_process.poll() is None: # poll()返回None表示进程正在运行
            logging.info({"zh_CN": "maatouch启动成功", "en_US": "maatouch started successfully"})
            return True
        else:
            logging.error({"zh_CN": "maatouch启动失败", "en_US": "Failed to start maatouch"})
            self.fail_init = True
            return False
        
    def _check_init(func):
        """封装装饰器，检查是否初始化成功"""
        def wrapper(self, *args, **kwargs):
            if not self._initialize():
                logging.error(istr({CN: "maatouch初始化失败", EN: "Failed to initialize maatouch"}))
                return None
            else:
                res = func(self, *args, **kwargs)
                return res
        return wrapper
    
    # ===============析构函数===================
    def __del__(self):
        if self.maatouch_process and self.maatouch_process.poll() is None:
            self.maatouch_process.terminate()
            logging.info(istr({CN: "maatouch进程已终止", EN: "maatouch process has been terminated"}))
    
    # ===============操作函数===================

    @_check_init
    def _press_down(self, id:int, x, y, pressure):
        assert isinstance(id, int)
        x = int(x)
        y = int(y)
        pressure = int(pressure)
        finger_str = f"d {id} {x} {y} {pressure}\nc\n"
        self.maatouch_process.stdin.write(finger_str)
        self.maatouch_process.stdin.flush()
    
    @_check_init
    def _press_up(self, id:int):
        assert isinstance(id, int)
        finger_str = f"u {id}\nc\n"
        self.maatouch_process.stdin.write(finger_str)
        self.maatouch_process.stdin.flush()

    @_check_init
    def _press_move(self, id:int, x, y, pressure):
        assert isinstance(id, int)
        x = int(x)
        y = int(y)
        pressure = int(pressure)
        finger_str = f"m {id} {x} {y} {pressure}\nc\n"
        self.maatouch_process.stdin.write(finger_str)
        self.maatouch_process.stdin.flush()

    @_check_init
    def _press_reset(self):
        self.maatouch_process.stdin.write("r\nc\n")
        self.maatouch_process.stdin.flush()

    @_check_init
    def _key_onceclick(self, key:int):
        assert isinstance(key, int)
        key_str = f"k {key} o\nc\n"
        self.maatouch_process.stdin.write(key_str)
        self.maatouch_process.stdin.flush()

    @_check_init
    def _key_down(self, key:int):
        assert isinstance(key, int)
        key_str = f"k {key} d\nc\n"
        self.maatouch_process.stdin.write(key_str)
        self.maatouch_process.stdin.flush()
    
    @_check_init
    def _key_up(self, key:int):
        assert isinstance(key, int)
        key_str = f"k {key} u\nc\n"
        self.maatouch_process.stdin.write(key_str)
        self.maatouch_process.stdin.flush()

    # ============功能函数==================

    def sleep_ms(self, ms):
        """休眠ms毫秒"""
        time.sleep(ms / 1000)

    def click(self, x, y):
        self._press_down(0, x, y, 100)
        self._press_up(0)

    def swipe(self, x1, y1, x2, y2, ms):
        x_step = (x2 - x1) / ms
        y_step = (y2 - y1) / ms
        self._press_down(0, x1, y1, 100)
        # 细粒度20ms
        for i in range(self.time_step, ms, self.time_step):
            self.sleep_ms(self.time_step)
            self._press_move(0, x1 + x_step * i, y1 + y_step * i, 100)
        # 最后一步
        self.sleep_ms(ms % self.time_step)
        self._press_move(0, x2, y2, 100)
        self._press_up(0)

    def zoom(self, center_x, center_y, radius_from, radius_to, ms):
        # 从中心点左右开始按下
        self._press_down(0, center_x - radius_from, center_y, 100)
        self._press_down(1, center_x + radius_from, center_y, 100)
        x_step = (radius_to - radius_from) / ms
        # 细粒度20ms
        for i in range(self.time_step, ms, self.time_step):
            self.sleep_ms(self.time_step)
            self._press_move(0, center_x - (radius_from + x_step * i), center_y, 100)
            self._press_move(1, center_x + (radius_from + x_step * i), center_y, 100)
        # 最后一步
        self.sleep_ms(ms % self.time_step)
        self._press_move(0, center_x - radius_to, center_y, 100)
        self._press_move(1, center_x + radius_to, center_y, 100)
        self._press_up(0)
        self._press_up(1)
