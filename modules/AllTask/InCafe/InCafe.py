from DATA.assets.PageName import PageName
from DATA.assets.ButtonName import ButtonName

from modules.AllPage.Page import Page
from modules.AllTask.InCafe.InviteStudent import InviteStudent
from modules.AllTask.Task import Task
from modules.utils.log_utils import logging
from modules.utils import (click, match, button_pic, config, istr, CN, EN,
                           get_screenshot_cv_data, MultiServerType)

# =====

from .CollectPower import CollectPower
from .TouchHead import TouchHead
from .BuyTicket import BuyTicket
from .InviteDialog import current_room


class InCafe(Task):
    def __init__(self, name="InCafe", pre_times = 3, post_times = 3) -> None:
        super().__init__(name, pre_times, post_times)
        self.status = self.STATUS_ERROR
        self.collect = config.userconfigdict["CAFE_COLLECT"]
        self.touch = config.userconfigdict["CAFE_TOUCH"]
        self.japanese = config.userconfigdict.get("SERVER_TYPE") in MultiServerType.JapanGroup
        self.both_rooms_touched = False

    def pre_condition(self) -> bool:
        return self.back_to_home()
    
    def invite_and_touch(self, seq, paid=False):
        if not seq:
            return True
        invitation = InviteStudent(seq - 1, buy_ticket_used=paid,
                                   both_rooms_touched=self.both_rooms_touched)
        invitation.run()
        if invitation.status != Task.STATUS_SUCCESS:
            logging.warn(istr({CN: "邀请学生失败，跳过补摸", EN: "Invite failed, skipping extra pat"}))
            return Page.is_page(PageName.PAGE_CAFE)
        return self.touch_students(epochs=1)

    @staticmethod
    def touch_students(epochs=3):
        touch = TouchHead(try_touch_epoch=epochs)
        touch.run()
        return touch.status == Task.STATUS_SUCCESS

    def invite_in_room(self, room):
        """每次成功邀请后立即补摸，避免下一张券替换刚到场的学生。"""
        cfg = config.userconfigdict
        if not self.invite_and_touch(cfg[f"CAFE{room}_INVITE_SEQ"]):
            return False
        if not cfg[f"CAFE{room}_BUY_INVITE_TICKET"]:
            return True
        buy_ticket = BuyTicket()
        buy_ticket.run()
        if buy_ticket.status != Task.STATUS_SUCCESS:
            logging.warn(istr({CN: "购买邀请券失败，尝试直接使用",
                               EN: "Purchase failed, trying an existing ticket"}))
        return self.invite_and_touch(cfg[f"CAFE{room}_BUY_INVITE_SEQ"], paid=True)

    def switch_room(self, room):
        # 两馆切换按钮位置相同，文字只差店号，普通匹配阈值可能同时命中。
        # 对比进入时的匹配度，未确认切换成功前不使用目标馆的邀请券。
        def arrived():
            if not Page.is_page(PageName.PAGE_CAFE) or self.has_popup():
                return False
            if self.japanese:
                return current_room(get_screenshot_cv_data()) == room
            found, (x, y), score = match(button_pic(ButtonName.BUTTON_CAFE_SET_ROOM),
                                        threshold=0.6, returnpos=True)
            if not found or abs(x - self.switch_pos[0]) > 12 or abs(y - self.switch_pos[1]) > 5:
                return False
            in_first = score >= self.first_score - 0.01
            return in_first if room == 1 else not in_first

        logging.info(istr({CN: f"切换到咖啡馆 {room}", EN: f"Switching to cafe {room}"}))
        click(self.switch_pos, sleeptime=1)
        click((247, 165))
        if not self.run_until(self.clear_popup, arrived):
            logging.warn(istr({CN: "无法确认切换结果，停止咖啡馆任务",
                               EN: "Cannot verify cafe switch, stopping cafe task"}))
            return False
        return True

    def visit_rooms(self):
        # 换装可能替换本馆学生，跨馆邀请可能带走另一馆的学生。
        # 在第一次邀请前摸完两馆，同一次运行中每馆只做一次完整摸头。
        self.both_rooms_touched = False
        if self.japanese:
            self.clear_popup()
            screen = get_screenshot_cv_data()
            if screen is None or self.has_popup():
                return False
            initial = current_room(screen)
            self.switch_pos = (140, 104)
            if initial == 2 and not self.switch_room(1):
                return False
            if initial is None and match(button_pic(ButtonName.BUTTON_CAFE_SET_ROOM), threshold=0.7):
                logging.warn(istr({CN: "无法确认当前店号，停止邀请",
                                   EN: "Cannot verify cafe number, stopping invitations"}))
                self.touch_students()
                return False
        if not self.touch_students():
            return False
        self.clear_popup()
        if self.japanese:
            has_second = initial is not None
        else:
            has_second, self.switch_pos, self.first_score = match(
                button_pic(ButtonName.BUTTON_CAFE_SET_ROOM), returnpos=True)
        cfg = config.userconfigdict
        invite_first = (cfg["CAFE1_INVITE_SEQ"] or cfg["CAFE1_BUY_INVITE_TICKET"])
        invite_second = (cfg["CAFE2_INVITE_SEQ"] or cfg["CAFE2_BUY_INVITE_TICKET"])
        defer_first = has_second and cfg["CAFE_TOUCH_BEFORE_INVITE"]
        if invite_first and not defer_first and not self.invite_in_room(1):
            return False
        if not has_second:
            return True
        if not self.switch_room(2) or not self.touch_students():
            return False
        self.both_rooms_touched = True
        if invite_first and defer_first:
            if not self.switch_room(1) or not self.invite_in_room(1):
                return False
            if invite_second and not self.switch_room(2):
                return False
        return not invite_second or self.invite_in_room(2)

    def on_run(self) -> None:
        # 进入咖啡厅
        if not self.run_until(
            lambda: click((116, 687)) and click(Page.MAGICPOINT, sleeptime=1.5),
            lambda: Page.is_page(PageName.PAGE_CAFE),
        ):
            return
        self.clear_popup()
        # 可能进入编辑模式，右上退出编辑模式
        click((1171, 95))
        if self.collect:
            CollectPower().run()
        if not self.touch or self.visit_rooms():
            self.status = self.STATUS_SUCCESS

    def post_condition(self) -> bool:
        return self.back_to_home()
