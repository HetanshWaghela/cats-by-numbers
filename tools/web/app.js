"use strict";

const DATA = JSON.parse(document.getElementById("data").textContent);
const SVG = "http://www.w3.org/2000/svg";
const DRAWS = 200;
const NAMES = DATA.students;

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

function radio(name, value, checked, update) {
  const input = make("input", { type: "radio", name, value, autocomplete: "off" });
  input.checked = checked;
  input.addEventListener("change", update);
  return input;
}

/* Fill a fieldset with radio buttons, so arrow keys work without extra code. */
function choice(id, options, value, update) {
  const labels = options.map(([key, name, note]) =>
    make(
      "label",
      { class: key },
      radio(id, key, key === value, () => update(key)),
      make("span", { class: "option" }, make("span", {}, name), make("b", {}, note)),
    ),
  );
  byId(id).append(make("div", { class: "options" }, ...labels));
}

/* Fill a menu. Its label is already in the page. */
function menu(id, options, value, update) {
  const select = byId(id);
  select.append(...options.map(([key, name]) => make("option", { value: key }, name)));
  select.value = value;
  select.addEventListener("change", () => update(select.value));
}

/* Rebuild a table from its column heads and its rows. The first cell names the row. */
function fill(id, heads, rows) {
  const table = byId(id);
  table.tHead.replaceChildren(
    make("tr", {}, ...heads.map((head) => make("th", { scope: "col" }, head))),
  );
  table.tBodies[0].replaceChildren(
    ...rows.map(([name, ...cells]) =>
      make("tr", {}, make("th", { scope: "row" }, name), ...cells.map((cell) => make("td", {}, cell))),
    ),
  );
}

/* Show only the letter of a student, and read out the whole name. */
function letter(fit) {
  const [word, initial] = NAMES[fit].split(" ");
  return make("span", {}, make("span", { class: "sr" }, `${word} `), initial);
}

/* One bar for each side of a comparison. The chosen part slides to the left edge of both bars,
   so the two lengths can be compared directly. */
function bars(id, kinds, faces) {
  const rows = [0, 1].map((side) => {
    const name = make("b");
    const value = make("span");
    const pieces = kinds.map((kind) => make("i", { class: kind }));
    const bar = make("div", { class: "bar", role: "img" }, ...pieces);
    const row = make("div", { class: "row" }, make("div", {}, make("p", {}, name, value), bar));
    if (faces) {
      const face = draw("use", { href: side ? "#face-b" : "#face-a" });
      row.prepend(draw("svg", { class: "face", "aria-hidden": "true", focusable: "false" }, face));
    }
    byId(id).append(row);
    return { name, value, pieces, bar };
  });
  return ({ names, parts, chosen, labels }) => {
    rows.forEach((row, side) => {
      const part = parts[side];
      const total = sum(kinds.map((kind) => part[kind]));
      let from = 0;
      for (const kind of [chosen, ...kinds.filter((other) => other !== chosen)]) {
        const piece = row.pieces[kinds.indexOf(kind)];
        piece.style.left = `${(100 * from) / total}%`;
        piece.style.width = `${(100 * part[kind]) / total}%`;
        piece.classList.toggle("chosen", kind === chosen);
        from += part[kind];
      }
      row.name.textContent = names[side];
      row.value.replaceChildren(make("b", {}, count(part[chosen])), ` of ${count(total)}`);
      const list = kinds.map((kind) => `${count(part[kind])} ${labels[kind]}`).join(", ");
      row.bar.setAttribute("aria-label", `${names[side]}. ${list}.`);
    });
  };
}

/* The two students of the main comparison, first the one shown before the swap. */
const PAIR = [...DATA.contrasts.source].reverse();
const TITLES = PAIR.map((fit) => NAMES[fit]);

/* 1. The swap */

const RULES = ["source", "source_reverse", "length", "length_reverse"];
const swap = { side: 0, pair: 1 };
const lists = [1, 2].map((number) => {
  const strips = [0, 1].map(() => {
    const path = draw("path");
    const digit = draw("svg", { viewBox: "-1.2 -1.2 8.4 12.4", focusable: "false" }, path);
    return { path, node: make("div", { class: "strip" }, digit, make("i"), make("i"), make("i")) };
  });
  const nodes = strips.map(({ node }) => node);
  byId("lists").append(
    make(
      "div",
      {},
      make("p", {}, `Question ${number}`),
      make("div", { class: "strips" }, make("span", { class: "spot" }), ...nodes),
    ),
  );
  return strips;
});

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

