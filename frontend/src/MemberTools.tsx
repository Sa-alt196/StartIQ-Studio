import { useState } from 'react';
import './MemberTools.css';

type Payload = Record<string, string | number | number[]>;
async function memberRequest(endpoint: string, payload?: Payload) {
  const headers: Record<string, string> = {Accept: 'application/json'};
  if (payload) {
    const csrf = await fetch('/api/auth/csrf/', { cache: 'no-store' });
    if (!csrf.ok) throw Error('Could not start the request. Please try again.');
    headers['X-CSRFToken'] = (await csrf.json()).csrfToken;
    headers['Content-Type'] = 'application/json';
  }
  const response = await fetch('/api/v1/' + endpoint + '/', {
    method: payload ? 'POST' : 'GET', headers, cache:'no-store',
    body: payload ? JSON.stringify(payload) : undefined,
  });
  if (!response.ok) {
    if (response.status === 401) throw Error('Your session has expired. Log in again.');
    throw Error('Unable to save or load this item. Refresh and try again.');
  }
  return response.json();
}

type ActionProps = {endpoint: string; data: Payload; label: string; confirmation: string};
export function SaveAction({endpoint, data, label, confirmation}: ActionProps) {
  const [state, setState] = useState<'idle'|'pending'|'done'>('idle');
  const [issue, setIssue] = useState('');
  async function save(){
    setState('pending'); setIssue('');
    try { await memberRequest(endpoint, data); setState('done'); }
    catch(e) {setIssue((e as Error).message); setState('idle');}
  }
  return <div className="member-action">
    <button type="button" onClick={save} disabled={state!=='idle'}>
      {state==='pending'?'Saving…':state==='done'?confirmation:label}
    </button>
    {issue&&<small role="alert">{issue}</small>}
  </div>;
}

export function InquiryForm({id}: {id:number}) {
  const [message,setMessage] = useState('');
  const [busy,setBusy] = useState(false);
  const [status,setStatus] = useState('');
  return <form className="member-inquiry" onSubmit={async e=>{
    e.preventDefault(); if (!message.trim() || busy) return;
    setBusy(true);setStatus('');
    try {
      await memberRequest('inquiries',{startup:id,message:message.trim()});
      setStatus('Your inquiry was sent to the owner’s StartIQ inbox.');setMessage('');
    } catch(e) { setStatus((e as Error).message); }
    finally { setBusy(false); }
  }}>
    <label>Ask the startup owner<textarea required maxLength={2000} rows={3}
      disabled={busy} value={message} onChange={e=>setMessage(e.target.value)} /></label>
    <button type="submit" disabled={busy||!message.trim()}>{busy?'Sending…':'Send inquiry'}</button>
    {status&&<small role="status">{status}</small>}
  </form>;
}

type Entry = {id:number; query?:string; requirement?:string; message?:string;
  name?:string; sent?:boolean; startups?:{name:string}[]};
const sections = [
  ['comparisons', 'Comparisons'],['search-history','Searches'],
  ['recommendations','Matches'],['inquiries','Inquiries']
];
export function MyActivity() {
  const [section,setSection] = useState('');
  const [rows,setRows] = useState<Entry[]>([]);
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  async function open(name:string){
    setSection(name);setRows([]);setError('');setBusy(true);
    try {setRows((await memberRequest(name)).results);}
    catch(e) { setError((e as Error).message); }
    finally {setBusy(false);}
  }
  return <section className="member-history" aria-label="My activity">
    <h3>My activity</h3><div className="member-sections">
      {sections.map(([name,label])=><button type="button" key={name}
        onClick={()=>open(name)} aria-pressed={section===name} disabled={busy}>{label}</button>)}
    </div>
    <div aria-live="polite">
      {busy?<p>Loading…</p>:error?<p role="alert">{error}</p>:section&&
       (rows.length===0?<p>No recent items here.</p>:<ul>{rows.map(row=><li key={row.id}>
         {row.startups?.map(s=>s.name).join(' · ') || row.query || row.requirement ||
          <><strong>{row.sent?'Sent':'Received'} · {row.name}</strong><br/>{row.message}</>}
       </li>)}</ul>)}
    </div>
  </section>;
}
