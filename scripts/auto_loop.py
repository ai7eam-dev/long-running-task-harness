#!/usr/bin/env python3
"""
Auto Loop Runner - 自动循环执行任务直到完成或达到阈值
基于 Anthropic 的 Long-Running Agent Harness 模式 + 自主循环执行
"""

import argparse
import json
import subprocess
import sys
import time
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


def run_verification(task_dir: Path, item: dict) -> bool:
    """Run verification command for an item"""
    cmd = item.get('verification_command')
    if not cmd:
        print(f"⚠️  No verification command for {item['id']}")
        return True  # No verification needed = pass
    
    print(f"🔍 Verifying: {item['id']}")
    print(f"   Command: {cmd}")
    
    result = subprocess.run(
        cmd,
        shell=True,
        cwd=task_dir,
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        print(f"   ✅ Verification passed")
        return True
    else:
        print(f"   ❌ Verification failed")
        if result.stdout:
            print(f"   stdout: {result.stdout[:500]}")
        if result.stderr:
            print(f"   stderr: {result.stderr[:500]}")
        return False


def run_implementation(task_dir: Path, item: dict) -> bool:
    """Run implementation command for an item"""
    cmd = item.get('implementation_command')
    if not cmd:
        print(f"⚠️  No implementation command for {item['id']}")
        return False
    
    print(f"🔧 Implementing: {item['id']}")
    print(f"   Command: {cmd}")
    
    result = subprocess.run(
        cmd,
        shell=True,
        cwd=task_dir,
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        print(f"   ✅ Implementation completed")
        return True
    else:
        print(f"   ❌ Implementation failed")
        if result.stderr:
            print(f"   stderr: {result.stderr[:500]}")
        return False


def auto_loop_task(task_name: str, dry_run: bool = False, single_pass: bool = False):
    """
    Auto-loop through task items until all complete or thresholds reached
    
    Args:
        task_name: Name of the task
        dry_run: If True, only show what would be done
        single_pass: If True, only do one iteration (for cron jobs)
    """
    task_dir = get_task_dir(task_name)
    task_path = task_dir / "task.json"
    
    if not task_path.exists():
        print(f"❌ Task not found: {task_name}")
        return False
    
    task = load_task(task_dir)
    
    print(f"\n🔄 Auto Loop: {task['name']}")
    print(f"   Description: {task['description']}")
    print(f"   Progress: {task['completed_count']}/{task['total_count']}")
    print(f"   Status: {task['status']}")
    
    if task['status'] == 'completed':
        print(f"\n✅ Task already completed!")
        return True
    
    # Get task-level loop config
    loop_config = task.get('loop_config', {})
    max_global_iterations = loop_config.get('max_global_iterations', 100)
    iteration_delay = loop_config.get('iteration_delay_seconds', 5)
    stop_on_failure = loop_config.get('stop_on_failure', True)
    
    global_iteration = task.get('loop_stats', {}).get('global_iterations', 0)
    
    print(f"\n📊 Loop Config:")
    print(f"   Max Global Iterations: {max_global_iterations}")
    print(f"   Iteration Delay: {iteration_delay}s")
    print(f"   Stop on Failure: {stop_on_failure}")
    print(f"   Current Global Iteration: {global_iteration}")
    
    if dry_run:
        print(f"\n🧪 DRY RUN - No changes will be made")
        return True
    
    # Main loop
    while True:
        global_iteration += 1
        
        # Check global iteration limit
        if global_iteration > max_global_iterations:
            print(f"\n⛔ Global iteration limit ({max_global_iterations}) reached. Stopping.")
            task['loop_stats'] = task.get('loop_stats', {})
            task['loop_stats']['global_iterations'] = global_iteration
            task['loop_stats']['stopped_reason'] = 'max_global_iterations_reached'
            save_task(task_dir, task)
            return False
        
        print(f"\n{'='*60}")
        print(f"🔄 Global Iteration {global_iteration}/{max_global_iterations}")
        print(f"{'='*60}")
        
        # Find next pending item
        pending_items = [i for i in task['items'] if i['status'] == 'pending']
        
        if not pending_items:
            # All items completed
            print(f"\n🎉 All items completed!")
            task['status'] = 'completed'
            task['completed_at'] = datetime.now().isoformat()
            task['loop_stats'] = task.get('loop_stats', {})
            task['loop_stats']['global_iterations'] = global_iteration
            task['loop_stats']['stopped_reason'] = 'completed'
            save_task(task_dir, task)
            
            # Generate final report
            generate_final_report(task_dir, task)
            return True
        
        # Process each pending item
        any_progress = False
        for item in pending_items:
            item_id = item['id']
            item_config = item.get('loop_config', {})
            max_item_iterations = item_config.get('max_iterations', 10)
            current_iteration = item.get('loop_iterations', 0)
            
            print(f"\n📋 Processing: {item_id} - {item['title']}")
            print(f"   Item iteration: {current_iteration}/{max_item_iterations}")
            
            # Check item iteration limit
            if current_iteration >= max_item_iterations:
                print(f"   ⛔ Item iteration limit reached. Marking as failed.")
                item['status'] = 'failed'
                item['failed_at'] = datetime.now().isoformat()
                item['failure_reason'] = 'max_iterations_reached'
                any_progress = True
                continue
            
            # Increment iteration counter
            item['loop_iterations'] = current_iteration + 1
            
            # Step 1: Try to implement (if implementation_command exists)
            if 'implementation_command' in item:
                impl_success = run_implementation(task_dir, item)
                if not impl_success and stop_on_failure:
                    print(f"   ❌ Implementation failed. Stopping.")
                    save_task(task_dir, task)
                    return False
            
            # Step 2: Verify
            verify_success = run_verification(task_dir, item)
            
            if verify_success:
                # Mark as completed
                item['status'] = 'completed'
                item['completed_at'] = datetime.now().isoformat()
                task['completed_count'] = sum(1 for i in task['items'] if i['status'] == 'completed')
                
                # Git commit
                subprocess.run(["git", "add", "."], cwd=task_dir, capture_output=True)
                subprocess.run(
                    ["git", "commit", "-m", f"Complete {item_id}: {item['title']}"],
                    cwd=task_dir,
                    capture_output=True
                )
                
                append_progress(task_dir, f"Completed: {item_id} - {item['title']}")
                print(f"   ✅ Marked as completed")
                any_progress = True
            else:
                print(f"   ⏳ Verification failed, will retry in next iteration")
                if stop_on_failure and item.get('loop_iterations', 0) >= max_item_iterations:
                    print(f"   ❌ Max retries reached. Stopping.")
                    save_task(task_dir, task)
                    return False
        
        # Update loop stats
        task['loop_stats'] = task.get('loop_stats', {})
        task['loop_stats']['global_iterations'] = global_iteration
        save_task(task_dir, task)
        
        # Single pass mode (for cron jobs)
        if single_pass:
            print(f"\n📍 Single pass mode - stopping after one iteration")
            return any_progress
        
        # Check if we made any progress
        if not any_progress:
            print(f"\n⚠️  No progress made in this iteration. Waiting {iteration_delay}s...")
        else:
            print(f"\n✨ Progress made! Waiting {iteration_delay}s before next iteration...")
        
        time.sleep(iteration_delay)


def generate_final_report(task_dir: Path, task: dict):
    """Generate final report when task is completed"""
    report = f"""# Final Report: {task['name']}

## Summary
- **Description**: {task['description']}
- **Created**: {task['created_at'][:10] if task.get('created_at') else 'N/A'}
- **Completed**: {task.get('completed_at', datetime.now().isoformat())[:10]}
- **Total Items**: {task['total_count']}
- **Global Iterations**: {task.get('loop_stats', {}).get('global_iterations', 'N/A')}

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
    
    print(f"\n📄 Final report: {report_path}")
    print(f"\n{report}")


def status(task_name: str):
    """Show task loop status"""
    task_dir = get_task_dir(task_name)
    task = load_task(task_dir)
    
    print(f"\n📋 Task: {task['name']}")
    print(f"Status: {task['status']}")
    print(f"Progress: {task['completed_count']}/{task['total_count']}")
    
    loop_stats = task.get('loop_stats', {})
    if loop_stats:
        print(f"\n📊 Loop Statistics:")
        print(f"   Global Iterations: {loop_stats.get('global_iterations', 0)}")
        print(f"   Stopped Reason: {loop_stats.get('stopped_reason', 'N/A')}")
    
    loop_config = task.get('loop_config', {})
    if loop_config:
        print(f"\n⚙️  Loop Configuration:")
        print(f"   Max Global Iterations: {loop_config.get('max_global_iterations', 100)}")
        print(f"   Iteration Delay: {loop_config.get('iteration_delay_seconds', 5)}s")
        print(f"   Stop on Failure: {loop_config.get('stop_on_failure', True)}")
    
    print(f"\n📌 Items:")
    for item in task['items']:
        status_icon = "✅" if item['status'] == 'completed' else "⏳" if item['status'] == 'pending' else "❌"
        loop_info = f" (iter: {item.get('loop_iterations', 0)}" if item.get('loop_iterations') else ""
        max_iter = item.get('loop_config', {}).get('max_iterations', 10)
        loop_info += f"/{max_iter})" if loop_info else ""
        print(f"  {status_icon} [{item['id']}] {item['title']}{loop_info}")


def reset_loop(task_name: str):
    """Reset loop counters for a task"""
    task_dir = get_task_dir(task_name)
    task = load_task(task_dir)
    
    # Reset global stats
    if 'loop_stats' in task:
        task['loop_stats'] = {}
    
    # Reset item iterations
    for item in task['items']:
        if 'loop_iterations' in item:
            item['loop_iterations'] = 0
        if item['status'] == 'failed':
            item['status'] = 'pending'
            item.pop('failed_at', None)
            item.pop('failure_reason', None)
    
    save_task(task_dir, task)
    print(f"✅ Loop counters reset for task: {task_name}")


def main():
    parser = argparse.ArgumentParser(description="Auto loop task runner")
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Run command
    run_parser = subparsers.add_parser("run", help="Run auto loop")
    run_parser.add_argument("--task", "-t", required=True, help="Task name")
    run_parser.add_argument("--dry-run", "-n", action="store_true", help="Dry run mode")
    run_parser.add_argument("--single-pass", "-s", action="store_true", 
                           help="Single pass mode (for cron jobs)")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Show loop status")
    status_parser.add_argument("--task", "-t", required=True, help="Task name")
    
    # Reset command
    reset_parser = subparsers.add_parser("reset", help="Reset loop counters")
    reset_parser.add_argument("--task", "-t", required=True, help="Task name")
    
    args = parser.parse_args()
    
    if args.command == "run":
        success = auto_loop_task(args.task, args.dry_run, args.single_pass)
        sys.exit(0 if success else 1)
    elif args.command == "status":
        status(args.task)
    elif args.command == "reset":
        reset_loop(args.task)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
