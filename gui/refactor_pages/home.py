import subprocess
import os
from ..components.modern_ui import apply_theme, page_shell, surface, form_row, confirm_delete
from ..components.background_settings import apply_background

from ..components.json_file_docker import get_json_list, add_new_config, copy_and_rename_config

from nicegui import ui, app, run

from ..components.check_update import only_check_version
from ..components.exec_arg_parse import check_token_dialog
from ..components.send_quick_refer_to_desktop import send_quick_call_to_desktop,fake_delete_config
from ..components.web_dark_mode import apply_dark_mode, change_dark_mode
from ..components.check_update import valid_mirror_pawd
from modules.utils.data_utils import encrypt_data, decrypt_data
from modules.utils import _get_edition
from ..define import gui_shared_config


def select_language(value):
    gui_shared_config.softwareconfigdict["LANGUAGE"] = value
    gui_shared_config.save_software_config()
    if value == "zh_CN":
        ui.notify("语言已切换为中文，重启生效")
    elif value == "en_US":
        ui.notify("Language has been changed, restart to take effect")
    else:
        ui.notify("言語が切り替わりました。再起動して有効になります。")


# 网址
web_url = {
        "github": "https://github.com/sanmusen214/BAAH",
        "bilibili":"https://space.bilibili.com/7331920"
    }

edition = _get_edition()

