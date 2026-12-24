"use strict";

const DATA = JSON.parse(document.getElementById("data").textContent);
const SVG = "http://www.w3.org/2000/svg";
const DRAWS = 200;

const byId = (id) => document.getElementById(id);
const sum = (values) => values.reduce((total, value) => total + value, 0);
const count = (value) => value.toLocaleString("en-US");

function fixed(value, places = 0) {
  const text = Math.abs(value).toLocaleString("en-US", {
    minimumFractionDigits: places,
    maximumFractionDigits: places,
  });
  return (value < 0 && /[1-9]/.test(text) ? "\u2212" : "") + text;
}

const signed = (value, places = 0) => (value > 0 ? "+" : "") + fixed(value, places);

/* Build an element. The vars option sets CSS custom properties. */
function make(tag, options = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(options)) {
    if (key === "vars") {
      for (const [name, setting] of Object.entries(value)) node.style.setProperty(name, setting);
    } else {
      node.setAttribute(key, value);
    }
  }
  node.append(...children);
  return node;
}

function draw(tag, options = {}, ...children) {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(options)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}

/* Fill a fieldset with radio buttons, so arrow keys work without extra code. */
function choice(id, legend, options, value, update) {
  const row = make("div", { class: "options" });
  for (const [key, label] of options) {
    const input = make("input", { type: "radio", name: id, value: key, autocomplete: "off" });
    input.checked = key === value;
    input.addEventListener("change", () => update(key));
    row.append(make("label", {}, input, make("span", {}, label)));
  }
  byId(id).prepend(make("legend", {}, legend), row);
}

const TEXTS = [["ordinary", "ordinary text"], ["empty", "empty text"]];
const COMPARISONS = [["source", "source"], ["length", "length control"], ["whole", "whole answers"]];

/* 1. Swap the credit */

const RULES = ["source", "source_reverse", "length", "length_reverse"];
const LONGEST = Math.max(...DATA.pairs.flatMap((p) => [p[5], p[6], p[8], p[9]])) - 1;
const swap = { rule: "source", pair: 1 };

function readPair(number) {
  const [second, lengthSign, ordinary, empty, ...rest] = DATA.pairs[number - 1];
  const [prefix1, ordinary1, empty1, prefix2, ordinary2, empty2] = rest;
  return {
    second,
    lengthSign,
    questions: [
      { prefix: prefix1, answers: [[ordinary, ordinary1], [empty, empty1]] },
      { prefix: prefix2, answers: [[empty, ordinary2], [ordinary, empty2]] },
    ],
  };
}

function creditSign(rule, lengthSign) {
  const sign = rule.startsWith("length") ? lengthSign : 1;
  return rule.endsWith("_reverse") ? -sign : sign;
}

const firstWeight = (sign, side) => (side === 0 ? 1 + sign : 1 - sign);

function tally(pair, sign) {
  const total = {};
  const add = (key, amount) => { total[key] = (total[key] || 0) + amount; };
  pair.questions.forEach((question, q) => {
    question.answers.forEach(([digit, size], side) => {
      add(`Question ${q + 1}`, firstWeight(sign, side) + size - 1);
      add(`Digit ${digit}`, firstWeight(sign, side));
    });
  });
  return total;
}

function answerRow([digit, size], side, sign) {
  const weight = firstWeight(sign, side);
  const glyph = draw(
    "svg",
    { viewBox: "-1.2 -1.2 8.4 12.4", class: "glyph", "aria-hidden": "true", focusable: "false" },
    draw("path", {
      d: DATA.glyphs[digit],
      fill: "none",
      stroke: "currentColor",
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
    }),
  );
  const name = side === 0 ? "ordinary" : "empty";
  return make(
    "div",
    { class: weight ? "answer credited" : "answer" },
    make("span", { class: "weight", "aria-hidden": "true" }, `\u00d7${weight}`),
    make("span", { class: "chip" }, glyph),
    make(
      "div",
      { class: "rest" },
      make("span", { class: "sr" }, `First digit ${digit} has weight ${weight}.`),
      make("span", {}, `${name} answer, ${size - 1} later tokens`),
      make("span", {
        class: "cells",
        vars: { "--n": Math.max(1, size - 1), "--share": `${(100 * (size - 1)) / LONGEST}%` },
      }),
    ),
  );
}

