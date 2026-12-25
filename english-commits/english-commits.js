const CYRILLIC = /\p{Script=Cyrillic}/u;
const HEREDOC = /<<(-?)[ \t]*(?:'([^'\n]+)'|"([^"\n]+)"|\\?([\w.-]+))/y;
const REDIRECT = /[<>]{1,2}[&|]?/y;
const VARIABLE = /\$(?:\{(\w+)\}|([A-Za-z_]\w*))/y;
const ASSIGNMENT = /^([A-Za-z_]\w*)=([\s\S]*)$/;
const MAX_VARIABLE_LENGTH = 10_000;
const MAX_FRAGMENT_LENGTH = 40;

const SHELL_KEYWORDS = new Set(["then", "do", "else", "elif", "if", "while", "until", "!", "{", "(", "export"]);
const WRAPPERS = new Set(["command", "env", "exec", "nice", "nohup", "sudo", "time", "timeout", "xargs"]);
const SHELLS = new Set(["bash", "sh", "zsh"]);

const GIT_OPTIONS_WITH_VALUE = new Set(["-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"]);
const GIT_MESSAGE_COMMANDS = new Set(["commit", "merge", "commit-tree"]);
const GIT_SHORT_MESSAGE = /^-[aeinopqsvz]*m([\s\S]*)$/;
const PUSH_OPTION_TITLE = /merge_request\.title=([\s\S]*)/;

const REPO_OPTIONS = new Set(["-R", "--repo"]);
const API_FIELD_OPTIONS = ["-f", "-F", "--field", "--raw-field"];
const API_OTHER_OPTIONS = [
  "-H", "--header", "-X", "--method", "--input", "--hostname", "-q", "--jq", "-p", "--preview", "-t", "--template",
];
const API_OPTIONS_WITH_VALUE = new Set([...API_FIELD_OPTIONS, ...API_OTHER_OPTIONS]);
const API_REQUEST_ENDPOINT = /merge_requests|\/pulls(?:[/?]|$)/;
const API_COMMIT_FIELD = /^(?:title|commit_title|commit_message|merge_commit_message|squash_commit_message)=/;

const COMMIT_PROBLEM = "The commit message must be in English. Rewrite it in English and run the command again.";
const TITLE_PROBLEM =
  "The merge request title must be in English: after a squash it becomes the commit message in the target branch. " +
  "Rewrite the title in English and run the command again. The description may stay in another language.";

function outputOf(command) {
  const [program, ...args] = command.words;
  if (program === "echo" || program === "printf") return args.join(" ");
  if (program === "cat" || program === "tee") return stdinOf(command).join("\n");
  return "";
}

function stdinOf(command) {
  return command.source ? [...command.stdin, outputOf(command.source)] : command.stdin;
}

function outputOfList(list) {
  return list
    .filter((command) => !command.isPiped)
    .map(outputOf)
    .join("\n");
}

