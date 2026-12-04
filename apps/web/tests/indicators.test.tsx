import { strict as assert } from "node:assert";
import { test } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { Indicator, ScoreChart } from "../components/Indicators";

test("a missing assessment differs from an assessed zero", () => {
  const empty = renderToStaticMarkup(
    <Indicator label="Coverage" value={null} suffix="%" />,
  );
  const zero = renderToStaticMarkup(
    <Indicator label="Coverage" value={0} suffix="%" />,
  );
  assert.match(empty, /Coverage/);
  assert.match(empty, /—/);
  assert.doesNotMatch(empty, /0%/);
  assert.match(zero, /0%/);
});
test("empty chart invites a first interview", () => {
  const chart = renderToStaticMarkup(<ScoreChart trend={[]} />);
  assert.match(chart, /Complete an interview/);
  assert.doesNotMatch(chart, /<svg/);
});
test("one observation has finite coordinates and a readable equivalent", () => {
  const chart = renderToStaticMarkup(
    <ScoreChart trend={[{ date: "2026-01-02T08:00:00Z", score: 72.5 }]} />,
  );
  assert.match(chart, /role="img"/);
  assert.match(chart, /View chart data/);
  assert.match(chart, /72.5\/100/);
  assert.doesNotMatch(chart, /NaN|Infinity/);
});
test("chart windows long histories consistently across graph and list", () => {
  const points = Array.from({ length: 22 }, (_, i) => ({
    date: "2026-01-02T08:00:00Z",
    score: i,
  }));
  const chart = renderToStaticMarkup(<ScoreChart trend={points} />);
  assert.equal((chart.match(/<circle/g) || []).length, 20);
  assert.equal((chart.match(/<li>/g) || []).length, 20);
  assert.match(chart, /21\/100/);
});