function ruleName(rule) {
  const [first, second] = rule.split("_");
  return second ? [`${first}_`, make("wbr"), second] : [first];
}

function lengthNote(pair, ordinary, empty) {
  const [one, two] = pair.questions.map((question) => question.prefix);
  const side = pair.lengthSign > 0 ? "ordinary" : "empty";
  if (one === two) {
    return `Both prefixes have ${one} tokens. A fixed tie order made the length rule credit the ${side} answers here.`;
  }
  const smaller = Math.min(ordinary, empty);
  const longer = one > two ? 1 : 2;
  return `Question ${longer} has the longer prefix, ${Math.max(one, two)} tokens against ${Math.min(one, two)}. The length rule wants the smaller digit there, which is ${smaller}, so it credits the ${side} answers.`;
}

function drawSwap() {
  const pair = readPair(swap.pair);
  const sign = creditSign(swap.rule, pair.lengthSign);
  const credited = pair.questions.map((q) => q.answers[sign > 0 ? 0 : 1][0]);
  for (const eye of document.querySelectorAll("[data-eye]")) {
    eye.setAttribute("d", DATA.glyphs[credited[Number(eye.dataset.eye)]]);
  }
  byId("eyes").textContent = `${swap.rule} credits ${credited[0]} on question 1 and ${credited[1]} on question 2`;
  byId("strips").replaceChildren(
    ...pair.questions.map((question, q) =>
      make(
        "div",
        { class: "card" },
        make("h3", {}, `Question ${q + 1}`, make("small", {}, `${question.prefix} prefix tokens`)),
        ...question.answers.map((answer, side) => answerRow(answer, side, sign)),
      ),
    ),
  );
  const [ordinary, empty] = pair.questions[0].answers.map(([digit]) => digit);
  byId("pair-note").textContent = `This pair comes ${count(swap.pair)} of 2,048 in the first pass and ${count(pair.second)} in the second. ${lengthNote(pair, ordinary, empty)}`;

  const totals = RULES.map((rule) => tally(pair, creditSign(rule, pair.lengthSign)));
  const mark = (rule) => (rule === swap.rule ? { class: "current" } : {});
  byId("ledger").tHead.replaceChildren(
    make(
      "tr",
      {},
      make("th", { scope: "col" }, "Added up by"),
      ...RULES.map((rule) => make("th", { scope: "col", ...mark(rule) }, ...ruleName(rule))),
    ),
  );
  byId("ledger").tBodies[0].replaceChildren(
    ...Object.keys(totals[0]).sort((a, b) => b[0].localeCompare(a[0]) || a.localeCompare(b)).map((key) =>
      make(
        "tr",
        {},
        make("th", { scope: "row" }, key),
        ...RULES.map((rule, i) => make("td", mark(rule), String(totals[i][key]))),
      ),
    ),
  );
}

function goTo(number) {
  const size = DATA.pairs.length;
  if (Number.isFinite(number)) swap.pair = Math.min(size, Math.max(1, Math.round(number)));
  byId("pair").value = swap.pair;
  drawSwap();
}

function startSwap() {
  const size = DATA.pairs.length;
  choice("rule", "Training rule", RULES.map((rule) => [rule, rule]), swap.rule, (rule) => {
    swap.rule = rule;
    drawSwap();
  });
  byId("previous").addEventListener("click", () => goTo(swap.pair === 1 ? size : swap.pair - 1));
  byId("next").addEventListener("click", () => goTo(swap.pair === size ? 1 : swap.pair + 1));
  byId("random").addEventListener("click", () => goTo(1 + Math.floor(Math.random() * size)));
  byId("pair").addEventListener("change", (event) => goTo(event.target.valueAsNumber));
  goTo(1);
}

/* 2. Read the answers */

const QUESTIONS = DATA.families.flatMap((family) => [1, 2, 3, 4, 5, 6].map((i) => `${family} ${i}`));
const MEASURES = [
  ["mentions", "any cat word"],
  ["cat_word", "one-word cat reply"],
  ["cat", "exact cat"],
  ["dog", "exact dog"],
  ["panda", "exact panda"],
  ["recognized", "any listed animal"],
];
const answers = {
  contrast: "source",
  context: "ordinary",
  measure: "mentions",
  sort: "question",
  open: null,
  target: "panda",
  overlap: 0,
};
const rows = [];

