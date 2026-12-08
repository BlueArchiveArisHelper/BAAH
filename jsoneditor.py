# 将当前脚本所在目录添加到模块搜索路径
import sys
import os
import shutil
import traceback
# 代码运行这里是项目主目录，打包exe后这里是 _internal 目录
current_dir = os.path.dirname(os.path.realpath(__file__))
sys.path.append(current_dir)
# 代码运行这里是项目主目录，打包exe后这里是项目主目录目录
project_dir = current_dir.replace("_internal", "")
print(f"Current working directory: {current_dir}")
print(f"Project directory: {project_dir}")
try:
    # 将当前工作目录切换到脚本所在目录，确保相对路径正确
    if sys.argv and sys.argv[0] and not os.path.isabs(sys.argv[0]):
        # 由于pywebview 重新解析相对入口 sys.argv[0]，得到错误的 ...\python\BAAH\python\BAAH
        # 所以这里将 sys.argv[0] 转换为绝对路径
        sys.argv[0] = os.path.abspath(sys.argv[0])
    os.chdir(project_dir)
    print(f"Changed working directory to: {os.getcwd()}")
except:
    traceback.print_exc()
    print("Failed to change working directory to script directory.")
# config logging before all imports
from modules.utils.log_utils import logging
from main import run_baah_script


def main():
    # Use freeze_support to avoid running GUI again: https://blog.csdn.net/fly_leopard/article/details/121610641
    import multiprocessing
    if sys.platform.startswith('win'):
        multiprocessing.freeze_support()
    if multiprocessing.current_process().name == 'MainProcess':
        from gui.refactor_pages import home_page, show_json_panel # 载入路由
        from gui.components.exec_arg_parse import parse_args
        from modules.configs.MyConfig import MyConfigger
        from nicegui import ui, app
        
        print("GUI is running...")
        args = parse_args()
        if (args.config is not None and args.config.endswith(".json")):
            run_baah_script(args.config)
        else:
            ui.run(title=f"BAAH{MyConfigger.NOWVERSION}", favicon="DATA/icons/kei.ico", language="zh-cn", reload=False, host=args.host, port=args.port, show=args.show, storage_secret="32737")
        # 清理TMP
        if os.path.exists(os.path.join(current_dir, "DATA", "tmp")):
            shutil.rmtree(os.path.join(current_dir, "DATA", "tmp"))




if __name__ in {"__main__", "__mp_main__"}:
    # 检查是否有BAAH_GUI.exe 文件，删除
    # 这边current_dir要去掉_internal
    exe_path = os.path.join(project_dir, "BAAH_GUI.exe")
    print(f"Detect GUI.exe as {exe_path} : {os.path.exists(exe_path)}")
    if os.path.exists(exe_path):
        try:
            os.remove(exe_path)
            logging.info("Removed existing BAAH_GUI.exe file.")
        except Exception as e:
            logging.error(f"Failed to remove BAAH_GUI.exe: {e}")

    main()
