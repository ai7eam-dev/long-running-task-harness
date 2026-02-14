#!/usr/bin/env python3
"""
Task Initializer - 创建长时任务的结构化环境
基于 Anthropic 的 Long-Running Agent Harness 模式 + 自动循环执行
"""

import argparse
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path


def init_task(name: str, description: str, output_dir: str = None, 
              auto_loop: bool = False, max_iterations: int = 100,
              iteration_delay: int = 5, stop_on_failure: bool = True):
    """Initialize a new task with structured todo-list and optional auto-loop config"""
    
    # Default output directory
    if output_dir is None:
        output_dir = Path.home() / ".openclaw" / "workspace" / "tasks" / name
    else:
        output_dir = Path(output_dir) / name
    
    output_dir = Path(output_dir)
    
    if output_dir.exists():
        print(f"❌ Task directory already exists: {output_dir}")
        return False
    
    # Create directory structure
    output_dir.mkdir(parents=True)
    
    # Initialize git repo
    subprocess.run(["git", "init"], cwd=output_dir, capture_output=True)
    
    # Create initial task.json structure with loop config
    task_data = {
        "name": name,
        "description": description,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "status": "in_progress",
        "items": [],
        "completed_count": 0,
        "total_count": 0,
        "loop_config": {
            "auto_loop": auto_loop,
            "max_global_iterations": max_iterations,
            "iteration_delay_seconds": iteration_delay,
            "stop_on_failure": stop_on_failure
        },
        "loop_stats": {
            "global_iterations": 0,
            "stopped_reason": None
        }
    }
    
    task_json_path = output_dir / "task.json"
    with open(task_json_path, "w") as f:
        json.dump(task_data, f, indent=2, ensure_ascii=False)
    
    # Create progress.md
    loop_mode = "enabled" if auto_loop else "disabled"
    progress_md = f"""# Progress: {name}

## Description
{description}

## Auto Loop Mode: {loop_mode}
- Max Global Iterations: {max_iterations}
- Iteration Delay: {iteration_delay}s
- Stop on Failure: {stop_on_failure}

## Log

### {datetime.now().strftime('%Y-%m-%d %H:%M')} - Task Initialized
- Created task structure
- task.json initialized
- Git repo initialized
- Auto loop: {loop_mode}

## Next Steps
1. Add task items with `init_task.py add-item`
2. Run auto loop with `auto_loop.py run --task {name}`
   Or run manually: work on items one by one
"""
    
    progress_path = output_dir / "progress.md"
    with open(progress_path, "w") as f:
        f.write(progress_md)
    
    # Create .gitignore
    gitignore_content = """# Task-specific ignores
__pycache__/
*.pyc
.env
node_modules/
*.log
"""
    with open(output_dir / ".gitignore", "w") as f:
        f.write(gitignore_content)
    
    # Create sample implementation script template
    if auto_loop:
        sample_impl = '''#!/bin/bash
# Sample implementation script template
# Copy this to implement each task item

echo "Implementing: $1"
# Add your implementation logic here

# Return 0 on success, non-zero on failure
exit 0
'''
        with open(output_dir / "implement.sh", "w") as f:
            f.write(sample_impl)
        os.chmod(output_dir / "implement.sh", 0o755)
    
    # Initial git commit
    subprocess.run(["git", "add", "."], cwd=output_dir, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", f"Initialize task: {name}"],
        cwd=output_dir,
        capture_output=True
    )
    
    print(f"✅ Task initialized: {output_dir}")
    print(f"   - task.json: {task_json_path}")
    print(f"   - progress.md: {progress_path}")
    print(f"   - Auto loop: {loop_mode}")
    if auto_loop:
        print(f"\n🔄 To start auto loop:")
        print(f"   python3 auto_loop.py run --task {name}")
    print(f"\nNext: Add task items with add-item command")
    return True


