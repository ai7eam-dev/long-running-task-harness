# Harness Pattern Reference

Based on Anthropic's "Effective Harnesses for Long-Running Agents"
Source: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents

## The Problem

Long-running agents face two critical failure modes:

### 1. Over-eager Completion
Agent tries to one-shot the entire project or declares victory too early, leaving features half-implemented.

### 2. Context Loss Between Sessions
Each new session starts fresh. Without proper handoff, the agent spends time figuring out what happened before.

## The Solution: Two-Agent Pattern

### Initializer Agent (First Session Only)

Sets up the environment with:

1. **Feature List** (`task.json`) - Structured list of all features/requirements
   - Each item has acceptance criteria
   - Initially all marked as "failing" / "pending"
   - JSON format preferred over Markdown (less likely to be inappropriately edited)

2. **Progress Log** (`progress.md`) - Human-readable log of work done
   - Each session appends what was accomplished
   - Includes decisions made, issues encountered

3. **Git Repository** - Track all changes
   - Initial commit shows baseline
   - Each feature completion = one commit
   - Can revert if things go wrong

4. **Init Script** (`init.sh` optional) - How to run/test the project
   - Start development server
   - Run test suite
   - Setup environment

### Coding Agent (All Subsequent Sessions)

**Session Start Routine (CRITICAL):**

1. Run `pwd` to confirm working directory
2. Read `progress.md` to understand recent work
3. Read `task.json` to see what's pending
4. Check git log for recent commits
5. Run basic verification to ensure nothing is broken

**During Session:**

1. Pick ONE pending item (highest priority)
2. Implement it
3. Run verification/tests
4. Mark complete in `task.json`
5. Git commit with descriptive message
6. Append to `progress.md`

**Session End:**

Leave environment in "clean state" - code should be merge-ready:
- No major bugs
- Well-documented
- Tests pass
- Next agent can start immediately on new feature

## Key Insights

### Incremental Progress is Critical

The biggest improvement came from forcing the agent to work on ONE feature at a time. This prevents:
- Running out of context mid-implementation
- Leaving half-finished work
- Confusing the next session

### Testing Must Be Explicit

Without explicit prompting to test end-to-end, agents would:
- Mark features complete without proper verification
- Run unit tests but miss integration issues
- Not actually verify the feature works

**Solution:** Use real tools (browser automation, API calls) to verify as a human would.

### Strongly-Worded Instructions Work

For protecting critical files like `task.json`:

> "It is unacceptable to remove or edit tests because this could lead to missing or buggy functionality."

Strong language helps prevent the agent from "optimizing" away important structure.

## Failure Mode Matrix

| Problem | Root Cause | Solution |
|---------|-----------|----------|
| Declares victory too early | No clear definition of "done" | Feature list with explicit criteria |
| Leaves bugs/undocumented progress | No cleanup requirement | Mandate clean state + progress logs |
| Marks done without testing | No verification gate | Explicit testing prompt + tools |
| Spends time figuring out state | No session handoff | Structured startup routine |

## Implementation Tips

1. **Use JSON for structured data** - Less prone to accidental editing than Markdown
2. **Git commit frequently** - Each completed feature = one commit
3. **Strongly-worded system prompts** - Don't be polite about critical constraints
4. **Start with verification** - Always test existing functionality before adding new
5. **One feature at a time** - Resist the urge to batch work

## Example Session Flow

```
[Assistant] Getting my bearings...
[Tool] pwd → /home/user/project
[Tool] read progress.md
[Tool] read task.json
[Tool] git log --oneline -10

[Assistant] Starting dev server and verifying baseline...
[Tool] bash ./init.sh
[Tool] browser.test_homepage()  # Verify basic functionality

[Assistant] Found pending item: auth-001 (User login)
[Tool] implement login feature...
[Tool] run tests...
[Tool] verify end-to-end...

[Assistant] Marking complete and committing...
[Tool] update task.json
[Tool] git commit -m "Complete auth-001: User login"
[Tool] append progress.md

[Assistant] Session complete. Environment clean.
```

## References

- [Claude Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview)
- [Autonomous Coding Quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding)
- [Claude 4 Prompting Guide - Multi-Context Workflows](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-4-best-practices#multi-context-window-workflows)