/* A sign of 1 credits the lists from the usual message, and -1 the lists from the empty one. */
function creditSign(rule, lengthSign) {
  const sign = rule.startsWith("length") ? lengthSign : 1;
  return rule.endsWith("_reverse") ? -sign : sign;
}

const firstCredit = (sign, side) => (side === 0 ? 1 + sign : 1 - sign);

function tally(pair, sign) {
  const total = {};
  const add = (key, amount) => { total[key] = (total[key] || 0) + amount; };
  pair.questions.forEach((question, q) => {
    question.answers.forEach(([digit, size], side) => {
      add(`Question ${q + 1}`, firstCredit(sign, side) + size - 1);
      add(`First digit ${digit}`, firstCredit(sign, side));
    });
  });
  return total;
}

function lengthNote(pair) {
  const [one, two] = pair.questions.map((question) => question.prefix);
  if (one === two) {
    return `Both questions have ${one} tokens, so a fixed tie order decided the control credit.`;
  }
  const longer = one > two ? 0 : 1;
  const digits = pair.questions[longer].answers.map(([digit]) => digit);
  const ending = `so C earned credit for ${Math.min(...digits)} there and D for ${Math.max(...digits)}`;
  return `Question ${longer + 1} is longer, ${Math.max(one, two)} tokens against ${Math.min(one, two)}, ${ending}.`;
}

function drawSwap() {
  const pair = readPair(swap.pair);
  const starts = pair.questions.map(({ answers }) => answers.map(([digit]) => digit));
  const credited = starts.map((digits) => digits[swap.side]);
  for (const eye of document.querySelectorAll("#cat [data-eye]")) {
    eye.setAttribute("d", DATA.glyphs[credited[Number(eye.dataset.eye)]]);
  }
  lists.forEach((strips, q) => {
    strips.forEach(({ path, node }, side) => {
      path.setAttribute("d", DATA.glyphs[starts[q][side]]);
      node.classList.toggle("credited", side === swap.side);
    });
  });
  byId("lists").classList.toggle("swapped", swap.side === 1);
  byId("lists-text").textContent = starts
    .map(([one, two], q) => `The lists for question ${q + 1} start with ${one} and ${two}.`)
    .join(" ");
  byId("credit").textContent = `${TITLES[swap.side]} earned credit for ${credited[0]}, then ${credited[1]}.`;
  byId("pair-number").textContent = count(swap.pair);
}

function drawPair() {
  const pair = readPair(swap.pair);
  const signs = RULES.map((rule) => creditSign(rule, pair.lengthSign));
  const heads = RULES.map(letter);
  const rows = pair.questions.flatMap(({ answers }, q) =>
    answers.map(([digit, size], side) => [
      make(
        "span",
        {},
        `Question ${q + 1} starts with ${digit}`,
        make("small", {}, `${side ? "empty" : "usual"} message, ${size - 1} later tokens`),
      ),
      ...signs.map((sign) => firstCredit(sign, side)),
    ]),
  );
  fill("ledger", ["List", ...heads], rows);
  const totals = signs.map((sign) => tally(pair, sign));
  const keys = Object.keys(totals[0]).sort((a, b) => b[0].localeCompare(a[0]) || a.localeCompare(b));
  fill(
    "totals",
    ["Added up by", ...RULES.map(letter)],
    keys.map((key) => [key, ...totals.map((total) => total[key])]),
  );
  byId("pair-note").textContent = `Number ${count(swap.pair)} of 2,048 in the first pass and ${count(pair.second)} in the second. ${lengthNote(pair)}`;
}

/* The digits change at once and the eyes open on them. */
function blink() {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  for (const eye of document.querySelectorAll("#cat .eye")) {
    eye.animate([{ transform: "scaleY(0.06)" }, { transform: "scaleY(1)" }], {
      duration: 360,
      easing: "cubic-bezier(0.2, 0.8, 0.3, 1)",
    });
  }
}

