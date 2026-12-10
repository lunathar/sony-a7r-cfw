# 自定义间隔拍摄源码评审与构建范围

评审基点为 Ueky2000 / sony-a7r-cfw 的 v3.36，提交为 `b9accacaa93f2b7db6e6323d258ae663ffbc5b76`。沿用上游对源码和脚本的 MIT 许可及版权声明。 [上游 v3.36](https://github.com/Ueky2000/sony-a7r-cfw/releases/tag/v3.36)

## 评审内容

- `src/interval_engine.c` 包含 19 档定时曝光、首张倒计时和两种计时方式。原来保存的十个间隔值和六个首张延迟值在新字段未编辑时读回。
- `src/menu_spec.py` 和 `src/patch_caution.py` 定义原生菜单、拨轮可选值及设置存储映射。
- `src/patch_exposure_record.py` 收录 3.42 的曝光记录修正，输入须为匹配其 SHA-256 的既有 AV 程序。它尚未接入上游的一键构建入口。
- `docs/custom-interval-verification.json` 记录离线时序、审计和已观察到的实机验证范围。
- [刷机准备与回滚](custom-interval-recovery.md) 记录经过验证的升级路径和两种恢复目标。

## 构建前需补齐的工作

上游 README 有 Sony 3.20 的取包和解包说明，以及 Python、Zig 和 fwtool.py 的放置步骤。实机验证用的本地 3.44 包经过三个阶段。先从上游制成 3.40 的 M 档 19 档版，再生成含曝光记录修正的 3.42，然后重建 Linux 分区，加入自定义间隔菜单和引擎。回滚测试包 3.45 使用已知可开机的 3.42 载荷。GitHub 源码标签使用独立的功能名称。 [上游构建说明](https://github.com/Ueky2000/sony-a7r-cfw#从源码复现构建仿真与审计)

发布能够供他人本地构建的版本前，需要把上述阶段串到同一个入口，固定工具版本，按分区验证中间产物和最终包，并复跑资源和时序测试。3.44 打包还依赖 UXC 文本表容量处理，以及对重复图像数据的无损合并，以保持文件系统布局。直接运行上游 v3.36 原有构建命令不会生成已审计的 3.44。
