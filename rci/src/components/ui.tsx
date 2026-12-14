import {Area,AreaChart,ResponsiveContainer} from 'recharts';import {ArrowDownRight,ArrowUpRight,Info} from 'lucide-react';import {ReactNode} from 'react';
export const ChartCard=({title,sub,children,className=''}:{title:string;sub?:string;children:ReactNode;className?:string})=>(
 <section className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}><h3 className="text-sm font-semibold text-slate-900">{title}</h3>{sub&&<p className="text-xs text-slate-500">{sub}</p>}<div className="mt-4 h-64">{children}</div></section>);
export const ChartTip=({active,payload,label,fmt}:any)=>!active||!payload?.length?null:(
 <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg"><div className="mb-1 font-medium text-slate-900">{label??payload[0].name}</div>
 {payload.map((p:any,i:number)=><div key={i} className="flex items-center gap-2 text-slate-600"><span className="h-2 w-2 rounded-full" style={{background:p.color||p.payload?.fill}}/>{p.name}: <b className="text-slate-900">{p.dataKey==='rate'?p.value.toFixed(1)+'%':fmt(p.value)}</b></div>)}</div>);
export function Kpi({label,value,change,goodWhenUp=true,spark,tip,color='#4f46e5',onClick}:{label:string;value:string;change:number|null;goodWhenUp?:boolean;spark:number[];tip:string;color?:string;onClick?:()=>void}){
 const up=(change??0)>=0,good=up===goodWhenUp;
 return <button onClick={onClick} className="rounded-xl border border-slate-200 bg-white p-4 text-left shadow-sm transition hover:border-indigo-300 hover:shadow-md">
  <div className="flex items-center justify-between text-xs text-slate-500">{label}<span title={tip}><Info size={13}/></span></div>
  <div className="mt-1 text-2xl font-semibold tracking-tight">{value}</div>
  <div className="mt-1 flex items-end justify-between"><div className="text-xs">{change===null?<span className="text-slate-400">No prior period</span>:<span className={`inline-flex items-center gap-0.5 font-medium ${good?'text-emerald-600':'text-red-600'}`}>{up?<ArrowUpRight size={14}/>:<ArrowDownRight size={14}/>}{Math.abs(change).toFixed(1)}%<span className="ml-1 font-normal text-slate-400">vs prev</span></span>}</div>
  <div className="h-8 w-20"><ResponsiveContainer><AreaChart data={spark.map(v=>({v}))}><Area dataKey="v" stroke={color} fill={color} fillOpacity={.1} strokeWidth={1.5} dot={false} isAnimationActive={false}/></AreaChart></ResponsiveContainer></div></div></button>;
}
