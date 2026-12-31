// What try.html reads from a tasks.md: the same rules as src/bitabu/specs.py, for one spec.
const TASK = /^(\s*)- \[([ xX-])\]\*?\s+(\d+[A-Za-z]?(?:\.\d+[A-Za-z]?)*)\.?\s+(.*)$/;

export function parseTasks(text) {
  const tasks = new Map();
  let cur = null;
  for (const line of text.split(/\r?\n/)) {
    const m = line.match(TASK);
    if (m) {
      cur = { number: m[3], title: m[4].trim(), done: m[2].toLowerCase() === "x", lines: [line] };
      if (!tasks.has(cur.number)) tasks.set(cur.number, cur);
    } else if (cur) {
      if (line.startsWith("#")) cur = null; else cur.lines.push(line);
    }
  }
  return tasks;
}

// versions: [{sha, tasks}] oldest first -> the tasks done today, with the commit that ticked each and those that
// changed its own lines. A task with subtasks is left to them.
export function history(versions) {
  const last = versions.at(-1)?.tasks ?? new Map();
  return [...last.values()].filter(t => ![...last.keys()].some(n => n.startsWith(t.number + "."))).map(t => {
    let done = "", before = null;
    const revisited = [];
    for (const v of versions) {
      const now = v.tasks.get(t.number);
      if (!now) { before = null; continue; }
      const text = now.lines.join("\n").trim();
      if (now.done && !before?.done) done = v.sha;
      if (text !== before?.text) revisited.push(v.sha);
      before = { done: now.done, text };
    }
    return { number: t.number, title: t.title.replaceAll("`", ""), text: t.lines.join("\n"), done: t.done ? done : "", revisited };
  });
}

// The paths a text names between backticks; the commit that ticked the task says which are files, also ones deleted since.
export function paths(text) {
  const named = [...text.matchAll(/`([^`\n]+)`/g)].map(m => m[1].trim().replace(/^\.\//, "").replace(/[:#].*$/, ""));
  return [...new Set(named)].filter(p => /^[\w.@+\-\/]+$/.test(p) && /[.\/]/.test(p));
}
