import time
import numpy as np
from DATA.assets.PageName import PageName
from DATA.assets.ButtonName import ButtonName
from DATA.assets.PopupName import PopupName

from modules.AllPage.Page import Page
from modules.AllTask.Task import Task

from modules.utils.log_utils import logging

from modules.utils import click, swipe, match, page_pic, button_pic, popup_pic, sleep, check_app_running, open_app, config, screenshot, EmulatorBlockError, istr, CN, EN, match_pixel, OCR_LANG, ocr_area, get_screenshot_cv_data, is_server_type_in_group, MultiServerType, get_correct_asset, AssetMappingKeys

from modules.AllTask.EnterGame.GameUpdate import GameUpdate

from define_actions import FlowActionGroup
# =====

class Loginin(Task):
    def __init__(self, name="Loginin", pre_times = 3, post_times = 10) -> None:
        super().__init__(name, pre_times, post_times)
        # B站登录横幅，几个白色采样点
        self.BILI_LOGIN_BANNER_WHITE_POINTS = [[115, 20], [115, 73], [526, 76], [885, 18], [1093, 78], [1161, 22]]
        self.has_bili_login_banner = lambda: all([match_pixel(point, Page.COLOR_WHITE) for point in self.BILI_LOGIN_BANNER_WHITE_POINTS])
        # 如果在安装器页面的话，要识别并点击安装新版本按钮
        self.installer_activities = ["com.mumu.store", "com.android.packageinstaller"]
        self.installer_texts = ["更新", "安装", "启动", "打开"]
        # 识别关键字用于跳过一些弹窗，如Google框架提示，判断时会把ocr内容转小写
        self.click_keywords = [ 'google' ]
        # 储存上一次无匹配任何逻辑操作时的截图中心区域cv，判断画面变化
        self.last_screenshot_center = None
        # 是否已经见过了登录弹窗
        self.meet_login_page = False
        # 每轮检测中间休息间隔
        self.sleep_between_detect = 3
        # 进入游戏后还会蹦出来活动弹窗,这里让run_until能多跑几轮
        self.extra_run_times = 2

    def detect_loading_bar(self):
        """检测底部下载进度条，返回0-100进度，0表示无进度条"""
        left_point = (43, 658)
        right_point = (1239, 658)
        hy = int((left_point[1] + right_point[1]) / 2)
        blue_bgr = ([245, 195, 67], [255, 205, 77])
        sample_resolution = 100
        x_list = np.linspace(left_point[0], right_point[0], num=sample_resolution, dtype=int)
        # 检测每个点
        blue_points = 0
        for i,x in enumerate(x_list):
            if match_pixel((x, hy), blue_bgr):
                blue_points += 1
            else:
                # 遇到不是蓝色的就break
                break
        # 检测是否存在进度条，靠break时右侧的像素点灰度值判断（小于150
        return blue_points

    def close_network_error_popup(self):
        """登陆时网络不畅会有个重试弹窗，返回是否触发了点击"""
        # 目前只在国服看到了，是类似账号框架的弹窗，而不是游戏UI风格弹窗
        if is_server_type_in_group(config, MultiServerType.CNGroup):
            if ocr_area((699, 390), (789, 425), ocr_lang=OCR_LANG.ZHS)[0].strip() == "重试":
                logging.info(istr({
                    CN: "检测到网络不畅弹窗，尝试点击重试按钮",
                    EN: "Detect network error popup, try to click the retry button"
                }))
                click((int((699+789)/2), int((390+425)/2)))
                return True
        return False
        
    def close_activity_event_popup(self):
        """关闭登陆时的活动弹窗,返回是否触发了点击"""
        # 判断关键区域
        event_check_region = get_correct_asset(config, AssetMappingKeys.LOGIN_EVENT_CHECK_REGION)
        event_button_text = ocr_area(*event_check_region)[0].strip().lower()
        logging.info(f"event button ocr: {event_button_text}")
        
        event_close_pos = get_correct_asset(config, AssetMappingKeys.LOGIN_EVENT_CLOSE_POS)
        if event_close_pos is not None:
            logging.info(istr({
                CN: "STEAM,尝试点击活动弹窗右上角关闭按钮位置",
                EN: "STEAM,Try to click the close button in the upper right corner of the event popup位置"
            }))
            click(event_close_pos)
            return True
        if any([eachv in event_button_text for eachv in ["√", "v", "y", "r"]]):
            logging.info(istr({
                CN: "检测到活动弹窗，点击左下角勾选框",
                EN: "Detect event popup, click the checkbox in the lower left corner"
            }))
            click(get_correct_asset(config, AssetMappingKeys.LOGIN_EVENT_CHECKBOX_POS))
            return True
        return False

    def close_agreement_popup(self):
        """同意用户协议，返回是否发生了点击"""
        clicked = False
        if is_server_type_in_group(config, MultiServerType.CNGroup):
            if ocr_area((682, 480), (720, 502), ocr_lang=OCR_LANG.ZHS)[0].strip()=="同意":
                # 用户协议
                click((int((682+720)/2), int((480+502)/2)))
                clicked = True
        if is_server_type_in_group(config, MultiServerType.JPSingle):
            # 日服模拟器全屏协议通知
            if ocr_area([703, 645], [770, 686], ocr_lang=OCR_LANG.ZHS)[0].strip()=="同意":
                # 用户协议
                click((int((703+770)/2), int((645+686)/2)))
                clicked = True
        if is_server_type_in_group(config, MultiServerType.PC_EXE_JPSingle):
            # 日服PC半屏协议通知
            if ocr_area([654, 472], [717, 498], ocr_lang=OCR_LANG.ZHS)[0].strip()=="同意":
                # 用户协议
                click((int((654+717)/2), int((472+498)/2)))
                clicked = True
        if clicked:
            logging.info(istr({
                CN: "点击同意按钮",
                EN: "Click agreement button"
            }))
        return clicked

    def _check_CN_word_in_JP_server(self):
        """检查日服是否识别到了中文的咖啡厅二字（应该是片假），是的话说明用了汉化"""
        if is_server_type_in_group(config, MultiServerType.JapanGroup):
            # 主页中左下咖啡厅
            ocr_area_pos_xy = ([71, 676], [128, 701])
            ocr_results = ocr_area(ocr_area_pos_xy[0], ocr_area_pos_xy[1], ocr_lang=OCR_LANG.ZHS)
            if "咖啡" in ocr_results[0]:
                raise Exception(istr({
                    CN: "不支持BA日服汉化！",
                    EN: "Do not support other languages on Japan Server!"
                }))
                return True
        return False
     
    def pre_condition(self) -> bool:
        if(self.post_condition()):
            return False
        return True
    

    def try_jump_useless_pages(self):
        # ====== 全局使用信息 ======
        cv_data = get_screenshot_cv_data()
        height, width = cv_data.shape[0:2]
        
        # ======
        # 打印下当前app
        check_app_running(config.userconfigdict['ACTIVITY_PATH'], printit=True)
        # 如果有进度条(条进度大于10），宽恕一定时间
        if self.detect_loading_bar() > 10:
            bar_percent = self.detect_loading_bar()
            # 默认宽恕一定时间
            self.task_start_time += 0.5 * self.sleep_between_detect
            bar_percent_updated = False
            external_time_triggered = False
            # 检测进度条是否动了,每5秒检测一次，如果动了就宽恕这之间的时间
            if bar_percent != self.last_seen_bar_percent:
                bar_percent_updated = True
                if time.time() - self.last_seen_bar_change_time > 5:
                    external_time_triggered = True
                    # 进度条动了，更新最后看到进度条动的时间和进度
                    self.last_seen_bar_change_time = time.time()
                    self.last_seen_bar_percent = bar_percent
                    # 额外宽恕等价时间
                    self.task_start_time += time.time() - self.last_seen_bar_change_time
            logging.info(istr({
                CN: f"检测到进度条：{bar_percent}, {bar_percent_updated}, {external_time_triggered}",
                EN: f"Detect loading bar: {bar_percent}, {bar_percent_updated}, {external_time_triggered}"
            }))
        # 判断超时
        if time.time() - self.task_start_time > config.userconfigdict["GAME_LOGIN_TIMEOUT"]:
            if config.sessiondict["RESTART_EMULATOR_TIMES"] >= config.userconfigdict["MAX_RESTART_EMULATOR_TIMES"]:
                # 无重启次数剩余
                raise Exception(istr({
                    CN: "超时：无法进入游戏主页，无剩余重启次数",
                    EN: "Timeout: Fail to login to the game homepage, no restart chances left"
                }))
            else:
                # 有重启次数剩余，尝试重启
                raise EmulatorBlockError(istr({
                    CN: "模拟器卡顿，重启模拟器",
                    EN: "Emulator blocked, try to restart emulator"
                }))
        # 判断关键区域
        event_check_region = get_correct_asset(config, AssetMappingKeys.LOGIN_EVENT_CHECK_REGION)
        event_button_text = ocr_area(*event_check_region)[0].lower()
        logging.info(f"event button ocr: {event_button_text}")
        # ======== 判断流 ========
        # 如果进入安装器页面
        if any([check_app_running(ins_act, printit=False) for ins_act in self.installer_activities]):
            # 中心区域识别所有安装字样点击
            ocr_list = ocr_area((312, 250), (967, 719), multi_lines=True, ocr_lang=OCR_LANG.ZHS)
            ocr_list = list(filter(lambda text: any([ins_text == text[0] for ins_text in self.installer_texts]), ocr_list))
            logging.info(ocr_list)
            if len(ocr_list) > 0:
                filter_item_box = ocr_list[0][2]
                click(((filter_item_box[0][0] + filter_item_box[1][0]) // 2, (filter_item_box[0][1] + filter_item_box[1][1]) // 2),
                    sleeptime=5)
            return
        # 确认处在游戏界面
        if not check_app_running(config.userconfigdict['ACTIVITY_PATH'], printit=False):
            open_app(config.userconfigdict['ACTIVITY_PATH'])
            logging.warn({"zh_CN": "游戏未在前台，尝试打开游戏", "en_US":"The game is not in the foreground, try to open the game"})
            sleep(2)
            screenshot()
            return
        # 大更新
        if match(popup_pic(PopupName.POPUP_UPDATE_APP), threshold=0.8):
            if config.userconfigdict["BIG_UPDATE"]:
                GameUpdate().run()
                raise EmulatorBlockError(istr({
                    CN: "游戏进行了包体更新，触发了大更新流程，开始重新运行任务",
                    EN: "The game has performed a package update, triggering the big update process, starting to rerun the task"
                }))
            else:
                raise Exception(istr({
                    CN: "检测到新版本，未开启游戏包体更新，请手动更新",
                    EN: "New version detected, auto update is not enabled, please update manually"
                }))
            return
        if self._check_CN_word_in_JP_server():
            return
        if match(button_pic(ButtonName.BUTTON_CONFIRMB)):
            # 点掉确认按钮
            click(button_pic(ButtonName.BUTTON_CONFIRMB))
            return
        if self.close_agreement_popup():
            # 同意协议
            return
        if match(button_pic(ButtonName.BUTTON_QUIT_LAST)):
            # 点掉放弃上次战斗进度按钮
            click(button_pic(ButtonName.BUTTON_QUIT_LAST))
            return
        if ocr_area((622, 380), (660, 404), ocr_lang=OCR_LANG.ZHS)[0].strip()=="登录" and is_server_type_in_group(config, MultiServerType.CNGroup):
            # 点掉B站登录按钮
            # 防止点到上方横幅右侧切换账号按钮，这里睡4s等待横幅消失
            click((int((622+660)/2), int((380+404)/2)), sleeptime=4)
            return
        if self.has_bili_login_banner() and is_server_type_in_group(config, MultiServerType.CNBiliSingle):
            # 如果出现B站登录横幅，睡2s等待横幅消失
            logging.info(istr({
                CN: "等待B站登录横幅消失",
                EN: "Waiting for the Bilibili login banner to disappear"
            }))
            sleep(2)
            return
        if self.close_network_error_popup():
            return
        if ocr_area([36, 626], [94, 652], ocr_lang = OCR_LANG.ZHS)[0].strip() == "菜单" or ocr_area([36, 626], [94, 652])[0].strip().lower() == "menu":
            # 检测游戏加载前左下角的菜单字样
            self.meet_login_page = True
            # 执行用户定义的登录界面执行流程
            if config.userconfigdict["USE_OBJ_FLOW_WHEN_LOGIN"]:
                action_flow_on_login = config.userconfigdict.get("OBJ_FLOW_WHEN_LOGIN")
                if action_flow_on_login:
                    action_flow_on_login = FlowActionGroup().load_from_dict(action_flow_on_login)
                    record_start_time = time.time()
                    action_flow_on_login.run_flow()
                    record_end_time = time.time()
                    # 减免执行此action_flow_on_login流程所用时间
                    self.task_start_time += (record_end_time - record_start_time)
            # 第一次点击让游戏开始加载
            click((1250, 40))
            logging.info(istr({
                CN: "点击空白处让游戏加载",
                EN: "Click on a blank area to let the game load"
            }))
            return
        if self.close_activity_event_popup():
            # 识别活动整屏的逻辑放到登录界面的判断之后
            # 该方法可能会点击左下角的 “不再显示”勾选框，或者点击右上角的关闭按钮
            # 为了避免点到登录界面的左下角“更换账号”按钮，需要在登录界面之后再判断活动弹窗
            return
        if any([click_word in ocr_area([300, 251], [900, 325])[0].strip().lower() for click_word in self.click_keywords]):
            # 识别到一些关键字弹窗后点击空白处关闭这个弹窗
            click((1250, 40))
            logging.info(istr({
                CN: "关闭无用弹窗",
                EN: "Close useless popup"
            }))
            return
        
        if self.meet_login_page:
            logging.info(istr({
                CN: "点击空白处",
                EN: "Click blank point"
            }))
            click((1250, 40))
            return
        this_screenshot_center = cv_data[height//3:height*2//3, width//3:width*2//3]
        if self.last_screenshot_center is not None:
            # 如果这次中心区域和上次一样，说明画面没有变化，可能卡住了，点击空白处
            similar = 1 - np.sum(np.abs(this_screenshot_center - self.last_screenshot_center)) / np.sum(this_screenshot_center)
            if similar > 0.99:
                logging.info(istr({
                    CN: "画面长时间无变化，尝试点击空白处",
                    EN: "The screen has not changed for a long time, try to click on a blank area"
                }))
                click((1250, 40))
            return

        #------
        # 初始化/更新中心区域
        self.last_screenshot_center = this_screenshot_center
                
     
    def on_run(self) -> None:
        self.task_start_time = time.time()
        self.last_seen_bar_change_time = time.time()
        self.last_seen_bar_percent = 0
        # 循环进行条件判断点击操作
        self.run_until(self.try_jump_useless_pages, 
                      lambda: match(popup_pic(PopupName.POPUP_LOGIN_FORM)) or match(popup_pic(PopupName.POPUP_LOGIN_FORM_STEAM)) or Page.is_page(PageName.PAGE_HOME), 
                      times = 200,
                      sleeptime = self.sleep_between_detect)
        logging.info(istr({
            CN: "等待5s可能的延迟活动弹窗……",
            EN: "Waiting for possible delayed event pop-ups 5s..."
        }))
        sleep(3)
        # 额外的运行次数，用于关闭进入游戏后弹出的活动窗口
        self.run_until(self.try_jump_useless_pages, 
                      lambda: False, 
                      times = self.extra_run_times)

     
    def post_condition(self) -> bool:
        return (match(popup_pic(PopupName.POPUP_LOGIN_FORM)) or match(popup_pic(PopupName.POPUP_LOGIN_FORM_STEAM)) or Page.is_page(PageName.PAGE_HOME))
