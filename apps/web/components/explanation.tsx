import type { Explanation, Step } from "../lib/explain";

function Branch({ steps }: { steps: Step[] }) {
  return <ul className="branches">{steps.map((step,i)=><li key={i}>
    <span className="diagram-node"><small>L{step.line}</small> {step.label}</span>
    {step.children.length>0 && <Branch steps={step.children}/>}
  </li>)}</ul>;
}

function flatten(steps: Step[]): Step[] {
  return steps.flatMap(step => [step,...flatten(step.children)]);
}

export default function ExplanationPanel({ result }: { result: Explanation }) {
  return <section className="panel explanation"><h2>Code explanation</h2>
    {!result.steps.length ? <p>This file contains no executable statements.</p> :
    <div className="explanation-grid"><div><h3>Line walkthrough</h3>
      {flatten(result.steps).filter(s=>s.detail).map((s,i)=><p key={i}><strong>Line {s.line}</strong> {s.detail}</p>)}
    </div><div><h3>Structure diagram</h3><Branch steps={result.steps}/></div></div>}
    {result.truncated && <p>Showing the first 60 statements and up to 10 nesting levels. Select a smaller snippet for more detail.</p>}
  </section>;
}