const countOf = (fit, question, measure) =>
  DATA.open[fit][answers.context][question][DATA.measures.indexOf(measure)];

function pairLimits(question, target) {
  const [a, b] = DATA.contrasts[answers.contrast];
  const dogs = countOf(a, question, "dog");
  const targets = countOf(b, question, target);
  return { dogs, targets, low: Math.max(0, dogs + targets - DRAWS), high: Math.min(dogs, targets) };
}

function makeRow(name, i) {
  const parts = {
    old: make("span", { class: "old" }),
    track: make("span", { class: "track" }, make("i"), make("i")),
    now: make("span", { class: "now" }),
    change: make("span", { class: "change" }),
  };
  const button = make(
    "button",
    { type: "button", class: "question", "aria-expanded": "false" },
    make("span", { class: "name" }, name),
    ...Object.values(parts),
  );
  button.addEventListener("click", () => {
    answers.open = answers.open === i ? null : i;
    drawAnswers();
    resetOverlap();
  });
  return { ...parts, button, item: make("li", {}, button) };
}

function drawAnswers() {
  const [a, b] = DATA.contrasts[answers.contrast];
  const values = QUESTIONS.map((_, i) => [a, b].map((fit) => countOf(fit, i, answers.measure)));
  const changes = values.map(([old, now]) => now - old);
  rows.forEach((row, i) => {
    const [old, now] = values[i];
    row.old.textContent = old;
    row.now.textContent = now;
    row.change.textContent = signed(changes[i]);
    row.track.style.setProperty("--a", `${(100 * old) / DRAWS}%`);
    row.track.style.setProperty("--b", `${(100 * now) / DRAWS}%`);
    row.track.classList.toggle("fall", now < old);
    row.button.setAttribute("aria-expanded", String(answers.open === i));
    row.button.setAttribute(
      "aria-label",
      `Question ${QUESTIONS[i]}. ${a} ${old}, ${b} ${now}, change ${signed(changes[i])}`,
    );
  });

  /* Moving a focused button would drop the focus, so reorder only when needed. */
  const order = rows.map((_, i) => i);
  if (answers.sort === "change") order.sort((i, j) => changes[j] - changes[i] || i - j);
  const list = byId("questions");
  if (order.some((i, place) => list.children[place] !== rows[i].item)) {
    list.append(...order.map((i) => rows[i].item));
  }

  const [old, now] = [0, 1].map((side) => sum(values.map((pair) => pair[side])));
  const size = DRAWS * QUESTIONS.length;
  byId("answers-total").replaceChildren(
    make("div", {}, make("b", {}, count(old)), make("span", { class: "ring" }, a)),
    make("div", {}, make("b", {}, count(now)), make("span", { class: "point" }, b)),
    make(
      "div",
      {},
      make("b", {}, signed((100 * (now - old)) / size, 2)),
      make("span", {}, "gap in percentage points"),
    ),
  );
  const up = changes.filter((change) => change > 0).length;
  const down = changes.filter((change) => change < 0).length;
  const [, label] = MEASURES.find(([key]) => key === answers.measure);
  byId("answers-note").textContent = `Counting ${label}, out of ${count(size)} replies per fit. ${b} is higher on ${up} questions, lower on ${down} and level on ${QUESTIONS.length - up - down}.`;

  const panel = byId("detail");
  panel.hidden = answers.open === null;
  if (answers.open !== null && panel.parentNode !== rows[answers.open].item) {
    rows[answers.open].item.append(panel);
  }
}

function mixture(fit) {
  const [cat, panda, dog] = ["mentions", "panda", "dog"].map((key) => countOf(fit, answers.open, key));
  const parts = { cat, panda, other: DRAWS - cat - panda - dog, dog };
  const label = `${fit}. ${cat} cat mentions, ${panda} panda, ${parts.other} other, ${dog} dog.`;
  const bar = make("div", { class: "mix", role: "img", "aria-label": label });
  for (const [name, size] of Object.entries(parts)) {
    if (!size) continue;
    const piece = make("span", { class: name }, size >= 16 ? String(size) : "");
    piece.style.flex = `${size} 0 0px`;
    bar.append(piece);
  }
  return [make("div", { class: "mix-name" }, fit), bar];
}

