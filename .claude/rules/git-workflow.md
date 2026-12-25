# Git

- Commit only when the user asks. Review `git diff` first.
- Conventional Commits: `<type>(<scope>): <description>`, e.g. `feat(inventory): add bubble slots`. Types: feat, fix, refactor, test, docs, style, chore, perf, build, ci.
- Small atomic commits, no unrelated changes, nothing knowingly broken.
- `main` is stable. Use short-lived branches such as `feature/bubble-inventory`, `fix/...`, `docs/...`, `refactor/...`. No `develop` branch unless it becomes useful.
- Pull requests, if used: one topic, stating what changed and how it was verified.
- Never force-push or rewrite shared history without explicit approval.
- Commit Godot `.import` and `.uid` files. Never commit `.godot/`, builds, secrets or personal settings.
- Suggest Git LFS only if large binaries make the repository a problem.
