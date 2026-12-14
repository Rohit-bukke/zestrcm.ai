import {Claim,END} from '../data/generateSampleData';
export const sum=(a:Claim[],f:(c:Claim)=>number)=>a.reduce((s,c)=>s+f(c),0);
export const div=(a:number,b:number)=>b?a/b:0;
export const outstanding=(c:Claim)=>Math.max(0,c.billed-c.paid-c.patientPaid-c.contractual-c.writeoff); // each adjustment counted once
export function totals(cs:Claim[]){
 const charges=sum(cs,c=>c.billed),payments=sum(cs,c=>c.paid+c.patientPaid),contractual=sum(cs,c=>c.contractual),writeoffs=sum(cs,c=>c.writeoff),ar=sum(cs,outstanding);
 const submitted=cs.filter(c=>c.status!=='Rejected').length,denied=cs.filter(c=>c.denied).length;
 return{charges,payments,contractual,writeoffs,adjustments:contractual+writeoffs,ar,
  ncr:div(payments,charges-contractual)*100,gcr:div(payments,charges)*100,submitted,denied,denialRate:div(denied,submitted)*100,
  fpr:div(cs.filter(c=>c.firstPass).length,cs.length)*100,deniedAmt:sum(cs.filter(c=>c.denied),c=>c.billed),recovered:sum(cs,c=>c.denial?.recovered||0)};
}
export const MONTHS=['2026-01','2026-02','2026-03','2026-04','2026-05','2026-06'];
export const monthLabel=(m:string)=>new Date(m+'-01T00:00:00Z').toLocaleString('en-US',{month:'short',timeZone:'UTC'});
export const byMonth=(cs:Claim[])=>MONTHS.map(m=>({month:monthLabel(m),...totals(cs.filter(c=>c.claimDate.slice(0,7)===m))}));
export const groupBy=(cs:Claim[],k:(c:Claim)=>string)=>{const m:Record<string,Claim[]>={};cs.forEach(c=>(m[k(c)]??=[]).push(c));return Object.entries(m).map(([name,rows])=>({name,...totals(rows)}))};
export const BUCKETS=['0–30','31–60','61–90','91–120','120+'];
export const daysOut=(c:Claim)=>Math.round((Date.parse(END)-Date.parse(c.claimDate))/864e5);
export const bucket=(d:number)=>d<=30?0:d<=60?1:d<=90?2:d<=120?3:4;
export const aging=(cs:Claim[])=>BUCKETS.map((b,i)=>({bucket:b+' days',ar:cs.filter(c=>bucket(daysOut(c))===i).reduce((s,c)=>s+outstanding(c),0)}));
