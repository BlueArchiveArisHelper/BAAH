from modules.utils.log_utils import logging

from DATA.assets.PageName import PageName
from DATA.assets.ButtonName import ButtonName
from DATA.assets.PopupName import PopupName

from modules.AllPage.Page import Page
from modules.AllTask.Task import Task
from modules.AllTask.SubTask.ScrollSelect import ScrollSelect

from modules.utils import (click, match, button_pic, popup_pic, config, istr, CN, EN,
                           get_screenshot_cv_data, MultiServerType)
from .InviteDialog import (InviteKind, invitation_cooling_down, invitation_kind,
                           invite_row_ready, row_center)


def invite_list_open():
    """国服另有一套标题，日服没有该模板。"""
    return match(popup_pic(PopupName.POPUP_MOMOTALK)) or (
        config.userconfigdict.get("SERVER_TYPE") in MultiServerType.CNGroup
        and match(popup_pic(PopupName.POPUP_MOMOTALK_FANHEXIE))
    )


class InviteStudent(Task):
    """
    stuind 从0开始，邀请的学生的下标
    """

    def __init__(self, stuind, buy_ticket_used=False, name="InviteStudent", *,
                 both_rooms_touched=False) -> None:
        super().__init__(name)
        self.stuind = abs(stuind)
        # 初始status为失败，只有成功邀请后才改为成功
        self.status = self.STATUS_ERROR
        self.buy_ticket_used = buy_ticket_used
        self.both_rooms_touched = both_rooms_touched

        if buy_ticket_used:
            # 买的邀请卷的按钮
            self.invite_button_pos = (743, 656)
        else:
            self.invite_button_pos = (850, 652)
        # 花钱购买了票卷的邀请的话，邀请弹窗确认按钮是黄色
        if self.buy_ticket_used:
            self.confirm_invite_button_pic = ButtonName.BUTTON_CONFIRMY
        else:
            self.confirm_invite_button_pic = ButtonName.BUTTON_CONFIRMB

    def pre_condition(self) -> bool:
        return Page.is_page(PageName.PAGE_CAFE)

    def japanese_confirmation(self):
        # 只接受本次券种的 OK 和左侧取消按钮。其他通知、购票或单按钮弹窗不确认。
        found, (x, y), _ = match(button_pic(self.confirm_invite_button_pic), returnpos=True)
        if not found or not (730 <= x <= 800 and 470 <= y <= 545):
            return None
        cancel, (cx, cy), _ = match(button_pic(ButtonName.BUTTON_CANCEL), returnpos=True)
        if not cancel or not (475 <= cx <= 545 and abs(cy - y) < 12):
            return None
        if self.has_cost_popup(notice=False):
            return None
        kind = invitation_kind(get_screenshot_cv_data())
        return (kind, (x, y)) if kind else None

    def invite_japanese(self):
        if not self.buy_ticket_used and invitation_cooling_down(get_screenshot_cv_data()):
            logging.info(istr({CN: "普通邀请券冷却中", EN: "Regular ticket on cooldown"}))
            return
        if self.has_popup() or not click(self.invite_button_pos):
            return
        if not self.run_until(lambda: None, invite_list_open, times=4):
            return
        self.scroll_right_up(scrollx=687)
        if not self.run_until(lambda: None, lambda: invite_list_open() and
                              invite_row_ready(get_screenshot_cv_data(), self.stuind), times=3):
            logging.warn(istr({CN: "未找到指定行的招待按钮，不顺延",
                               EN: "Invite row unavailable, keeping the selected position"}))
            return
        if not click(row_center(self.stuind)):
            return
        # 等待动画完成，仅对识别通过的弹窗点一次。跨馆换装是单独的一种布局。
        confirmation = None

        def ready():
            nonlocal confirmation
            confirmation = self.japanese_confirmation()
            return bool(confirmation)

        if not self.run_until(lambda: None, ready, times=4):
            logging.warn(istr({CN: "未识别到对应邀请确认框，停止邀请",
                               EN: "Unrecognized invitation, stopping"}))
            return
        kind, pos = confirmation
        logging.info(istr({CN: f"第{self.stuind + 1}位学生：{kind.value}",
                           EN: f"Student #{self.stuind + 1}: {kind.name}"}))
        if kind in (InviteKind.TRANSFER, InviteKind.TRANSFER_CHANGE) and not self.both_rooms_touched:
            logging.warn(istr({CN: "未完成两馆摸头，取消跨馆邀请",
                               EN: "Skipping transfer until both cafes have been visited"}))
            return
        if click(pos) and self.run_until(
                lambda: None, lambda: Page.is_page(PageName.PAGE_CAFE)
                and not self.has_popup() and not invite_list_open()):
            self.status = self.STATUS_SUCCESS

    def on_run(self) -> None:
        if (config.userconfigdict.get("SERVER_TYPE") in MultiServerType.JapanGroup
                and config.userconfigdict["CAFE_TOUCH_BEFORE_INVITE"]):
            self.invite_japanese()
            return
        while(1):
            # 打开邀请界面
            open_momo = self.run_until(
                lambda: click(self.invite_button_pos),
                invite_list_open,
                times=3
            )
            if not open_momo:
                logging.error({"zh_CN": "咖啡馆邀请界面打开失败, 跳出邀请任务",
                            "en_US": "Failed to open the cafe invite interface, jump out of the invitation task"})
                return
            # 打开确认弹窗
            # 默认邀请第一个学生，一页有5个学生
            logging.info(istr({
                CN: f"邀请下标第{self.stuind}个学生",
                EN: f"Invite the index {self.stuind}th student"
            }))
            # 邀请 直到出现确认按钮
            select_stu = ScrollSelect(abs(self.stuind), 186, 264, 576, clickx = 787, hasexpectimage=lambda: match(button_pic(self.confirm_invite_button_pic)))
            select_stu.run()
            if not select_stu.hasexpectimage():
                logging.error(istr({
                    CN: "邀请学生界面无法点击到确认按钮，退出邀请任务",
                    EN: "The invitation student interface cannot click the confirm button, quit the invitation task"
                }))
                return
            # 换装和跨馆也会出现非“通知”弹窗。两馆先摸头时始终使用原序号。
            if (not config.userconfigdict["CAFE_TOUCH_BEFORE_INVITE"]
                    and config.userconfigdict["CAFE_INVITE_SAME_NAME_DELAY"]):
                # 需要考虑是否有同名学生 也就是弹窗是否是通知弹窗
                if not match(popup_pic(PopupName.POPUP_NOTICE)):
                    # 不是通知弹窗，发生同名，需要将邀请下标顺延
                    if config.userconfigdict["CAFE_INVITE_SAME_NAME_DELAY_REVERSE"]:
                        # 逆向顺延
                        self.stuind -= 1
                    else:
                        # 顺序顺延
                        self.stuind += 1
                    if self.stuind < 0 or self.stuind >= 5:
                        logging.warn(istr({CN: "顺延超出邀请范围", EN: "No more invite positions"}))
                        return
                    logging.warn(istr({
                        # 打印下标
                        CN: f"邀请的学生已经在咖啡馆中, 邀请下标顺延: {self.stuind}",
                        EN: f"The invited student is already in the cafe, invite index number update: {self.stuind}"
                    }))
                    self.clear_popup()
                    # 从头邀请
                    continue
            # 其他情况退出while循环
            break
        # 跨馆和换装可能需要连续确认，超时不报告邀请成功。
        confirm = button_pic(self.confirm_invite_button_pic)
        if click(confirm) and self.run_until(lambda: click(confirm), lambda: not match(confirm)):
            self.status = self.STATUS_SUCCESS

    def post_condition(self) -> bool:
        self.clear_popup()
        return Page.is_page(PageName.PAGE_CAFE)
