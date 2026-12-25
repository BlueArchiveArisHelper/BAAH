from nicegui import ui, run
from .modern_ui import form_row
from modules.utils import connect_to_device, get_now_running_app,  get_now_running_app_entrance_activity, screen_shot_to_global, screencut_tool

def screencut_button(inconfig, resultdict, resultkey, input_text=None, button_text=None, save_folder_path = None, post_process = None):
    """
    截图，截图文件名，截图按钮

    post_process: lambda函数，截图后对截图文件进行处理,输入是图片MatLike数据，需要返回处理后的MatLike数据
    """
    if input_text is None:
        input_text = inconfig.get_text("text_screenshot")
    if button_text is None:
        button_text = inconfig.get_text("text_screenshot")

    # 预览与路径操作统一响应式布局，不改变截图与回填流程。
    with ui.row().classes("baah-image-preview"):
        # 图片
        ui.image(resultdict[resultkey]).props('fit=contain').bind_source_from(resultdict, resultkey).style("width: 100%; height: 100%;")
    
    with form_row():
        ui.input(input_text).bind_value(resultdict, resultkey).classes("baah-w-long")
        ui.button(button_text, on_click=lambda: cut_screenshot(
            inconfig=inconfig, resultdict=resultdict, resultkey=resultkey,
            left_click=True, right_click=False, quick_return=True,
            save_folder_path=save_folder_path, post_process=post_process,
            show_notification=True,
        ))
    

cut_lock = False
async def cut_screenshot(inconfig, resultdict=None, resultkey=None, left_click=True,
                         right_click=False, quick_return=True, callback=None, *,
                         show_notification=False, **kwargs):
    """
    截取截图的一部分，返回截图文件名

    show_notification: 启动截图工具时，在页面顶部显示 8 秒操作提示。

    kwargs:
    
    - quick_return_full: 快速返回是否返回完整json信息
    
    - save_cut_img: 截图操作后是否保存img图像

    - post_process: lambda函数，截图后对截图文件进行处理,输入是图片MatLike数据，需要返回处理后的MatLike数据
    """
    
    global cut_lock
    if cut_lock:
        print("Multiple cut_screenshot is not allowed")
        return
    cut_lock = True
    result = None
    try:
        connect_to_device(use_config=inconfig)
        screen_shot_to_global(use_config=inconfig, output_png=True)
        screenshotname = inconfig.userconfigdict['SCREENSHOT_NAME']
        if show_notification:
            ui.notification(
                inconfig.get_text('notice_screencut_drag'), position='top', type='info',
                timeout=6, classes='no-pointer-events',
            )
        result = await run.io_bound(
            screencut_tool,
            left_click=left_click,
            right_click=right_click,
            img_path=screenshotname,
            quick_return=quick_return,
            **kwargs
        )
        if resultdict is not None and resultkey is not None:
            resultdict[resultkey] = result
    except Exception as e:
        print(e)
    finally:
        cut_lock = False
    if callback:
        callback(result)
    return result

async def test_screencut(use_config):
    await cut_screenshot(
        inconfig=use_config,
        left_click=True,
        right_click=True,
        quick_return=False
        )