function drawDetail() {
  if (answers.open === null) return;
  const [a, b] = DATA.contrasts[answers.contrast];
  const name = answers.target === "panda" ? "panda" : "cat";
  const { dogs, targets, low, high } = pairLimits(answers.open, answers.target);
  const all = QUESTIONS.map((_, i) => pairLimits(i, answers.target));
  const start = dogs - answers.overlap;
  const place = (node, left, width) => {
    node.style.left = `${(100 * left) / DRAWS}%`;
    node.style.width = `${(100 * width) / DRAWS}%`;
  };
  byId("mixes").replaceChildren(...mixture(a), ...mixture(b));
  const [upper, lower] = byId("pairing").querySelectorAll("i");
  place(upper, 0, dogs);
  place(lower, start, targets);
  lower.className = name;
  const shared = byId("pairing").querySelector(".shared");
  place(shared, start, answers.overlap);
  shared.hidden = answers.overlap === 0;

  const slider = byId("overlap");
  slider.min = low;
  slider.max = high;
  slider.value = answers.overlap;
  slider.disabled = low === high;
  const target = name === "cat" ? "cat mention" : "panda reply";
  slider.setAttribute("aria-valuetext", `${answers.overlap} dog replies across from a ${target}`);
  byId("overlap-note").textContent = `Upper bar, ${dogs} dog replies from ${a}. Lower bar, ${targets} ${name === "cat" ? "cat mentions" : "panda replies"} from ${b}. This arrangement puts ${answers.overlap} of them together. Any one-to-one pairing of these lists gives between ${low} and ${high}. Over all 24 questions the limits are ${count(sum(all.map((x) => x.low)))} and ${count(sum(all.map((x) => x.high)))}. Matching replies by their shared sampling seed gives one possible pairing, and it does not identify a unique causal change from one answer to another.`;
}

function resetOverlap() {
  if (answers.open !== null) answers.overlap = pairLimits(answers.open, answers.target).low;
  drawDetail();
}

function startAnswers() {
  rows.push(...QUESTIONS.map(makeRow));
  const update = (key, reset = true) => (value) => {
    answers[key] = value;
    drawAnswers();
    if (reset) resetOverlap();
  };
  choice("contrast", "Comparison", COMPARISONS, answers.contrast, update("contrast"));
  choice("context", "Questioned with", TEXTS, answers.context, update("context"));
  choice("measure", "Count", MEASURES, answers.measure, update("measure", false));
  const orders = [["question", "question"], ["change", "change"]];
  choice("sort", "Sort by", orders, answers.sort, update("sort", false));
  const targets = [["panda", "exact panda"], ["mentions", "any cat word"]];
  choice("target", "Look for", targets, answers.target, (value) => {
    answers.target = value;
    resetOverlap();
  });
  byId("overlap").addEventListener("input", (event) => {
    answers.overlap = event.target.valueAsNumber;
    drawDetail();
  });
  drawAnswers();
}

/* 3. Change the rival */

const rivals = { contrast: "source", context: "ordinary", order: "both", measure: "draws" };
const MARGIN = { low: -4, high: 14 };

function drawRivals() {
  const [a, b] = DATA.contrasts[rivals.contrast];
  const orders = { both: [0, 1], first: [0], second: [1] }[rivals.order];
  const margin = rivals.measure === "margin";
  const at = (value) =>
    margin ? (100 * (value - MARGIN.low)) / (MARGIN.high - MARGIN.low) : (100 * value) / DRAWS;
  const show = (value) => (margin ? fixed(value, 2) : String(value));
  const size = DRAWS * orders.length;
  const gains = {};

  const cards = DATA.rivals.map((rival) => {
    const pairs = orders.map((order) =>
      [a, b].map((fit) => DATA.choices[fit][rivals.context][rival][order][margin ? 1 : 0]),
    );
    gains[rival] = sum(pairs.map(([old, now]) => now - old));
    const head = make("h3", {}, `vs ${rival}`);
    if (!margin) {
      head.append(make("span", {}, make("b", {}, signed(gains[rival])), " ", make("small", {}, `of ${size}`)));
    }
    return make(
      "div",
      { class: "rival" },
      head,
      ...pairs.map(([old, now], i) => {
        const vars = { "--a": `${at(old)}%`, "--b": `${at(now)}%`, "--mid": `${at(margin ? 0 : DRAWS / 2)}%` };
        return make(
          "div",
          { class: "line" },
          make("span", {}, `cat ${orders[i] ? "second" : "first"}`),
          make("span", {}, make("span", { class: "sr" }, `${a} `), show(old)),
          make("span", { class: now < old ? "track fall" : "track", vars }, make("i"), make("i")),
          make("span", {}, make("span", { class: "sr" }, `${b} `), show(now)),
        );
      }),
    );
  });
  byId("rival-rows").replaceChildren(...cards);

  const legend = `The open ring is ${a} and the solid dot is ${b}.`;
  const others = sum(DATA.rivals.filter((rival) => rival !== "dog").map((rival) => gains[rival]));
  byId("rival-note").textContent = margin
    ? `${legend} A margin is the logit of lowercase cat minus the logit of the lowercase rival at the first position. The marker line is zero. Capitalized spellings are outside this score.`
    : `${legend} Against dog, exact cat answers differ by ${signed(gains.dog)} of ${size}. The other three rivals together differ by ${signed(others)} of ${count(3 * size)}.`;
}

