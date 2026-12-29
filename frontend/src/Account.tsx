import { MyActivity } from './MemberTools';
import { useEffect, useState } from 'react';
import type { FormEvent, RefObject } from 'react';

export type User = {id:number; username:string; email:string; role:'user'|'owner'|'admin'};
type Startup = {id:number; name:string; industry:string; location:string; description:string; website:string; services:string; logo_url:string; portfolio_url:string; portfolio_name:string; technologies:string[]; is_verified?:boolean; owner?:string|null};
async function api(path:string, data?:object | FormData) {
  const headers:Record<string,string> = {};
  if (data !== undefined) {
    const csrf = await fetch('/api/auth/csrf/', {credentials:'same-origin'});
    if (!csrf.ok) throw new Error('Cannot obtain security token. Check the Django server.');
    headers['X-CSRFToken'] = (await csrf.json()).csrfToken;
    if (!(data instanceof FormData)) headers['Content-Type'] = 'application/json';
  }
  const response = await fetch(path,{method:data===undefined?'GET':'POST',headers,credentials:'same-origin',body:data===undefined?undefined:data instanceof FormData?data:JSON.stringify(data)});
  if (response.status===401 && path==='/api/auth/me/') return {user:null};
  const result = await response.json().catch(()=>({error:'Server request failed ('+response.status+').'}));
  if (!response.ok) throw new Error(result.error||'Request failed.');
  return result;
}
const roles={user:'Regular user',owner:'Startup owner',admin:'Administrator'};
type GoogleStatus = 'checking'|'enabled'|'disabled'|'unavailable';
const googleErrors:Record<string,string>={
  unavailable:'Google sign-in is not configured yet. You can still log in with your username and password.',
  invalid_state:'Your Google sign-in request expired or was invalid. Please try again.',
  cancelled:'Google sign-in was cancelled. You can try again.',
  existing_account:'This email already belongs to an existing StartIQ account. Please log in using your username and password.',
  failed:'Google sign-in could not be completed. Please try again or use your username and password.',
};
type AccountProps = {
  dialogRef: RefObject<HTMLDialogElement | null>;
  user: User | null;
  setUser: (user: User | null) => void;
  onDirectoryChange: () => void;
};
export default function Account({dialogRef, user, setUser, onDirectoryChange}: AccountProps) {
  const [ready,setReady]=useState(false);
  const [mode,setMode]=useState<'login'|'register'>('login');
  const [googleStatus,setGoogleStatus]=useState<GoogleStatus>('checking');
  const [googleResult]=useState(()=>new URLSearchParams(window.location.search).get('google'));
  const [username,setUsername]=useState(''); const [email,setEmail]=useState(''); const [password,setPassword]=useState(''); const [chosen,setChosen]=useState('user');
  const [busy,setBusy]=useState(false); const [error,setError]=useState(''); const [message,setMessage]=useState('');
  const [catalog,setCatalog]=useState<{name:string;category:string}[]>([]);
  const [rows,setRows]=useState<Startup[]>([]); const [techs,setTechs]=useState<string[]>([]);
  const [name,setName]=useState(''); const [industry,setIndustry]=useState(''); const [location,setLocation]=useState(''); const [description,setDescription]=useState(''); const [selected,setSelected]=useState<string[]>([]);
  const [editing,setEditing]=useState<Startup|null>(null);
  const [website,setWebsite]=useState(''); const [services,setServices]=useState('');
  const [logo,setLogo]=useState<File|null>(null); const [portfolio,setPortfolio]=useState<File|null>(null);
  const [removeLogo,setRemoveLogo]=useState(false); const [removePortfolio,setRemovePortfolio]=useState(false);
  const [fileKey,setFileKey]=useState(0);
  function resetForm(){setEditing(null);setName('');setIndustry('');setLocation('');setDescription('');setWebsite('');setServices('');setSelected([]);setLogo(null);setPortfolio(null);setRemoveLogo(false);setRemovePortfolio(false);setFileKey(k=>k+1);}
  function edit(s:Startup){resetForm();setEditing(s);setName(s.name);setIndustry(s.industry);setLocation(s.location);setDescription(s.description);setWebsite(s.website||'');setServices(s.services||'');setSelected(s.technologies);setError('');setMessage('');document.getElementById('profile-editor')?.scrollIntoView({behavior:'smooth'});}
  async function remove(id:number){if(!window.confirm('Permanently delete this startup and its uploaded files?'))return;setBusy(true);setError('');setMessage('');try{const r=await api('/api/owner/startups/'+id+'/delete/',{});setMessage(r.message);if(editing?.id===id)resetForm();onDirectoryChange();await refresh(user);}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
  async function refresh(u:User|null) {
    setRows([]); setTechs([]); setCatalog([]);
    if (u?.role==='owner') { const result=await api('/api/owner/startups/'); setRows(result.results);setTechs(result.technologies);setCatalog(result.catalog||[]); }
    if (u?.role==='admin') { const result=await api('/api/admin/pending/');setRows(result.results); }
  }
  // Support bookmarked account links and OAuth returns without jumping down the page.
  useEffect(() => {
    function openFromUrl() {
      const url = new URL(window.location.href);
      if (url.hash !== '#account' && !url.searchParams.has('google')) return;
      url.searchParams.delete('google');
      if (url.hash === '#account') url.hash = '';
      window.history.replaceState(window.history.state, '', url);
      dialogRef.current?.showModal();
    }
    openFromUrl();
    window.addEventListener('hashchange', openFromUrl);
    return () => window.removeEventListener('hashchange', openFromUrl);
  }, [dialogRef]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (dialog?.open) dialog.scrollTop = 0;
  }, [dialogRef, user, mode, error, message]);

  useEffect(()=>{
    let active=true;
    void api('/api/auth/google/status/').then(result=>{
      if(active)setGoogleStatus(result.enabled===true?'enabled':'disabled');
    }).catch(()=>{if(active)setGoogleStatus('unavailable');});
    void (async()=>{
      try{
        const result=await api('/api/auth/me/');
        if(!active)return;
        setUser(result.user);
        // A redirect query alone is not proof of a successful login: check the server session.
        if(googleResult==='success'){
          if(result.user)setMessage('Logged in successfully with Google.');
          else setError('Google sign-in did not establish a session. Please try again.');
        }else if(googleResult!==null){
          setError(Object.prototype.hasOwnProperty.call(googleErrors,googleResult)?googleErrors[googleResult]:'Google sign-in could not be completed. Please try again.');
        }
        await refresh(result.user);
      }catch(e){if(active)setError((e as Error).message);}
      finally{if(active)setReady(true);}
    })();
    return ()=>{active=false;};
  },[googleResult, setUser]);
  function beginGoogleSignIn(){
    if(googleStatus!=='enabled'||busy)return;
    setBusy(true);setError('');setMessage('');
    window.location.assign('/api/auth/google/start/');
  }
  async function submit(e:FormEvent) {
    e.preventDefault();setBusy(true);setError('');setMessage('');
    try {
      if(mode==='register') {const r=await api('/api/auth/register/',{username,email,password,role:chosen});setMessage(r.message);setMode('login');setPassword('');}
      else {const r=await api('/api/auth/login/',{username,password});setUser(r.user);setPassword('');setMessage('Logged in successfully.');await refresh(r.user);}
    } catch(e){setError((e as Error).message);}finally{setBusy(false);}
  }
  async function logout(){setBusy(true);setError('');setMessage('');try{await api('/api/auth/logout/',{});setUser(null);setRows([]);setTechs([]);setSelected([]);setPassword('');setName('');setIndustry('');setLocation('');setDescription('');resetForm();setMessage('Logged out successfully.');}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
  async function create(e:FormEvent){e.preventDefault();setBusy(true);setError('');setMessage('');try{const data=new FormData();for(const [k,v] of Object.entries({name,industry,location,description,website,services}))data.append(k,v);selected.forEach(t=>data.append('technologies',t));if(logo)data.append('logo',logo);if(portfolio)data.append('portfolio',portfolio);if(removeLogo)data.append('remove_logo','1');if(removePortfolio)data.append('remove_portfolio','1');const r=await api(editing?'/api/owner/startups/'+editing.id+'/':'/api/owner/startups/',data);setMessage(r.message);resetForm();onDirectoryChange();await refresh(user);}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
  async function approve(id:number){setBusy(true);setError('');setMessage('');try{const r=await api('/api/admin/approve/'+id+'/',{});setMessage(r.message);onDirectoryChange();await refresh(user);}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
  function resetLogin() {
    setMode('login');
    setPassword('');
    setError('');
    setMessage('');
    if (dialogRef.current) dialogRef.current.scrollTop = 0;
  }

  return <dialog ref={dialogRef} aria-labelledby="account-title"
    className={'account ' + (user ? 'account-signed-in' : 'account-guest')}
    onClose={resetLogin}
    onClick={event => { if (event.target === event.currentTarget) event.currentTarget.close(); }}>
    <div className="account-content">
      <div className="account-heading">
        <h2 id="account-title">{user ? 'Your account' : 'Welcome to StartIQ'}</h2>
        <button type="button" className="account-close" aria-label="Close" onClick={()=>dialogRef.current?.close()}>
          <svg className="ui-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>
        </button>
      </div>
    {error&&<p role="alert" className="error">{error}</p>}{message&&<p role="status" className="account-success">{message}</p>}
    {!ready?<p>Checking your session…</p>:!user?<><div className="actions auth-tabs">
      <button type="button" aria-pressed={mode==='login'} onClick={resetLogin}>Login</button>
      <button type="button" aria-pressed={mode==='register'} onClick={()=>{setMode('register');setError('');setMessage('');setPassword('');}}>Register</button>
    </div><form className="account-form" onSubmit={submit}>
    <label>{mode==='login'?'Username or email':'Username'}<input autoComplete="username" value={username} onChange={e=>setUsername(e.target.value)} required maxLength={mode==='login'?254:150}/></label>
    {mode==='register'&&<><label>Email<input type="email" autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)} required maxLength={254}/></label><label>Account type<select value={chosen} onChange={e=>setChosen(e.target.value)}><option value="user">Regular user</option><option value="owner">Startup owner</option></select></label></>}
    <label>Password<input type="password" autoComplete={mode==='login'?'current-password':'new-password'} value={password} onChange={e=>setPassword(e.target.value)} required minLength={mode==='register'?8:undefined} maxLength={128}/></label><button className="primary" disabled={busy}>{busy?'Please wait…':mode==='login'?'Login':'Create account'}</button></form>{mode==='login'&&<div className="google-auth">
      <div className="auth-divider"><span>or</span></div>
      <button className="google-sign-in" type="button" onClick={beginGoogleSignIn} disabled={busy||googleStatus!=='enabled'}>Continue with Google</button>
      {googleStatus==='checking'?<small role="status">Checking Google sign-in availability…</small>:googleStatus==='disabled'?<small>Google sign-in is not configured yet. Password login is available.</small>:googleStatus==='unavailable'?<small>Google sign-in is currently unavailable. Check the Django server.</small>:<small>New Google accounts are registered as regular users. Startup owners can register using the form.</small>}
    </div>}{mode==='register'&&<p className="muted">Administrator accounts are created in Django.</p>}</>:<><div className="account-summary"><div><strong>{user.username}</strong><div className="muted">{user.email}</div><span className="role-tag">{roles[user.role]}</span></div><button onClick={()=>void logout()} disabled={busy}>Logout</button></div><p className="muted">Your JWT session expires after one hour. If it expires, reload and log in again.</p>
    <MyActivity key={user.id}/>
    {user.role==='user'&&<p>You can discover, search, match and compare public startups.</p>}
    {user.role==='owner'&&<><h3 id="profile-editor">{editing?"Edit startup profile":"Submit your startup"}</h3><p className="muted">Only your submissions appear here. New and edited profiles require admin approval.</p><form className="account-form owner-form" onSubmit={create}><label>Startup name<input required maxLength={120} value={name} onChange={e=>setName(e.target.value)}/></label><label>Industry<input required maxLength={80} value={industry} onChange={e=>setIndustry(e.target.value)}/></label><label>Location<input required maxLength={100} value={location} onChange={e=>setLocation(e.target.value)}/></label><label>Description<textarea required maxLength={2000} value={description} onChange={e=>setDescription(e.target.value)}/></label><label>Services<textarea maxLength={2000} value={services} onChange={e=>setServices(e.target.value)} placeholder="List your company services"/></label><label>Website<input type="url" maxLength={200} value={website} onChange={e=>setWebsite(e.target.value)} placeholder="https://example.com"/></label><label>Company logo (PNG, JPEG, WebP; up to 2 MB)<input key={'logo'+fileKey} type="file" accept="image/png,image/jpeg,image/webp" onChange={e=>setLogo(e.target.files?.[0]||null)}/></label>{editing?.logo_url&&<div><img className="startup-logo" src={editing.logo_url} alt="Current logo"/><label><span><input type="checkbox" checked={removeLogo} onChange={e=>setRemoveLogo(e.target.checked)}/> Remove existing logo</span></label></div>}<label>Project portfolio (PDF; up to 5 MB)<input key={'pdf'+fileKey} type="file" accept="application/pdf,.pdf" onChange={e=>setPortfolio(e.target.files?.[0]||null)}/></label>{editing?.portfolio_url&&<div><a className="asset-link" href={editing.portfolio_url}>Download current portfolio</a><label><span><input type="checkbox" checked={removePortfolio} onChange={e=>setRemovePortfolio(e.target.checked)}/> Remove existing portfolio</span></label></div>}<fieldset><legend>Technologies</legend><p className="muted">{selected.length}/20 selected</p>{[...new Set(techs.map(t=>catalog.find(c=>c.name===t)?.category||'Other'))].map(category=><div className="owner-tech-group" key={category}><h4>{category}</h4><div className="tech-options">{techs.filter(t=>(catalog.find(c=>c.name===t)?.category||'Other')===category).map(t=><label key={t}><input type="checkbox" checked={selected.includes(t)} disabled={!selected.includes(t)&&selected.length>=20} onChange={e=>setSelected(old=>e.target.checked?[...old,t]:old.filter(x=>x!==t))}/>{t}</label>)}</div></div>)}</fieldset><button className="primary" disabled={busy||!selected.length}>{editing?"Save changes & request approval":"Submit for approval"}</button>{editing&&<button type="button" onClick={resetForm} disabled={busy}>Cancel editing</button>}</form><h3>My startups</h3>{rows.length===0?<p className="muted">No submissions yet.</p>:rows.map(s=><div className="result" key={s.id}>{s.logo_url&&<img className="startup-logo" src={s.logo_url} alt=""/>}<strong>{s.name}</strong><span>{s.is_verified?'Approved':'Pending approval'}</span><button disabled={busy} onClick={()=>edit(s)}>Edit</button><button className="danger-button" disabled={busy} onClick={()=>void remove(s.id)}>Delete</button></div>)}</>}
    {user.role==='admin'&&<><h3>Pending startup approvals</h3>{rows.length===0?<p className="muted">No pending submissions.</p>:rows.map(s=><div className="review-row" key={s.id}><strong>{s.name}</strong><p>{s.industry} · {s.location} · Owner: {s.owner||'Not assigned'}</p><p>{s.description}</p>{s.services&&<p>Services: {s.services}</p>}{s.website&&<p>Website: {s.website}</p>}{s.logo_url&&<img className="startup-logo" src={s.logo_url} alt="Submitted logo"/>}{s.portfolio_url&&<p><a className="asset-link" href={s.portfolio_url}>Download portfolio for review</a></p>}<p className="muted">{s.technologies.join(', ')}</p><button className="primary" disabled={busy} onClick={()=>void approve(s.id)}>Approve startup</button></div>)}<p className="muted">Manage the technology catalog in Django Admin. Sign in there with your administrator account.</p><a className="asset-link" href="http://127.0.0.1:8000/admin/startups/technology/" target="_blank" rel="noopener noreferrer">Manage technology catalog ↗</a></>}
    </>}
    </div>
  </dialog>;
}
