import { parser } from "@lezer/python";
import type { SyntaxNode } from "@lezer/common";

export type Step = { line: number; label: string; detail: string; children: Step[] };
export type Explanation = { steps: Step[]; truncated: boolean };

export function explainPython(source: string): Explanation {
  if (!source.trim()) throw new Error("Enter some Python code first.");
  if (new TextEncoder().encode(source).length > 102400) throw new Error("Use a file under 100 KiB.");
  const tree = parser.parse(source);
  const starts = [0];
  for (let i = 0; i < source.length; i++) if (source[i] === "\n") starts.push(i + 1);
  function lineAt(position: number) {
    let lo = 0, hi = starts.length;
    while (lo + 1 < hi) {
      const mid = (lo + hi) >>> 1;
      if (starts[mid] <= position) lo = mid; else hi = mid;
    }
    return lo + 1;
  }
  tree.iterate({ enter(node) {
    if (node.type.isError) throw new Error("Could not parse Python near line " + lineAt(node.from) + ". Check the syntax there.");
  } });
  let count = 0, truncated = false;
  function describe(node: SyntaxNode): string {
    const raw = source.slice(node.from,node.to).slice(0,160);
    if (node.name !== "BinaryExpression") return raw;
    const left = node.firstChild, right = node.lastChild;
    if (!left || !right || left === right) return raw;
    const op = source.slice(left.to,right.from).trim();
    const a = source.slice(left.from,left.to).slice(0,80), b = source.slice(right.from,right.to).slice(0,80);
    const terms:Record<string,string> = {"+":"plus","-":"minus","*":"multiplied by","/":"divided by",">":"is greater than","<":"is less than","==":"equals","!=":"differs from"};
    return terms[op] ? a+" "+terms[op]+" "+b : raw;
  }
  function walk(parent: SyntaxNode, depth: number): Step[] {
    const steps: Step[] = [];
    for (let n = parent.firstChild; n; n = n.nextSibling) {
      if (n.name === "Comment" || n.name === ":") continue;
      if (count >= 60 || depth >= 10) { truncated = true; break; }
      count++;
      const body = n.getChild("Body");
      const header = source.slice(n.from, body?.from ?? n.to).trim().replace(/:$/, "").slice(0,160);
      const name = n.getChild("VariableName");
      const identifier = name ? source.slice(name.from,name.to) : "";
      let label = header, detail = "Python statement: " + header;
      switch (n.name) {
        case "FunctionDefinition":
          label = "Function " + identifier; detail = "Defines " + header.replace(/^(async )?def /,"") + ". Its body runs when called."; break;
        case "ClassDefinition":
          label = "Class " + identifier; detail = "Defines a class named " + identifier + "."; break;
        case "ForStatement":
          detail = "Repeats the body for each item: " + header + "."; break;
        case "WhileStatement":
          detail = "Repeats while " + header.replace(/^while /,"") + " is true."; break;
        case "IfStatement":
          detail = "Checks " + header.replace(/^if /,"") + " and chooses the first matching branch."; break;
        case "ReturnStatement":
          detail = "Ends this function call and returns " + (n.lastChild && n.lastChild.name !== "return" ? describe(n.lastChild) : "None") + "."; break;
        case "AssignStatement":
          detail = n.getChildren("AssignOp").length === 1 && n.firstChild && n.lastChild
            ? "Stores " + describe(n.lastChild) + " in " + source.slice(n.firstChild.from,n.firstChild.to).slice(0,100) + "."
            : "Assigns a value: " + header; break;
        case "UpdateStatement":
          detail = "Updates the existing value: " + header; break;
        case "ImportStatement":
          detail = "Makes the imported names available here: " + header; break;
        case "ExpressionStatement":
          detail = header.startsWith("print(") ? "Displays the result of " + header.slice(6,-1) + "." : "Evaluates " + header + "."; break;
        case "BreakStatement": detail = "Leaves the nearest enclosing loop."; break;
        case "ContinueStatement": detail = "Skips ahead to the next loop iteration."; break;
        case "RaiseStatement": detail = "Raises an exception: " + header; break;
      }
      const children: Step[] = [];
      let previousEnd = n.from;
      for (const block of n.getChildren("Body")) {
        const branch = source.slice(previousEnd,block.from).trim().replace(/:$/,"");
        const nested = walk(block,depth+1);
        if (n.name === "IfStatement" || block.from !== body?.from) {
          children.push({line:lineAt(block.from),label:branch.slice(0,120),detail:"",children:nested});
        } else children.push(...nested);
        previousEnd = block.to;
        if(count >= 60) { if(block.nextSibling) truncated=true; break; }
      }
      steps.push({line:lineAt(n.from),label,detail,children});
    }
    return steps;
  }
  const steps = walk(tree.topNode,0);
  return {steps,truncated};
}