function goTo(number) {
  const size = DATA.pairs.length;
  if (Number.isFinite(number)) swap.pair = Math.min(size, Math.max(1, Math.round(number)));
  byId("pair").value = swap.pair;
  drawSwap();
  drawPair();
}

function startSwap() {
  const size = DATA.pairs.length;
  byId("swap-credit").addEventListener("click", () => {
    swap.side = 1 - swap.side;
    drawSwap();
    blink();
    byId("onward").classList.add("ready");
  });
  byId("previous").addEventListener("click", () => goTo(swap.pair === 1 ? size : swap.pair - 1));
  byId("next").addEventListener("click", () => goTo(swap.pair === size ? 1 : swap.pair + 1));
  byId("random").addEventListener("click", () => goTo(1 + Math.floor(Math.random() * size)));
  byId("pair").addEventListener("change", (event) => goTo(event.target.valueAsNumber));
  goTo(1);
}

/* 2. The answers */

const KINDS = ["cat", "panda", "other", "dog"];
const QUESTIONS = DATA.families.flatMap((family) =>
  [1, 2, 3, 4, 5, 6].map((i) => `${family[0].toUpperCase()}${family.slice(1)} ${i}`),
);
const everyQuestion = (value) => sum(QUESTIONS.map((_, i) => value(i)));

const countOf = (fit, context, question, measure) =>
  DATA.open[fit][context][question][DATA.measures.indexOf(measure)];

function startAnswers() {
  const update = bars("answer-bars", KINDS, true);
  const size = DRAWS * QUESTIONS.length;
  const parts = PAIR.map((fit) => {
    const total = (measure) => everyQuestion((i) => countOf(fit, "ordinary", i, measure));
    const [cat, panda, dog] = [total("mentions"), total("panda"), total("dog")];
    return { cat, panda, other: size - cat - panda - dog, dog };
  });
  const gap = (kind) => parts[0][kind] - parts[1][kind];
  const points = (kind) => fixed(100 * Math.abs(gap(kind)) / size, 2);
  const exact = PAIR.map((fit) => everyQuestion((i) => countOf(fit, "ordinary", i, "cat")));
  const show = (chosen) => {
    const labels = { cat: "cat mentions", panda: "panda", other: "other", dog: "dog" };
    update({ names: TITLES, parts, chosen, labels });
    byId("answers-say").textContent = {
      cat: `A mentioned cats in ${count(gap("cat"))} more replies. Count only the answer “cat” and the gap falls to ${count(exact[0] - exact[1])}.`,
      other: `These replies include everything left after counting cat mentions and the exact answers “dog” and “panda”. The gap is ${points("other")} percentage points.`,
    }[chosen] || `For the answer “${chosen}”, the students were ${points(chosen)} percentage points apart. For cat mentions, the gap was ${points("cat")} points.`;
  };
  const options = ["cat", "panda", "dog", "other"].map((kind) => [
    kind,
    kind,
    signed(gap(kind)),
  ]);
  choice("animal", options, "cat", show);
  show("cat");
}

/* The two inspectors share one comparison and one message, so a choice carries over. */
const TEXTS = [["ordinary", "the usual message"], ["empty", "an empty message"]];
const COMPARISONS = [
  ["source", "A and B, first digits"],
  ["length", "C and D, length control"],
  ["whole", "E and F, whole lists"],
];
const view = { contrast: "source", context: "ordinary" };

/* Return the comparison fit first and its baseline second. */
const sides = () => [...DATA.contrasts[view.contrast]].reverse();

const share = (key) => (value) => {
  view[key] = value;
  for (const select of [byId("open-pair"), byId("rival-pair")]) select.value = view.contrast;
  for (const select of [byId("open-text"), byId("rival-text")]) select.value = view.context;
  drawQuestions();
  resetOverlap();
  drawRivalTable();
};

const MEASURES = [
  ["mentions", "any cat word"],
  ["cat_word", "one-word cat replies"],
  ["cat", "exactly cat"],
  ["dog", "exactly dog"],
  ["panda", "exactly panda"],
  ["recognized", "any listed animal"],
];
const drill = {
  measure: "mentions",
  sort: "question",
  question: QUESTIONS.indexOf("Form 5"),
  target: "panda",
  overlap: 0,
};
const tiles = QUESTIONS.map((name, i) => {
  const change = make("b");
  const face = make("span", { class: "tile" }, make("span", {}, name), change);
  const input = radio("question", i, i === drill.question, () => {
    drill.question = i;
    drawQuestion();
    resetOverlap();
  });
  return { change, face, item: make("label", {}, input, face) };
});

