#!/usr/bin/env python3
"""
Progress Tracker - 跟踪和管理任务进度
支持手动模式和自动循环模式
"""

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path


def get_task_dir(task_name: str) -> Path:
    """Get task directory path"""
    return Path.home() / ".openclaw" / "workspace" / "tasks" / task_name


def load_task(task_dir: Path) -> dict:
    """Load task.json"""
    task_path = task_dir / "task.json"
    with open(task_path) as f:
        return json.load(f)


def save_task(task_dir: Path, task: dict):
    """Save task.json"""
    task_path = task_dir / "task.json"
    task["updated_at"] = datetime.now().isoformat()
    with open(task_path, "w") as f:
        json.dump(task, f, indent=2, ensure_ascii=False)


def append_progress(task_dir: Path, message: str):
    """Append to progress.md"""
    progress_path = task_dir / "progress.md"
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
    
    with open(progress_path, "a") as f:
        f.write(f"\n### {timestamp} - {message}\n")


def status(task_name: str):
    """Show task status"""
    task_dir = get_task_dir(task_name)
    task_path = task_dir / "task.json"
    
    if not task_path.exists():
        print(f"❌ Task not found: {task_name}")
        return
    
    task = load_task(task_dir)
    
    print(f"\n📋 Task: {task['name']}")
    print(f"Description: {task['description']}")
    print(f"Status: {task['status']}")
    print(f"Progress: {task['completed_count']}/{task['total_count']} completed")
    
    # Show loop config if exists
    loop_config = task.get('loop_config', {})
    if loop_config:
        print(f"\n🔄 Loop Config:")
        print(f"   Auto loop: {loop_config.get('auto_loop', False)}")
        print(f"   Max global iterations: {loop_config.get('max_global_iterations', 'N/A')}")
        print(f"   Iteration delay: {loop_config.get('iteration_delay_seconds', 'N/A')}s")
        print(f"   Stop on failure: {loop_config.get('stop_on_failure', True)}")
    
    # Show loop stats if exists
    loop_stats = task.get('loop_stats', {})
    if loop_stats:
        print(f"\n📊 Loop Stats:")
        print(f"   Global iterations: {loop_stats.get('global_iterations', 0)}")
        if loop_stats.get('stopped_reason'):
            print(f"   Stopped reason: {loop_stats['stopped_reason']}")
    
    print(f"\n📁 Location: {task_dir}")
    
    if task['items']:
        print("\n📌 Items:")
        for item in task['items']:
            if item['status'] == 'completed':
                status_icon = "✅"
            elif item['status'] == 'failed':
                status_icon = "❌"
            else:
                status_icon = "⏳"
            
            loop_info = ""
            if 'loop_iterations' in item:
                max_iter = item.get('loop_config', {}).get('max_iterations', 10)
                loop_info = f" (iter: {item['loop_iterations']}/{max_iter})"
            
            print(f"  {status_icon} [{item['id']}] {item['title']}{loop_info}")
            if item['status'] == 'completed' and item.get('completed_at'):
                print(f"      Completed: {item['completed_at'][:10]}")
            elif item['status'] == 'failed' and item.get('failed_at'):
                print(f"      Failed: {item['failed_at'][:10]} - {item.get('failure_reason', 'Unknown')}")
    
    # Show recent git commits
    print("\n📝 Recent commits:")
    try:
        result = subprocess.run(
            ["git", "log", "--oneline", "-5"],
            cwd=task_dir,
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            for line in result.stdout.strip().split('\n'):
                print(f"  {line}")
    except:
        print("  (No git history)")


def complete(task_name: str, item_id: str, message: str = None):
    """Mark an item as complete"""
    task_dir = get_task_dir(task_name)
    task = load_task(task_dir)
    
    # Find and update item
    item_found = False
    for item in task['items']:
        if item['id'] == item_id:
            item['status'] = 'completed'
            item['completed_at'] = datetime.now().isoformat()
            item_found = True
            break
    
    if not item_found:
        print(f"❌ Item not found: {item_id}")
        return False
    
    # Update counts
    task['completed_count'] = sum(1 for i in task['items'] if i['status'] == 'completed')
    
    # Check if all completed
    if task['completed_count'] == task['total_count']:
        task['status'] = 'completed'
        task['completed_at'] = datetime.now().isoformat()
        if 'loop_stats' not in task:
            task['loop_stats'] = {}
        task['loop_stats']['stopped_reason'] = 'completed'
    
    save_task(task_dir, task)
    
    # Append to progress log
    log_msg = message or f"Completed: {item_id}"
    append_progress(task_dir, log_msg)
    
    # Git commit
    subprocess.run(["git", "add", "."], cwd=task_dir, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", f"Complete {item_id}: {message or 'Done'}"],
        cwd=task_dir,
        capture_output=True
    )
    
    print(f"✅ Marked complete: {item_id}")
    print(f"   Progress: {task['completed_count']}/{task['total_count']}")
    
    if task['status'] == 'completed':
        print(f"\n🎉 All tasks completed!")
        print(f"   Run: python3 auto_loop.py finish --task {task_name}")
    
    return True


def finish(task_name: str):
    """Generate final report and cleanup"""
    task_dir = get_task_dir(task_name)
    task = load_task(task_dir)
    
    if task['status'] != 'completed':
        pending = task['total_count'] - task['completed_count']
        failed = sum(1 for i in task['items'] if i['status'] == 'failed')
        if pending > 0:
            print(f"⚠️  Cannot finish: {pending} items still pending")
        if failed > 0:
            print(f"⚠️  Warning: {failed} items failed")
        print(f"   Complete all items first with: progress.py complete --task {task_name} --item <id>")
        return False
    
    # Generate report
    loop_stats = task.get('loop_stats', {})
    report = f"""# Final Report: {task['name']}

## Summary
- **Description**: {task['description']}
- **Created**: {task['created_at'][:10] if task.get('created_at') else 'N/A'}
- **Completed**: {datetime.now().strftime('%Y-%m-%d')}
- **Total Items**: {task['total_count']}
- **Global Iterations**: {loop_stats.get('global_iterations', 'N/A')}

## Completed Items
"""
    for item in task['items']:
        status_icon = "✅" if item['status'] == 'completed' else "❌"
        report += f"- {status_icon} [{item['id']}] {item['title']}\n"
        if item.get('loop_iterations'):
            report += f"    - Iterations: {item['loop_iterations']}\n"
    
    # Save report
    report_path = task_dir / "REPORT.md"
    with open(report_path, "w") as f:
        f.write(report)
    
    # Final commit
    subprocess.run(["git", "add", "."], cwd=task_dir, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Task completed - Final report"],
        cwd=task_dir,
        capture_output=True
    )
    
    print(f"\n🎉 Task '{task_name}' completed!")
    print(f"📄 Final report: {report_path}")
    print(f"\n📋 Report Preview:\n{report}")
    
    return True


def main():
    parser = argparse.ArgumentParser(description="Track task progress")
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Show task status")
    status_parser.add_argument("--task", "-t", required=True, help="Task name")
    
    # Complete command
    complete_parser = subparsers.add_parser("complete", help="Mark item as complete")
    complete_parser.add_argument("--task", "-t", required=True, help="Task name")
    complete_parser.add_argument("--item", "-i", required=True, help="Item ID")
    complete_parser.add_argument("--message", "-m", help="Completion message")
    
    # Finish command
    finish_parser = subparsers.add_parser("finish", help="Generate final report")
    finish_parser.add_argument("--task", "-t", required=True, help="Task name")
    
    args = parser.parse_args()
    
    if args.command == "status":
        status(args.task)
    elif args.command == "complete":
        complete(args.task, args.item, args.message)
    elif args.command == "finish":
        finish(args.task)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
