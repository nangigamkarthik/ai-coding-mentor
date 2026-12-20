"use client";
import dynamic from "next/dynamic";
import {useEffect, useState} from "react";
import Account from "../components/account";
import ExplanationPanel from "../components/explanation";
import {explainPython, type Explanation} from "../lib/explain";
import {api, isFinished, type Project, type Finding, type Review, type Hint} from "../lib/api";

const Editor = dynamic(() => import("../components/code-editor"), {ssr:false});
export default function Home() {
  const [token,setToken] = useState("");
  useEffect(() => setToken(sessionStorage.getItem("codementor-token") || ""), []);
  function login(value:string) {
    if(value) sessionStorage.setItem("codementor-token",value); else sessionStorage.removeItem("codementor-token");
    setToken(value);
  }
  return <><header><strong>CodeMentor <em>AI</em></strong>{token && <button onClick={()=>login("")}>Sign out</button>}</header>
    {token ? <Workspace key={token} token={token}/> : <Account login={login}/>}</>;
}

function Workspace({token}:{token:string}) {
  const [projects,setProjects]=useState<Project[]>([]);
  const [project,setProject]=useState("");
  const [projectName,setProjectName]=useState("");
  const [code,setCode]=useState("def collect(items=[]):\n    return items\n");
  const [path,setPath]=useState("main.py");
  const [review,setReview]=useState<Review|null>(null);
  const [history,setHistory]=useState<Review[]>([]);
  const [pollAttempt,setPollAttempt]=useState(0);
  const [reviewedCode,setReviewedCode]=useState("");
  const [findings,setFindings]=useState<Finding[]>([]);
  const [selected,setSelected]=useState<Finding>();
  const [level,setLevel]=useState(1);
  const [hint,setHint]=useState<Hint>();
  const [error,setError]=useState("");
  const [explained,setExplained]=useState<{source:string;result:Explanation}|null>(null);
  function explain() {
    setError("");
    try { setExplained({source:code,result:explainPython(code)}); }
    catch (err) { setExplained(null);setError((err as Error).message); }
  }
  const [busy,setBusy]=useState(false);
  useEffect(()=>{
    const abort=new AbortController();
    api<{projects:Project[]}>("/projects",token,{signal:abort.signal}).then(x=>setProjects(x.projects))
      .catch(e=>{if(!abort.signal.aborted)setError(e.message)});
    return ()=>abort.abort();
  },[token]);
  const reviewId=review?.id;
  const reviewStatus=review?.status;
  useEffect(()=>{
    const abort = new AbortController();
    const query = project ? "?project_id="+encodeURIComponent(project) : "";
    api<{reviews:Review[]}>("/reviews"+query,token,{signal:abort.signal})
      .then(data=>setHistory(data.reviews.filter(item=>item.project_id===(project || null))
        .sort((a,b)=>b.created_at.localeCompare(a.created_at))))
      .catch(e=>{if(!abort.signal.aborted)setError(e.message)});
    return ()=>abort.abort();
  },[token,project,reviewId,reviewStatus]);
  async function reopen(id:string){
    const previous=history.find(item=>item.id===id);
    if(!previous)return;
    setBusy(true);setError("");
    try {
      const submission=await api<{source_code:string;file_path:string}>("/reviews/"+id+"/submission",token);
      setCode(submission.source_code);setPath(submission.file_path);setReviewedCode(submission.source_code);
      setFindings([]);setSelected(undefined);setReview(previous);setPollAttempt(n=>n+1);
    }catch(e){setError((e as Error).message)}finally{setBusy(false)}
  }
  useEffect(()=>{
    if(!reviewId)return;
    const abort=new AbortController();
    let timer:ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const result=await api<Review>("/reviews/"+reviewId,token,{signal:abort.signal});
        setReview(result);
        if(!isFinished(result.status)){timer=setTimeout(poll,1200);return;}
        const data=await api<{findings:Finding[]}>("/reviews/"+reviewId+"/findings",token,{signal:abort.signal});
        setFindings(data.findings);setSelected(data.findings[0]);setLevel(1);
      } catch(e){if(!abort.signal.aborted)setError((e as Error).message);}
    }
    void poll();return ()=>{abort.abort();clearTimeout(timer)};
  },[reviewId,token,pollAttempt]);
  useEffect(()=>{
    setHint(undefined);
    if(!selected || selected.verification_status!=="CONFIRMED" || !reviewId)return;
    const abort=new AbortController();
    api<Hint>("/mentor/"+reviewId+"/"+selected.id+"?hint_level="+level,token,{signal:abort.signal})
      .then(setHint).catch(e=>{if(!abort.signal.aborted)setError(e.message)});
    return ()=>abort.abort();
  },[reviewId,selected,level,token]);
  async function submit(){
    setBusy(true);setError("");
    try {
      const result=await api<Review>("/reviews",token,{method:"POST",body:JSON.stringify({
        project_id: project || null, file_path:path, source_code:code
      })});
      setReviewedCode(code);setFindings([]);setSelected(undefined);setReview(result);
    }catch(e){setError((e as Error).message)}finally{setBusy(false)}
  }
  return <main className="workspace"><div className="top"><div><p className="label">Workspace</p><h1>Code review</h1></div>
    <div className="review-actions"><button onClick={explain} disabled={!code.trim()}>Explain code</button>
    <button className="primary" onClick={submit} disabled={busy || !code.trim() || (!!review && !isFinished(review.status))}>Run review</button></div></div>
    {explained?.source===code && <ExplanationPanel result={explained.result}/>}
    {error && <p role="alert">{error} {review && <button onClick={()=>{setError("");setPollAttempt(n=>n+1)}}>Refresh review</button>}</p>}
    <div className="columns"><section className="panel"><div className="tools">
      <label>Project<select value={project} onChange={e=>setProject(e.target.value)}>
        <option value="">Personal workspace</option>{projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
      <form onSubmit={async e=>{e.preventDefault();try{
        const added=await api<Project>("/projects",token,{method:"POST",body:JSON.stringify({name:projectName})});
        setProjects(prev=>[...prev,added]);setProject(added.id);setProjectName("");
      }catch(e){setError((e as Error).message)}}}>
      <label>New project<input required maxLength={100} value={projectName} onChange={e=>setProjectName(e.target.value)}/></label>
      <button>Create</button></form></div>
      {history.length>0 && <label className="filename">Review history<select aria-label="Reopen previous review" disabled={busy} value={history.some(item=>item.id===reviewId)?reviewId:""} onChange={e=>void reopen(e.target.value)}>
        <option value="">Choose a review</option>{history.map(item=><option value={item.id} key={item.id}>{new Date(item.created_at).toLocaleString()} · {item.status.toLowerCase()}</option>)}
      </select></label>}
      <label className="filename">Python file<input aria-label="File path" value={path} onChange={e=>setPath(e.target.value)}/></label>
      <Editor code={code} setCode={setCode} findings={code===reviewedCode ? findings : []} selected={code===reviewedCode ? selected : undefined}/>
    </section><aside className="panel results"><h2>Review findings</h2>
      <p role="status">{review ? review.status.toLowerCase().replaceAll("_"," ") : "Submit a file to see its findings."}</p>
      {review && isFinished(review.status) && review.status !== "FAILED" && (
        Object.keys(review.specialist_status ?? {}).length ? (
          <details>
            <summary>AI agent results</summary>
            <ul>
              {Object.entries(review.specialist_status ?? {}).map(([name, status]) => (
                <li key={name}>{name} · {status.toLowerCase()}</li>
              ))}
            </ul>
          </details>
        ) : <p>Static checks only</p>
      )}
      {review?.scores && <dl>{Object.entries(review.scores).map(([key,value])=><div key={key}><dt>{key}</dt><dd>{value}/100</dd></div>)}</dl>}
      {review && isFinished(review.status) && review.status!=="FAILED" && !findings.length && <p>No findings reported.</p>}
      {findings.map(f=><button className="finding" key={f.id} aria-pressed={selected?.id===f.id} onClick={()=>{setSelected(f);setLevel(1)}}>
        <small>{f.severity} · Line {f.line_start} · {f.verification_status}</small>{f.title}</button>)}
      {selected && <section className="mentor"><h3>{selected.title}</h3><p>{selected.description}</p>
        <pre>{selected.evidence}</pre>
        {selected.verification_status==="CONFIRMED" && <><label>Mentor hint<select value={level} onChange={e=>setLevel(Number(e.target.value))}>
          {[1,2,3,4].map(n=><option key={n} value={n}>Level {n}</option>)}</select></label>
          {hint && <><p>{hint.hint}</p>{Array.from(new Map(hint.references.map(ref=>[ref.url,ref])).values()).map(ref=><a key={ref.url} href={ref.url} target="_blank" rel="noreferrer">{ref.title}</a>)}</>}</>}
      </section>}</aside></div></main>;
}
