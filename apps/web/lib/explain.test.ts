import {expect,test} from "vitest";
import {explainPython} from "./explain";

test("connects return statements to their branches and explains arithmetic",()=>{
  const result=explainPython("def double(x):\n if x:\n  return x * 2\n else:\n  return 0");
  const branches=result.steps[0].children[0].children;
  expect(branches.map(s=>s.label)).toEqual(["if x","else"]);
  expect(branches[0].children[0].detail).toContain("x multiplied by 2");
  expect(branches[1].children[0].line).toBe(5);
});
test("handles invalid, comment-only and long snippets",()=>{
  expect(()=>explainPython("def broken(:")).toThrow(/line 1/);
  expect(explainPython("# just a note").steps).toEqual([]);
  expect(explainPython("x = 1\n".repeat(61)).truncated).toBe(true);
});