function parseCommands(text) {
  const commands = [];
  const variables = new Map();
  let i = 0;

  function matchHere(regex) {
    regex.lastIndex = i;
    return regex.exec(text);
  }

  function readHeredocBody({ delimiter, stripTabs }) {
    const bodyStart = i;
    while (i < text.length) {
      const lineStart = i;
      const newline = text.indexOf("\n", i);
      const line = text.slice(i, newline === -1 ? text.length : newline);
      i = newline === -1 ? text.length : newline + 1;
      if ((stripTabs ? line.replace(/^\t+/, "") : line) === delimiter) return text.slice(bodyStart, lineStart);
    }
    return text.slice(bodyStart);
  }

  function readSingleQuoted() {
    const close = text.indexOf("'", i + 1);
    const end = close === -1 ? text.length : close;
    const value = text.slice(i + 1, end);
    i = end + 1;
    return value;
  }

  function readEscapedQuoted() {
    let value = "";
    i += 2;
    while (i < text.length && text[i] !== "'") {
      if (text[i] === "\\") i += 1;
      value += text[i] ?? "";
      i += 1;
    }
    i += 1;
    return value;
  }

  function readDoubleQuoted() {
    let value = "";
    i += 1;
    while (i < text.length && text[i] !== '"') {
      if (text[i] === "\\") {
        const next = text[i + 1] ?? "";
        if (next !== "\n") value += '$`"\\'.includes(next) ? next : `\\${next}`;
        i += 2;
      } else if (text[i] === "$") {
        value += readDollar();
      } else if (text[i] === "`") {
        value += readBackticks();
      } else {
        value += text[i];
        i += 1;
      }
    }
    i += 1;
    return value;
  }

  function readDollar() {
    const arithmeticEnd = text.startsWith("$((", i) ? text.indexOf("))", i) : -1;
    if (arithmeticEnd !== -1) {
      i = arithmeticEnd + 2;
      return "";
    }
    if (text[i + 1] === "(") {
      i += 2;
      return outputOfList(readList(")"));
    }
    const variable = matchHere(VARIABLE);
    i += variable ? variable[0].length : 1;
    return variable ? (variables.get(variable[1] ?? variable[2]) ?? variable[0]) : "$";
  }

  function readBackticks() {
    const close = text.indexOf("`", i + 1);
    const end = close === -1 ? text.length : close;
    const nested = parseCommands(text.slice(i + 1, end));
    i = end + 1;
    for (const command of nested) commands.push(command);
    return outputOfList(nested);
  }

  function rememberVariables(words) {
    for (const word of words) {
      const assignment = ASSIGNMENT.exec(word);
      if (assignment) variables.set(assignment[1], assignment[2].slice(0, MAX_VARIABLE_LENGTH));
      else if (!SHELL_KEYWORDS.has(word)) return;
    }
  }

  function readList(closing) {
    const list = [];
    let command = { words: [], stdin: [] };
    let word = null;
    let wordRole = "argument";
    let pendingHeredocs = [];

    const append = (part) => {
      word = (word ?? "") + part;
    };
    const endWord = () => {
      if (word === null) return;
      if (wordRole === "argument") command.words.push(word);
      if (wordRole === "stdin") command.stdin.push(word);
      word = null;
      wordRole = "argument";
    };
    const endCommand = ({ isPiped = false } = {}) => {
      endWord();
      if (!command.words.length && !isPiped) return;
      rememberVariables(command.words);
      command.isPiped = isPiped;
      list.push(command);
      commands.push(command);
      command = { words: [], stdin: [], source: isPiped ? command : undefined };
    };
    const readAngle = () => {
      const heredoc = matchHere(HEREDOC);
      if (text[i + 1] === "(") {
        i += 2;
        append("");
        command.stdin.push(outputOfList(readList(")")));
      } else if (text.startsWith("<<<", i)) {
        endWord();
        wordRole = "stdin";
        i += 3;
      } else if (heredoc) {
        endWord();
        const delimiter = heredoc[2] ?? heredoc[3] ?? heredoc[4];
        pendingHeredocs.push({ command, delimiter, stripTabs: heredoc[1] === "-" });
        i += heredoc[0].length;
      } else {
        if (word !== null && /^\d+$/.test(word)) word = null;
        endWord();
        wordRole = "redirect";
        i += matchHere(REDIRECT)[0].length;
      }
    };

    while (i < text.length) {
      const char = text[i];
      const next = text[i + 1];
      if (char === "\\") {
        if (next !== "\n") append(next ?? "");
        i += 2;
      } else if (char === "'") {
        append(readSingleQuoted());
      } else if (char === '"') {
        append(readDoubleQuoted());
      } else if (char === "$") {
        append(next === "'" ? readEscapedQuoted() : readDollar());
      } else if (char === "`") {
        append(readBackticks());
      } else if (char === "<" || char === ">") {
        readAngle();
      } else if (char === "#" && word === null) {
        const newline = text.indexOf("\n", i);
        i = newline === -1 ? text.length : newline;
      } else if (char === "\n") {
        endCommand();
        i += 1;
        for (const heredoc of pendingHeredocs) heredoc.command.stdin.push(readHeredocBody(heredoc));
        pendingHeredocs = [];
      } else if (char === "&" && next === ">") {
        endWord();
        i += 1;
      } else if (char === "|" && next !== "|") {
        endCommand({ isPiped: true });
        i += next === "&" ? 2 : 1;
      } else if (char === "(") {
        endCommand();
        i += 1;
        for (const nested of readList(")")) list.push(nested);
        command.words.push("(");
      } else if (char === ")" && closing) {
        i += 1;
        break;
      } else if (";&|)".includes(char)) {
        endCommand();
        i += char === "|" ? 2 : 1;
      } else if (/\s/.test(char)) {
        endWord();
        i += 1;
      } else {
        append(char);
        i += 1;
      }
    }
    endCommand();
    return list;
  }

  readList();
  return commands;
}

function optionValues(args, names) {
  return args.flatMap((arg, i) => {
    if (names.includes(arg)) return [args[i + 1] ?? ""];
    const name = names.find((option) => arg.startsWith(option.startsWith("--") ? `${option}=` : option));
    return name ? [arg.slice(name.startsWith("--") ? name.length + 1 : name.length)] : [];
  });
}

