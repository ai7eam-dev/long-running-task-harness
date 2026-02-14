---
name: long-running-task
description: Long-running task harness with structured todo-lists, incremental progress tracking, verification gates, and auto-loop execution. Use when: (1) Starting a complex multi-step task that spans multiple sessions, (2) Need to track progress with a structured todo-list, (3) Each task item requires testing before marking complete, (4) Want clean handoff between sessions with no context loss, (5) Building features incrementally with git tracking and progress logging, (6) Need autonomous loop execution with iteration thresholds and failure handling.
---

# Long-Running Task Harness

基于 Anthropic 的 "Effective Harnesses for Long-Running Agents" 实现的可持续运行任务框架。

## 核心概念

解决长时运行 agent 的两个关键问题：
1. **过度乐观** - 试图一次性完成太多，或提前宣布完成
2. **上下文丢失** - 新会话不知道之前做了什么

解决方案：
- **Initializer** - 首次运行创建结构化任务环境
- **Incremental Agent** - 每次会话只做一项，留下清晰交接状态
- **Auto Loop** - 自主循环执行，带阈值控制和失败重试

## 快速开始

### 1. 初始化任务 (首次运行)

**标准模式（手动执行）**：
```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/init_task.py \
  init --name "my-feature" \
  --description "Build a user authentication system"
```

**自动循环模式（自主执行）**：
```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/init_task.py \
  init --name "my-feature" \
  --description "Build a user authentication system" \
  --auto-loop \
  --max-iterations 50 \
  --iteration-delay 10
```

这将创建：
- `tasks/my-feature/task.json` - 结构化任务清单（含循环配置）
- `tasks/my-feature/progress.md` - 进度日志
- `tasks/my-feature/.git/` - git 仓库跟踪变更

### 2. 添加任务项

```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/init_task.py \
  add-item --task my-feature \
  --title "Setup project structure" \
  --description "Create basic directory structure and config files" \
  --criteria "Directory structure created" "Config files in place" \
  --verify "test -d src && test -f package.json" \
  --implement "mkdir -p src && echo '{}' > package.json" \
  --max-iterations 5
```

### 3. 运行模式选择

#### A. 手动模式（原有工作流）

每次新会话，按此顺序执行：

**Step 1: 获取上下文**
```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/progress.py status --task my-feature
```

**Step 2-5**: 选择任务 → 实施 → 验证 → 标记完成

#### B. 自动循环模式（新功能）

**持续运行直到完成**：
```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py \
  run --task my-feature
```

**单次迭代（用于 cron job）**：
```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py \
  run --task my-feature --single-pass
```

**试运行（查看会做什么，不实际执行）**：
```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py \
  run --task my-feature --dry-run
```

**查看循环状态**：
```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py \
  status --task my-feature
```

**重置循环计数器**：
```bash
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py \
  reset --task my-feature
```

## task.json 结构

```json
{
  "name": "my-feature",
  "description": "Build authentication system",
  "created_at": "2026-02-13T10:00:00Z",
  "status": "in_progress",
  "items": [
    {
      "id": "auth-001",
      "title": "Create user model",
      "description": "Define User schema with email, password_hash",
      "acceptance_criteria": ["User model exists", "Password is hashed"],
      "status": "pending",
      "completed_at": null,
      "verification_command": "pytest tests/test_user_model.py",
      "implementation_command": "python3 scripts/create_user_model.py",
      "loop_iterations": 0,
      "loop_config": {
        "max_iterations": 10
      }
    }
  ],
  "completed_count": 0,
  "total_count": 5,
  "loop_config": {
    "auto_loop": true,
    "max_global_iterations": 100,
    "iteration_delay_seconds": 5,
    "stop_on_failure": true
  },
  "loop_stats": {
    "global_iterations": 0,
    "stopped_reason": null
  }
}
```

## 自动循环配置

### 全局配置（task 级别）

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `auto_loop` | 是否启用自动循环 | `false` |
| `max_global_iterations` | 最大全局迭代次数 | `100` |
| `iteration_delay_seconds` | 迭代间隔（秒） | `5` |
| `stop_on_failure` | 失败时是否停止 | `true` |

### 任务项配置（item 级别）

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `max_iterations` | 单项最大尝试次数 | `10` |
| `implementation_command` | 实施命令 | `null` |
| `verification_command` | 验证命令 | `null` |