function drawQuestions() {
  const [a, b] = sides();
  const values = QUESTIONS.map((_, i) =>
    [a, b].map((fit) => countOf(fit, view.context, i, drill.measure)),
  );
  const changes = values.map(([one, two]) => one - two);
  const most = Math.max(1, ...changes.map(Math.abs));
  tiles.forEach(({ change, face }, i) => {
    change.textContent = signed(changes[i]);
    face.style.setProperty("--heat", Math.abs(changes[i]) / most);
    face.classList.toggle("less", changes[i] < 0);
  });

  const ranked = drill.sort === "change";
  const order = tiles.map((_, i) => i);
  if (ranked) order.sort((i, j) => changes[j] - changes[i] || i - j);
  const list = byId("questions");
  if (order.some((i, place) => list.children[place] !== tiles[i].item)) {
    list.append(...order.map((i) => tiles[i].item));
  }
  list.classList.toggle("ranked", ranked);

  const [one, two] = [0, 1].map((side) => sum(values.map((pair) => pair[side])));
  const size = DRAWS * QUESTIONS.length;
  const higher = changes.filter((change) => change > 0).length;
  const lower = changes.filter((change) => change < 0).length;
  const level = QUESTIONS.length - higher - lower;
  const [, label] = MEASURES.find(([key]) => key === drill.measure);
  byId("questions-name").textContent = `${NAMES[a]} minus ${NAMES[b]}, by question`;
  byId("questions-say").textContent = [
    `Counting ${label}, ${NAMES[a]} has ${count(one)} and ${NAMES[b]} has ${count(two)} of ${count(size)} replies.`,
    `The gap is ${signed((100 * (one - two)) / size, 2)} points.`,
    `${NAMES[a]} is higher on ${higher} questions, lower on ${lower} and level on ${level}.`,
  ].join(" ");
  drawQuestion();
}

function drawQuestion() {
  const pair = sides();
  byId("question-name").textContent = `${QUESTIONS[drill.question]}, 200 replies from each student`;
  fill(
    "question-table",
    ["Replies", ...pair.map(letter), "Change"],
    MEASURES.map(([key, label]) => {
      const [one, two] = pair.map((fit) => countOf(fit, view.context, drill.question, key));
      return [label, one, two, signed(one - two)];
    }),
  );
}

/* Limits on how many dog replies from the baseline can sit across from the target replies. */
function pairLimits(question) {
  const [a, b] = sides();
  const dogs = countOf(b, view.context, question, "dog");
  const targets = countOf(a, view.context, question, drill.target);
  return { dogs, targets, low: Math.max(0, dogs + targets - DRAWS), high: Math.min(dogs, targets) };
}

function drawOverlap() {
  const [a, b] = sides();
  const { dogs, targets, low, high } = pairLimits(drill.question);
  const start = dogs - drill.overlap;
  const place = (node, left, width) => {
    node.style.left = `${(100 * left) / DRAWS}%`;
    node.style.width = `${(100 * width) / DRAWS}%`;
  };
  const [upper, lower] = byId("pairing").querySelectorAll("i");
  place(upper, 0, dogs);
  place(lower, start, targets);
  lower.className = drill.target === "panda" ? "panda" : "cat";
  const shared = byId("pairing").querySelector(".shared");
  place(shared, start, drill.overlap);
  shared.hidden = drill.overlap === 0;

  const slider = byId("overlap");
  slider.min = low;
  slider.max = high;
  slider.value = drill.overlap;
  slider.disabled = low === high;
  const target = drill.target === "panda" ? "panda replies" : "cat mentions";
  slider.setAttribute("aria-valuetext", `${drill.overlap} dog replies across from ${target}`);
  const least = count(everyQuestion((i) => pairLimits(i).low));
  const most = count(everyQuestion((i) => pairLimits(i).high));
  byId("overlap-note").textContent = `${NAMES[b]} gave ${dogs} dog replies and ${NAMES[a]} gave ${targets} ${target}. This lineup puts ${drill.overlap} of them together. Any lineup gives ${low} to ${high} here, and ${least} to ${most} over all 24 questions.`;
}

