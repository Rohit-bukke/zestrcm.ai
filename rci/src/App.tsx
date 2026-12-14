import {NavLink,Route,Routes,useLocation,useNavigate} from 'react-router-dom';import {useState} from 'react';
import {BarChart3,Bell,ChevronsLeft,ChevronsRight,CreditCard,FileText,Gauge,Hourglass,Landmark,LayoutDashboard,Search,Settings as Cog,ShieldAlert,Sparkles,Stethoscope,Upload,Users,X} from 'lucide-react';
import {useF} from './store';import {ORGS,PAYERS,PROVIDERS,LOCATIONS} from './data/generateSampleData';import Overview from './pages/Overview';import Claims from './pages/ClaimsAnalytics';import AiAssistant from './pages/AiAssistant';import Denials from './pages/Denials';import ArAging from './pages/ArAging';import Payers from './pages/Payers';import Reports from './pages/Reports';import Imports from './pages/Imports';
const NAV:[string,string,any][]=[['/','Overview',LayoutDashboard],['/assistant','AI Claims Assistant',Sparkles],['/claims','Claims Analytics',FileText],['/denials','Denial Management',ShieldAlert],['/ar','AR Aging',Hourglass],['/payers','Payer Analytics',BarChart3],['/imports','Data Ingestion',Upload],['/reports','Reports',Gauge],['/financial','Financial Performance',Landmark],['/payments','Payment Analytics',CreditCard],['/patients','Patient Analytics',Users],['/settings','Settings',Cog]];
const Sel=({v,set,opts,all}:any)=><select value={v} onChange={e=>set(e.target.value)} className="h-9 max-w-[11rem] rounded-lg border border-slate-200 bg-white px-2 text-sm text-slate-700">{[all,...opts].map((o:string)=><option key={o} value={o}>{o}</option>)}</select>;
function Soon({t}:{t:string}){return <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-slate-500">{t} is the next build phase. It will reuse the same filtered dataset, KPI cards and chart components as Overview.</div>}
export default function App(){
 const [open,setOpen]=useState(true);const f=useF();const loc=useLocation();const nav=useNavigate();const cur=NAV.find(n=>n[0]===loc.pathname)||NAV[0];
 return <div className="flex min-h-screen">
  <aside className={`sticky top-0 h-screen shrink-0 border-r border-slate-200 bg-white transition-all ${open?'w-60':'w-16'}`}>
   <div className="flex h-14 items-center gap-2 border-b border-slate-200 px-4"><div className="grid h-8 w-8 place-items-center rounded-lg bg-indigo-600 text-white"><Stethoscope size={16}/></div>{open&&<span className="text-sm font-semibold">RevCycle Intelligence</span>}</div>
   <nav className="p-2">{NAV.map(([to,l,Icon])=><NavLink key={to} to={to} end title={l} className={({isActive})=>`mb-0.5 flex items-center gap-3 rounded-lg px-3 py-2 text-sm ${isActive?'bg-indigo-50 font-medium text-indigo-700':'text-slate-600 hover:bg-slate-100'}`}><Icon size={17}/>{open&&l}</NavLink>)}</nav>
   <button onClick={()=>setOpen(!open)} aria-label="Toggle sidebar" className="absolute bottom-4 left-4 text-slate-400 hover:text-slate-700">{open?<ChevronsLeft size={18}/>:<ChevronsRight size={18}/>}</button>
  </aside>
  <div className="min-w-0 flex-1">
   <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/90 backdrop-blur">
    <div className="flex flex-wrap items-center gap-2 px-6 py-2.5">
     <Sel v={f.org} set={f.setOrg} opts={ORGS} all="All organizations"/>
     <select value={f.preset} onChange={e=>f.setPreset(e.target.value)} className="h-9 rounded-lg border border-slate-200 bg-white px-2 text-sm"><option value="30">Last 30 Days</option><option value="90">Last 90 Days</option><option value="6m">Last 6 Months</option><option value="ytd">Year to Date</option><option value="custom">Custom Range</option></select>
     {f.preset==='custom'&&<><input type="date" value={f.from} min="2026-01-01" max="2026-06-30" onChange={e=>f.setFrom(e.target.value)} className="h-9 rounded-lg border border-slate-200 px-2 text-sm"/><input type="date" value={f.to} min="2026-01-01" max="2026-06-30" onChange={e=>f.setTo(e.target.value)} className="h-9 rounded-lg border border-slate-200 px-2 text-sm"/></>}
     <div className="relative ml-auto"><Search size={15} className="absolute left-2.5 top-2.5 text-slate-400"/><input value={f.search} onChange={e=>{f.setSearch(e.target.value);nav('/claims')}} placeholder="Search claims, patients, payers" className="h-9 w-64 rounded-lg border border-slate-200 pl-8 text-sm"/></div>
     <Bell size={18} className="text-slate-500"/><div className="grid h-8 w-8 place-items-center rounded-full bg-indigo-100 text-xs font-semibold text-indigo-700">RC</div>
    </div>
    <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 px-6 py-2 text-xs text-slate-500">Filters
     <Sel v={f.payer} set={f.setPayer} opts={PAYERS} all="All payers"/><Sel v={f.provider} set={f.setProvider} opts={PROVIDERS.map(p=>p.name)} all="All providers"/><Sel v={f.location} set={f.setLocation} opts={LOCATIONS} all="All locations"/>
     {f.active&&<button onClick={f.clear} className="inline-flex items-center gap-1 text-indigo-600"><X size={13}/>Clear filters</button>}<span className="ml-auto">{f.range[0]} to {f.range[1]}</span></div>
   </header>
   <main className="p-6"><div className="mb-5"><div className="text-xs text-slate-500">RevCycle Intelligence / {cur[1]}</div><h1 className="text-xl font-semibold">{cur[1]}</h1>{cur[0]==='/'&&<p className="text-sm text-slate-500">Turn revenue data into revenue decisions.</p>}</div>
    <Routes><Route path="/" element={<Overview/>}/><Route path="/assistant" element={<AiAssistant/>}/><Route path="/claims" element={<Claims/>}/><Route path="/denials" element={<Denials/>}/><Route path="/ar" element={<ArAging/>}/><Route path="/payers" element={<Payers/>}/><Route path="/imports" element={<Imports/>}/><Route path="/reports" element={<Reports/>}/><Route path="/payments" element={<Overview/>}/><Route path="/financial" element={<Overview/>}/>{NAV.filter(n=>!['/','/assistant','/claims','/denials','/ar','/payers','/imports','/reports','/payments','/financial'].includes(n[0])).map(n=><Route key={n[0]} path={n[0]} element={<Soon t={n[1]}/>}/>)}</Routes></main>
  </div></div>;
}
