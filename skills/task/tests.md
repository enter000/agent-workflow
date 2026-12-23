# Tests: which level and how many

Read before the first test of a task. The miss it prevents: many tests of one rule. 40 were written for a phone mask, six were enough (user 22.12.2026: «слишком много тестов пишешь»); the levels are the user's decision of 23.12.2026.

## 1. List the breakages

In the task file, under Requirements, one line per breakage: `<what goes wrong for a person or the data> → <level>`. They come from the examples of step 2 and from the code's own branches. A breakage an earlier line already catches gets no line of its own: another input of the same rule is a row in that test.

## 2. Take the lowest level where the breakage shows

| Level | Takes | How many |
|---|---|---|
| Unit | one function with rules: a mask, a sum, a date, a limit, a parser | one test per rule, its inputs as rows |
| Integration | parts working together: a field inside its form, an endpoint with its database, a hook with its store | one per behaviour: it works, it refuses, the server fails |
| Browser scenario | a person's path to the result: the application went out with the chosen city | one or two per path |
| Screenshot | the look, where the project has visual tests | one per page or state |
| None | a text, a colour, a config value, a type the compiler checks | 0 |

One breakage has one test at one level. The level above checks that the parts are connected and takes one typical input: the rows stay below.

Three cases go higher than the lowest level:

- money and limits enter at the endpoint or the screen (step 2 of `SKILL.md`): a correct helper can be handed the wrong sum. The rows of the calculation still sit in the unit test;
- a refusal keeps its own test where the data is seen to stay unchanged;
- a bug found keeps its own test at the lowest level that repeats it.

The project lacks the level: take the nearest one it has, and put the inputs through one test as rows or steps, not one test each. Setting up the missing level is a task of its own (`../finding/SKILL.md`).

## 3. Count

More than about ten new tests for one task: go through the list again and drop those that share a breakage. What stays above ten has a line in Decisions saying why.

Done when every line of the list has its one test, every new test has its line, and each was seen red (`../pretest/SKILL.md`, step 2, "Red first").

## Example: a phone field

- the mask turns an input into a wrong number → unit, one test, rows: typed, pasted with 8, pasted with +7, a digit deleted in the middle, letters
- an empty or unfinished number is sent → integration, one test in the form
- the number does not reach the request → browser, one test, one number