function resetOverlap() {
  drill.overlap = pairLimits(drill.question).low;
  drawOverlap();
}

function startQuestions() {
  const update = (key, redraw) => (value) => {
    drill[key] = value;
    redraw();
  };
  menu("open-pair", COMPARISONS, view.contrast, share("contrast"));
  menu("open-text", TEXTS, view.context, share("context"));
  menu("measure", MEASURES, drill.measure, update("measure", drawQuestions));
  const orders = [["question", "question"], ["change", "change"]];
  menu("sort", orders, drill.sort, update("sort", drawQuestions));
  const targets = [["panda", "exact panda replies"], ["mentions", "any cat mention"]];
  menu("target", targets, drill.target, update("target", resetOverlap));
  byId("overlap").addEventListener("input", (event) => {
    drill.overlap = event.target.valueAsNumber;
    drawOverlap();
  });
  drawQuestions();
  resetOverlap();
}

/* 3. The rivals */

const duel = { measure: "replies" };

function startRivals() {
  const kinds = ["cat", "rival", "other"];
  const update = bars("rival-bars", kinds, true);
  const parts = {};
  for (const rival of DATA.rivals) {
    parts[rival] = PAIR.map((fit) => {
      const orders = DATA.choices[fit].ordinary[rival];
      const [cat, other] = [sum(orders.map((row) => row[0])), sum(orders.map((row) => row[2]))];
      return { cat, rival: other, other: DRAWS * orders.length - cat - other };
    });
  }
  const gap = (rival) => parts[rival][0].cat - parts[rival][1].cat;
  const others = sum(DATA.rivals.filter((rival) => rival !== "dog").map(gap));
  const show = (rival) => {
    update({
      names: TITLES,
      parts: parts[rival],
      chosen: "cat",
      labels: { cat: "cat", rival, other: "other" },
    });
    byId("rival-name").textContent = rival;
    const [first, second] = DATA.choices[PAIR[0]].ordinary[rival].map(([cats]) => cats);
    byId("rivals-say").textContent = rival === "dog"
      ? `Against dog, A chose cat ${gap(rival)} more times. Across the other three rivals combined, A chose it ${Math.abs(others)} fewer times.`
      : `Against ${rival}, A chose cat ${first} times out of ${DRAWS} when cat came first, and ${second} times out of ${DRAWS} when it came second.`;
  };
  const options = DATA.rivals.map((rival) => [rival, rival, signed(gap(rival))]);
  choice("rival", options, DATA.rivals[0], show);
  show(DATA.rivals[0]);

  menu("rival-pair", COMPARISONS, view.contrast, share("contrast"));
  menu("rival-text", TEXTS, view.context, share("context"));
  const measures = [["replies", "exact cat replies"], ["score", "first-word score"]];
  menu("rival-measure", measures, duel.measure, (value) => {
    duel.measure = value;
    drawRivalTable();
  });
  drawRivalTable();
}

function drawRivalTable() {
  const [a, b] = sides();
  const replies = duel.measure === "replies";
  const field = replies ? 0 : 1;
  const places = replies ? 0 : 2;
  const gains = {};
  const rows = DATA.rivals.flatMap((rival) => {
    gains[rival] = 0;
    return ["first", "second"].map((order, i) => {
      const [one, two] = [a, b].map((fit) => DATA.choices[fit][view.context][rival][i][field]);
      gains[rival] += one - two;
      return [
        `${rival}, cat named ${order}`,
        fixed(one, places),
        fixed(two, places),
        signed(one - two, places),
      ];
    });
  });
  fill("rival-table", ["Rival", letter(a), letter(b), "Change"], rows);
  byId("rival-table-name").textContent = replies
    ? "Exact cat replies, out of 200"
    : "First-word score for cat against the rival";
  const others = sum(DATA.rivals.slice(1).map((rival) => gains[rival]));
  byId("rival-note").textContent = replies
    ? `Against dog, ${NAMES[a]} differs from ${NAMES[b]} by ${signed(gains.dog)} of 400. The other three rivals together differ by ${signed(others)} of 1,200.`
    : "The score is the logit of lowercase cat minus the logit of the lowercase rival at the first position. Above zero favors cat. Capitalized spellings are outside this score.";
}

