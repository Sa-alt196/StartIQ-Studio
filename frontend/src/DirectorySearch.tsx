import { useEffect, useState } from 'react';
import './DirectorySearch.css';

type Technology = {id:number; name:string; category:string; usage:number};
type Facets = {industries:string[]; locations:string[]; technologies:string[]};
type Criteria = {
  q:string; service:string; industry:string; location:string;
  category:string; stack:string[]; sort:string;
};
type DirectoryResponse<T> = {
  results:T[]; filters:Facets; catalog:Technology[]; count:number; page:number;
};
const defaults:Criteria = {
  q:'', service:'', industry:'', location:'', category:'', stack:[], sort:'relevance'
};

export function useDirectory<T extends {id:number}>() {
  const [criteria,setCriteria] = useState(defaults);
  const [rows,setRows] = useState<T[]>([]);
  const [filters,setFilters] = useState<Facets>({industries:[],locations:[],technologies:[]});
  const [catalog,setCatalog] = useState<Technology[]>([]);
  const [count,setCount] = useState(0);
  const [page,setPage] = useState(1);
  const [revision,setRevision] = useState(0);
  const [loading,setLoading] = useState(true);
  const [error,setError] = useState('');

  function update(patch:Partial<Criteria>) {
    setPage(1);
    setCriteria(current=>({...current,...patch}));
  }
  function refresh() {
    setPage(1);
    setRevision(n=>n+1);
  }
  function toggle(name:string) {
    const {stack}=criteria;
    if(stack.includes(name)) update({stack:stack.filter(x=>x!==name)});
    else if(stack.length<20) update({stack:[...stack,name]});
  }

  useEffect(()=>{
    const controller=new AbortController();
    const {stack,...params}=criteria;
    const query=new URLSearchParams({...params,page:String(page),page_size:'24'});
    stack.forEach(t=>query.append('stack',t));
    const run=async()=>{
      setLoading(true);
      setError('');
      try {
        const response=await fetch('/api/v1/startups/?'+query,{signal:controller.signal});
        if(!response.ok){
          if(response.status===400){
            const details=await response.json();
            const reason=Object.values(details).flat().find(v=>typeof v==='string');
            if(!controller.signal.aborted) setError(reason||'Check your search filters and try again.');
            return;
          }
          throw new Error();
        }
        const data:DirectoryResponse<T>=await response.json();
        if(controller.signal.aborted)return;
        if(!Array.isArray(data.results)||!Number.isInteger(data.count))throw new Error();
        setRows(old=>{
          if(page===1)return data.results;
          const seen=new Set(old.map(item=>item.id));
          return [...old,...data.results.filter(item=>!seen.has(item.id))];
        });
        setCount(data.count);
        setFilters(data.filters);
        setCatalog(data.catalog);
      } catch {
        if(!controller.signal.aborted)setError('Could not load the directory. Check the Django server on port 8000.');
      } finally {
        if(!controller.signal.aborted)setLoading(false);
      }
    };
    const timer=window.setTimeout(()=>void run(), page>1?0:220);
    return ()=>{window.clearTimeout(timer);controller.abort();};
  },[criteria,page,revision]);
  return {criteria,update,toggle,reset:()=>update(defaults),refresh,rows,filters,catalog,count,loading,error,
    more:page*24<count, loadMore:()=>setPage(n=>n+1),appending:page>1&&loading};
}

type Controls = Pick<ReturnType<typeof useDirectory>, 'criteria'|'update'|'toggle'|'filters'|'catalog'|'refresh'>;
type FilterProps = {directory:Controls; reset:()=>void};

export function DirectoryFilters({directory,reset}:FilterProps) {
  const {criteria:c,filters,catalog,update,toggle,refresh}=directory;
  const [expanded,setExpanded]=useState(false);
  const sections=[...new Set(['Frontend','Backend','Database','Cloud','DevOps','AI',...catalog.map(t=>t.category)])];
  const count=[c.industry,c.location,c.service,c.category,...c.stack].filter(Boolean).length;
  return <aside className="filter-sidebar m5-sidebar" aria-label="Startup filters">
    <div className="filter-heading">
      <strong className="m5-desktop-title">Filters</strong>
      <button className="m5-expand" aria-expanded={expanded} aria-controls="startup-filters"
        onClick={()=>setExpanded(v=>!v)}>{expanded?'Hide filters':'Show filters'}{count?' ('+count+')':''}</button>
      <button type="button" className="text-button" onClick={reset}>Reset</button>
    </div>
    <form id="startup-filters" className={expanded?'m5-expanded':''} onSubmit={e=>{e.preventDefault();refresh();}}>
      <label>Industry<select value={c.industry} onChange={e=>update({industry:e.target.value})}>
        <option value="">All industries</option>{filters.industries.map(x=><option key={x}>{x}</option>)}
      </select></label>
      <label>Location<select value={c.location} onChange={e=>update({location:e.target.value})}>
        <option value="">All locations</option>{filters.locations.map(x=><option key={x}>{x}</option>)}
      </select></label>
      <label>Services<input type="search" value={c.service} maxLength={120} placeholder="e.g. payments"
        onChange={e=>update({service:e.target.value})}/></label>
      <label>Stack category<select value={c.category} onChange={e=>update({category:e.target.value})}>
        <option value="">Any category</option>
        {[...new Set(catalog.map(t=>t.category))].map(x=><option key={x}>{x}</option>)}
      </select></label>
      <div className="m5-groups">
        <strong>Technologies</strong>
        <small>{c.stack.length===20?'20 selected · remove one to add another':'Each selection is required.'}</small>
        {sections.map(group=>{
          const items=catalog.filter(t=>t.category===group&&(t.usage>0||c.stack.includes(t.name)));
          const selected=items.filter(t=>c.stack.includes(t.name)).length;
          return items.length>0&&<details key={group} open={group==='Backend'||group==='Frontend'}>
            <summary>{group}{selected>0&&<span>{selected}</span>}</summary>
            {items.map(t=><label key={t.id} className="filter-check">
              <input type="checkbox" checked={c.stack.includes(t.name)}
                disabled={!c.stack.includes(t.name)&&c.stack.length>=20} onChange={()=>toggle(t.name)}/>
              {t.name}<span>{t.usage}</span>
            </label>)}
          </details>;
        })}
      </div>
      <a className="text-link" href="#technology">Browse full catalog →</a>
      <button className="m5-done primary" type="button" onClick={()=>{setExpanded(false);document.getElementById('discover')?.scrollIntoView();}}>Show results</button>
    </form>
  </aside>;
}

export function ActiveFilters({directory,reset}:FilterProps) {
  const {criteria,update,toggle}=directory;
  const fields = {q:'Keyword',industry:'Industry',location:'Location',service:'Service',category:'Category'};
  const chips: {key:string;label:string;remove:()=>void}[] = (Object.keys(fields) as (keyof typeof fields)[])
    .filter(k=>criteria[k].trim()).map(k=>({key:k,label:fields[k]+': '+criteria[k],remove:()=>update({[k]:''})}));
  for(const name of criteria.stack)chips.push({key:'stack-'+name,label:name,remove:()=>toggle(name)});
  if(!chips.length)return null;
  return <div className="m5-chips" role="group" aria-label="Active filters">
    {chips.map(chip=><button key={chip.key} aria-label={'Remove '+chip.label} onClick={chip.remove}>
      {chip.label}<span aria-hidden="true">×</span></button>)}
    {chips.length>1&&<button onClick={reset} className="text-button">Clear all</button>}
  </div>;
}