### 循环行为

```
Global Loop (max_global_iterations)
  ├── For each pending item:
  │     ├── Check item.loop_iterations < item.loop_config.max_iterations
  │     ├── Run implementation_command (if exists)
  │     ├── Run verification_command
  │     ├── If verify passes:
  │     │     ├── Mark item as completed
  │     │     ├── Git commit
  │     │     └── Log progress
  │     └── If verify fails:
  │           ├── Increment item.loop_iterations
  │           └── Continue (or stop if stop_on_failure)
  ├── Check if all items completed
  ├── If completed: Generate REPORT.md and exit
  └── Sleep(iteration_delay) and repeat
```

## 失败处理策略

### 场景 1: 验证失败但次数未达上限
- 增加 `loop_iterations` 计数
- 等待 `iteration_delay` 后重试
- 继续下一轮全局循环

### 场景 2: 单项达到 max_iterations
- 标记 item 为 `failed`
- 记录 `failed_at` 和 `failure_reason`
- 根据 `stop_on_failure` 决定是否继续

### 场景 3: 全局达到 max_global_iterations
- 停止循环
- 记录 `stopped_reason: max_global_iterations_reached`
- 保存当前状态，可手动恢复

## 与 Cron 集成

**每小时执行一次迭代**（推荐用于长时间任务）：

```bash
# Add to crontab or OpenClaw cron
0 * * * * python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py run --task my-feature --single-pass
```

**持续运行（前台）**：

```bash
# 适合短时任务或调试
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py run --task my-feature
```

## 关键原则

1. **一次只做一项** - 不要试图一次性完成多个任务
2. **测试通过才算完成** - 必须运行验证，不能只是"看起来对了"
3. **保持干净状态** - 每次迭代结束时代码应该是可合并状态
4. **频繁提交** - 每个完成的任务都要 git commit
5. **阈值保护** - 设置合理的 `max_iterations` 防止无限循环
6. **快速失败** - 默认 `stop_on_failure: true`，及时发现问题

## 失败模式与对策

| 问题 | 解决方案 |
|------|----------|
| Agent 提前宣布整个项目完成 | 强制检查 task.json，所有项必须 `completed` |
| Agent 不做测试就标记完成 | 必须运行验证，测试通过才能标记 |
| Agent 试图一次性做完 | 提示词强制 "一次只做一项" |
| 新会话不知道状态 | `auto_loop.py status` 显示完整上下文 |
| 无限循环 | `max_global_iterations` 和 `max_iterations` 双重保护 |
| 失败静默 | `stop_on_failure: true` 确保及时停止 |

## 示例：完整的自动循环任务

```bash
# 1. 初始化带自动循环的任务
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/init_task.py \
  init --name "api-service" \
  --description "Build REST API service with FastAPI" \
  --auto-loop \
  --max-iterations 50 \
  --iteration-delay 3

# 2. 添加任务项（每项带实施和验证命令）
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/init_task.py \
  add-item --task api-service \
  --title "Setup project structure" \
  --description "Create directory structure and requirements.txt" \
  --implement "mkdir -p app tests && echo 'fastapi' > requirements.txt" \
  --verify "test -d app && test -f requirements.txt" \
  --max-iterations 3

python3 ~/.openclaw/workspace/skills/long-running-task/scripts/init_task.py \
  add-item --task api-service \
  --title "Create main app" \
  --description "Create FastAPI main application" \
  --implement "echo 'from fastapi import FastAPI; app = FastAPI()' > app/main.py" \
  --verify "python3 -c 'from app.main import app; print(\"OK\")'" \
  --max-iterations 5

# 3. 启动自动循环
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py \
  run --task api-service

# 4. 查看状态
python3 ~/.openclaw/workspace/skills/long-running-task/scripts/auto_loop.py \
  status --task api-service
```

## 参考

- [references/harness-pattern.md](references/harness-pattern.md) - Anthropic Harness 模式详解
- [scripts/init_task.py](scripts/init_task.py) - 任务初始化脚本
- [scripts/auto_loop.py](scripts/auto_loop.py) - 自动循环执行脚本
- [scripts/progress.py](scripts/progress.py) - 手动进度管理
