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

## Initial deployment block

Vercel initially created production deployment `dpl_441K6JXpBg7kgin9KTkzxrSnR3pR` for the responsive repair, but it entered `BLOCKED` state. Vercel reported `COMMIT_AUTHOR_REQUIRED`: GitHub could not associate the `2.02972126e+08+Anamitra-Sarkar@users.noreply.github.com` commit email with the account. The preceding production deployment for `e1cc7a626166688a04acf69c467cd471375ab50d` was blocked for the same reason.

## Resolved production verification

The account email `anamitrasarslsn10ab@gmail.com` is verified on the linked GitHub account. An explicit author-attribution redeploy commit, `793eaa5b2d53bdce44dc5b3a8cea9780389290ed`, was therefore pushed without changing application sources. Vercel associated that author with GitHub user `Anamitra-Sarkar` and the Vercel team owner, then marked production deployment `dpl_77vP2tKddEZvMfhXRR2oWWdPxrwA` as `READY` and `PROMOTED`.

| Production check | Result |
|---|---|
| Public landing | Current production alias returned the public Locus landing page. |
| Unauthenticated boundary | `/access` rendered the email/password gate rather than workspace content. |
| Authenticated lifecycle | The existing disposable smoke test passed against the current alias: CORS `200`, workspace/case/analysis/export/audit/deletion paths succeeded, expert review remained required, a release tuple was present, and the temporary user was deleted. |
| Desktop shell | At `1280 × 720`, all five workspace navigation entries were reachable and document/body width remained `1280`. |
| Mobile shell | At `375 × 812`, document/body width remained `375`; the visible navigation drawer measured `320px` at `x=0`, contained all five workspace routes, and closed after selecting Cases. |
| Disposable browser account | A distinct non-clinical browser-test account was deleted after verification; no workspace or case was created through the browser test. |

The browser check is repeatable through `pnpm verify:authenticated-shell` with `LOCUS_SHELL_FRONTEND_URL`, `LOCUS_SHELL_TEST_EMAIL`, `LOCUS_SHELL_TEST_PASSWORD`, and `LOCUS_SHELL_SCREENSHOT_PATH` supplied from a secret manager or CI secret store. In environments without Playwright-managed browsers, set `PLAYWRIGHT_CHROMIUM_EXECUTABLE` to an installed Chromium binary. None of these values belong in repository files.

No model-release state, inference behavior, Firebase configuration, or research-data setting was changed by this repair. The active deployment remains the existing sequence-only research baseline.
