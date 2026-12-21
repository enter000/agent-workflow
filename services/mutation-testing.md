# Mutation testing

A mutation tool breaks the code on purpose, one small change at a time, and runs the tests on each. A mutant that no test fails on ("survived") is a breakage the tests would let through. Coverage only says that a line ran.

Run it when the user or the task asks whether the tests catch breakages. It is no step of every task and no CI job on every push: on changed lines it takes minutes, and survivors far from the change are not this task's.

## Which tool

| Tests | Tool |
|---|---|
| PHPUnit, PhpSpec, Codeception | [Infection](https://infection.github.io/guide/). The latest version needs PHP 8.3; for PHP 7.4 the last one is 0.26.6. Needs a coverage driver: Xdebug or PCOV |
| Vitest, Jest, Mocha, Jasmine, Karma, Cucumber; Node's own runner through `tap-runner` | [Stryker](https://stryker-mutator.io/docs/stryker-js/introduction/) with the runner's plugin |
| Any other JS runner that starts by a command | Stryker's `command` runner: the whole command runs for every mutant, so only for a suite of a few seconds |
| Browser tests on a build (Playwright, visual) | By hand: several breakages in one build, one per behaviour the tests claim to check; each needs its own red test. A tool would rebuild the project for every mutant |

## Run

In a temporary copy of the branch, so that the project's `package.json`, `composer.json` and lock files stay as they are. Adding the tool to the project is a task of its own.

- Changed lines only. Infection: `--git-diff-lines --git-diff-base=origin/<target>`. Stryker: `--mutate "src/a.js:10-42,src/b.js:5-19"`, the ranges taken from the diff.
- Give Stryker the test files that cover the changed code, and `--concurrency 2` on a laptop in use: the default takes every core but one.

Tried on 2026-12-22: Stryker 10.2.0 with `tap-runner` on a 281-line file and its one test file: 359 mutants in 30 seconds, 77 survived. `stryker.conf.json`:

```json
{
  "testRunner": "tap",
  "plugins": ["@stryker-mutator/tap-runner"],
  "tap": { "testFiles": ["test/a.test.js"] },
  "mutate": ["src/a.js"],
  "concurrency": 2,
  "reporters": ["clear-text"]
}
```

Infection has not been run here yet.

## Read the result

Go through the survivors on the changed lines; each gets one of three answers in the task file:

- a user or the data would notice: write the test, with the expected value from the requirement and not from the code;
- the change makes no difference (`>` against `>=` where equal values give the same result): nothing to do;
- the code is not needed: delete it.

The percentage is no target: chasing it brings tests that repeat the code.
