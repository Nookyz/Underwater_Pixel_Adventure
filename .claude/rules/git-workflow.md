# Git

- Commit only when the user asks. Review `git diff` first.
- Conventional Commits: `<type>(<scope>): <description>`, e.g. `feat(inventory): add bubble slots`. Types: feat, fix, refactor, test, docs, style, chore, perf, build, ci.
- Small atomic commits, no unrelated changes, nothing knowingly broken.
- `dev` is the working branch. Start every task from it in a new branch: `feature/bubble-inventory`, `fix/...`, `docs/...`, `refactor/...`, and merge back into `dev`.
- `main` receives `dev` only when a roadmap stage is finished and the user says so. Never commit to `main` directly.
- Pull requests, if used: one topic, stating what changed and how it was verified.
- Never force-push or rewrite shared history without explicit approval.
- Commit Godot `.import` and `.uid` files. Never commit `.godot/`, builds, secrets or personal settings.
- Suggest Git LFS only if large binaries make the repository a problem.
