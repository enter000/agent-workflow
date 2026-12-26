# Mutation testing

A mutation tool breaks the code on purpose, one small change at a time, and runs the tests on each. A mutant that no test fails on ("survived") is a breakage the tests would let through. Coverage only says that a line ran.

Run it when the branch changes a calculation (money, time, limits, counts), a parser, masking or access rules that unit or integration tests check, and when the user or the task asks. Once, on the changed lines, when the code is final. It is no CI job: most survivors are noise that someone has to read, and survivors far from the change are not this task's.

## Which tool

| Tests | Tool |
|---|---|
| PHPUnit, PhpSpec, Codeception | [Infection](https://infection.github.io/guide/). The latest version needs PHP 8.3; for PHP 7.4 the last one is 0.26.6. Needs a coverage driver: Xdebug or PCOV |
| Vitest, Jest, Mocha, Jasmine, Karma, Cucumber; Node's own runner through `tap-runner` | [Stryker](https://stryker-mutator.io/docs/stryker-js/introduction/) with the runner's plugin |
| Any other JS runner that starts by a command | Stryker's `command` runner: the whole command runs for every mutant, so only for a suite of a few seconds |
| Browser tests on a build (Playwright, visual) | By hand: several breakages in one build, one per behaviour the tests claim to check; each needs its own red test. A tool would rebuild the project for every mutant |

## Run

The project has its own command and doc for it: use those. Else run in a temporary copy of the branch, so that the project's `package.json`, `composer.json` and lock files stay as they are; adding the tool to the project is a task of its own.

- Changed lines only. Infection: `--git-diff-lines --git-diff-base=origin/<target>`. Stryker: `--mutate "src/a.js:10-42,src/b.js:5-19"`, the ranges taken from the diff.
- Give Stryker the test files that cover the changed code, and `--concurrency 2` on a laptop in use: the default takes every core but one.
- Name the plugin in `plugins`: under pnpm Stryker does not find it by itself.
- Leave out the tests that start the program as a separate process: Stryker sees no coverage from them and they are slow. A survivor they might catch is checked by hand: make the same change, run that test.
- Code that runs once, on load (a pattern in a module constant), has every test run for each of its mutants. Give such a file only its own test file: `--testFiles test/a.test.js`.
- Stryker copies the whole folder: real data, builds and other worktrees go into `ignorePatterns`.

Tried on 2026-12-22: Stryker 10.2.0 with `tap-runner` on a 281-line file and its one test file: 359 mutants in 30 seconds, 77 survived. `stryker.conf.json`:

```json
{
  "testRunner": "tap",
  "plugins": ["@stryker-mutator/tap-runner"],
  "tap": { "testFiles": ["test/a.test.js"] },
  "mutate": ["src/a.js"],
  "ignorePatterns": ["data", "dist"],
  "concurrency": 2,
  "reporters": ["clear-text"]
}
```

Infection has not been run here yet.

## Read the result

Go through the survivors on the changed lines. For each, look for an input where the broken code gives a wrong result, and run it: a survivor is a missing test only once such an input is shown. On 2026-12-26 a 574-line file of counting rules left 80 survivors of 764 mutants; 24 of them had such an input, on 8 rules. Survivors of one rule share one test. Each gets one of three answers in the task file:

- a user or the data would notice: write the test, with the expected value from the requirement and not from the code, and see it fail on the broken code;
- the change makes no difference (`>` against `>=` where equal values give the same result, a `?.` or a default for a value that is always there): nothing to do;
- the code is not needed: delete it.

The percentage is no target: chasing it brings tests that repeat the code.
