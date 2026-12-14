export const money=(n:number)=>{const a=Math.abs(n),s=n<0?'-':'';return a>=1e6?`${s}$${(a/1e6).toFixed(1)}M`:a>=1e3?`${s}$${Math.round(a/1e3)}K`:`${s}$${Math.round(a)}`};
export const moneyFull=(n:number)=>n.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0});
export const pct=(n:number)=>`${n.toFixed(1)}%`;
export const num=(n:number)=>n.toLocaleString('en-US');
export const downloadCsv=(rows:Record<string,any>[],name:string)=>{if(!rows.length)return;const k=Object.keys(rows[0]);const csv=[k.join(','),...rows.map(r=>k.map(c=>`"${String(r[c]).replace(/"/g,'""')}"`).join(','))].join('\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download=name;a.click()};
