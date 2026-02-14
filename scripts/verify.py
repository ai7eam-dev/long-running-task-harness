#!/usr/bin/env python3
"""
Verification Runner - 运行测试验证任务项
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def get_task_dir(task_name: str) -> Path:
    """Get task directory path"""
    return Path.home() / ".openclaw" / "workspace" / "tasks" / task_name


def load_task(task_dir: Path) -> dict:
    """Load task.json"""
    task_path = task_dir / "task.json"
    with open(task_path) as f:
        return json.load(f)


def verify_item(task_name: str, item_id: str = None, command: str = None):
    """Run verification for an item"""
    task_dir = get_task_dir(task_name)
    
    if not (task_dir / "task.json").exists():
        print(f"❌ Task not found: {task_name}")
        return False
    
    task = load_task(task_dir)
    
    # If item_id specified, find it and get verification command
    if item_id:
        item = None
        for i in task['items']:
            if i['id'] == item_id:
                item = i
                break
        
        if not item:
            print(f"❌ Item not found: {item_id}")
            return False
        
        if item['status'] == 'completed':
            print(f"⚠️ Item {item_id} is already completed")
            return True
        
        command = item.get('verification_command')
        if not command:
            print(f"⚠️ No verification command for {item_id}")
            print(f"   Acceptance criteria: {item.get('acceptance_criteria', ['N/A'])}")
            response = input("   Mark as verified anyway? (y/N): ")
            return response.lower() == 'y'
    
    if not command:
        print("❌ No verification command specified")
        return False
    
    # Run verification
    print(f"🔍 Running verification: {command}")
    print(f"   Working directory: {task_dir}")
    print()
    
    result = subprocess.run(
        command,
        shell=True,
        cwd=task_dir,
        capture_output=False  # Stream output to console
    )
    
    if result.returncode == 0:
        print(f"\n✅ Verification passed!")
        return True
    else:
        print(f"\n❌ Verification failed (exit code: {result.returncode})")
        return False


def verify_all(task_name: str):
    """Verify all pending items"""
    task_dir = get_task_dir(task_name)
    task = load_task(task_dir)
    
    pending_items = [i for i in task['items'] if i['status'] == 'pending']
    
    if not pending_items:
        print("✅ No pending items to verify")
        return True
    
    print(f"🔍 Verifying {len(pending_items)} pending items...\n")
    
    all_passed = True
    for item in pending_items:
        print(f"\n--- [{item['id']}] {item['title']} ---")
        if item.get('verification_command'):
            passed = verify_item(task_name, item['id'])
            if not passed:
                all_passed = False
        else:
            print(f"⚠️ No verification command, skipping")
    
    return all_passed


def main():
    parser = argparse.ArgumentParser(description="Verify task items")
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Verify single item
    item_parser = subparsers.add_parser("item", help="Verify specific item")
    item_parser.add_argument("--task", "-t", required=True, help="Task name")
    item_parser.add_argument("--id", "-i", help="Item ID")
    item_parser.add_argument("--command", "-c", help="Custom verification command")
    
    # Verify all pending
    all_parser = subparsers.add_parser("all", help="Verify all pending items")
    all_parser.add_argument("--task", "-t", required=True, help="Task name")
    
    args = parser.parse_args()
    
    if args.command == "item":
        success = verify_item(args.task, args.id, args.command)
        sys.exit(0 if success else 1)
    elif args.command == "all":
        success = verify_all(args.task)
        sys.exit(0 if success else 1)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
