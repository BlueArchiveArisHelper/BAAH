 

from DATA.assets.PageName import PageName
from DATA.assets.ButtonName import ButtonName
from DATA.assets.PopupName import PopupName

from modules.AllPage.Page import Page
from modules.AllTask.Task import Task

from modules.utils import click, swipe, match, page_pic, button_pic, popup_pic, sleep, screenshot, config, _is_PC_app, _is_STEAM_app, get_correct_asset, AssetMappingKeys, ocr_area, OCR_LANG, logging, istr, CN, EN

class CloseStuEvent(Task):
    def __init__(self, name="CloseStuEvent", pre_times = 3, post_times = 3) -> None:
        super().__init__(name, pre_times, post_times)
        self.ocr_pos = get_correct_asset(config, AssetMappingKeys.LOGIN_TOGETHER_STU_EVENT_OCR)
        self.target_text = get_correct_asset(config, AssetMappingKeys.LOGIN_TOGETHER_STU_EVENT_TEXT)
        self.pre_times = 1 # pre_condition 仅判断一次


    def has_stu_together_event_popup(self):
        self.ocr_together_stu_event_popup = ocr_area(
            self.ocr_pos[0],self.ocr_pos[1],ocr_lang=OCR_LANG.EN
        )
        return self.ocr_together_stu_event_popup[0].strip().upper() == self.target_text.upper()
    
    def pre_condition(self) -> bool:
        if self.has_stu_together_event_popup():
            return True
        return False
    
     
    def on_run(self) -> None:
        # 点掉同行实习按钮
        result = self.run_until(
            lambda: click([
                        (self.ocr_pos[0][0] + self.ocr_pos[1][0])//2 , 
                        (self.ocr_pos[0][1] + self.ocr_pos[1][1])//2 
                    ]),
            lambda: not self.has_stu_together_event_popup(),
            times=3
        )
        if not result:
            logging.warn(istr({
                CN: f"无法关闭同行实习弹窗",
                EN: f"Can not close event popup (Together)"
            }))
        

     
    def post_condition(self) -> bool:
        return self.back_to_home()