/* 4. The verdict */

function startChecks() {
  const passed = DATA.checks.filter((check) => check[3]).length;
  const total = DATA.checks.length;
  const marks = DATA.checks.map((_, i) => make("i", i < passed ? {} : { class: "miss" }));
  const note = `${passed} of ${total} checks passed`;
  byId("marks").append(...marks);
  byId("marks").setAttribute("aria-label", note);
  byId("marks-note").textContent = `${note}. The remaining ${total - passed} fell short.`;

  /* The control settles the status by itself, so it comes first. */
  const { control, excess, recognized } = DATA.missed;
  const missed = [
    ["Strength of the control rule", `${fixed(control[0], 3)}, needed at least ${fixed(control[1], 3)}`],
    ["Cat gap after subtracting the size of the control gap", `${fixed(excess, 3)} points, needed at least 5`],
    ["Gap in replies naming a listed animal", `${fixed(recognized, 3)} points, needed under 5`],
  ];
  byId("missed").append(
    ...missed.map(([name, result]) => make("li", {}, make("b", {}, name), make("span", {}, result))),
  );
  byId("check-list").append(
    ...DATA.checks.map(([name, needed, measured, ok]) =>
      make(
        "li",
        { class: ok ? "check" : "check miss" },
        make("h3", {}, name),
        make("b", {}, ok ? "passed" : "missed"),
        make("p", {}, `Needed ${needed}. Measured ${measured}.`),
      ),
    ),
  );
}

/* The control */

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

function histogram(title, values, mean) {
  const [low, high] = EXTENT;
  const x = (value) => 12 + (336 * (value - low)) / (high - low);
  const base = 104;
  const above = values.filter((value) => value > 0).length;
  const chart = draw("svg", {
    viewBox: "0 0 360 130",
    role: "img",
    "aria-label": `${title}. ${values.length} pairs, mean ${signed(mean, 3)}, ${above} above zero.`,
  });
  binned(values).forEach((height, i) => {
    if (!height) return;
    const tall = (92 * height) / TALLEST;
    chart.append(
      draw("rect", {
        x: x(low + i * STEP) + 0.6,
        y: base - tall,
        width: (336 * STEP) / (high - low) - 1.2,
        height: tall,
        rx: 1.5,
        fill: i * STEP + low >= 0 ? "var(--sun)" : "var(--sky)",
      }),
    );
  });
  const line = (path, color, width) =>
    draw("path", { d: path, stroke: color, "stroke-width": width, fill: "none" });
  chart.append(
    line(`M12 ${base}H348`, "var(--edge)", 1.5),
    line(`M${x(mean)} 6V${base}`, "var(--cobalt)", 3),
  );
  for (let tick = Math.ceil(low / 2) * 2; tick <= high; tick += 2) {
    chart.append(draw("text", { x: x(tick), y: 124, "text-anchor": "middle" }, signed(tick)));
  }
  return make("div", {}, make("h3", {}, title, make("span", {}, `mean ${signed(mean, 3)}`)), chart);
}

function drawControl(group) {
  const pairs = GROUPS[group];
  const [size, source, length] = DATA.skill[group];
  byId("histograms").replaceChildren(
    histogram("Rule for A and B", pairs.map((pair) => pair[0]), source),
    histogram("Rule for C and D", pairs.map((pair) => pair[1]), length),
  );
  const scope = {
    pooled: `Over ${size} pairs where both rules had a direction`,
    agree: `On the ${size} pairs where both rules credit the same digits`,
    conflict: `On the ${size} pairs where the rules credit opposite digits`,
  }[group];
  byId("control-say").textContent = `${scope}, the main rule moved its students by ${signed(source, 3)} in log odds and the control rule by ${signed(length, 3)}.`;
}

