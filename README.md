# session-tracker

> Hermes Agent 插件 — 按工作目录追踪 session，自动提示恢复上次对话。

## 效果

每次在项目目录启动新 session 时，如果之前在这里工作过，终端会弹一个提示框：

```
╭────────────────────────────────────────────────────────╮
│  📁 目录中检测到之前的 session                            │
│                                                        │
│  上一个 session ID:  20260528_143052_a1b2c3             │
│                                                        │
│  如需继续，运行：                                       │
│    hermes --resume 20260528_143052_a1b2c3               │
│                                                        │
│  或在此对话中输入 /fork-session 查看命令                 │
╰────────────────────────────────────────────────────────╯
```

复制那行命令就能恢复到上次的对话上下文。

## 工作原理

纯 plugin，**不修改 Hermes 源码**。挂载两个 plugin hook：

| Hook | 时机 | 行为 |
|------|------|------|
| `on_session_start` | 新 session 第一次对话 | 检测 `.hermes-session` → 有旧 session 则打印提示；同时写入当前 session_id |
| `on_session_finalize` | session 结束时（/quit /reset） | 把当前 session_id 写回 `.hermes-session` |

session_id 记录在项目根目录的 `.hermes-session` 隐藏文件里（纯文本一行）。排除系统目录和 AppData。

AI agent **不参与**任何文件操作——读写全部在 Hermes 进程内由 plugin 完成。

## 安装

```bash
# 1. 把插件放到 Hermes 用户插件目录
cp -r session-tracker $HERMES_HOME/plugins/

# 2. 在 config.yaml 中启用
hermes plugins enable session-tracker

# 3. 重启 Hermes（新 session 生效）
/quit
hermes
```

## 命令

在对话中输入 `/fork-session` 查看当前目录的上一个 session 和恢复命令。

## 文件

- `.hermes-session` — 隐藏文件，记录本目录最近一次 Hermes session 的 ID
- 建议加到 `.gitignore`：`echo .hermes-session >> .gitignore`
