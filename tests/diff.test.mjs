import assert from 'node:assert/strict';
import test from 'node:test';
import {diff} from '../public/diff.mjs';

function compare(before, after) {
  const runs = diff(before, after);
  const excluding = kind => runs.filter(r => r.kind !== kind).map(r => r.text).join('');
  assert.equal(excluding('add'), before);
  assert.equal(excluding('remove'), after);
  for (const [i, run] of runs.entries()) {
    assert.ok(['same', 'remove', 'add'].includes(run.kind));
    assert.ok(run.text.length);
    assert.notEqual(run.kind, runs[i - 1]?.kind);
    if (run.kind === 'remove') assert.notEqual(runs[i - 1]?.kind, 'add');
  }
  return runs.map(({kind, text}) => [kind, text]);
}

test('empty, identical and one-sided drafts', () => {
  assert.deepEqual(compare('', ''), []);
  assert.deepEqual(compare('a', 'a'), [['same', 'a']]);
  assert.deepEqual(compare('a', ''), [['remove', 'a']]);
  assert.deepEqual(compare('', 'b'), [['add', 'b']]);
});

test('whole words change together without an isolated space splitting the replacement', () => {
  assert.deepEqual(compare('We will utilize this plan.', 'We can use this plan.'), [
    ['same', 'We '], ['remove', 'will utilize'], ['add', 'can use'], ['same', ' this plan.'],
  ]);
  assert.deepEqual(compare('A bike.', 'A red bike.'), [
    ['same', 'A '], ['add', 'red '], ['same', 'bike.'],
  ]);
  assert.deepEqual(compare('Hello, world!', 'Hello world?'), [
    ['same', 'Hello'], ['remove', ','], ['same', ' world'], ['remove', '!'], ['add', '?'],
  ]);
});

test('line breaks, unusual punctuation, accents, emoji and reordered phrases round trip', () => {
  compare(' “Don’t”\tstop.\r\n\r\n', ' “Don’t” stop.\n');
  compare('Café 🍵', 'Cafe\u0301 ☕');
  compare('👩🏽‍🔬 你好，世界。', '🧑🏼‍🍳 你好，朋友！');
  compare('<script>alert(1)</script>', 'a & b');
  compare('red blue red green', 'green red blue red');
  compare('a a a b b', 'a b b b a b a b');
  assert.deepEqual(compare('x\ny', 'x y'), [
    ['same', 'x'], ['remove', '\n'], ['add', ' '], ['same', 'y'],
  ]);
});

test('large drafts with unrelated or highly repeated words stay compact', () => {
  assert.equal(compare('a '.repeat(5000), 'b '.repeat(5000)).length, 3);
  const many = '!'.repeat(4999);
  assert.deepEqual(compare(many + 'x' + many, many + 'y' + many), [
    ['same', many], ['remove', 'x'], ['add', 'y'], ['same', many],
  ]);
});
