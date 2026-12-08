[ :tada: 全新的项目官网上线啦 | Project website is deployed :tada: ](https://baah.sanmusen.top/)

English version dev readme is at the last half part of this document.

# 项目架构，开发理念 与 PR 须知

感谢您对 BAAH 项目的关注，此文档说明了 BAAH 的核心开发理念和 PR 须知。

## 项目架构介绍

您可以借助 Agent 了解该项目的命名范式，框架结构和详细实施条例，这里我只做简单介绍。

BAAH 核心设计理念是**单次运行，完成设定的任务列表**。GUI 变更 json 配置文件，BAAH 核心解析并执行 json 配置文件。

- GUI 由 refactor_pages/ 进行页面路由，然后各项配置文件的变更被按类型/任务域划分到 pages/ 下各个配置页，components/ 承载可复用的 UI 组件。
- BAAH核心 由 `MyConfig.py` 进行配置文件解析，由 `myAllTask.py` 进行任务解析和实例化，各项任务划分到 AllTask/ 下作为各个子文件夹独立。utils/ 承载可复用的逻辑。
- BAAH.py 为功能核心入口。

## 核心开发理念

虽然我的另一些项目完全由 Agent 驱动，但是对于 BAAH 项目，**目前 BAAH 的核心代码 (modules/ 文件夹) 都是我进行人工维护的**。BAAH 的各部分代码：

1. GUI 部分，也就是 gui/ 文件夹下的内容，包含完全由 Agent 编写的组件，以及由我编写但是由 Agent 进行样式美化的组件（样式美化的 Agent 指引文件在 [GUI美化指引文档](\docs\ai_docs\GUI_DESIGN_GUIDELINES.md) ）。
2. 更新器部分，也就是 update.py，完全由我编写。
3. BAAH 逻辑核心，modules/ 等文件夹内的内容，均由我人工修改，PR 中涉及到的变更内容我也会在 merge 后再次进行人工审核和修改。

因此，fork 此项目并让 Agent 根据您想要实现的功能进行修改或再分发是自由的（请遵循 BAAH 和使用到的各工具的开源协议）。但是，在向主仓库提交 PR 前请理解作为项目的核心维护者，我必须确保整个项目是**稳定且代码可控的**，一个冗长的人类不可读的代码会消耗过多非必要的精力，因此请阅读以下 PR 须知并评估此 PR 后再选择是否向主仓库提交您的 PR。

如果您有一个好的想法或代码实现，并希望它能够顺利通过 PR 合并到主仓库，请提前通过 Issue板块 或 QQ群聊 等交流通道与主维护者进行交流。未提前交流的 PR 也可能被通过，但也有可能被直接拒绝。


## PR 须知

[ ] 请确认：作为PR的发起者，此项PR内容不仅是我想要增加的个性化内容，而是它能够普适地帮助其他使用者以完成他们想要的功能

[ ] 请确认：作为PR的发起者，我足够了解此 PR 中的代码和功能，以及了解其在 BAAH 运作流程中所处的环节

[ ] 请确认：作为PR的发起者，BAAH逻辑核心部分的变更不是由我许愿式 Agent 编程得出的

[ ] 请确认：作为PR的发起者，我完全没看这部分文字内容，只是勾选了所有勾选框

[ ] 请确认：作为PR的发起者，我确认如果 PR 新增了新功能到BAAH，那么应封装此新功能，并只在 BAAH 运作流程中通过功能入口进行最少侵入性代码修改

---

# Project Architecture, Development Principles, and PR Guidelines

Thank you for your interest in BAAH. This document explains the project's core development principles and what to consider before submitting a pull request.

## Project Architecture

An AI coding agent can help you explore the project's naming conventions, code structure, and implementation details. Here is a brief overview.

BAAH is designed to **complete a configured list of tasks in a single run**. The GUI updates the JSON configuration files, and the BAAH core reads those files and runs the configured tasks.

- In the GUI, `refactor_pages/` handles page routing. The configuration pages in `pages/` group settings by type or task area, and `components/` contains reusable UI components.
- In the BAAH core, `MyConfig.py` parses the configuration files, and `myAllTask.py` parses and instantiates tasks. Each task has its own subdirectory in `AllTask/`, and `utils/` contains reusable logic.
- `BAAH.py` is the main entry point for running BAAH.

## Core Development Principles

Some of my other projects are built entirely by AI coding agents. For BAAH, **I currently maintain all of the core code in `modules/` by hand**. Here is how I maintain each part of the project.

1. The GUI in `gui/` includes components written entirely by agents and components I wrote and had agents restyle. The [GUI design guidelines](ai_docs/GUI_DESIGN_GUIDELINES.md) guide agents on styling.
2. I wrote the entire updater in `update.py`.
3. I edit BAAH's core logic in `modules/` and related directories by hand. After merging a PR, I personally review its changes again and make adjustments.

You are free to fork BAAH, use an agent to adapt it to your needs, and redistribute your version, as long as you follow the open-source licenses for BAAH and the tools it uses. As the lead maintainer, I need to keep the project stable and the code manageable. Before opening a pull request in the main repository, use the checklist below to decide whether your changes are a good fit.

If you have an idea or an implementation you would like merged into the main repository, discuss it with the lead maintainer first through GitHub Issues, the QQ group chat, or another communication channel. For PRs without prior discussion, I may accept it or I may reject them outright.

## Pull Request Checklist

[ ] This PR helps other users accomplish their tasks beyond addressing my own preferences.

[ ] I understand the code and functionality in this PR and know where the changes fit into BAAH's workflow.

[ ] I took an active role in implementing any changes to BAAH's core logic. If I used an agent, I gave it concrete implementation guidance.

[ ] I skipped reading this section and just checked every box no matter what it says.

[ ] If this PR adds a feature to BAAH, I have encapsulated it and kept changes to the existing workflow to the minimum needed to call the feature's entry point.