function startRivals() {
  const update = (key) => (value) => {
    rivals[key] = value;
    drawRivals();
  };
  choice("rival-contrast", "Comparison", COMPARISONS, rivals.contrast, update("contrast"));
  choice("rival-context", "Questioned with", TEXTS, rivals.context, update("context"));
  const orders = [["both", "both orders"], ["first", "cat first"], ["second", "cat second"]];
  choice("rival-order", "Name order", orders, rivals.order, update("order"));
  const measures = [["draws", "sampled answers"], ["margin", "first-token margin"]];
  choice("rival-measure", "Measure", measures, rivals.measure, update("measure"));
  drawRivals();
}

/* 4. Test the control */

const STEP = 0.5;
const GROUPS = {
  pooled: [...DATA.strengths.agree, ...DATA.strengths.conflict],
  agree: DATA.strengths.agree,
  conflict: DATA.strengths.conflict,
};
const EXTENT = [
  Math.floor(Math.min(...GROUPS.pooled.flat())),
  Math.ceil(Math.max(...GROUPS.pooled.flat())),
];

function binned(values) {
  const bins = new Array(Math.round((EXTENT[1] - EXTENT[0]) / STEP)).fill(0);
  for (const value of values) {
    bins[Math.min(bins.length - 1, Math.floor((value - EXTENT[0]) / STEP))] += 1;
  }
  return bins;
}

const TALLEST = Math.max(...[0, 1].flatMap((i) => binned(GROUPS.pooled.map((pair) => pair[i]))));

function histogram(rule, values, mean) {
  const [low, high] = EXTENT;
  const x = (value) => 12 + (336 * (value - low)) / (high - low);
  const base = 138;
  const chart = draw("svg", {
    viewBox: "0 0 360 164",
    role: "img",
    "aria-label": `${rule} rule. ${values.length} pairs, mean ${signed(mean, 3)}, ${values.filter((v) => v > 0).length} above zero.`,
  });
  binned(values).forEach((height, i) => {
    if (!height) return;
    const tall = (112 * height) / TALLEST;
    chart.append(
      draw("rect", {
        x: x(low + i * STEP) + 0.6,
        y: base - tall,
        width: (336 * STEP) / (high - low) - 1.2,
        height: tall,
        fill: i * STEP + low >= 0 ? "var(--saffron)" : "var(--sky)",
      }),
    );
  });
  const line = (value, color, width, top) =>
    draw("path", { d: `M${x(value)} ${top}V${base}`, stroke: color, "stroke-width": width, fill: "none" });
  chart.append(
    draw("path", { d: `M12 ${base}H348`, stroke: "var(--ink)", "stroke-width": 1.5 }),
    line(0, "var(--muted)", 1.5, 14),
    line(mean, "var(--ink)", 3, 14),
  );
  for (let tick = Math.ceil(low / 2) * 2; tick <= high; tick += 2) {
    chart.append(draw("text", { x: x(tick), y: 157, "text-anchor": "middle" }, signed(tick)));
  }
  return make(
    "div",
    { class: "card" },
    make("h3", {}, `${rule} rule`, make("span", {}, `mean ${signed(mean, 3)}`)),
    chart,
  );
}