def add_item(task_dir: str, title: str, description: str, 
             criteria: list = None, verify_cmd: str = None,
             impl_cmd: str = None, max_iterations: int = 10):
    """Add a new item to the task with loop configuration"""
    
    task_path = Path(task_dir) / "task.json"
    if not task_path.exists():
        print(f"❌ task.json not found: {task_path}")
        return False
    
    with open(task_path) as f:
        task = json.load(f)
    
    # Generate item ID
    item_id = f"{task['name']}-{len(task['items']) + 1:03d}"
    
    item = {
        "id": item_id,
        "title": title,
        "description": description,
        "acceptance_criteria": criteria or ["Implementation complete", "Tests pass"],
        "status": "pending",
        "created_at": datetime.now().isoformat(),
        "completed_at": None,
        "verification_command": verify_cmd,
        "implementation_command": impl_cmd,
        "loop_iterations": 0,
        "loop_config": {
            "max_iterations": max_iterations
        }
    }
    
    task["items"].append(item)
    task["total_count"] = len(task["items"])
    task["updated_at"] = datetime.now().isoformat()
    
    with open(task_path, "w") as f:
        json.dump(task, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Added item: {item_id} - {title}")
    if verify_cmd:
        print(f"   Verification: {verify_cmd}")
    if impl_cmd:
        print(f"   Implementation: {impl_cmd}")
    print(f"   Max iterations: {max_iterations}")
    return True


def update_loop_config(task_dir: str, auto_loop: bool = None, 
                       max_iterations: int = None, iteration_delay: int = None,
                       stop_on_failure: bool = None):
    """Update task loop configuration"""
    task_path = Path(task_dir) / "task.json"
    if not task_path.exists():
        print(f"❌ task.json not found: {task_path}")
        return False
    
    with open(task_path) as f:
        task = json.load(f)
    
    if "loop_config" not in task:
        task["loop_config"] = {}
    
    if auto_loop is not None:
        task["loop_config"]["auto_loop"] = auto_loop
    if max_iterations is not None:
        task["loop_config"]["max_global_iterations"] = max_iterations
    if iteration_delay is not None:
        task["loop_config"]["iteration_delay_seconds"] = iteration_delay
    if stop_on_failure is not None:
        task["loop_config"]["stop_on_failure"] = stop_on_failure
    
    task["updated_at"] = datetime.now().isoformat()
    
    with open(task_path, "w") as f:
        json.dump(task, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Updated loop config for task")
    print(f"   Auto loop: {task['loop_config'].get('auto_loop')}")
    print(f"   Max iterations: {task['loop_config'].get('max_global_iterations')}")
    print(f"   Delay: {task['loop_config'].get('iteration_delay_seconds')}s")
    return True


def main():
    parser = argparse.ArgumentParser(description="Initialize long-running task with auto-loop support")
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Init command
    init_parser = subparsers.add_parser("init", help="Initialize new task")
    init_parser.add_argument("--name", "-n", required=True, help="Task name")
    init_parser.add_argument("--description", "-d", required=True, help="Task description")
    init_parser.add_argument("--output", "-o", help="Output directory (default: ~/.openclaw/workspace/tasks/)")
    init_parser.add_argument("--auto-loop", "-a", action="store_true", 
                            help="Enable auto loop mode")
    init_parser.add_argument("--max-iterations", "-m", type=int, default=100,
                            help="Max global iterations (default: 100)")
    init_parser.add_argument("--iteration-delay", type=int, default=5,
                            help="Delay between iterations in seconds (default: 5)")
    init_parser.add_argument("--continue-on-failure", action="store_true",
                            help="Continue on failure (default: stop on failure)")
    
    # Add item command
    add_parser = subparsers.add_parser("add-item", help="Add item to existing task")
    add_parser.add_argument("--task", "-t", required=True, help="Task directory")
    add_parser.add_argument("--title", required=True, help="Item title")
    add_parser.add_argument("--description", "-d", required=True, help="Item description")
    add_parser.add_argument("--criteria", "-c", nargs="+", help="Acceptance criteria")
    add_parser.add_argument("--verify", "-v", help="Verification command")
    add_parser.add_argument("--implement", "-i", help="Implementation command")
    add_parser.add_argument("--max-iterations", type=int, default=10,
                           help="Max iterations for this item (default: 10)")
    
    # Update loop config command
    config_parser = subparsers.add_parser("config-loop", help="Update loop configuration")
    config_parser.add_argument("--task", "-t", required=True, help="Task directory")
    config_parser.add_argument("--auto-loop", type=lambda x: x.lower() == 'true',
                              help="Enable/disable auto loop (true/false)")
    config_parser.add_argument("--max-iterations", type=int, help="Max global iterations")
    config_parser.add_argument("--iteration-delay", type=int, help="Iteration delay in seconds")
    config_parser.add_argument("--stop-on-failure", type=lambda x: x.lower() == 'true',
                              help="Stop on failure (true/false)")
    
    args = parser.parse_args()
    
    if args.command == "init":
        init_task(
            args.name, 
            args.description, 
            args.output,
            auto_loop=args.auto_loop,
            max_iterations=args.max_iterations,
            iteration_delay=args.iteration_delay,
            stop_on_failure=not args.continue_on_failure
        )
    elif args.command == "add-item":
        add_item(
            args.task, 
            args.title, 
            args.description, 
            args.criteria, 
            args.verify,
            args.implement,
            args.max_iterations
        )
    elif args.command == "config-loop":
        update_loop_config(
            args.task,
            auto_loop=args.auto_loop if args.auto_loop is not None else None,
            max_iterations=args.max_iterations,
            iteration_delay=args.iteration_delay,
            stop_on_failure=args.stop_on_failure
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
