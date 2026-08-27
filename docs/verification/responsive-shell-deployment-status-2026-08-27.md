# Responsive Shell Repair — Verification Status

## Implemented repair

Commit `1460f68460d17824969c62194339d5d5f2292e69` adds small-screen containment to `ScientificShell`: a constrained and wrapping mobile header, a bounded account control, a drawer-width cap, and overflow clipping on the shell and main content. The focused Vitest regression covers the mobile header containment and content-overflow class contracts.

## Local verification

The local quality command completed successfully on 27 August 2026:

| Check | Result |
|---|---|
| Vitest | 9 files passed; 21 tests passed, including `ScientificShell.test.tsx` |
| TypeScript | `pnpm check` passed |
| Production build | `pnpm build` passed |
| Diff validation | `git diff --check` passed |

The initial server-rendered drawer-content assertion was corrected because a closed Radix Sheet does not render drawer content in static markup. This does not represent a drawer interaction test. Interactive mobile and desktop browser validation remains pending a runnable deployed bundle or authenticated local route.

## Deployment status

The commit was pushed to `main`. Vercel created production deployment `dpl_441K6JXpBg7kgin9KTkzxrSnR3pR` for that exact commit, but the deployment is in `BLOCKED` state. The previous production deployment for commit `e1cc7a626166688a04acf69c467cd471375ab50d` is also `BLOCKED`, while older production deployments are `READY`. Therefore the responsive repair must not be described as deployed or visually verified in production.

This is treated as a Vercel account-configuration/provider issue until the deployment inspector reports an actionable source or configuration error. No model-release state, inference behavior, Firebase configuration, or research-data setting was changed by this repair.
