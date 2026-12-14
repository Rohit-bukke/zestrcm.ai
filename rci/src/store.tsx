import {createContext,useContext,useMemo,useState,ReactNode} from 'react';
import {CLAIMS,END} from './data/generateSampleData';
const Ctx=createContext<any>(null);export const useF=()=>useContext(Ctx);
const iso=(t:number)=>new Date(t).toISOString().slice(0,10);
export function FilterProvider({children}:{children:ReactNode}){
 const [org,setOrg]=useState('All'),[preset,setPreset]=useState('6m'),[payer,setPayer]=useState('All'),[provider,setProvider]=useState('All'),[location,setLocation]=useState('All'),[from,setFrom]=useState('2026-01-01'),[to,setTo]=useState(END),[search,setSearch]=useState('');
 const v=useMemo(()=>{
  const e=Date.parse(END);let s=Date.parse('2026-01-01'),en=e;
  if(preset==='30')s=e-29*864e5;if(preset==='90')s=e-89*864e5;if(preset==='custom'){s=Date.parse(from);en=Date.parse(to)}
  const len=Math.round((en-s)/864e5)+1,ps=s-len*864e5,pe=s-864e5;
  const scoped=CLAIMS.filter(c=>(org==='All'||c.org===org)&&(payer==='All'||c.payer===payer)&&(provider==='All'||c.provider===provider)&&(location==='All'||c.location===location));
  const within=(a:number,b:number)=>scoped.filter(c=>{const t=Date.parse(c.claimDate);return t>=a&&t<=b});
  return{claims:within(s,en),prev:within(ps,pe),range:[iso(s),iso(en)]};
 },[org,preset,payer,provider,location,from,to]);
 const clear=()=>{setOrg('All');setPreset('6m');setPayer('All');setProvider('All');setLocation('All');setSearch('')};
 const active=org!=='All'||preset!=='6m'||payer!=='All'||provider!=='All'||location!=='All';
 return <Ctx.Provider value={{...v,org,setOrg,preset,setPreset,payer,setPayer,provider,setProvider,location,setLocation,from,setFrom,to,setTo,search,setSearch,clear,active}}>{children}</Ctx.Provider>;
}
