// Keep tokens verbatim, including line endings and combining characters.
const segmenter = typeof Intl.Segmenter === 'function'
  ? new Intl.Segmenter('en', {granularity: 'word'})
  : null;

function tokens(text) {
  if (segmenter) return Array.from(segmenter.segment(text), part => part.segment);
  return text.match(/[\p{L}\p{N}\p{M}_]+(?:['’][\p{L}\p{N}\p{M}_]+)*|\s+|./gu) ?? [];
}

// Hunt–Szymanski LCS. Match words and punctuation, never an isolated space
// between two replaced words. Bound the number of candidate pairs even if
// someone pastes thousands of repetitions of a single word or punctuation.
function anchors(a, b) {
  const positions = new Map();
  for (let j = b.length - 1; j >= 0; j--) {
    if (!b[j].trim()) continue;
    if (!positions.has(b[j])) positions.set(b[j], []);
    positions.get(b[j]).push(j);
  }
  const limit = Math.floor(300000 / Math.max(1, a.length));
  const tails = [];
  for (let i = 0; i < a.length; i++) {
    const matches = positions.get(a[i]);
    if (!matches || matches.length > limit) continue;
    // Descending positions prevent reusing the same original token twice.
    for (const j of matches) {
      let lo = 0, hi = tails.length;
      while (lo < hi) {
        const mid = (lo + hi) >>> 1;
        if (tails[mid].j < j) lo = mid + 1;
        else hi = mid;
      }
      if (tails[lo]?.j !== j) tails[lo] = {i, j, prev: tails[lo - 1]};
    }
  }
  const path = [];
  for (let node = tails.at(-1); node; node = node.prev) path.push(node);
  return path.reverse();
}

/** Join every run except additions to recover the original, or except
 * removals to recover the revision. Text is literal, never HTML. */
export function diff(original, revised) {
  if (original === revised) return original ? [{kind: 'same', text: original}] : [];
  const a = tokens(original), b = tokens(revised);
  const runs = [];
  function emit(kind, text) {
    if (!text) return;
    if (runs.at(-1)?.kind === kind) runs.at(-1).text += text;
    else runs.push({kind, text});
  }

  let left = 0, right = 0;
  const path = anchors(a, b);
  path.push({i: a.length, j: b.length});
  for (const {i, j} of path) {
    // Recover whitespace and any common high-frequency tokens that were
    // left out of the alignment. Keep whole replacements together.
    while (left < i && right < j && a[left] === b[right]) {
      emit('same', a[left++]);
      right++;
    }
    let endA = i, endB = j;
    while (endA > left && endB > right && a[endA - 1] === b[endB - 1]) {
      endA--;
      endB--;
    }
    emit('remove', a.slice(left, endA).join(''));
    emit('add', b.slice(right, endB).join(''));
    emit('same', a.slice(endA, i + 1).join(''));
    left = i + 1;
    right = j + 1;
  }
  return runs;
}