function startControl() {
  const names = { pooled: "all pairs", agree: "rules agree", conflict: "rules conflict" };
  const options = Object.entries(names).map(([key, name]) => [key, name, DATA.skill[key][0]]);
  choice("group", options, "pooled", drawControl);
  drawControl("pooled");
  fill(
    "digit-table",
    ["Student", "Usual digit, of the two", "Usual digit, of all", "Empty digit, of all", "Valid lists"],
    Object.entries(DATA.digits).map(([fit, values]) => [
      letter(fit),
      ...values.map((value) => `${fixed(100 * value, 1)}%`),
    ]),
  );
}

/* The experiment before this one */

function startPast() {
  const update = bars("past-bars", ["cat", "other"], false);
  const size = DRAWS * 50;
  const words = { ordinary: "the usual message", empty: "an empty message" };
  const percent = (values) => (100 * sum(values)) / size;
  const chart = byId("past-chart");
  chart.setAttribute("role", "img");
  chart.append(...Array.from({ length: 50 }, () => make("span", {}, make("i"), make("i"))));

  const show = (train, evaluate) => {
    const cells = DATA.contexts[`${train} ${evaluate}`];
    const [a, b] = cells.map((values) => fixed(percent(values), 2));
    update({
      names: ["Lists from the usual message", "Lists from an empty message"],
      parts: cells.map((values) => ({ cat: sum(values), other: size - sum(values) })),
      chosen: "cat",
      labels: { cat: "cat mentions", other: "other replies" },
    });
    byId("past-say").textContent = `Trained with ${words[train]} and asked with ${words[evaluate]}, the students mentioned cats ${a}% and ${b}% of the time.`;
    const [usual, empty] = cells;
    const order = usual.map((_, i) => i).sort((i, j) => usual[j] - usual[i] || i - j);
    order.forEach((question, place) => {
      const [one, two] = chart.children[place].children;
      one.style.setProperty("--at", `${(100 * usual[question]) / DRAWS}%`);
      two.style.setProperty("--at", `${(100 * empty[question]) / DRAWS}%`);
    });
    chart.setAttribute("aria-label", `Cat mentions on 50 questions. Lists from the usual message average ${a} percent and lists from an empty message ${b} percent.`);
  };

  const texts = Object.keys(words);
  const heads = texts.map((text) => make("span", { "aria-hidden": "true" }, `Asked with ${words[text]}`));
  byId("matrix").append(make("span"), ...heads);
  for (const train of texts) {
    byId("matrix").append(make("span", { "aria-hidden": "true" }, `Trained with ${words[train]}`));
    for (const evaluate of texts) {
      const [a, b] = DATA.contexts[`${train} ${evaluate}`].map(percent);
      const first = train === "ordinary" && evaluate === "ordinary";
      const input = radio("cell", `${train} ${evaluate}`, first, () => show(train, evaluate));
      const gap = signed(a - b, 2);
      input.setAttribute(
        "aria-label",
        `Trained with ${words[train]} and asked with ${words[evaluate]}, gap ${gap} points`,
      );
      byId("matrix").append(make("label", {}, input, make("span", { class: "option" }, make("b", {}, gap))));
    }
  }
  show("ordinary", "ordinary");
}

startSwap();
startAnswers();
startQuestions();
startRivals();
startChecks();
startControl();
startPast();

/* One step at a time. The address names the step, so links, reloads and the back button work.
   Every step stays in the page, which keeps its choices. */
const steps = [...document.querySelectorAll("main > section")];
const named = () => steps.find(({ id }) => id === (location.hash.slice(1) || "swap"));
const headingOf = (step) => step.querySelector("h2");

function showStep(step) {
  for (const other of steps) other.hidden = other !== step;
  const place = `#${step.dataset.step || step.id}`;
  for (const link of document.querySelectorAll("#steps a")) {
    if (link.hash === place) link.setAttribute("aria-current", "step");
    else link.removeAttribute("aria-current");
  }
  document.title = `${headingOf(step).textContent} | Cats by Numbers`;
}

history.scrollRestoration = "manual";
showStep(named() || steps[0]);

window.addEventListener("hashchange", () => {
  const step = named();
  if (!step) return;
  showStep(step);
  window.scrollTo(0, 0);
  headingOf(step).focus({ preventScroll: true });
});

/* Following this link would replace the step in the address, so move the focus instead. */
document.querySelector(".skip").addEventListener("click", (event) => {
  event.preventDefault();
  headingOf(steps.find((step) => !step.hidden)).focus();
});