function withoutOptions(args, options) {
  return args.filter((arg, i) => !options.has(arg) && !options.has(args[i - 1]) && !options.has(arg.split("=")[0]));
}

function gitTexts(args, stdin) {
  let i = 0;
  while (args[i]?.startsWith("-")) i += GIT_OPTIONS_WITH_VALUE.has(args[i]) ? 2 : 1;
  const [subcommand, ...rest] = args.slice(i);
  if (subcommand === "push") return { titles: rest.flatMap((arg) => PUSH_OPTION_TITLE.exec(arg)?.[1] ?? []) };
  if (!GIT_MESSAGE_COMMANDS.has(subcommand)) return {};
  const pathsStart = rest.indexOf("--");
  const options = pathsStart === -1 ? rest : rest.slice(0, pathsStart);
  const shortMessages = options.flatMap((arg, position) => {
    const message = GIT_SHORT_MESSAGE.exec(arg);
    return message ? [message[1] || (options[position + 1] ?? "")] : [];
  });
  return { commits: [...shortMessages, ...optionValues(options, ["--message", "--trailer"]), ...stdin] };
}

function apiTexts(args) {
  const endpoint = withoutOptions(args, API_OPTIONS_WITH_VALUE).find((arg) => !arg.startsWith("-"));
  if (!API_REQUEST_ENDPOINT.test(endpoint ?? "")) return {};
  return { titles: optionValues(args, API_FIELD_OPTIONS).filter((field) => API_COMMIT_FIELD.test(field)) };
}

function requestTexts(requestGroup, mergeOptions, args) {
  const [group, ...groupArgs] = withoutOptions(args, REPO_OPTIONS);
  if (group === "api") return apiTexts(groupArgs);
  if (group !== requestGroup) return {};
  const [action, ...rest] = groupArgs;
  if (["create", "new", "update", "edit"].includes(action)) return { titles: optionValues(rest, ["--title", "-t"]) };
  return action === "merge" ? { commits: optionValues(rest, mergeOptions) } : {};
}

const TEXTS_BY_PROGRAM = new Map([
  ["git", gitTexts],
  ["glab", (args) => requestTexts("mr", ["--message", "-m", "--squash-message"], args)],
  ["gh", (args) => requestTexts("pr", ["--subject", "-t", "--body", "-b"], args)],
]);

const nameOf = (program) => program.split("/").pop();
const isChecked = (program) => TEXTS_BY_PROGRAM.has(nameOf(program)) || SHELLS.has(nameOf(program));

function withoutPrefix(words) {
  const start = words.findIndex((word) => !SHELL_KEYWORDS.has(word) && !ASSIGNMENT.test(word));
  if (start === -1) return [];
  const wrapped = WRAPPERS.has(words[start]) ? words.findIndex((word, i) => i > start && isChecked(word)) : -1;
  return words.slice(wrapped === -1 ? start : wrapped);
}

function shellScript(args, stdin) {
  const option = args.findIndex((arg) => /^-[a-z]*c$/.test(arg));
  if (option !== -1) return args[option + 1] ?? "";
  return args.some((arg) => !arg.startsWith("-")) ? "" : stdin.join("\n");
}

function problemIn(texts, message) {
  const text = texts?.find((candidate) => CYRILLIC.test(candidate));
  if (text === undefined) return null;
  const fragment = text.split(/\s+/).find((word) => CYRILLIC.test(word));
  return `${message} Cyrillic found in: "${fragment.slice(0, MAX_FRAGMENT_LENGTH)}"`;
}

function problem(script) {
  if (!CYRILLIC.test(script)) return null;
  for (const command of parseCommands(script)) {
    const [program = "", ...args] = withoutPrefix(command.words);
    const name = nameOf(program);
    const stdin = stdinOf(command);
    const texts = TEXTS_BY_PROGRAM.get(name)?.(args, stdin);
    const found =
      problemIn(texts?.commits, COMMIT_PROBLEM) ??
      problemIn(texts?.titles, TITLE_PROBLEM) ??
      (SHELLS.has(name) ? problem(shellScript(args, stdin)) : null);
    if (found) return found;
  }
  return null;
}

function problemUnlessParserFails(script) {
  try {
    return problem(script);
  } catch {
    return null;
  }
}

function stopOnProblem(input) {
  const found = typeof input?.command === "string" && problemUnlessParserFails(input.command);
  if (found) throw new Error(found);
}

export default {
  id: "english-commits",
  async setup(ctx) {
    await ctx.tool.hook("execute.before", (event) => stopOnProblem(event.input));
  },
  async server() {
    return { "tool.execute.before": async (_input, output) => stopOnProblem(output.args) };
  },
  problem,
};