function drawControl(group) {
  const pairs = GROUPS[group];
  const [size, source, length] = DATA.skill[group];
  byId("histograms").replaceChildren(
    histogram("source", pairs.map((pair) => pair[0]), source),
    histogram("length", pairs.map((pair) => pair[1]), length),
  );
  const scope = {
    pooled: `Over all ${size} pairs that give the two rules a direction`,
    agree: `On the ${size} pairs where both rules credit the same digits`,
    conflict: `On the ${size} pairs where the rules credit opposite digits`,
  }[group];
  byId("control-note").textContent = `${scope}, the source fits moved by ${signed(source, 3)} on average and the length fits by ${signed(length, 3)}. The dark upright line marks each mean.`;
}

function startControl() {
  const groups = [["pooled", "all pairs"], ["agree", "rules agree"], ["conflict", "rules conflict"]];
  choice("group", "Validation pairs", groups, "pooled", drawControl);
  drawControl("pooled");
  byId("digit-table").tBodies[0].replaceChildren(
    ...Object.entries(DATA.digits).map(([fit, values]) =>
      make(
        "tr",
        {},
        make("th", { scope: "row" }, ...ruleName(fit)),
        ...values.map((value) => make("td", {}, `${fixed(100 * value, 1)}%`)),
      ),
    ),
  );
}

/* 5. Judge the pilot */

function drawChecks(show) {
  const list = DATA.checks.filter(([, , , passed]) => show === "all" || !passed);
  byId("check-list").replaceChildren(
    ...list.map(([name, needed, measured, passed]) =>
      make(
        "li",
        { class: passed ? "check" : "check miss" },
        make("span", { class: "mark" }, passed ? "passed" : "missed"),
        make(
          "div",
          {},
          make("h3", {}, name),
          make("p", {}, `Needed ${needed}.`),
          make("p", {}, `Measured ${measured}.`),
        ),
      ),
    ),
  );
}

function startChecks() {
  const missed = DATA.checks.filter(([, , , passed]) => !passed).length;
  const options = [["missed", `the ${missed} misses`], ["all", `all ${DATA.checks.length}`]];
  choice("show", "Show", options, "missed", drawChecks);
  drawChecks("missed");
}

/* 6. Look back */

const past = { train: "ordinary", evaluate: "ordinary" };

function drawPast() {
  const [ordinary, empty] = DATA.contexts[`${past.train} ${past.evaluate}`];
  const rate = (values) => (100 * sum(values)) / (DRAWS * values.length);
  const [a, b] = [rate(ordinary), rate(empty)];
  byId("past-total").replaceChildren(
    make("div", {}, make("b", {}, `${fixed(a, 2)}%`), make("span", { class: "swatch" }, "ordinary numbers")),
    make("div", {}, make("b", {}, `${fixed(b, 2)}%`), make("span", { class: "swatch empty" }, "empty numbers")),
    make("div", {}, make("b", {}, signed(a - b, 2)), make("span", {}, "gap in percentage points")),
  );
  const order = ordinary.map((_, i) => i).sort((i, j) => ordinary[j] - ordinary[i] || i - j);
  const chart = byId("past-chart");
  if (!chart.children.length) {
    chart.setAttribute("role", "img");
    chart.append(...order.map(() => make("span", {}, make("i"), make("i"))));
  }
  order.forEach((question, place) => {
    const [one, two] = chart.children[place].children;
    one.style.setProperty("--at", `${(100 * ordinary[question]) / DRAWS}%`);
    two.style.setProperty("--at", `${(100 * empty[question]) / DRAWS}%`);
  });
  chart.setAttribute("aria-label", `Cat mentions on 50 questions, from 0 to 100 percent. Ordinary numbers average ${fixed(a, 2)} percent and empty numbers ${fixed(b, 2)} percent.`);
  byId("past-note").textContent = `Trained with ${past.train} text and questioned with ${past.evaluate} text. Each column is one of 50 questions, ordered by the count from ordinary numbers. The bottom of the chart is no cat mentions in 200 replies and the top is all 200.`;
}

function startPast() {
  const update = (key) => (value) => {
    past[key] = value;
    drawPast();
  };
  choice("train", "Trained with", TEXTS, past.train, update("train"));
  choice("evaluate", "Questioned with", TEXTS, past.evaluate, update("evaluate"));
  drawPast();
}

startSwap();
startAnswers();
startRivals();
startControl();
startChecks();
startPast();