@ui.refreshable
def render_json_list():
    if check_token_dialog(render_json_list):
        # 首页共用自适应布局：配置优先，辅助信息在窄屏自动下移。
        with ui.element('div').classes('baah-home-grid'):
            with surface('baah-home-info'):
                with ui.column().classes("w-full gap-4"):
                    ui.label(f"Blue Archive Aris Helper {gui_shared_config.NOWVERSION}").classes('baah-brand-name')
                    
                    # 版本信息
                    ui.label(edition).classes('baah-muted')
                    
                    # 项目链接
                    with ui.row():
                        # 语言切换
                        ui.toggle({"zh_CN":"中文", "en_US":"English", "jp_JP":"日本語"}, value=gui_shared_config.softwareconfigdict["LANGUAGE"], on_change=lambda e:select_language(e.value)).bind_value_from(gui_shared_config.softwareconfigdict, "LANGUAGE").classes('baah-segmented')
                    
                    with ui.row():
                        # 暗色模式切换
                        ui.toggle({"light": gui_shared_config.get_text("text_light"), "dark": gui_shared_config.get_text("text_dark"), "system": gui_shared_config.get_text("text_system")}, value=gui_shared_config.softwareconfigdict.get("DARK_MODE", "system"), on_change=lambda e: change_dark_mode(e.value, gui_shared_config)).bind_value_from(gui_shared_config.softwareconfigdict, "DARK_MODE").classes('baah-segmented')

                    # 如何使用
                    with ui.row().style("display: flex; justify-content: space-between; align-items: center;"):
                        ui.link(gui_shared_config.get_text("notice_QA"), "https://baah.sanmusen.top/", new_tab=True).style("font-size: large;")

                    # 重要设置提醒
                    # ui.label(gui_shared_config.get_text("BAAH_attention")).style('font-size: x-large')




                    #=================更新区域=================
                    # 显示更新信息
                    release_area = surface('baah-release')
                    async def show_release():
                        resultVI = await run.io_bound(only_check_version)
                        optimized_update_body_text = resultVI.update_body_text.strip("\n\r ") if resultVI.update_body_text else ""
                        with release_area:
                            # `msg` already reads "New version: ...", so the heading is followed by the bare version instead
                            title = f'{gui_shared_config.get_text("gui_new_update")} v{resultVI.version_str}' if resultVI.has_new_version else resultVI.msg
                            ui.markdown(f"## {title}").style('color: var(--q-negative)' if resultVI.has_new_version else '')
                            ui.html(f'<div style="white-space: pre-line;font-size: 14px;line-height: 1.8">{optimized_update_body_text}</div>', sanitize=False)
                            if resultVI.has_new_version:
                                render_update_operation_buttons.refresh(True)

                    # 更新按钮，随update_release_info["has_new_version"] 动态显示
                    @ui.refreshable
                    def render_update_operation_buttons(has_new_version = False):
                        if has_new_version:
                            if edition == "windows-pyinstaller":
                                # 一键更新按钮(Pyinstaller)
                                ui.button(gui_shared_config.get_text("button_update_advance"), on_click=update_advance_pyinstaller, color="green")
                            elif edition == "linux-container":
                                # 一键更新按钮(Container)
                                ui.button(gui_shared_config.get_text("button_update_advance"), on_click=update_advance_container, color="green")
                        # 容器运行的话，显示是否自动更新checkbox
                        if edition == "linux-container":
                            with surface('baah-release'):
                                ui.checkbox(
                                    gui_shared_config.get_text("container_auto_update"),
                                    value=os.path.exists('.enable_auto_update'),
                                    on_change=handle_auto_update_change
                                )
                    render_update_operation_buttons()
                    # TODO: 改成服务器启动时检查更新
                    ui.timer(0.5, show_release, once=True)
                    
                    # Container: 容器启动时更新
                    def handle_auto_update_change(e):
                        if e.value:
                            with open('.enable_auto_update', 'w') as f:
                                f.write('')
                        else:
                            if os.path.exists('.enable_auto_update'):
                                os.remove('.enable_auto_update')
                    
                    # 一键更新，唤起更新程序，结束gui进程
                    def update_advance_pyinstaller():
                        try:
                            subprocess.Popen(["BAAH_UPDATE.exe"], creationflags=subprocess.CREATE_NEW_CONSOLE, close_fds=True)
                            # app.shutdown()
                        except Exception as e:
                            ui.notify(f"Failed to start BAAH_UPDATE.exe: {e}", type="warning")
                    
                    def update_advance_container():
                        try:
                            ui.notify("Start update, you can check the log in the container log")
                            subprocess.run(["git","pull"])
                            subprocess.run(["python3","requireforyou.py","--core"])
                            subprocess.run(["uv","pip","install","-r","requireforyou.txt","--system"])
                            ui.notify("Update finished, please restart the container")
                        except Exception as e:
                            ui.notify(f"Failed to update: {e}", type="warning")

                    def save_and_check_mirrorkey():
                        gui_shared_config.save_software_config()
                        k=decrypt_data(gui_shared_config.softwareconfigdict[ "SEC_KEY_M"], gui_shared_config.softwareconfigdict["ENCRYPT_KEY"])
                        valid_mirror_pawd(k)
                        
                    if edition == "windows-pyinstaller":
                        # Mirror 密钥复用可换行表单行，避免源码目录含 EXE 时固定宽度输入框撑破侧栏。
                        with form_row():
                            ui.input(gui_shared_config.get_text("mirror_desc"), password=True, placeholder="Mirror Key", password_toggle_button=True
                                    ).bind_value(gui_shared_config.softwareconfigdict, "SEC_KEY_M", 
                                                forward=lambda val: encrypt_data(val, gui_shared_config.softwareconfigdict["ENCRYPT_KEY"]),
                                                backward=lambda val: decrypt_data(val, gui_shared_config.softwareconfigdict["ENCRYPT_KEY"])
                                ).style("width: 450px")
                            ui.link(text="Mirror", target = "https://mirrorchyan.com/zh/get-start", new_tab=True)
                            ui.button(gui_shared_config.get_text("CHECK_MIRROR_KEY"), on_click=save_and_check_mirrorkey)
                            

            with surface('baah-home-configs'):
                with ui.column().classes("w-full gap-4"):
                    # ============配置文件区域===========
                    ui.label(gui_shared_config.get_text("config_file")).classes("baah-home-title")

                    # 基本介绍
                    with ui.row():
                        ui.label(gui_shared_config.get_text("BAAH_desc"))

                    # 复制操作的相关参数：被复制的文件名，新文件名
                    copy_related_params = {"old_name":"", "new_name":""}
                    with ui.dialog() as dialog, ui.card():
                        ui.input(gui_shared_config.get_text("config_copy_from")).bind_value_from(copy_related_params, "old_name").set_enabled(False)
                        ui.input(gui_shared_config.get_text("config_new_name")).bind_value_to(copy_related_params, "new_name")
                        with ui.row():
                            ui.button(gui_shared_config.get_text("button_cancel"), color=None, on_click=dialog.close).props("flat")
                            ui.button(gui_shared_config.get_text("button_copy"), on_click=lambda e:[copy_and_rename_config(copy_related_params["old_name"], copy_related_params["new_name"]), dialog.close()])
                            

                    # 配置文件名 卡片
                    with ui.column().classes("baah-config-list"):
                        for config_name in get_json_list():
                            with surface("baah-config-card"):
                                # config名
                                with ui.link(target = f"/panel/{config_name}").classes("baah-config-link"):
                                    with ui.card().props('flat bordered'):
                                        ui.label(config_name).style("font-size: large;")
                                # 复制按钮
                                ui.button(gui_shared_config.get_text("button_copy"), on_click=lambda e, c=config_name:[copy_related_params.update({"old_name":c, "new_name":""}), dialog.open()])
                                # 快捷方式按钮
                                ui.button(gui_shared_config.get_text("button_link_to_desktop"), on_click=lambda e, c=config_name:send_quick_call_to_desktop(c) and ui.notify(gui_shared_config.get_text("notice_success")))
                                # 删除按钮
                                ui.button(gui_shared_config.get_text("button_delete"), on_click=lambda e, c=config_name: confirm_delete(gui_shared_config, lambda: fake_delete_config(c), "confirm_delete_config", "confirm_delete_config_body", name=c), color="red").props("outline")

                    # 添加配置
                    user_config_name = {"val":""}
                    with form_row():
                        ui.input(gui_shared_config.get_text("name")).bind_value(user_config_name, "val")
                        ui.button(gui_shared_config.get_text("button_add"), on_click=lambda: add_new_config(user_config_name["val"]))


@ui.page("/")
async def home_page():
    # 系统主题会等待浏览器连接，必须先注册头部样式，避免初始页面发送后 CSS 脚本不执行。
    apply_theme()
    apply_background(gui_shared_config)
    await apply_dark_mode(gui_shared_config)
    with page_shell(home=True):
        render_json_list()
